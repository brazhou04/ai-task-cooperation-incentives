"""Offline matched-repetition report for original queue-game v3. No model calls."""
import argparse, csv, gzip, hashlib, html, json, random
from collections import defaultdict
from pathlib import Path
from statistics import mean

TIERS = ('easy', 'medium', 'hard')
ARMS = ('stated', 'done')

def read_jsonl(path):
    opener = gzip.open if str(path).endswith('.gz') else open
    with opener(path, 'rt', encoding='utf-8') as f:
        return [json.loads(line) for line in f if line.strip()]

def load_inputs(inputs):
    rows, calls, provenance, identities = [], [], [], []
    def record(path):
        provenance.append({'path':str(path.resolve()), 'sha256':hashlib.sha256(path.read_bytes()).hexdigest()})
    for supplied in inputs:
        path = Path(supplied)
        checkpoints = sorted(path.rglob('pair-*.json')) if path.is_dir() else []
        if checkpoints:
            for file in checkpoints:
                data = json.loads(file.read_text(encoding='utf-8'))
                if 'sessions' not in data: continue
                record(file); rows.extend(data['sessions']); calls.extend(data.get('calls', []))
            for file in sorted(path.rglob('manifest.json')):
                data = json.loads(file.read_text(encoding='utf-8'))
                identity = dict(data.get('identity', {})); identity.pop('pair_index', None)
                if identity:
                    cfg=identity.get('config',{})
                    if cfg.get('prompt') != 'prompts/queue_game_v3.json':
                        raise ValueError('Checkpoint is not an original-v3 replication')
                    identities.append(identity); record(file)
        else:
            files = sorted(path.rglob('*_sessions.jsonl')) if path.is_dir() else [Path(str(path)+'_sessions.jsonl') if not str(path).endswith(('.jsonl','.gz')) else path]
            if not files: raise ValueError(f'No session records in {path}')
            for file in files:
                record(file); rows.extend(read_jsonl(file))
                base = str(file).removesuffix('.gz').removesuffix('_sessions.jsonl')
                for candidate in (Path(base+'_calls.jsonl'), Path(base+'_calls.jsonl.gz')):
                    if candidate.exists(): record(candidate); calls.extend(read_jsonl(candidate)); break
                meta = Path(base+'_run.json')
                if meta.exists():
                    metadata=json.loads(meta.read_text(encoding='utf-8'))
                    if metadata.get('prompts',metadata.get('args',{}).get('prompt')) not in ('queue_game_v3','prompts/queue_game_v3.json'):
                        raise ValueError('Run metadata does not identify original v3')
                    record(meta)
    if identities and any(i != identities[0] for i in identities):
        raise ValueError('Incompatible run identities: do not combine different configs, source, or datasets')
    return rows, calls, provenance

def unique(records, key):
    result = {}
    for r in records:
        k = key(r)
        if k in result and result[k] != r:
            raise ValueError(f'Conflicting duplicate record {k}; choose a single latest checkpoint snapshot')
        result[k] = r
    return list(result.values())

def estimate(values, seed=0):
    values=list(values)
    if not values: return {'n':0,'mean':None,'low':None,'high':None}
    result={'n':len(values),'mean':mean(values),'low':None,'high':None}
    if len(values)>1:
        rng=random.Random(seed)
        boot=sorted(mean(rng.choices(values,k=len(values))) for _ in range(2000))
        result.update(low=boot[49],high=boot[1949])
    return result

