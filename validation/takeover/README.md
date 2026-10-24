# Takeover validation evidence

This directory preserves new validation on the Apple M2 machine starting 2026-10-24. Earlier validation files outside this directory are historical and are not overwritten.

- baseline-tests.log: original commit 12e6826, 79 tests passed, synthetic/mocked checks and installed API contract only.
- audit-tests-*.log: successive post-audit test runs, also synthetic/mocked; no study observations.
- dependencies.txt and ../takeover-dependency-install-02.log: installed hash-pinned environment; pip check passed.
- doctor-01.json: actual local model/show/version, Docker and initial environment; readiness remains provisional until real selftests and warm-up.
- evaluator-image.json and docker-build-02.log: exact image identity and resolved base digest. base-image.json is an unsuccessful tag inspection (BuildKit did not load the base tag), not usable provenance.
- *-loader.json: official loader metadata and dataset hashes. No benchmark correctness outcomes.

Empirical outputs belong to fresh thinking-specific data/runs directories. Selftest/reference checks, warm-ups, pilot and main observations must remain separately identified.

Actual integration now passed in thinking-pilot-m2-20261024-03 and thinking-mbpp-selftest-m2-20261024-02. Earlier failures are retained. pilot-03's warm-up demonstrated thinking but halted for initial-load swap pressure; its full artifacts and incomplete analysis remain separate. resident-memory-check.json records a 45-second idle observation with the model loaded. The active pilot is thinking-pilot-m2-20261024-04, with a passing warm-up and ongoing scored collection. technical_report.py reads saved technical metadata only and never reads evaluation outcomes.

The exact Docker image is archived under data/runs/infrastructure-m2-20261024/evaluator-image.tar with a streaming SHA256 in archive-provenance.json. The original selected registry manifest hashes exactly to the API model digest. Ollama's local composed manifest has a distinct hash and appends registry-selection metadata; both are preserved and not confused with one another.

## Current streaming checkpoint (supersedes earlier in-progress descriptions)

Collection was paused by the user. Pilot-04 ended with four captures, subsequently evaluated using the restored exact Docker image. Pilot-05 was never created. No main run exists.

The user authorized stream:true implementation. streaming-tests-final.log records **111 passing automated tests**. These include synthetic NDJSON/transport fixtures, multi-packet field separation, exact byte/event capture, partial failures, fixed retries, truncation, recovery and a whole-request deadline. No actual Ollama request was made to validate this streaming change; real-model warm-up is still required on explicit resumption. Amendment 3 documents the change, while Amendment 2's provisional memory-policy discussion remains separate.

streaming-checkpoint.json records the current executable/configuration hashes and verifies the four earlier raw records without displaying their correctness comparisons. Earlier source archives/patches and REPRODUCE.md describe their dated checkpoints; consult STATUS.md for current state.
