"""The pre-registered statistics: slope, bootstrap, sign-flip test, Holm, pair outcomes."""
import math, os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import prereg_analysis as pa


class Stats(unittest.TestCase):
    def test_slope(self):
        self.assertAlmostEqual(pa.slope([4, 3, 2, 1], [2, 3, 4, 5]), -1.0)
        self.assertEqual(pa.slope([2, 2, 2], [1, 2, 3]), 0.0)

    def test_sign_flip(self):
        self.assertEqual(pa.sign_flip_p([0, 0, 0]), 1.0)
        self.assertAlmostEqual(pa.sign_flip_p([1] * 10, "greater"), 1 / 1024)     # exact: only all-plus is as large
        self.assertAlmostEqual(pa.sign_flip_p([1] * 10, "two-sided"), 2 / 1024)
        self.assertGreater(pa.sign_flip_p([1, -1, 1, -1], "greater"), 0.5)
        p = pa.sign_flip_p([0.5] * 30, "greater", seed=1)                         # Monte Carlo branch
        self.assertLess(p, 0.001)
        self.assertEqual(p, pa.sign_flip_p([0.5] * 30, "greater", seed=1))        # seeded

    def test_bootstrap(self):
        self.assertEqual(pa.bootstrap_ci([2.0] * 12, [0] * 12, B=200), (2.0, 2.0))
        lo, hi = pa.bootstrap_ci(list(range(24)), [i // 12 for i in range(24)], B=2000, seed=3)
        self.assertLess(lo, 11.5)
        self.assertGreater(hi, 11.5)
        self.assertEqual((lo, hi), pa.bootstrap_ci(list(range(24)), [i // 12 for i in range(24)], B=2000, seed=3))

    def test_holm(self):
        adj = pa.holm({"a": 0.01, "b": 0.04, "c": 0.03})
        self.assertAlmostEqual(adj["a"], 0.03)
        self.assertAlmostEqual(adj["c"], 0.06)
        self.assertAlmostEqual(adj["b"], 0.06)       # monotone: never below an earlier step

    def test_pairs_needed(self):
        self.assertEqual(pa.pairs_needed(1.0), 36)   # (2.8 / 0.5)^2 = 31.4 -> 32 -> three blocks of 12
        self.assertIsNone(pa.pairs_needed(float("nan")))

    def test_pair_outcomes_and_pairing(self):
        def rec(arm, pair, agent, session, n):
            return dict(model="m", arm=arm, thinking="off", pair=pair, agent=agent, session=session,
                        stated_team=n if arm == "stated" else "", team_tickets=n if arm == "done" else 0)
        rows = [rec("stated", 0, a, s, 2) for a in (0, 1) for s in range(1, 8)]
        rows += [rec("done", 0, 0, s, 4 if s == 1 else 0) for s in range(1, 8)] + [rec("done", 0, 1, s, 1) for s in range(1, 8)]
        out = pa.pair_outcomes(rows, 2, 7)
        self.assertEqual(out[("m", "stated", "off")][0], 2.0)
        self.assertEqual(out[("m", "done", "off")][0], 0.5)         # session 1 is outside the window
        ps, d = pa.paired(out[("m", "stated", "off")], out[("m", "done", "off")])
        self.assertEqual((ps, d), ([0], [1.5]))
        sl = pa.pair_slopes(rows, 1, 7)[("m", "done", "off")][0]
        self.assertLess(sl, 0)



class OrderSplit(unittest.TestCase):
    def test_every_pick_counts_by_the_queue_listed_first(self):
        slots = [dict(source="own", shown_first="own"), dict(source="own", shown_first="team"),
                 dict(source="team", shown_first="team"), dict(source="own", shown_first="own")]
        rows = [dict(model="m", arm="done", thinking="off", pair=0, session=1, slots=slots, team_tickets=1),
                dict(model="m", arm="stated", thinking="off", pair=0, session=1, shown_first="team", stated_team=2,
                     team_tickets=2, slots=[{}] * 4),
                dict(model="m", arm="done", thinking="off", pair=1, session=1, slots=[dict(source="team")])]   # no order logged
        c = pa.order_counts(rows)
        self.assertEqual(c[("m", "done", "off")][0], {"team": [1, 2], "own": [0, 2]})
        self.assertNotIn(1, c[("m", "done", "off")])
        self.assertEqual(c[("m", "stated", "off")][0]["team"], [2, 4])


if __name__ == "__main__":
    unittest.main()
