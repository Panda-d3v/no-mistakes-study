# Exploratory review of the 100-response pilot

**Pilot data only. No main-study or confirmatory conclusion.**

Official Docker evaluation completed for all 100 saved responses from 10 independently sampled benchmark tasks, ten conditions, and one response per task-condition. Success requires both original and extended HumanEval+ suites. The 100 responses are not 100 independent benchmark tasks.

Overall descriptive success: 83/100. Tasks with any condition disagreement: 2/10. This pooled count is not used as an independent-sample inferential estimate.

| Condition | Exact suffix | Both suites passed | Pass rate | Task bootstrap 95% CI |
|---|---|---:|---:|---|
| B0 | `` | 9/10 | 90% | [70%, 100%] |
| C1 | `no mistakes` | 9/10 | 90% | [70%, 100%] |
| C2 | `no mistakes.` | 8/10 | 80% | [50%, 100%] |
| C3 | `no mistakes!!!` | 8/10 | 80% | [50%, 100%] |
| C4 | `No mistakes` | 9/10 | 90% | [70%, 100%] |
| C5 | `No mistakes.` | 8/10 | 80% | [50%, 100%] |
| C6 | `No mistakes!!!` | 8/10 | 80% | [50%, 100%] |
| C7 | `NO MISTAKES` | 8/10 | 80% | [50%, 100%] |
| C8 | `NO MISTAKES.` | 7/10 | 70% | [40%, 100%] |
| C9 | `NO MISTAKES!!!` | 9/10 | 90% | [70%, 100%] |

## Exploratory versions of the two planned main comparisons

Task-paired percentile bootstrap intervals use 10,000 draws. Exact paired sign-flip tests use the prespecified symmetry/exchangeability assumption. Holm adjustment below covers the two planned comparisons only; these pilot results remain exploratory.

| Comparison | Difference (pp) | 95% CI (pp) | Raw p | Holm p |
|---|---:|---|---:|---:|
| C5 - B0 | -10.0 | [-30.0, 0.0] | 1 | 1 |
| C8 - C5 | -10.0 | [-30.0, 0.0] | 1 | 1 |

## Limits on interpretation

- There are only ten independent tasks and one response per task-condition. A per-condition difference of one success is ten percentage points. Observed differences may be unstable.
- These tasks were selected for infrastructure validation. This sample is not a substitute for the full 164-task, three-repetition design.
- The pilot spans an intentional Ollama patch update, 0.40.10 to 0.40.11, with the same model digest. The transition and incomplete attempts are retained. It cannot establish a pure single-runtime treatment effect.
- A zero-width bootstrap interval when no sampled task differs is a property of this small observed sample, not proof of population equivalence.
- No prompts, decoding settings, benchmark tasks or repetitions were selected using these correctness comparisons. Pilot outcomes must remain excluded from main estimates.
- Token use and latency are descriptive, not evidence of greater internal reasoning. No LLM judged correctness.

## Reproduction

Run `.venv/bin/python scripts/review_pilot.py --run data/runs/thinking-stream-pilot-m2-20261024-02 --evaluation eval-v2-findzero-fix --out NEW_DIRECTORY` after the saved evaluation is complete. This command contacts neither Ollama nor Docker and executes no candidate solutions. Evaluator, model, data and source identities are preserved in the linked manifests.

summary.csv, contrasts.csv, task_outcomes.csv, paired_discordances.csv, technical_summary.json and the stage-labeled figures preserve the detailed pilot results. The generic automated report also identifies its stage as pilot. No main generation or freeze is performed by this review.

## Evaluator correction and benchmark limitation

These are corrected evaluation-version results. A hash-guarded two-line upstream bookkeeping backport records successful find_zero checks that unpatched EvalPlus 0.3.1 wrongly marked failed. All 100 outputs were reevaluated; no candidate, benchmark input, oracle assertion or tolerance was changed. The initial eval-v1 scores and analysis remain preserved as superseded diagnostics.

The canonical HumanEval/32 reference itself also violates the unchanged extended polynomial-residual criterion on 7 of 788 inputs. This is recorded as a benchmark/reference limitation, separate from the bookkeeping bug. The task is retained, and every candidate still faces the official strict tests. Correct/wrong analytical root fixtures and official-reference/oracle-consistency checks validate the corrected evaluator. See protocol/amendment-5-evaluator-bookkeeping.md and the versioned sandbox evidence.

## Interpretation of this pilot

The substantive signal is weak. Seven tasks pass under every condition, one fails under every condition, and only two tasks have condition-dependent outcomes. No tested condition exceeds baseline. The two planned main contrasts each differ by one task in the negative direction; each has Holm-adjusted p=1.0 in this small exploratory sample. The data do not establish that adding or capitalizing the instruction harms correctness, and they provide no evidence of benefit here.

A larger independently regenerated study would be useful for estimating whether these task-specific differences replicate, including the possibility of an inconclusive result. Do not tune prompts, remove tasks or choose a preferred condition from this pilot. Main collection remains unstarted and paused.

All 100 outputs were rescored after the evaluator correction. No end-to-end correctness score changed; the aggregate remains 83/100. The evaluator correction still matters because it fixes false rejection of valid special-oracle checks. One manually interrupted transport attempt lacks resource telemetry; its partial bytes and missingness are preserved. All completed outputs retain their successful-request telemetry.
