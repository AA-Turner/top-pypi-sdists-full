"""Recipient-aware immutable context snapshots for external runtimes."""

from __future__ import annotations

import asyncio
import hashlib
import json
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

_SENSITIVE_SOURCE_NAMES = frozenset({  # arch:deterministic — credential-file denylist
    "credentials.json", "secrets.json", "auth.json", ".netrc", ".npmrc",
    "id_rsa", "id_ed25519",
})
_SENSITIVE_SOURCE_SUFFIXES = (  # arch:deterministic — credential-file denylist
    ".pem", ".key", ".p12", ".pfx",
)


def sensitive_context_source(source: str) -> bool:
    """Conservatively keep credential-shaped files out of external context."""
    normalized = source.replace("\\", "/").lower()
    name = normalized.rsplit("/", 1)[-1]
    return (
        name in _SENSITIVE_SOURCE_NAMES
        or name == ".env"
        or name.startswith(".env.")
        or name.endswith(_SENSITIVE_SOURCE_SUFFIXES)
        or "/.agntspace/credentials" in normalized
    )


@dataclass(frozen=True)
class ContextCandidate:
    source: str
    content: str
    provenance: str
    trust: str = "untrusted"
    category: str = "memory"


@dataclass(frozen=True)
class ContextExcerpt:
    source: str
    content: str
    provenance: str
    trust: str
    category: str
    content_sha256: str


@dataclass(frozen=True)
class ContextOmission:
    category: str
    reason_code: str


@dataclass(frozen=True)
class ContextSnapshot:
    snapshot_id: str
    recipient: str
    project_id: str
    policy_revision: str
    excerpts: tuple[ContextExcerpt, ...]
    omissions: tuple[ContextOmission, ...]


class ContextSnapshotConflict(RuntimeError):
    def __init__(self, reason_code: str) -> None:
        self.reason_code = reason_code
        super().__init__(reason_code)


def _snapshot_payload(snapshot: ContextSnapshot) -> dict[str, Any]:
    return {
        "recipient": snapshot.recipient,
        "project_id": snapshot.project_id,
        "policy_revision": snapshot.policy_revision,
        "excerpts": [excerpt.__dict__ for excerpt in snapshot.excerpts],
        "omissions": [omission.__dict__ for omission in snapshot.omissions],
    }


def _canonical_payload(snapshot: ContextSnapshot) -> str:
    return json.dumps(
        _snapshot_payload(snapshot), sort_keys=True, separators=(",", ":"),
        ensure_ascii=False,
    )


class ContextSnapshotService:
    """Persist immutable recipient/policy-bound exports in the vault database."""

    def __init__(self, db, *, connection_lock: asyncio.Lock | None = None) -> None:  # noqa: ANN001
        self._db = db
        self._lock = connection_lock or asyncio.Lock()

    async def persist(self, snapshot: ContextSnapshot) -> bool:
        payload = _canonical_payload(snapshot)
        digest = hashlib.sha256(payload.encode("utf-8")).hexdigest()
        async with self._lock:
            try:
                await self._db.execute("BEGIN IMMEDIATE")
                cursor = await self._db.execute(
                    "SELECT recipient, project_id, policy_revision, payload_json, "
                    "payload_sha256 FROM agent_execution_context_snapshots "
                    "WHERE snapshot_id = ?",
                    (snapshot.snapshot_id,),
                )
                row = await cursor.fetchone()
                identity = (
                    snapshot.recipient, snapshot.project_id, snapshot.policy_revision,
                    payload, digest,
                )
                if row is not None:
                    if tuple(row) != identity:
                        raise ContextSnapshotConflict("context_snapshot_identity_conflict")
                    await self._db.commit()
                    return False
                await self._db.execute(
                    "INSERT INTO agent_execution_context_snapshots "
                    "(snapshot_id, recipient, project_id, policy_revision, payload_json, "
                    "payload_sha256, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
                    (snapshot.snapshot_id, *identity, datetime.now(UTC).isoformat()),
                )
                await self._db.commit()
                return True
            except BaseException:
                if self._db.in_transaction:
                    await self._db.rollback()
                raise

    async def load(self, snapshot_id: str) -> ContextSnapshot | None:
        cursor = await self._db.execute(
            "SELECT recipient, project_id, policy_revision, payload_json, payload_sha256 "
            "FROM agent_execution_context_snapshots WHERE snapshot_id = ?",
            (snapshot_id,),
        )
        row = await cursor.fetchone()
        if row is None:
            return None
        payload = str(row[3])
        if hashlib.sha256(payload.encode("utf-8")).hexdigest() != str(row[4]):
            raise ContextSnapshotConflict("context_snapshot_digest_mismatch")
        data = json.loads(payload)
        if (
            data.get("recipient") != str(row[0])
            or data.get("project_id") != str(row[1])
            or data.get("policy_revision") != str(row[2])
        ):
            raise ContextSnapshotConflict("context_snapshot_binding_mismatch")
        return ContextSnapshot(
            snapshot_id=snapshot_id,
            recipient=str(row[0]),
            project_id=str(row[1]),
            policy_revision=str(row[2]),
            excerpts=tuple(ContextExcerpt(**item) for item in data.get("excerpts", [])),
            omissions=tuple(ContextOmission(**item) for item in data.get("omissions", [])),
        )


