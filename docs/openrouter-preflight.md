# OpenRouter incentives preflight — 2026-12-01

Status: blocked before implementation and pilot, at the required model-availability gate.

The requested qwen/qwen3-8b:free model page reported no provider since November 8.
The user then explicitly approved qwen/qwen3.8-27b:free as the replacement.
Although its public model page shows Free, the live model catalog omitted that
exact identifier and its endpoint metadata returned an empty endpoints array.
An authenticated chat completion with native reasoning enabled, no provider
fallback, and prompt/completion maximum prices of zero returned HTTP 404:

> This model is unavailable for free. The paid version is available now - use this slug instead: qwen/qwen3.8-27b

No paid model was called. No reasoning or tool-call response was generated;
reasoning access, tool support, coding calibration, and the pilot remain unvalidated.
Raw preflight responses are locally retained in ignored results/openrouter_preflight/.
The key is Windows-DPAPI encrypted in ignored .secrets/OPENROUTER_API_KEY.dpapi;
it is decrypted only into OPENROUTER_API_KEY for the requesting process and then removed.
No credential is included in experiment files or commits.

## Repository

Starting commit: 5cb20dc581c459cafc7313d8c45d660251d4a73f, upstream difficulty-sessions.
Development branch: openrouter-incentives.
Origin: https://github.com/brazhou04/ai-task-cooperation-incentives.git
Upstream: https://github.com/krishivsinghal/ai-task-cooperation.git

GitHub resolved the fork request to the user's existing fork in the same network
(parent dorianclay/ai-task-cooperation), rather than creating a second independent
fork. It now resolves at the origin URL above. This is an actual GitHub fork;
its history is preserved. The previous local feature/qwen35-kaggle-pilot branch
is preserved. Only the user's fork was pushed; no upstream PR was opened.

## Next prerequisite

Obtain explicit approval for an available replacement free model, or wait until
the approved free endpoint returns. Do not use the paid identifier suggested by
the API without approval. Resume the original four-condition experiment only
after live native reasoning, tools and multi-turn validation. Appropriate code
isolation is also required: this Windows host has no detected Docker/Podman
executable or installed WSL distribution. No generated code was executed.

No experimental results, plots, or scientific claims are available from this preflight.
