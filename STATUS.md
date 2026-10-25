# Delivery status

**Pilot evaluation and exploratory review are complete: 83/100 strict benchmark successes. The selectable/resumable exploratory CLI is implemented; no new collection has started. The agent goal remains paused; no original main collection or technical freeze exists.**

Updated 2026-10-24. Current active configuration: qwen3.5:9b, think:true, **stream:true** under [Amendment 3](protocol/amendment-3-streaming.md). The model, ten suffixes, benchmark, seeds, context/output budgets, timeout and 4920-job main design are unchanged.

| Requirement | Evidence / status |
|---|---|
| Original automated tests | Reproduced: all 79 passed from commit 12e6826 |
| Current automated tests | **151 passed**; original contracts plus incremental selection, baseline reuse, append/resume, transport-budget renewal, process SIGKILL recovery, telemetry persistence, runtime changes, subset statistics/figures, and persistent resource stops. Evidence: validation/takeover/incremental-cli-final-tests-03.log |
| Real Docker integration | Previously passed all five deliberate examples and official reference/malformed checks on HumanEval+ and separately MBPP+ |
| Exact model observed | d63f830f28d515fefea546f213fca7a75e9dd5176ef51a6deabc952d1c99a911; nvfp4, MLX, reported 9.7B; refreshed read-only check confirms Ollama 0.40.11 |
| Hardware | Apple M2, 8 CPU cores, fixed 24 GiB unified memory; Docker VM approximately 8 GB; model runs natively in Ollama |
| Earlier nonstreaming warm-ups | Two responses, separately preserved. Pilot-03 halted on initial-load swap; pilot-04 warm-up passed. |
| Earlier scored pilot | thinking-pilot-m2-20261024-04: **4 of 100 captured and evaluated** using Docker; fourth response reached 8192 tokens with thinking only and remains a retained formatting failure |
| Earlier pilot halt | Fourth request completed in 516.38 s; swap growth 1.60 GiB exceeded the original 1 GiB gate; available RAM remained at least 2.26 GiB |
| Memory-policy discussion | Amendment 2's revised cutoffs are implemented but provisional, and have not been validated as appropriate hardware limits. User questioned them; streaming approval does not resolve that discussion. |
| Streaming implementation | Exact raw NDJSON and arrival logs preserved per attempt; thinking/content assembled separately; only completed final content extracted; terminal responses recovered without another generation |
| Real streaming validation | Passed in thinking-stream-pilot-m2-20261024-02: stop completion, 480 aggregate output tokens, separate thinking/final fields, 32.03 s, minimum 4.38 GiB RAM, no swap growth |
| Current pilot | thinking-stream-pilot-m2-20261024-02: 100/100 generations complete; all raw/request/extracted artifacts verified; no truncation or formatting failures; all 100 evaluated with eval-v2-findzero-fix |
| Runtime transition | User accepted updating Ollama 0.40.10 → 0.40.11 during this technical pilot. Remaining three jobs completed with before/after runtime checks and a separate warm-up; original artifacts unchanged. See Amendment 4. |
| Unstarted/blocked plans | pilot-05 was never created; streaming pilot-01 stopped at the Docker lookup gate before model requests |
| Main study | Not started; no freeze, main observations, inferential results or empirical publication figures |

Original requests, raw bodies, extracted files, attempts, telemetry and evaluations remain unchanged. No comparative pilot correctness was used to select settings. All earlier run trees remain distinct. The current run retains the documented provisional resource gates without further relaxation. All 100 pilot generations and evaluations plus technical review/freeze remain required before main collection.

Evidence: validation/takeover/image-resolution-tests.log; validation/takeover/real-streaming-warmup-02.json; protocol/amendment-3-streaming.md; protocol/engineering-audit-2026-10-24.md. Historical planned manifests and source snapshots identify their original settings and are not a current technical freeze.

## User-requested outcome review

Baseline 9/10; No mistakes. 8/10; NO MISTAKES. 7/10; NO MISTAKES!!! 9/10. Only two tasks differ across conditions. Both exploratory versions of the planned main contrasts are -10 pp, 95% paired task-bootstrap CI [-30,0] pp, Holm p=1.0. No instruction-benefit or harm conclusion is supported by ten tasks. Full details: paper/pilot-results.md and results/runs/thinking-stream-pilot-review-03/.

A hash-guarded two-line upstream EvalPlus 0.3.1 bookkeeping fix is applied in separately archived image no-mistakes-eval:0.1.1. All 100 existing outputs were reevaluated; no end-to-end score changed. The canonical HumanEval/32 reference also misses seven strict extended residual checks, a benchmark/reference limitation retained in scoring and reporting. Old images, eval-v1, raw generations and provisional analyses remain unchanged. See Amendment 5.

Runtime/version checks now guard every scored transport attempt and completed response in the shared collector. Outstanding before the original main study: complete final-runtime/source/evaluator validation and an explicit freeze accounting for the mixed-runtime pilot and one missing interrupted-attempt resource trace. Comparative pilot correctness is now known and must not guide prompt/decoding/benchmark tuning.

## User-requested incremental CLI

`python3 experiment.py run --experiment first-pass --condition "No mistakes." --repetitions 1` starts a separate amended exploratory experiment. Later conditions append missing outputs to the same named experiment; B0 is reused. Omitting `--condition` resumes all previously requested conditions. Exact strings, fixed seeds, repetitions, source, model/runtime/image and benchmark bytes are preserved. Ctrl-C/SIGTERM checkpoints, fsynced partial streams and telemetry, bounded transport-only retry renewal, process-death recovery and immutable report snapshots are implemented. Source/protocol archives accompany new plans. Details and interpretation limits: Amendment 6 and README.md.

Validation only: the final-source plan at `data/runs/incremental-cli-validation-20261024-02` contains the real 164-task benchmark and 1,640 one-repetition jobs, of which B0+C5 select 328. It has **zero model generations**. Real restricted Docker selftests pass on image `sha256:298157a698faf87356b64d289b4b59cedf846a343401dfdd87148ec52e29b632`; live runtime pin checking also passes. Unit workflow observations are synthetic and are not research outcomes. The full new CLI's real collection/warm-up path will be exercised when the user starts it; no such launch is part of this implementation task.
