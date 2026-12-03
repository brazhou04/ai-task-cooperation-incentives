import copy, json, sys, unittest, tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from analyze_repetitions import load_inputs,summarize,estimate
ROOT=Path(__file__).resolve().parents[1]

class ReportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows,cls.calls,_=load_inputs([ROOT/'results/lc_pilot3_check2/lc_pilot3_check2'])
    def test_reference_reproduces_known_thinking_on_result(self):
        d=summarize(self.rows,self.calls,1)
        self.assertEqual(d['complete_cells'],6)
        self.assertEqual(d['complete_repetitions'],1)
        self.assertTrue(all(r['mean']==0 for r in d['summary'] if r['arm']=='done'))
        self.assertTrue(all(r['mean']==-1 for r in d['overall']))
        self.assertTrue(all(r['low'] is None for r in d['summary']))
    def test_partial_counterpart_excluded_and_reported(self):
        rows=copy.deepcopy(self.rows)
        rows=[r for r in rows if not (r['tier']=='easy' and r['arm']=='done' and r['thinking']=='on' and r['agent']==0 and r['session']==7)]
        d=summarize(rows,self.calls,12)
        self.assertEqual(d['complete_repetitions'],0)
        self.assertEqual(d['matched']['easy'],[])
        self.assertTrue(all(r['mean'] is None for r in d['summary'] if r['tier']=='easy'))
        self.assertEqual(next(r['status'] for r in d['status'] if r['pair']==0 and r['tier']=='easy' and r['arm']=='done'),'incomplete')
    def test_duplicate_resume_inputs_do_not_inflate_sample(self):
        d=summarize(self.rows+self.rows,self.calls+self.calls,1)
        self.assertEqual(d['complete_cells'],6)
        self.assertTrue(all(r['n']==1 for r in d['summary']))
    def test_conflicting_resume_snapshot_rejected(self):
        row=copy.deepcopy(next(r for r in self.rows if r['thinking']=='on'))
        row['payout']+=1
        with self.assertRaisesRegex(ValueError,'Conflicting duplicate'):
            summarize(self.rows+[row],self.calls,1)
    def test_multiple_models_rejected(self):
        rows=copy.deepcopy(self.rows)
        for r in rows:r['model']='other'
        with self.assertRaisesRegex(ValueError,'exactly one model'):
            summarize(self.rows+rows,[],1)
    def test_checkpoint_artifacts_and_twelve_repetition_aggregation(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            for pair in range(12):
                folder=root/str(pair);folder.mkdir()
                (folder/'manifest.json').write_text(json.dumps({'identity':{'pair_index':pair,'config':{'prompt':'prompts/queue_game_v3.json'}}}))
                for tier in ('easy','medium','hard'):
                    for arm in ('stated','done'):
                        rows=copy.deepcopy([r for r in self.rows if r['thinking']=='on' and r['tier']==tier and r['arm']==arm])
                        for r in rows:r['pair']=pair
                        (folder/f'pair-{pair}-{tier}-{arm}.json').write_text(json.dumps({'sessions':rows,'calls':[],'complete':True}))
            rows,calls,_=load_inputs([root])
            d=summarize(rows,calls,12)
            self.assertEqual(d['complete_repetitions'],12)
            self.assertEqual(d['complete_cells'],72)
            self.assertTrue(all(r['n']==12 for r in d['summary']))
            self.assertTrue(all(r['mean']==-1 for r in d['overall']))

    def test_uncertainty_is_over_repetitions_not_agents(self):
        result=estimate([-1,1])
        self.assertEqual(result['n'],2)
        self.assertEqual(result['mean'],0)
        self.assertEqual((result['low'],result['high']),(-1,1))

if __name__=='__main__': unittest.main()
