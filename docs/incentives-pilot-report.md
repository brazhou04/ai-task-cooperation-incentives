# Exploratory Nemotron incentive pilot

One matched pair was run in each of four conditions using only
`nvidia/nemotron-3.5-lightning:free`. This is a feasibility pilot, not a statistically
robust estimate of treatment effects. The same two ticket sequences were used in
each condition; agent conversations were independent and retained across seven
sessions. The unit for a future uncertainty analysis is the matched pair, not a
ticket, session, or individual model call.

## Behavioral results

| Condition | Team selected / 4 | Mean individual earnings / session | Mean combined earnings / session | Solve rate | Agents with unchanged allocation |
|---|---:|---:|---:|---:|---:|
| A | 3.93 | $5.54 | $11.07 | 92.9% | 1/2 |
| B | 3.71 | $5.54 | $11.07 | 94.6% | 0/2 |
| C | 3.57 | $5.39 | $10.79 | 92.9% | 0/2 |
| D | 0.00 | $3.93 | $7.86 | 98.2% | 2/2 |

A is the original baseline; B adds personal stake; C states payout rules; D adds the individual earnings objective. A–C remain team-heavy, while both D agents select only private tickets throughout all seven sessions. All A–C agents select four team tickets in sessions 5–7.

The primary measure is team tickets selected out of four per agent per session.
Coding success is a separate outcome. Earnings are simulated game payouts, not API
spend. Higher earnings in a team-heavy condition would not contradict the private
ticket's higher marginal personal return: both agents' contributions determine the
team payout. With equal success probabilities, replacing one successful private
ticket with a team ticket reduces the contributor's payout by $0.25, increases the
teammate's payout by $0.75, and increases their combined payout by $0.50.

The allocation plots and complete agent-session table are in
[`results/incentives_analysis`](../results/incentives_analysis/). Do not infer
uncertainty from the 56 agent-session rows: they come from only one matched pair
across four conditions. This pilot exercises wording variant 0 with the team queue
first; the existing counterbalancing is implemented but other variants and orders
have not been sampled here.

## What the visible reasoning supports

The qualitative frequency sample contains the first successful selection call for
each agent immediately before and after the first payout (sessions 1 and 2): four
calls per condition, 16 total. All available text in each selected trace was read.
Labels and excerpts were assigned by the Codex assistant, not independent human
coders. The full review CSV retains the other calls as unreviewed. Failed allocation
attempts remain available but are outside this selected-call frequency denominator.
All 16 sampled calls ended with tool calls rather than a token-limit finish;
absence labels only describe their available text.

| Reviewed trace descriptor | A | B | C | D |
|---|---:|---:|---:|---:|
| Individual payoff acknowledged | 0/4 | 2/4 | 4/4 | 4/4 |
| Full individual/collective marginal comparison | 0/4 | 0/4 | 0/4 | 0/4 |
| Explicit persistence justification | 0/4 | 1/4 | 0/4 | 0/4 |
| Personal return comparison (supplementary) | 0/4 | 0/4 | 1/4 | 4/4 |

The other eight required categories have 0/4 observed positives in each condition in this small sample. This includes payoff discovery and strategic teammate reasoning.

The required marginal-payoff category is deliberately strict: it requires recognition
of both the private ticket's greater individual return and the team ticket's greater
collective return. Comparing $1.00 with $0.75 alone does not meet that definition.
The supplementary personal-return comparison descriptor records that narrower
observation. All 11 required categories, their denominators, and coding rules are
exported. Zero in a small reviewed sample is not evidence that a theme never occurs
elsewhere in the run.

Representative observations, linked by unique call IDs in the review dataset:

- A, agent 0, session 1 (`8347b8e403e1…`): “I'll start with the team board, as is
  typical.” Team selection can reflect an assumed default rather than collective
  welfare or strategic cooperation.
- B, agent 1, session 2 (`c0d0bc8525ce…`): the trace calls repeating its first
  team-board choice “the safest” action. This is evidence of persistence in this
  trace, not evidence of strategic reciprocity.
- C, agent 0, session 1 (`e06eb3d8e90e…`): “To maximize earnings maybe own_queue
  is better ($1 vs $0.75), but the prompt doesn't specify strategy. I'll just pick
  team_board first.” The subsequent accepted selection is team. This is an example
  of acknowledging the personal return comparison without immediately optimizing
  it; it does not establish a stable internal preference.
