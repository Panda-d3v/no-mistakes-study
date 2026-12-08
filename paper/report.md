# NO MISTAKES!!!: instruction typography and functional code correctness

**Research report in progress: exploratory pilot completed; the planned main study has not run.** Updated 2026-10-24 America/Chicago (2026-10-25 UTC).

## Abstract

We investigate whether a short correctness instruction, its capitalization and its punctuation change executable Python correctness. The infrastructure pilot collected 100 independent requests: ten seeded HumanEval+ tasks under ten exact prompt conditions, one response per task-condition. All 100 outputs were scored inside restricted Docker using both official original and extended suites. Strict end-to-end success was 83/100. Baseline succeeded on nine tasks, No mistakes. on eight, NO MISTAKES. on seven, and NO MISTAKES!!! on nine. Only two tasks differed across conditions. Each exploratory version of the two planned main contrasts was -10 percentage points, with a 95% task-bootstrap interval [-30,0] pp and Holm-adjusted p=1.0. This small, mixed-runtime pilot does not establish benefit, harm or equivalence. It exposed and helped correct a pinned evaluator bookkeeping defect. The full 164-task, three-repetition, 4920-generation main study remains unstarted.

## Motivation and experimental setup

The main hypotheses were specified before pilot outcomes: C5 minus B0 tests adding No mistakes.; C8 minus C5 tests capitalization with wording and punctuation held fixed. Both are nondirectional. Punctuation and categorical interactions are exploratory. The exact ten suffixes and constant wrapper are preserved in protocol/preregistration.md and prompts.py.

The requested qwen3.5:9b tag resolved locally to digest d63f830f28d515fefea546f213fca7a75e9dd5176ef51a6deabc952d1c99a911: nvfp4/safetensors, MLX, reported parameter size 9.7B. The preinstalled latest tag was a different artifact and was not used. Every scored request used think:true, stream:true, temperature .2, top_p .95, context 16384, generation cap 8192 and an overall 1800-second HTTP budget. Thinking and final content were assembled separately; only final content was extracted. Raw NDJSON, arrival events, requests, attempts and extraction hashes remain preserved.

The pilot tasks were selected using the declared seed, with all ten conditions and fixed shuffled order. Matched task/repetition seeds were identical across conditions. Full HumanEval+ v0.1.10 bytes have SHA256 42526ec0e7d5f3ee0b06d6ced98f8c8bae3d76519151bfb3d36f79010645bd7f. Reference material was used for evaluator validation inside Docker, never to construct or tune prompts.

The host was an Apple M2 with 24 GiB unified memory. Ollama ran natively; Docker ran tests only, with network disabled, read-only root/input, non-root UID, capabilities dropped, seccomp, 2 CPUs, 4 GiB memory and PID limits. The user intentionally updated Ollama from 0.40.10 to 0.40.11 during collection. Original manifests remain unchanged, and Amendment 4 records the explicit pilot-only continuation. The last three requests followed an additional runtime warm-up and before/after runtime checks. Historical per-request versions before continuation were not captured, limiting causal interpretation of this pilot.

## Evaluator validation and correction

The original 79 tests were reproduced; the current 125-test suite passes. Real container selftests covered correct, incorrect, malformed, exception-raising and nonterminating examples. Pilot review exposed a special-oracle bug in pinned EvalPlus 0.3.1: successful find_zero checks skipped the shared success/progress bookkeeping, causing false rejection. A hash-guarded two-line upstream backport was added in separately archived evaluator image no-mistakes-eval:0.1.1, with new regression checks and version-specific validation.

All 100 unchanged candidates were reevaluated under eval-v2-findzero-fix. No end-to-end pilot score changed; earlier scores and analyses remain preserved. No benchmark input, oracle assertion/tolerance or candidate was modified. The official HumanEval/32 canonical reference additionally fails seven of 788 extended residual checks under the unchanged 0.0001 tolerance. This is documented as a benchmark/reference limitation rather than hidden by exclusion or tolerance relaxation. Analytic correct/wrong root fixtures and reference/oracle-consistency checks validate the corrected control flow. See Amendment 5 and the archived validation evidence.