def build_context_snapshot(
    *,
    recipient: str,
    project_id: str,
    policy_revision: str,
    candidates: list[ContextCandidate],
    contract: Any,
    recipient_is_cloud: bool,
    allowed_categories: frozenset[str],
) -> ContextSnapshot:
    """Export only provenance-known, category-authorized, ungated excerpts."""
    excerpts: list[ContextExcerpt] = []
    omissions: list[ContextOmission] = []
    for candidate in candidates:
        category = candidate.category.strip() or "unknown"
        if category not in allowed_categories:
            omissions.append(ContextOmission(category, "category_not_authorized"))
            continue
        if not candidate.provenance.strip() or not candidate.source.strip():
            omissions.append(ContextOmission(category, "unknown_provenance"))
            continue
        if sensitive_context_source(candidate.source):
            omissions.append(ContextOmission(category, "sensitive_source"))
            continue
        if recipient_is_cloud:
            # External recipients are cloud boundaries even when AgntSpace's
            # primary chat is configured for local-only inference. Use the
            # mode-independent gate so local mode cannot declassify a source.
            gated = contract.gated_folder_touching(candidate.source)
            if gated is not None:
                omissions.append(ContextOmission(category, "gated_source"))
                continue
        if (
            category == "memory"
            and not candidate.source.replace("\\", "/").startswith(
                f"projects/{project_id}/"
            )
        ):
            # Enforce project scope again at the final export boundary. Route
            # filtering and search constraints are useful, but neither is an
            # authorization boundary for continuation or future callers.
            omissions.append(ContextOmission(category, "cross_project_source"))
            continue
        content = candidate.content
        excerpts.append(ContextExcerpt(
            source=candidate.source,
            content=content,
            provenance=candidate.provenance,
            trust=candidate.trust,
            category=category,
            content_sha256=hashlib.sha256(content.encode("utf-8")).hexdigest(),
        ))

    # A prior answer may quote an excerpt that the current export excludes.
    if omissions:
        derived = {"handoff_output", "handoff_tool_output"}
        for item in excerpts:
            if item.category in derived:
                omissions.append(ContextOmission(item.category, "source_context_withheld"))
        excerpts = [item for item in excerpts if item.category not in derived]

    canonical = {
        "recipient": recipient,
        "project_id": project_id,
        "policy_revision": policy_revision,
        "excerpts": [excerpt.__dict__ for excerpt in excerpts],
        "omissions": [omission.__dict__ for omission in omissions],
    }
    digest = hashlib.sha256(
        json.dumps(canonical, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    return ContextSnapshot(
        snapshot_id=f"ctx-{digest}",
        recipient=recipient,
        project_id=project_id,
        policy_revision=policy_revision,
        excerpts=tuple(excerpts),
        omissions=tuple(omissions),
    )

