# Reproduce the takeover checkpoint

The active protocol remains configs/main.yaml (thinking enabled, exact qwen3.5:9b tag). Do not use configs/validation-mbpp.yaml to collect the primary study; it is a separate integration configuration only.

## Environment and source

Python 3.12.15 on Apple M2 / macOS. Install the unchanged hash-pinned requirements.lock into a virtual environment and install this project with --no-deps. The initial Git commit is 12e6826266990d94194f317960fba67bde45d941. Engineering changes are uncommitted and preserved by precollection-03.patch and source-03.tar.gz; the actual executable content hash is f1b0819f255d86d966d62ee8198fe36eadc34725ed9309aa38ae037362fa2914. Run manifests record both the initial commit and dirty worktree. Reproduce the validated code from the source archive or initial commit plus patch; do not treat the initial commit alone as the audited implementation.

```
python3.12 -m venv .venv
.venv/bin/python -m pip install --require-hashes -r requirements.lock
.venv/bin/python -m pip install --no-deps -e .
MPLCONFIGDIR=/tmp/no-mistakes-mpl .venv/bin/python -m unittest discover -s tests -v
```

The baseline tests used an exported original commit under /tmp and PYTHONPATH pointing at its src directory. All 79 passed; the current regression suite has 83 passing tests. These tests use synthetic/mocked records and do not report study performance.

## Exact runtime identities

- Ollama server 0.40.10. qwen3.5:9b API digest d63f830f28d515fefea546f213fca7a75e9dd5176ef51a6deabc952d1c99a911, nvfp4/safetensors, MLX, reported size 9.7B. Full metadata is model.json in each attempted inference run. Pulling the same tag on another date or platform may select a different artifact; verify digest and metadata before collecting or reproducing.
- Selected registry manifest and the locally composed manifest are preserved under data/runs/infrastructure-m2-20261024/. The registry manifest's SHA256 equals the API digest. Its layer digests identify the exact weights, tokenizer and metadata. The local composed manifest appends selection metadata and has a different hash; it is not the API digest.
- Evaluator image ID sha256:169f4a5ffd63d898a3c7f4918e563e09f12ee610949b020b1f08a1a82e1a99c6. Archive data/runs/infrastructure-m2-20261024/evaluator-image.tar has SHA256 67a255f6a63e32987bf71b0a1f03eb800d8e9fb2775c2cc5d587515228e0c26b. `docker load --input` that archive reproduces the image filesystem. Rebuilding can differ even with the resolved base digest because installation/build tools and metadata can change.
- HumanEval+ v0.1.10 SHA256 42526ec0e7d5f3ee0b06d6ced98f8c8bae3d76519151bfb3d36f79010645bd7f; separate MBPP+ v0.2.0 SHA256 b54e762755248ca411b523c917fa9f93c07b5ff2966bf60b3917b853926a3dad. Official loaders and exact bytes are preserved in run trees.

## Execution status and continuation

The active pilot is data/runs/thinking-pilot-m2-20261024-04. It has passed actual sandbox and unscored thinking/resource warm-up checks and is collecting 100 scored requests. The pressure-halted pilot-03 has zero scored outputs; its warm-up is preserved separately. The engineering audit records all earlier failed isolation assertions and the resident-model recovery. Do not overwrite or relabel those attempts.

```
# After checking that the existing collector has exited, resume if appropriate:
.venv/bin/no-mistakes generate --run data/runs/thinking-pilot-m2-20261024-04
# Technical-only diagnostics, which never read evaluation outcomes:
.venv/bin/python scripts/technical_report.py --run data/runs/thinking-pilot-m2-20261024-04
# Once all 100 pilot requests are captured:
.venv/bin/no-mistakes evaluate --run data/runs/thinking-pilot-m2-20261024-04 --evaluation eval-v1
.venv/bin/no-mistakes completeness --run data/runs/thinking-pilot-m2-20261024-04 --evaluation eval-v1
# Review technical reliability, memory, formatting, truncation and runtime only.
.venv/bin/no-mistakes freeze --run data/runs/thinking-pilot-m2-20261024-04 --evaluation eval-v1
```

Main preparation requires a successful freeze and identical source/configuration, benchmark, server/model and evaluator identity. Use a fresh thinking-main run name and follow the README main sequence. No main run has been authorized to bypass the pilot gates. If a resource gate fails, preserve every captured output and document mitigation before starting an appropriate fresh run; do not relax thresholds or discard errors to manufacture feasibility.

Large empirical/infrastructure artifacts are intentionally Git-ignored but must be retained with this workspace. Synthetic test data are temporary and never research observations. No model candidate has been executed on the host.

## Superseding checkpoint: user-authorized streaming, collection paused

The execution-status paragraph above is historical. Pilot-04 halted after four captures; all four were subsequently evaluated. Pilot-05 was never created. The user paused collection, then authorized implementation of stream:true. No new pilot or model request was started. The current code/configuration hashes are in streaming-checkpoint.json; the current source archive and patch are source-streaming.tar.gz and streaming.patch. The final suite has 111 passing tests. Use Amendment 3 for the raw NDJSON/event format and recovery rules. Actual Ollama streaming warm-up, a fresh full pilot, operational-policy review and freeze remain prerequisites to main collection.

## Resumed execution checkpoint

The user reactivated the full goal. The active run is now thinking-stream-pilot-m2-20261024-02, collector session 6912. Its actual streaming warm-up passed; real-streaming-warmup-02.json preserves its metadata/hashes. The current suite has 114 passing tests, including the Docker exact-reference-to-ID binding fix. Source-resumed-streaming.tar.gz contains the complete executable source, including files that were untracked at archive time. A Git diff patch alone does not include untracked files; use the full source archive or the complete subsequent Git checkpoint to reproduce this implementation.

No main run has started. After the collector finishes all 100 pilot jobs, evaluate with a fresh evaluation version using this corrected evaluator source, review the technical-only report, check completeness and freeze. Do not infer completion from a session identifier or lock file alone: poll session 6912 (write_stdin) for live/terminal status, and inspect its preserved outputs. Continue the same run without overwriting outputs when resumable; no new sampling based on correctness.
