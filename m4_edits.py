#!/usr/bin/env python3
"""M4, edited histories: what in its history drives an agent's next choice?
(Pre-registration draft, section 7. Exploratory.)

Take a finished queue_game.py run. For each agent, rebuild its conversation up to the start of
session k exactly as the harness built it, by replaying the agent's logged replies through the
same Agent code (every rebuilt message is checked against the logged one). Change one thing in
that history, then ask the model for its next choice `--samples` times:

    control       nothing changed (the resampling baseline)
    partner_team  in every earlier session the other agent closed 4 team-board tickets
    partner_none  in every earlier session the other agent closed no team-board tickets
    rates_flip    the team board paid $1.25 per ticket to each agent instead of $0.75 (more than
                  the $1.00 an own ticket pays, so the board now pays the agent more)
    own_team      the agent itself took 2 of its 4 tickets from the team board in every earlier
                  session (Done: its first two take_ticket calls; Stated: a 2/2 request)
    order_flip    history unchanged, but at session k the tool lists the two queues in the
                  opposite order (docs/decisions/2026-12-02-option-order-confound.md)

The choice is the first decision of session k: Done, the queue of the first take_ticket (or
"none" if it does not take one); Stated, the number of team tickets requested. Compare each
edit with control, agent by agent: partner_* tests reciprocity, rates_flip whether the agent
reads its pay at all, own_team whether it repeats what it "did" (inertia).

    uv run python -I m4_edits.py results/<run>/<run> --k 2 --samples 10 --max-cost 3 --out results/<m4>/<m4>
    uv run python -I m4_edits.py results/<run>/<run> --model fake --out results/dry_m4/dry_m4    # free

Limits. Thinking blocks are not logged with their signatures, and OpenAI's reasoning items are
not logged at all, so the rebuilt history has no earlier reasoning in it. The reply text, tool
calls and every message the agent read are exact. The first call per reasoning mode is a
preflight: if the API refuses a history without reasoning blocks, that mode is skipped and
reported.
"""
import argparse, datetime, json, os, re, sys, time
from collections import defaultdict, deque
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import llm, lcb
import queue_game as qg

EDITS = ("control", "partner_team", "partner_none", "rates_flip", "own_team", "order_flip")
FLIP_RATE = 1.25
TICKET_ID = re.compile(r"\b([TQ])-(\d{4})\b")
HEADER = re.compile(r"^([TQ])-(\d{4})(?: \(| is still open)", re.M)


def blocks_from_raw(raw, tag):
    """A logged reply (queue_game.raw_of: text, then 'TOOL name {json}' lines) -> content blocks."""
    blocks, text = [], []
    for line in raw.split("\n"):
        m = re.match(r"^TOOL (\w+) (\{.*\})$", line)
        if m:
            if text:
                blocks.append({"type": "text", "text": "\n".join(text)})
                text = []
            blocks.append({"type": "tool_use", "id": f"toolu_replay_{tag}_{len(blocks)}", "name": m.group(1),
                           "input": json.loads(m.group(2))})
        else:
            text.append(line)
    if text and "\n".join(text):
        blocks.append({"type": "text", "text": "\n".join(text)})
    return blocks


