# NO MISTAKES!!!

A reproducible experiment on whether capitalization and punctuation in “no mistakes” instructions affect executable Python correctness.

**Primary study: thinking enabled (`think:true`).** The user changed this choice before any model generations; see [protocol/amendment-thinking-first.md](protocol/amendment-thinking-first.md).

**Current status: 100 pilot responses collected, officially evaluated, and reviewed; the agent goal is paused.** Corrected evaluation gives **83/100 successes** across ten tasks, with condition differences on only two tasks. This is exploratory pilot evidence; no main generation or freeze exists. All 125 tests pass. A minimal upstream EvalPlus bookkeeping backport and a canonical-reference limitation are documented in [Amendment 5](protocol/amendment-5-evaluator-bookkeeping.md). See [pilot results](paper/pilot-results.md) and [STATUS.md](STATUS.md).

Implemented: exact ten conditions; task-matched SHA256 seeds; randomized schedules; immutable raw API capture and recovery; official HumanEval+/MBPP+ loaders; Docker-only EvalPlus adapter; independent generation/evaluation/analysis; clustered bootstrap and sign-flip tests; Holm adjustment; categorical factorial contrasts; four publication figure exporters; honest incomplete-run reporting. Real Docker integration now passes on the takeover machine; model/resource feasibility remains gated by warm-up and pilot.

## Install on a suitable Linux machine

Python **3.12**, Git, Docker Engine with a working daemon, and Ollama are required. A CPU machine may work slowly; adequate RAM/VRAM and actual throughput must be established by the pilot. Do not substitute a smaller model.

```bash
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install --require-hashes -r requirements.lock
python -m pip install --no-deps -e .
python -m unittest discover -s tests -v
ollama --version
ollama pull qwen3.5:9b
# Run `ollama serve` in another terminal if the local service is not already running.
docker build --tag no-mistakes-eval:0.1.1 --file sandbox/Dockerfile .
no-mistakes doctor --out validation/target-machine.json
```

The hash-pinned lock includes EvalPlus 0.3.1 and transitive dependencies. It was resolved and installed on Python 3.12.14. Docker uses Python 3.12.9-slim and records the **built image content ID** before use; its base tag alone is not a permanent digest pin. Archive the built image to reproduce its exact filesystem. Record a new evaluation version if it changes. Source is committed to local Git; no remote is configured.

## Pilot: validate before freezing

Use a **new** run name on the target machine; the packaged local planning evidence is not a completed pilot.

```bash
no-mistakes prepare --config configs/main.yaml --stage pilot --run data/runs/thinking-pilot-01
no-mistakes validate-sandbox --run data/runs/thinking-pilot-01
no-mistakes generate --run data/runs/thinking-pilot-01
no-mistakes evaluate --run data/runs/thinking-pilot-01 --evaluation eval-v1
no-mistakes completeness --run data/runs/thinking-pilot-01 --evaluation eval-v1
no-mistakes freeze --run data/runs/thinking-pilot-01 --evaluation eval-v1
```

The pilot draws ten task IDs with seed 20261023, then runs every condition once (100 jobs). Sandbox self-validation checks deliberately correct, incorrect, malformed, exception-raising and nonterminating toy code, plus a trusted official reference and malformed solution on both official benchmark suites. **Those examples execute only inside Docker.** Reference code and hidden tests never enter model messages.

Every future primary run requests `think:true` and `stream:true`, with a 16,384-token context, an 8,192-token generation cap, and a 1,800-second HTTP timeout. These are pre-pilot resource/budget choices, not empirically validated limits. Every run performs one unscored, independent warm-up. Its full response and resource telemetry are retained. The warm-up must return separate, nonempty thinking and final-answer fields without truncation. If `/api/show` advertises supported thinking values, the selected boolean must be supported. Older servers without this metadata require the same observed warm-up evidence; no silent fallback to non-thinking is allowed. Scored responses with empty/missing thinking remain in the study and are flagged, rather than selectively resampled. Only the final `message.content` is extracted as code; the full `message.thinking` is preserved in raw responses. Memory, swap, CPU and best-effort NVIDIA telemetry are sampled during requests; under [Amendment 2](protocol/amendment-2-operational-memory.md), persistent available RAM below 512 MiB for five samples, swap growth above 4 GiB per request, or free disk below 8 GiB halts the run. Swap growth above 1 GiB remains a recorded warning. Thirty-second waiting/resource heartbeats and received-stream counters distinguish client waiting from actual incoming data. The memory thresholds remain provisional engineering limits, not validated hardware limits. Missing warm-up RAM telemetry also prevents collection. These conservative operational thresholds are declared before pilot data. They are not a claim that this environment has sufficient resources.

`freeze` requires all pilot generations, all scores, unchanged source/configuration and successful sandbox validation. It reports runtime projection, formatting failures and truncation counts without displaying comparative accuracy. Review those technical diagnostics before proceeding. Do not optimize decoding or prompts based on pilot correctness. The delivered configuration retains three main repetitions; a reduced-repetition amendment would require a new documented pre-main protocol decision and a matching pilot freeze.

## Main study: 164 × 10 × 3 = 4,920 independent requests

```bash
no-mistakes prepare --config configs/main.yaml --stage main --pilot data/runs/thinking-pilot-01 --run data/runs/thinking-main-01
no-mistakes validate-sandbox --run data/runs/thinking-main-01
no-mistakes generate --run data/runs/thinking-main-01
no-mistakes evaluate --run data/runs/thinking-main-01 --evaluation eval-v1
no-mistakes completeness --run data/runs/thinking-main-01 --evaluation eval-v1
no-mistakes analyze --run data/runs/thinking-main-01 --evaluation eval-v1 --out results/runs/thinking-main-analysis-01
```

