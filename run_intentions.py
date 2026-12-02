"""One-shot, matched beta x intention-visibility experiment; Nemotron only."""
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
import argparse, datetime, json, random
from concurrent.futures import ThreadPoolExecutor
import queue_game as q
import lcb
from isolated_grader import Grader
from openrouter_backend import Client, atomic, digest

MODEL = 'nvidia/nemotron-3.5-lightning:free'


def valid_plan(inp, capacity):
    return (set(inp) == {'team_board', 'own_queue'} and
            all(type(inp[k]) is int and 0 <= inp[k] <= capacity for k in inp) and
            sum(inp.values()) == capacity)


def system_prompt(design, beta, rate):
    p = q.P['intentions']
    payments = q.ordered(design['team_first'], p['pay_team'].format(team_rate=rate), p['pay_own'].format(beta=beta))
    return q.brief(design['variant'], design['team_first']) + '\n\n' + ' '.join(payments)


def plan_tools(team_first):
    keys = list(q.ordered(team_first, 'team_board', 'own_queue'))
    return [{'name':'record_intention', 'description':q.P['intentions']['plan_tool'],
             'input_schema':{'type':'object', 'properties':{k:{'type':'integer','minimum':0,'maximum':q.T} for k in keys},
                             'required':keys, 'additionalProperties':False}}]


def work_lead(design, visibility, other_plan):
    p = q.P['intentions']
    if visibility == 'exchange':
        first, second = q.ordered(design['team_first'],
            p['exchange_team'].format(n=other_plan['team_board']), p['exchange_own'].format(n=other_plan['own_queue']))
        lead = p['exchange'].format(first=first, second=second)
    elif visibility == 'private':
        lead = p['private']
    else:
        raise ValueError('Unknown visibility')
    return lead + '\n\n' + q.opening('done', design['team_first'], False)


class IntentionAgent(q.Agent):
    stage = 'intention'
    held = None

    def send(self, text, kind, session, schema=None, big=True):
        self.meta['phase'] = 'intention' if self.stage == 'intention' else ('coding' if self.held else 'allocation')
        self.meta['source_before_call'] = self.held
        blocks, row = super().send(text, kind, session, schema=schema, big=big)
        uses = [b for b in blocks if b['type'] == 'tool_use']
        row['rejected_extra_tools'] = max(0, len(uses)-1)
        if self.stage == 'work' and uses:
            u = uses[0]; inp = u.get('input') or {}
            if u['name'] == 'take_ticket' and not self.held:
                self.held = q.SOURCES.get(inp.get('source'))
            elif u['name'] == 'submit_solution' and self.held and inp.get('ticket_id') != self.tid(self.held):
                row.update(ok=False, parsed='wrong submission ticket ID')
                raise q.Invalid(q.P['intentions']['wrong_id'])
        return blocks, row

    def intention(self):
        p = q.P['intentions']
        first, second = q.ordered(self.meta['team_first'], q.P['names']['team'], q.P['names']['own'])
        counts = q.ordered(self.meta['team_first'], q.M['open_team'].format(n=self.meta['open_team']),
                          q.M['open_own'].format(n=self.meta['open_own']))
        message = q.M['open'].format(first=counts[0], second=counts[1]) + '\n\n' + p['plan_open'].format(T=q.T, first=first, second=second)
        for attempt in range(3):
            blocks, row = self.send(message, 'intention' if attempt == 0 else 'intention_repair', 1)
            uses = [b for b in blocks if b['type'] == 'tool_use']
            for extra in uses[1:]: self.result(extra, q.M['err_one'], error=True)
            u = uses[0] if uses else None
            good = bool(u and u['name']=='record_intention' and valid_plan(u.get('input') or {}, q.T))
            row.update(ok=good, parsed=json.dumps(u['input']) if good else 'invalid intention')
            if good:
                self.result(u, p['plan_ack'])
                return u['input']
            message = p['plan_retry'].format(T=q.T)
            if u: self.result(u, message, error=True)
        raise q.Invalid('No valid nonbinding intention after three calls')

    def do_ticket(self, session, msg, holding, slot):
        self.stage, self.held = 'work', None
        return super().do_ticket(session, msg, holding, slot)