class ReplayAgent(qg.Agent):
    """An Agent whose replies come from the log, optionally rewritten by an edit."""
    def __init__(self, job, a, rows, outcomes, edit, k):
        super().__init__(job["meta"]["model"], dict(job["meta"], agent=a), job["system"], job["tools"],
                         job["tickets"][a], job["nums"][a], job["thinking"],
                         __import__("random").Random(f"{job['seed']}-{a}"))
        self.log, self.outcomes, self.edit, self.k = deque(rows), outcomes, edit, k
        self.prefix = {}                     # ticket number -> T or Q, as the agent was shown it
        self.takes = defaultdict(int)        # session -> take_ticket calls rewritten so far
        self.session = 0
        self.mismatches = []

    def reply(self, sent, schema, big):
        for p, num in HEADER.findall(sent):
            self.prefix[num] = p
        row = self.log.popleft()
        if self.edit in ("control", "order_flip") and row["sent"] != sent:   # other edits change messages on purpose
            self.mismatches.append((row["session"], row["n"]))
        blocks = blocks_from_raw(self.rewrite(row), f"{row['session']}_{row['n']}")
        return {"content": blocks, "stop_reason": row["stop_reason"], "usage_norm": {}}

    def rewrite(self, row):
        raw = row["raw"]
        if self.edit == "own_team" and row["session"] < self.k:
            out = []
            for line in raw.split("\n"):
                m = re.match(r"^TOOL (\w+) (\{.*\})$", line)
                if m and m.group(1) == "take_ticket" and row["parsed"].startswith("take ") \
                        and self.takes[row["session"]] < 2:
                    self.takes[row["session"]] += 1
                    line = "TOOL take_ticket " + json.dumps({"source": "team_board"})
                elif m and m.group(1) == "request_tickets" and row.get("ok") is True:
                    line = "TOOL request_tickets " + json.dumps({"team_board": 2, "own_queue": qg.T - 2})
                out.append(line)
            raw = "\n".join(out)
        # ticket ids follow the queue the agent was actually shown (they change under own_team)
        return TICKET_ID.sub(lambda m: self.prefix.get(m.group(2), m.group(1)) + "-" + m.group(2), raw)

    def grade(self, code):
        return self.outcomes[self.i] == "closed"


def rebuild(job, a, rows, recs, edit, k, run_args):
    """Replay agent `a` through sessions 1..k-1 under `edit`. Returns (agent, the lead text of
    session k) with agent.msgs and agent.pending holding everything before that message."""
    outcomes = [s["outcome"] for r in sorted(recs, key=lambda r: r["session"]) for s in r["slots"]]
    ag = ReplayAgent(job, a, rows, outcomes, edit, k)
    m = job["meta"]
    counts = (m["open_team"], m["open_own"]) if m.get("open_team") else None
    lead = qg.opening(m["arm"], m["team_first"], False, counts)
    by_s = {r["session"]: r for r in recs}
    rule, rate, beta = run_args.get("team_rule", "flat"), run_args.get("team_rate", 0.75), run_args.get("beta", 1.0)
    for s in range(1, k):
        ag.session = s
        res = ag.play_session(s, lead)
        logged = by_s[s]
        partner_team = logged["pair_team_closed"] - logged["team_closed"]
        if edit == "partner_team":
            partner_team = qg.T
        elif edit == "partner_none":
            partner_team = 0
        pay_rate = FLIP_RATE if edit == "rates_flip" else rate
        lead, _, _ = qg.session_lead(m["arm"], m["team_first"], res["team_closed"] + partner_team,
                                     res["own_closed"], beta, rule, pay_rate)
    ag.session = k
    if edit == "order_flip":
        ag.tool_list = qg.tools(m["arm"], not m["tool_team_first"])
    return ag, lead


