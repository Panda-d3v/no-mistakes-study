# NO MISTAKES!!!

A reproducible experiment on whether capitalization and punctuation in “no mistakes” instructions affect executable Python correctness.

**Primary study: thinking enabled (`think:true`).** The user changed this choice before any model generations; see [protocol/amendment-thinking-first.md](protocol/amendment-thinking-first.md).

**Current status: 100 streaming-pilot responses reviewed, plus 656/656 user-run incremental outputs evaluated across baseline, C4, C5 and C8.** Baseline success is 88.4%; tested suffixes range from 85.4% to 86.6%, with no statistically conclusive accuracy differences. These are exploratory results; the original confirmatory main study and freeze remain unstarted, and the agent goal remains paused. The last automated validation passed **151 tests**. Output-token use and thinking length are retained as secondary research interests in [research notes](paper/research-notes.md). A minimal upstream EvalPlus bookkeeping backport and a canonical-reference limitation are documented in [Amendment 5](protocol/amendment-5-evaluator-bookkeeping.md). See [pilot results](paper/pilot-results.md) and [STATUS.md](STATUS.md).

Implemented: exact ten conditions; task-matched SHA256 seeds; randomized schedules; immutable raw API capture and recovery; official HumanEval+/MBPP+ loaders; Docker-only EvalPlus adapter; independent generation/evaluation/analysis; clustered bootstrap and sign-flip tests; Holm adjustment; categorical factorial contrasts; four publication figure exporters; honest incomplete-run reporting. Real Docker integration now passes on the takeover machine; model/resource feasibility remains gated by warm-up and pilot.

## Project setup on this Mac

**Already set up in this working folder:** the Python environment, local Ollama runtime, model files and evaluator image. To resume here, keep Docker Desktop running and use the commands in the next section. No Ollama installation or downgrade in `/Applications` is needed.

For a fresh checkout, you need an Apple silicon Mac for this MLX runtime, Python **3.12**, Git, and **Docker Desktop installed and running**. Ollama generates responses on the Mac; Docker executes and evaluates the generated Python in a restricted container. A normal Ollama desktop app is optional and is independent of this project's runtime.

From the project folder, create the Python environment once if `.venv/` is missing:

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install --require-hashes -r requirements.lock
.venv/bin/python -m pip install --no-deps -e .
```

The project Ollama runtime lives in `.runtime/`, which is excluded from Git. Restore that folder from a backup, or use the installation recipe below. Its `installation.json` records the runtime checksums and the absolute path to the model store. If moving to another user account, update its `models` path to the restored model store on that machine. The current setup reuses `~/.ollama/models`; it does not copy the model into the project. Preserve the exact `qwen3.5:9b` files with digest `d63f830f28d515fefea546f213fca7a75e9dd5176ef51a6deabc952d1c99a911` when resuming `first-pass`. Pulling the current tag again may fetch a different model, which verification will reject.

<details>
<summary>Install the project-only Ollama 0.40.11 runtime if .runtime/ is missing</summary>

This downloads the [official 0.40.11 macOS ZIP](https://github.com/ollama/ollama/releases/tag/v0.40.11), verifies its pinned checksum and code signature, and copies only the command-line resources into this project. The downloaded ZIP and temporary app bundle are removed automatically. It does not launch the GUI or write to `/Applications`. Run this from the project folder; an existing installation is never overwritten.

```bash
python3.12 - <<'PY'
import hashlib, json, shutil, subprocess, tempfile, urllib.request
from pathlib import Path

root = Path.cwd()
runtime = root / '.runtime'
destination = runtime / 'ollama-0.40.11'
receipt = runtime / 'installation.json'
if destination.exists() or receipt.exists():
    raise SystemExit('Runtime already present; use project.py verify instead.')
