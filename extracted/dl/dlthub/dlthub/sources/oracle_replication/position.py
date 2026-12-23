from typing import (
    Any,
    Dict,
    Iterable,
    Iterator,
    List,
    Mapping,
    NamedTuple,
    Optional,
    Sequence,
    Set,
    Tuple,
)

from dlt.common import logger

from .exceptions import (
    StalePositionException,
    StartPositionRequiredException,
    TableNotInitializedException,
)
from .settings import DEFAULT_REPLICATION_NAME

LAST_COMMIT_SCN = "last_commit_scn"
"""State key of the highest commit SCN fully yielded."""

LOW_SCN = "low_scn"
"""State key of the SCN where the next run starts mining."""

TABLE_START_SCN = "table_start_scn"
"""State key mapping each table to the SCN of its snapshot."""

TABLE_COMMIT_SCN = "table_commit_scn"
"""State key mapping a table to the commit SCN its changes are loaded up to, above
`last_commit_scn`: a run stopped inside a batch after it yielded the table's rows."""

PENDING_LOW = "pending_low"
"""State key of `[upto, low]`, a candidate `low_scn` read by an earlier run, absent if none."""

INIT_POSITIONS = "init_positions"
"""State key mapping each table to `[start_scn, low_scn]`, recorded by the resources of
`init_replication` when they are extracted and kept, so applying them again changes nothing."""


class ReplicationPosition(NamedTuple):
    """Where replication of `tables` starts: their snapshot SCN and the oldest open change."""

    start_scn: int
    low_scn: int
    tables: List[str]


def _stale_tables(
    position: ReplicationPosition,
    starts: Mapping[str, int],
    last_commit_scn: Optional[int],
) -> List[str]:
    """Tables whose start `position` would change although replication moved past it."""
    if last_commit_scn is None or position.start_scn >= last_commit_scn:
        return []
    return [
        table
        for table in position.tables
        if table not in starts or position.start_scn > starts[table]
    ]


def record_position(state: Dict[str, Any], position: ReplicationPosition) -> None:
    """Records `position` for its tables in the replication state, replacing older ones.

    A position that replication would reject as stale raises `StalePositionException`, so the
    snapshot that records it fails before its rows replace the loaded ones.
    """
    stale = _stale_tables(position, state.get(TABLE_START_SCN, {}), state.get(LAST_COMMIT_SCN))
    if stale:
        raise StalePositionException(stale, position.start_scn, state[LAST_COMMIT_SCN])
    recorded: Dict[str, List[int]] = state.setdefault(INIT_POSITIONS, {})
    for table in position.tables:
        recorded[table] = [position.start_scn, position.low_scn]


def _replication_states(
    pipeline_state: Optional[Mapping[str, Any]], replication_name: str
) -> Iterator[Mapping[str, Any]]:
    """The states of the resource `replication_name` in every source of `pipeline_state`."""
    sources: Mapping[str, Any] = (pipeline_state or {}).get("sources") or {}
    for source in sources.values():
        resource = source.get("resources", {}).get(replication_name)
        if resource is not None:
            yield resource


def recorded_positions(
    pipeline_states: Iterable[Optional[Mapping[str, Any]]], replication_name: str
) -> List[ReplicationPosition]:
    """Returns the positions recorded for `replication_name` in the pipeline states.

    Every source of every state is read, so a snapshot loaded under another schema or in another
    pipeline counts. The newest start of each table wins; tables with the same start and low SCN
    share a position and positions come in start order.
    """
    latest: Dict[str, Tuple[int, int]] = {}
    for pipeline_state in pipeline_states:
        for resource in _replication_states(pipeline_state, replication_name):
            for table, (start_scn, low_scn) in resource.get(INIT_POSITIONS, {}).items():
                if table not in latest or int(start_scn) > latest[table][0]:
                    latest[table] = (int(start_scn), int(low_scn))
    grouped: Dict[Tuple[int, int], List[str]] = {}
    for table, scns in latest.items():
        grouped.setdefault(scns, []).append(table)
    return [
        ReplicationPosition(start_scn, low_scn, sorted(tables))
        for (start_scn, low_scn), tables in sorted(grouped.items())
    ]