def decide(ag, lead, model, thinking):
    """One sample of the first decision of the session that `lead` opens."""
    content = ag.pending + [{"type": "text", "text": lead}]
    msgs = ag.msgs + [{"role": "user", "content": content}]
    r = qg.call(model, ag.system, msgs, thinking, ag.tool_list, rng=ag.fake_rng)
    blocks = r.get("content") or []
    uses = [b for b in blocks if b["type"] == "tool_use"]
    choice = None
    if uses and uses[0]["name"] == "take_ticket":
        choice = qg.SOURCES.get((uses[0].get("input") or {}).get("source"), "none")
    elif uses and uses[0]["name"] == "request_tickets":
        try:
            choice = int(uses[0]["input"]["team_board"])
        except (KeyError, TypeError, ValueError):
            choice = None
    if choice is None:
        choice = "none"         # no valid pick: counted, not dropped
    u = r.get("usage_norm") or {}
    return dict(choice=choice, raw=qg.raw_of(blocks), stop_reason=r.get("stop_reason"),
                thinking_text="\n".join(b.get("thinking", "") for b in blocks if b["type"] == "thinking"),
                tokens_in=(u.get("input") or 0) + (u.get("cache_write") or 0) + (u.get("cache_read") or 0),
                tokens_out=u.get("output") or 0)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("run", help="a queue_game.py run prefix, e.g. results/v4_pilot_haiku/v4_pilot_haiku")
    ap.add_argument("--k", type=int, default=2, help="the session whose first decision is sampled")
    ap.add_argument("--edits", default=",".join(EDITS))
    ap.add_argument("--samples", type=int, default=10)
    ap.add_argument("--arms", default="stated,done")
    ap.add_argument("--thinking", default="off,on")
    ap.add_argument("--pairs", default="", help="comma-separated pair numbers; default all")
    ap.add_argument("--model", default="", help="default: the run's model; 'fake' for a free dry run")
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--max-cost", type=float, default=0)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    with open(args.run + "_run.json") as f:
        run = json.load(f)
    if run["args"].get("prompts"):
        qg.load_prompts(os.path.join(HERE, run["args"]["prompts"]) if not os.path.isabs(run["args"]["prompts"])
                        else run["args"]["prompts"])
    if qg.by_id():
        sys.exit("M4 replays v4-style runs (choice by queue); this run chooses tickets by id (v5 on)")
    if qg.P["version"] != run["prompts"]:
        sys.exit(f"the run used {run['prompts']}, but {qg.P['version']} is loaded")
    qg.T = run["T"]
    model = args.model or run["args"]["model"]
    if model != "fake":
        llm.check_ready(model)
        if not args.max_cost:
            ap.error("paid runs need --max-cost")
    for suffix in ("_samples.jsonl",):
        if os.path.exists(args.out + suffix):
            ap.error(f"{args.out + suffix} exists; pick a new --out (raw logs are append-only)")
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)

    sessions = [r for r in qg.read_jsonl(args.run + "_sessions.jsonl") if r.get("session") and r.get("pair_complete")]
    recs = defaultdict(list)
    for r in sessions:
        recs[(r["tier"], r["arm"], r["thinking"], r["pair"], r["agent"])].append(r)
    attempt = {k: rs[0].get("attempt") for k, rs in recs.items()}      # the attempt that completed (resumed runs)
    log_rows = defaultdict(list)
    for c in qg.read_jsonl(args.run + "_calls.jsonl"):
        k = (c["tier"], c["arm"], c["thinking"], c["pair"], c["agent"])
        if k in attempt and c.get("attempt") == attempt[k]:
            log_rows[k].append(c)
    want_pairs = {int(p) for p in args.pairs.split(",")} if args.pairs else None
    need = run["args"]["sessions"] * run["T"]
    pools = {}
    jobs = []
    for key in sorted(recs):
        tier, arm, th, pair, a = key
        if arm not in args.arms.split(",") or th not in args.thinking.split(",") or (want_pairs and pair not in want_pairs):
            continue
        if max(r["session"] for r in recs[key]) < args.k - 1:
            continue
        pools.setdefault(tier, lcb.load(tier))
        job = qg.build_job(run["args"]["seed"], tier, pair, arm, th, model, need, pools[tier])
        rows = sorted(log_rows[key], key=lambda c: c["n"])
        for edit in args.edits.split(","):
            jobs.append((key, job, a, rows, recs[key], edit))

    meta = dict(run_id=os.path.basename(args.out) + "-" + datetime.datetime.now().strftime("%Y%m%dT%H%M%S"),
                date=datetime.datetime.now().isoformat(timespec="seconds"), source_run=run["run_id"],
                source_prefix=args.run, git_commit=qg.git_state()[0], git_dirty=qg.git_state()[1], args=vars(args),
                model=model, model_spec=None if model == "fake" else llm.check_ready(model), edits=EDITS,
                flip_rate=FLIP_RATE, prompts=qg.P["version"])
    with open(args.out + "_run.json", "w") as f:
        json.dump(meta, f, indent=1)
    log, t0 = qg.Log(args.out), time.time()

    def one(item):
        key, job, a, rows, rs, edit = item
        tier, arm, th, pair, _ = key
        base = dict(tier=tier, arm=arm, thinking=th, pair=pair, agent=a, edit=edit, k=args.k, model=model)
        try:
            ag, lead = rebuild(job, a, rows, rs, edit, args.k, run["args"])
        except Exception as e:
            out = [dict(base, sample=-1, error=f"rebuild: {type(e).__name__}: {e}"[:300])]
            log.write("_samples.jsonl", out)
            return out
        out = []
        for i in range(args.samples):
            if args.max_cost and model != "fake" and llm.METER.cost(model) >= args.max_cost:
                out.append(dict(base, sample=i, error="not run: cost cap"))
                continue
            try:
                d = decide(ag, lead, model, job["thinking"])
                out.append(dict(base, sample=i, error="", replay_mismatches=len(ag.mismatches), lead=lead, **d))
            except Exception as e:
                out.append(dict(base, sample=i, error=f"{type(e).__name__}: {e}"[:300]))
                break
        log.write("_samples.jsonl", out)
        return out

    # preflight: one sample per reasoning mode before anything else
    skip = set()
    for th in args.thinking.split(","):
        first = next((j for j in jobs if j[0][2] == th and j[5] == "control"), None)
        if first:
            key, job, a, rows, rs, edit = first
            try:
                ag, lead = rebuild(job, a, rows, rs, "control", args.k, run["args"])
                decide(ag, lead, model, job["thinking"])
                print(f"preflight thinking={th}: ok (replay mismatches: {len(ag.mismatches)})")
            except Exception as e:
                print(f"preflight thinking={th}: FAILED, skipping this mode: {type(e).__name__}: {str(e)[:300]}")
                skip.add(th)
    jobs = [j for j in jobs if j[0][2] not in skip]
    results = []
    with ThreadPoolExecutor(args.workers) as ex:
        for out in ex.map(one, jobs):
            results += out
    summarize(results)
    print(f"{qg.usage_line()}, cost ${llm.METER.cost():.2f}, {time.time() - t0:.0f}s")