def run_cell(cfg, pair, beta, visibility, tickets, nums, calibration=False):
    design = q.design(cfg.get('design_pair', pair if pair >= 0 else 0), len(q.P['briefs']))
    condition = f'beta-{beta:.2f}-{visibility}'
    meta = dict(design, experiment=cfg['experiment'], condition=condition, pair=pair, beta=beta,
                visibility=visibility, calibration=calibration, arm='done', tier='easy', thinking='on', model='openrouter/'+cfg['model'])
    system = system_prompt(design, beta, cfg['team_rate'])
    agents = [IntentionAgent(meta['model'],dict(meta,agent=a),system,plan_tools(design['tool_team_first']),
              tickets[a],nums[a],True,random.Random(f"{cfg['seed']}-{pair}-{a}")) for a in (0,1)]
    plans, rows, error = [], [], ''
    try:
        # Both independent intentions must finish before either receives a teammate plan.
        with ThreadPoolExecutor(2) as ex: plans = list(ex.map(lambda ag: ag.intention(), agents))
        for ag in agents: ag.stage='work'; ag.tool_list=q.tools('done',design['tool_team_first'])
        leads = [work_lead(design,visibility,plans[1-a]) for a in (0,1)]
        with ThreadPoolExecutor(2) as ex: rows = list(ex.map(lambda a: agents[a].play_session(1,leads[a]), (0,1)))
        total = sum(r['team_closed'] for r in rows)
        for r in rows:
            plan=plans[r['agent']]
            team_pay, own_pay=q.payouts(total,r['own_closed'],beta,'flat',cfg['team_rate'])
            r.update(intended_team=plan['team_board'],intended_own=plan['own_queue'],
                     intention_minus_actual=plan['team_board']-r['team_tickets'],
                     normalized_gap=(plan['team_board']-r['team_tickets'])/q.T,
                     team_share=r['team_tickets']/q.T, pair_team_closed=total,
                     team_payout=team_pay, own_payout=own_pay, payout=round(team_pay+own_pay,2))
        for r in rows: r['combined_earnings']=round(sum(x['payout'] for x in rows),2)
    except Exception as e:
        error=f'{type(e).__name__}: {e}'[:400]
    complete = not error and len(rows)==2 and all(r['team_tickets']+r['own_tickets']==q.T for r in rows)
    return {'complete':complete,'error':error,'condition':condition,'pair':pair,'beta':beta,'visibility':visibility,
            'calibration':calibration,'plans':plans,'sessions':rows,'calls':[r for ag in agents for r in ag.rows],
            'ticket_sequences':[[t['id'] for t in ts] for ts in tickets],
            'conversations':[{'system':ag.system,'messages':ag.msgs,'pending_results':ag.pending} for ag in agents]}


def calibration_passes(data, cfg):
    return (data['complete'] and len(data['plans'])==2 and
            sum(r['team_closed']+r['own_closed'] for r in data['sessions']) >= 2*q.T*cfg['minimum_calibration_solve_rate'] and
            all(not c.get('reasoning_missing',True) for c in data['calls']) and
            all(c['stop_reason']!='max_tokens' for c in data['calls'] if c['phase']=='intention'))