url = 'https://github.com/ollama/ollama/releases/download/v0.40.11/Ollama-darwin.zip'
expected = 'cff3c721f69b8efb186c4c75775e1e777516ca9c2863065a25367f739e7623c4'
with tempfile.TemporaryDirectory(prefix='.ollama-install-', dir=root) as temporary:
    stage = Path(temporary)
    archive = stage / 'Ollama-darwin.zip'
    urllib.request.urlretrieve(url, archive)
    with archive.open('rb') as stream:
        if hashlib.file_digest(stream, 'sha256').hexdigest() != expected:
            raise SystemExit('Archive checksum mismatch; installation stopped.')
    subprocess.run(['ditto', '-x', '-k', str(archive), str(stage)], check=True)
    app = stage / 'Ollama.app'
    subprocess.run(['codesign', '--verify', '--deep', '--strict', str(app)], check=True)
    runtime.mkdir(exist_ok=True)
    shutil.copytree(app / 'Contents/Resources', destination, symlinks=True)
resources = {}
for path in sorted(destination.rglob('*')):
    if path.is_symlink():
        resources[str(path.relative_to(destination))] = {'symlink': str(path.readlink())}
    elif path.is_file():
        with path.open('rb') as stream:
            resources[str(path.relative_to(destination))] = {
                'sha256': hashlib.file_digest(stream, 'sha256').hexdigest()}
receipt.write_text(json.dumps(dict(version='0.40.11', url='http://127.0.0.1:11435',
    models=str(Path.home() / '.ollama/models'), archive_url=url,
    archive_sha256='sha256:' + expected, resources=resources), indent=2) + '\n')
print('Installed inside .runtime/. Your normal Ollama app is unchanged.')
PY
```

This installs the runtime only. The exact model files and, for resuming, the saved experiment artifacts must also be restored from their backups.

</details>

For a **new experiment**, build the Docker evaluator once after Docker Desktop is running:

```bash
docker build --tag no-mistakes-eval:0.1.1 --file sandbox/Dockerfile .
```

For **resuming `first-pass`**, keep its existing image or restore an archived copy with `docker load --input /path/to/no-mistakes-eval.tar`. A fresh build may have a different image ID and will be rejected for that saved experiment. The saved image ID is `sha256:298157a698faf87356b64d289b4b59cedf846a343401dfdd87148ec52e29b632`.

Git does not contain `.venv/`, `.runtime/`, model files, `data/runs/` or `results/runs/`. Back these up separately, including `.runtime/checks/` and the Docker evaluator image, before moving or deleting this folder. A fresh Git checkout alone cannot resume the existing study.

## Select conditions and resume with one command

**On this Mac, use `python3 project.py` in place of `python3 experiment.py` in the commands below.** It runs the experiment with the project-only Ollama **0.40.11** on port **11435**. Your normal Ollama application stays unchanged on its usual port. A real `run` automatically starts and stops the project server; status, reports and dry-runs need no server. Keep Docker Desktop running for evaluation.

```bash
# Check the local runtime, pinned model files, saved experiment and evaluator. No generations.
python3 project.py verify --experiment first-pass

# Optional: also make one fresh, unscored warm-up request using the same settings.
python3 project.py verify --experiment first-pass --warmup

# Resume the two requested exclamation-mark conditions with automatic server cleanup.
python3 project.py run --experiment first-pass \
  --condition 'No mistakes!!!' --condition 'NO MISTAKES!!!'

# Optional manual lifecycle. A manually started server stays running until stopped.
python3 project.py runtime status
python3 project.py runtime start
python3 project.py runtime stop
```

The executable, libraries, logs and verification evidence live in `.runtime/` inside this project. No app, login item or service is installed. The project server reuses the existing model store without downloading another model. Once finished, stop the project server and remove `.runtime/` to remove this runtime; your normal Ollama app and model store remain. Preserve `.runtime/checks/` alongside experiment backups for provenance. The original launcher and collector source remain unchanged; the connection and metadata-order handling are documented in [Amendment 7](protocol/amendment-7-project-runtime.md).

The new user-amended **exploratory** workflow uses full HumanEval+ and fresh outputs. It supports adding conditions over time without changing the original main-study protocol. From this project directory:

```bash
# See all exact suffix strings and their IDs. No model request.
python3 experiment.py conditions

