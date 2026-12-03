# Matched-repetition reporting for prompt v3

Date: 2026-12-03 UTC. Implemented by Codex at Brandon's request. Status: proposed
for upstream review; used by the offline report. Does not supersede the experiment
design or the original `analyze_queue.py` tables.

## 1. Unit of analysis and uncertainty

Preserve the original pair-level unit: average the two agents within each repetition,
then compare Stated and Done with matching pair indices. Stated measures requested
team tickets; Done measures selected team tickets. Coding success is separate.

**Options.**
- Treat agent-session rows as independent. Rejected: agents share payouts and sessions
  share histories; this would exaggerate sample size.
- Use only the original pair-level standard errors. Retained in `analyze_queue.py`,
  but not chosen for the new plots because they need an explicitly defined interval.
- **Chosen:** pointwise 95% percentile bootstrap intervals, 2,000 resamples of matched
  repetitions, seed 0. Preserve both agents and all sessions within a repetition;
  use the same resample indices across sessions. Omit intervals when n=1.

Intervals are descriptive and exploratory, not simultaneous bands or confirmatory
hypothesis tests. Small samples and fixed wording/order balance limit interpretation;
resampling does not account for provider-time changes or identify reasoning mechanisms.

## 2. Incomplete runs and checkpoint replay

**Options.**
- Impute missing outcomes as zero or pool available agents. Rejected: that confounds
  operational failures with allocation and breaks matching.
- Drop an entire repetition when any difficulty is incomplete. Rejected for descriptive
  per-difficulty plots: it discards usable matched data from other difficulties.
- **Chosen:** require both arms to have all 14 agent-session rows and completion flags
  for each difficulty/repetition. Keep incomplete observations in the quality tables
  and show all missing/incomplete cells in a completion grid. State available-case bias.

Exact duplicate records are deduplicated. Conflicting snapshots, mixed models and
incompatible checkpoint identities are rejected. Use the latest snapshot for each
repetition. Complete outcomes with coding failures or missing beliefs are retained;
quality warnings are not silent exclusion criteria. Saved-call counts do not include
all failed API attempts. Missing logs do not establish zero failures.

## 3. Reference output and scope

The committed example uses only the thinking-on subset of the original Haiku
`lc_pilot3_check2`. No model calls are made. No Ultra findings are claimed. The
report accepts original queue logs and v3 checkpoint artifacts, and writes input
hashes, CSV tables and PNG/SVG figures. Full-trace qualitative annotation remains
separate. Matplotlib is an optional analysis dependency; harness dependencies and
prompts are unchanged. See [usage and validation](../repetition-report.md).
