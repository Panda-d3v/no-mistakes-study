# NO MISTAKES!!!: Does instruction typography affect functional code correctness?

**Research report in progress — primary experiment incomplete.** Updated 2026-10-24. This document distinguishes synthetic validation, real sandbox integration, an unscored model warm-up and the uncollected scored study. No accuracy, effect, confidence interval or p-value is fabricated.

## Abstract

We propose a controlled experiment on whether the presence, capitalization and punctuation of a short “no mistakes” suffix affects LLM-generated Python correctness. The planned main study uses Ollama qwen3.5:9b, 164 HumanEval+ tasks, ten conditions and three matched-seed repetitions, totaling 4,920 generations. Functional success requires original and extended EvalPlus suites. The framework implements immutable capture, isolated evaluation orchestration, task-clustered estimation and two prespecified Holm-adjusted comparisons. Official benchmark loading, all 79 original automated tests, 83 post-audit tests and real restricted-container integration checks succeeded. A thinking-enabled unscored warm-up returned separate thinking/final fields but exceeded the prespecified swap-growth threshold. After stable resident-model telemetry, a fresh pilot passed its warm-up but halted after four scored captures at the swap-growth gate. Those four outputs were evaluated. Collection is now paused, and user-authorized streaming capture is implemented but awaits real-model validation. Main collection has not begun. No conclusion about the suffixes' effects is currently supported.

## Introduction and research questions

Small textual changes may influence LLM behavior, but functional code tests permit more direct measurement than impressions of tone or confidence. This study isolates instruction presence (No mistakes. versus no suffix), capitalization (NO MISTAKES. versus No mistakes.), and exploratory punctuation/categorical interaction effects. The two primary hypotheses are nondirectional. An improvement, degradation or inconclusive estimate would each be legitimate evidence.

## Experimental setup

The user amended the primary study to thinking-enabled generation on 2026-10-23, before any model output was collected. The ten literal prompt conditions are unchanged. HumanEval+ v0.1.10 was obtained through pinned EvalPlus 0.3.1; the official loader returned 164 tasks and exact dataset hashes were recorded. Generation sees unchanged task text, required entry point and prompt-derived signature, without reference solutions or hidden tests. The planned pilot selects ten tasks by seed and generates all ten conditions once; the main run regenerates all tasks independently three times. Thinking-enabled requests use temperature .2, top_p .95, context 16384, maximum generation 8192 and HTTP timeout 1800 seconds. These resource limits await pilot validation. The warm-up must demonstrate separate thinking and final-answer fields; final code alone is evaluated. The takeover machine runs native Ollama 0.40.10 on an Apple M2 with 24 GiB unified memory. The requested tag resolves to digest `d63f830f28d515fefea546f213fca7a75e9dd5176ef51a6deabc952d1c99a911`; API details report nvfp4 quantization, an MLX runner and 9.7B parameters. Model defaults, template, supported controls and full metadata are preserved in the run model.json. The preinstalled latest tag is a different artifact and was not used.

Candidate code executes only inside a restricted, network-disabled, non-root Docker container invoking both official EvalPlus suites. Real selftests passed for correct, incorrect, malformed, exception-raising and nonterminating examples, plus official reference/malformed checks on HumanEval+ and separately MBPP+. These are evaluator validation outcomes, not scored model performance. Kernel restriction and cgroup evidence is saved in sandbox_validation.json. Docker VM memory is approximately 8 GB; each evaluator is capped at 4 GiB and 2 CPUs. Model inference uses host unified memory, not the Docker allocation. Full design, extraction, missingness and resource rules appear in methodology.md and protocol/preregistration.md.

## Results: current observations

- The official HumanEval+ loader returned 164 tasks and a complete 4,920-job main schedule can be constructed.
- A separate official MBPP+ loader check returned 378 tasks. This is compatibility evidence, not a second empirical experiment.
- Synthetic automated tests validate the prompt conditions, matched seeds, randomized ordering, immutable storage, resume/reconstruction behavior, missingness, inference procedures and four figure exporters. The accompanying validation log is authoritative for the current test count.
- Real Docker and Ollama services are now accessible with approved local execution. NVIDIA telemetry is unavailable on this Apple machine; RAM/swap telemetry is available. Earlier missing-infrastructure logs describe the prior environment.
- The unscored warm-up completed in 27.43 seconds with 331 aggregate output tokens, separate nonempty thinking (1148 characters) and final content (41 characters), and stop completion. It was not executed or scored. Minimum available RAM was 1.57 GiB; swap grew by 2.76 GiB, exceeding the declared 1 GiB gate. Its full response and 28 resource samples were preserved, and the run halted before scored collection.
- **Pilot checkpoint: 4/100 scored generations captured and evaluated; one thinking-only truncated/format-invalid output retained. Main generations: 0. Unscored warm-up responses: 2 across separately identified nonstreaming runs. No streaming model requests collected.**

