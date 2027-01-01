"""The platform's limit on a function's lifetime, and the engine's bounds derived from it.

The one fact about a function's lifetime the engine relies on: no invocation of a workspace's
``pipeline`` service runs longer than the duration the platform configures for it
(``PIPELINE_MAX_DURATION_SECONDS`` in backend-next's workspace bundle; a test keeps the two
equal). A pool seat outlives it, so a seat's expiry proves its worker stopped, and no ledger
transaction a worker holds needs to outlive it either. So does the most a coordinator tick
launches (:data:`LAUNCHES_PER_TICK`): a tick is an invocation too, and one that launched every
ready step of a wide run at once was stopped by the limit midway and delivered again minutes
later. The bound on concurrent publications into one warehouse table and how long a worker
waits for one of its seats live here too, and so does how long a read may spend following up
lost coordinators. So do the bounds of an attempt that runs as several legs (see
``docs/pipeline-engine-continuation-spec.md``): how much of an invocation one leg spends, how
many legs an attempt has, how large what one leg hands the next may be, and how long a call may
ask the attempt to wait before its next call.
"""

from __future__ import annotations

# The most bytes the author's continuation takes, JSON-encoded: a cursor or a list of offsets,
# never data. One over it fails its attempt, not retried. Its one definition is the authoring
# API's, where ``continue_with`` refuses a larger one in the call that gives it; the engine
# checks the same bound again on what a leg hands on.
from segmentstream.authoring._continuation import MAX_CONTINUATION_BYTES as MAX_CONTINUATION_BYTES

# The longest delay a row ingestion's call may ask for before its attempt's next call
# (``continue_with(state, after_seconds=...)``): an hour. The attempt's workflow sleeps through it
# and runs no function meanwhile, holding the attempt's pool and publication seats renewed for
# the delay plus a full lease, so an attempt whose workflow dies during a wait holds them for at
# most this bound plus a lease. A longer wait is asked for again by a call that returns no rows
# and continues. Everything else an attempt holds between legs outlives it by far: its staging
# table expires a day after a leg ends. One over it is refused in the call that asks, and the
# engine checks it again on what a leg hands on; its one definition is the authoring API's, as
# the continuation's bound's is.
from segmentstream.authoring._continuation import (
    MAX_CONTINUE_AFTER_SECONDS as MAX_CONTINUE_AFTER_SECONDS,
)

