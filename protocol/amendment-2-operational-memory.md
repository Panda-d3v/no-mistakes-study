# Amendment 2: operational memory gates and visible progress

Recorded 2026-10-24, before any main collection and before any comparative pilot correctness was inspected. Thinking remains enabled. This amendment changes host operational stopping/telemetry only; it does not change the model, quantization, prompts, benchmark, seed/schedule, extraction, output/context budgets, timeout, repetitions, evaluation or inference plan.

## Evidence and reason

The target machine has fixed 24 GiB unified memory (Apple M2). The user stated that more RAM cannot be provided and that slow work is acceptable if it continues producing outputs. The initial 1 GiB swap-growth hard stop was an agent-selected pre-pilot conservative default, not an empirically validated feasibility criterion or a user-required resource limit.

Two actual events triggered that stop: initial unscored model loading grew swap by 2.76 GiB while keeping at least 1.57 GiB RAM available; a scored pilot request grew swap by 1.60 GiB while keeping at least 2.26 GiB RAM available. The latter completed in 516.38 seconds with 8192 output tokens (approximately 15.9 aggregate output tokens/second), without a transport timeout or OOM report. It exhausted the generation budget with thinking and empty final content; that output remains a retained formatting failure, never resampled or repaired. A separate 45-second resident observation showed zero swap growth. These facts establish that the swap-only gate stopped progressing inference; they do not prove that the full study is feasible or that the swap is harmless.

No pilot correctness comparisons have been inspected. Four scored pilot outputs and two separately identified unscored warm-ups existed at this decision. The four scored outputs belong to thinking-pilot-m2-20261024-04 and remain immutable. Their correctness evaluation was attempted but Docker's image tag was absent; the exact saved image will be restored before evaluation. An incomplete analysis preserves all 100 planned pilot rows. No pilot or main freeze exists.

## Revised prospective operational rule

For all new amendment-2 runs:

- Record RAM, swap, disk and CPU once per sampled second, plus best-effort GPU counters.
- Keep the existing hard stop for five consecutive samples with available RAM below 512 MiB.
- Treat swap growth above 1 GiB within a request as a visible warning, preserved in the attempt telemetry and pilot technical summary.
- Hard-stop after a response if within-request swap growth exceeds 4 GiB, or sampled free disk falls below an 8 GiB reserve. These are prospective conservative operational limits selected by the engineer, not medically/systems-validated safety guarantees.
- Preserve returned responses before applying the stopping decision, including pressure-associated and length-limited outputs. No output-based retry. Existing fixed transport retries remain unchanged.
- The HTTP timeout remains 1800 seconds; the output cap remains 8192. A 30-second heartbeat reports elapsed waiting time and RAM/swap. It is a client/resource heartbeat, not evidence that a nonstreaming server has emitted new tokens. A stalled API request is still bounded by the existing timeout/retry policy.
- Warm-up telemetry remains mandatory. A passing warm-up does not establish main feasibility; the full 100-generation evaluated pilot and technical review are still required.

The larger 4 GiB swap guard provides headroom beyond the observed cold-load event while persistent available-RAM and new disk-reserve gates remain active. If the revised pilot hits a hard limit, preserve it and reassess technical feasibility; do not repeatedly increase limits until the run passes. No unsupported MLX environment flag, cache quantization, backend switch or model substitution is introduced.

## Run separation and reporting

Use fresh run thinking-pilot-m2-20261024-05. The source hash changes and prior manifests remain intact. Earlier four outputs are not pooled into the new 100-job pilot or the main study; all pilot attempts and their technical failures are reported. All primary main tasks, including any pilot task, must still be generated independently under the frozen final protocol. A main study remains 4920 requests. Do not stop or amend because of comparative correctness.

The current observations do not establish a reliable total runtime: individual requests ranged from 8.24 to 516.38 seconds. A few hours for the pilot is plausible; the full main schedule may require days. The complete pilot must provide the runtime projection before main freezing. No repetition reduction is made here.

The user's original task authorizes documented technical amendments before main collection and routine autonomous setup. This amendment applies that authorization to the resource monitor; its exact thresholds are engineering choices. It is not a claim that the user specified those thresholds or that the study was externally preregistered.
