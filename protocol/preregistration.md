# Preregistration draft — NO MISTAKES!!!

Prepared before any pilot or main model outcome was observed. **Not registered with an external registry and not yet technically frozen:** the full technical pilot is not yet complete. The `freeze` command will bind exact source/configuration, dataset/model identifiers and pilot evidence. The attached original specification is retained verbatim. **User amendment on 2026-10-23: thinking-enabled generation is now primary; zero empirical generations preceded this amendment.** See amendment-thinking-first.md. The earlier non-thinking draft/configuration/design are preserved under superseded/.

## Design and outcomes

Full HumanEval+ v0.1.10 through pinned EvalPlus 0.3.1: 164 tasks, ten conditions, three main repetitions (4,920 fresh requests). The pilot uses ten randomly selected tasks, every condition once, excluded from main estimates; main regenerates those tasks independently. MBPP+ v0.2.0 is future separate validation, never pooled by default.

| Condition | Exact suffix |
|---|---|
| B0 | empty string |
| C1 | `no mistakes` |
| C2 | `no mistakes.` |
| C3 | `no mistakes!!!` |
| C4 | `No mistakes` |
| C5 | `No mistakes.` |
| C6 | `No mistakes!!!` |
| C7 | `NO MISTAKES` |
| C8 | `NO MISTAKES.` |
| C9 | `NO MISTAKES!!!` |

The literal system message and user wrapper in prompts.py reproduce the specification, including line breaks. The original benchmark text is inserted without stripping or normalization. Nonbaseline suffixes follow the closing fence and exactly two newline characters; B0 has no trailing suffix/separator. The same system instruction is used throughout.

Ollama POST /api/chat, qwen3.5:9b, temperature .2, top_p .95, num_ctx 16384, num_predict 8192, think true, stream true under user-authorized Amendment 3 (amendment-3-streaming.md). HTTP timeout is an overall 1800 seconds. Earlier nonstreaming pilot attempts remain separately identified. The expanded context/generation cap and timeout are declared before the pilot to give explicit thinking and final code room; adequacy is unvalidated until the pilot. No stop/format constraint. Other options retain the actual captured model/Ollama defaults, including any model-supplied parameters. Freeze actual digest, API /show, /version and tag metadata; check tag digest before each generation. One serial request at a time and one unscored warm-up per run. Use advertised `/api/show` thinking controls when available and reject a boolean that is not supported. The warm-up must emit nonempty separate thinking and final-answer fields and finish without length truncation. Empty/missing thinking on scored samples is recorded, never selectively retried. The exact NDJSON body and arrival events are retained. Thinking and final content are assembled separately in packet order; only completed final-answer content is passed to extraction. A terminal done:true packet is required; incomplete streams retain their raw bytes and use only the fixed infrastructure retry budget. A captured terminal response is recovered without another draw. There is no history beyond the constant system and current user message.

For each task/repetition use the first four bytes of SHA256 of UTF-8 canonical JSON `[task_id,repetition]`, big-endian, masked with 0x7fffffff. Repetitions start at zero. The same seed is shared across conditions. Pilot selection seed 20261023; job shuffle seed 194281 using Python random.Random with sorted task IDs, ordered condition list, ascending repetition; save the realized list. Stable job IDs are the first 24 hex characters of SHA256 of canonical JSON `[task_id,condition_id,repetition]`; collisions are checked.

## Extraction and scoring

Accept the entire output if ast.parse plus compile succeeds, without executing it. Otherwise accept exactly one Python/py-labeled fence only if there are no other/unmatched fences; preserve its content verbatim. No unlabeled fence, syntax repair, added import, LLM judge or solution salvage. Empty modules fail. A top-level synchronous required function is required. Where a signature is provided, argument names/kinds and required/default arity must match; annotations/default expressions are not compared. Decorated functions are accepted syntactically and their runtime behavior is tested.

An invalid format, syntax error, missing/incompatible function or tested failure is an end-to-end zero. Truncation is retained, never resampled; any syntactically complete truncated code still receives official tests. Success is one only if both original and extended suites pass. EvalPlus fast_check=True stops a suite after a detected failure; both suites are requested for every evaluable solution, with the full official input sets and no mini/noextreme filtering. Time limits are max(1 s,4× reference time) per test; official EvalPlus task watchdogs remain unchanged. Container wall limit 1800 s, 2 CPUs, 4 GiB memory with no extra swap, 128 PIDs. Container worker failures/OOM/wall failures that cannot be attributed confidently to a candidate are infrastructure missingness, not zeros.