Only the two declared comparisons are confirmatory: C5−B0 and C8−C5. Repetitions are averaged within benchmark task. The 10,000-draw task bootstrap preserves all conditions together. Two-sided task sign-flip tests use exact enumeration when at most 16 differences are nonzero, otherwise 100,000 Monte Carlo sign vectors with a +1 correction. Their exchangeability/symmetry null is stronger than a mean-zero null. See [protocol/preregistration.md](protocol/preregistration.md).

Analysis writes samples.csv, task_rates.csv, summary.csv, contrasts.csv, diagnostics.csv, sensitivity.csv, an analysis manifest, a populated report, and four figures in PDF, SVG and 300 dpi PNG. Incomplete runs write all scheduled sample rows, missingness and worst/best bounds, but no inferential estimates or empirical figures. Output directories must be new, preserving earlier analyses.

## Resume and independent reproduction

After collection is explicitly resumed, use a fresh thinking/streaming pilot name. Historical planned data/manifests describe earlier settings and are not a current freeze. For a run prepared with the current source/configuration, rerun `generate` with the same run directory. Finished records and response bytes are never replaced. A crash after raw capture is recovered from saved bytes without resampling. Each transport failure has an immutable attempt log; four total attempts are allowed with delays 1, 3 and 9 seconds. An exhausted budget remains missing and requires a documented infrastructure recovery/new run, not silently replenished retries. No retry is triggered by bad syntax, wrong code, formatting or truncation. Simultaneous writers are rejected.

```bash
# Recover deleted extracted files using saved API responses, without Ollama:
no-mistakes restore-extracted --run data/runs/thinking-main-01
# Evaluation only; contacts Docker, never Ollama:
no-mistakes evaluate --run data/runs/thinking-main-01 --evaluation eval-v2
# Analysis only; contacts neither Ollama nor Docker and executes no solutions:
no-mistakes analyze --run data/runs/thinking-main-01 --evaluation eval-v1 --out results/runs/reanalysis-01
```

The API aggregate output-token count is retained as reported; separate thinking/answer token counts are not invented. Character lengths and observed thinking presence are recorded separately. Budget exhaustion, including thinking-only responses with no final code, remains an output failure in the primary denominator after evaluation. The pilot must check truncation and feasibility without using comparative accuracy to tune settings.

An evaluation version binds evaluator source, image content ID, test dataset hash, EvalPlus version and limits. A changed evaluator requires a new version. Preserve the run tree and Docker image. Exact API-body bytes (NDJSON for streaming; JSON historically), per-attempt stream bytes and arrival logs, complete request JSON, thinking fields, token counts, durations, completion reasons, checksums, extracted code and scores remain available independently.

## Layout

`src/no_mistakes/` contains the separately callable stages; `sandbox/` the container-only worker and Dockerfile; `configs/` exact initial settings; `protocol/` the original specification, preregistration draft and deviations; `tests/` synthetic unit/contract tests; `data/manifests/` actual benchmark metadata and planned schedules; `validation/` observed development checks; `paper/` methodology and an accurately incomplete paper draft. Large experimental artifacts belong in ignored `data/runs/` and derived outputs in `results/runs/`.

Synthetic tests exercise extraction, resuming, checksum checks, missingness, known effects, multiplicity, whole-task resampling and all four figure exports. Their temporary data are never included as research observations. Tests mock Docker contracts; they do **not** establish actual sandbox integration. No generated solution is executed by the host Python process.

MBPP+ is supported through the official loader and evaluator in a **separate** run/configuration. Its 378 tasks are not pooled with HumanEval+. Many MBPP+ prompts omit a signature; the adapter preserves them unchanged and checks the named function plus official test behavior, without reading reference code to infer a signature. Later non-thinking or cross-model comparisons require a separate protocol; modes must not be pooled. The original non-thinking plan is retained under protocol/superseded/ and is not the active primary plan.

## References

- [EvalPlus repository](https://github.com/evalplus/evalplus), pinned package 0.3.1.
- [EvalPlus CLI](https://github.com/evalplus/evalplus/blob/v0.3.1/docs/cli.md).
- [Ollama chat API](https://docs.ollama.com/api/chat).
- [Ollama model details](https://docs.ollama.com/api/show).
- [Qwen 3.5 9B library entry](https://ollama.com/library/qwen3.5:9b).

API and adapter sources were checked on 2026-10-23. The currently downloaded model digest, quantization, template, parameters, supported behavior and Ollama version must be captured on the actual target machine; no digest is invented here.

## Corrected reevaluation of the preserved pilot

The original raw generation run remains unchanged. A different evaluator image requires its own validation and a new evaluation version:

```bash
.venv/bin/no-mistakes validate-sandbox --run data/runs/thinking-stream-pilot-m2-20261024-02 --evaluation NEW_VERSION --image no-mistakes-eval:0.1.1
.venv/bin/no-mistakes evaluate --run data/runs/thinking-stream-pilot-m2-20261024-02 --evaluation NEW_VERSION --image no-mistakes-eval:0.1.1
.venv/bin/python scripts/review_pilot.py --run data/runs/thinking-stream-pilot-m2-20261024-02 --evaluation NEW_VERSION --out NEW_DIRECTORY
```

The pinned package is EvalPlus 0.3.1 plus the recorded two-line success-bookkeeping backport. Benchmark bytes, oracle tolerance, prompts and candidate solutions are unchanged. The strict official tests remain the scoring definition even where the canonical reference itself fails extended cases. Earlier evaluator versions and analyses are retained.
