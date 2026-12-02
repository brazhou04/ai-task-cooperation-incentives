# Reproducing the intention-exchange pilot

Branch: `codex/intention-exchange`, user fork `brazhou04/ai-task-cooperation-incentives`.
See the [design record](decisions/2026-12-02-intention-exchange.md) for alternatives,
four cells, calibration gate, request forecast, information boundaries and deviations.

Use Python 3.12, dataset preparation from the existing README, and Linux Docker with
`python:3.12-slim`. Never execute generated code directly on Windows. Supply the key
only through the environment or the approved GitHub repository secret.

```sh
python -I -m unittest discover -s tests
python -I run_intentions.py --calibration-only
# Inspect calibration.json and full raw responses before proceeding.
python -I run_intentions.py
python -I analyze_intentions.py results/intentions_pilot
```

The runner uses the standard library; analysis additionally requires matplotlib.
In this Windows workspace use the `Nemotron intention exchange` Actions workflow
on this branch. Dispatch calibration first, then, after inspection, pilot with the
calibration run ID as `resume_run`. Later interruptions use the same restore process.
The `intentions-checkpoints` artifact is retained seven days; download it promptly
for durable local storage. Raw data is gitignored; commit code and small summaries.

Resumption requires identical code, config, prompt and dataset fingerprints.
Analysis/documentation changes do not change scientific identity. Changed capacity,
model, prompt or budget requires a new output directory. Old runners are unchanged.

Pair-cell checkpoints contain both plans, session records, calls, exact conversations
and pending final tool results. API cache/JSONL contains full requests and native
responses, reasoning, provider and usage metadata. Grade checkpoints preserve isolated
outcomes. Analysis exports behavior, comparisons, an intended-versus-selected plot,
separate reasoning, an annotation template and structural audit. Unreviewed labels
remain blank. No final payout or belief query is sent in this one-session protocol;
earnings are calculated for analysis. The private condition still elicits intentions,
so the comparison measures receipt of the teammate's plan rather than elicitation.

`paired_contrasts.csv` reports differences on within-pair agent means: high minus
low beta at each visibility level, and exchange minus private at each beta. These
are descriptive contrasts for the one-pair pilot, not independent ticket-level tests.
Full derived reasoning/call files are retained locally and gitignored along with raw
checkpoints; the branch contains small summaries and selected review excerpts.

## Additional $0.50 / $1.00 conditions

Select reward_grid=additional in the Actions workflow, with phase=pilot and no
resume_run for a fresh run. The runner performs its calibration gate first.
For local Linux reproduction use:

```sh
python -I run_intentions.py --config configs/intentions_additional.json --out results/intentions_additional
python -I analyze_intentions.py results/intentions_additional --output results/intentions_additional_analysis
```

Actions uses its own fresh results/intentions_pilot directory; download that run's
artifact into local results/intentions_additional. Never restore the original grid's
artifact into the additional run: the config/source identity must match exactly.
The earlier raw data remain reproducible with their recorded code commit.

## Five-cent private reward

Select reward_grid=five_cents and phase=pilot for a fresh Actions run. Locally:

```sh
python -I run_intentions.py --config configs/intentions_five_cents.json --out results/intentions_five_cents
python -I analyze_intentions.py results/intentions_five_cents --output results/intentions_five_cents_analysis
```

Download this run's artifact into results/intentions_five_cents. There is one beta
and two visibility conditions, so no within-batch high-minus-low beta contrast.

## Ultra at $0.50 / $1.00

Select reward_grid=ultra and phase=calibration first. After inspecting calibration,
select phase=pilot and resume_run=<successful Ultra calibration run>. Model and
prompt fingerprints must match; never restore Lightning checkpoints into Ultra.
Download the pilot artifact to results/intentions_ultra, then run:

```sh
python -I analyze_intentions.py results/intentions_ultra --output results/intentions_ultra_analysis
```

The corresponding runner config is configs/intentions_ultra.json. Prompt v2 changes
only the misleading invalid-tool reply; the documented comparison retains that
difference rather than silently rewriting previous Lightning results.
