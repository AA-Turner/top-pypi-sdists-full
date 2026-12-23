import sys
from contextlib import contextmanager
from typing import (
    Any,
    Callable,
    Dict,
    Generator,
    Iterator,
    List,
    Mapping,
    NamedTuple,
    Optional,
    Sequence,
    Tuple,
    Union,
)

import oracledb
from dlt.common import logger
from tenacity import RetryCallState, Retrying, retry_if_exception, retry_if_exception_type

from .exceptions import IncompleteRedoException, RedoGapException
from .miner import ChangeRecord, build_contents_query, merge_continuations, row_to_record
from .settings import (
    CONTENTS_FETCH_SIZE,
    LOG_COVERAGE_RETRIES,
    LOG_COVERAGE_STOP,
    LOG_COVERAGE_WAIT,
    LOGMINER_START_RETRIES,
    LOGMINER_START_STOP,
    LOGMINER_START_WAIT,
)

_OLDEST_REDO_SQL = """
SELECT TO_CHAR(MIN(first_change#)) FROM (
    SELECT first_change# FROM v$archived_log WHERE deleted = 'NO' AND name IS NOT NULL
    UNION ALL
    -- a group added and never used has FIRST_CHANGE# 0
    SELECT first_change# FROM v$log WHERE status <> 'UNUSED'
)"""

# archived logs of one destination and online logs not archived yet, one member per group
_LOG_FILES_SQL = """
SELECT name, thread#, sequence# FROM (
    SELECT name, thread#, sequence#, first_change# FROM v$archived_log
    WHERE deleted = 'NO' AND name IS NOT NULL
      AND first_change# <= :upto AND next_change# > :low_scn
      AND dest_id = (
          SELECT MIN(dest_id) FROM v$archived_log WHERE deleted = 'NO' AND name IS NOT NULL
      )
    UNION ALL
    SELECT MIN(f.member), l.thread#, l.sequence#, l.first_change#
    FROM v$log l JOIN v$logfile f ON f.group# = l.group#
    WHERE l.first_change# <= :upto AND (l.archived = 'NO' OR l.status = 'CURRENT')
    GROUP BY l.group#, l.thread#, l.sequence#, l.first_change#
)
ORDER BY first_change#"""

# the logs of the started session, a log left out of ADD_LOGFILE is a row with STATUS 4
_MINED_LOGS_SQL = """
SELECT thread_id, thread_sqn, TO_CHAR(low_scn), TO_CHAR(next_scn), status, info
FROM v$logmnr_logs
ORDER BY thread_id, thread_sqn"""
_MISSING_LOG_STATUS = 4
# NEXT_SCN of the current online log, which is still written
_UNBOUNDED_SCN = 18446744073709551615

_START_LOGMNR = (
    "BEGIN DBMS_LOGMNR.START_LOGMNR(STARTSCN => :low_scn, ENDSCN => :upto, OPTIONS =>"
    " DBMS_LOGMNR.DICT_FROM_ONLINE_CATALOG + DBMS_LOGMNR.COMMITTED_DATA_ONLY); END;"
)
_NEW_LOG_FILE = 1
_ADD_LOG_FILE = 3
_NO_LOGMNR_SESSION = 1307
_MISSING_LOG_FILE = 1291

LogFiles = Union[Sequence[str], Callable[[], Sequence[str]]]


class MinedLog(NamedTuple):
    """A redo log of a started LogMiner session, from V$LOGMNR_LOGS."""

    thread: int
    sequence: int
    low_scn: int
    next_scn: int
    missing: bool


def oldest_redo_scn(connection: oracledb.Connection) -> Optional[int]:
    with connection.cursor() as cursor:
        cursor.execute(_OLDEST_REDO_SQL)
        oldest = cursor.fetchone()[0]
    return int(oldest) if oldest is not None else None


def check_redo_available(connection: oracledb.Connection, low_scn: int) -> None:
    """Raises when the redo from `low_scn` on is no longer available."""
    oldest = oldest_redo_scn(connection)
    if oldest is None or oldest > low_scn:
        raise RedoGapException(low_scn, oldest)


def _has_sequence_gap(sequences: Sequence[Tuple[int, int]]) -> bool:
    """Tells if the (thread, sequence) pairs skip a sequence of a thread."""
    by_thread: Dict[int, List[int]] = {}
    for thread, sequence in sequences:
        by_thread.setdefault(thread, []).append(sequence)
    return any(
        len(set(numbers)) != max(numbers) - min(numbers) + 1 for numbers in by_thread.values()
    )


