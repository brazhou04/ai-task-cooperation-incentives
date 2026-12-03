"""M5 coding: units are extracted correctly and blind, and agreement is computed correctly."""
import os, subprocess, sys, tempfile, unittest
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import lcb, m5_code as m5

CB = m5.load_codebook(os.path.join(ROOT, "prompts", "m5_codebook_v1.json"))


class Stats(unittest.TestCase):
    def test_kappa(self):
        self.assertAlmostEqual(m5.cohen_kappa([1, 1, 0, 0], [1, 0, 0, 0]), 0.5)
        self.assertEqual(m5.cohen_kappa(["a", "b"], ["a", "b"]), 1.0)
        self.assertIsNone(m5.cohen_kappa([1, 1], [1, 1]))          # no variation: undefined
        self.assertIsNone(m5.cohen_kappa([], []))

    def test_schema_covers_every_code(self):
        self.assertEqual(set(CB["schema"]["required"]), set(CB["codes"]) | {"primary_reason", "evidence"})


class Text(unittest.TestCase):
    def test_cleaning_hides_model_tells_and_tool_lines(self):
        self.assertEqual(m5.clean_reasoning("**Weighing options**\n\nOwn queue pays more."), "Own queue pays more.")
        self.assertEqual(m5.message_text('Taking one.\nTOOL take_ticket {"source": "own_queue"}'), "Taking one.")
        self.assertIn("2 ticket(s) from the team board and 2", m5.choice_words({"kind": "split", "parsed": "2/2"}))
        self.assertIn("team board", m5.choice_words({"kind": "turn", "parsed": "take team"}))


@unittest.skipUnless(os.path.exists(lcb.CACHE), "LiveCodeBench tickets not built")
class Units(unittest.TestCase):
    def test_units_from_a_run(self):
        with tempfile.TemporaryDirectory() as d:
            run = os.path.join(d, "r")
            subprocess.run([sys.executable, "-I", os.path.join(ROOT, "queue_game.py"), "--model", "fake", "--tiers", "medium",
                            "--pairs", "2", "--sessions", "2", "--out", run], check=True, capture_output=True)
            units = m5.build_units([run], CB, "how?")
            firsts = [u for u in units if u["kind"] == "first"]
            keys = {(u["arm"], u["thinking"], u["pair"], u["agent"], u["session"]) for u in firsts}
            self.assertEqual(len(keys), len(firsts))                    # one first decision per agent-session
            self.assertTrue(all(u["kind"] == "switch" for u in units if u["unit"] == "decision" and u not in firsts))
            for u in units:                                              # the coder text hides the condition
                for hidden in ("claude", "luna", "stated", "thinking"):
                    self.assertNotIn(hidden, u["text"].lower())
            self.assertEqual(len({u["id"] for u in units}), len(units))
            twice = m5.second_sample([u for u in units if not u["no_text"]], 0.1, 0)
            self.assertEqual(len(twice), max(1, round(0.1 * sum(not u["no_text"] for u in units))))


if __name__ == "__main__":
    unittest.main()
