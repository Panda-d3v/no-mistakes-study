"""Durable raw stream capture. Partial attempts are evidence, never solutions."""
import os
import time
from pathlib import Path
from .environment import now
from .ollama_client import StreamAccumulator,parse_response
from .prompts import canonical
from .storage import sync_directory


def capture_stream(client, request, raw_path, events_path, label):
    raw_path=Path(raw_path);events_path=Path(events_path)
    if raw_path.exists():
        # A terminal packet saved before a crash can be recovered without inference.
        raw=raw_path.read_bytes();parse_response(raw,True)
        return raw
    parser=StreamAccumulator();started=time.monotonic();last_report=started;received=0
    with raw_path.open('xb') as raw_file,events_path.open('xb') as events:
        sync_directory(raw_path.parent)
        for chunk in client.iter_response_bytes('/api/chat',request):
            raw_file.write(chunk);raw_file.flush();os.fsync(raw_file.fileno())
            received+=len(chunk)
            # Save byte-arrival evidence before parsing; malformed bytes survive too.
            events.write(canonical(dict(received_at=now(),elapsed_seconds=time.monotonic()-started,
                                        chunk_bytes=len(chunk),received_bytes=received))+b'\n')
            events.flush();os.fsync(events.fileno())
            parser.feed(chunk)
            if time.monotonic()-last_report>=30:
                print(f'{label}: stream bytes received {received}; packets {parser.packets}; '
                      f'thinking characters {parser.thinking_characters}; '
                      f'final-answer characters {parser.answer_characters}',flush=True)
                last_report=time.monotonic()
        parser.finish()
    return raw_path.read_bytes()
