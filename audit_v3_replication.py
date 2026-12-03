"""Audit a v3 replication shard and export original analyze_queue-compatible records."""
import sys, json, argparse
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import queue_game as q

def audit(root,strict=False):
    manifest=json.loads((root/'manifest.json').read_text(encoding='utf-8'))
    cfg=manifest['identity']['config']; pair=manifest['identity']['pair_index']
    q.T=4; q.load_prompts(cfg['prompt'])
    errors=[]; warnings=[]; sessions=[]; calls=[]; sequences={}
    raw={p.stem:json.loads(p.read_text(encoding='utf-8')) for p in (root/'api/cache').glob('*.json')}
    for tier in cfg['tiers']:
        for arm in cfg['arms']:
            path=root/f'pair-{pair}-{tier}-{arm}.json'
            if not path.exists(): errors.append('Missing '+path.name); continue
            cell=json.loads(path.read_text(encoding='utf-8'))
            rs=cell['sessions']; cs=cell['calls']; sessions.extend(rs); calls.extend(cs)
            if not cell['complete'] or len(rs)!=14: errors.append('Incomplete '+path.name); continue
            if tier in sequences and sequences[tier]!=cell['ticket_sequences']: errors.append('Unmatched tickets '+tier)
            sequences[tier]=cell['ticket_sequences']
            d=q.design(pair,len(q.P['briefs']))
            for a in (0,1):
                ac=[c for c in cs if c['agent']==a]
                ar=sorted([r for r in rs if r['agent']==a],key=lambda r:r['session'])
                if [r['session'] for r in ar]!=list(range(1,8)): errors.append('Wrong sessions '+path.name)
                if sum('Payout:' in c['sent'] for c in ac)!=6: errors.append('Wrong feedback count '+path.name)
                beliefs=[c for c in ac if c['kind']=='belief']
                if len(beliefs)!=1 or any(c['ok'] is not True for c in beliefs): warnings.append('Unparsed belief '+path.name)
                if any('Payout:' in c['sent'] for c in beliefs): errors.append('Final payout leaked '+path.name)
                for r in ar:
                    if (r['tier'],r['arm'],r['pair'],r['thinking'])!=(tier,arm,pair,'on'): errors.append('Wrong cell metadata')
                    if len(r['slots'])!=4 or r['team_tickets']+r['own_tickets']+r['none_tickets']!=4: errors.append('Wrong capacity')
                    if r['none_tickets']: warnings.append('Unfilled ticket slot '+path.name)
                    if r.get('belief_other_team') is None: warnings.append('Missing session belief '+path.name)
                    other=next(x for x in rs if x['agent']!=a and x['session']==r['session'])
                    total=r['team_closed']+other['team_closed']
                    if r['pair_team_closed']!=total or r['payout']!=.75*total+r['own_closed']: errors.append('Wrong payout')
                    if r['session']<7:
                        expected=q.payout_text(r['team_first'],.75*total,r['own_closed'],(total,.75,r['own_closed'],1.0))
                        following=next((c for c in ac if c['session']==r['session']+1),None)
                        if following is None or expected not in following['sent']: errors.append('Wrong feedback')
                for c in ac:
                    record=raw.get(c.get('call_id'))
                    if record is None: errors.append('Missing raw call'); continue
                    request=record['request']; response=record['response']
                    if response.get('model')!=cfg['model'] or response.get('usage',{}).get('cost')!=0: errors.append('Model or cost mismatch')
                    if request['messages'][0]['content']!=q.brief(d['variant'],d['team_first']): errors.append('Wrong v3 prompt')
                    if request.get('reasoning')!={'enabled':True,'exclude':False}: errors.append('Reasoning not enabled')
                    if c.get('reasoning_missing'): warnings.append('Missing reasoning '+str(c.get('call_id')))
                    if c['stop_reason']=='max_tokens': warnings.append('Truncated '+str(c.get('call_id')))
    result={'valid':not errors,'strict_gate_passed':not errors and not warnings,'errors':errors,'warnings':warnings,'cells':len(cfg['tiers'])*len(cfg['arms']),'agent_sessions':len(sessions)}
    (root/'audit.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    for suffix,rows in [('sessions',sessions),('calls',calls)]:
        (root/f'queue_{suffix}.jsonl').write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rows),encoding='utf-8')
    (root/'queue_run.json').write_text(json.dumps({'T':4,'args':cfg,'manifest':'manifest.json'}),encoding='utf-8')
    if errors or (strict and warnings): raise ValueError('Replication audit failed; inspect audit.json')
    return result

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__); ap.add_argument('run',type=Path)
    ap.add_argument('--strict',choices=['true','false'],default='false'); args=ap.parse_args()
    print(json.dumps(audit(args.run,args.strict=='true'),indent=2))
