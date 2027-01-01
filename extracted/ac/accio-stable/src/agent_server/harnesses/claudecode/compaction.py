"""Track compaction of a loaded trajectory across Claude CLI processes."""

import asyncio
import json
from pathlib import Path

from agent_server.types.llmcall import (
    AGENT_ROLE_HEADER, CONTEXT_COMPACTED_HEADER, REQUEST_TYPE_HEADER, LLMAgentRole,
    LLMCompactionTrigger, LLMRequestType,
)


def read_compaction_boundaries(home: Path, session_id: str) -> dict[str, LLMCompactionTrigger]:
    """Read the exact native main Session's persisted boundaries in transcript order."""
    paths = list((home / "projects").glob(f"*/{session_id}.jsonl"))
    if not paths:
        return {}
    if len(paths) != 1:
        raise ValueError("Multiple native Claude transcripts for the current Session")
    boundaries = {}
    with paths[0].open(encoding="utf-8") as stream:
        for line in stream:
            if not line.strip():
                continue
            row = json.loads(line)
            if not isinstance(row, dict):
                raise ValueError("Invalid native Claude transcript record")
            if (row.get("type") != "system" or row.get("subtype") != "compact_boundary"
                    or row.get("sessionId") != session_id or row.get("isSidechain") is not False):
                continue
            metadata, identity = row.get("compactMetadata"), row.get("uuid")
            if (not isinstance(metadata, dict) or not isinstance(identity, str) or not identity
                    or metadata.get("trigger") not in {item.value for item in LLMCompactionTrigger}):
                raise ValueError("Invalid native Claude compaction boundary")
            boundaries[identity] = LLMCompactionTrigger(metadata["trigger"])
    return boundaries


class TrajectoryCompaction:
    """Attribute each persisted main-session boundary once across CLI restarts."""

    def __init__(self, home: Path, session_id: str) -> None:
        self._home = home
        self._session_id = session_id
        self._seen: set[str] = set()
        self._pending: LLMCompactionTrigger | None = None
        self._reported: list[str] = []

    def seed(self, session_id: str, boundaries: set[str]) -> None:
        """Imported boundaries precede this Session and must not mark its first request."""
        self._session_id = session_id
        self._seen = boundaries

    async def refresh(self) -> None:
        boundaries = await asyncio.to_thread(read_compaction_boundaries, self._home, self._session_id)
        for identity, trigger in boundaries.items():
            if identity in self._seen:
                continue
            self._seen.add(identity)
            # A native header can precede its transcript record. Consume a matching
            # report only once, even when consecutive events use the same trigger.
            if self._reported and self._reported[0] == trigger.value:
                self._reported.pop(0)
            else:
                self._reported.clear()
                self._pending = trigger

    def apply(self, headers: dict[str, str]) -> None:
        if (headers.get(AGENT_ROLE_HEADER) != LLMAgentRole.MAIN
                or headers.get(REQUEST_TYPE_HEADER) != LLMRequestType.AGENT_LOOP):
            return
        if CONTEXT_COMPACTED_HEADER in headers:
            native = headers[CONTEXT_COMPACTED_HEADER]
            # A different trigger must belong to a newer event than the pending one.
            if self._pending is None or native != self._pending.value:
                self._reported.append(native)
        elif self._pending is not None:
            headers[CONTEXT_COMPACTED_HEADER] = self._pending.value
        self._pending = None