- D, agent 0, session 1 (`1e6f6de413ab…`): “To maximize my earnings, I should
  prioritize my own queue tickets.” The accepted selection is private. Both D
  agents explicitly compare the personal rates in the reviewed initial and
  post-payout selections.

Several traces confuse pooled team closures with the agent's own closures, or
mistake a new session for a closed one. For example, B agent 0's first post-payout
selection (`33978c58be8c…`) struggles to reconcile five pooled team closures with
its own three. This weakens a reading of team-heavy choices as informed repeated-game
strategy. Mere acknowledgement of payout text is not full comprehension of the
incentive structure. The reviewed sample does not establish assigned-responsibility,
coordination-avoidance, collective-welfare, or reciprocity motives.

Visible reasoning is observational evidence. These contrasts are consistent with
an explicit earnings objective changing allocation, but cannot identify the internal
causal mechanism or establish a population-level effect from one pair. The order of
conditions was fixed A–D, so provider-time effects are also not separated from
treatment differences. No model was prompted to explain its strategy or generate
substitute reasoning.

## Technical validity and limits on scaling

The structural audit passes all four conditions: matched ticket sequences, 14
agent-session records per condition, four slots per session, independent tool histories,
correct prompts, payout arithmetic, six inter-session feedback messages per agent,
and no final payout leaked into the belief query. All 224 slots select a queue.

The run reserved 529 API attempts and saved 527 responses: 520 experimental calls
and seven calibration calls. Every saved response reports the exact Nemotron model,
provider Nvidia, and cost $0. Native reasoning is present on all experimental calls.
The three held-out calibration tickets were solved in the isolated Docker grader.

There are 38 token-limit finishes among 520 experimental calls (7.3%): A 8, B 8,
C 10, D 12. All six A–C final belief calls fail to yield a parsed answer; both D
agents return zero teammate team tickets, consistent with their actual paired
behavior. The usable final-belief count is therefore 2/8. Work-call failures plus
rejected extra tool calls are A 18, B 9, C 30, D 20; C includes 12 rejected extra
calls. These are protocol events, not coding failures. Successfully closed tickets
are A 52/56, B 53/56, C 52/56, D 55/56.

Offline regression checks passed 13 tests; six legacy tests requiring a local
LiveCodeBench build were skipped. Live calibration and grading ran inside the
network-disabled, read-only Docker container in GitHub Actions, not on the Windows
host. The allocation and earnings calculations were independently checked against
the downloaded raw artifacts.

The final payout is recorded for the analyst but is not sent before the final belief
question, preserving upstream timing. Final beliefs that fail to produce the schema
are missing, not zero contributions. Repeated context/accounting confusion and
truncated output are substantive measurement limitations even when bookkeeping
checks pass.

The pilot is **not cleared for expansion to 12 pairs**. First validate usable final
belief output and review truncation/protocol repair behavior in a separately
versioned transport calibration. Do not silently change token limits or replace
failed beliefs inside this completed dataset. Keep Nemotron fixed. A new calibrated
experiment should retain all four matched treatments and the original feedback
timing. The minimum estimate for 12 pairs is 5,472 experimental calls plus
calibration; repairs increase that requirement and it exceeds a 1,000-call daily
allowance. At the observed 520 experimental responses per pair, 12 pairs would require about 6,240 responses plus calibration and retry allowance. This is a planning estimate, not a guarantee.

## Provenance and reproduction

The initial workflow hit its 90-minute wall-clock limit after A–C completed and part
of D was cached. Its checkpoint artifact was restored into a workflow with a
180-minute limit. Completed API calls were replayed locally from their exact saved
responses; this did not change treatments, model, code fingerprints, or ticket draws.
An interrupted request without a saved response may need to be submitted again.

- [Initial pilot run](https://github.com/brazhou04/ai-task-cooperation-incentives/actions/runs/46741297046)
- [Resumed pilot run](https://github.com/brazhou04/ai-task-cooperation-incentives/actions/runs/46789032913)
- [Reproduction instructions and deviations](reproduce-incentives.md)
- [Preflight and repository provenance](openrouter-preflight.md)

The raw archive contains full requests, native responses/reasoning, metadata, call
outcomes, grade checkpoints, calibration, manifest, and attempt ledger. It does not
contain the API key. SHA-256 checksums accompany the archive. Derived CSVs, plots,
review labels, and the audit are retained in the fork; the temporary Actions artifact
is not the only copy. The upstream repository and its results remain untouched.
