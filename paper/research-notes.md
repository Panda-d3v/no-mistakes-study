# Research observations and follow-up questions

## Output length and thinking — user-prioritized observation, 2026-10-27

The user explicitly asked to retain output-token use and thinking length as an interesting direction for later analysis. This is an **exploratory research note**, not a new confirmatory hypothesis, protocol amendment, or reason to change prompts, decoding, output budgets or scoring.

Observed in `first-pass`: 164 HumanEval+ tasks, one generation per task-condition, thinking enabled, four selected conditions, 656 completed/evaluated outputs. Pilot observations are excluded.

| Condition | Mean API output tokens | Median API output tokens | Mean thinking characters | Median thinking characters | Truncated outputs |
|---|---:|---:|---:|---:|---:|
| Baseline B0 | 925.3 | 712.5 | 2372.4 | 1656.0 | 1/164 |
| C4 `No mistakes` | 886.9 | 731.5 | 2294.0 | 1691.0 | 2/164 |
| C5 `No mistakes.` | 858.7 | 750.0 | 2128.4 | 1742.5 | 0/164 |
| C8 `NO MISTAKES.` | 1036.8 | 744.0 | 2871.8 | 1795.0 | 5/164 |

C8 versus C5 has **20.7% higher mean output tokens** and **34.9% higher mean thinking-character length**, while token medians are nearly identical and thinking-character medians differ much less. C8 accuracy is 140/164 versus C5 142/164; this comparison does not establish an accuracy difference. The higher means may reflect a long-output tail rather than a consistent shift across tasks. The descriptive paired task-bootstrap interval for the mean output-token difference is −17.2 to +405.6 tokens (point estimate +178.1), so it remains uncertain.

Measurement distinction: `output_tokens` is the API-reported aggregate generated-token count. `thinking_characters` measures the separate thinking text in characters, **not thinking tokens**. No separate thinking/final-answer token counts were obtained or inferred. Raw thinking and final content remain separate; code extraction uses final content only. More thinking text is not evidence of better reasoning.

For a later explicitly exploratory analysis, examine paired task differences, distributions/quantiles and long tails, thinking versus final-answer lengths, and their associations with correctness and truncation. Keep all truncated/invalid completed outputs in the primary denominator; capped lengths do not reveal how much more text the model would have generated. Avoid causal or efficiency claims from mean lengths alone. C5/C8 were interleaved together; baseline/C4 were collected earlier. Hardware/power/thermal changes can confound latency comparisons.

Evidence: `results/runs/experiments/first-pass/354ed05f26244a25ba66fd7970e14ec2/` contains `samples.csv`, `summary.csv`, `diagnostics.csv`, `analysis_manifest.json` and `review-20261027.{md,json}`. Original requests, raw responses, attempts and evaluations remain under `data/runs/experiments/first-pass/`. All original artifacts and analysis versions are retained. This note is a durable pointer for future research handoffs.
