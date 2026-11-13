# NO MISTAKES!!!

A reproducible experiment on whether capitalization and punctuation in “no mistakes” instructions affect executable Python correctness.

**Primary study: thinking enabled (`think:true`).** The user changed this choice before any model generations; see [protocol/amendment-thinking-first.md](protocol/amendment-thinking-first.md).

**Current results, reviewed 2026-11-13: 984/984 user-run incremental outputs are captured and evaluated across baseline, C4, C5, C6, C8 and C9.** Baseline success is 88.4%; tested suffixes range from 83.5% to 86.6%, with no statistically conclusive accuracy differences after multiple-comparison adjustment. Uppercase suffixes have higher observed mean output-token use, especially in the long tail; this is an exploratory follow-up signal. The separate 100-response streaming pilot has also been reviewed. The original confirmatory main study and freeze remain unstarted, and the agent goal remains paused. The original incremental-workflow validation passed **151 tests**; later runtime setup checks are documented in [Amendment 7](protocol/amendment-7-project-runtime.md). A minimal upstream EvalPlus bookkeeping backport and a canonical-reference limitation are documented in [Amendment 5](protocol/amendment-5-evaluator-bookkeeping.md). See the current results below; [research notes](paper/research-notes.md), [pilot results](paper/pilot-results.md) and [STATUS.md](STATUS.md) retain earlier dated observations.

Implemented: exact ten conditions; task-matched SHA256 seeds; randomized schedules; immutable raw API capture and recovery; official HumanEval+/MBPP+ loaders; Docker-only EvalPlus adapter; independent generation/evaluation/analysis; clustered bootstrap and sign-flip tests; Holm adjustment; categorical factorial contrasts; four publication figure exporters; honest incomplete-run reporting. Real Docker integration now passes on the takeover machine; model/resource feasibility remains gated by warm-up and pilot.

## Current exploratory results — 2026-11-13 review

`first-pass` completed its latest collection block on 2026-11-11 (local time). These results cover **164 HumanEval+ tasks × six conditions × one response = 984 evaluated responses**, using the pinned thinking-enabled `qwen3.5:9b`. Pilot responses are excluded. All six requested conditions are complete; there are no missing generations or pending evaluations among them.

### Accuracy and output tokens

Output tokens are the API-reported aggregate of thinking and final-answer tokens. Each row contains 164 responses, including all truncated and incorrect outputs. The 95th percentile is a response-length quantile, not a confidence interval; quantiles use linear interpolation and are rounded for display.

| Condition | Correct | Accuracy | Mean output tokens | Median | 95th percentile | Total output tokens | Mean vs baseline | Truncated |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| B0 baseline | 145/164 | 88.4% | 925.3 | 712.5 | 2,174 | 151,746 | — | 1 |
| C4 `No mistakes` | 140/164 | 85.4% | 886.9 | 731.5 | 1,350 | 145,453 | −4.1% | 2 |
| C5 `No mistakes.` | 142/164 | 86.6% | 858.7 | 750.0 | 1,639 | 140,826 | −7.2% | 0 |
| C6 `No mistakes!!!` | 139/164 | 84.8% | 885.2 | 710.5 | 1,535 | 145,180 | −4.3% | 2 |
| C8 `NO MISTAKES.` | 140/164 | 85.4% | 1,036.8 | 744.0 | 1,929 | 170,039 | +12.1% | 5 |
| C9 `NO MISTAKES!!!` | 137/164 | 83.5% | 1,072.0 | 745.0 | 2,034 | 175,805 | +15.9% | 6 |

### Thinking length, answer length and duration

Thinking and final-answer lengths below are **characters**, not separate token counts; the API did not provide those token counts separately. Durations are the recorded API response durations, which can include loading and prompt processing; they are not just decoding time.

| Condition | Mean input tokens | Mean thinking characters | Median thinking characters | Mean answer characters | Mean duration | Median duration |
|---|---:|---:|---:|---:|---:|---:|
| B0 baseline | 221.0 | 2,372 | 1,656.0 | 591 | 70.3 s | 50.8 s |
| C4 `No mistakes` | 224.0 | 2,294 | 1,691.0 | 587 | 65.1 s | 53.3 s |
| C5 `No mistakes.` | 225.0 | 2,128 | 1,742.5 | 608 | 59.6 s | 48.8 s |
| C6 `No mistakes!!!` | 225.0 | 2,282 | 1,665.5 | 572 | 67.2 s | 54.3 s |
| C8 `NO MISTAKES.` | 228.0 | 2,872 | 1,795.0 | 544 | 70.0 s | 50.6 s |
| C9 `NO MISTAKES!!!` | 228.0 | 2,780 | 1,713.5 | 674 | 75.6 s | 51.7 s |

Across the 984 selected responses: **929,049 output tokens**, **221,558 input tokens**, and **18.6 hours** of summed recorded response duration. These totals exclude warm-ups, failed/partial attempts, evaluation, idle time and downtime; they do not represent total end-to-end compute consumption.

