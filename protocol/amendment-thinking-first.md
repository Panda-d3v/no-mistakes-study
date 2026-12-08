# Amendment 1: thinking-enabled primary study

Date: 2026-10-23 (America/Chicago).

**Reason and authorization:** after discussing the original non-thinking specification, the user explicitly said, “Yes I would rather use a thinking model first”. This replaces the original primary-mode choice before any empirical data. The model remains qwen3.5:9b through local Ollama; the ten suffix conditions, wrappers, benchmark, seeds, repetition count, evaluation and confirmatory comparisons remain unchanged.

## Active settings

| Setting | Previous draft | Amended primary |
|---|---:|---:|
| think | false | true |
| num_predict | 1024 | 8192 |
| num_ctx | 8192 | 16384 |
| HTTP timeout (seconds) | 600 | 1800 |
| temperature / top_p | .2 / .95 | .2 / .95 |
| main generations | 4920 | 4920 |

The agent selected the larger generation/context limits and request timeout as pre-pilot operational defaults so explicit thinking has room before the final code. The user requested thinking-first; these particular budget numbers are implementation choices, not user-specified numbers or empirically established adequate budgets. Pilot telemetry and truncation checks must establish feasibility. If the pilot reveals a technical budget problem, document an amendment and start/refreeze the appropriate new run before main collection. Do not change budgets to improve comparative correctness.

## Response handling

Ollama documents separate `message.thinking` and `message.content` fields. Preserve the complete raw response and extract Python only from final content. Record requested mode, observed thinking presence, thinking/final character lengths, aggregate API token counts and completion/truncation status. Do not invent separate thinking/answer token counts or infer more reasoning solely from length/latency.

Reject explicitly unsupported boolean thinking settings when `/api/show` advertises its supported values. Older metadata may be absent, so require observed behavior from the unscored warm-up: both nonempty thinking and final answer, completed without length truncation. Never fall back silently to think:false. After a successful warm-up, scored samples with empty/missing thinking stay in the dataset with a flag, rather than being selectively retried. A completed, length-limited thinking-only response has an empty final answer and is an invalid-output zero once evaluated; it is not transport missingness.

## Preservation and analysis scope

There were zero empirical generations and zero benchmark correctness evaluations at amendment time. The original specification stays verbatim in original-specification.txt. The previous config, preregistration draft and planned schedule are retained under superseded/. Earlier blocked-pilot artifacts are historical and cannot be resumed with the changed source/configuration; use fresh thinking-specific run names.

The engine's configuration hash, source hash, per-request mode and analysis consistency checks prevent silent mode mixing. Thinking-first observations form the primary study. Any later non-thinking comparison needs a separately frozen run/protocol and analysis.

References checked 2026-10-23:
- https://docs.ollama.com/capabilities/thinking
- https://docs.ollama.com/api/chat
- https://ollama.com/library/qwen3.5:9b

Local Ollama/model support and actual hardware capacity remain unverified because Docker/Ollama are absent here. This amendment is prospective, not an externally registered or completed empirical study.
