# Repetition report and figures

This tool adds offline reporting for original prompt-v3 thinking-on records.
It does not change or launch experiments. The
[analysis decision](decisions/2026-12-03-repetition-report.md) records the statistical
unit, uncertainty estimates and treatment of incomplete runs.

Install `python -m pip install -r requirements-analysis.txt`. From the repository
root, analyze downloaded v3 checkpoint artifacts (extract their ZIPs first):

```sh
python -X utf8 -I analyze_repetitions.py path/to/extracted-artifacts --expected-pairs 12 --out results/ultra_repetition_report --label "Nemotron Ultra v3 replication"
```

You may supply multiple artifact directories before the options. For each repetition,
use the latest checkpoint snapshot; identical duplicates are deduplicated, conflicting
snapshots stop with an error. Different source/config/dataset identities cannot be
combined. Original queue output prefixes are also accepted. Do not mix models or
A–D incentive runs. Run from the repository root. The expected count defaults to 12.
A partially completed dataset produces an explicitly partial report, not invented data.

Open `report.html` in a browser. Output includes three figures, each in PNG and SVG:
allocations across sessions, paired Done-minus-Stated gaps with repetition paths,
and completion by repetition/condition. Six CSV tables and input hashes accompany it.
Report quality tables include incomplete observations and missing beliefs. Saved call
counts cannot establish the number of failed API attempts; attempt ledgers remain
in raw artifacts. An empty/missing calls file cannot establish error-free inference.

Primary estimates require both arms complete for that difficulty and repetition.
Two agents are averaged within each matched repetition; pointwise 95% percentile
bootstrap intervals resample repetitions, preserving agents/sessions together. The
same deterministic resampling is used at each session. Intervals are omitted for
one repetition. No hypothesis tests or multiplicity correction are claimed. Report
available-case results as exploratory, especially when failures affect coverage.

The bundled preview is **original Haiku data, not new Ultra results**:

```sh
python -X utf8 -I analyze_repetitions.py results/lc_pilot3_check2/lc_pilot3_check2 --expected-pairs 1 --out results/repetition_report_haiku_reference --label "Haiku v3 reference — original one-repetition check"
python -X utf8 -I -m unittest discover -s tests -p test_repetition_report.py
```

The preview uses only thinking-on observations. Twelve-repetition completion means
72 complete condition runs and 1,008 agent-session records, not 12 independent
observations per agent or per ticket. Regenerate this report after downloading
new replication artifacts. Full-trace qualitative coding
is a separate analysis and is not inferred from keywords here.