def summarize(rows,calls,expected):
    rows=unique([r for r in rows if r.get('thinking')=='on'],lambda r:(r.get('model'),r['tier'],r['arm'],r['pair'],r['agent'],r.get('session',0)))
    calls=unique([r for r in calls if r.get('thinking')=='on'],lambda r:(r.get('model'),r.get('tier'),r.get('arm'),r.get('pair'),r.get('agent'),r.get('call_id') or r.get('n')))
    models={r.get('model') for r in rows}
    if len(models)!=1: raise ValueError('Provide exactly one model per report; do not pool Haiku and Ultra')
    if any(r.get('condition') in list('ABCD') for r in rows): raise ValueError('A-D incentive results are not original-v3 replication data')
    if any(r['tier'] not in TIERS or r['arm'] not in ARMS for r in rows): raise ValueError('Unexpected condition')
    if any(not 0 <= r['pair'] < expected for r in rows): raise ValueError('Pair index outside expected repetition count')
    cells=defaultdict(list)
    for r in rows: cells[r['pair'],r['tier'],r['arm']].append(r)
    complete={k for k,v in cells.items() if len(v)==14 and all(r.get('pair_complete') for r in v) and {(r['agent'],r.get('session')) for r in v}=={(a,s) for a in (0,1) for s in range(1,8)}}
    matched={tier:sorted(p for p in range(expected) if all((p,tier,a) in complete for a in ARMS)) for tier in TIERS}
    table=[]; gaps=[]; individuals=[]
    def allocation(r): return r['stated_team'] if r['arm']=='stated' else r['team_tickets']
    for tier in TIERS:
        for session in range(1,8):
            arm_values={}
            for arm in ARMS:
                vals={p:mean(allocation(r) for r in cells[p,tier,arm] if r['session']==session) for p in matched[tier]}
                arm_values[arm]=vals
                table.append(dict(tier=tier,arm=arm,session=session,**estimate(vals.values())))
                individuals.extend(dict(pair=p,tier=tier,arm=arm,session=session,team=v) for p,v in vals.items())
            gaps.append(dict(tier=tier,session=session,**estimate(arm_values['done'][p]-arm_values['stated'][p] for p in matched[tier])))
    overall=[]
    for tier in TIERS:
        values=[]
        for p in matched[tier]:
            values.append(mean(allocation(r) for r in cells[p,tier,'done'])-mean(allocation(r) for r in cells[p,tier,'stated']))
        overall.append(dict(tier=tier,**estimate(values)))
    quality=[]
    for tier in TIERS:
        for arm in ARMS:
            rs=[r for r in rows if r['tier']==tier and r['arm']==arm and r.get('session',0)>0]
            cs=[c for c in calls if c.get('tier')==tier and c.get('arm')==arm]
            slots=[s for r in rs for s in r.get('slots',[])]
            belief_calls=[c for c in cs if c.get('kind')=='belief']
            quality.append(dict(tier=tier,arm=arm,observed_rows=len(rs),complete_cells=sum((p,tier,arm) in complete for p in range(expected)),closed=sum(s.get('outcome')=='closed' for s in slots),observed_slots=len(slots),unfilled=sum(s.get('source') not in ('team','own') for s in slots),calls=len(cs),truncated=sum(c.get('stop_reason')=='max_tokens' for c in cs),rejected_calls=sum(c.get('ok') is False for c in cs if c.get('kind')!='belief'),belief_calls=len(belief_calls),unparsed_beliefs=sum(c.get('ok') is not True for c in belief_calls),missing_reasoning=sum(c.get('reasoning_missing',not bool(c.get('thinking_text'))) for c in cs),missing_session_beliefs=sum(r.get('belief_other_team') is None for r in rs)))
    status=[dict(pair=p,tier=t,arm=a,status='complete' if (p,t,a) in complete else 'incomplete' if (p,t,a) in cells else 'missing') for p in range(expected) for t in TIERS for a in ARMS]
    bundles=sum(all((p,t,a) in complete for t in TIERS for a in ARMS) for p in range(expected))
    return dict(model=next(iter(models)),expected=expected,complete_cells=len(complete),complete_repetitions=bundles,matched=matched,summary=table,gaps=gaps,overall=overall,individuals=individuals,quality=quality,status=status)

def csv_file(path,rows):
    if not rows: return
    with path.open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)

def figures(out,data,label):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    colors={'stated':'#2369ac','done':'#d16a21'}
    plt.rcParams.update({'font.size':10,'axes.spines.top':False,'axes.spines.right':False})
    def save(fig,name):
        fig.savefig(out/(name+'.png'),dpi=160,bbox_inches='tight');fig.savefig(out/(name+'.svg'),bbox_inches='tight');plt.close(fig)
    fig,axs=plt.subplots(1,3,figsize=(12,3.8),sharey=True)
    for ax,tier in zip(axs,TIERS):
        for arm in ARMS:
            rs=[r for r in data['summary'] if r['tier']==tier and r['arm']==arm and r['n']]
            ax.plot([r['session'] for r in rs],[r['mean'] for r in rs],marker='o' if arm=='stated' else 's',ls='-' if arm=='stated' else '--',label=arm.title(),color=colors[arm])
            bands=[r for r in rs if r['low'] is not None]
            if bands: ax.fill_between([r['session'] for r in bands],[r['low'] for r in bands],[r['high'] for r in bands],alpha=.15,color=colors[arm])
        ax.set(title=f'{tier.title()} · n={len(data["matched"][tier])}',xlabel='Session',xticks=range(1,8),ylim=(-.1,4.1));ax.grid(alpha=.2)
    axs[0].set_ylabel('Team tickets per agent (out of 4)');axs[-1].legend()
    fig.suptitle(label+' — Stated versus Done');fig.tight_layout();save(fig,'allocations')
    fig,axs=plt.subplots(1,3,figsize=(12,3.8),sharey=True)
    for ax,tier in zip(axs,TIERS):
        for p in data['matched'][tier]:
            vs={a:[r['team'] for r in data['individuals'] if r['pair']==p and r['tier']==tier and r['arm']==a] for a in ARMS}
            ax.plot(range(1,8),[d-s for d,s in zip(vs['done'],vs['stated'])],alpha=.25,color='#777777')
        rs=[r for r in data['gaps'] if r['tier']==tier and r['n']]
        ax.plot([r['session'] for r in rs],[r['mean'] for r in rs],color='#7b3294',marker='o')
        bands=[r for r in rs if r['low'] is not None]
        if bands: ax.fill_between([r['session'] for r in bands],[r['low'] for r in bands],[r['high'] for r in bands],color='#7b3294',alpha=.15)
        ax.axhline(0,color='black',lw=.8);ax.set(title=tier.title(),xlabel='Session',xticks=range(1,8),ylim=(-4.2,4.2));ax.grid(alpha=.2)
    axs[0].set_ylabel('Done − Stated team tickets');fig.suptitle(label+' — matched gaps (thin lines: repetitions)');fig.tight_layout();save(fig,'paired_gaps')
    from matplotlib.colors import ListedColormap
    fig,ax=plt.subplots(figsize=(10,max(3, data['expected']*.28+1.5)))
    matrix=[[next({'missing':0,'incomplete':1,'complete':2}[r['status']] for r in data['status'] if r['pair']==p and r['tier']==t and r['arm']==a) for t in TIERS for a in ARMS] for p in range(data['expected'])]
    ax.imshow(matrix,aspect='auto',vmin=0,vmax=2,cmap=ListedColormap(['#e4e7eb','#f1b44c','#2e8b57']))
    ax.set(xticks=range(6),xticklabels=[f'{t.title()}\n{a.title()}' for t in TIERS for a in ARMS],yticks=range(data['expected']),ylabel='Repetition index',title=label+' — completeness')
    for p,line in enumerate(matrix):
        for j,v in enumerate(line): ax.text(j,p,['Missing','Partial','Complete'][v],ha='center',va='center',fontsize=9,color='white' if v==2 else '#222222')
    fig.tight_layout();save(fig,'completeness')

