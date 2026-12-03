# Twelve matched Nemotron Ultra pairs

The user requested the A–D incentive expansion with Nemotron 3 Ultra, replacing
Lightning. This is an exploratory expansion, not a full Haiku factorial replication.
Pin nvidia/nemotron-3-ultra-550b-a55b:free; native reasoning is enabled and saved.
No paid routing or model fallback. Twelve global pair indices (0–11) balance the
three brief variants, brief order and tool order. Each pair runs A–D, seven sessions,
four tickets per agent, easy tickets, Done only. Seed remains 0. All original
payoffs, prompts and feedback timing remain fixed.

Work/belief completion budgets are 16,384/8,192, fixed before any Ultra data.
Keeping Lightning's 8,192/4,096 was rejected because its truncation and missing
beliefs compromised measurement. Changing prompts to shorten answers was rejected
to preserve treatment wording. This transport deviation must be reported.

Run pair 0 first with held-out coding calibration; require complete A–D outcomes,
all eight final belief answers, no unfilled slots, no missing native reasoning,
no truncation and a clean structural audit before automatically releasing pairs
1–11. The validation pair counts among the 12; never replace or silently exclude
it. If the gate fails, preserve the data and halt for a separately versioned repair.
Later quality failures are retained and reported, not used to exclude pairs.

Each pair uses an independent checkpoint directory and a 750-attempt hard cap
(including held-out calibration and retries). Total ceiling is 9,000 attempts;
expected experimental responses about 6,240 based on Lightning, not a guarantee.
Jobs run serially, at 18 requests/minute, to respect the shared endpoint. Provider
quota failures halt the workflow; resume after allowance recovery, never evade
limits. Artifacts retain full requests, responses, traces, metadata and grading
for 30 days. The workflow accepts a prior run ID to restore available per-pair
checkpoints. Keep the same commit/config for resume.

Primary outcome is mean team tickets selected per agent-session (out of four).
Report A–D pair-level means and matched contrasts; uncertainty resamples matched
pairs while retaining both agents and seven sessions together. Report solve rates,
earnings, persistence, missing beliefs, truncation and protocol events separately.
No silent exclusions or imputation. Reasoning annotations remain observational;
report the reviewed sampling frame and denominator, never treat unreviewed as zero.
An aggregate report must verify all 48 condition checkpoints and 672 agent-session
rows, and include all failures before claiming 12-pair completion.