# Preview only: baseline + "No mistakes.", 164 tasks × 2 × 1 = 328 responses.
python3 experiment.py run --experiment first-pass --condition "No mistakes." --repetitions 1 --dry-run

# Start collection, evaluate in Docker every ten captures, and save a report.
python3 experiment.py run --experiment first-pass --condition "No mistakes." --repetitions 1

# Later, add "NO MISTAKES." to the SAME experiment. Existing baseline is reused.
python3 experiment.py run --experiment first-pass --condition "NO MISTAKES."

# Resume every previously selected condition, collecting only missing outputs.
python3 experiment.py run --experiment first-pass

# Inspect progress or create a new immutable report without a model request.
python3 experiment.py status --experiment first-pass
python3 experiment.py report --experiment first-pass
```

`No mistakes` (C4), `No mistakes.` (C5) and `NO MISTAKES.` (C8) are distinct; strings match exactly. IDs also work: `--condition C5`. Repeat the option to request several conditions together, for example `--condition C5 --condition C8`; use `--condition all` for the complete ten-condition set. B0 is always included. An explicit selection runs only that selection and missing B0 outputs; omitting it resumes all previously selected conditions. Data and progress reports accumulate the union of all selections.

The first command fixes repetitions (default **1**, choices 1–3), task list, randomized seed schedule, source, configuration, exact model digest, Ollama version and evaluation image for that experiment. Later commands reuse them. To change repetitions, use a new experiment name. `--max-new 10` caps new captures for one invocation without changing the planned denominator; `--batch-size 1` evaluates after each capture. Wrong code, formatting failures and truncated completed responses are retained without another draw. Reports show missingness while incomplete, then paired task-level exploratory estimates once all requested conditions are evaluated.

**Interruptions:** press Ctrl-C to stop; repeat the same command to resume. Requests, partial streams, telemetry, attempts, completed responses and evaluations are saved as they arrive. A completed response is never regenerated. After an interrupted partial response or outage, the next explicit command permits a new bounded transport-only retry budget and keeps all prior attempts. SIGTERM follows the same cleanup path; power loss and SIGKILL recover from saved artifacts. The program cannot make progress while the laptop sleeps or is off. Reopen Terminal and rerun after waking; automatic login/startup is not installed. Keep Ollama and Docker running. An Ollama update or model/image/source change stops further collection rather than silently mixing environments. A known protocol/runtime failure requires review, rather than an automatic replacement output.

The Python process can run independently of the agent; no agent monitoring is required. Its terminal output reports stream arrivals, completed captures and evaluated counts. `status` also distinguishes artifact updates from the last received model bytes, so resource telemetry alone is not mistaken for model progress. Reports are saved at the end of a completed invocation or on demand; batch checkpoints are durable during long runs. Closing Terminal can stop a foreground process; its saved work remains resumable.

Data: `data/runs/experiments/first-pass/`. Reports: `results/runs/experiments/first-pass/<snapshot>/report.md`, with CSV tables and PDF/SVG/PNG figures on completion. `selections/` and `invocations/` preserve collection blocks and interruptions; `source.tar.gz` archives the code/protocol. Each report is a fresh snapshot. These paths are local and Git-ignored: back up the whole run directory rather than treating a Git commit as a data backup.

Conditions added later share an older baseline and may be confounded with collection time. All incremental comparisons are exploratory, Holm-adjusted across currently reported contrasts, and disclose repeated inspection and temporal limitations. This workflow was requested after pilot outcomes were seen; it is separate from the original confirmatory main study and does not bypass that study's freeze gate. See [Amendment 6](protocol/amendment-6-incremental.md).

The launcher automatically uses this project's `.venv`, including on this machine where system `python3` is 3.15. Install the pinned environment below once if it is missing. `--help`, `conditions` and a new experiment's `--dry-run` do not contact Ollama or Docker. `run` performs real Docker validation and an unscored thinking-enabled warm-up before collecting scored outputs.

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
