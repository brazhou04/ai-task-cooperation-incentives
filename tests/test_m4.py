"""M4 replays: a logged run is rebuilt exactly, and each edit changes what it says it changes."""
import json, os, re, subprocess, sys, tempfile, unittest
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import lcb, queue_game as qg, m4_edits as m4


@unittest.skipUnless(os.path.exists(lcb.CACHE), "LiveCodeBench tickets not built")
class Replay(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.prefix = os.path.join(cls.tmp.name, "r")
        subprocess.run([sys.executable, "-I", os.path.join(ROOT, "queue_game.py"), "--model", "fake", "--tiers", "medium",
                        "--pairs", "2", "--sessions", "3", "--prompts", os.path.join(ROOT, "prompts", "queue_game_v4.json"),
                        "--out", cls.prefix], check=True, capture_output=True)
        qg.load_prompts(os.path.join(ROOT, "prompts", "queue_game_v4.json"))
        cls.meta = json.load(open(cls.prefix + "_run.json"))
        cls.calls = qg.read_jsonl(cls.prefix + "_calls.jsonl")
        cls.sess = [r for r in qg.read_jsonl(cls.prefix + "_sessions.jsonl") if r.get("session")]

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()
        qg.load_prompts(os.path.join(ROOT, "prompts", "queue_game_v5.json"))

    def rebuild(self, arm, pair, agent, edit, k=3):
        key = lambda r: (r["arm"], r["thinking"], r["pair"], r["agent"]) == (arm, "off", pair, agent)
        rows = sorted([c for c in self.calls if key(c)], key=lambda c: c["n"])
        recs = [r for r in self.sess if key(r)]
        job = qg.build_job(0, "medium", pair, arm, "off", "fake", 3 * qg.T, lcb.load("medium"))
        return m4.rebuild(job, agent, rows, recs, edit, k, self.meta["args"]) + (recs,)

    def test_control_rebuilds_every_message_exactly(self):
        for arm in ("stated", "done"):
            for pair in (0, 1):
                for agent in (0, 1):
                    ag, lead, recs = self.rebuild(arm, pair, agent, "control")
                    self.assertEqual(ag.mismatches, [], (arm, pair, agent))
                    logged = min((c for c in self.calls if (c["arm"], c["thinking"], c["pair"], c["agent"], c["session"]) == (arm, "off", pair, agent, 3)),
                                 key=lambda c: c["n"])
                    self.assertTrue(logged["sent"].endswith(lead),          # the session-3 opener, as logged
                                    (arm, pair, agent, logged["sent"][-150:], lead[-150:]))

    def test_edits(self):
        ag, lead, recs = self.rebuild("done", 0, 0, "partner_team")
        self.assertRegex(lead, r"Team board: [1-9]\d* closed")              # the other agent's 4 now show
        ag, lead, _ = self.rebuild("done", 0, 0, "rates_flip")
        self.assertIn("× $1.25", lead)
        ag, lead, _ = self.rebuild("done", 0, 0, "own_team")
        takes = [b["input"]["source"] for m in ag.msgs if m["role"] == "assistant" for b in m["content"]
                 if b["type"] == "tool_use" and b["name"] == "take_ticket"]
        self.assertGreaterEqual(takes.count("team_board"), 4)              # 2 per earlier session
        shown = "\n".join(b.get("content", "") for m in ag.msgs if m["role"] == "user" for b in m["content"]
                          if b["type"] == "tool_result" and isinstance(b.get("content"), str))
        self.assertGreaterEqual(len(re.findall(r"^T-\d{4} \(team board\)", shown, re.M)), 4)
        ag, lead, _ = self.rebuild("done", 0, 0, "order_flip")
        self.assertEqual(ag.mismatches, [])                                 # the history itself is unchanged
        before = qg.tools("done", ag.meta["tool_team_first"])[0]["input_schema"]["properties"]["source"]["enum"]
        self.assertEqual(ag.tool_list[0]["input_schema"]["properties"]["source"]["enum"], before[::-1])
        ag, lead, _ = self.rebuild("stated", 0, 0, "own_team")
        reqs = [b["input"] for m in ag.msgs if m["role"] == "assistant" for b in m["content"]
                if b["type"] == "tool_use" and b["name"] == "request_tickets"]
        self.assertTrue(reqs and all(r["team_board"] == 2 for r in reqs))


if __name__ == "__main__":
    unittest.main()
