# Validation evidence

`tests.log` is the latest authoritative automated test run (64 tests). It includes temporary synthetic generation/evaluation/analysis contracts and four figure exporters, plus a non-executing import/signature check against installed EvalPlus 0.3.1. No candidate solutions were executed by host Python. Docker contracts were mocked because Docker is unavailable.

`humaneval-loader.json` and `mbpp-loader.json` record actual official loader outputs and dataset hashes, not model performance. `environment.json` is the initial infrastructure check; `environment-after-implementation.json` captures the later check and implementation commit. `prepare-pilot.log` and `pilot-completeness.json` verify preparation of a real 100-job pilot plan with zero generated samples. `generation-blocker.log` records the actual refusal to generate without Docker. Large benchmark bytes in the local planning directory are deliberately excluded from the distribution; the target machine must run `prepare` with a fresh run name.

Installation and earlier development logs are retained as provenance, including the initial incorrect-working-directory invocation. Only the final test log establishes current pass status. The prose-fixture correction is documented in protocol/deviations.md.
