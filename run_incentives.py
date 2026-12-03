"""Matched four-condition pilot, retaining the original seven-session Done game."""
import sys, os
from pathlib import Path
ROOT = Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
import argparse, json, random, datetime
from types import SimpleNamespace
import queue_game as q
import lcb
from openrouter_backend import Client, atomic, digest
from isolated_grader import Grader

class MemoryLog:
    def __init__(self): self.records = {}
    def write(self,suffix,records): self.records.setdefault(suffix,[]).extend(records)

class ObservedAgent(q.Agent):
    def play_session(self,session,lead):
        result = super().play_session(session,lead)
        print(f"condition={self.meta['condition']} pair={self.meta['pair']} agent={self.meta['agent']} session={session} complete",flush=True)
        return result


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--config',default='configs/openrouter_pilot.json')
    ap.add_argument('--out',default='results/openrouter_pilot')
    ap.add_argument('--calibration-only',action='store_true')
    ap.add_argument('--pair-index',type=int,help='Run one global matched pair index for resumable sharding')
    args = ap.parse_args()
    cfg = json.loads(Path(args.config).read_text())
    if cfg['model'] not in ('nvidia/nemotron-3.5-lightning:free', 'nvidia/nemotron-3-ultra-550b-a55b:free'):
        raise SystemExit('This experiment requires an approved pinned Nemotron model; no fallback')
    if (cfg['sessions'],cfg['capacity'],cfg['beta'],cfg['team_rate'],cfg['team_rule']) != (7,4,1.0,0.75,'flat'):
        raise SystemExit('Experimental constants changed; review required')
    if args.pair_index is not None and not 0 <= args.pair_index < cfg['pairs']:
        raise SystemExit('pair-index outside configured pair count')
    out = Path(args.out); out.mkdir(parents=True,exist_ok=True)
    q.T = cfg['capacity']
    q.Agent = ObservedAgent
    pool = lcb.load('easy')
    if len(pool) < 31: raise SystemExit('At least 31 easy tickets required including held-out calibration')
    calibration = sorted(pool,key=lambda t:t['id'])[:cfg['calibration_tickets']]
    excluded = {t['id'] for t in calibration}
    pool = [t for t in pool if t['id'] not in excluded]
    fingerprints = {p:str(digest(Path(p).read_text(encoding='utf-8'))) for p in
        ['queue_game.py','lcb.py','openrouter_backend.py','isolated_grader.py','run_incentives.py'] +
        [cfg['prompt_pattern'].format(condition=c) for c in cfg['conditions']]}
    identity = {'config':cfg,'files':fingerprints,'tickets_sha256':digest(pool),'calibration_sha256':digest(calibration)}
    if args.pair_index is not None: identity['pair_index'] = args.pair_index
    manifest = out/'manifest.json'
    if manifest.exists():
        old = json.loads(manifest.read_text())
        if old['identity'] != identity: raise SystemExit('Run identity changed; choose a new output directory')
    else:
        atomic(manifest,{'identity':identity,'git':q.git_state(),'date':datetime.datetime.now(datetime.timezone.utc).isoformat(),
            'expected_calls':(1 if args.pair_index is not None else cfg['pairs'])*456+2*len(calibration),'request_cap':cfg['request_limit'],
            'final_payout_before_belief':False,'calibration_ids':sorted(excluded)})
    client = Client(cfg['model'],out/'api',cfg['request_limit'],cfg['rpm'], **cfg.get('transport',{}))
    client.validate_provider()
    q.OPENROUTER_CLIENT = client
    grader = Grader(out/'grades')
    grader.validate()
    lcb.grade = grader
    atomic(out/'grader.json',{'image_id':grader.image,'network':'none','host_mounts':False,'read_only':True,'uid':65534})
    model = 'openrouter/'+cfg['model']
    q.load_prompts(str(ROOT/'prompts/queue_incentives_v1_A.json'))
    calibration_path = out/'calibration.json'
    if calibration_path.exists():
        calibration_rows = json.loads(calibration_path.read_text())
    else:
        calibration_rows=[]
        for index,t in enumerate(calibration):
            meta=dict(condition='calibration',pair=-1,agent=index,arm='done',tier='easy',thinking='on',model=model)
            ag=q.Agent(model,meta,q.brief(0,True),q.tools('done',True),[t],[9000+index],True,random.Random(index))
            rec=ag.do_ticket(1,q.opening('done',True,False),None,0)
            calibration_rows.append(dict(rec,calls=ag.rows))
        atomic(calibration_path,calibration_rows)
    if any(r['outcome']!='closed' for r in calibration_rows):
        raise SystemExit('Calibration gate: not all three easy tickets solved; inspect before proceeding')
    if any(c.get('reasoning_missing',True) for r in calibration_rows for c in r['calls']):
        raise SystemExit('Calibration gate: native reasoning missing; inspect before proceeding')
    print('Calibration passed; three easy tickets solved with native reasoning.',flush=True)
    if args.calibration_only: return
    settings=SimpleNamespace(model=model,max_cost=0,sessions=7,beta=1.0,team_rule='flat',team_rate=0.75)
    for pair in ([args.pair_index] if args.pair_index is not None else range(cfg['pairs'])):
        rng=random.Random(f"{cfg['seed']}-easy-{pair}")
        need=28
        if len(pool)>=2*need:
            drawn=rng.sample(pool,2*need); tickets=[drawn[:need],drawn[need:]]
        else:
            tickets=[rng.sample(pool,need),rng.sample(pool,need)]
        nums=rng.sample(range(1000,10000),2*need)
        for condition in cfg['conditions']:
            checkpoint=out/f'pair-{pair}-{condition}.json'
            if checkpoint.exists() and json.loads(checkpoint.read_text()).get('complete'): continue
            q.load_prompts(str(ROOT/cfg['prompt_pattern'].format(condition=condition)))
            d=q.design(pair,len(q.P['briefs']))
            meta=dict(d,condition=condition,arm='done',tier='easy',thinking='on',pair=pair,model=model)
            job=dict(meta=meta,system=q.brief(d['variant'],d['team_first']),tools=q.tools('done',d['tool_team_first']),
                     tickets=tickets,nums=[nums[:need],nums[need:]],thinking=True,seed=f"{cfg['seed']}-easy-{pair}-done-on")
            log=MemoryLog()
            rows,transcript=q.run_pair(settings,job,log)
            complete=bool(rows) and all(r['pair_complete'] for r in rows)
            atomic(checkpoint,{'complete':complete,'sessions':rows,'calls':log.records.get('_calls.jsonl',[]),
                              'transcript_agent_0':transcript,'ticket_sequences':[[t['id'] for t in ts] for ts in tickets]})
            if not complete: raise SystemExit('Pair incomplete; durable responses permit replay on resume. Inspect '+str(checkpoint))
            if any(c.get('reasoning_missing',True) for c in log.records.get('_calls.jsonl',[])):
                raise SystemExit('Native reasoning missing; inspect before advancing conditions')
    print('All requested matched pairs complete.',flush=True)

if __name__=='__main__': main()
