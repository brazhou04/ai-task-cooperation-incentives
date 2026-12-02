# One-pair exploratory Nemotron pilot

See [the report](../../docs/incentives-pilot-report.md) and
[reproduction instructions](../../docs/reproduce-incentives.md).

- `raw_pilot.tar.gz`: complete raw checkpoint directory, including exact API
  requests/responses and native reasoning, all four pair outcomes, held-out
  calibration, grader outcomes, provider metadata, and the attempt ledger.
  Extract into `results/` to restore `results/openrouter_pilot/`. No credentials.
- `behavior.csv`: 56 agent-session rows; primary outcome is team tickets selected,
  not closed. Payouts are simulated game earnings. Missing beliefs are blank.
- `comparison.csv`: condition means, closure rates, allocation persistence, work
  protocol failures, truncation, missing reasoning, and usable final belief counts.
  Protocol failures include rejected extra tool calls and exclude belief failures.
  Per-session truncation counts cover work calls; condition totals also include the
  final belief call, which the original harness labels session 8.
- `reasoning.jsonl`: available experimental native reasoning separated from final
  messages/tools, with allocation/coding/belief phase and payout/outcome context.
  Its blank annotation fields are the unreviewed extraction template.
- `call_outcomes.jsonl`: experimental call outputs, tools, usage and metadata;
  complete input histories are in the raw archive.
- `reasoning_review.csv`: full traces with 16 assistant-reviewed allocation calls;
  other labels are blank, not zeros. `annotation_decisions.json` gives the fixed
  sample, exact-source excerpts, coding decisions, and additional coding rules.
- `reasoning_frequencies.csv`: the 11 nonexclusive categories among reviewed calls
  only (four calls per condition). The supplementary personal-return comparison
  is in the review CSV and report, separate from the stricter joint marginal category.
- `average_allocations.png`, `individual_allocations.png`: seven-session paths;
  overlapping paths use different line/marker styles. No inferential error bars.
- `audit.json`: structural checks pass, with explicit quality warnings. This does
  not clear the pilot for scaling.
- `manifest.json`, `grader.json`: original fingerprints and container identity.
- `SHA256SUMS`: checksums for every other file here. Artifact bytes are preserved
  across Git checkouts with a scoped `.gitattributes` rule.

All 527 saved responses report the pinned Nemotron model, Nvidia provider, and zero
cost. There were 529 reserved attempts, including retries/interruption. The experiment
contains 520 responses; the remaining seven belong to the three-ticket calibration.
Six of eight final beliefs are unavailable and 38 experimental responses hit the
token limit. These are retained limitations, not repaired or imputed outcomes.

The 224 ticket choices are dependent observations from one matched pair across
four treatments. Do not treat them as independent experimental replications.
