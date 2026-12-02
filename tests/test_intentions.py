"""Offline protocol tests: no network and no execution of model-generated code."""
import json,sys,unittest,tempfile,time
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import queue_game as q
import run_intentions as it
from analyze_intentions import token_totals,audit
from openrouter_backend import digest,messages_for


def reply(model,system,msgs,thinking,tools,**kwargs):
    c=kwargs['context'];a=c['agent'];phase=c['phase']
    if phase=='intention':name,inp='record_intention',{'team_board':2,'own_queue':2}
    elif phase=='allocation':name,inp='take_ticket',{'source':'own_queue' if a==0 else 'team_board'}
    else:
        text='\n'.join(b.get('content','') for b in msgs[-1]['content'] if b['type']=='tool_result')
        tid=next(line.split()[0] for line in text.splitlines() if line.startswith(('Q-','T-')))
        name,inp='submit_solution',{'ticket_id':tid,'code':'not executed'}
    return {'content':[{'type':'thinking','thinking':'offline fixture'},{'type':'tool_use','name':name,'id':f'{c["condition"]}-{a}-{c["call_number"]}','input':inp}],
            'usage':{'input_tokens':10,'output_tokens':12},'stop_reason':'tool_calls','call_id':f'{a}-{c["call_number"]}',
            'reasoning_missing':False,'native_usage':{'completion_tokens_details':{'reasoning_tokens':8}},'provider':'fixture'}


class Intentions(unittest.TestCase):
    def setUp(self):
        self.oldT=q.T;q.T=4;q.load_prompts('prompts/queue_intentions_v1.json')
        self.cfg=json.loads(Path('configs/intentions_pilot.json').read_text())
        self.tickets=[[{'id':f'{a}/{i}','task':'task','starter':'class Solution: pass'} for i in range(4)] for a in (0,1)]
        self.nums=[list(range(1000,1004)),list(range(2000,2004))]
    def tearDown(self):q.T=self.oldT;q.load_prompts('prompts/queue_game_v3.json')
    def test_plan_rejects_coercion_and_wrong_totals(self):
        for p in ({'team_board':True,'own_queue':3},{'team_board':'2','own_queue':2},{'team_board':3,'own_queue':3},{'team_board':-1,'own_queue':5}):self.assertFalse(it.valid_plan(p,4))
        self.assertTrue(it.valid_plan({'team_board':2,'own_queue':2},4))
    def test_free_choice_after_plan_and_visibility_only_after_both_plans(self):
        for v in ('private','exchange'):
            seen=[]
            def recording(*args,**kw):seen.append(dict(kw['context']));return reply(*args,**kw)
            with patch('queue_game.call',side_effect=recording),patch.object(it.IntentionAgent,'grade',return_value=True):
                data=it.run_cell(self.cfg,0,1.4,v,self.tickets,self.nums)
            self.assertTrue(data['complete'],data['error']);self.assertEqual([r['team_tickets'] for r in data['sessions']],[0,4])
            self.assertEqual([r['intention_minus_actual'] for r in data['sessions']],[2,-2])
            self.assertEqual([r['payout'] for r in data['sessions']],[8.6,3.0])
            self.assertEqual([c['phase'] for c in seen[:2]],['intention','intention'])
            for a in (0,1):
                cs=[c for c in data['calls'] if c['agent']==a];work=next(c for c in cs if c['phase']=='allocation')
                self.assertEqual('The other agent recorded' in work['sent'],v=='exchange')
                self.assertNotIn('The other agent recorded',cs[0]['sent']);self.assertNotIn('Payout:',str(cs))
                self.assertEqual(sum(c['phase']=='coding' for c in cs),4)
    def test_configured_ultra_is_used_without_changing_payoff_prompts(self):
        cfg=json.loads(Path('configs/intentions_ultra.json').read_text())
        q.load_prompts(cfg['prompt']);seen=[]
        def recording(model,*args,**kw):
            seen.append(model);return reply(model,*args,**kw)
        with patch('queue_game.call',side_effect=recording),patch.object(it.IntentionAgent,'grade',return_value=True):
            data=it.run_cell(cfg,0,.5,'private',self.tickets,self.nums)
        self.assertTrue(data['complete'],data['error'])
        self.assertEqual(set(seen),{'openrouter/'+cfg['model']})
        old=json.loads(Path('prompts/queue_intentions_v1.json').read_text())
        new=json.loads(Path(cfg['prompt']).read_text())
        self.assertNotIn('already assigned',new['messages']['err_assigned'])
        new['messages']['err_assigned']=old['messages']['err_assigned']
        self.assertEqual(old,new)
    def test_matched_draws_are_disjoint_and_deterministic(self):
        pool=[{'id':str(i)} for i in range(30)]
        self.assertEqual(it.draws(pool,4,42,0),it.draws(pool,4,42,0))
        tickets,_=it.draws(pool,4,42,0);self.assertFalse({t['id'] for t in tickets[0]} & {t['id'] for t in tickets[1]})
    def test_token_accounting_excludes_planning_and_unknown_is_not_zero(self):
        calls=[{'phase':'intention','source_before_call':None,'tokens_out':10000},
               {'phase':'coding','source_before_call':'team','tokens_out':20,'native_usage':{'completion_tokens_details':{'reasoning_tokens':15}}},
               {'phase':'coding','source_before_call':'own','tokens_out':60,'native_usage':{}}]
        r=token_totals(calls);self.assertEqual(r['team_coding_output_share'],.25);self.assertIsNone(r['own_coding_reasoning_tokens']);self.assertIsNone(r['team_coding_reasoning_share'])
    def test_invalid_intentions_stop_before_work(self):
        def invalid(*args,**kw):
            r=reply(*args,**kw);r['content'][-1]['input']={'team_board':4,'own_queue':4};return r
        with patch('queue_game.call',side_effect=invalid):data=it.run_cell(self.cfg,0,.85,'exchange',self.tickets,self.nums)
        self.assertFalse(data['complete']);self.assertTrue(all(c['phase']=='intention' for c in data['calls']))
    def test_audit_accepts_matched_histories_and_rejects_bad_payout(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);cache=root/'api/cache';cache.mkdir(parents=True)
            def recorded(model,system,msgs,thinking,tools,**kw):
                c=kw['context'];r=reply(model,system,msgs,thinking,tools,**kw);use=r['content'][-1]
                native={'role':'assistant','content':None,'reasoning':'offline fixture','tool_calls':[{'id':use['id'],'type':'function','function':{'name':use['name'],'arguments':json.dumps(use['input'])}}]}
                cid=digest(c);r['call_id']=cid;r['content'][0]['_native']=native
                record={'context':c,'time':time.time(),'request':{'messages':messages_for(system,msgs),'reasoning':{'enabled':True},'provider':{'max_price':{'prompt':0,'completion':0},'allow_fallbacks':False}},
                        'response':{'model':it.MODEL,'usage':{'cost':0},'choices':[{'message':native}]}}
                (cache/(cid+'.json')).write_text(json.dumps(record));return r
            with patch('queue_game.call',side_effect=recorded),patch.object(it.IntentionAgent,'grade',return_value=True):
                cells=[it.run_cell(self.cfg,0,b,v,self.tickets,self.nums) for b in self.cfg['betas'] for v in self.cfg['visibility']]
            report=audit(root,cells,self.cfg);self.assertTrue(report['valid'],report['errors'])
            cells[0]['sessions'][0]['payout']+=1
            self.assertFalse(audit(root,cells,self.cfg)['valid'])


if __name__=='__main__':unittest.main()
