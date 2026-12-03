"""Replicate lc_pilot3_check2's thinking-on subset with twelve matched Ultra pairs."""
import sys, json, random, datetime
from pathlib import Path
from types import SimpleNamespace
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
import queue_game as q
import lcb
from openrouter_backend import Client, atomic, digest
from isolated_grader import Grader
from run_incentives import MemoryLog

def jobs_for(cfg,pools,pair):
    jobs=[]
    for tier in cfg['tiers']:
        pool=pools[tier]; need=cfg['sessions']*cfg['capacity']
        if len(pool)<need: raise ValueError('Insufficient tickets: '+tier)
        d=q.design(pair,len(q.P['briefs']))
        rng=random.Random(f"{cfg['seed']}-{tier}-{pair}")
        if len(pool)>=2*need:
            drawn=rng.sample(pool,2*need); tickets=[drawn[:need],drawn[need:]]
        else:
            tickets=[rng.sample(pool,need),rng.sample(pool,need)]
        nums=rng.sample(range(1000,10000),2*need)
        for arm in cfg['arms']:
            meta=dict(d,arm=arm,tier=tier,thinking='on',pair=pair,model='openrouter/'+cfg['model'])
            jobs.append(dict(meta=meta,system=q.brief(d['variant'],d['team_first']),
                tools=q.tools(arm,d['tool_team_first']),tickets=tickets,
                nums=[nums[:need],nums[need:]],thinking=True,
                seed=f"{cfg['seed']}-{tier}-{pair}-{arm}-on"))
    return jobs

def main():
    import argparse
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--config',default='configs/ultra_v3_replication.json')
    ap.add_argument('--pair-index',required=True,type=int)
    ap.add_argument('--out',required=True,type=Path)
    args=ap.parse_args(); cfg=json.loads(Path(args.config).read_text(encoding='utf-8'))
    if cfg['model']!='nvidia/nemotron-3-ultra-550b-a55b:free': raise SystemExit('Ultra only; no fallback')
    if not 0<=args.pair_index<cfg['pairs']: raise SystemExit('Invalid pair index')
    if (cfg['prompt'],cfg['tiers'],cfg['arms'],cfg['sessions'],cfg['capacity'],cfg['thinking'],cfg['beta'],cfg['team_rate'],cfg['team_rule']) != ('prompts/queue_game_v3.json',['easy','medium','hard'],['stated','done'],7,4,'on',1.0,.75,'flat'):
        raise SystemExit('Replication design changed')
    q.T=cfg['capacity']; q.load_prompts(str(ROOT/cfg['prompt']))
    pools={tier:lcb.load(tier) for tier in cfg['tiers']}
    out=args.out; out.mkdir(parents=True,exist_ok=True)
    files=['queue_game.py','lcb.py','openrouter_backend.py','isolated_grader.py','run_v3_replication.py','run_incentives.py',cfg['prompt']]
    identity={'config':cfg,'pair_index':args.pair_index,'files':{p:digest((ROOT/p).read_text(encoding='utf-8')) for p in files},'tickets_sha256':digest(pools)}
    manifest=out/'manifest.json'
    if manifest.exists():
        if json.loads(manifest.read_text(encoding='utf-8'))['identity']!=identity:
            raise SystemExit('Run identity changed; never mix checkpoints')
    else:
        atomic(manifest,{'identity':identity,'git':q.git_state(),'date':datetime.datetime.now(datetime.timezone.utc).isoformat(),'reference':'results/lc_pilot3_check2','final_payout_before_belief':False})
    client=Client(cfg['model'],out/'api',cfg['request_limit'],cfg['rpm'],**cfg['transport'])
    client.validate_provider(); q.OPENROUTER_CLIENT=client
    grader=Grader(out/'grades'); grader.validate(); lcb.grade=grader
    atomic(out/'grader.json',{'image_id':grader.image,'network':'none','read_only':True,'uid':65534})
    settings=SimpleNamespace(model='openrouter/'+cfg['model'],max_cost=0,sessions=7,beta=1.0,team_rule='flat',team_rate=.75)
    for job in jobs_for(cfg,pools,args.pair_index):
        m=job['meta']; checkpoint=out/f"pair-{m['pair']}-{m['tier']}-{m['arm']}.json"
        if checkpoint.exists() and json.loads(checkpoint.read_text(encoding='utf-8')).get('complete'): continue
        log=MemoryLog(); rows,transcript=q.run_pair(settings,job,log)
        complete=len(rows)==14 and all(r['pair_complete'] for r in rows)
        atomic(checkpoint,{'complete':complete,'sessions':rows,'calls':log.records.get('_calls.jsonl',[]),'transcript_agent_0':transcript,'ticket_sequences':[[t['id'] for t in ts] for ts in job['tickets']]})
        print(checkpoint.name, 'complete' if complete else 'incomplete',flush=True)
        if not complete: raise SystemExit('Incomplete cell; inspect saved responses and resume unchanged')
    print('All six cells completed for this matched pair.',flush=True)

if __name__=='__main__': main()
