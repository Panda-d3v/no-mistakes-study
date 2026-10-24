# Precollection engineering audit — 2026-10-24

All changes below preceded empirical model generations. The thinking-first amendment remains active. No suffix, wrapper, benchmark prompt/test, seed algorithm, schedule, repetition count, decoding setting, extraction rule or inferential method was changed. No comparative correctness outcomes were inspected.

## Reproduced baseline

Commit `12e6826` was exported to `/tmp/no-mistakes-baseline-12e6826` and tested against the installed hash-pinned dependencies: 79 tests passed. The original logs remain unchanged; new evidence is under `validation/takeover/`.

## Defects corrected

- Analysis previously compared recorded checksums to each other without hashing actual response/solution files. Generation resumption also lacked record-to-job identity checks. A shared verifier now checks the scheduled identity, model/mode, exact saved request, prompt hash, response bytes and extracted file bytes in generation, evaluation and analysis. Analysis also rejects inconsistent correctness/status values.
- Generation previously required only the existence of sandbox validation evidence. It now requires successful validation for the actual immutable image. Failed selftest attempts are retained, including Docker output, before reporting failure.
- Pilot-to-main transfer previously bound only source, configuration and model digest. The freeze now also binds benchmark SHA256, full model metadata/server version, and evaluator image identity. Main preparation/generation rejects changes in these identities.
- Transport-error attempts previously omitted resource samples and could retry despite observed memory pressure. Their telemetry is now retained, and pressure halts the run.
- Pilot freezing now validates saved artifacts and warm-up behavior/resources, requires scored-request telemetry, refuses observed resource pressure, and records technical diagnostics without comparative correctness.
- Docker self-validation previously checked only non-root UID and input existence as runtime isolation evidence. It now checks effective capabilities, no-new-privileges, seccomp, read-only root/input mounts, network interfaces and finite memory/PID/CPU cgroup limits.
- Environment snapshots now record psutil RAM/swap/disk values, psutil version and nonidentifying Apple CPU/RAM information. Analysis manifests bind the analysis source and saved input hashes.

These are implementation and provenance corrections, not outcome-driven methodological changes. Fresh thinking-specific run names are required; historical manifests are not edited. Regression tests cover artifact tampering, record reassignment and failed sandbox evidence. Further defects discovered through real integration will be appended before affected collection resumes.

## Infrastructure established so far

Host: Apple M2, 8 CPU cores, 24 GiB unified memory; Python 3.12.15. Docker Desktop server Engine 28.4.0, Linux arm64, approximately 8 GB VM memory. Ollama server 0.40.10. The exact requested tag was pulled rather than substituting the preinstalled latest tag.

Observed `qwen3.5:9b` digest: `d63f830f28d515fefea546f213fca7a75e9dd5176ef51a6deabc952d1c99a911`; API details: safetensors, qwen3_5, 9.7B, nvfp4, MLX runner. `/api/show` advertises thinking values false and true, default true. The preinstalled `qwen3.5:latest` has a different digest (`56671c2ab938` prefix), Q4_K_M, and is not used. These are observed server metadata, not a claim that public tags never change.

The evaluator build log resolves Python 3.12.9-slim to `sha256:48a11b7ba705fd53bf15248d1f94d36c39549903c5d59edcfa2f3f84126e7b44`. BuildKit did not load a separately inspectable base tag; the resolved digest in the build log is the base provenance. Real sandbox self-validation and empirical pilot feasibility are the next gates.

## Benchmark discussion before collection

The user asked whether another benchmark would be better. The recommendation was to retain full HumanEval+ as the declared primary, while treating a fixed date-filtered LiveCodeBench release as a potential separately frozen replication. No benchmark amendment was authorized or made. HumanEval+ has only 164 independent tasks and possible contamination/ceiling limitations; additional test cases improve scoring but do not increase the independent task count. The pilot is not used to choose a replacement based on comparative accuracy.

Sources checked 2026-10-24: https://github.com/evalplus/evalplus ; https://livecodebench.github.io/ ; https://docs.ollama.com/capabilities/thinking .

## First real sandbox integration