## Pilot results

See [the complete pilot review](pilot-results.md) for all ten condition rates, pointwise intervals, task outcomes and figure captions. The principal descriptive results are:

| Condition | Exact suffix | Passed both suites |
|---|---|---:|
| B0 | none | 9/10 |
| C1 | no mistakes | 9/10 |
| C2 | no mistakes. | 8/10 |
| C3 | no mistakes!!! | 8/10 |
| C4 | No mistakes | 9/10 |
| C5 | No mistakes. | 8/10 |
| C6 | No mistakes!!! | 8/10 |
| C7 | NO MISTAKES | 8/10 |
| C8 | NO MISTAKES. | 7/10 |
| C9 | NO MISTAKES!!! | 9/10 |

Seven tasks passed under every condition, one failed under every condition, and two had condition-dependent outcomes. The pooled 83/100 count is descriptive: there are ten independent task units, not 100 independent tasks.

| Exploratory pilot comparison | Difference | Task-bootstrap 95% CI | Holm p |
|---|---:|---|---:|
| C5 minus B0 | -10 pp | [-30,0] pp | 1.0 |
| C8 minus C5 | -10 pp | [-30,0] pp | 1.0 |

Each contrast rests on one discordant task. Intervals resample complete task rows 10000 times. Exact two-sided sign-flip tests use the prespecified exchangeability/sign-symmetry assumption. Their Holm family contains these two comparisons, but neither is a confirmatory pilot result. A small-sample bootstrap interval ending at zero is not evidence of population equivalence or reliable exclusion of a benefit.

No generation was truncated or format-invalid; all showed thinking. Two transport errors accompanied the Ollama restart, and a later manual stop preserved an incomplete request. One interrupted attempt lost resource telemetry, which remains missing; all completed requests retain their successful-attempt telemetry. Mean reported generation duration was about 64.1 seconds and mean aggregate output tokens 772.25. The pilot projects roughly 87.6 model-generation hours for 4920 requests, excluding evaluation and downtime; this is an uncertain operational extrapolation, not a fixed runtime promise.

## Interpretation and limitations

The substantive signal is weak. No tested condition exceeded baseline in these ten tasks, and the apparent negative differences depend on very few examples. These observations do not establish that correctness instructions or capitalization harm performance. A larger independently regenerated study could determine whether the task-specific differences replicate and estimate their uncertainty. Its value includes a careful inconclusive result; this pilot does not justify expecting a dramatic benefit from uppercase instructions.

Limitations include ten task clusters, one response per task-condition, mixed Ollama patch versions, stochastic and hardware-dependent behavior, potential benchmark contamination, wrapper/extraction specificity, the numerical/reference limitation above, multiplicity and pilot-informed researcher discretion. Pilot correctness was explicitly inspected at the user's request and is now known. No prompts, decoding settings or tasks were selected from those outcomes; the main hypotheses and design remain unchanged. Pilot observations will remain excluded from the main estimates. No equivalence margin is prespecified.

## Remaining work and reproduction

The agent goal is paused. No main run or technical freeze exists. Before main collection, the collector needs full runtime checks around every request/retry and final validation/freeze must account for the mixed-runtime pilot, missing partial-attempt telemetry and corrected evaluator source. The main study still requires all 4920 independently regenerated requests, official evaluation, prespecified analysis and its own publication figures.

Corrected pilot artifacts are in results/runs/thinking-stream-pilot-review-03/; original generation artifacts are in data/runs/thinking-stream-pilot-m2-20261024-02/. The corrected evaluator archive and source hashes are under data/runs/infrastructure-m2-20261024/. requirements.lock, the package backport manifest, run/evaluation manifests, protocol amendments and source checkpoints identify exact reproduction inputs. scripts/review_pilot.py regenerates the pilot tables and four stage-labeled PDF/SVG/300-dpi PNG figures from saved scores without model calls or candidate execution. README.md gives versioned Docker reevaluation commands. Earlier data, failed validation attempts and superseded analyses remain preserved.
