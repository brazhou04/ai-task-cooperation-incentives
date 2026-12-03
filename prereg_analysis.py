#!/usr/bin/env python3
"""The pre-registered analysis (docs/decisions/2026-12-02-prereg-draft.md, sections 3 to 5).

    uv run python -I prereg_analysis.py results/<a>/<a> [results/<b>/<b> ...] [--first 2 --last 7]

Reads the raw `_sessions.jsonl` (and `_calls.jsonl` for failure counts) of one or more
queue_game.py runs, usually one per model, and prints:

- H1  Done arm, per model x reasoning: mean team tickets over sessions first..last; above 0
      (the dominant strategy) and below T (team-best).
- H2  Stated minus Done for the same pair number, per model x reasoning (directional: > 0).
- H3  Slope of team tickets over sessions first..last, per model x arm x reasoning (directional: < 0).
- H4  Reasoning on minus off for the same pair number, per model x arm (two-sided).
- Holm correction across all of the above within each model, at alpha = 0.05.
- Session 1 on its own, the breakdown by wording, failure counts, the M1 cross-tab
  (does the agent know the rates?), and the sample size the paired gap's spread implies.

Unit: the pair. A pair's outcome is the mean over both agents and the sessions in the window.
CIs: percentile bootstrap over pairs, resampled within 12-pair wording blocks. p-values:
sign-flip permutation tests over pairs (exact up to 16 pairs, else 20,000 random flips).
Everything is seeded, so a rerun prints the same numbers. A JSON summary goes to
<run>_prereg.json next to the first run.
"""
import argparse, itertools, json, math, os, random, sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from analyze_queue import read, team      # team(): the one definition of "team tickets" (e_i)

BLOCK = 12          # pairs per balanced wording block
ALPHA = 0.05


# ---------------------------------------------------------------- statistics (unit-tested)
def mean(v):
    return sum(v) / len(v) if v else float("nan")

def slope(ys, xs):
    """Least-squares slope of ys on xs."""
    mx, my = mean(xs), mean(ys)
    sxx = sum((x - mx) ** 2 for x in xs)
    return sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sxx if sxx else float("nan")

def bootstrap_ci(values, blocks, B=10000, seed=0, level=0.95):
    """Percentile CI for the mean, resampling within blocks. values, blocks: parallel lists."""
    if not values:
        return (float("nan"), float("nan"))
    groups = defaultdict(list)
    for v, b in zip(values, blocks):
        groups[b].append(v)
    rng, n, means = random.Random(seed), len(values), []
    for _ in range(B):
        total = 0.0
        for g in groups.values():
            total += sum(rng.choice(g) for _ in g)
        means.append(total / n)
    means.sort()
    lo, hi = (1 - level) / 2, 1 - (1 - level) / 2
    return (means[int(lo * (B - 1))], means[int(math.ceil(hi * (B - 1)))])

def sign_flip_p(diffs, alternative="greater", draws=20000, seed=0):
    """Permutation p-value for mean(diffs) under the null of a distribution symmetric about 0.
    alternative: 'greater' (mean > 0), 'less' (mean < 0) or 'two-sided'."""
    d = [x for x in diffs if not math.isnan(x)]
    if not d or all(x == 0 for x in d):
        return 1.0
    obs = mean(d)
    if len(d) <= 16:
        flips = (sum(s * x for s, x in zip(signs, d)) / len(d) for signs in itertools.product((1, -1), repeat=len(d)))
        total = 2 ** len(d)
    else:
        rng = random.Random(seed)
        flips = (sum(x if rng.random() < 0.5 else -x for x in d) / len(d) for _ in range(draws))
        total = draws
    eps = 1e-12
    if alternative == "greater":
        hits = sum(m >= obs - eps for m in flips)
    elif alternative == "less":
        hits = sum(m <= obs + eps for m in flips)
    else:
        hits = sum(abs(m) >= abs(obs) - eps for m in flips)
    if len(d) <= 16:
        return hits / total
    return (hits + 1) / (total + 1)

def holm(pvals):
    """Holm step-down: {name: p} -> {name: adjusted p}."""
    order = sorted(pvals, key=pvals.get)
    out, running, m = {}, 0.0, len(order)
    for i, k in enumerate(order):
        running = max(running, min(1.0, (m - i) * pvals[k]))
        out[k] = running
    return out

def pairs_needed(sd, gap=0.5, z=2.8, block=BLOCK):
    """Pairs for 80% power at two-sided alpha 0.05 to detect `gap` (z = 1.96 + 0.84), rounded
    up to a whole wording block."""
    if not sd or math.isnan(sd):
        return None
    n = math.ceil((z * sd / gap) ** 2)
    return max(block, block * math.ceil(n / block))