def log_files(connection: oracledb.Connection, low_scn: int, upto: int) -> List[str]:
    """Lists the redo log files with changes between `low_scn` and `upto`, for ADD_LOGFILE.

    Lists again once when a sequence is missing: the V$ views are not read-consistent, so a log
    switched out during the query can be in neither the archived nor the online logs.
    """
    with connection.cursor() as cursor:
        cursor.execute(_LOG_FILES_SQL, low_scn=low_scn, upto=upto)
        rows = cursor.fetchall()
        if _has_sequence_gap([(int(row[1]), int(row[2])) for row in rows]):
            # the session start checks the files again, a lasting gap raises there
            cursor.execute(_LOG_FILES_SQL, low_scn=low_scn, upto=upto)
            rows = cursor.fetchall()
    return [row[0] for row in rows]


def read_mined_logs(connection: oracledb.Connection) -> List[MinedLog]:
    """Reads the logs of the started LogMiner session.

    A NULL NEXT_SCN is unbounded, like that of the current online log. A NULL LOW_SCN counts
    as a missing log: the log does not prove where its redo starts.
    """
    with connection.cursor() as cursor:
        cursor.execute(_MINED_LOGS_SQL)
        rows = cursor.fetchall()
    return [
        MinedLog(
            int(thread),
            int(sequence),
            int(low) if low is not None else 0,
            int(next_scn) if next_scn is not None else _UNBOUNDED_SCN,
            status == _MISSING_LOG_STATUS or info == "MISSING_LOGFILE" or low is None,
        )
        for thread, sequence, low, next_scn, status, info in rows
    ]


def coverage_gaps(logs: Sequence[MinedLog], low_scn: int, upto: int) -> List[str]:
    """Describes the holes in the redo between `low_scn` and `upto` that `logs` leave.

    Per thread the sequences must be contiguous and each log must start where the one before
    ends. Together the threads must start at or before `low_scn` and end after `upto`; a thread
    alone may start later or end earlier, e.g. an instance of a cluster that was down.
    """
    gaps: List[str] = []
    if not logs:
        return [f"SCN `{low_scn}` to `{upto}`"]
    first_low = min(log.low_scn for log in logs)
    if first_low > low_scn:
        gaps.append(f"SCN `{low_scn}` to `{first_low}`")
    by_thread: Dict[int, List[MinedLog]] = {}
    for log in logs:
        by_thread.setdefault(log.thread, []).append(log)
    for thread, thread_logs in sorted(by_thread.items()):
        thread_logs.sort(key=lambda log: log.sequence)
        previous: Optional[MinedLog] = None
        for log in thread_logs:
            if log.missing:
                gaps.append(
                    f"thread `{thread}` sequence `{log.sequence}`"
                    f" (SCN `{log.low_scn}` to `{log.next_scn}`)"
                )
            if previous is not None:
                if log.sequence > previous.sequence + 1:
                    first, last = previous.sequence + 1, log.sequence - 1
                    numbers = (
                        f"sequence `{first}`"
                        if first == last
                        else (f"sequences `{first}` to `{last}`")
                    )
                    gaps.append(
                        f"thread `{thread}` {numbers}"
                        f" (SCN `{previous.next_scn}` to `{log.low_scn}`)"
                    )
                elif log.low_scn != previous.next_scn:
                    gaps.append(f"thread `{thread}` SCN `{previous.next_scn}` to `{log.low_scn}`")
            previous = log
    # the current online log has the largest NEXT_SCN, an archived log covers SCNs below it
    last_next = max(log.next_scn for log in logs)
    if last_next <= upto:
        gaps.append(f"SCN `{last_next}` to `{upto}`")
    return gaps


def _end_session(connection: oracledb.Connection, propagating: bool) -> None:
    """Ends a LogMiner session, a missing session is fine."""
    try:
        with connection.cursor() as cursor:
            cursor.callproc("DBMS_LOGMNR.END_LOGMNR")
    except oracledb.DatabaseError as ex:
        if ex.args[0].code != _NO_LOGMNR_SESSION:
            if not propagating:
                raise
            # do not mask the error that is already propagating
            logger.warning(f"Could not end the LogMiner session: {ex}")


def _start_session(
    connection: oracledb.Connection, low_scn: int, upto: int, files: Optional[LogFiles]
) -> None:
    """Starts LogMiner and checks that its logs cover the range without a hole.

    START_LOGMNR accepts a list of files with a hole in the middle and mines around it, and a
    pluggable database that finds its logs itself may skip a log switched out a moment ago.
    Over a hole the session ends and starts again, a callable `files` lists the files again.
    Raises `IncompleteRedoException` when the hole stays.
    """

    def restart(retry_state: RetryCallState) -> None:
        error = retry_state.outcome.exception() if retry_state.outcome else None
        gaps = error.gaps if isinstance(error, IncompleteRedoException) else []
        logger.warning(
            f"The redo LogMiner mines from SCN {low_scn} to {upto} misses {', '.join(gaps)}"
            f" (attempt {retry_state.attempt_number} of {LOG_COVERAGE_RETRIES}), probably a log"
            " switch, retrying"
        )
        _end_session(connection, propagating=False)

    for attempt in Retrying(
        stop=LOG_COVERAGE_STOP,
        wait=LOG_COVERAGE_WAIT,
        retry=retry_if_exception_type(IncompleteRedoException),
        before_sleep=restart,
        reraise=True,
    ):
        with attempt:
            _start_logminer(connection, low_scn, upto, files)
            gaps = coverage_gaps(read_mined_logs(connection), low_scn, upto)
            if gaps:
                raise IncompleteRedoException(low_scn, upto, gaps)


