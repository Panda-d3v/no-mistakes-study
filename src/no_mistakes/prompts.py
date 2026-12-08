"""Literal protocol strings. Never normalize benchmark whitespace."""
from dataclasses import dataclass
import hashlib
import json

SYSTEM = """You are solving Python programming problems.

Return only executable Python code that defines
the requested function.

Preserve the required function name and signature.

Do not include Markdown formatting, explanatory
prose, or test assertions."""
PREFIX = "Complete the Python programming task below.\nReturn a complete Python solution.\n\n```python\n"

@dataclass(frozen=True)
class Condition:
    id: str
    capitalization: str | None
    punctuation: str | None
    suffix: str

CONDITIONS = (Condition("B0", None, None, ""),) + tuple(
    Condition(f"C{1 + i * 3 + j}", cap, punct, words + mark)
    for i, (cap, words) in enumerate((("lowercase", "no mistakes"),
        ("sentence", "No mistakes"), ("uppercase", "NO MISTAKES")))
    for j, (punct, mark) in enumerate((("none", ""), ("period", "."), ("exclamation", "!!!")))
)
BY_ID = {c.id: c for c in CONDITIONS}

def render(prompt: str, condition_id: str) -> list[dict]:
    c = BY_ID[condition_id]
    user = PREFIX + prompt + "\n```"
    if c.suffix:
        user += "\n\n" + c.suffix
    return [{"role": "system", "content": SYSTEM}, {"role": "user", "content": user}]

def canonical(value) -> bytes:
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode("utf-8")

def digest(value) -> str:
    return hashlib.sha256(canonical(value)).hexdigest()

def seed_for(task_id: str, repetition: int) -> int:
    # The first four bytes of SHA256(JSON [task_id, repetition]), masked to int31.
    return int.from_bytes(hashlib.sha256(canonical([task_id, repetition])).digest()[:4], "big") & 0x7fffffff