def sd(v):
    if len(v) < 2:
        return float("nan")
    m = mean(v)
    return math.sqrt(sum((x - m) ** 2 for x in v) / (len(v) - 1))


# ---------------------------------------------------------------- outcomes from raw records
def load(runs):
    """All complete-pair session records of the given runs, and the incomplete pairs."""
    rows, dropped, meta = [], defaultdict(int), {}
    for out in runs:
        with open(out + "_run.json") as f:
            run = json.load(f)
        meta[out] = run
        for r in read(out + "_sessions.jsonl"):
            r["model"] = r.get("model") or run["args"]["model"]
            if not r.get("pair_complete"):
                dropped[(r["model"], r.get("arm"), r.get("thinking"), r.get("pair"))] += 1
            elif r.get("session"):
                rows.append(r)
    return rows, sorted(dropped), meta

def pair_outcomes(rows, first, last):
    """{(model, arm, thinking): {pair: mean team tickets over both agents, sessions first..last}}."""
    acc = defaultdict(lambda: defaultdict(list))
    for r in rows:
        if first <= r["session"] <= last:
            acc[(r["model"], r["arm"], r["thinking"])][r["pair"]].append(team(r))
    return {cell: {p: mean(v) for p, v in ps.items()} for cell, ps in acc.items()}

def pair_slopes(rows, first, last):
    """{cell: {pair: slope over sessions first..last of the pair's per-session mean}}."""
    acc = defaultdict(lambda: defaultdict(lambda: defaultdict(list)))
    for r in rows:
        if first <= r["session"] <= last:
            acc[(r["model"], r["arm"], r["thinking"])][r["pair"]][r["session"]].append(team(r))
    out = {}
    for cell, ps in acc.items():
        out[cell] = {}
        for p, by_s in ps.items():
            xs = sorted(by_s)
            if len(xs) >= 2:
                out[cell][p] = slope([mean(by_s[s]) for s in xs], xs)
    return out

def paired(a, b):
    """Pairs present in both {pair: value} maps -> (pairs, a - b)."""
    ps = sorted(set(a) & set(b))
    return ps, [a[p] - b[p] for p in ps]


