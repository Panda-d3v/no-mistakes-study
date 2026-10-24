# Delivery status

**The user reactivated the full study. Actual streaming validation passed and the fresh 100-generation pilot is running.**

Updated 2026-10-24. Current active configuration: qwen3.5:9b, think:true, **stream:true** under [Amendment 3](protocol/amendment-3-streaming.md). The model, ten suffixes, benchmark, seeds, context/output budgets, timeout and 4920-job main design are unchanged.

| Requirement | Evidence / status |
|---|---|
| Original automated tests | Reproduced: all 79 passed from commit 12e6826 |
| Current automated tests | **114 passed**; includes streaming packet assembly, Unicode boundaries, exact byte preservation, disconnects, fixed retry budget, integrity, recovery, final-only extraction, overall deadline and telemetry-loss checks |
| Real Docker integration | Previously passed all five deliberate examples and official reference/malformed checks on HumanEval+ and separately MBPP+ |
| Exact model observed | d63f830f28d515fefea546f213fca7a75e9dd5176ef51a6deabc952d1c99a911; nvfp4, MLX, reported 9.7B; Ollama 0.40.10 |
| Hardware | Apple M2, 8 CPU cores, fixed 24 GiB unified memory; Docker VM approximately 8 GB; model runs natively in Ollama |
| Earlier nonstreaming warm-ups | Two responses, separately preserved. Pilot-03 halted on initial-load swap; pilot-04 warm-up passed. |
| Earlier scored pilot | thinking-pilot-m2-20261024-04: **4 of 100 captured and evaluated** using Docker; fourth response reached 8192 tokens with thinking only and remains a retained formatting failure |
| Earlier pilot halt | Fourth request completed in 516.38 s; swap growth 1.60 GiB exceeded the original 1 GiB gate; available RAM remained at least 2.26 GiB |
| Memory-policy discussion | Amendment 2's revised cutoffs are implemented but provisional, and have not been validated as appropriate hardware limits. User questioned them; streaming approval does not resolve that discussion. |
| Streaming implementation | Exact raw NDJSON and arrival logs preserved per attempt; thinking/content assembled separately; only completed final content extracted; terminal responses recovered without another generation |
| Real streaming validation | Passed in thinking-stream-pilot-m2-20261024-02: stop completion, 480 aggregate output tokens, separate thinking/final fields, 32.03 s, minimum 4.38 GiB RAM, no swap growth |
| Current pilot | data/runs/thinking-stream-pilot-m2-20261024-02; 100 randomized jobs; collector session 6912; live log validation/takeover/generate-stream-pilot-02.log |
| Unstarted/blocked plans | pilot-05 was never created; streaming pilot-01 stopped at the Docker lookup gate before model requests |
| Main study | Not started; no freeze, main observations, inferential results or empirical publication figures |

Original requests, raw bodies, extracted files, attempts, telemetry and evaluations remain unchanged. No comparative pilot correctness was used to select settings. All earlier run trees remain distinct. The current run retains the documented provisional resource gates without further relaxation. All 100 pilot generations and evaluations plus technical review/freeze remain required before main collection.

Evidence: validation/takeover/image-resolution-tests.log; validation/takeover/real-streaming-warmup-02.json; protocol/amendment-3-streaming.md; protocol/engineering-audit-2026-10-24.md. Historical planned manifests and source snapshots identify their original settings and are not a current technical freeze.