There are no observed model pass rates, primary contrast estimates, inferential results or empirical figures. The incomplete scored pilot and absence of correctness observations support no conclusion about a suffix effect.

## Statistical analysis plan

Task-level mean success across repetitions is the independent analysis unit. We will compute C5−B0 and C8−C5 paired differences, 10,000 task-cluster bootstrap intervals and two-sided task sign-flip tests, with Holm correction across the two primary comparisons. The sign-flip null requires paired-label exchangeability or joint sign symmetry; it is stronger than a mean-zero null. Nine baseline and eight categorical factorial contrasts are exploratory and adjusted in separate declared families. Incomplete runs produce missingness and worst/best bounds, not confirmatory claims. No equivalence margin or equivalence inference is specified.

## Discussion

The framework makes the empirical question executable and auditable, but implementation validation cannot answer the research questions. The next decisive evidence is an isolated end-to-end pilot on a machine that can run the exact 9B model, followed by technical freeze and the entire randomized main schedule. Comparative pilot accuracy must not be used to select prompts or decoding. Actual analysis will generate a populated results report from saved scores, without contacting Ollama or executing generated code again.

## Threats to validity

Potential HumanEval training contamination limits claims about unseen coding ability. Results would remain specific to this model family, size, digest, wrapper, suffix position and sampling settings. Textual changes affect tokenization but do not identify internal mechanisms. Seeds do not guarantee bitwise reproducibility across software or hardware. Ambiguous benchmark tasks, extraction rules and runtime limits can influence correctness. With 164 independent task clusters, precision for very small effects may be limited. Multiple comparisons and post-result decisions require explicit labeling and preserved amendments. Wrong-output/runtime distinctions are limited by official evaluator status granularity. Real sandbox integration has passed; sustained model resource capacity and pilot feasibility remain unestablished. Cold-load memory pressure is an observed operational limitation.

## Conclusion

No empirical conclusion about “no mistakes” instructions is available. A reproducible framework and prospective analysis plan have been prepared; valid inference requires completing the infrastructure gates, pilot and main experiment without changing the conditions in response to observed performance.

## Reproducibility appendix

README.md contains exact install, pilot, freeze, main, resume, evaluation-only and analysis-only commands. requirements.lock pins dependency versions and hashes. protocol/original-specification.txt preserves the user's source specification. validation/ contains observed environment and benchmark checks plus the synthetic test log. data/manifests/ contains design/schedule evidence; no completed main run is represented. protocol/deviations.md records implementation choices and execution blockers. The takeover run preserves actual model/server/image identities and hardware telemetry. The precollection audit, source snapshots, patches and regression-test logs are in protocol/engineering-audit-2026-10-24.md and validation/takeover/. The pressure-halted run is data/runs/thinking-pilot-m2-20261024-03. Its incomplete analysis enumerates all 100 missing scored samples in results/runs/thinking-pilot-m2-20261024-03-incomplete/; its [0,1] rate bounds contain no accuracy information. A subsequent 45-second resident-model observation had zero swap growth and at least 3.16 GiB available RAM. Fresh run thinking-pilot-m2-20261024-04 repeated the sandbox/warm-up gates; its warm-up passed with 0.20 GiB swap growth and at least 2.36 GiB available RAM. That pilot halted after four captures, preserving the fourth thinking-only length-limited response and its pressure telemetry. All four were evaluated inside Docker. Collection was subsequently paused at the user's request. Amendment 3 now enables streaming capture, with synthetic validation but no new empirical model request; the next real streaming warm-up/pilot remains pending. No main run or inferential figures have been created.

### References

EvalPlus: https://github.com/evalplus/evalplus (package 0.3.1).
Ollama API: https://docs.ollama.com/api/chat.
Qwen model listing: https://ollama.com/library/qwen3.5:9b.
Liu et al. (2023), *Is Your Code Generated by ChatGPT Really Correct? Rigorous Evaluation of Large Language Models for Code Generation*, https://arxiv.org/abs/2305.01210.
