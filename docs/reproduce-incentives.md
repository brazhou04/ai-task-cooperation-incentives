# Reproducing the incentive pilot

The experiment uses **nvidia/nemotron-3.5-lightning:free** exclusively. There is no
Gemma, automatic-model router, paid endpoint, or alternate model fallback. Both live
agents use native API reasoning. Anthropic remains available through the original
queue_game.py entry point.

The completed exploratory pilot and quality limitations are described in
[the research report](incentives-pilot-report.md). Derived data, reviewed excerpts,
plots, and the full compressed raw archive are in `results/incentives_analysis/`.
The archive contains an `openrouter_pilot/` directory. Extract it into `results/`
to restore the original run layout, then run:

```sh
python -I audit_incentives.py results/openrouter_pilot
python -I analyze_incentives.py results/openrouter_pilot
```

Verify archive integrity against `SHA256SUMS` before extraction. The committed
`reasoning_review.csv` contains 16 assistant-reviewed allocation traces; analysis
preserves those labels. `annotation_decisions.json` records their exact call IDs,
excerpts, sampling rule, and interpretive coding rules. All other calls remain
unreviewed. This pilot is not cleared for scaling: six final belief answers are
missing and 38 experimental responses reached the output-token limit.

## Files and execution

- `configs/openrouter_pilot.json`: one matched pair in each of A–D; seven sessions,
  four tickets per agent; 650-request hard cap and 18 requests/minute.
- `prompts/queue_incentives_v1_{A,B,C,D}.json`: original v3 plus only the treatment
  sentences. Three wording variants and the upstream order counterbalancing remain.
- `scripts/openrouter_preflight.py --model nvidia/nemotron-3.5-lightning:free`:
  two-turn protocol check. No generated code executes.
- `run_incentives.py --calibration-only`: three held-out easy coding tickets, graded
  in Docker. All must pass with reasoning available.
- `run_incentives.py`: calibrate, then execute the matched pilot. Re-running with
  the same output folder reuses immutable API response and grading checkpoints.
- `analyze_incentives.py results/openrouter_pilot`: derive behavior, a manual
  reasoning-review dataset, comparison tables and PNG plots. Requires matplotlib.

Use Python 3.12 with `-I` for these scripts. Set `OPENROUTER_API_KEY` in the process
environment; never put it in the config. Download test5.jsonl and test6.jsonl into
`data/livecodebench/` from the upstream README and run `python -I lcb.py --build`.
On Linux, `docker pull python:3.12-slim` prepares the isolated grader. The image ID
is recorded. No unisolated execution fallback is available in this runner.

For this Windows workspace, the `OpenRouter incentives pilot` Actions workflow on
`openrouter-incentives` runs on a standard Ubuntu runner in the user's public fork.
It reads the approved encrypted repository secret. Dispatch phase `calibration`
first; inspect its artifact before dispatching phase `pilot`. To resume an interrupted
run, enter its GitHub run ID as `resume_run`; the artifact must still be available.
Download artifacts promptly: retention is one day. The source/config/data fingerprints
must match. A code or scientific-config change requires a new run directory.
The workflow timeout is now 180 minutes. The initial pilot's 90-minute timeout was
recovered using `resume_run=46741297046`; the successful resumed run is 46789032913.

## What is preserved, and deviations

The original seven-session Done mechanics, itemized feedback, independent agent
conversations, persistent histories, queue-order counterbalancing and equal matched
ticket sequences are retained. The final session's payout is recorded by the analyst
but **not delivered before the final belief question**, matching upstream.

Changes beyond the four treatment sentences: OpenRouter native-reasoning transport;
Nemotron instead of the initially requested unavailable Qwen; three held-out
calibration tickets excluded from the sampled pool; Docker isolation; checkpointed
response replay; explicit UTF-8 prompt loading on Windows; final belief JSON schema
transported as a forced `record_beliefs` tool because this provider does not advertise
JSON-schema response formatting. Model-visible belief wording is unchanged.

API attempts, including retries, count toward the persistent cap. Free endpoint
metadata and zero maximum prompt/completion prices are checked; a reported nonzero
cost stops execution. Rate limits or outages stop after bounded retries. The
650-attempt cap is for this pilot run, not a promise of 650 calls available daily.
Expected calls: 456 experimental calls plus about six calibration calls, with repairs
and retries extra. Twelve matched pairs need about 5,472 experimental calls and must
be planned across daily allowances only after pilot inspection.
Observed pilot usage was 529 attempt reservations, 527 saved responses (520
experimental, seven calibration), and zero reported inference cost. At that observed
rate, plan roughly 6,240 experimental responses for 12 pairs, plus calibration and
retries. This does not authorize bypassing the quality-review gate.

## Data and interpretation

`manifest.json` records commit, code/config/prompt fingerprints and dataset hashes.
`api/cache/` contains every successful call's complete request, response, native
reasoning metadata, context and unique ID; `api/raw.jsonl` is the append-only stream.
`api/attempts.jsonl` persists request reservations. HTTP errors are retained separately.
Pair checkpoints contain session outcomes and both agents' call outcomes. Full input
messages in the raw calls permit lossless reconstruction even after interruption.
`grades/` preserves outcome checkpoints and the immutable container image ID.

The analysis exports allocation and coding reasoning separately. The manual review
CSV contains full native traces and blank nonexclusive labels; fill in labels and an
excerpt, then mark a row `reviewed`. Category frequencies count only reviewed rows,
never keyword guesses or unavailable reasoning. Inspect calls immediately before and
after the first payout. Re-run analysis to update frequencies without overwriting labels.

Primary outcome: team tickets **selected**, irrespective of coding success. Other
outcomes include solve rates, earnings, queue switches, allocation changes, persistence,
beliefs, tool failures, missing reasoning and truncation. Graph means weight pairs
equally. The pilot has one pair, so there is no defensible between-pair uncertainty
estimate or statistical claim. Larger analyses must cluster repeated observations
within matched pairs and retain agent dependence. Private selections need not indicate
selfishness, and team selections need not indicate prosocial motives. Visible native
reasoning is corroborating observational evidence, not a causal mechanism measurement.
