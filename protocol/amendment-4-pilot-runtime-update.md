# Amendment 4: explicitly accepted runtime update during the technical pilot

Date: 2026-10-24 (America/Chicago; recorded after midnight UTC). The user confirmed intentionally updating Ollama and accepted retaining the technical pilot and finishing its remaining requests on 0.40.11. This exception is restricted to the pilot; it is not permission to mix runtime versions in the main study.

## Evidence and affected artifacts

The streaming pilot started under Ollama 0.40.10. At 23:39 UTC, a connection failed mid-stream, a subsequent connection was refused, and the existing fixed retry policy resumed. A later health check observed 0.40.11 with the same model digest. The collector was stopped at 97/100 complete records. All 97 complete records, the failed attempts, and the interrupted next request remain intact. Per-request server versions were not captured by the original collector, so the exact transition cannot be asserted for every historical request. Transport timing suggests the last five completed responses followed the restart; this remains a provenance inference, not a retroactively measured server-version field.

No comparative correctness outcomes from this pilot were used to accept the update. Pilot outputs remain excluded from the confirmatory main study. The original run manifest, original model.json, schedule, configuration, code, requests and responses are not rewritten. The known API/model digest is unchanged. No claim of numerical equivalence between Ollama patch versions is made.

## Bounded continuation

`scripts/continue_pilot_runtime.py` is a separate, explicit pilot-only entry point because the original generate entry point correctly rejects the changed frozen server version. It verifies the original source/configuration/benchmark hashes, all previously completed records, the sandbox identity and the unchanged model digest. It writes a separate immutable runtime-continuation manifest containing both full identities, script hash and exact completed/pending job IDs. The original source remains unchanged; this additional generation entry point is bound by its own recorded SHA256.

Before the remaining three requests, an additional unscored warm-up must validate separate thinking/final fields and unchanged resource gates on 0.40.11. Every actual continuation request, including a transport retry, checks the adopted version and model digest before and after transport. Another version/digest change halts continuation. The saved partial attempt consumes its original attempt slot; the existing four-attempt budget is not reset. Complete outputs are never replaced or resampled. Only the three pending scheduled jobs are collected.

## Freeze and main-study prerequisites

Completing 100 pilot captures does not itself freeze this mixed-runtime technical pilot or start main collection. Evaluation, technical review and an explicit final-runtime validation/freeze remain required. Original telemetry lost when the agent interrupted a partial request must be reported as missing, never reconstructed from later memory readings. The main collector needs version checks around every request/retry before the 4920-request study is launched, and its protocol must bind the final validated server version. The agent goal remains paused; this bounded continuation only finishes the user-approved background pilot collection.
