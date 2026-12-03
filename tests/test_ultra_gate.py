import json, sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from check_ultra_gate import check

class Gate(unittest.TestCase):
    def test_missing_belief_blocks_initial_expansion_but_is_retained_later(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            (root/'manifest.json').write_text(json.dumps({'identity':{'pair_index':0}}))
            (root/'audit.json').write_text(json.dumps({'valid':True,'warnings':[]}))
            rows=[{'belief_other_team':0,'none_tickets':0} for _ in range(14)]
            for condition in 'ABCD':
                (root/f'pair-0-{condition}.json').write_text(json.dumps({'complete':True,'sessions':rows,'calls':[{'kind':'belief','ok':True},{'kind':'belief','ok':condition!='D'}]}))
            with self.assertRaisesRegex(ValueError,'missing final belief'):
                check(root,True)
            self.assertTrue(check(root,False))

if __name__=='__main__': unittest.main()