### Interpretation and uncertainty

**Accuracy remains inconclusive.** Baseline has the highest point estimate, but none of the six comparisons in the saved report is significant after Holm adjustment. For C6 minus baseline, the difference is −3.66 percentage points (pointwise 95% paired bootstrap interval −8.54 to +1.22; Holm p=1.00). For C9 minus baseline, it is −4.88 points (pointwise interval −9.15 to −0.61; raw paired sign-flip p=0.0574; Holm p=0.344). The bootstrap interval is unadjusted and the sign-flip test is a different procedure; the C9 interval excluding zero does not establish an adjusted accuracy finding. The results also do not establish equivalence or rule out modest effects.

**Uppercase token use is the most interesting follow-up signal.** Comparing capitalization while holding punctuation constant:

| Uppercase minus sentence case | Mean extra output tokens | Relative increase in means | Pointwise 95% paired bootstrap interval, extra tokens |
|---|---:|---:|---:|
| C8 `NO MISTAKES.` minus C5 `No mistakes.` | +178.1 | +20.7% | −17.2 to +405.6 |
| C9 `NO MISTAKES!!!` minus C6 `No mistakes!!!` | +186.7 | +21.1% | +8.7 to +388.7 |

These two token comparisons were examined after seeing the results. Their intervals use 10,000 whole-task paired bootstrap draws with the saved seed 318771; they are pointwise and not adjusted for examining multiple contrasts or outcomes. The exclamation-pair interval narrowly excludes zero; the period-pair interval does not. This is tentative evidence worth replicating, not a confirmed general capitalization effect.

Medians are much closer than means: all conditions have median output lengths between 710.5 and 750 tokens. The **16 capped responses (1.6% of responses) consumed 131,072 tokens, or 14.1% of all output tokens**. All reached the 8,192-token limit. Five of C9's six truncations and both C6 truncations produced no final-answer characters. Rare long outputs and truncation therefore matter to the average. Do not drop these failures to improve the primary result, infer how long capped responses would otherwise have become, or equate longer thinking with better reasoning.

These are exploratory, phased collections with a reused baseline, one response per task-condition and known benchmark limitations. Later collection blocks can differ in runtime state, resources or other time-related factors even when the software and model identity match. Timing is particularly vulnerable to those factors. The data do not establish that capitalization causes a general increase in reasoning quality, cost or accuracy.

Evidence: the immutable [saved report](results/runs/experiments/first-pass/f17a5dbd8ede4a179c586c43e75d53fd/report.md), [sample-level data](results/runs/experiments/first-pass/f17a5dbd8ede4a179c586c43e75d53fd/samples.csv), `summary.csv`, `contrasts.csv`, `diagnostics.csv`, and `analysis_manifest.json` in that same directory. These artifacts are local and Git-ignored, so their links require the experiment backup. The review checked the report's input/provenance hashes and confirmed all 8,901 files present before the project-runtime setup remained unchanged. The README tables preserve the summary for readers without those local artifacts.

## Suggested follow-up experiments — proposals, not started

The following are research recommendations recorded after inspecting the current outcomes. They do not change the existing prompts, configuration, scoring, sample sizes or experiment identity, and do not authorize or start collection.

