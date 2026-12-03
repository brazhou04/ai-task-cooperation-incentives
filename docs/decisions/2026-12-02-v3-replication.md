# Corrected scope: lc_pilot3_check2 replication

The user clarified that the target is results/lc_pilot3_check2, not the A–D incentive
study. Cancelled workflow 47010743417; none of its responses will enter this dataset.
This decision supersedes the Ultra incentive-expansion decision for the active run.

Use the original prompts/queue_game_v3.json unchanged. Twelve matched pair indices,
easy/medium/hard, Stated/Done, seven sessions, capacity four, seed zero, flat $0.75
team reward and $1 own reward. The target is 72 complete pair-runs, 1,008
agent-session records and 4,032 ticket slots. Native reasoning stays on; the original
thinking-off subset is excluded by the user's request. This is exploratory replication.

Reuse queue_game.run_pair, design, brief, tools, sampling and seed construction.
Use each entire original difficulty pool, without excluding calibration tickets.
The original run had no separate calibration. Preserve the original 16,000 work /
4,000 belief completion limits. Ultra replaces Haiku; OpenRouter native reasoning,
forced belief tool transport, Docker grading, serial execution and durable replay
are transport/platform deviations. No added payment disclosures or objectives.

Pair 0 runs all six cells first. A clean audit (complete data, no missing reasoning,
truncation, missing final beliefs or unfilled slots) releases pairs 1–11 automatically.
Pair 0 remains in the dataset. Failures are preserved, never silently replaced.
All later quality warnings are reported. No coding-success threshold excludes hard
problems. Identical source/config/data fingerprints are required for resume.

Each matched pair has its own 900-attempt cap and 18 request/minute rate. Jobs run
serially; quotas stop the workflow. Retain checkpoints for 30 days. Artifacts have
ultra-v3-pair names to prevent mixing with the cancelled A–D run. No paid fallback.

Report original analyze_queue tables and paired Done-minus-Stated contrasts per
difficulty and session, with uncertainty across 12 matched pairs. Preserve paired
agents and sessions in resampling. Report all truncation, parser, tool and belief
failures. Reasoning interpretation is exploratory and observational. Do not claim
completion until all 72 cells and 1,008 rows are present and audited.
