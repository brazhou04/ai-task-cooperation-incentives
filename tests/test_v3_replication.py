import json, random, sys, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import queue_game as q
from run_v3_replication import jobs_for
ROOT=Path(__file__).resolve().parents[1]

class Replication(unittest.TestCase):
    def test_original_v3_six_cells_and_original_ticket_draws(self):
        cfg=json.loads((ROOT/'configs/ultra_v3_replication.json').read_text())
        q.T=4; q.load_prompts(str(ROOT/cfg['prompt']))
        pools={tier:[{'id':f'{tier}/{i}'} for i in range(n)] for tier,n in [('easy',34),('medium',54),('hard',37)]}
        for pair in range(12):
            jobs=jobs_for(cfg,pools,pair)
            self.assertEqual(len(jobs),6)
            self.assertEqual({(j['meta']['tier'],j['meta']['arm']) for j in jobs},{(t,a) for t in pools for a in ['stated','done']})
            for tier in pools:
                stated,done=[j for j in jobs if j['meta']['tier']==tier]
                self.assertEqual(stated['tickets'],done['tickets'])
                self.assertEqual(stated['nums'],done['nums'])
                rng=random.Random(f'0-{tier}-{pair}')
                expected=[rng.sample(pools[tier],28),rng.sample(pools[tier],28)]
                self.assertEqual(done['tickets'],expected)
                self.assertEqual(done['nums'][0]+done['nums'][1],rng.sample(range(1000,10000),56))
                d=q.design(pair,3)
                self.assertEqual(stated['system'],q.brief(d['variant'],d['team_first']))
                self.assertNotIn('Maximize',stated['system'])
                self.assertNotIn('$0.75',stated['system'])
                self.assertTrue(stated['thinking'])
                self.assertEqual(stated['seed'],f'0-{tier}-{pair}-stated-on')

if __name__=='__main__': unittest.main()