#: The longest a pipeline function invocation runs.
FUNCTION_MAX_DURATION_SECONDS = 800.0
#: How much longer than the longest invocation a bound derived from it lasts.
LEASE_MARGIN_SECONDS = 100.0
#: A seat's lease: once it expires, the worker that took it has provably stopped.
DEFAULT_LEASE_SECONDS = FUNCTION_MAX_DURATION_SECONDS + LEASE_MARGIN_SECONDS
#: How long a worker's ledger transaction may wait for a lock, run one statement, or sit idle
#: while it holds the publication lock through a warehouse commit: past the function limit, so
#: the database never ends it before the function does. Set per transaction (``SET LOCAL``),
#: over the role's short limits for the ontology's requests, which every other transaction keeps.
TRANSACTION_LIMIT_SECONDS = FUNCTION_MAX_DURATION_SECONDS + LEASE_MARGIN_SECONDS
#: The most publications the engine commits into one warehouse table at once: the seats of the
#: table's publication pool, taken around each commit only. BigQuery runs two mutating DML
#: statements per table at a time and queues 20 more, refusing any beyond them ("Too many DML
#: statements outstanding against table ..., limit is 20"), and accepts 25 DML statements per
#: table every 10 seconds. Ten keeps a wide fan-out at half the queue, leaving the rest to other
#: writers and to jobs that outlived the workers that waited on them.
TABLE_PUBLICATION_LIMIT = 10
#: How long into its invocation a worker may still wait for a seat in its table's publication
#: pool: the function limit less a quarter of it, kept for the commit itself. A worker that is
#: still without a seat then fails its attempt, retryably, and frees its own pool seat, rather
#: than being stopped at the limit holding it until its lease expires.
PUBLICATION_WAIT_SECONDS = FUNCTION_MAX_DURATION_SECONDS * 3 / 4
#: How often a worker waiting for a publication seat asks for one again, on average.
PUBLICATION_POLL_SECONDS = 2.0
#: What one launch costs a coordinator tick, conservatively: the claim of the attempt, its
#: workflow's run id and its pool seat in one ledger write under the pool's and the run's locks,
#: then the workflow's dispatch. Measured live at 0.5 to 0.6 seconds one launch after another; a
#: claim queued behind a wide fan-out's appends to the same run waited up to 1.6 seconds.
LAUNCH_SECONDS = 2.0
#: The most attempts one coordinator tick launches, or follows up with a ledger write of their
#: own (a dispatch again, a lost or cancelled attempt recorded): a quarter of the function limit
#: at the conservative cost of a launch, 100, leaving the rest of the invocation to the tick's
#: reads, status requests and woken retries. A tick that stops at the bound with more to do
#: sleeps one second, and the next tick goes on where it stopped; without the bound, a tick
#: launching 450 to 550 steps one by one at the measured rate outlived the limit.
LAUNCHES_PER_TICK = int(FUNCTION_MAX_DURATION_SECONDS / 4 / LAUNCH_SECONDS)
#: How long one read of a run, or of a page of runs, may spend following up the coordinators of
#: its runs that have not ended (status requests, dispatches and the ledger writes they need,
#: all together). Well inside the platform's forwarding timeout of 20 seconds: when it runs out, the
#: read answers with the runs as it read them, and what the follow-up did not finish waits for
#: the next read. Running out of it says nothing about any coordinator.
RECOVERY_BUDGET_SECONDS = 3.0
#: How much of its invocation one leg of an attempt spends before it stops starting calls or
#: waiting: three quarters of the function limit, the share a worker already spends waiting for a
#: publication seat. The quarter kept back pays for the leg's flush, its seat renewals and its
#: return. It is the worker's own clock about its own work, and decides nothing else.
LEG_BUDGET_SECONDS = FUNCTION_MAX_DURATION_SECONDS * 3 / 4
#: The most legs one attempt runs: about a week of waiting on the warehouse at a leg's budget
#: each, and the end of a function that never stops asking for another call. Legs whose calls ask
#: for a delay before the next (:data:`MAX_CONTINUE_AFTER_SECONDS`) last longer, so such a function
#: is ended only after up to about six weeks of waits at the longest delay. An attempt whose last
#: allowed leg still continues fails, and is not retried.
MAX_LEGS = 1_000
#: The most bytes the runner's own state takes, JSON-encoded: an ingestion's scopes, a replayed
#: step's journal. One over it fails its attempt, not retried.
MAX_ENGINE_STATE_BYTES = 1024 * 1024
#: The most characters of the runner's progress phrase a leg adds to its attempt's log tail.
MAX_PROGRESS_CHARS = 200
#: The most lines of output an attempt's log tail keeps, across its legs; its full error, when
#: it failed, follows them.
LOG_TAIL_LINES = 200
#: The longest a run's coordinator sleeps while nothing changes. Its sleep doubles after every
#: quiet tick, from the tick interval up to this, and returns to the tick interval on any news;
#: what it slows is only the backstop for an attempt whose workflow died without reporting.
MAX_QUIET_SLEEP_SECONDS = 300.0
#: The most bytes of JSON one of the service's large answers takes: a run's read, its logs and
#: the lineage (see :mod:`segmentstream.engine.budget`). Vercel is understood to refuse a
#: function response over 4.5 MB that is not streamed, and the platform refuses an answer from the
#: service over 8 MiB; four million bytes stays under both.
READ_BUDGET_BYTES = 4_000_000
#: The most bytes of JSON one line of a log tail takes in an answer; a longer line keeps its
#: start and ends with ``…``. A tail has a bounded number of lines, so this bounds a tail.
MAX_LOG_LINE_BYTES = 8_192
