"""A completion history store that keeps every history in this process, for tests."""

import hashlib
import uuid
from collections.abc import Sequence

from pydantic import StrictInt, StrictStr, ValidationError

from ...completion.state import CompletionHistoryRef
from ...model import RuntimeModel
from .completion_history import (
    CompletionHistoryReadResult,
    CompletionHistoryStore,
    CompletionHistoryUnavailableError,
)

_BACKEND = "in_memory"
# Fixed, so a first append retried with the same `sequence_key` gets the same history ID.
_IN_MEMORY_NAMESPACE = uuid.UUID("0b8f8f55-3d0e-4c35-9a52-6f1e5a7f2c41")


class _InMemoryRefData(RuntimeModel):
    sequence_id: uuid.UUID
    node_hash: StrictStr
    count: StrictInt


class InMemoryCompletionHistoryStore(CompletionHistoryStore):
    """A `CompletionHistoryStore` that keeps every history in this process, for tests.

    The history ID comes from `sequence_key`, and the head hash from the base hash and the
    records.
    """

    def __init__(self) -> None:
        # Each head, by history ID and head hash: its base hash, count, and the records it appended.
        self._appends: dict[tuple[uuid.UUID, str], tuple[str | None, int, tuple[str, ...]]] = {}

    def _resolve_head(
        self, ref: CompletionHistoryRef
    ) -> tuple[_InMemoryRefData, tuple[str | None, int, tuple[str, ...]]]:
        if ref.backend != _BACKEND:
            raise CompletionHistoryUnavailableError(
                f"Completion history ref backend mismatch: "
                f"expected {_BACKEND!r}, got {ref.backend!r}"
            )
        try:
            data = _InMemoryRefData.model_validate(ref.data)
        except ValidationError as error:
            raise CompletionHistoryUnavailableError(
                "Malformed in-memory completion history ref"
            ) from error
        stored = self._appends.get((data.sequence_id, data.node_hash))
        if stored is None:
            raise CompletionHistoryUnavailableError(f"Unknown completion history head: {ref}")
        _, stored_count, _ = stored
        if stored_count != data.count:
            raise CompletionHistoryUnavailableError(
                f"Completion history ref count mismatch: expected {stored_count}, got {data.count}"
            )
        return data, stored

    async def read(
        self, ref: CompletionHistoryRef, *, session_id: str | None = None
    ) -> CompletionHistoryReadResult:
        del session_id
        data, (node_hash, _, records) = self._resolve_head(ref)
        chunks: list[tuple[str, ...]] = [records]
        while node_hash is not None:
            node_hash, _, records = self._appends[(data.sequence_id, node_hash)]
            chunks.append(records)
        return CompletionHistoryReadResult(
            records=[record for chunk in reversed(chunks) for record in chunk]
        )

    async def append(
        self,
        *,
        base: CompletionHistoryRef | None,
        records: Sequence[str],
        sequence_key: str,
        session_id: str | None = None,
    ) -> CompletionHistoryRef:
        del session_id
        # A bare string satisfies Sequence[str] statically but would store one record per character.
        if isinstance(records, str):
            raise TypeError(
                "Completion history records must be a sequence of strings, not a single str"
            )
        if not records:
            raise ValueError("A completion history append needs at least one record")
        base_data = self._resolve_head(base)[0] if base is not None else None
        hasher = hashlib.sha256((base_data.node_hash if base_data is not None else "").encode())
        for record in records:
            encoded = record.encode()
            hasher.update(len(encoded).to_bytes(8, "big") + encoded)
        head_data = _InMemoryRefData(
            sequence_id=(
                base_data.sequence_id
                if base_data is not None
                else uuid.uuid5(_IN_MEMORY_NAMESPACE, sequence_key)
            ),
            node_hash=hasher.hexdigest(),
            count=(base_data.count if base_data is not None else 0) + 1,
        )
        self._appends[(head_data.sequence_id, head_data.node_hash)] = (
            base_data.node_hash if base_data is not None else None,
            head_data.count,
            tuple(records),
        )
        return CompletionHistoryRef(
            backend=_BACKEND,
            data=head_data.model_dump(mode="json"),
        )


__all__ = ["InMemoryCompletionHistoryStore"]
