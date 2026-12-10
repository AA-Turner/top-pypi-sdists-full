"""The continuation of a Session by a new execution, built from the Session's stored history."""

import hashlib
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from typing import Protocol, Self

from pydantic import JsonValue

from ...app_server.session.models import EncryptedHistoryEntry, SessionTokenUsage

NOTICE_KEY_ANNOTATION = "notice_key"
"""The annotation of a Session notice history entry that holds its `shown_notices` key."""

SHOWN_NOTICES_ANNOTATION = "shown_notices"
"""The annotation of a capability context history entry that holds the Session's `shown_notices`
as the model got them with that entry."""


class _AnnotatedHistoryEntry(Protocol):
    @property
    def annotations(self) -> Mapping[str, JsonValue]: ...


@dataclass(frozen=True, slots=True)
class SessionContinuation:
    """What a new execution of a Session needs to continue it without repeating the earlier one.

    `id_epoch` sets the ids it counts from zero apart from the earlier execution's,
    `shown_notices` are the notices the earlier execution already added to history, and
    `usage` is the Session's usage the earlier execution last reported, which the new one
    counts on from. None counts from zero.
    """

    id_epoch: str
    shown_notices: tuple[str, ...] = ()
    usage: SessionTokenUsage | None = None

    @classmethod
    def from_history(
        cls,
        history: Iterable[_AnnotatedHistoryEntry | EncryptedHistoryEntry],
        *,
        execution_id: str,
        usage: SessionTokenUsage | None = None,
    ) -> Self:
        """The continuation of the stored `history`, in history order, by `execution_id`.

        `execution_id` names the execution that continues the Session. It must differ for
        each such execution, and stay the same when that execution replays or is reset.

        The shown notices are the ones the earlier execution ended with. The last capability
        context entry records them as the model last got them; each notice entry after it
        adds its key. History written before these annotations existed gives no key, so the
        new Session adds its notices to history once more. So does an encrypted
        entry: only a holder of the Session's key can read its annotations.
        """
        shown: list[str] = []
        for entry in history:
            if isinstance(entry, EncryptedHistoryEntry):
                continue
            # Stored annotations are untyped JSON, written by whichever release stored them.
            snapshot = entry.annotations.get(SHOWN_NOTICES_ANNOTATION)
            if isinstance(snapshot, list):
                shown = [key for key in snapshot if isinstance(key, str)]
            key = entry.annotations.get(NOTICE_KEY_ANNOTATION)
            if isinstance(key, str) and key not in shown:
                shown.append(key)
        return cls(
            id_epoch=hashlib.sha256(execution_id.encode()).hexdigest()[:12],
            shown_notices=tuple(shown),
            usage=usage,
        )


__all__ = ["SessionContinuation"]
