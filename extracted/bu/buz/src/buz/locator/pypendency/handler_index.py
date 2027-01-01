from dataclasses import dataclass
from typing import Mapping, Optional


@dataclass(frozen=True)
class HandlerIndexEntry:
    handler_fqn: str
    message_fqn: str


class HandlerIndex:
    """Precomputed `handler_id -> (handler_fqn, message_fqn)` map.

    It lets a `PreComputedContainerLocator` resolve only the handlers that serve a given message instead of
    instantiating every registered handler to learn which message each one handles. Entries are
    usually generated at build time from the handler classes; the index never touches the container.
    """

    def __init__(self, entries: Mapping[str, HandlerIndexEntry]) -> None:
        self.__entries: dict[str, HandlerIndexEntry] = dict(entries)

    def get(self, handler_id: str) -> Optional[HandlerIndexEntry]:
        return self.__entries.get(handler_id)

    def __contains__(self, handler_id: object) -> bool:
        return handler_id in self.__entries

    def __len__(self) -> int:
        return len(self.__entries)

    @classmethod
    def from_primitives(cls, raw: Mapping[str, Mapping[str, str]]) -> "HandlerIndex":
        entries: dict[str, HandlerIndexEntry] = {}
        for handler_id, value in raw.items():
            try:
                entries[handler_id] = HandlerIndexEntry(
                    handler_fqn=value["handler_fqn"],
                    message_fqn=value["message_fqn"],
                )
            except (KeyError, TypeError) as exception:
                raise ValueError(f"Invalid handler index entry for {handler_id}: {value!r}") from exception
        return cls(entries)
