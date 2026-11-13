# Related research on prompt surface form and writing style

Search date: 2026-11-13. This is a targeted primary-source reading list, not an exhaustive systematic review. Entries link to conference publications, journal articles, surveys, or author preprints. Findings are limited to each paper's studied tasks and models. The notes distinguish direct prompt interventions from adjacent research; none demonstrates that a particular style universally improves prompts.

## Capitalization and selective emphasis

**Dillitzer, Sohn, Corso and Auerbach, [Attention is Case-Sensitive](https://arxiv.org/abs/2608.03711) (2026; the arXiv record reports acceptance at ECCV 2026).** Across 13 language and vision-language models, casing selected spans changes attention, with mixed accuracy effects; tested reasoning models were less sensitive in text. Target spans use known answers or object labels, so this does not directly test emphasis on instructions such as `ONLY`. See the authors' [target-selection protocol](https://arxiv.org/html/2608.03711v1#S3.SS2).

## Exclamation marks and punctuation

**Gourabathina, Gerych, Pan and Ghassemi, [The Medium is the Message: How Non-Clinical Information Shapes Clinical Decisions in LLMs](https://facctconference.org/static/docs/facct2025-206archivalpdfs/facct2025-final779-acmpaginated.pdf) (FAccT 2025).** Directly manipulates patient messages: Table 7 replaces all statement-ending periods with exclamation points, and separately tests uppercase and lowercase text. The study finds decision inconsistencies and reduced accuracy under non-clinical perturbations. It provides a direct exclamation-mark intervention, but the setting is clinical decision-making, not executable code, and the intervention is not a single appended `!!!` suffix. Overall perturbation findings must not be attributed to exclamation marks alone.

**Seleznyov and colleagues, [When Punctuation Matters: A Large-Scale Comparison of Prompt Robustness Methods for LLMs](https://arxiv.org/abs/2508.11383) (2025 author preprint).** Compares robustness approaches across eight Llama/Qwen/Gemma models and 52 Natural Instructions tasks, with additional frontier-model evaluations. Its [format components](https://arxiv.org/html/2508.11383v1#A7) vary descriptor case, separators, spacing and option wrappers. Relevant to controlling presentation and reporting sensitivity; it is broader than an isolated test of one versus three exclamation marks.

**Chauhan and colleagues, [Punctuation and Predicates in Language Models](https://arxiv.org/abs/2508.14067) (2025 author preprint).** Interventions on internal representations investigate punctuation's computational role in GPT-2, DeepSeek and Gemma, with model-specific findings. This is mechanistic background. Evidence that punctuation participates in internal computation does not imply that adding punctuation improves an instruction's effectiveness.

## General prompt formatting and design

**Sclar, Choi, Tsvetkov and Suhr, [Quantifying Language Models' Sensitivity to Spurious Features in Prompt Design](https://proceedings.iclr.cc/paper_files/paper/2024/hash/6c0e99d736da621403018ca7b32b1a4d-Abstract-Conference.html) (ICLR 2024).** Studies meaning-preserving formatting choices in few-shot prompts and finds substantial performance variation, with weak correspondence between good formats across models. Useful methodological support for testing multiple formats and models instead of treating one prompt as a model-independent measurement.

**He and colleagues, [Does Prompt Formatting Have Any Impact on LLM Performance?](https://arxiv.org/abs/2411.10541) (2024 author preprint).** Compares plain text, Markdown, JSON and YAML across tasks including code generation/translation. Supports studying presentation as an experimental variable, but does not isolate the causal effect of capitalization or the `NO MISTAKES!!!` instruction.

**Schulhoff and colleagues, [The Prompt Report: A Systematic Survey of Prompt Engineering Techniques](https://arxiv.org/abs/2406.06608) (2024, revised 2025).** A broad survey with a taxonomy of 58 text-based prompting techniques and additional multimodal techniques. Useful for terminology, examples, task decomposition and experimental context; it is not a controlled result that any single phrase, capitalization pattern or writing register is optimal.

## Formality, politeness and abbreviations

**Yin and colleagues, [Should We Respect LLMs? A Cross-Lingual Study on the Influence of Prompt Politeness on LLM Performance](https://aclanthology.org/2024.sicon-1.2/) (SICon workshop 2024).** Tests prompt politeness across English, Chinese and Japanese. Impolite prompts often perform poorly in the studied settings, but increasing politeness does not produce a universal improvement. Politeness is related to, but distinct from, grammatical formality, American English conventions and abbreviation use.

**Ersoy and colleagues, [In What Languages are Generative Language Models the Most Formal?](https://arxiv.org/abs/2302.12299) (2023 author preprint).** Tests how prompt formality relates to the style of XGLM/BLOOM continuations across five languages. Relevant to style transfer and register sensitivity, but the outcome is generated formality rather than programming correctness, and the models differ from the current experiment's instruction-tuned Qwen.

**Jiang, Liu and Zhang, [Evaluating and Improving ChatGPT-Based Expansion of Abbreviations](https://arxiv.org/abs/2410.23866) (2024 author preprint).** Studies expansion of abbreviated source-code identifiers. Its error analysis highlights missing context and failures to recognize abbreviations. This is adjacent evidence about abbreviation interpretation, not a comparison of abbreviation-heavy versus fully spelled-out task instructions.

An additional methodological lead is Brucks and Toubia's [Prompt architecture induces methodological artifacts in large language models](https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0319159) (PLOS ONE, 2025). Their experiments study ordering, labels, framing and justification. The discussion proposes prompt formality and text abbreviations as future research directions; it should not be cited as having already demonstrated an abbreviation or formality effect.

## Poetry as the input format

**Edgar and Hall, [Decoding the Black Box: Discerning AI Rhetorics About and Through Poetic Prompting](https://arxiv.org/abs/2512.05243) (2025; author record describes an IEEE SSCI late-breaking extended abstract/poster).** Examines poetry prompt patterns and model descriptions/evaluations of a poet and adaptations of creative works. It is directly about poetic input, but is not a large controlled benchmark showing better executable-code correctness.

**Bisconti and colleagues, [Adversarial Poetry as a Universal Single-Turn Jailbreak Mechanism in Large Language Models](https://arxiv.org/abs/2511.15304) (2025 author preprint, revised 2026).** Reports that reformulating requests as poetry can change safety/refusal outcomes across tested models. This is evidence about a different outcome from benign task accuracy. It does not establish that poetry improves code generation or that the authors' claimed transfer is universal outside their evaluation.

## Implications for this project's proposed experiments

- Selective keyword capitalization has a close attention-focused precedent, but we should test compliance with the emphasized requirement directly rather than assume attention is a sufficient explanation of correctness.
- Exclamation marks have been manipulated directly in prior work, but those settings and interventions differ from our appended punctuation conditions. Our reviewed reading list does not establish the exact `No mistakes` / `No mistakes.` / `No mistakes!!!` comparison as settled.
- The proposed very formal, plain standard American, abbreviation-heavy and poetic prompts need matched task requirements and checks for added ambiguity. Formality, dialect conventions and poetic form should be identified separately even if the first experiment compares bundled styles.
- Use plain-prose paraphrases as controls, record input-token changes, keep existing benchmark content unchanged, and assess output tokens, truncation and constraint compliance alongside correctness. Poetry can add line breaks, length and semantic changes; these need controls before attributing a result to poetic form.
- The work motivates further experiments; it does not change the interpretation of `first-pass`, retrofit its design, or start a new run.
