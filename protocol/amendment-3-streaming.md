# Amendment 3: streaming response capture

Date: 2026-10-24. User authorization: after discussing why nonstreaming calls conceal model activity, the user agreed to enable streaming and filter the answer fields. This authorizes the collector change and validation. Benchmark collection remains paused at the user's preceding request; no new model request or pilot is launched as part of this change.

## Change and scope

Active configs now request `stream:true`, replacing `stream:false`. Thinking remains true. Model/tag/digest requirement, quantization, temperature .2, top_p .95, context 16384, generation cap 8192, 1800-second request budget, exact suffixes/wrapper, benchmark, schedule/seeds, repetitions, extraction and statistical comparisons are unchanged. Changing response delivery is not claimed to guarantee identical sampled output across requests, runtimes or modes.

Four earlier scored pilot responses and two unscored warm-ups were collected under nonstreaming capture. They remain in their original run directories with original requests and manifests. All four pilot outputs were subsequently evaluated using the exact restored Docker image; no comparative pilot correctness was inspected to choose settings. No main generations exist. No nonstreaming observation is relabeled as streaming. A new thinking/streaming pilot and freeze are required before main collection.

## Response separation and preservation

The collector saves the exact HTTP body bytes returned by Ollama (NDJSON, after ordinary HTTP transfer decoding) as they arrive. Thinking and final answer are joined only within their respective `message.thinking` and `message.content` fields, in packet order. Deltas in the terminal packet are included once. Only the completed final-answer content reaches the existing Python extractor. No regex-based reasoning removal, code repair, partial-code salvage or merging of thinking into solutions is introduced.

Each attempt has an append-only `attempt-NN.stream.body` and `attempt-NN.stream-events.jsonl`. Each received byte block is flushed/fsynced before parsing; event rows record arrival time, elapsed time and byte counts. Read boundaries are transport-buffer boundaries, not necessarily individual tokens or NDJSON packet boundaries. Successful exact body bytes are also published write-once as `response.body`; that file is NDJSON for streaming runs, JSON for historical nonstreaming runs. Generation records identify the encoding and hash both the selected stream and events. A derived assembled response is reconstructed deterministically from the raw body, rather than represented as an original nonstreaming API response.

Progress messages distinguish client/resource waiting heartbeats from received-byte/packet counts and thinking/final character counts. These counts are not separate thinking/answer token counts. The server's aggregate count and durations are preserved from the terminal packet. A missing server timestamp stays null rather than being invented at recovery time.

## Completion, failure and recovery

`done:true` is required for a completed stream. Budget exhaustion with only thinking is a completed invalid output, retained without retry. Disconnects, server errors or EOF without a terminal packet are infrastructure failures under the existing fixed four-attempt budget; every partial stream remains saved. A partial unterminated JSON frame is incomplete transport data, not candidate code. Malformed complete frames, invalid field types, model changes within a stream, or packets after completion halt for protocol review without output-based retries.

A terminal packet durably saved before a crash or trailing transport failure is recovered without another model request. An unlogged partial-stream crash consumes an attempt rather than silently resetting the retry allowance. Missing original resource telemetry is not replaced by measurements from recovery time; freezing remains blocked if required telemetry is lost. Warm-up partial streams and resources are retained, and an incomplete warm-up is not silently resampled.

The streaming transport enforces an overall 1800-second deadline rather than granting another full timeout whenever a new token arrives. There is no 30-second inactivity cancellation. Streaming liveness does not establish Python correctness.

## Validation and remaining gate

The automated suite uses synthetic API packets and mocked transport. It tests arbitrary Unicode/packet boundaries, field separation, terminal deltas, byte preservation before subsequent reads, arrival logs, incomplete/malformed streams, fixed retry budgets, thinking-only truncation, code fences spanning packets, integrity checks, overall deadlines and crash recovery. These are validation fixtures, not empirical model observations. Actual Ollama streaming behavior must still pass the unscored warm-up when collection is explicitly resumed.

The provisional Amendment 2 RAM/swap cutoffs are separate from streaming and have not been empirically validated as appropriate hardware limits. The user questioned them; this amendment does not resolve that discussion or make another memory-policy change.

Official API documentation checked 2026-10-24:
- https://docs.ollama.com/api/streaming
- https://docs.ollama.com/api/chat
- https://docs.ollama.com/capabilities/thinking

## Execution resumed

The user subsequently reactivated the full study goal. On resumption, all 111 tests passed again, and local Ollama reported the same digest and server version. Docker's initial doctor lookup failed transiently; a direct lookup and reload of the exact archive confirmed image sha256:169f4a5ffd63d898a3c7f4918e563e09f12ee610949b020b1f08a1a82e1a99c6. Fresh run `thinking-stream-pilot-m2-20261024-01` is designated for actual streaming validation and the full 100-generation pilot. Current documented resource gates are retained without further relaxation. They remain provisional operational limits; a successful pilot, not these thresholds alone, must establish feasibility. Earlier nonstreaming runs remain separate.