Primary denominator includes all completed generations with completed evaluation, including invalid/truncated outputs. Infrastructure failures are reported by condition. Main confirmatory analysis requires the entire planned balanced set to be observed; no selective complete-task analysis. If incomplete, report every planned sample and conservative all-missing-fail/all-missing-pass rate bounds; no p-values. Resume never replaces completed outputs. At most four transport/server attempts per job, delays 1/3/9 s, all attempts logged. A malformed/incomplete successful HTTP response is retained and halts for review rather than triggering model-output retries.

## Statistical estimands and tests

Mean task-level success across repetitions is the condition estimator. H1: mean paired task difference C5−B0 equals zero; H2: C8−C5. Both nondirectional. Resample 164 task rows with replacement, retaining every condition/repetition; percentile 95% CIs, 10,000 draws, NumPy default_rng seed 318771. CIs are pointwise, not simultaneous; two-sided p-values receive Holm correction as a two-comparison family at alpha .05.

Task-level sign-flip tests: independently multiply task differences by ±1 and compare the absolute sum to its observed absolute sum. Zero differences cancel. Exactly enumerate all signs if at most 16 nonzero differences; otherwise use 100,000 sign vectors with default_rng seed 731829 and p=(extreme+1)/(draws+1). This tests a **within-task label-exchangeability or joint sign-symmetry null**, not an arbitrary mean-zero null. The design is not itself proof of exchangeability. Interpret p-values under this assumption; bootstrap intervals/effects remain central. Same RNG seed is reused for comparisons for deterministic computation, with no independence assumption between p-values.

Exploratory: nine variant-versus-baseline contrasts, Holm family of nine. Factorial C1–C9: two capitalization contrasts (sentence vs lowercase, upper vs lowercase), averaging equally over punctuation; two punctuation contrasts (period vs none, !!! vs none), averaging equally over capitalization; four difference-of-differences interactions using lowercase/none as the reference. Each is a task-level linear contrast of categorical cell means. Holm family of eight; no assumed linear intensity and no logistic-GEE approximation. These contrast families parameterize the categorical design; no extra pairwise search is confirmatory.

Secondary: syntax/format failures, original/extended status, timeout, unresolved wrong-output/runtime rate, truncation, code length, aggregate API token counts, thinking presence/character length and latency. Do not infer separate thinking/answer token counts when the API does not supply them. A completed length-limited response containing only thinking and empty final content is retained as an invalid output, not an infrastructure failure or a retry trigger. Since official EvalPlus merges wrong outputs and many exceptions, do not invent a separate runtime-error rate. Stratified diagnostics are descriptive and do not replace the primary denominator. Token CIs also bootstrap task means. No claim of increased reasoning based on length/latency.

## Operational decisions and reporting

Pilot correctness must not guide parameter/prompt changes. Initial resource thresholds, retries, extraction and statistics preceded the first pilot. Amendment 2, documented after four scored pilot captures and before comparative correctness inspection/main collection, revises operational memory gates for fresh runs: warm-up monitoring requires available RAM telemetry; halt at five sampled seconds below 512 MiB, within-request swap growth above 4 GiB, or free disk below 8 GiB. Swap growth above 1 GiB is a recorded warning. See amendment-2-operational-memory.md; earlier pressure-halted attempts remain preserved. GPU counters are best-effort, with absence explicit. Source/configuration hashes prevent unrecorded continuation after implementation changes. Runtime reduction of repetitions is not automatic; any justified amendment must be recorded and refrozen before main collection.

No optional stopping, selective task removal, hidden-test prompt tuning, reference-solution prompt construction, result fabrication or LLM correctness judging. Report nonsignificant effects and uncertainty, contamination, model/wrapper specificity, tokenization, stochasticity, benchmark imperfections, extraction limitations, statistical power, multiplicity and researcher discretion. No equivalence test/margin is prespecified; no equivalence conclusion is permitted.

Figures remain in B0,C1,…,C9 order, never sorted by observed score. Figure 1: rates and CIs; Figure 2: 3×3 labeled heatmap; Figure 3: paired baseline effects/zero line; Figure 4: mean output tokens and clustered CIs. Every result is reproducible from saved evaluations without model calls or generated-code execution.

## Subsequent pilot inspection and evaluator correction

After all 100 pilot generations, the user requested comparative correctness review. This inspection is disclosed in deviations.md and the run authorization artifact; it did not change the two main hypotheses, prompt conditions or generative settings. All pilot contrasts are exploratory. Amendment 5 backports upstream success bookkeeping for find_zero without changing benchmark material or oracle assertions. All outputs were rescored under a separate evaluator version. No main-study result exists and no main technical freeze is claimed.