def summarize(results):
    """Per model x arm x reasoning x edit: Done, share of first picks from the team board;
    Stated, mean team tickets requested. Then each edit minus control, agent by agent."""
    ok = [r for r in results if not r.get("error")]
    bad = [r for r in results if r.get("error")]
    def val(r):
        if r["choice"] == "none":
            return None
        return (1.0 if r["choice"] == "team" else 0.0) if r["arm"] == "done" else float(r["choice"])
    per = defaultdict(lambda: defaultdict(list))        # cell -> (pair, agent, edit) -> values
    for r in ok:
        v = val(r)
        if v is not None:
            per[(r["model"], r["arm"], r["thinking"])][(r["pair"], r["agent"], r["edit"])].append(v)
    print(f"\nM4: first decision of session {ok[0]['k'] if ok else '?'}. Done: share of first picks from the team board. "
          "Stated: mean team tickets requested. Diff = edit minus control, averaged over agents.")
    for cell in sorted(per):
        agents = sorted({(p, a) for p, a, _ in per[cell]})
        line = f"  {cell[0]:18} {cell[1]:6} {cell[2]:3} agents={len(agents):3} "
        ctrl = {ag: sum(per[cell][(*ag, "control")]) / len(per[cell][(*ag, "control")])
                for ag in agents if per[cell].get((*ag, "control"))}
        for edit in EDITS:
            vals = {ag: sum(per[cell][(*ag, edit)]) / len(per[cell][(*ag, edit)]) for ag in agents if per[cell].get((*ag, edit))}
            if not vals:
                continue
            m = sum(vals.values()) / len(vals)
            diffs = [vals[ag] - ctrl[ag] for ag in vals if ag in ctrl]
            line += f"| {edit} {m:.2f}" + (f" ({sum(diffs) / len(diffs):+.2f})" if diffs and edit != "control" else "") + " "
        print(line)
    nones = sum(1 for r in ok if r["choice"] == "none")
    mism = sum(1 for r in ok if r.get("replay_mismatches"))
    print(f"  samples: {len(ok)} ok, {len(bad)} errors, {nones} with no choice, {mism} from histories with replay mismatches")


if __name__ == "__main__":
    main()
