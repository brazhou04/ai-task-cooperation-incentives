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

## Gemma validation update

The user approved google/gemma-4-31b-it:free. Live endpoint metadata lists
Google AI Studio with zero prompt/completion prices, native reasoning, and tools.
The account reports a 1,000-request daily allowance; 1,000 remained when checked.
However, four actual requests (one initial attempt, then three attempts with
30- and 60-second backoff) all returned HTTP 429 with
limit_source=upstream_provider_shared_pool. This is provider capacity, not an
exhausted account allowance. No successful completion or reasoning trace was received.

The reproducible probe is scripts/openrouter_preflight.py. It uses the original
v3 brief and Done tools, native API reasoning, explicit :free routing, zero maximum
prices, no fallback, and at most three attempts per call. The second turn uses a
synthetic addition ticket solely to validate the protocol; it executes no returned
code and is not a coding-performance calibration. It checks readable reasoning on
both turns and preserves exact request/response JSON without authorization headers.
Run with OPENROUTER_API_KEY in the environment:

    python -I scripts/openrouter_preflight.py

Use --model only after explicit approval for a different free model. No alternate
model is selected automatically. Raw artifacts remain in ignored results/openrouter_preflight/.

## Harness inspection and checks

Confirmed in queue_game.run_pair: payout leads are constructed after all seven
sessions, but only leads for sessions 2–7 are sent. The final belief call sends
session_closed and the belief question, not the final payout. Preserve this timing.

An existing Windows encoding bug decoded UTF-8 prompt JSON with the platform default,
corrupting the multiplication sign in itemized payout feedback. load_prompts now
explicitly reads UTF-8; prompt files and wording are unchanged. The existing unit
suite now passes seven tests, with six data-dependent tests skipped because
LiveCodeBench data has not been installed. Before the fix, test_payout_text failed.

No full backend, experimental run, coding calibration, or scientific result is
claimed. Next: resolve shared-provider capacity or approve a fallback, then finish
live validation and establish an isolated grader before running the pilot.

## Nemotron implementation update

The user approved nvidia/nemotron-3.5-lightning:free and explicitly prohibited Gemma
fallback. Two successful native-reasoning protocol requests returned take_ticket,
then submit_solution, with 686 and 215 readable reasoning characters and reported
cost zero. All experimental agents and conditions are pinned to this exact ID.

Prepared the original Done harness adapter, four versioned prompt files and
configs/openrouter_pilot.json. Persistent request ledger: 650 attempts maximum,
18 requests/minute. Successful response cache supports deterministic replay from
start without re-querying completed calls; request, model, context and code/data
fingerprints must match. Completed pair checkpoints are skipped on resume.

Expected pilot requests: 456 plus approximately six calibration calls, before
repairs and retries. Twelve matched pairs would require approximately 5,472 calls
plus calibration, exceeding the 1,000/day allowance; do not automatically scale.
The pilot covers one wording/order combination; 12 pairs cover all combinations.

Calibration uses three held-out easy tickets, excluded from the experimental pool.
All conditions use identical ticket sequences for each matched agent. This exclusion
is a documented sampling deviation from upstream. All three calibration tickets must
pass before the pilot starts. A native reasoning gap stops advancement for inspection.

The provider does not advertise JSON-schema response formatting, so the final belief
schema is transported as one forced record_beliefs tool. The original belief question
is unchanged. This API-only format adaptation is identical across all conditions.

Grading uses a non-root, read-only Linux container with no network or host mounts,
no API key, dropped capabilities, process/memory/CPU limits and a wall timeout.
The immutable local Docker image ID is recorded. The original test-comparison logic
is retained. A standard GitHub-hosted runner in this public fork avoids installing a
VM on the Windows host. The API key is supplied through a GitHub Actions secret, never
an artifact. Raw outputs/checkpoints have one-day artifact retention and are downloaded
locally for analysis. No upstream repository or PR is touched.

Offline verification: 12 tests pass, six legacy data-dependent tests skip locally.
The new synthetic fake-model test checks all seven sessions without running code.
Native reasoning is recorded separately from final responses and tool calls; it is
observational evidence, not a definitive account of internal causal mechanisms.
