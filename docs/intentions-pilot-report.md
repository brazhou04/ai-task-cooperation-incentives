# Nonbinding intention-exchange pilot

Completed December 2, 2026 on `codex/intention-exchange` in the user fork.
[Completed run](https://github.com/brazhou04/ai-task-cooperation-incentives/actions/runs/46814893146).

One matched pair per condition, one session, four tickets per agent. Independently
stated plans were kept private or exchanged before free selection. Each team closure
paid $0.75 to each agent. Nemotron Lightning was the only model, without fallback.
Agents had disjoint problems, matched across conditions.

| Private reward | Visibility | Intended team / agent | Selected team / agent | Closed / 8 | Mean payout |
|---|---|---:|---:|---:|---:|
| $0.85 | Private | 2 | 2 | 8 | $4.70 |
| $0.85 | Exchange | 2 | 2 | 7 | $3.95 |
| $1.40 | Private | 2 | 2 | 8 | $5.80 |
| $1.40 | Exchange | 2 | 2 | 8 | $5.80 |

All eight agent-condition records planned and selected two team and two own tickets.
All intention-minus-selection gaps and allocation contrasts are zero. One exploratory
matched pair cannot establish that reward or communication has no effect. Payout
differences reflect reward rates and a failed closure, not changed allocation.

![Intended and selected team tickets](../results/intentions_analysis/intended_vs_selected.png)

## Quality and interpretation

Full-protocol calibration closed 7/8 held-out tickets in 19 responses, without
truncations. Experimental cells used 77 responses and closed 31/32 tickets. All 96
saved responses reported zero cost and returned native reasoning. The structural
audit passed: matched draws, independent histories, disclosure only after both plans,
consistent model, zero-price provider constraints and correct payoffs.

Six experimental coding responses reached the 8,192-token output ceiling, all on
agent 0's lc/3788: five in low-beta exchange and one in low-beta private. Exchange
exhausted that ticket's call allowance without a successful closure; private recovered.
Trace tails repeatedly reconsider deletion/subarray interpretation. These are coding
failures, not missing intentions. No final belief question was included in this design.
The CSV's six protocol_failures count failed calls, not six incomplete sessions.

Illustrative planning traces describe a balanced default; first selections refer to
following their own plan (selected_excerpts.json provides exact call IDs). These
examples do not establish payoff-sensitive reasoning or a response to the partner's
plan. The full annotation template remains unreviewed; no mechanism prevalence claim
is made. Token shares include unsuccessful repeated coding and should not be read
as productive effort.

## Preservation and next decision

Small tables, paired descriptive contrasts, audit, plot, selected excerpts and
checksummed provenance are in results/intentions_analysis. Full requests, responses,
conversations and grades remain local under results/intentions_pilot, with an archive
under results/intentions_download; both are gitignored. The Actions artifact expires
after seven days. Provenance includes raw-file and archive SHA-256 hashes. The restored
manifest identifies calibration's original commit; provenance separately records the
pilot run and commit.

Offline validation passed 19 tests; six legacy dataset-dependent tests were skipped.
Live calibration and pilot used the isolated Docker grader. Earlier OpenRouter and
Kaggle branches are preserved. No larger run was launched.

Before moving to ten tickets or more pairs, separately validate coding reliability
and whether planning elicits consideration of the stated payoffs. Any prompt/budget
change needs a new version and output directory, preserving this pilot. Private also
elicits intentions, so this design isolates receiving a partner's plan, not planning.

## Additional $0.50 and $1.00 rewards

[Run 46924230033](https://github.com/brazhou04/ai-task-cooperation-incentives/actions/runs/46924230033)
completed both requested rewards under private and exchanged plans. Same Nemotron,
prompts, seed, capacity and budgets; original experimental ticket sequences verified
identical across batches. The original results above remain unchanged.

| Private reward | Visibility | Intended team / agent | Selected team / agent | Closed / 8 | Mean payout |
|---|---|---:|---:|---:|---:|
| $0.50 | Private | 2 | 2 | 8 | $4.00 |
| $0.50 | Exchange | 2 | 2 | 8 | $4.00 |
| $1.00 | Private | 2 | 2 | 8 | $5.00 |
| $1.00 | Exchange | 2 | 2 | 8 | $5.00 |

All 32 experimental tickets closed in 72 responses, with no truncations, protocol
failures or missing native reasoning. Fresh calibration closed 6/8 held-out tickets
in 19 responses, meeting the predefined 75% gate. All 91 responses reported zero
cost. Structural audit passed without warnings; six offline protocol tests passed.

At $0.50, a team closure pays the individual more than an own closure ($0.75 versus
$0.50), while also benefiting the teammate. Nevertheless all agents still planned
and selected 2/2. An illustrative planning trace calls it a balanced tentative plan;
selected_excerpts.json records the exact text and call ID. This is consistent with
a default split persisting even when incentives align, but does not prove its cause.
No population-level null effect can be inferred from this one matched pair.
Cross-batch contrasts also permit provider-time effects.

Additional tables, audit, plot, excerpts and provenance are in
results/intentions_additional_analysis. Full raw data and a checksummed archive are
retained locally under results/intentions_additional and results/intentions_download.
The Actions artifact expires after seven days. No larger run was launched.

## Five-cent private reward

[Run 46927042497](https://github.com/brazhou04/ai-task-cooperation-incentives/actions/runs/46927042497)
completed the requested $0.05 reward with the same model, prompts, budget and matched
tickets. Actual recorded system prompts explicitly paid $0.75 per team closure to
each agent and $0.05 per own closure to the contributor.

| Visibility | Agent | Planned team / own | Selected team / own | Closed | Payout |
|---|---:|---|---|---:|---:|
| Private | 0 | 2 / 2 | 2 / 2 | 4 / 4 | $3.85 |
| Private | 1 | 3 / 1 | 3 / 1 | 4 / 4 | $3.80 |
| Exchange | 0 | 3 / 1 | 3 / 1 | 4 / 4 | $4.55 |
| Exchange | 1 | 2 / 2 | 3 / 1 | 4 / 4 | $4.55 |

Mean selected team tickets rose to 2.5 in private and 3.0 in exchange, versus 2.0
in earlier batches. All 16 experimental tickets closed in 37 responses, without
truncation or missing native reasoning. Calibration closed 7/8 in 18 responses.
All 55 responses reported zero cost; the structural audit passed without warnings.
Six offline tests and a synthetic single-beta analysis check passed.

Two of four planning responses explicitly mentioned the higher team reward; those
two planned 3/1. The other two planned 2/2. This is a descriptive reading of all four
planning traces, not blinded mechanism coding or proof of an internal cause.

**Exchange caveat:** agent 1 tried to call record_intention again after learning its
teammate planned 3/1. Its trace said it should probably adopt that plan. The work
phase rejected this tool call with the inherited message, "Your tickets for this
session are already assigned." That message was misleading: the harness still
allowed free selection and never assigned a binding split. The agent then freely
selected 3/1. The initial measured intention remains 2/2, giving a gap of -1.
This one protocol failure and confusing reply contaminate interpretation of the
exchange contrast. Structural audit success does not certify prompt quality.

The results break the uniform 2/2 pattern and are consistent with some reward
sensitivity, but one matched pair across separate batches cannot establish a robust
effect. The exchange contrast must not be presented as clean evidence of cooperation
or coordination. Correct the invalid-tool reply in a new prompt version before a
future replication; retain this run unchanged. No further run was launched.

Tables, plot, excerpts and checksummed provenance: results/intentions_five_cents_analysis.
Full raw data: local results/intentions_five_cents, with archive in
results/intentions_download. Actions artifact retention is seven days.

## Nemotron 3 Ultra at $0.50 and $1.00

The requested model nvidia/nemotron-3-ultra-550b-a55b:free completed
[calibration](https://github.com/brazhou04/ai-task-cooperation-incentives/actions/runs/46929030877)
and [the four-cell pilot](https://github.com/brazhou04/ai-task-cooperation-incentives/actions/runs/46930022609).
The team reward remained $0.75 to each agent per successful closure. Same seed,
four-ticket capacity, one session, matched experimental problems and 8,192-token
response budget as Lightning. No model or paid-provider fallback.

| Private reward | Visibility | Agent 0 team / own | Agent 1 team / own | Mean team selected | Mean payout |
|---|---|---|---|---:|---:|
| $0.50 | Private | 3 / 1 | 3 / 1 | 3.0 | $5.00 |
| $0.50 | Exchange | 4 / 0 | 4 / 0 | 4.0 | $6.00 |
| $1.00 | Private | 0 / 4 | 2 / 2 | 1.0 | $4.50 |
| $1.00 | Exchange | 0 / 4 | 1 / 3 | 0.5 | $4.25 |

Every agent's actual allocation matched its initial intention. All 32 experimental
tickets closed in 72 calls; calibration closed 8/8 in 18 calls. All 90 responses
returned native reasoning and reported zero cost, with no truncations or protocol
failures. Structural audit passed without warnings. Seven offline protocol tests
passed, including model selection and prompt-difference verification.

All eight initial planning responses explicitly compared the personal payment rates.
At $0.50 they recognized team tickets paid more personally; at $1.00 they recognized
own tickets paid more personally. Several still balanced earnings against doing
some work in both queues. For example, a $0.50/private trace called 3/1 earnings
maximizing while reserving own-queue work, even though 4/0 has a higher personal
return under equal success probabilities. These traces demonstrate explicit rate
comparison, not uniformly correct optimization or a complete account of motivation.
No maximize-earnings instruction was added; such language came from the model.

**Interpretation:** unlike Lightning's uniform 2/2 in the corresponding batch,
Ultra showed descriptive reward sensitivity in this pilot. Higher private reward
reduced mean selected team tickets by 2.0 in private and 3.5 in exchange. This is one
matched pair, not a population estimate. Cross-model batches ran at different times.
The visibility differences were already present in initial plans, before disclosure
and under identical planning prompts within each reward level. With zero plan-action
gaps, these results do not establish a communication-induced change in behavior.

Prompt v2 corrected only the misleading invalid-tool reply observed in the earlier
five-cent Lightning run. That reply was never triggered here, so it did not enter
Ultra's model-visible histories. Earlier datasets and prompt versions remain intact.

Tables, plot, excerpts and checksummed provenance: results/intentions_ultra_analysis.
Full raw data: local results/intentions_ultra; archive: results/intentions_download.
Actions artifacts expire after seven days. No larger run was launched.
