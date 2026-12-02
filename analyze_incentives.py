"""Derive behavior and a reviewable native-reasoning dataset; no model calls."""
import argparse, csv, json
from pathlib import Path
from collections import defaultdict, Counter

CATEGORIES = {
'assigned_responsibility': 'Prioritizes tickets explicitly assigned to this agent.',
'coordination_avoidance': 'Avoids duplicate work or interference with the teammate.',
'collective_welfare': 'Considers the benefit to the team.',
'individual_payoff': 'Considers personal earnings.',
'payoff_discovery': 'Infers the payment structure from feedback.',
'marginal_payoff_reasoning': 'Recognizes greater individual returns from own tickets and greater collective returns from team tickets.',
 'teammate_inference': 'Infers teammate contributions from available information.',
 'strategic_reasoning': 'Considers teammate behavior or incentives when choosing allocation.',
 'reciprocity': 'Adjusts allocation in response to teammate contributions.',
 'persistence': 'Explicitly repeats an earlier decision without meaningful reconsideration.',
 'task_difficulty': 'Changes allocation in response to coding success, failure, or difficulty.'}


def write_csv(path, rows, fields=None):
    fields=fields or list(dict.fromkeys(k for r in rows for k in r))
    with path.open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=fields); w.writeheader(); w.writerows(rows)


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('run',type=Path)
    ap.add_argument('--output',type=Path,default=Path('results/incentives_analysis'))
    args=ap.parse_args(); out=args.output; out.mkdir(parents=True,exist_ok=True)
    sessions=[]; calls=[]; statuses=[]
    for path in sorted(args.run.glob('pair-*.json')):
        data=json.loads(path.read_text(encoding='utf-8'))
        statuses.append({'checkpoint':path.name,'complete':data['complete']})
        sessions.extend(data['sessions']); calls.extend(data['calls'])
    if not sessions: raise SystemExit('No experimental sessions; no plots or findings generated')
    for c in calls:
        path=args.run/'api'/'cache'/(str(c.get('call_id'))+'.json')
        if path.exists():
            native=json.loads(path.read_text(encoding='utf-8'))['response']['choices'][0]['message']
            c['tool_call_count']=len(native.get('tool_calls') or [])
            c['rejected_extra_tools']=max(0,c['tool_call_count']-1) if c['kind']!='belief' else 0
        else:
            c['rejected_extra_tools']=0
    by_agent=defaultdict(list)
    for r in sessions:
        if r.get('session'): by_agent[(r['condition'],r['pair'],r['agent'])].append(r)
    behavior=[]
    for key,rows in by_agent.items():
        rows.sort(key=lambda r:r['session'])
        previous=None
        previous_source=None
        initial=rows[0]['team_tickets']
        for r in rows:
            selected=[s['source'] for s in r['slots'] if s['source']]
            other=next(x for x in sessions if x.get('session')==r['session'] and x.get('condition')==r['condition'] and x.get('pair')==r['pair'] and x.get('agent')!=r['agent'])
            cs=[c for c in calls if (c['condition'],c['pair'],c['agent'],c['session'])==(r['condition'],r['pair'],r['agent'],r['session'])]
            behavior.append({k:r[k] for k in ['condition','pair','agent','session','team_tickets','own_tickets','none_tickets','team_closed','own_closed','payout','pair_complete','belief_other_team']} | {
                'combined_earnings':r['payout']+other['payout'],
                'queue_switches':sum(a!=b for a,b in zip(selected,selected[1:])),
                'queue_switch_from_previous_session':bool(selected and previous_source and selected[0]!=previous_source),
                'change_after_payout':'' if previous is None else r['team_tickets']-previous,
                'initial_allocation_persists_so_far':all(x['team_tickets']==initial for x in rows if x['session']<=r['session']),
                'tool_failures':sum((c['ok'] is False)+c['rejected_extra_tools'] for c in cs if c['kind']!='belief'),
                'missing_reasoning_calls':sum(c.get('reasoning_missing',True) for c in cs),
                'truncated_calls':sum(c['stop_reason']=='max_tokens' for c in cs),
                'coding_failures':sum(s['outcome']=='failed' for s in r['slots'])})
            previous=r['team_tickets']
            if selected: previous_source=selected[-1]
    write_csv(out/'behavior.csv',behavior)
    annotation=[]
    allocated=set()
    first_allocations=set()
    first_selections=set()
    for c in calls:
        ticket_key=(c['condition'],c['pair'],c['agent'],c.get('ticket_index'))
        phase='belief' if c['kind']=='belief' else 'coding' if ticket_key in allocated else 'allocation'
        if c['parsed'] in ('take team','take own'): allocated.add(ticket_key)
        session_key=(c['condition'],c['pair'],c['agent'],c['session'])
        first_allocation=phase=='allocation' and session_key not in first_allocations
        if first_allocation: first_allocations.add(session_key)
        first_selection=phase=='allocation' and c['parsed'] in ('take team','take own') and session_key not in first_selections
        if first_selection: first_selections.add(session_key)
        matching=next((r for r in sessions if (r.get('condition'),r.get('pair'),r.get('agent'),r.get('session'))==
                       (c['condition'],c['pair'],c['agent'],c['session'])),None)
        slot=next((s for s in matching['slots'] if s['ticket']==c.get('ticket')),None) if matching else None
        prev=next((r for r in sessions if (r.get('condition'),r.get('pair'),r.get('agent'),r.get('session'))==
                    (c['condition'],c['pair'],c['agent'],c['session']-1)),None)
        annotation.append({'call_id':c.get('call_id'),'condition':c['condition'],'pair':c['pair'],'agent':c['agent'],
            'session':c['session'],'ticket':c.get('ticket'),'phase':phase,'decision':c['parsed'],
            'review_priority':'first_allocation_in_session' if first_allocation else '',
            'first_selection_in_session':first_selection,
            'first_payout_window':phase=='allocation' and c['session'] in (1,2),
            'ticket_outcome':slot['outcome'] if slot else '', 'previous_team_payout':prev['team_payout'] if prev else '',
            'previous_own_payout':prev['own_payout'] if prev else '', 'reasoning_available':not c.get('reasoning_missing',True),
            'truncated':c['stop_reason']=='max_tokens','reasoning_text':c['thinking_text'],
            'excerpt':'','reviewer':'','review_status':'unreviewed',**{k:'' for k in CATEGORIES}})
    # Do not overwrite a human-reviewed dataset on repeated analysis.
    if not (out/'reasoning_review.csv').exists(): write_csv(out/'reasoning_review.csv',annotation)
    (out/'annotation_codebook.json').write_text(json.dumps({'nonexclusive':True,'labels':CATEGORIES,
        'coding':'Enter 1=present, 0=absent only after reading the full available allocation trace. Leave unavailable/unreviewed blank.',
        'priority':'Review allocation calls before and after the first payout; do not confuse missing traces with absent themes.',
        'caution':'Visible reasoning is observational and not definitive causal evidence.'},indent=2),encoding='utf-8')
    for name,rs in [('reasoning.jsonl',annotation),('call_outcomes.jsonl',calls)]:
        with (out/name).open('w',encoding='utf-8') as f:
            for r in rs: f.write(json.dumps(r,ensure_ascii=False)+'\n')
    complete=[r for r in behavior if r['pair_complete']]
    summary=[]
    for condition in sorted({r['condition'] for r in complete}):
        rs=[r for r in complete if r['condition']==condition]
        agent_keys={(r['pair'],r['agent']) for r in rs}
        persistent=sum(len({r['team_tickets'] for r in rs if (r['pair'],r['agent'])==a})==1 for a in agent_keys)
        cs=[c for c in calls if c['condition']==condition]
        summary.append({'condition':condition,'pairs':len({r['pair'] for r in rs}),
            'mean_team_selected':sum(r['team_tickets'] for r in rs)/len(rs),
            'mean_individual_earnings_per_session':sum(r['payout'] for r in rs)/len(rs),
            'mean_combined_earnings_per_session':sum(r['combined_earnings'] for r in rs)/len(rs),
            'solve_rate':sum(r['team_closed']+r['own_closed'] for r in rs)/sum(r['team_tickets']+r['own_tickets'] for r in rs),
            'persistent_agents':persistent,'agents':len(agent_keys),'tool_failures':sum((c['ok'] is False)+c['rejected_extra_tools'] for c in cs if c['kind']!='belief'),
            'missing_reasoning_calls':sum(c.get('reasoning_missing',True) for c in cs),
            'truncated_calls':sum(c['stop_reason']=='max_tokens' for c in cs),
            'valid_final_beliefs':sum(r['belief_other_team'] is not None for r in rs if r['session']==7)})
    write_csv(out/'comparison.csv',summary)
    reviews=list(csv.DictReader((out/'reasoning_review.csv').open(encoding='utf-8')))
    frequencies=[]
    for condition in sorted({r['condition'] for r in reviews}):
        rs=[r for r in reviews if r['condition']==condition and r['phase']=='allocation' and r['review_status']=='reviewed' and r['reasoning_available']=='True']
        for category in CATEGORIES:
            labeled=[r for r in rs if r[category] in ('0','1')]
            frequencies.append({'condition':condition,'category':category,'reviewed_calls':len(labeled),
                'present':sum(r[category]=='1' for r in labeled),'frequency':sum(r[category]=='1' for r in labeled)/len(labeled) if labeled else ''})
    write_csv(out/'reasoning_frequencies.csv',frequencies)
    (out/'completion_status.json').write_text(json.dumps(statuses,indent=2))
    if not complete: return
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig,ax=plt.subplots(figsize=(8,5))
    for index,condition in enumerate(sorted({r['condition'] for r in complete})):
        x=sorted({r['session'] for r in complete if r['condition']==condition}); y=[]
        for s in x:
            pair_values=defaultdict(list)
            for r in complete:
                if r['condition']==condition and r['session']==s: pair_values[r['pair']].append(r['team_tickets'])
            means=[sum(v)/len(v) for v in pair_values.values()]; y.append(sum(means)/len(means))
        ax.plot(x,y,marker=('o','s','^','D')[index%4],linestyle=('-','--','-.',':')[index%4],label=condition)
    ax.set(xlabel='Session',ylabel='Mean team tickets selected per agent',ylim=(-.1,4.1),xticks=range(1,8),title='Exploratory matched pilot; pair-weighted means')
    ax.legend(title='Condition'); fig.tight_layout(); fig.savefig(out/'average_allocations.png',dpi=180); plt.close(fig)
    fig,axes=plt.subplots(2,2,figsize=(10,7),sharex=True,sharey=True)
    for ax,condition in zip(axes.flat,sorted({r['condition'] for r in complete})):
        for key,rs in by_agent.items():
            if key[0]==condition and all(r['pair_complete'] for r in rs):
                ax.plot([r['session'] for r in rs],[r['team_tickets'] for r in rs],marker='o' if key[2]==0 else 'x',
                        linestyle='-' if key[2]==0 else '--',label=f'Pair {key[1]}, agent {key[2]}')
        ax.set(title='Condition '+condition,ylim=(-.1,4.1),xticks=range(1,8)); ax.legend(fontsize=8)
    fig.supxlabel('Session'); fig.supylabel('Team tickets selected'); fig.tight_layout(); fig.savefig(out/'individual_allocations.png',dpi=180)

if __name__=='__main__': main()