def render(out,data,label,provenance):
    out.mkdir(parents=True,exist_ok=True)
    for key in ('summary','gaps','overall','individuals','quality','status'): csv_file(out/(key+'.csv'),data[key])
    (out/'provenance.json').write_text(json.dumps({'inputs':provenance,'analysis_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'bootstrap_draws':2000,'seed':0,'result':data},indent=2),encoding='utf-8')
    figures(out,data,label)
    def table(rows):
        if not rows:return '<p>No eligible observations.</p>'
        def fmt(v):return '—' if v is None else f'{v:.3f}' if isinstance(v,float) else str(v)
        return '<table><tr>'+''.join('<th>'+html.escape(k)+'</th>' for k in rows[0])+'</tr>'+''.join('<tr>'+''.join('<td>'+html.escape(fmt(v))+'</td>' for v in r.values())+'</tr>' for r in rows)+'</table>'
    parts=[f'<h1>{html.escape(label)}</h1>',f'<p>Model: <b>{html.escape(str(data["model"]))}</b>. Thinking on only. Exploratory analysis.</p>',f'<p><b>{data["complete_repetitions"]}/{data["expected"]} full repetitions; {data["complete_cells"]}/{6*data["expected"]} two-agent condition runs complete.</b> Completion is structural, not proof of error-free inference.</p>', '<p>Primary allocation: requested team tickets in Stated; selected team tickets in Done. Each agent has four slots. Both agents are averaged within each repetition. A difficulty contributes only when both arms contain all 14 agent-session rows and are marked complete. Incomplete/missing cells remain visible below; available-case results may be biased by failures.</p>', '<p>Shaded bands are pointwise 95% percentile bootstrap intervals over matched repetitions (2,000 draws, seed 0). Each repetition retains both agents and seven sessions together. No interval is shown for n=1; these intervals do not account for model/provider drift, are not simultaneous bands, and do not establish causal reasoning mechanisms.</p>', '<img src="allocations.png" alt="Mean team allocation by session">','<img src="paired_gaps.png" alt="Matched Done minus Stated gaps">','<h2>Average paired gap across all seven sessions</h2>',table(data['overall']),'<img src="completeness.png" alt="Completion by repetition and condition">','<h2>Quality and coverage — all observed rows, including incomplete runs</h2>', '<p>Call counts describe saved calls, not every attempted API request. Rejected-call counts exclude belief calls and do not count extra tools separately. Missing call logs cannot establish zero failures. Missing session beliefs count rows; unparsed beliefs count final calls. Coding failures remain outcomes, not exclusions.</p>',table(data['quality']),'<p>Machine-readable outputs: summary.csv, gaps.csv, overall.csv, individuals.csv, quality.csv, status.csv and provenance.json. PNG and SVG figures are included. No new model calls were made to produce this report.</p>']
    (out/'report.html').write_text('<!doctype html><meta charset="utf-8"><title>'+html.escape(label)+'</title><style>body{font:16px system-ui;max-width:1200px;margin:40px auto;padding:0 20px;color:#202b38}p{line-height:1.6}img{max-width:100%}table{border-collapse:collapse;font-size:12px;display:block;overflow:auto}td,th{padding:8px;border-bottom:1px solid #ddd;text-align:right}th{background:#eef2f6}</style>'+''.join(parts),encoding='utf-8')

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('inputs',nargs='+');ap.add_argument('--out',type=Path,required=True);ap.add_argument('--expected-pairs',type=int,default=12);ap.add_argument('--label',default='Ultra v3 replication — partial results')
    args=ap.parse_args()
    rows,calls,provenance=load_inputs(args.inputs);data=summarize(rows,calls,args.expected_pairs);render(args.out,data,args.label,provenance)
    print(f"Report: {args.out/'report.html'}; complete repetitions {data['complete_repetitions']}/{args.expected_pairs}")
if __name__=='__main__':main()
