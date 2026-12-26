"""
Memories a person told a run to leave out.

When an administrator starts another run of a mission (Act on mission, Investigate further) they may leave out earlier
runs, episodes and lessons: a wrong diagnosis is otherwise handed to every run after it. Sutram records the choice on
the new run, metadata.operator_overrides.ignored_memories, and every memory read of that run leaves those items out
(mission_ledger.memory_op, fault_memory.load_fault_memory). Nothing is deleted: other missions still remember them.

An id is a run's session id (its episode, whichever store it is read from, is the same memory) or a lesson's
bullet_id. Leaving out a run also leaves out a lesson only that run taught: its cause would come back as a lesson.
A lesson other runs confirmed stays, unless it is named itself.
"""
from typing import Any, FrozenSet, Iterable, List, Mapping, Optional

from guardianhub import get_logger

logger = get_logger(__name__)

NOTHING: FrozenSet[str] = frozenset()
_EPISODE_PREFIXES = ("aar-", "EP-")          # the vector copy's id and the graph node's, both around the session id
_ID_KEYS = ("bullet_id", "lesson_id", "session_id", "id")


class ChoiceUnknown(RuntimeError):
    """What to leave out could not be read, so no memory may be used."""


def memory_id(value: Any) -> str:
    text = str(value or "").strip()
    for prefix in _EPISODE_PREFIXES:
        if text.startswith(prefix):
            return text[len(prefix):]
    return text


def ids_of(mission: Optional[Mapping]) -> FrozenSet[str]:
    """The ids a mission's row says to leave out."""
    meta = (mission or {}).get("metadata") or (mission or {}).get("metadata_info") or {}
    overrides = meta.get("operator_overrides") if isinstance(meta, Mapping) else None
    listed = overrides.get("ignored_memories") if isinstance(overrides, Mapping) else None
    return frozenset(filter(None, (memory_id(x) for x in listed))) if isinstance(listed, (list, tuple)) else NOTHING


async def ignored_by(tenant_id: Optional[str], session_id: Optional[str]) -> FrozenSet[str]:
    """What this run leaves out. Asked twice, then raises ChoiceUnknown: a run without memories is slower, one that
    uses what a person left out is wrong."""
    from guardianhub.agents import mission_ledger, mission_stop
    if not (tenant_id and session_id) or not mission_ledger.ledger_enabled():
        return NOTHING
    for last in (False, True):
        try:
            mission = await mission_stop.read_mission(tenant_id, session_id)
            return frozenset((mission or {}).get("ignored_memories") or ())
        except Exception as e:
            if last:
                raise ChoiceUnknown(f"{session_id}: {type(e).__name__}") from e
    return NOTHING


def _get(item: Any, key: str) -> Any:
    return item.get(key) if isinstance(item, Mapping) else getattr(item, key, None)


def is_ignored(item: Any, ignored: Iterable[str]) -> bool:
    ignored = ignored if isinstance(ignored, (set, frozenset)) else frozenset(ignored)
    if not ignored or item is None or isinstance(item, (str, int, float)):
        return False
    if any(memory_id(_get(item, k)) in ignored for k in _ID_KEYS if _get(item, k)):
        return True
    taught_by = memory_id(_get(item, "source_trace"))
    try:
        confirmations = int(_get(item, "corroborations") or 0)
    except (TypeError, ValueError):
        confirmations = 0
    return bool(taught_by) and taught_by in ignored and confirmations <= 1


def keep(items: List[Any], ignored: Iterable[str]) -> List[Any]:
    return [i for i in items if not is_ignored(i, ignored)]
