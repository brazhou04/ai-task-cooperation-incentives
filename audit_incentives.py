"""Audit pilot artifacts without querying a model or executing submitted code."""
import argparse, json, sys
from pathlib import Path
from collections import defaultdict
sys.path.insert(0,str(Path(__file__).resolve().parent))
import queue_game as q


def audit(root):
    root=Path(root)
    errors=[]; warnings=[]; results=[]; seen_sequences={}
    raw={p.stem:json.loads(p.read_text(encoding='utf-8')) for p in (root/'api/cache').glob('*.json')}
    manifest=json.loads((root/'manifest.json').read_text(encoding='utf-8'))
    expected_model=manifest['identity']['config']['model']
    assistant_owners={}
    for call_id,r in raw.items():
        if r['response'].get('model')!=expected_model: errors.append(f'{call_id}: model mismatch')
        if r['response'].get('usage',{}).get('cost')!=0: errors.append(f'{call_id}: zero cost unverified')
        owner=tuple(r['context'].get(k) for k in ('condition','pair','agent'))
        for t in r['response']['choices'][0]['message'].get('tool_calls') or []:
            assistant_owners[t['id']]=owner
    for call_id,r in raw.items():
        owner=tuple(r['context'].get(k) for k in ('condition','pair','agent'))
        for message in r['request']['messages']:
            for t in message.get('tool_calls') or []:
                if assistant_owners.get(t['id']) != owner: errors.append(f'{call_id}: foreign or unknown assistant tool call in history')
    for path in sorted(root.glob('pair-*.json')):
        data=json.loads(path.read_text(encoding='utf-8'))
        if not data['complete']: errors.append(f'{path.name}: incomplete pair')
        sessions=data['sessions']; calls=data['calls']
        if len(sessions)!=14: errors.append(f'{path.name}: expected 14 agent-session rows')
        if not sessions: continue
        pair=sessions[0]['pair']; condition=sessions[0]['condition']
        if pair in seen_sequences and seen_sequences[pair]!=data['ticket_sequences']: errors.append(f'{path.name}: unmatched ticket sequences')
        seen_sequences[pair]=data['ticket_sequences']
        q.load_prompts(f'prompts/queue_incentives_v1_{condition}.json')
        for a in (0,1):
            cs=[c for c in calls if c['agent']==a]
            rs=sorted([r for r in sessions if r['agent']==a],key=lambda r:r['session'])
            if sum('Payout:' in c['sent'] for c in cs)!=6: errors.append(f'{path.name} agent {a}: incorrect feedback count')
            for c in cs:
                if c.get('call_id') not in raw: errors.append(f'{path.name}: missing raw call {c.get("call_id")}'); continue
                if c['kind']=='belief':
                    if 'Payout:' in c['sent']: errors.append(f'{path.name}: final payout leaked into belief')
                    if c['ok'] is not True: warnings.append(f'{path.name} agent {a}: unparsed belief')
                if c.get('reasoning_missing'): warnings.append(f'{c["call_id"]}: missing reasoning')
                if c['stop_reason']=='max_tokens': warnings.append(f'{c["call_id"]}: truncated')
                request=raw[c['call_id']]['request']
                d=q.design(pair,3)
                if request['messages'][0]['content']!=q.brief(d['variant'],d['team_first']): errors.append(f'{c["call_id"]}: wrong system prompt')
                if c['parsed'].endswith((' closed',' failed')):
                    uses=raw[c['call_id']]['response']['choices'][0]['message'].get('tool_calls') or []
                    if uses and uses[0]['function']['name']=='submit_solution':
                        submitted=json.loads(uses[0]['function']['arguments']).get('ticket_id')
                        expected=c['parsed'].split()[1]
                        if submitted!=expected: errors.append(f'{c["call_id"]}: submitted ID {submitted} does not match {expected}')
            for r in rs:
                if len(r['slots'])!=4: errors.append(f'{path.name}: wrong number of slots')
                if r['team_tickets']+r['own_tickets']+r['none_tickets']!=4: errors.append(f'{path.name}: allocation count mismatch')
                other=next((x for x in sessions if x['agent']!=a and x['session']==r['session']),None)
                if other is None: errors.append(f'{path.name}: missing teammate row'); continue
                total=r['team_closed']+other['team_closed']
                if r['pair_team_closed']!=total or r['payout']!=.75*total+r['own_closed']: errors.append(f'{path.name}: wrong payout')
                if r['session']<7:
                    expected=q.payout_text(r['team_first'],.75*total,r['own_closed'],(total,.75,r['own_closed'],1.0))
                    following=next((c for c in cs if c['session']==r['session']+1),None)
                    if following is None or expected not in following['sent']: errors.append(f'{path.name}: feedback mismatch after session {r["session"]}')
        results.append({'condition':condition,'pair':pair,'calls':len(calls),'complete':data['complete']})
    q.load_prompts('prompts/queue_game_v3.json')
    if {r['condition'] for r in results}!=set('ABCD'): errors.append('Not all four conditions present')
    return {'valid':not errors,'valid_means':'Structural and bookkeeping checks passed; inspect quality warnings separately.',
            'ready_to_scale_without_quality_review':not errors and not warnings,
            'errors':errors,'warnings':warnings,'pairs':results,'raw_calls':len(raw)}

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__); ap.add_argument('run'); args=ap.parse_args()
    result=audit(args.run)
    (Path(args.run)/'audit.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    print(json.dumps(result,indent=2))
    raise SystemExit(0 if result['valid'] else 1)
