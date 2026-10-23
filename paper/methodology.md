# Methodology and reproducibility

## Scope

This framework implements a prospective controlled study of short correctness-instruction suffixes. It does not use a language model to grade outputs. The initial target is Ollama qwen3.5:9b with thinking enabled, as amended by the user before any empirical generation, full HumanEval+, and Python. Code has been implemented and tested using synthetic records; actual inference and container execution are blocked in the development environment.

## Experimental material

Pinned EvalPlus 0.3.1's official loader supplied all 164 HumanEval+ v0.1.10 tasks. The unchanged downloaded dataset has official MD5 `fe585eb4df8c88d844eeb463ea4d0302` and SHA256 `42526ec0e7d5f3ee0b06d6ced98f8c8bae3d76519151bfb3d36f79010645bd7f`. Those hashes identify observed local bytes, not a claim that benchmark releases are intrinsically immutable. The generation view contains only task_id, prompt, entry_point and prompt-derived signature. Reference solutions, contracts and original/extended test inputs remain evaluator material. Dataset loading does not execute reference or generated code on the host.

The MBPP+ adapter was separately checked on 378 official v0.2.0 tasks, SHA256 `b54e762755248ca411b523c917fa9f93c07b5ff2966bf60b3917b853926a3dad`. Its data are not pooled with HumanEval+. No MBPP+ inference or execution has been conducted.

## Manipulation and controls

There are ten conditions: an empty baseline plus a fully crossed three-level capitalization × three-level punctuation design. Exact strings, constant system message and wrapper are frozen in prompts.py and tested. The entire benchmark prompt is fenced, followed outside the fence by two newlines and the suffix for nonbaseline conditions. Case, punctuation and lack of additional text are not normalized. The same task, system message, decoding settings, suffix position and model digest are used across each matched set.

Every scored generation is a fresh chat request containing exactly two messages. Temperature is .2, top_p .95, context 16384, generation cap 8192, think true, stream false, HTTP timeout 1800 seconds. Context/output/timeout were raised before the pilot to accommodate thinking plus final code; these budgets are provisional until technical pilot validation, without accuracy-based optimization. No additional stop sequence or structured output constraint is applied. Actual model quantization, configuration, parameters, template, tag digest and Ollama version are saved from the target server rather than inferred from a public model listing. Model tags can change; generation verifies the frozen digest before each job and rejects a changed server/model configuration on resume.

Repetition seeds come from SHA256 of canonical JSON [task_id,repetition], with the first four bytes interpreted big-endian and masked to a nonnegative 31-bit value. Seeds are identical across conditions for each task/repetition, but this does not guarantee equal random-number paths across different prompts, devices or software versions. Job IDs hash task/condition/repetition separately. Every job is planned before collection and the complete list is shuffled with a recorded fixed seed.

## Pilot and collection

Ten tasks are selected using the recorded pilot seed, with all conditions generated once. Pilot outcomes are not used to optimize prompts or decoding. The pilot validates response capture, formatting, benchmark integration, sandbox controls, resource pressure and throughput. One unscored warm-up precedes scored collection per run. Its content and response are saved separately. Advertised thinking controls must support the requested boolean when metadata are present. The warm-up must produce separate nonempty thinking and final-answer fields and finish without length truncation; unsupported/missing observed thinking halts collection without falling back. Scored responses with empty or missing thinking are retained and flagged without resampling. Only final content is parsed as Python. RAM, swap, CPU and optional NVIDIA counters are recorded during requests; explicit warm-up telemetry is required. Operational pressure thresholds are in preregistration.md.

Main collection requires a completed, evaluated pilot freeze with identical source/configuration and the same model digest. Main generation independently regenerates every task/condition/repetition, including pilot-selected tasks. In the initial configuration there are 4,920 scored requests. Collection is serial, without correctness-based stopping.

## Provenance, recovery and missingness

The immutable run manifest contains configuration, source-content hash, task/job hashes, benchmark metadata and initial environment information. The model and sandbox identities are additional write-once manifests captured when available. The initial Git commit and worktree state are recorded. Source includes generation, analysis, extraction and container-worker files plus dependency metadata. Documentation can be amended without silently changing executable protocol hashes.

Each job saves its complete request before transport, exact returned response bytes before parsing, attempt logs, response and prompt checksums, extracted bytes and checksums, syntax/signature diagnostics, completion reason, truncation flag, token counts, duration and timestamps. API thinking content is retained in its own raw response field and never concatenated to the code. Requested mode, observed thinking presence, thinking character length and final-content character length are recorded. The aggregate API token count is kept verbatim; no separate token counts are inferred. Thinking-only responses that finish at the generation limit remain formatting failures in the primary denominator. Duration fields use seconds after converting the API's nanoseconds; raw metadata are unchanged.

Writes use a fully flushed same-directory temporary file followed by a non-replacing atomic hard link and directory fsync. A process lock prevents concurrent run writers. A captured successful response is never overwritten or regenerated; incomplete metadata can be rebuilt from it. Transport failure is allowed a fixed four-attempt budget with 1/3/9-second retry delays, recorded across resumes. Failed output content never triggers another generation. Malformed/incomplete HTTP success responses are retained and require technical review. A crash in an in-flight HTTP request before any response bytes reach storage is intrinsically ambiguous: the server may have computed a response that was never observed; this is not a preserved generation and cannot be reconstructed. Document such events rather than claiming exactly-once server execution.