def _is_missing_log_file(error: BaseException) -> bool:
    return isinstance(error, oracledb.DatabaseError) and error.args[0].code == _MISSING_LOG_FILE


def _start_logminer(
    connection: oracledb.Connection, low_scn: int, upto: int, files: Optional[LogFiles]
) -> None:
    """Adds the log files and starts LogMiner, retries ORA-01291 (a log file is missing).

    A callable `files` lists the log files again for every attempt, the list taken before a
    switch may be stale. The last ORA-01291 propagates.
    """

    def restart(retry_state: RetryCallState) -> None:
        error = retry_state.outcome.exception() if retry_state.outcome else None
        logger.warning(
            f"LogMiner reported a missing log file (ORA-01291, attempt"
            f" {retry_state.attempt_number} of {LOGMINER_START_RETRIES}), retrying; common causes"
            f" are a log switch during the start and a log file not added to the session: {error}"
        )
        _end_session(connection, propagating=True)

    for attempt in Retrying(
        stop=LOGMINER_START_STOP,
        wait=LOGMINER_START_WAIT,
        retry=retry_if_exception(_is_missing_log_file),
        before_sleep=restart,
        reraise=True,
    ):
        with attempt:
            names = files() if callable(files) else files
            with connection.cursor() as cursor:
                for index, name in enumerate(names or ()):
                    option = _NEW_LOG_FILE if index == 0 else _ADD_LOG_FILE
                    cursor.callproc("DBMS_LOGMNR.ADD_LOGFILE", [name, option])
                cursor.execute(_START_LOGMNR, low_scn=low_scn, upto=upto)


@contextmanager
def logminer_session(
    connection: oracledb.Connection,
    low_scn: int,
    upto: int,
    files: Optional[LogFiles] = None,
) -> Iterator[None]:
    """Starts LogMiner over committed changes between `low_scn` and `upto`.

    A pluggable database of Oracle 21c and later finds its redo itself; CDB$ROOT and a non-CDB
    mine the given `files`, or the files a given callable lists.
    """
    try:
        _start_session(connection, low_scn, upto, files)
        yield
    finally:
        # read before the call, which replaces sys.exc_info() while it handles an error
        propagating = sys.exc_info()[0] is not None
        # a failed start can leave a session or registered files, so always end it
        _end_session(connection, propagating)


def mine_records(
    connection: oracledb.Connection,
    schema: str,
    columns: Mapping[str, Sequence[str]],
    keys: Mapping[str, Sequence[str]],
    low_scn: int,
    upto: int,
    con_name: Optional[str] = None,
    server_time_zone: Optional[str] = None,
    files: Optional[LogFiles] = None,
    fetch_size: int = CONTENTS_FETCH_SIZE,
    last_commit_scn: Optional[int] = None,
) -> Generator[ChangeRecord, None, None]:
    """Yields the changes of `columns` committed between `low_scn` and `upto`.

    With `last_commit_scn` only changes committed after it.
    """
    sql, binds = build_contents_query(
        schema, columns, keys, con_name, server_time_zone, last_commit_scn
    )
    with logminer_session(connection, low_scn, upto, files):
        with connection.cursor() as cursor:
            cursor.arraysize = fetch_size
            cursor.execute(sql, binds)
            names = [description[0] for description in cursor.description]
            rows: Iterator[Dict[str, Any]] = (dict(zip(names, values)) for values in cursor)
            for row in merge_continuations(rows):
                yield row_to_record(row, columns, keys)


def oldest_open_transaction(connection: oracledb.Connection) -> Optional[Tuple[str, int, str]]:
    """Returns XID, start SCN and start time of the oldest open transaction."""
    with connection.cursor() as cursor:
        cursor.execute(
            "SELECT RAWTOHEX(xid), TO_CHAR(start_scn),"
            " TO_CHAR(start_date, 'YYYY-MM-DD HH24:MI:SS') FROM v$transaction"
            " ORDER BY start_scn FETCH FIRST 1 ROWS ONLY"
        )
        row = cursor.fetchone()
    return (row[0], int(row[1]), row[2]) if row else None
