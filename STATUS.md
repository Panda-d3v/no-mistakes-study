# Delivery status

**Primary study revised to thinking enabled before data collection. Framework implemented and tested; empirical experiment blocked by missing local infrastructure.**

| Requirement | Evidence / status |
|---|---|
| Thinking-first protocol | `think:true`, 8192 generation tokens, 16384 context, 1800-second request timeout; amended before any data |
| Ten exact conditions; constant wrapper; matched seeds; shuffled order | Implemented and unit-tested |
| Full official HumanEval+ loader | Observed: 164 tasks, v0.1.10, EvalPlus 0.3.1, MD5/SHA256 recorded |
| Separate MBPP+ support | Loader observed: 378 tasks, v0.2.0; evaluator adapter implemented |
| Dependency reproducibility | Full hash-pinned lock resolved and installed on Python 3.12.14 |
| Immutable prompts/responses, checksums, resume and recovery | Unit and synthetic pipeline tests passed |
| Docker-only official original+extended evaluator | Implemented; hardened command and contracts tested; actual container selftest blocked |
| Analysis clustering, confirmatory/exploratory separation, bootstrap, Holm | Implemented; synthetic known-effect/no-effect checks passed |
| Four paper-quality figure exporters | All four export PDF/SVG/PNG in temporary synthetic pipeline test |
| Actual model digest, quantization and Ollama behavior | Unavailable; target machine must capture actual values |
| Hardware capacity and pilot throughput | Unavailable; resource monitoring and halting gates implemented |
| Pilot and main experiment | Not run; zero empirical generations/evaluations |
| Empirical raw outputs, pass rates, effects, CIs, p-values and figures | Not available; none fabricated |
| Methodology, preregistration and deviations | Included; local preregistration draft, technical freeze pending pilot |
| Paper draft | Included with actual implementation facts and explicit incomplete results |

The next step on a suitable machine is the README installation and pilot sequence. A completed sandbox validation and pilot freeze are required before main collection. No smaller model was substituted, no generated solutions were executed on the host, and no user benchmark outcomes were used to tune prompts.
