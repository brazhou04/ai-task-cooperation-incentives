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