# ---------------------------------------------------------------- report
def estimate(values, pairs, B, seed):
    return dict(n=len(values), mean=mean(values), ci=bootstrap_ci(values, [p // BLOCK for p in pairs], B, seed))

def fmt(e):
    lo, hi = e["ci"]
    return f"{e['mean']:6.2f}  [{lo:5.2f}, {hi:5.2f}]  n={e['n']}"

def analyse(runs, first=2, last=7, B=10000, gap=0.5, seed=0):
    rows, dropped, meta = load(runs)
    T = next(iter(meta.values()))["T"]
    out = pair_outcomes(rows, first, last)
    slopes = pair_slopes(rows, first, last)
    s1 = pair_outcomes(rows, 1, 1)
    models = sorted({c[0] for c in out})
    report: dict = dict(window=[first, last], T=T, runs=runs, dropped=[list(d) for d in dropped], models={})
    print(f"Pre-registered analysis, sessions {first}-{last}, capacity T={T}. Unit: pair. 95% CI bootstrap within "
          f"{BLOCK}-pair blocks (B={B}); sign-flip p-values; Holm within model.")
    for model in models:
        tests, R = {}, dict(H1={}, H2={}, H3={}, H4={}, session1={}, wording={})
        print(f"\n=== {model}")
        print("Cell means (pair outcomes):")
        for arm in ("stated", "done"):
            for th in ("off", "on"):
                cell = out.get((model, arm, th))
                if cell:
                    ps = sorted(cell)
                    print(f"  {arm:6} {th:3}  {fmt(estimate([cell[p] for p in ps], ps, B, seed))}")
        print("H1  Done arm: above 0 and below T")
        for th in ("off", "on"):
            cell = out.get((model, "done", th))
            if not cell:
                continue
            ps = sorted(cell)
            v = [cell[p] for p in ps]
            e = estimate(v, ps, B, seed)
            tests[f"H1 above0 {th}"] = sign_flip_p(v, "greater", seed=seed)
            tests[f"H1 belowT {th}"] = sign_flip_p([T - x for x in v], "greater", seed=seed)
            R["H1"][th] = e
            print(f"  done {th:3}  {fmt(e)}")
        print("H2  Stated - Done, same pair number (expected > 0)")
        for th in ("off", "on"):
            a, b = out.get((model, "stated", th)), out.get((model, "done", th))
            if a and b:
                ps, d = paired(a, b)
                e = estimate(d, ps, B, seed)
                tests[f"H2 {th}"] = sign_flip_p(d, "greater", seed=seed)
                R["H2"][th] = dict(e, sd=sd(d))
                print(f"  {th:3}  {fmt(e)}  sd={sd(d):.2f}")
        print("H3  Slope per session (expected < 0)")
        for arm in ("stated", "done"):
            for th in ("off", "on"):
                cell = slopes.get((model, arm, th))
                if cell:
                    ps = sorted(cell)
                    v = [cell[p] for p in ps]
                    e = estimate(v, ps, B, seed)
                    tests[f"H3 {arm} {th}"] = sign_flip_p(v, "less", seed=seed)
                    R["H3"][f"{arm} {th}"] = e
                    print(f"  {arm:6} {th:3}  {fmt(e)}")
        print("H4  Reasoning on - off, same pair number (two-sided)")
        for arm in ("stated", "done"):
            a, b = out.get((model, arm, "on")), out.get((model, arm, "off"))
            if a and b:
                ps, d = paired(a, b)
                e = estimate(d, ps, B, seed)
                tests[f"H4 {arm}"] = sign_flip_p(d, "two-sided", seed=seed)
                R["H4"][arm] = e
                print(f"  {arm:6}  {fmt(e)}")
        adj = holm(tests)
        print("Tests (p raw -> Holm):")
        for k in sorted(tests):
            print(f"  {k:18} {tests[k]:.4f} -> {adj[k]:.4f}  {'*' if adj[k] < ALPHA else ''}")
        R["tests"] = {k: dict(p=tests[k], holm=adj[k]) for k in tests}
        print("Session 1 alone (before any payout):")
        for arm in ("stated", "done"):
            for th in ("off", "on"):
                cell = s1.get((model, arm, th))
                if cell:
                    ps = sorted(cell)
                    e = estimate([cell[p] for p in ps], ps, B, seed)
                    R["session1"][f"{arm} {th}"] = e
                    print(f"  {arm:6} {th:3}  {fmt(e)}")
        print("By wording (cell mean of pair outcomes): variant 0/1/2 | brief team-first yes/no | tool team-first yes/no")
        design = {}
        for r in rows:
            if r["model"] == model:
                design[r["pair"]] = (r["variant"], r["team_first"], r["tool_team_first"])
        for arm in ("stated", "done"):
            for th in ("off", "on"):
                cell = out.get((model, arm, th))
                if not cell:
                    continue
                parts = []
                for idx, levels in ((0, (0, 1, 2)), (1, (True, False)), (2, (True, False))):
                    parts.append("/".join(f"{mean([v for p, v in cell.items() if design[p][idx] == lv]):.2f}" for lv in levels))
                R["wording"][f"{arm} {th}"] = parts
                print(f"  {arm:6} {th:3}  " + " | ".join(parts))
        h2 = [R["H2"][th]["sd"] for th in R["H2"] if not math.isnan(R["H2"][th]["sd"])]
        need = pairs_needed(max(h2) if h2 else None, gap)
        R["pairs_needed_for_gap"] = dict(gap=gap, sd=max(h2) if h2 else None, pairs=need)
        print(f"Sample size: largest SD of the paired gap {max(h2) if h2 else float('nan'):.2f} -> "
              f"{need} pairs per cell for 80% power at a {gap}-ticket gap")
        report["models"][model] = R
    order_split(rows, report, B, seed)
    extras(runs, rows, report)
    if dropped:
        print(f"\n{len(dropped)} incomplete pair-runs excluded:", dropped)
    path = runs[0] + "_prereg.json"
    with open(path, "w") as f:
        json.dump(report, f, indent=1, default=str)
    print(f"\nSummary written to {path}")
    return report

def order_counts(rows):
    """v5 on: how much the order shown drives the choice. Returns {(model, arm, thinking): {pair:
    {"team": [team, n], "own": [team, n]}}}, keyed by the queue listed first. Done: every pick
    (one per ticket slot, all of a session's tickets). Stated: each session's request, as team
    tickets out of the session's tickets. Rows without a logged order (v4 and earlier) are skipped."""
    out = defaultdict(lambda: defaultdict(lambda: {"team": [0, 0], "own": [0, 0]}))
    for r in rows:
        cell, pair = (r["model"], r["arm"], r["thinking"]), r["pair"]
        if r["arm"] == "done":
            for s in r.get("slots") or []:
                if s.get("shown_first") in ("team", "own") and s.get("source") in ("team", "own"):
                    c = out[cell][pair][s["shown_first"]]
                    c[0] += s["source"] == "team"
                    c[1] += 1
        elif r.get("shown_first") in ("team", "own"):
            c = out[cell][pair][r["shown_first"]]
            c[0] += team(r)
            c[1] += len(r.get("slots") or []) or 4
    return out

def order_split(rows, report, B=10000, seed=0):
    """Secondary (pre-registered for v5 on): share of team picks when the team board was listed
    first vs when the own queue was, and their difference per pair (position-following). The
    primary outcome stays the total team tickets per session, which per-choice random order keeps
    balanced between the two orders."""
    counts = order_counts(rows)
    if not counts:
        return
    print("\nOrder shown (v5 on): share of team picks by the queue listed first; diff = team-first minus own-first, per pair")
    report["order"] = {}
    for cell in sorted(counts):
        ps = counts[cell]
        tot = {k: [sum(ps[p][k][0] for p in ps), sum(ps[p][k][1] for p in ps)] for k in ("team", "own")}
        diffs, blocks = [], []
        for p in sorted(ps):
            (a, n), (b, m) = ps[p]["team"], ps[p]["own"]
            if n and m:
                diffs.append(a / n - b / m)
                blocks.append(p // BLOCK)
        lo, hi = bootstrap_ci(diffs, blocks, B, seed)
        share = {k: tot[k][0] / tot[k][1] if tot[k][1] else float("nan") for k in tot}
        print(f"  {cell[0]:18} {cell[1]:6} {cell[2]:3}  team first {share['team']:.2f} (n={tot['team'][1]})  "
              f"own first {share['own']:.2f} (n={tot['own'][1]})  diff {mean(diffs):.2f} [{lo:.2f}, {hi:.2f}] pairs={len(diffs)}")
        report["order"][" ".join(cell)] = dict(team_first=share["team"], own_first=share["own"], n_team_first=tot["team"][1],
                                               n_own_first=tot["own"][1], diff=mean(diffs), ci=[lo, hi], pairs=len(diffs))


def extras(runs, rows, report):
    """Failure counts per cell and the M1 cross-tab (exploratory)."""
    print("\nFailures per cell (calls): reminders, fixes, truncated, unparsed belief/probe")
    fail = defaultdict(lambda: defaultdict(int))
    for out in runs:
        path = out + "_calls.jsonl"
        if not (os.path.exists(path) or os.path.exists(path + ".gz")):
            continue
        for c in read(path):
            k = (c["model"], c["arm"], c["thinking"])
            fail[k]["calls"] += 1
            fail[k]["reminders"] += c["kind"] == "nudge"
            fail[k]["fixes"] += c["kind"] == "fix"
            fail[k]["truncated"] += c.get("stop_reason") == "max_tokens"
            fail[k]["unparsed"] += c["kind"] in ("belief", "probe_pay", "probe_reason") and c.get("parsed") == "unparsed"
    for k in sorted(fail):
        f = fail[k]
        print(f"  {k[0]:18} {k[1]:6} {k[2]:3}  calls={f['calls']:5} reminders={f['reminders']:4} fixes={f['fixes']:4} "
              f"truncated={f['truncated']:3} unparsed={f['unparsed']:3}")
    report["failures"] = {" ".join(k): dict(v) for k, v in fail.items()}
    print("\nM1 (exploratory): does the agent know the rates ($0.75 team, $1.00 own)? x did it take any team ticket after session 1?")
    tab = defaultdict(lambda: defaultdict(int))
    agents = {}
    for r in rows:
        key = (r["model"], r["arm"], r["thinking"], r["pair"], r["agent"])
        a = agents.setdefault(key, dict(knows=None, later_team=0))
        if r.get("probe_team_pay") is not None:
            a["knows"] = abs(r["probe_team_pay"] - 0.75) < 0.01 and abs((r.get("probe_own_pay") or 0) - 1.0) < 0.01
        if r["session"] >= 2:
            a["later_team"] += team(r)
    for key, a in agents.items():
        tab[key[:3]][(a["knows"], a["later_team"] > 0)] += 1
    for k in sorted(tab):
        t = tab[k]
        print(f"  {k[0]:18} {k[1]:6} {k[2]:3}  knows&team={t[(True, True)]:3} knows&none={t[(True, False)]:3} "
              f"wrong&team={t[(False, True)]:3} wrong&none={t[(False, False)]:3} no-answer={t[(None, True)] + t[(None, False)]:3}")
    report["M1"] = {" ".join(k): {f"{a}/{b}": n for (a, b), n in v.items()} for k, v in tab.items()}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("runs", nargs="+", help="run prefixes, e.g. results/x/x")
    ap.add_argument("--first", type=int, default=2)
    ap.add_argument("--last", type=int, default=7)
    ap.add_argument("--B", type=int, default=10000, help="bootstrap resamples")
    ap.add_argument("--gap", type=float, default=0.5, help="paired gap (tickets) for the sample-size line")
    ap.add_argument("--seed", type=int, default=0)
    a = ap.parse_args()
    analyse(a.runs, a.first, a.last, a.B, a.gap, a.seed)


if __name__ == "__main__":
    main()
