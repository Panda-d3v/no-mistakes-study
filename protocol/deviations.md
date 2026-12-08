# Deviations and unresolved limitations

No empirical model outcomes were collected before these implementation decisions. **The user explicitly changed the primary study to thinking enabled before data collection; see amendment-thinking-first.md.**

| Item | Decision / status | Consequence |
|---|---|---|
| User-authorized primary mode amendment | On 2026-10-23 the user chose thinking first; primary config now uses think:true. | Original non-thinking plan retained under superseded/; no outcomes were collected before amendment and modes will not be pooled. |
| Thinking resource budget | Generation cap 8192, context 16384, HTTP timeout 1800 seconds, declared before pilot. | Practical pre-data implementation choice to accommodate thinking plus code; adequacy and hardware feasibility must be checked in pilot without comparative accuracy tuning. |
| Execution environment | Ollama and Docker binaries absent; localhost:11434 refuses connections; no NVIDIA utility or accessible /proc/meminfo. | Phase 1 completion, sandbox selftest, resource validation, pilot, freeze and main study blocked. No replacement model or host evaluation. |
| Deliverables requiring outcomes | Zero empirical generations/evaluations. | No raw model outputs, accuracy tables, empirical figures or populated empirical conclusions exist. Figure/report generators and an honest incomplete paper draft are supplied. |
| Project structure | Modules live under src/no_mistakes rather than directly src/. | Installable Python package; no design change. |
| Benchmark versions | EvalPlus 0.3.1 loads HumanEval+ v0.1.10; MBPP+ v0.2.0 separate support. | Exact official MD5 and SHA256 of downloaded bytes recorded; official loaders actually tested. |
| HumanEval version argument | EvalPlus 0.3.1 internally ignores the HumanEval version override. | Reject unsupported requested versions; record the actual bundled version and byte hash. Do not pretend an argument selected another release. |
| MBPP signature | Official MBPP+ often has no explicit function signature in its prompt. | Preserve prompt unchanged; record null signature and rely on required function name plus official tests. Never infer it from canonical solutions. |
| Extraction choices | Python or py labeled single fence; no unlabeled fence; ast.parse plus compile; strict provided argument interface. | Deterministic prespecified elaboration of recommended rules. No repair. |
| Factorial inference | Eight task-level categorical paired contrasts and cluster CIs instead of logistic GEE. | Explicitly permitted alternative; exploratory Holm correction within the eight-contrast family. |
| Missingness | Inferential analysis requires full planned observations. | More conservative than available-case reporting. Missing jobs remain visible with worst/best bounds. |
| Failure categorization | EvalPlus 0.3.1 merges wrong outputs and exceptions; container OOM cannot reliably distinguish oracle from candidate failure. | Report wrong_answer_or_runtime jointly; runtime-only rate unavailable. Ambiguous container failures are infrastructure missingness. |
| Sandbox workflow | Hardened custom Docker image runs official EvalPlus check_correctness/get_groundtruth with both official suites; one container per evaluable sample. | Pilot subsets supported without fabricating placeholders for absent tasks. No host execution. Real container integration remains untested here. |
| Docker base provenance | Python base tag fixed to 3.12.9-slim, not preclaimed registry digest. | Runtime binds built immutable image ID; archive image for exact reproduction. |
| Preregistration | Local draft before results, not externally registered; technical freeze pending pilot. | No claim of an externally preregistered completed study. |
| Test-fixture correction | Initial prose fixture “Here is code” is legal Python identity syntax. | Changed fixture to syntactically invalid prose; extraction algorithm unchanged. All synthetic checks are development evidence only. |

Future amendments must identify time, reason, changed source/configuration, affected runs and whether comparative correctness had been seen. Preserve all existing raw outputs and analysis versions. Do not relabel an amended run as the original confirmatory protocol.

## 2026-10-24 takeover audit

The previous infrastructure-unavailable entries describe the earlier environment. Local Docker and Ollama are available on the takeover machine, with sandbox permissions required for access. See [engineering-audit-2026-10-24.md](engineering-audit-2026-10-24.md) for precollection implementation corrections, observed model identity, provenance and benchmark discussion. The baseline 79 tests were reproduced; existing evidence is retained. Real integration and pilot observations will determine subsequent status.

## Amendment 2 — operational memory policy

After four pilot captures and before any main generation or comparative correctness inspection, the swap-only operational stop was revised for the fixed 24 GiB target machine. See [amendment-2-operational-memory.md](amendment-2-operational-memory.md) for evidence, the exact new warning/hard-stop thresholds, unchanged model settings, fresh run separation and limitations. Earlier raw outputs and pressure events remain preserved. No primary inference or score-based tuning preceded this decision.

## Amendment 3 — user-authorized streaming capture

The user authorized stream:true after discussing nonstreaming visibility. [amendment-3-streaming.md](amendment-3-streaming.md) specifies raw NDJSON/event preservation, separate thinking/final field assembly, terminal completion, partial transport failures, recovery and the unchanged overall timeout. Earlier four pilot outputs remain nonstreaming observations. Collection remains paused; no new empirical model request is part of this implementation change. The RAM/swap-policy discussion remains unresolved by this transport amendment.

## Amendment 4 — accepted pilot-only Ollama update

The user confirmed the intentional Ollama update and accepted finishing the existing technical pilot on 0.40.11 while retaining the 97 completed outputs. [amendment-4-pilot-runtime-update.md](amendment-4-pilot-runtime-update.md) records the mixed-runtime limitation, unchanged model digest, bounded three-job continuation, fresh runtime warm-up and unchanged attempt budgets. No automatic main-study freeze is permitted by this exception.

## User-requested exploratory pilot outcome review

After all 100 streaming-pilot generations were captured, the user explicitly requested official correctness evaluation and an exploratory review of whether the study might be informative. Authorization and the preinspection protocol hashes are preserved in the run's pilot-outcome-review-authorization.json. Comparative pilot correctness will now be inspected. No prompt, benchmark, seed, decoding, extraction or main-analysis setting is changed by this review. These ten-task, one-repetition, mixed-runtime observations remain excluded from the main estimates; any reported pilot comparison is exploratory, including the two contrasts designated confirmatory for the future main study. Future reports must disclose this inspection and retain the full unchanged main design unless a separately documented amendment is made.

## Amendment 5 — upstream evaluator bookkeeping correction

The user-requested pilot review exposed a pinned EvalPlus 0.3.1 defect: the canonical HumanEval/32 solution also failed because successful special-oracle tests were not recorded. [amendment-5-evaluator-bookkeeping.md](amendment-5-evaluator-bookkeeping.md) specifies a hash-guarded two-line upstream backport, expanded real selftests, version-specific image validation, preservation of eval-v1 and full reevaluation of all 100 existing outputs. Benchmark material and candidates remain unchanged; no new generation is authorized or made by this correction.

## Amendment 6 — selectable incremental exploratory workflow

After pilot outcomes were inspected, the user requested a smaller first pass, exact condition selection, accumulated data and robust command-line recovery. [Amendment 6](amendment-6-incremental.md) defines a separate exploratory mode with full HumanEval+, a user-fixed repetition count (default one), automatic baseline reuse, immutable preplanned seeds/jobs, phased-collection disclosure, version pinning and renewed transport-only retry budgets per explicit invocation. The original main-study freeze and confirmatory rules are retained. No model generation is launched while implementing this request.