Run `thinking-pilot-m2-20261024-01` preserved its failed self-validation and collected zero model generations. All five deliberate examples and both official HumanEval+ reference/malformed checks returned their expected results. Effective UID, capabilities, seccomp, read-only mounts and cgroups passed. The added network assertion falsely failed because Docker Desktop's `/sys/class/net` exposes entries beyond the container's network namespace. The check was corrected to use the kernel's namespace-aware `socket.if_nameindex()`; sysfs entries remain in the evidence as informational telemetry. No network access was enabled or restriction relaxed. Source version 1 is archived in `validation/takeover/source-01.tar.gz`; a new run is prepared after this correction.

The namespace-aware query also lists kernel-created tunnel devices in this Docker Desktop build. A separate network-disabled diagnostic container established that every non-loopback interface is DOWN and the IPv4 route table is empty (`network-diagnostic.log`). The final gate checks interface UP/LOOPBACK flags and an empty route table, while preserving all device names and flags. This replaces an incorrect device-name assumption; network mode remains none, with all capabilities dropped. Both HumanEval+ and MBPP+ official reference/malformed checks had expected outcomes in these failed-isolation-gate attempts. Version 2 source and failed run trees are retained; no empirical model request preceded the final correction.

## Real integration passed; first unscored warm-up pressure halt

Run `thinking-pilot-m2-20261024-03` passed every selftest and effective-isolation gate. Separate MBPP+ integration passed in `thinking-mbpp-selftest-m2-20261024-02`, without any MBPP model requests. The exact image ID is preserved in each run. All 83 automated tests passed again before collection.

The unscored warm-up returned separate thinking/final fields with stop completion (331 aggregate output tokens, 27.43 seconds total). Available RAM never fell below 1.57 GiB, but swap rose from 1.55 GiB to 4.31 GiB during initial model loading (maximum growth 2.76 GiB). The unchanged 1 GiB swap-growth gate halted generation before any scored job. Full request, response and 28 samples remain immutable. No warm-up code was executed or scored. A read-only 45-second resident-model observation is being collected to distinguish initial loading from ongoing pressure. The pressure-halted run cannot be resumed through its failed warm-up gate; any further pilot needs a new documented run name. No threshold has been relaxed.

## Resident-model infrastructure recovery before scored collection

The 45-second read-only observation recorded zero swap growth, at least 3.16 GiB available RAM, and only the requested qwen3.5:9b model resident. `/api/ps` reports the frozen digest, MLX, context length 16384 and 7,745,554,900 model/VRAM bytes. This observation does not estimate scored-generation throughput or prove long-run feasibility.

A fresh run `thinking-pilot-m2-20261024-04` will repeat full sandbox validation and its own unscored warm-up with the already-loaded model. This is an explicitly recorded infrastructure recovery after a cold-load pressure halt. All thresholds, HTTP/request settings, suffixes, benchmark and scored schedule remain unchanged. No scored generation or comparative correctness outcome has been collected. Initial-load swap pressure remains a reported hardware limitation and is not erased by a successful resident-model warm-up. No completed response is overwritten or transferred between runs.

## Resumption: Docker tag inspection inconsistency

After user reactivation, `docker image ls` reported no-mistakes-eval:0.1.0 at the archived immutable ID, while `docker image inspect no-mistakes-eval:0.1.0` returned `No such image`. Inspection by sha256:169f4a5ffd63d898a3c7f4918e563e09f12ee610949b020b1f08a1a82e1a99c6 succeeded. Thus the earlier conclusion that the image had disappeared was too strong: the observed fault is in tag-based lookup; its underlying Docker cause remains unresolved.

The orchestrator now resolves the exact local reference to one full content ID using Docker's image list, inspects that ID, and verifies the exact tag remains bound in RepoTags. Ambiguous IDs or a changed binding are rejected. Actual execution already used the immutable ID. This compatibility correction does not relax isolation, permit host evaluation or substitute an image. Three new tests and the real-daemon check validate it; all 114 tests pass. The first streaming pilot plan failed before sandbox validation/model requests and is retained. Fresh run thinking-stream-pilot-m2-20261024-02 follows the corrected source.
