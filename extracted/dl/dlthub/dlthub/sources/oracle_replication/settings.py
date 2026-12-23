from tenacity import stop_after_attempt, wait_incrementing

DEFAULT_REPLICATION_NAME = "oracle_replication"
"""Replication name of `init_replication` and `replication_resource`: names the resource, its
state and its config section."""

TARGET_BATCH_SIZE = 1000
"""Rows collected before a batch is yielded at the next transaction end, bounds memory."""

CONTENTS_FETCH_SIZE = 5000
"""Rows fetched from V$LOGMNR_CONTENTS per round trip."""

MAX_SELECT_EXPRESSIONS = 1000
"""Oracle limit of expressions in a select list, caps the columns of a replicated table."""

OPEN_TRANSACTION_WARNING_SCNS = 10_000_000
"""SCNs an open transaction may hold the mining start behind the run end before a warning."""

LOGMINER_START_RETRIES = 3
"""Attempts to start LogMiner while a log switch hides a log file (ORA-01291)."""

LOGMINER_START_RETRY_SECONDS = 1.0
"""Seconds to wait after the first failed start, grows linearly with every attempt."""

LOGMINER_START_STOP = stop_after_attempt(LOGMINER_START_RETRIES)
"""When the retries of a LogMiner start that failed with ORA-01291 give up."""

LOGMINER_START_WAIT = wait_incrementing(LOGMINER_START_RETRY_SECONDS, LOGMINER_START_RETRY_SECONDS)
"""Wait before the next LogMiner start after ORA-01291: 1, 2, ... seconds."""

LOG_COVERAGE_RETRIES = 4
"""Attempts to start LogMiner over log files without a hole in the redo of the mined range, the
waits between them (2 + 4 + 6 seconds) give the archiver time to write a log switched out."""

LOG_COVERAGE_RETRY_SECONDS = 2.0
"""Seconds to wait after the first start over a hole, grows linearly with every attempt."""

LOG_COVERAGE_STOP = stop_after_attempt(LOG_COVERAGE_RETRIES)
"""When the restarts of a LogMiner session over a hole in the redo give up."""

LOG_COVERAGE_WAIT = wait_incrementing(LOG_COVERAGE_RETRY_SECONDS, LOG_COVERAGE_RETRY_SECONDS)
"""Wait before the next LogMiner session over a hole in the redo: 2, 4, 6 seconds."""

REDO_FLUSH_WAIT_SECONDS = 3.0
"""Seconds to wait after reading the run end: LGWR writes the redo at least every 3 seconds, so
commits up to the run end are in the redo before it is mined, asynchronous ones included."""