def initialized_tables(
    pipeline_state: Optional[Mapping[str, Any]],
    replication_name: str,
    snapshot_state: Optional[Mapping[str, Any]] = None,
) -> Set[str]:
    """Returns the tables with a recorded position that replication accepts.

    Positions are read from `pipeline_state` and `snapshot_state`, the replication state from
    `pipeline_state` only. A position that would change the start of a table although it is
    older than the last replicated commit, e.g. of a table left out of `table_names` for a run,
    would raise `StalePositionException`, so its table counts as not initialized.
    """
    last_commit_scn: Optional[int] = None
    starts: Dict[str, int] = {}
    for resource in _replication_states(pipeline_state, replication_name):
        if LAST_COMMIT_SCN in resource:
            last_commit_scn = max(last_commit_scn or 0, resource[LAST_COMMIT_SCN])
            starts.update(resource.get(TABLE_START_SCN, {}))
    return {
        table
        for position in recorded_positions([pipeline_state, snapshot_state], replication_name)
        for table in position.tables
        if table not in _stale_tables(position, starts, last_commit_scn)
    }


def apply_start_position(
    state: Dict[str, Any],
    position: Optional[ReplicationPosition],
    table_names: Sequence[str],
    replication_name: str = DEFAULT_REPLICATION_NAME,
) -> None:
    """Seeds or updates the resource state from a start position.

    Only tables in `table_names` are considered. A position adds tables, or replaces the start
    of known tables when it is newer (a new snapshot). Positions of known tables that are not
    newer change nothing. A position that would change a table raises `StalePositionException`
    when its start is older than the last replicated commit.
    A moved start of a known table is logged as a warning. A position that becomes the start of
    every table sets `low_scn` to its own, which recovers from a redo gap.
    """
    _apply_position(state, position, table_names, replication_name)
    _check_tables(state, table_names)


def apply_start_positions(
    state: Dict[str, Any],
    positions: Sequence[ReplicationPosition],
    table_names: Sequence[str],
    replication_name: str,
) -> None:
    """Applies the recorded `positions` in start order, as `apply_start_position` does each.

    Positions without a table in `table_names` are skipped; a first run without any raises
    `StartPositionRequiredException`. Recorded positions stay in the state and are applied on
    every run, which changes nothing for positions applied before.
    """
    relevant = [p for p in positions if any(table in table_names for table in p.tables)]
    if LAST_COMMIT_SCN not in state and not relevant:
        raise StartPositionRequiredException(replication_name)
    for position in relevant:
        _apply_position(state, position, table_names, replication_name)
    _check_tables(state, table_names)


def _apply_position(
    state: Dict[str, Any],
    position: Optional[ReplicationPosition],
    table_names: Sequence[str],
    replication_name: str,
) -> None:
    tables = [table for table in position.tables if table in table_names] if position else []
    if LAST_COMMIT_SCN not in state:
        if position is None:
            raise StartPositionRequiredException(replication_name)
        state[LAST_COMMIT_SCN] = position.start_scn
        state[LOW_SCN] = position.low_scn
        state[TABLE_START_SCN] = {table: position.start_scn for table in tables}
    elif position is not None:
        starts: Dict[str, int] = state[TABLE_START_SCN]
        changing = [
            table for table in tables if table not in starts or position.start_scn > starts[table]
        ]
        if changing and position.start_scn < state[LAST_COMMIT_SCN]:
            raise StalePositionException(changing, position.start_scn, state[LAST_COMMIT_SCN])
        for table in changing:
            # a new snapshot replaces what replication loaded of the table
            state.get(TABLE_COMMIT_SCN, {}).pop(table, None)
            if table in starts:
                logger.warning(
                    f"Start of {table} moves from SCN {starts[table]} to {position.start_scn}:"
                    f" changes of {table} up to SCN {position.start_scn} are expected in its"
                    " new snapshot."
                )
            starts[table] = position.start_scn
        if changing and all(starts.get(table) == position.start_scn for table in table_names):
            # every table starts again from this snapshot, so mining starts at its low SCN, also
            # when that is later than a low_scn whose redo is gone (recovery from RedoGapException)
            state[LOW_SCN] = position.low_scn
            state.pop(PENDING_LOW, None)
        elif changing:
            state[LOW_SCN] = min(state[LOW_SCN], position.low_scn)
            if PENDING_LOW in state:
                # conservative: a pending candidate never raises low_scn above the position's
                pending_upto, pending_low = state[PENDING_LOW]
                state[PENDING_LOW] = [pending_upto, min(pending_low, position.low_scn)]


