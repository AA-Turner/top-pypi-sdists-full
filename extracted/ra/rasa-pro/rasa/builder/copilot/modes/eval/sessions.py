"""The Studio sessions that evaluation jobs reach their deployment with.

A job's payload is stored in the builder's database, and the model service's
bearer must never be. So the click that starts an evaluation leaves its target
here under a random key, puts only the key in the payload, and the job takes
the target out when it starts. The map lives in this process only: after a
restart the job finds no target, and the user starts the evaluation again.
"""

from __future__ import annotations

import uuid
from typing import Optional

from rasa.builder.copilot.pydantic_ai.remote_eval import RemoteEvalTarget

_held: dict[str, RemoteEvalTarget] = {}


def hold(target: RemoteEvalTarget) -> str:
    """Keep *target* for a job about to start, and return the key to take it."""
    key = uuid.uuid4().hex
    _held[key] = target
    return key


def take(key: object) -> Optional[RemoteEvalTarget]:
    """Remove and return the target held under *key*, or None if none is."""
    if not isinstance(key, str):
        return None
    return _held.pop(key, None)


def release(key: str) -> None:
    """Drop the target held under *key*, for a job that did not start."""
    _held.pop(key, None)
