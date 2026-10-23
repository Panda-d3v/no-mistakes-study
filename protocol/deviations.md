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