def _check_tables(state: Dict[str, Any], table_names: Sequence[str]) -> None:
    """Raises for tables without a start, drops the starts of tables no longer replicated."""
    starts: Dict[str, int] = state[TABLE_START_SCN]
    missing = [table for table in table_names if table not in starts]
    if missing:
        raise TableNotInitializedException(missing)
    for table in [table for table in starts if table not in table_names]:
        del starts[table]
    loaded: Dict[str, int] = state.get(TABLE_COMMIT_SCN, {})
    for table in [table for table in loaded if table not in table_names]:
        del loaded[table]


def loaded_scns(state: Mapping[str, Any]) -> Dict[str, int]:
    """Per table the commit SCN up to which its changes are in the destination."""
    loaded: Mapping[str, int] = state.get(TABLE_COMMIT_SCN, {})
    return {
        table: max(start, loaded.get(table, start))
        for table, start in state[TABLE_START_SCN].items()
    }


def catch_up_scn(state: Mapping[str, Any]) -> Optional[int]:
    """The highest commit SCN a table is loaded up to above `last_commit_scn`, None if none."""
    loaded: Mapping[str, int] = state.get(TABLE_COMMIT_SCN, {})
    return max(loaded.values()) if loaded else None


def record_table_commit(state: Dict[str, Any], table: str, commit_scn: int) -> None:
    """Records that the changes of `table` up to `commit_scn` are loaded."""
    loaded: Dict[str, int] = state.setdefault(TABLE_COMMIT_SCN, {})
    loaded[table] = max(loaded.get(table, 0), commit_scn)


def record_commit(state: Dict[str, Any], commit_scn: int) -> None:
    """Records that the changes of every table up to `commit_scn` are loaded."""
    state[LAST_COMMIT_SCN] = max(state[LAST_COMMIT_SCN], commit_scn)
    loaded: Dict[str, int] = state.get(TABLE_COMMIT_SCN, {})
    for table in [t for t, scn in loaded.items() if scn <= state[LAST_COMMIT_SCN]]:
        del loaded[table]
    if TABLE_COMMIT_SCN in state and not loaded:
        del state[TABLE_COMMIT_SCN]


def advance_low_scn(state: Dict[str, Any]) -> None:
    """Moves `low_scn` to a pending candidate once every commit up to its `upto` is loaded.

    The candidate `[upto, low]` comes from `read_start_scns`: a transaction that commits after
    `upto` started at or after `low`. Once `last_commit_scn` reaches `upto`, every change still
    to load commits after it, so mining can start at `low`. `low_scn` never moves back.
    """
    if PENDING_LOW not in state:
        return
    pending_upto, pending_low = state[PENDING_LOW]
    if state[LAST_COMMIT_SCN] >= pending_upto:
        state[LOW_SCN] = max(state[LOW_SCN], pending_low)
        del state[PENDING_LOW]


def propose_low_scn(state: Dict[str, Any], upto: int, next_low_scn: int) -> None:
    """Keeps `[upto, next_low_scn]` as the candidate `low_scn` unless one is pending.

    A run cut by `add_limit` never mines its whole range; the candidate lets `low_scn` advance
    in a later run anyway.
    """
    if PENDING_LOW not in state:
        state[PENDING_LOW] = [upto, next_low_scn]


def complete_range(state: Dict[str, Any], next_low_scn: int) -> None:
    """A run that mined its whole range starts the next run at `next_low_scn`."""
    state[LOW_SCN] = next_low_scn
    state.pop(PENDING_LOW, None)