Infrastructure-uncompleted samples retain missing outcomes. Invalid, malformed and truncated generated outputs remain in the end-to-end denominator. Analyses enumerate the full schedule, reject duplicate/mismatched records, and refuse inferential analysis when any planned score is absent. Missingness bounds assign every missing planned score zero or one to show the full possible range without assuming missing at random.

## Extraction

The response is parsed/compiled as Python without execution. If valid and nonempty it is retained verbatim; otherwise precisely one unambiguous Python/py-labeled fenced block may be extracted. Other blocks, unlabeled blocks and unmatched fences fail. There is no repair, added import or LLM-based selection. A top-level synchronous required function must be present. When a benchmark prompt supplies a signature, the adapter compares argument names and kinds, positional-only/keyword-only structure, variadic arguments and default arity, while ignoring annotations and default expressions. MBPP prompts without a signature retain null rather than consulting canonical code.

## Isolated official evaluation

The host orchestrator only parses text and launches Docker. It never imports or executes a candidate solution. Each evaluable sample runs in a fresh container using the official EvalPlus check_correctness/get_groundtruth implementation, both full original and extended suites, and official special oracles. Groundtruth/reference execution occurs only inside that container. The dataset bytes are copied unchanged into a private read-only input mount and checked by SHA256 inside the worker. One input mount carries only the candidate and benchmark; there is no host output mount, Docker socket, home directory or credential mount.

Containers have network none, read-only root, UID/GID 65534, all capabilities dropped, no-new-privileges, Docker's default seccomp profile, 2 CPU quota, 4 GiB memory with no added swap, 128 PIDs, 128 file descriptors, disabled core dumps, limited tmpfs work/tmp and a 64 MiB shared-memory area. The container-only entrypoint rejects host or root execution. The outer orchestrator imposes a wall timeout and output-size limit. Image content ID, run command, return status, container state and captured output are retained. Containers are force-removed after inspection.

Per-test time limits use max(1 second,4× official reference runtime); official EvalPlus internal task watchdogs are retained. fast_check stops a failing suite early but both original and extended suites are invoked. Success requires both statuses pass. Invalid format/signature samples are explicitly scored zero with not_run_invalid statuses. Official fail merges incorrect outputs and many runtime errors, so the framework reports a combined wrong_answer_or_runtime category. Timeout is separate when the official evaluator reports it. Ambiguous outer OOM/wall failures remain infrastructure missingness because they may occur in reference preparation or the worker.

The supplied selftest exercises successful, wrong, malformed, exception and nonterminating code plus a trusted official reference on both suites. Actual Docker selftest execution has **not** been possible here. Command-construction tests and mocks do not prove containment or integration; a suitable target machine must run this gate before collecting scored generations. Container isolation reduces risk and is not a proof against every kernel or evaluator vulnerability.

## Statistical analysis and figures

A task's mean across repetitions is the elementary outcome. Condition estimates average those task means. Paired contrasts average within-task differences. The task bootstrap resamples complete task rows, keeping every condition and repetition matched, for 10,000 draws and percentile 95% pointwise intervals.

Two confirmatory contrasts, C5−B0 and C8−C5, use two-sided task sign-flip tests with exact enumeration when at most 16 differences are nonzero, otherwise 100,000 draws and a +1 Monte Carlo correction. Holm correction controls the two-comparison family under valid underlying p-values. The sign-flip procedure assumes paired-label exchangeability or joint sign symmetry under the null, stronger than arbitrary equality of average success; this assumption is stated with the reported results.

Nine baseline contrasts form an exploratory Holm family. Eight categorical contrasts cover two capitalization marginal comparisons, two punctuation marginal comparisons and four reference-cell difference-of-differences interactions, also Holm-adjusted as their own exploratory family. No linear trend or ordinal intensity assumption is imposed. Confidence intervals remain pointwise and are not simultaneous familywise intervals.

Secondary summaries include formatting/syntax, base and extended pass rates, unresolved wrong/runtime failure, timeout, truncation, code length, output tokens and latency. Descriptive strata show whether patterns coincide with formatting and truncation; they do not alter the primary population. Length/latency are not interpreted as evidence of internal reasoning. Sensitivity bounds remain available even for complete data, where they coincide.

Figures follow prespecified condition order: success rates and clustered CIs; a labeled 3×3 heatmap; paired baseline effects and zero line; task-clustered mean output tokens. Formats are vector PDF/SVG and 300 dpi PNG. Synthetic figure-export tests are temporary and are not study figures.

## Interpretation

HumanEval contamination, a single model/size/digest, wrapper/suffix placement, tokenization, hardware-dependent stochasticity, benchmark imperfections, extraction decisions, 164 independent tasks, multiple testing and post-result discretion all constrain conclusions. Nonsignificance cannot establish equivalence, and no equivalence margin is prespecified. Other models, a non-thinking comparison and MBPP+ require separately frozen follow-up studies. Thinking and non-thinking observations must not be pooled as one primary condition. The local preregistration is a prospective draft, not evidence of external registry submission.