1. **Finish the ten-condition exploratory grid if the remaining compute is acceptable, then close this pass.** Four conditions are unrun: C1 `no mistakes`, C2 `no mistakes.`, C3 `no mistakes!!!`, and C7 `NO MISTAKES`. They require 656 additional responses, giving 1,640 total. This would fill the missing lowercase cells and the uppercase/no-punctuation cell. It would improve coverage of the original question, but would not turn the already inspected, phased data into a confirmatory study. The original separate 4,920-response confirmatory main study remains unstarted; starting it is not the recommendation here.
2. **Prioritize a separate thinking-mode comparison next.** Start with the same Qwen weights in thinking and non-thinking mode, with a small, preselected set of matched prompts, fresh baselines in both modes, interleaved collection, and the same evaluator. This helps separate a capitalization effect from a thinking-mode interaction without changing model families at the same time. The [Qwen model card](https://huggingface.co/Qwen/Qwen3.5-9B#instruct-or-non-thinking-mode) documents non-thinking mode, and this run's saved Ollama metadata advertises both boolean thinking values. Actual support must be validated before collection. The current incremental collector requires `think:true`; a non-thinking follow-up needs a separate documented workflow and experiment, not a change to `first-pass`.
3. **Then replicate the focused contrast on an independent cloud-served model.** A cloud endpoint is a way to access a different model; hosting location alone is not evidence of generalization. Choose the model/version, prompts, task set, sample count, output limits, outcome measures and spending cap before collecting. Keep prompt wording matched within each model and report each model separately. Compare capitalization effects relative to each model's own baseline; raw token totals may use different tokenizers and different accounting for reasoning. A second independent local model would also test model dependence. [Prior prompt-formatting research](https://arxiv.org/abs/2411.10541) found model-dependent sensitivities to broader formatting changes; it does not establish an uppercase benefit here.

For follow-ups, predefine a fixed sample count and a few contrasts. Measure correctness, output tokens, cap-hit rate, final-answer completion and constraint compliance; report both means and distribution tails. Repetitions can measure generation variability, but do not create additional independent tasks. Budget-awareness prompts, forced thinking cutoffs, different token caps and revised decoding are separate interventions: test them in new experiments rather than applying them midway to rescue failures in the current run.

### User-proposed experiment: capitalize the parts the author wants to emphasize

**An interesting experiment would capitalize only the individual words the prompt's author wants to emphasize**, keeping the surrounding text in normal case, and test whether the model follows the intended requirement more reliably. The proposed emphasis is on selected keywords such as `ONLY` and `PYTHON`, rather than an entire sentence.

For example, compare identical wording and punctuation:

```text
Normal:   Return only executable Python code. Preserve the function signature.
Emphasis: Return ONLY executable PYTHON code. Preserve the function signature.
```

Use normal case as the control, then compare capitalization of the target keywords with capitalization of other words. Whole-sentence capitalization can be an additional control; it is separate from the proposed selective-word emphasis. Keep the wording, message role, position and punctuation fixed. Apply case changes only to the surrounding instructions; do not uppercase benchmark code, identifiers, literals or other case-sensitive task content. Record input-token differences as well as output use.

Measure compliance with the emphasized constraint directly, including raw-answer formatting before tolerant code extraction, alongside executable correctness and compliance with the other instructions. This asks whether capitalization directs attention to the intended requirement, or merely changes length, truncation or adherence elsewhere. It is a distinct question from appending `NO MISTAKES` and has not yet been tested by this project. It remains an exploratory proposal until its design and outcomes are fixed prospectively.

### User-proposed experiment: formal English, plain American English, abbreviations and poetry

Compare prompts expressing the **same task and requirements** in four styles:

| Prompt style | Proposed variation |
|---|---|
| Very formal English | Formal vocabulary and full grammatical sentences, preserving every instruction. |
| Plain standard American English | Direct, everyday wording as the reference condition. |
| Abbreviation-heavy English | Frequent documented abbreviations, such as `exec.`, `fn.` and `sig.`, with the same intended requirements. |
| Poetry | Express the instructions in verse, potentially with rhyme or meter, while retaining the same explicit requirements. |

Formality is a register, American English is a language variety, and poetry is a form; these are not mutually exclusive properties. A first comparison can use four defined style profiles, keeping American spelling conventions consistent, then separate individual factors in a later study. Poetry describes the **input prompt**; the requested output would still be executable Python code, not a poem.

Check each version for semantic equivalence before collection: do not add, omit or weaken constraints, or change benchmark code and case-sensitive identifiers. Keep capitalization emphasis and punctuation standardized where the style permits; record any unavoidable differences. Include a plain-prose paraphrase control and, where feasible, a prose version matched for length and line breaks to help distinguish poetic form from rewording and layout. Measure correctness, instruction compliance, input/output tokens, truncation, and response duration. Shorter abbreviations need not use fewer tokenizer tokens, and ambiguous abbreviations can change task interpretation. These are proposed experiments, not changes to `first-pass` or claims that any style is better.

## Related research — searched 2026-11-13

The [annotated primary-source reading list](paper/related-work.md) covers capitalization, exclamation marks, punctuation, prompt formatting, politeness/formality, abbreviations and poetry. It distinguishes studies that manipulate the prompt directly from research about generated style, internal mechanisms or safety behavior.

Two particularly relevant starting points are [Attention is Case-Sensitive (2026)](https://arxiv.org/abs/2608.03711), on selective casing and attention, and [The Medium is the Message (FAccT 2025)](https://facctconference.org/static/docs/facct2025-206archivalpdfs/facct2025-final779-acmpaginated.pdf), whose perturbations explicitly include replacing sentence-ending periods with exclamation marks. Neither establishes a general coding-accuracy benefit from capitals or `!!!`. In the reviewed sources, I did not identify a direct replication of this project's exact suffix-by-capitalization-by-punctuation experiment with executable Python scoring. That is a bounded search observation, not a claim of novelty.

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

If a previous interruption leaves this project's server running without valid `.runtime/server.json` tracking, the launcher can recover it after checking the port listener's executable, arguments, user, working directory, process group, installed checksums and exact `OLLAMA_*` environment. A `run` or `verify` command that recovers such a server stops it during cleanup. `runtime status` detects it without changing state, and `runtime stop` can stop it. A normally tracked server started with `runtime start` still stays running until explicitly stopped. Unrelated processes on port 11435 remain rejected; do not kill an unknown listener just to free the port.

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
