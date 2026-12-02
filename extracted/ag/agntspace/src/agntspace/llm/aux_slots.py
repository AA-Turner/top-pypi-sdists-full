"""Resolvers for the adjacent-subsystem slots (free-model slices 7-8).

The ``embedding`` and ``transcription`` slots do NOT flow through ModelRouter /
UniversalProvider — they drive FastEmbed/Ollama embeddings (``vault/embeddings``)
and Whisper STT (``llm/transcribe``) respectively. Those subsystems are
constructed early in boot (before the ModelRouter instance exists), so a tiny
standalone reader pulls the assigned model straight from ``assignments.yaml``
rather than depending on a live router.

Fail-soft by construction: a missing/disabled/``auto`` slot, or any read error,
returns the caller's ``default`` — byte-identical to today's behavior.
"""

from __future__ import annotations

import logging
from pathlib import Path

log = logging.getLogger(__name__)

_INHERIT = {"auto", "inherit", ""}  # arch:deterministic — inherit/empty sentinels, technical identifiers not strategy


def resolve_aux_slot(skills_dir: Path | str | None, slot: str, default: str = "") -> str:
    """Return the model assigned to ``slot`` in assignments.yaml, or ``default``.

    Only honors the assignment when the file's ``enabled`` flag is true AND the
    slot holds a concrete (non-``auto``) string. Never raises.
    """
    if not skills_dir:
        return default
    try:
        import yaml

        path = Path(skills_dir) / "_meta" / "model-routing" / "config" / "assignments.yaml"
        if not path.is_file():
            return default
        data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        if not isinstance(data, dict) or not data.get("enabled"):
            return default
        slots = data.get("slots")
        if not isinstance(slots, dict):
            return default
        value = slots.get(slot)
        if not isinstance(value, str):
            return default
        v = value.strip()
        if not v or v.lower() in _INHERIT:
            return default
        return v
    except Exception:
        log.debug("resolve_aux_slot(%s) failed — using default", slot, exc_info=True)
        return default
