"""Audit and summarize intention-exchange checkpoints without model calls."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import argparse,csv,json
from collections import defaultdict
import queue_game as q
from run_intentions import valid_plan,work_lead,system_prompt


def write_csv(path,rows):
    fields=list(dict.fromkeys(k for r in rows for k in r))
    with path.open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows)


def token_totals(calls):
    result={}
    for source in ('team','own'):
        rs=[c for c in calls if c['phase']=='coding' and c.get('source_before_call')==source]
        values=[((c.get('native_usage') or {}).get('completion_tokens_details') or {}).get('reasoning_tokens') for c in rs]
        result[source+'_coding_output_tokens']=sum(c['tokens_out'] for c in rs)
        result[source+'_coding_reasoning_tokens']=sum(values) if all(v is not None for v in values) else None
        result[source+'_coding_calls']=len(rs)
    total=result['team_coding_output_tokens']+result['own_coding_output_tokens']
    result['team_coding_output_share']=result['team_coding_output_tokens']/total if total else None
    rvals=[result[s+'_coding_reasoning_tokens'] for s in ('team','own')]
    result['team_coding_reasoning_share']=rvals[0]/sum(rvals) if all(v is not None for v in rvals) and sum(rvals) else None
    return result


def audit(root,cells,cfg):
    errors=[];warnings=[];sequences={};owners={}
    raw={p.stem:json.loads(p.read_text(encoding='utf-8')) for p in (root/'api/cache').glob('*.json')}
    for cid,r in raw.items():
        response=r['response'];request=r['request'];owner=tuple(r['context'].get(k) for k in ('condition','pair','agent'))
        if response.get('model')!=cfg['model'] or response.get('usage',{}).get('cost')!=0:errors.append(cid+': model/cost mismatch')
        if request['provider']['max_price']!={'prompt':0,'completion':0} or request['provider']['allow_fallbacks']:errors.append(cid+': provider controls changed')
        if not request['reasoning']['enabled']:errors.append(cid+': reasoning disabled')
        for t in response['choices'][0]['message'].get('tool_calls') or []:owners[t['id']]=owner
    for cid,r in raw.items():
        owner=tuple(r['context'].get(k) for k in ('condition','pair','agent'))
        for m in r['request']['messages']:
            for t in m.get('tool_calls') or []:
                if owners.get(t['id'])!=owner:errors.append(cid+': foreign tool history')
    expected={(p,b,v) for p in range(cfg['pairs']) for b in cfg['betas'] for v in cfg['visibility']}
    if {(x['pair'],x['beta'],x['visibility']) for x in cells}!=expected:errors.append('Missing or unexpected factorial cells')
    for x in cells:
        label=f"{x['pair']} {x['condition']}"
        if not x['complete'] or len(x['sessions'])!=2 or len(x['plans'])!=2:errors.append(label+': incomplete');continue
        if not all(valid_plan(p,q.T) for p in x['plans']):errors.append(label+': invalid intentions')
        pair=x['pair']
        if pair in sequences and sequences[pair]!=x['ticket_sequences']:errors.append(label+': unmatched tickets')
        sequences[pair]=x['ticket_sequences']
        if set(x['ticket_sequences'][0]) & set(x['ticket_sequences'][1]):errors.append(label+': agents share experimental tickets')
        design=q.design(cfg.get('design_pair',pair),len(q.P['briefs']))
        plan_times=[];work_times=[]
        for a in (0,1):
            cs=[c for c in x['calls'] if c['agent']==a]
            intended=x['plans'][a]
            rs=[r for r in x['sessions'] if r['agent']==a]
            if len(rs)!=1:errors.append(label+': agent record missing');continue
            r=rs[0]
            if len(r['slots'])!=q.T or r['team_tickets']+r['own_tickets']!=q.T:errors.append(label+': missing ticket choices')
            total=sum(s['team_closed'] for s in x['sessions'])
            if r['payout']!=round(cfg['team_rate']*total+x['beta']*r['own_closed'],2):errors.append(label+': payout mismatch')
            if r['intention_minus_actual']!=intended['team_board']-r['team_tickets']:errors.append(label+': gap mismatch')
            first_work=next((c for c in cs if c['phase']!='intention'),None)
            lead=work_lead(design,x['visibility'],x['plans'][1-a])
            if first_work is None or lead not in first_work['sent']:errors.append(label+': visibility message mismatch')
            if x['conversations'][a]['system']!=system_prompt(design,x['beta'],cfg['team_rate']):errors.append(label+': prompt mismatch')
            for c in cs:
                record=raw.get(c.get('call_id'))
                if record is None:errors.append(label+': raw call absent');continue
                (plan_times if c['phase']=='intention' else work_times).append(record['time'])
                if c['phase']=='intention' and 'The other agent recorded' in c['sent']:errors.append(label+': premature disclosure')
                if x['visibility']=='private' and 'The other agent recorded' in c['sent']:errors.append(label+': private disclosure')
                if 'Payout:' in c['sent'] or c['kind']=='belief':errors.append(label+': unexpected feedback or belief call')
                if c.get('reasoning_missing'):warnings.append(label+': missing native reasoning')
                if c['stop_reason']=='max_tokens':warnings.append(label+': truncated '+c['phase'])
        if plan_times and work_times and max(plan_times)>min(work_times):errors.append(label+': work before both plans completed')
    return {'valid':not errors,'errors':errors,'warnings':warnings,'raw_responses':len(raw),
            'reported_cost':sum(r['response'].get('usage',{}).get('cost',0) or 0 for r in raw.values()),
            'ready_for_scale':False,'scale_note':'One-pair exploratory feasibility pilot; inspect traces and quality before expansion.'}


def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('run',type=Path);ap.add_argument('--output',type=Path,default=Path('results/intentions_analysis'))
    args=ap.parse_args();out=args.output;out.mkdir(parents=True,exist_ok=True)
    cfg=json.loads((args.run/'manifest.json').read_text())['identity']['config'];q.T=cfg['capacity'];q.load_prompts(cfg['prompt'])
    cells=[json.loads(p.read_text(encoding='utf-8')) for p in sorted(args.run.glob('pair-*.json'))]
    result=audit(args.run,cells,cfg);(out/'audit.json').write_text(json.dumps(result,indent=2))
    behavior=[];calls=[];reasoning=[]
    for x in cells:
        calls.extend(x['calls'])
        for r in x['sessions']:
            cs=[c for c in x['calls'] if c['agent']==r['agent']]
            behavior.append({k:r[k] for k in ('condition','pair','agent','beta','visibility','intended_team','team_tickets','own_tickets','team_closed','own_closed','payout','combined_earnings','intention_minus_actual','normalized_gap','team_share')} |
                {'complete':x['complete'],'calls':len(cs),'truncated_calls':sum(c['stop_reason']=='max_tokens' for c in cs),
                 'protocol_failures':sum((c['ok'] is False)+c.get('rejected_extra_tools',0) for c in cs),
                 'missing_reasoning_calls':sum(c.get('reasoning_missing',True) for c in cs),**token_totals(cs)})
        for c in x['calls']:
            reasoning.append({k:c.get(k) for k in ('call_id','condition','pair','agent','beta','visibility','phase','source_before_call','ticket','ticket_index','parsed','thinking_text','reasoning_metadata','reasoning_missing','stop_reason','native_usage')} |
                {'review_status':'unreviewed','excerpt':'','reviewer':'','personal_payoff':'','collective_payoff':'','teammate_expectation':'','intention_revision':'','accounting_confusion':''})
    write_csv(out/'behavior.csv',behavior)
    if not (out/'reasoning_review.csv').exists():write_csv(out/'reasoning_review.csv',reasoning)
    for name,rows in [('call_outcomes.jsonl',calls),('reasoning.jsonl',reasoning)]:
        with (out/name).open('w',encoding='utf-8') as f:
            for r in rows:f.write(json.dumps(r,ensure_ascii=False)+'\n')
    groups=defaultdict(list)
    for r in behavior:
        if r['complete']:groups[r['condition']].append(r)
    summary=[]
    for condition,rows in sorted(groups.items()):
        summary.append({'condition':condition,'pairs':len({r['pair'] for r in rows}),'agents':len(rows),
            **{'mean_'+k:sum(r[k] for r in rows)/len(rows) for k in ('intended_team','team_tickets','intention_minus_actual','payout','combined_earnings')},
            'solve_rate':sum(r['team_closed']+r['own_closed'] for r in rows)/(len(rows)*q.T),
            'truncated_calls':sum(r['truncated_calls'] for r in rows),'protocol_failures':sum(r['protocol_failures'] for r in rows)})
    write_csv(out/'comparison.csv',summary)
    # Compute contrasts on pair means, never treating tickets as replicates.
    pair_means={}
    metrics=('intended_team','team_tickets','intention_minus_actual','payout')
    for pair in sorted({r['pair'] for r in behavior}):
        for beta in cfg['betas']:
            for visibility in cfg['visibility']:
                rs=[r for r in behavior if r['complete'] and (r['pair'],r['beta'],r['visibility'])==(pair,beta,visibility)]
                if len(rs)==2:pair_means[(pair,beta,visibility)]={k:sum(r[k] for r in rs)/2 for k in metrics}
    contrasts=[]
    for pair in sorted({k[0] for k in pair_means}):
        if len(cfg['betas']) == 2:
            low,high=cfg['betas']
            for v in cfg['visibility']:
                a,b=pair_means.get((pair,low,v)),pair_means.get((pair,high,v))
                if a is not None and b is not None:contrasts.append({'pair':pair,'contrast':'high_beta_minus_low_beta','within':v,**{k:b[k]-a[k] for k in metrics}})
        for beta in cfg['betas']:
            a,b=pair_means.get((pair,beta,'private')),pair_means.get((pair,beta,'exchange'))
            if a is not None and b is not None:contrasts.append({'pair':pair,'contrast':'exchange_minus_private','within':beta,**{k:b[k]-a[k] for k in metrics}})
    write_csv(out/'paired_contrasts.csv',contrasts)
    if summary:
        import matplotlib
        matplotlib.use('Agg')
        import matplotlib.pyplot as plt
        fig,axes=plt.subplots(1,2,figsize=(11,4),sharey=True)
        for ax,v in zip(axes,cfg['visibility']):
            rs=[r for r in summary if r['condition'].endswith('-'+v)];xs=list(range(len(rs)))
            ax.bar([x-.18 for x in xs],[r['mean_intended_team'] for r in rs],width=.36,label='Intended')
            ax.bar([x+.18 for x in xs],[r['mean_team_tickets'] for r in rs],width=.36,label='Selected')
            ax.set(xticks=xs,xticklabels=[r['condition'].split('-')[1] for r in rs],xlabel='Private reward ($)',title=v.capitalize(),ylim=(0,q.T+.3));ax.legend()
        axes[0].set_ylabel('Mean team tickets per agent');fig.suptitle('Exploratory intentions pilot; one session per condition');fig.tight_layout();fig.savefig(out/'intended_vs_selected.png',dpi=180);plt.close(fig)
    print(json.dumps(result,indent=2));raise SystemExit(0 if result['valid'] else 1)


if __name__=='__main__':main()
