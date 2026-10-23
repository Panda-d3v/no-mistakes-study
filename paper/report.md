# NO MISTAKES!!!: Does instruction typography affect functional code correctness?

**Research paper draft — experiment not yet run.** Prepared 2026-10-23. This document reports implementation observations and limitations; it contains no invented accuracy, effect size, confidence interval or p-value.

## Abstract

We propose a controlled experiment on whether the presence, capitalization and punctuation of a short “no mistakes” suffix affects LLM-generated Python correctness. The planned main study uses Ollama qwen3.5:9b, 164 HumanEval+ tasks, ten conditions and three matched-seed repetitions, totaling 4,920 generations. Functional success requires original and extended EvalPlus suites. The framework implements immutable capture, isolated evaluation orchestration, task-clustered estimation and two prespecified Holm-adjusted comparisons. Official benchmark loading and synthetic framework checks succeeded. The model and Docker runtime are unavailable in the development environment; neither the pilot nor the main experiment has run. No conclusion about the suffixes' effects is currently supported.

## Introduction and research questions

Small textual changes may influence LLM behavior, but functional code tests permit more direct measurement than impressions of tone or confidence. This study isolates instruction presence (No mistakes. versus no suffix), capitalization (NO MISTAKES. versus No mistakes.), and exploratory punctuation/categorical interaction effects. The two primary hypotheses are nondirectional. An improvement, degradation or inconclusive estimate would each be legitimate evidence.

## Experimental setup

The user amended the primary study to thinking-enabled generation on 2026-10-23, before any model output was collected. The ten literal prompt conditions are unchanged. HumanEval+ v0.1.10 was obtained through pinned EvalPlus 0.3.1; the official loader returned 164 tasks and exact dataset hashes were recorded. Generation sees unchanged task text, required entry point and prompt-derived signature, without reference solutions or hidden tests. The planned pilot selects ten tasks by seed and generates all ten conditions once; the main run regenerates all tasks independently three times. Thinking-enabled requests use temperature .2, top_p .95, context 16384, maximum generation 8192 and HTTP timeout 1800 seconds. These resource limits await pilot validation. The warm-up must demonstrate separate thinking and final-answer fields; final code alone is evaluated. Actual model digest, quantization, defaults and server version remain unobserved until a suitable local Ollama instance is available.

Generated code is intended to run only inside a restricted, network-disabled, non-root Docker container that invokes both official EvalPlus suites. This adapter is implemented and covered by interface tests; real Docker validation remains pending. Full design, extraction, missingness and resource rules appear in methodology.md and protocol/preregistration.md.

## Results: current observations

- The official HumanEval+ loader returned 164 tasks and a complete 4,920-job main schedule can be constructed.
- A separate official MBPP+ loader check returned 378 tasks. This is compatibility evidence, not a second empirical experiment.
- Synthetic automated tests validate the prompt conditions, matched seeds, randomized ordering, immutable storage, resume/reconstruction behavior, missingness, inference procedures and four figure exporters. The accompanying validation log is authoritative for the current test count.
- Neither Ollama nor Docker is installed in this environment. The Ollama localhost endpoint refused connections; GPU telemetry and full host RAM information were unavailable.
- **Empirical pilot generations: 0. Main generations: 0. Benchmark correctness evaluations: 0.**

There are no observed model pass rates, primary contrast estimates, inferential results or empirical figures. The absence of observations is an infrastructure limitation, not evidence for a null effect.

## Statistical analysis plan

Task-level mean success across repetitions is the independent analysis unit. We will compute C5−B0 and C8−C5 paired differences, 10,000 task-cluster bootstrap intervals and two-sided task sign-flip tests, with Holm correction across the two primary comparisons. The sign-flip null requires paired-label exchangeability or joint sign symmetry; it is stronger than a mean-zero null. Nine baseline and eight categorical factorial contrasts are exploratory and adjusted in separate declared families. Incomplete runs produce missingness and worst/best bounds, not confirmatory claims. No equivalence margin or equivalence inference is specified.

## Discussion

The framework makes the empirical question executable and auditable, but implementation validation cannot answer the research questions. The next decisive evidence is an isolated end-to-end pilot on a machine that can run the exact 9B model, followed by technical freeze and the entire randomized main schedule. Comparative pilot accuracy must not be used to select prompts or decoding. Actual analysis will generate a populated results report from saved scores, without contacting Ollama or executing generated code again.

## Threats to validity

Potential HumanEval training contamination limits claims about unseen coding ability. Results would remain specific to this model family, size, digest, wrapper, suffix position and sampling settings. Textual changes affect tokenization but do not identify internal mechanisms. Seeds do not guarantee bitwise reproducibility across software or hardware. Ambiguous benchmark tasks, extraction rules and runtime limits can influence correctness. With 164 independent task clusters, precision for very small effects may be limited. Multiple comparisons and post-result decisions require explicit labeling and preserved amendments. Wrong-output/runtime distinctions are limited by official evaluator status granularity. Current sandbox integration and actual hardware capacity remain unvalidated.

## Conclusion

No empirical conclusion about “no mistakes” instructions is available. A reproducible framework and prospective analysis plan have been prepared; valid inference requires completing the infrastructure gates, pilot and main experiment without changing the conditions in response to observed performance.

## Reproducibility appendix

README.md contains exact install, pilot, freeze, main, resume, evaluation-only and analysis-only commands. requirements.lock pins dependency versions and hashes. protocol/original-specification.txt preserves the user's source specification. validation/ contains observed environment and benchmark checks plus the synthetic test log. data/manifests/ contains design/schedule evidence; no completed main run is represented. protocol/deviations.md records implementation choices and execution blockers. A target machine must save its actual model/server/image identity and hardware telemetry before scored generation.

### References

EvalPlus: https://github.com/evalplus/evalplus (package 0.3.1).
Ollama API: https://docs.ollama.com/api/chat.
Qwen model listing: https://ollama.com/library/qwen3.5:9b.
Liu et al. (2023), *Is Your Code Generated by ChatGPT Really Correct? Rigorous Evaluation of Large Language Models for Code Generation*, https://arxiv.org/abs/2305.01210.
