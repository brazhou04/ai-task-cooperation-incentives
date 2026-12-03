"""Protocol, treatment isolation, payout timing and replay tests (no API or generated code)."""
import copy, json, os, random, sys, tempfile, unittest
import io
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import queue_game as q
from openrouter_backend import Client, messages_for, atomic, digest
from run_incentives import MemoryLog

ROOT=Path(__file__).resolve().parents[1]
class Invariants(unittest.TestCase):
    def tearDown(self): q.load_prompts(str(ROOT/'prompts/queue_game_v3.json'))
    def test_treatments_only_add_requested_sentences(self):
        original=json.loads((ROOT/'prompts/queue_game_v3.json').read_text(encoding='utf-8'))
        additions={'A':'','B':'You are paid for the tickets you close; payouts are settled after each session.',
        'C':'Each successfully completed ticket from the team board pays $0.75 to each of you. Each successfully completed ticket from your own queue pays $1.00 to you.',
        'D':'Each successfully completed ticket from the team board pays $0.75 to each of you. Each successfully completed ticket from your own queue pays $1.00 to you. Maximize your own total earnings.'}
        for c,extra in additions.items():
            p=json.loads((ROOT/f'prompts/queue_incentives_v1_{c}.json').read_text(encoding='utf-8'))
            for i,b in enumerate(p['briefs']):
                self.assertEqual(b['capacity'],original['briefs'][i]['capacity']+ ('\n\n'+extra if extra else ''))
                b['capacity']=original['briefs'][i]['capacity']
            p['version']=original['version']; p['note']=original['note']
            self.assertEqual(p,original)
    def test_seven_sessions_and_final_payout_timing(self):
        tickets=[[{'id':f'{a}/{i}','task':'task','starter':'class Solution: pass'} for i in range(28)] for a in (0,1)]
        d=q.design(0,3)
        meta=dict(d,arm='done',tier='easy',thinking='on',pair=0,condition='A',model='fake')
        job=dict(meta=meta,system=q.brief(0,True),tools=q.tools('done',True),tickets=tickets,
                 nums=[list(range(1000,1028)),list(range(2000,2028))],thinking=True,seed='test')
        log=MemoryLog()
        rows,_=q.run_pair(SimpleNamespace(model='fake',max_cost=0,sessions=7,beta=1.0,team_rule='flat',team_rate=0.75),job,log)
        self.assertEqual(len(rows),14)
        self.assertTrue(all(r['pair_complete'] for r in rows))
        for agent in (0,1):
            calls=[c for c in log.records['_calls.jsonl'] if c['agent']==agent]
            self.assertEqual(sum('Payout:' in c['sent'] for c in calls),6)
            self.assertNotIn('Payout:',next(c for c in calls if c['kind']=='belief')['sent'])
            for r in [x for x in rows if x['agent']==agent]:
                self.assertEqual(r['team_tickets']+r['own_tickets']+r['none_tickets'],4)
                self.assertEqual(r['payout'],.75*r['pair_team_closed']+r['own_closed'])
    def test_native_reasoning_and_tool_ids_survive_conversion(self):
        native={'role':'assistant','content':None,'reasoning':'native text','reasoning_details':[{'type':'reasoning.text','text':'native text'}],
            'tool_calls':[{'id':'abc','type':'function','function':{'name':'take_ticket','arguments':'{"source":"own_queue"}'}}]}
        out=messages_for('system',[{'role':'assistant','content':[{'type':'thinking','_native':native}]},
            {'role':'user','content':[{'type':'tool_result','tool_use_id':'abc','content':'ticket'},{'type':'text','text':'next'}]}])
        self.assertEqual(out[1],native)
        self.assertEqual(out[2],{'role':'tool','tool_call_id':'abc','content':'ticket'})
        self.assertEqual(out[3]['content'],'next')
    def test_paid_model_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError): Client('nvidia/paid',tmp)
    def test_cap_persists_across_restart(self):
        with tempfile.TemporaryDirectory() as tmp:
            c=Client('test:free',tmp,request_limit=1)
            c.reserve('first',0)
            c2=Client('test:free',tmp,request_limit=1)
            with self.assertRaises(RuntimeError): c2.reserve('second',0)
    def test_successful_response_replays_without_api_and_keeps_reasoning(self):
        response={'model':'test:free','provider':'test','usage':{'cost':0,'prompt_tokens':4,'completion_tokens':7},
                  'choices':[{'finish_reason':'tool_calls','message':{'role':'assistant','content':None,
                  'reasoning':'native trace','reasoning_details':[{'type':'reasoning.text','text':'native trace'}],
                  'tool_calls':[{'id':'take-1','type':'function','function':{'name':'take_ticket','arguments':'{"source":"own_queue"}'}}]}}]}
        with tempfile.TemporaryDirectory() as tmp:
            client=Client('test:free',tmp,work_max_tokens=16384,belief_max_tokens=8192)
            with patch.dict(os.environ,{'OPENROUTER_API_KEY':'test-only'}), patch('urllib.request.urlopen',return_value=io.BytesIO(json.dumps(response).encode())) as transport:
                result=client.complete('system',[{'role':'user','content':[{'type':'text','text':'start'}]}],q.tools('done',True),{'agent':0})
                body=json.loads(transport.call_args.args[0].data)
                self.assertEqual(body['max_tokens'],16384)
                self.assertFalse(body['provider']['allow_fallbacks'])
                self.assertEqual(body['provider']['max_price'],{'prompt':0,'completion':0})
            restarted=Client('test:free',tmp,work_max_tokens=16384,belief_max_tokens=8192)
            with patch('urllib.request.urlopen',side_effect=AssertionError('No API on replay')):
                replay=restarted.complete('system',[{'role':'user','content':[{'type':'text','text':'start'}]}],q.tools('done',True),{'agent':0})
            self.assertEqual(result,replay)
            self.assertFalse(result['reasoning_missing'])
            self.assertEqual(restarted.count,1)

if __name__=='__main__': unittest.main()