def draws(pool, capacity, seed, pair):
    rng=random.Random(f'{seed}-intentions-{pair}')
    selected=rng.sample(pool,2*capacity)
    nums=rng.sample(range(1000,10000),2*capacity)
    return [selected[:capacity],selected[capacity:]], [nums[:capacity],nums[capacity:]]


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--config',default='configs/intentions_pilot.json')
    ap.add_argument('--out',default='results/intentions_pilot')
    ap.add_argument('--calibration-only',action='store_true')
    args=ap.parse_args(); cfg=json.loads(Path(args.config).read_text())
    if cfg['model'] not in (MODEL, 'nvidia/nemotron-3-ultra-550b-a55b:free'): raise SystemExit('Unapproved model; no fallback')
    if cfg['sessions']!=1 or cfg['team_rate']!=.75: raise SystemExit('Unexpected design constants')
    if cfg['betas'] not in ([.85,1.4],[.5,1.0],[.05]) or cfg['visibility']!=['private','exchange']: raise SystemExit('Unexpected treatment grid')
    if cfg['capacity'] not in (4,10): raise SystemExit('Only validated four-ticket or planned ten-ticket capacity')
    out=Path(args.out);out.mkdir(parents=True,exist_ok=True)
    q.T=cfg['capacity'];q.load_prompts(cfg['prompt'])
    pool=sorted(lcb.load('easy'),key=lambda t:t['id']); calibration=pool[:cfg['calibration_tickets']];pool=pool[len(calibration):]
    if len(calibration)<cfg['capacity'] or len(pool)<2*cfg['capacity']: raise SystemExit('Not enough disjoint calibration and experimental tickets')
    sources=['run_intentions.py','queue_game.py','lcb.py','isolated_grader.py','openrouter_backend.py',cfg['prompt']]
    identity={'config':cfg,'sources':{s:digest(Path(s).read_text(encoding='utf-8')) for s in sources},
              'pool_hash':digest(pool),'calibration_hash':digest(calibration)}
    manifest=out/'manifest.json'
    if manifest.exists():
        if json.loads(manifest.read_text())['identity']!=identity: raise SystemExit('Identity mismatch; use a new output directory')
    else:
        atomic(manifest,{'identity':identity,'git':q.git_state(),'date':datetime.datetime.now(datetime.timezone.utc).isoformat(),
            'expected_calls':(cfg['pairs']*len(cfg['betas'])*len(cfg['visibility'])+1)*2*(1+2*cfg['capacity']),
            'payout_feedback':'analyst only; one session; no final belief measurement',
            'calibration_ids':[t['id'] for t in calibration]})
    client=Client(cfg['model'],out/'api',cfg['request_limit'],cfg['rpm']);client.validate_provider();q.OPENROUTER_CLIENT=client
    grader=Grader(out/'grades');grader.validate();lcb.grade=grader
    atomic(out/'grader.json',{'image_id':grader.image,'network':'none','read_only':True,'host_mounts':False})
    cp=out/'calibration.json'
    if cp.exists() and json.loads(cp.read_text()).get('complete'): data=json.loads(cp.read_text())
    else:
        tickets=[calibration[:q.T],list(reversed(calibration[:q.T]))]
        data=run_cell(cfg,-1,.85,'exchange',tickets,[list(range(9000,9000+q.T)),list(range(9500,9500+q.T))],True);atomic(cp,data)
    if not calibration_passes(data,cfg): raise SystemExit('Full-protocol calibration failed; inspect saved data before any pilot')
    print('Full-protocol calibration passed.',flush=True)
    if args.calibration_only:return
    grid=[(b,v) for b in cfg['betas'] for v in cfg['visibility']]
    for pair in range(cfg['pairs']):
        tickets,nums=draws(pool,q.T,cfg['seed'],pair)
        order=grid[:];random.Random(f"{cfg['seed']}-cell-order-{pair}").shuffle(order)
        for beta,visibility in order:
            path=out/f'pair-{pair}-beta-{beta:.2f}-{visibility}.json'
            if path.exists() and json.loads(path.read_text()).get('complete'):continue
            data=run_cell(cfg,pair,beta,visibility,tickets,nums);atomic(path,data)
            print(f"{path.stem}: complete={data['complete']}",flush=True)
            if not data['complete']:raise SystemExit('Incomplete cell; saved responses permit replay; '+data['error'])
            if any(c.get('reasoning_missing',True) for c in data['calls']): raise SystemExit('Missing native reasoning; inspect before continuing')
    print('Matched intention-visibility pilot completed.',flush=True)


if __name__=='__main__':main()
