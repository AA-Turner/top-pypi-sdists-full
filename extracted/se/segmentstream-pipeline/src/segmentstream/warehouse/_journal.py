"""The numbered warehouse jobs of one step's attempt, so that a later leg finds them again.

A step that returns a table is replayed in every leg of its attempt: its function is called
again from the top (see ``docs/pipeline-engine-continuation-spec.md``). A :class:`Journal` makes
that replay cheap and safe. Every BigQuery job the step makes (the function's scratch tables,
queries and releases, the write's staging table and commits) is a *call*, numbered in the order
the step makes it, submitted under an id derived from the journal's key and that number, and
recorded with a fingerprint of its SQL and, once it has finished, its result: a table's name
and schema, a scalar, or nothing. The metadata reads that decide which job a write submits next
(whether its target exists) are calls too, so a replay takes the branch the first leg took.

A later leg matches each call to the journal by its number. A finished call answers from the
journal without a request to BigQuery; a query's larger result is read again from its finished
job, which BigQuery keeps for 24 hours. The call that was running is looked up by its id and
waited on; a call past the journal's end is new. A call whose fingerprint differs from the
journal's at its number raises :class:`JournalMismatch`, and so does every call after it.

A failed request is not a failed job. A call is recorded failed, and a commit's job reported
ended to its publication, only once BigQuery says the job is done (it finished or failed) or
refused its submission with no job under the id, as :mod:`._publication` reasons. A wait whose
request failed while the job ran is reconciled under the same id: the job is looked up and
waited on again, within the leg's budget. A transient failure to learn the job's state (a 503,
a timed-out request, credentials SegmentStream briefly would not issue) is not the job's end
either: the job is asked about again under its id, paced, until the leg's budget is spent, and
then the leg ends as it does for a job still running, so the next leg asks again; a submission
whose answer was lost so is reconciled the same way, and submitted again under its id when
BigQuery has no job under it. Only a failure that does not pass leaves the job's end unknown:
the call raises :class:`JobEndUnknown`, which fails the attempt retryably, its entry stays
running, nothing hears the job ended, and every journaled call after it raises the same. A read
of metadata that failed answers nothing and is not recorded.

With a :class:`LegBudget`, a wait on a job lasts until the job ends or the budget is spent, then
raises :class:`LegEnded`. The job runs on, and the next leg adopts it. Nothing on the way out
drops, releases or cancels anything, and every journaled call after that raises
:class:`LegEnded` again without submitting, so the caller learns the leg ended from
:attr:`Journal.leg_ended` even when the function swallowed the signal. No request of a wait or
a lookup is given time past the budget, or sent once it is spent: they go without the client's
own retry, under the budget as the deadline of each request, which the client's transport
holds them to when they are sent (:func:`segmentstream.warehouse._leg.bound_requests`). A
submission keeps to the budget the same way, or, sent in its last
:data:`_SUBMIT_SECONDS` or after it, to that long from when it is sent: it is always sent. A
transient failure to read the result of a job that is done is the read's, not the call's: the
result is read again, paced, within the budget. Without a budget, a wait
lasts as long as its job, and a transient failure to learn its state is asked about again only
for :data:`segmentstream._deadline.DEFAULT_SECONDS`.

The caller (the engine) builds one journal per leg from the attempt's key and the state the
previous leg left, binds it to the warehouse resource around the step's function call and write
(:func:`bind`), carries :attr:`Journal.state` (a plain JSON value) to the next leg, and once the
step finishes has the resource drop the tables the calls left.
"""

from __future__ import annotations

import base64
import hashlib
import json
import re
import threading
from collections.abc import Callable, Iterator, Sequence
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from typing import Any, NoReturn, TypeVar

import ibis
import ibis.expr.types as ir

from segmentstream import _deadline
from segmentstream.warehouse._errors import (
    TransientWarehouseError,
    WarehouseMaterializationError,
    decided_transient,
    is_transient,
    materialization_error,
)
from segmentstream.warehouse._leg import LegBudget, LegEnded
from segmentstream.warehouse._publication import LocatedJobs, awaiting, start_job

T = TypeVar("T")

#: The version of the state's encoding; a state of another version is refused.
STATE_VERSION = 1

#: The kinds of call, as the state records them.
SCRATCH = "s"
RELEASE = "r"
QUERY = "q"
STAGING = "t"
COMMIT = "c"
PROBE = "p"
KINDS = {
    SCRATCH: "scratch table",
    RELEASE: "scratch release",
    QUERY: "query",
    STAGING: "staging table",
    COMMIT: "commit",
    PROBE: "table lookup",
}

#: A call's status in its entry, ``[kind, fingerprint, status, value, (target)]``.
_RUNNING, _DONE, _FAILED = 0, 1, 2
#: How much of a failed call's message the journal keeps, to raise it again on replay.
_MESSAGE_LIMIT = 1_000
#: The most the journal keeps of a warehouse error's message, which a function reads when it
#: catches the error, so it is kept whole or not at all: a longer one cannot be raised again
#: as it was, and fails the attempt (see :func:`replayable`).
_VISIBLE_MESSAGE_LIMIT = 64_000

#: A job's id and the location it runs in.
JobRef = tuple[str, str]

#: The longest one slice of the client's own polling of a running job lasts. Its requests go
#: without the client's retry, each given what is left of the budget when it is sent. BigQuery
#: holds a poll for ten seconds at most, so a slice spans a few of them.
_POLL_SECONDS = 30.0


class JournalMismatch(WarehouseMaterializationError):
    """A replayed step asked for another warehouse call than its journal holds at that number.

    The function did not make the same warehouse calls in the same order when it was called
    again (a query built from the clock or from a random value, say). The attempt fails and is
    not retried: a retry would call the same function.
    """

    transient = False


class ReplayRefused(WarehouseMaterializationError):
    """A replayed step asked for something no replay may ask for again: a call outside the
    warehouse whose effect a later leg cannot answer from the journal, such as an evaluation,
    which is billed each time it is sent.

    The attempt fails and is not retried: a retry would call the same function, which would
    ask again once its warehouse job outlasted a leg.
    """

    transient = False


class JournalResultUnavailable(TransientWarehouseError):
    """A finished call's result that a later leg could not read again: BigQuery no longer holds
    it (it keeps a query's for 24 hours), or the request for it failed.

    The attempt fails retryably, even when the function catches this; its retry computes the
    result again.
    """


class JobEndUnknown(TransientWarehouseError):
    """A journaled call's job whose end BigQuery could not be asked: it may still be running.

    The request that submitted, polled or looked up the job failed for a reason that does not
    pass (a transient failure is asked about again until the leg's budget is spent, and then
    ends the leg), so nothing records the job failed or reports it ended, and a commit's
    publication seat waits for its lease. The attempt fails retryably, and its retry waits for
    the job as for any older attempt's.
    """


class JournalRefused(WarehouseMaterializationError):
    """A journaled call refused: it came from a thread other than the step's own, or after the
    step's journal finished. The code would do the same again, so it is not retried."""

    transient = False


@dataclass(frozen=True)
class RunningJob:
    """The job a leg left running: its call's number and kind, its id and its location."""

    number: int
    kind: str
    job_id: str
    location: str
    connection_key: str | None = None


class Journal:
    """The warehouse calls of one step's attempt, numbered across its legs.

    ``key`` names the attempt (its caller derives it from run, step and attempt), and only its
    digest enters job ids and table names. ``state`` is what :attr:`state` returned at the end
    of the previous leg, or ``None`` in the first. ``budget`` bounds every wait of this leg; with
    none, a wait lasts as long as its job. A journal is built for one leg and used from the one
    thread it is bound on.
    """

    def __init__(self, key: str, state: object = None, budget: LegBudget | None = None) -> None:
        self._digest = hashlib.sha256(key.encode()).hexdigest()[:32]
        self._budget = budget
        self._location: str | None = None
        self._schemas: list[list[list[str]]] = []
        self._schema_keys: dict[str, int] = {}
        self._parsed: dict[int, Any] = {}
        self._calls: list[list[Any]] = []
        self._next = 0
        self._leg_ended = False
        self._mismatch: str | None = None
        #: Why a call's job has an unknown end, once one has: the journal takes no more calls.
        self._unknown: str | None = None
        self._gone: str | None = None
        #: A failure no later leg could raise again as it was (see :meth:`unreplayable`).
        self._unreplayable: WarehouseMaterializationError | None = None
        self._finished = False
        #: Whether an earlier leg carried this journal: the step's function, called under it,
        #: is being called again in the same attempt.
        self._replaying = state is not None
        if state is not None:
            self._load(state)

    # ---- what the caller reads -------------------------------------------------------------

    @property
    def budget(self) -> LegBudget | None:
        return self._budget

    @property
    def replaying(self) -> bool:
        """Whether this leg replays the step: an earlier leg of the attempt carried the journal,
        so the function called under it was called before in this attempt."""
        return self._replaying

    @property
    def leg_ended(self) -> bool:
        """Whether the budget ended this leg while a job ran: the step resumes in the next leg,
        whatever the function did with the :class:`LegEnded` it was raised."""
        return self._leg_ended

    @property
    def failure(self) -> WarehouseMaterializationError | None:
        """What this leg met that fails the attempt even if the function swallowed it: a
        mismatch or a refused replay, not retried, or a job whose end is unknown or whose result
        BigQuery no longer holds, retried.

        One that is not retried outranks one that is: no retry of the step could succeed, and
        a retry would do again what a refused replay refused (an evaluation, billed). The one
        retried it outranks stays visible as its context (see :func:`describe_error`)."""
        final, retried = self._final(), self._retried()
        if final is None:
            return retried
        if retried is not None and final.__cause__ is None and final.__context__ is None:
            final.__context__ = retried
        return final

    def _final(self) -> WarehouseMaterializationError | None:
        """The held failure that is not retried, if any: a mismatch, or one only a replaying
        leg met (a refused replay) that does not pass."""
        if self._mismatch is not None:
            return JournalMismatch(self._mismatch)
        if self._unreplayable is not None and not self._unreplayable.transient:
            return self._unreplayable
        return None

    def _retried(self) -> WarehouseMaterializationError | None:
        """The held failure that is retried, if any: a job whose end is unknown, a result
        BigQuery no longer holds, or a held failure that passes."""
        if self._unknown is not None:
            return JobEndUnknown(self._unknown)
        if self._gone is not None:
            return JournalResultUnavailable(self._gone)
        if self._unreplayable is not None and self._unreplayable.transient:
            return self._unreplayable
        return None

    @property
    def state(self) -> dict[str, Any]:
        """What the next leg starts from: a plain JSON value.

        Each distinct schema is kept once; a call takes about a hundred bytes, so an ``iterate``
        at its 1,000-iteration bound stays well under a megabyte.
        """
        return {
            "v": STATE_VERSION,
            "key": self._digest,
            "location": self._location,
            "schemas": [[list(field) for field in fields] for fields in self._schemas],
            "calls": [list(entry) for entry in self._calls],
        }

    @property
    def size(self) -> int:
        """The state's size in bytes, encoded as compact JSON."""
        return len(json.dumps(self.state, separators=(",", ":")).encode())

    @property
    def running(self) -> RunningJob | None:
        """The job of the call that was running when the leg ended, if one was."""
        if not self._calls or self._calls[-1][2] != _RUNNING or self._calls[-1][0] == PROBE:
            return None
        number = len(self._calls) - 1
        job_id, location = self._job_ref(number, self._calls[number])
        entry = self._calls[number]
        connection = entry[4][2] if entry[0] == COMMIT and len(entry[4]) == 3 else None
        return RunningJob(number, entry[0], job_id, location, connection)

    # ---- names ------------------------------------------------------------------------------

    @property
    def position(self) -> int:
        """The number the step's next call takes."""
        return self._next

    def job_id(self, number: int) -> str:
        """The id of call ``number``'s job: letters, digits and underscores, the same in every
        leg, unique to the attempt."""
        return f"segmentstream_journal_{self._digest}_c{number}"

    def table_suffix(self, number: int) -> str:
        """What ends the name of the table call ``number`` creates, unique to the attempt."""
        return f"{self._digest}_c{number}"

    # ---- the calls --------------------------------------------------------------------------

    def ensure_open(self) -> None:
        """Raises what any journaled call would now: the held failure (:attr:`failure`: one
        not retried before one retried), the leg's end, the step's finish."""
        held = self.failure
        if held is not None:
            raise held
        if self._leg_ended:
            raise LegEnded("The leg has ended; the step resumes in the next one.")
        if self._finished:
            raise JournalRefused("The step's warehouse journal is finished.")

    def broker_commit(
        self,
        connection_key: str,
        text: str,
        jobs: LocatedJobs,
        run: Callable[[str], dict[str, Any]],
    ) -> dict[str, Any]:
        """Register before sending. Keep only the job reference and connection for cleanup,
        never the SQL, parameters or credentials. The broker independently derives the id."""
        number, entry, fingerprint = self._open(COMMIT, text)
        job_id = jobs.next_id()
        ref = [job_id, jobs.location, connection_key]
        if entry is None:
            self._begin(number, COMMIT, fingerprint, ref)
        elif entry[4] != ref:
            raise self._mismatched(number, COMMIT, COMMIT, "its broker or job changed")
        elif entry[2] == _DONE:
            jobs.ended(job_id)
            return dict(entry[3])
        try:
            result = run(job_id)
        except Exception as error:
            # A lost response can hide an accepted write. The runner cancels this id,
            # releasing its publication only after the broker confirms it has stopped.
            raise self._unknown_end(number, COMMIT, job_id) from error
        self._done(number, result)
        jobs.ended(job_id)
        return result

    def pause_for_broker(self) -> NoReturn:
        """Resume an in-flight brokered write by its stable step id in the next leg."""
        self.ensure_open()
        self._leg_ended = True
        raise LegEnded("The next leg will resume the brokered query.")

    def call_job(
        self,
        client: Any,
        kind: str,
        text: str,
        *,
        statement: Callable[[], str],
        location: Callable[[], str | None],
        complete: Callable[[Any, Any], tuple[Any, T]],
        answer: Callable[[Any, JobRef], T],
        target: tuple[str, str] | None = None,
        publication: LocatedJobs | None = None,
        start: Callable[..., Any] | None = None,
    ) -> T:
        """Makes one call whose work is a BigQuery job, or answers it from the journal.

        ``text`` is what the fingerprint covers: the call's SQL without what varies between
        legs. ``statement`` gives the SQL to submit and ``location`` where the job runs, asked
        for only when the call is new; a location of ``None`` lets BigQuery choose, and the
        journal then keeps the one it chose for the attempt's later jobs. ``start``, when given,
        submits a job that is not a query (a copy, say) under an id in a location in place of
        ``statement``'s query, and in a leg takes the ``retry`` and ``timeout`` its request goes
        with. ``complete`` turns the finished job and its rows into what the
        journal records and what the call returns; ``answer`` turns a recorded value into the
        return value on replay. ``target`` names the table the call creates
        (``(namespace, name)``), for the step's finish to drop. A commit names its job through
        ``publication`` when it has one: its id is asked for again on replay, the same one or
        the journal refuses, and the publication hears when the job is known to have ended.

        The call is recorded failed only once BigQuery says its job is done or refused its
        submission with no job under the id. A transient failure of a submission, poll or lookup
        is reconciled under the job's id until the leg's budget is spent, which ends the leg
        (:class:`LegEnded`) with the call still running. Any other failure leaves the job's end
        unknown and raises :class:`JobEndUnknown`.
        """
        number, entry, fingerprint = self._open(kind, text)
        published = publication.next_id() if publication is not None else None
        job_ref: tuple[str, str | None]
        # Where the call's job runs: recorded for a call a previous leg began, chosen for a new
        # one. An adopted job BigQuery does not have is submitted there again.
        where: str | None
        sent: Callable[[str], Any] | None = None
        if entry is not None:
            if _unsent(entry):
                # It failed in an earlier leg before any job was submitted: the same again.
                raise replayed_failure(entry[3])
            job_ref = self._job_ref(number, entry)
            where = job_ref[1]
            if published is not None and published != job_ref[0]:
                raise self._mismatched(
                    number, kind, kind, f"its commit job is {published}, not {job_ref[0]}"
                )
            if entry[2] != _RUNNING:
                return self._answer(
                    number, entry, (job_ref[0], str(job_ref[1])), publication, answer
                )
        else:
            try:
                where = (
                    publication.location
                    if publication is not None
                    else self._location or location()
                )
                job_ref = (published or self.job_id(number), where)
                if kind == COMMIT and where is None:
                    raise ValueError(
                        "A commit's job runs in a location chosen before it is submitted."
                    )
                # Prepared before the call is recorded: what fails here submitted nothing.
                sent = _submission(client, start, statement, where, self._work())
            except Exception as error:
                self._unsent_failure(number, kind, fingerprint, target, error)
                raise
            self._begin(
                number, kind, fingerprint, [job_ref[0], str(where)] if kind == COMMIT else target
            )
        end = _JobEnd(publication)
        try:
            job, rows = self._run(
                client,
                kind,
                job_ref,
                sent,
                lambda: _submission(client, start, statement, where, self._work()),
                end,
            )
            recorded, result = complete(job, rows)
        except Exception as error:
            if not end.known:
                raise self._unknown_end(number, kind, job_ref[0]) from error
            if end.succeeded and _not_found(error):
                raise self._result_gone(number, kind, job_ref[0]) from error
            self._fail(number, error, end.reason)
            raise
        self._done(number, recorded)
        return result

    @contextmanager
    def invocation(self, kind: str) -> Iterator[None]:
        """Around one warehouse call a step's function makes (a scratch table, a release, a
        query), from its first line to its return: whatever it raises to the function, a later
        leg raises again.

        A function may catch a warehouse error and go on, as it can without a journal, so the
        error is part of what the function saw and must be the same in every leg. The call's
        own journal entry already keeps a failure of its job, or of preparing it. What fails
        before the call has an entry (reaching the warehouse, compiling its SQL) is recorded
        here, as a failed entry of the call's kind without a fingerprint, and the invocation
        that finds such an entry in a later leg raises its failure at once and does nothing.

        Only a leg that replays can meet a failure no earlier leg met at a call the journal
        already holds: that one cannot be recorded, so the journal takes no more calls and the
        attempt fails with it whatever the function does.
        """
        self.ensure_open()
        start = self._next
        if start < len(self._calls) and _failed_unprepared(self._calls[start]):
            entry = self._calls[start]
            if entry[0] != kind:
                detail = f"a {KINDS[kind]} where it made a {KINDS[entry[0]]}"
                raise self._mismatched(start, kind, entry[0], f"the function asked for {detail}")
            self._next += 1
            raise replayed_failure(entry[3])
        try:
            yield
        except Exception as error:
            if self.failure is not None or self._next != start or self._finished:
                # Recorded by the call's own entry, or a failure that ends the attempt.
                raise
            if start < len(self._calls) or not replayable(error):
                self.unreplayable(error)
                raise
            self._calls.append([kind, "", _FAILED, [*failure_record(error), 1]])
            self._next = start + 1
            raise

    def repeated(
        self,
        kind: str,
        text: str,
        work: Callable[[], tuple[Any, T]],
        changed: Callable[[], WarehouseMaterializationError],
    ) -> T:
        """Makes one call whose work every leg does again (looking a table up, filtering it),
        since what it returns cannot be kept in the journal; ``work`` returns a JSON value that
        tells one outcome from another, and the result.

        The first leg records that value, or the work's failure. A later leg raises a recorded
        failure again without working. Else it does the work again and must get the value the
        first leg got: finished calls of the step were answered under it. Work that fails only
        then, or gives another value (``changed`` says what that means), is no failure an
        earlier leg met, so the attempt fails with it whatever the function does.
        """
        done: list[T] = []

        def first() -> Any:
            try:
                value, result = work()
            except Exception as error:
                if not replayable(error):
                    # No later leg could raise it as it was: the attempt fails with it.
                    self.unreplayable(error)
                raise
            done.append(result)
            return value

        recorded = self.remember(kind, text, first)
        if done:
            return done[0]
        try:
            value, result = work()
        except Exception as error:
            held = self.unreplayable(error)
            if held is error:
                raise
            raise held from error
        if value != recorded:
            raise self.unreplayable(changed())
        return result

    def unreplayable(self, error: BaseException) -> WarehouseMaterializationError:
        """Holds ``error`` as a failure no later leg could raise again as it was (one only a
        replaying leg met, one whose class or message cannot be kept): the journal takes no
        more calls and the attempt fails with it, whatever the function does. Returns it as
        the warehouse error :attr:`failure` reports."""
        self._unreplayable = (
            error
            if isinstance(error, WarehouseMaterializationError)
            else materialization_error(str(error), error)
        )
        return self._unreplayable

    def remember(self, kind: str, text: str, compute: Callable[[], Any]) -> Any:
        """Makes one call whose answer is a fact read without a job (whether a table exists),
        or answers it from the journal; ``compute`` returns it as a JSON value."""
        number, entry, fingerprint = self._open(kind, text)
        if entry is not None and entry[2] == _DONE:
            return entry[3]
        if entry is not None and entry[2] == _FAILED:
            raise replayed_failure(entry[3])
        if entry is None:
            self._begin(number, kind, fingerprint, None)
        try:
            value = compute()
        except Exception as error:
            # Recorded, though no job failed: a caller that caught it took a branch, and every
            # later leg must take the same one, so each raises it again.
            self._fail(number, error, None, unsent=True)
            raise
        self._done(number, value)
        return value

    def wait(self, job: Any) -> Any:
        """Waits on a job and returns its rows; with a budget, only until the budget is spent.

        Then the leg ends: :class:`LegEnded` is raised and the job runs on. A job that fails
        raises its own error, and so does a wait whose request failed before the budget is
        spent; a call tells the two apart by the job's state (see :meth:`call_job`).

        With a budget the job is polled in slices of :data:`_POLL_SECONDS` at most, without the
        client's own retry, under the budget as the deadline of each request (see
        :func:`segmentstream.warehouse._leg.bound_requests`): no request of the wait, a refresh
        of credentials inside it included, is given time past the budget or sent once it is
        spent, so however BigQuery answers the wait ends by the budget's end. Once the job is
        done its rows come from the client exactly as without slices.
        """
        if self._leg_ended:
            raise LegEnded("The leg has ended; the step resumes in the next one.")
        budget = self._budget
        if budget is None:
            return job.result()
        work = budget.work()
        # The transport timeout the job's rows are read with once it is done, as before slices.
        given = budget.remaining()
        while True:
            left = budget.remaining()
            if left <= 0:
                self._leg_ended = True
                raise LegEnded(
                    f"The leg's budget is spent while warehouse job "
                    f"{getattr(job, 'job_id', '')} runs; the next leg waits on it again."
                )
            try:
                # One slice of the client's own polling, without its retry. The budget governs
                # each request: the client's transport (bound_requests) gives it what is left
                # when it is sent, a refresh of credentials before it included, and sends none
                # once the budget is spent. A failed request is the call's to reconcile, paced,
                # within the budget (see _settled).
                with _deadline.sending_within(work):
                    job.result(timeout=min(left, _POLL_SECONDS), retry=None)
            except TimeoutError:
                # The slice passed with the job running, a request timed out, or no time was
                # left to send one: poll again, until the budget is spent.
                continue
            # The job is done and its result fetched: its rows are handed out as the client
            # always has, by a call that sends no request.
            return job.result(timeout=given)

    def _pacing(self) -> _deadline.Pacing:
        """The pauses between asking again about a job: within the leg's budget, or, without
        one, the fixed bound."""
        return _deadline.Pacing(
            self._budget.work() if self._budget is not None else _deadline.bounded()
        )

    def _work(self) -> _deadline.Deadline | None:
        """The deadline the journal's requests keep to: the leg's budget; None without one."""
        return None if self._budget is None else self._budget.work()

    def _out_of_time(self, job_id: str, failure: BaseException | None) -> NoReturn:
        """No time is left to ask about the call's job again. With a budget the leg ends as for
        a job still running, and the next leg asks again under its id; without one the job's end
        stays unknown (the caller raises :class:`JobEndUnknown`)."""
        if self._budget is None:
            raise failure or TimeoutError(f"No time was left to ask about warehouse job {job_id}.")
        self._leg_ended = True
        why = "" if failure is None else f" ({type(failure).__name__}: {failure})"
        raise LegEnded(
            f"The leg's budget is spent while BigQuery could not be asked about warehouse job "
            f"{job_id}{why}; the next leg asks again under its id."
        ) from failure

    def location(self, resolve: Callable[[], str | None]) -> str | None:
        """The one location the journal's own jobs run in, resolved once per attempt.

        ``resolve`` may answer ``None`` (nothing configured, and no dataset to read it from):
        the call's job is then submitted without one, and the location BigQuery chose for it is
        kept for the attempt.
        """
        if self._location is None:
            self._location = resolve()
        return self._location

    def job_failure(self, number: int) -> str | None:
        """The reason BigQuery gave for call ``number``'s job failing, when the call is recorded
        failed because its job failed; None for any other call. Only such a job, known to run no
        more, lets a caller try its work again under another id."""
        if number >= len(self._calls) or self._calls[number][2] != _FAILED:
            return None
        record = self._calls[number][3]
        return str(record[5]) if len(record) > 5 and record[5] else None

    def commits(self) -> list[JobRef]:
        """Every commit job the calls so far submitted, ``(job id, location)``, in order."""
        return [(str(entry[4][0]), str(entry[4][1])) for entry in self._calls if entry[0] == COMMIT]

    def tables(self) -> list[tuple[str, str, str]]:
        """The tables the calls so far made and still need, as ``(kind, namespace, name)``:
        every finished scratch or staging table not released; none once the journal
        finished."""
        if self._finished:
            return []
        released = {entry[3] for entry in self._calls if entry[0] == RELEASE and entry[2] == _DONE}
        return [
            (str(entry[0]), str(entry[4][0]), str(entry[4][1]))
            for number, entry in enumerate(self._calls)
            if entry[0] in (SCRATCH, STAGING) and entry[2] == _DONE and number not in released
        ]

    def schema_index(self, schema: Any) -> int:
        """The index of ``schema`` among the journal's schemas, each kept once."""
        fields = [[str(name), str(dtype)] for name, dtype in schema.items()]
        key = json.dumps(fields)
        index = self._schema_keys.get(key)
        if index is None:
            index = len(self._schemas)
            self._schemas.append(fields)
            self._schema_keys[key] = index
        return index

    def schema_fields(self, index: int) -> list[list[str]]:
        """The schema recorded at ``index`` as it is kept: each field's name and type text."""
        return [list(field) for field in self._schemas[index]]

    def schema(self, index: int) -> Any:
        """The Ibis schema recorded at ``index``."""
        parsed = self._parsed.get(index)
        if parsed is None:
            parsed = ibis.schema(
                [(name, ibis.dtype(dtype)) for name, dtype in self._schemas[index]]
            )
            self._parsed[index] = parsed
        return parsed

    def scratch_owner(self, name: str) -> tuple[int, str] | None:
        """The number and namespace of the scratch call, before the next one, that created the
        table ``name`` and has not released it."""
        calls = self._calls[: self._next]
        released = {entry[3] for entry in calls if entry[0] == RELEASE and entry[2] == _DONE}
        for number, entry in enumerate(calls):
            if (
                entry[0] == SCRATCH
                and entry[2] == _DONE
                and entry[4][1] == name
                and number not in released
            ):
                return number, str(entry[4][0])
        return None

    def finish(self) -> list[tuple[str, str]]:
        """Closes the journal once its step finished, successfully or not, and lists the tables
        (``(namespace, name)``) its calls made and did not release, for the step's finish to drop.

        Refused while the leg has ended, since a later leg still needs those tables, unless the
        journal holds only failures that are not retried (a mismatch, a refused replay): then
        no later leg comes, and the failed attempt's tables are dropped as any failed attempt's
        are. A held failure that is retried keeps this refusal as it was. A second call lists
        nothing.
        """
        if self._leg_ended and (self._final() is None or self._retried() is not None):
            raise RuntimeError("The leg ended with its step unfinished; its tables stay.")
        if self._finished:
            return []
        self._finished = True
        released = {entry[3] for entry in self._calls if entry[0] == RELEASE and entry[2] == _DONE}
        return [
            (str(entry[4][0]), str(entry[4][1]))
            for number, entry in enumerate(self._calls)
            if entry[0] in (SCRATCH, STAGING) and len(entry) > 4 and number not in released
        ]

    # ---- the entries ------------------------------------------------------------------------

    def _open(self, kind: str, text: str) -> tuple[int, list[Any] | None, str]:
        self.ensure_open()
        number = self._next
        fingerprint = _fingerprint(kind, text)
        if number >= len(self._calls):
            return number, None, fingerprint
        entry = self._calls[number]
        if entry[0] != kind or entry[1] != fingerprint:
            detail = (
                f"a different {KINDS[kind]}"
                if entry[0] == kind
                else f"a {KINDS[kind]} where it made a {KINDS[entry[0]]}"
            )
            raise self._mismatched(number, kind, entry[0], f"the function asked for {detail}")
        self._next += 1
        return number, entry, fingerprint

    def ensure_consumed(self) -> None:
        """Raises :class:`JournalMismatch`, naming the first, when a call the journal recorded
        was not made again by the time its step ends: a replay that returned without it.

        The caller asks once its step's last call is made (after a model's write, not after its
        function alone); the recorded job it names may still be running, and the step must not
        end as if it never was.
        """
        if self._next >= len(self._calls) or self.failure is not None:
            # A failure this leg already met stands: a replay cut short by a result it could
            # not read again fails for that, retryably, not for the calls it then left out.
            return
        kind = self._calls[self._next][0]
        raise self._mismatched(
            self._next,
            kind,
            kind,
            "the step finished without it",
            differs=False,
        )

    def _mismatched(
        self, number: int, kind: str, recorded: str, detail: str, *, differs: bool = True
    ) -> JournalMismatch:
        what = (
            "differs from the call the step's first run made at that number"
            if differs
            else "was made by the step's first run and not again"
        )
        self._mismatch = (
            f"Warehouse call {number} ({KINDS[kind]}) {what}: {detail}. A step that returns a "
            "table is called again in every leg of its attempt and must make the same warehouse "
            "calls in the same order each time: take dates from the context, not the clock, and "
            "keep random values out of its queries."
        )
        return JournalMismatch(self._mismatch)

    def _begin(
        self, number: int, kind: str, fingerprint: str, target: Sequence[str] | None
    ) -> None:
        extra = [list(target)] if target is not None else []
        self._calls.append([kind, fingerprint, _RUNNING, None, *extra])
        self._next = number + 1

    def _done(self, number: int, value: object) -> None:
        self._calls[number] = [*self._calls[number][:2], _DONE, value, *self._calls[number][4:]]

    def _fail(
        self, number: int, error: BaseException, reason: str | None, *, unsent: bool = False
    ) -> None:
        """Records the call failed: BigQuery said its job is done, or refused it; or, ``unsent``,
        it failed with no job submitted for it."""
        if isinstance(error, WarehouseMaterializationError) and _too_long(error):
            # It cannot be kept as it was: the attempt fails with it, caught or not.
            self._unreplayable = error
            return
        if number < len(self._calls) and self._calls[number][2] == _RUNNING:
            entry = self._calls[number]
            record = [*failure_record(error, reason), *([1] if unsent else [])]
            self._calls[number] = [*entry[:2], _FAILED, record, *entry[4:]]

    def _unsent_failure(
        self,
        number: int,
        kind: str,
        fingerprint: str,
        target: tuple[str, str] | None,
        error: BaseException,
    ) -> None:
        """Records a call that failed while it was prepared, before any job was submitted for
        it. No job's end is claimed. A function that caught the failure went on from it, so a
        later leg must raise it again and not make the call afresh, which could succeed and
        send the function down another branch than the one its earlier calls came from.

        A commit is the engine's own call, which nothing catches: its failure ends the attempt
        and is not recorded, and its registered id is never reported ended.
        """
        if kind == COMMIT:
            return
        self._begin(number, kind, fingerprint, target)
        self._fail(number, error, None, unsent=True)

    def _unknown_end(self, number: int, kind: str, job_id: str) -> JobEndUnknown:
        """The call's job may still run, and BigQuery could not be asked: the call stays
        running in the journal, which takes no more calls, and the attempt fails retryably."""
        self._unknown = (
            f"Warehouse call {number} ({KINDS[kind]}) could not learn from BigQuery whether its "
            f"job {job_id} ended: a request for it failed and the job may still be running. "
            "Nothing records it ended; the attempt fails and is retried, and its retry waits "
            "for the job as for any older attempt's."
        )
        return JobEndUnknown(self._unknown)

    def _result_gone(self, number: int, kind: str, job_id: str) -> JournalResultUnavailable:
        """The call's job finished without failing, but BigQuery no longer holds its result (a
        leg that came more than a day after the job ended): the job did not fail, so the call
        is not recorded failed; the journal takes no more calls and the attempt fails
        retryably, its retry computing the result again."""
        self._gone = (
            f"BigQuery no longer holds the result of warehouse call {number} ({KINDS[kind]}), "
            f"job {job_id}: it keeps one for 24 hours. A retry of the attempt computes it again."
        )
        return JournalResultUnavailable(self._gone)

    def _answer[R](
        self,
        number: int,
        entry: list[Any],
        job_ref: JobRef,
        publication: LocatedJobs | None,
        answer: Callable[[Any, JobRef], R],
    ) -> R:
        """A finished call's answer, from the journal (see :func:`_answered`). A recorded
        result that cannot be read again fails the attempt whatever the function does."""
        try:
            return _answered(entry, job_ref, publication, answer)
        except JournalResultUnavailable as gone:
            # The call stays recorded done, as its job is; the journal takes no more calls, so
            # a function that catches this cannot end its step on another value than the one
            # an earlier leg read.
            self._gone = str(gone)
            raise
        except Exception as error:
            if entry[2] == _FAILED:
                # The failure an earlier leg recorded, raised again as it was then.
                raise
            raise self._answer_lost(number, entry[0], error) from error

    def _answer_lost(
        self, number: int, kind: str, error: BaseException
    ) -> JournalResultUnavailable:
        """A finished call's recorded result could not be read again for another reason than
        its expiry (the request for it failed, say). An earlier leg read it, so the function
        must not go on without it: as for a result no longer held, the journal takes no more
        calls and the attempt fails retryably."""
        self._gone = (
            f"The result of warehouse call {number} ({KINDS[kind]}), which an earlier leg read, "
            f"could not be read again: {type(error).__name__}: {error}. "
            "A retry of the attempt computes it again."
        )
        return JournalResultUnavailable(self._gone)

    def _job_ref(self, number: int, entry: list[Any]) -> JobRef:
        if entry[0] == COMMIT:
            return str(entry[4][0]), str(entry[4][1])
        if self._location is None:
            raise ValueError("The warehouse journal state names a job without a location.")
        return self.job_id(number), self._location

    def _run(
        self,
        client: Any,
        kind: str,
        job_ref: tuple[str, str | None],
        sent: Callable[[str], Any] | None,
        prepare: Callable[[], Callable[[str], Any]],
        end: _JobEnd,
    ) -> tuple[Any, Any]:
        """Submits the call's job with ``sent``, or, without, adopts the one a previous leg
        submitted, and waits on it; the job and its rows."""
        job_id, where = job_ref
        if sent is None:
            job = self._adopt(client, (job_id, str(where)), prepare, end)
            return self._settled(client, (job_id, str(where)), job, end)
        try:
            job = start_job(client, job_id, where, sent, end, self._looking_up(client))
        except Exception as error:
            if end.known or where is None or not is_transient(error):
                # Refused, or a failure that does not pass, or a job whose location BigQuery
                # chose and nobody learned: its end is unknown.
                raise
            # The submission's answer was lost: whether a job runs under the id is learned under
            # the id, as a later leg would, and a missing one is submitted again under it.
            job = self._adopt(client, (job_id, where), prepare, end, error)
        if self._location is None and kind != COMMIT:
            # BigQuery chose where the job runs: the attempt's later jobs run there too, and a
            # later leg looks this one up there.
            self._location = where or str(getattr(job, "location", None) or "") or None
        return self._settled(client, (job_id, where or self._location), job, end)

    def _settled(
        self, client: Any, job_ref: tuple[str, str | None], job: Any, end: _JobEnd
    ) -> tuple[Any, Any]:
        """Waits on the call's job until it is done or the leg's budget ends; the job and its
        rows.

        A wait that raises while BigQuery has not said the job is done (the request that polls
        it failed, or timed out) is no failure of the job: the job is looked up by its id and,
        still running, waited on again, within the budget. A transient failure (of the wait or
        of the lookup) is asked about again, paced, until the budget is spent, which ends the
        leg; one that does not pass, from a lookup or from a second wait, raises, the job's end
        unknown.

        In a leg the same holds once the job is done and gave no failure of its own: a transient
        failure of the request that reads its result is the read's, so the result is read
        again, paced, until the budget is spent, and the call is not recorded failed. Without a
        budget the client's own retry covers that read, as it always has.
        """
        job_id, where = job_ref
        pacing: _deadline.Pacing | None = None
        while True:
            end.job = job
            try:
                with awaiting(job_id, job, end):
                    return job, self.wait(job)
            except Exception as error:
                # In a leg the wait polls without the client's own retry, so a transient
                # failure of the request that reads a finished job's result reaches here. The
                # job is done and gave no failure of its own: the failure is the read's, not
                # the call's, and the read is tried again, paced, like a failed poll.
                unread = self._budget is not None and end.succeeded and is_transient(error)
                if not unread and (end.known or (pacing is not None and not is_transient(error))):
                    raise
                failure = error
            if pacing is None:
                # The first lookup follows the failed wait at once, as it always has.
                pacing = self._pacing()
            elif not pacing.pause():
                self._out_of_time(job_id, failure)
            job = self._look_up(client, job_id, where, failure, pacing)

    def _look_up(
        self,
        client: Any,
        job_id: str,
        where: str | None,
        failure: BaseException | None,
        pacing: _deadline.Pacing,
    ) -> Any:
        """The job under ``job_id``, asked again after each transient failure, paced, until
        ``pacing``'s deadline; a failure that does not pass raises, from ``failure``, the one
        that led here."""
        while True:
            try:
                return self._get_job(client, job_id, where, pacing.deadline)
            except Exception as lookup:
                if not is_transient(lookup):
                    raise lookup from failure
                failure = lookup
            if not pacing.pause():
                self._out_of_time(job_id, failure)

    @staticmethod
    def _get_job(client: Any, job_id: str, where: str | None, deadline: _deadline.Deadline) -> Any:
        """One lookup, without the client's own retry, under ``deadline``: a credential refresh
        keeps to it, and the request is given what is left of it once that is done."""
        left = deadline.remaining()
        if left <= 0:
            raise TimeoutError(f"No time was left to look up warehouse job {job_id}.")
        with _deadline.sending_within(deadline):
            return client.get_job(job_id, location=where, retry=None, timeout=left)

    def _looking_up(self, client: Any) -> Callable[[str, str | None], Any] | None:
        """How a submission of this leg whose answer was lost looks its job up (see
        :func:`start_job`): once, bounded by the budget; the client's own way without one."""
        work = self._work()
        if work is None:
            return None
        return lambda job_id, where: self._get_job(client, job_id, where, work)

    def _adopt(
        self,
        client: Any,
        job_ref: JobRef,
        prepare: Callable[[], Callable[[str], Any]],
        end: _JobEnd,
        failure: BaseException | None = None,
    ) -> Any:
        """The job a previous leg submitted under the call's id; submitted again under that id
        when BigQuery has none. That means the submission never reached BigQuery, or the job's
        record was deleted since: BigQuery keeps one for six months unless someone deletes it,
        longer than any attempt lasts, and a job submitted again then repeats work its first run
        did. ``failure`` is why a submission of this leg is reconciled so: its answer was lost.

        A transient failure of the lookup or the submission is tried again, paced, until the
        budget is spent, which ends the leg; one that does not pass raises, the job's end
        unknown.
        """
        from google.api_core.exceptions import NotFound

        job_id, where = job_ref
        pacing = self._pacing()
        while True:
            try:
                return self._look_up(client, job_id, where, failure, pacing)
            except NotFound:
                pass
            try:
                return start_job(client, job_id, where, prepare(), end, self._looking_up(client))
            except Exception as error:
                if end.known or not is_transient(error):
                    raise
                failure = error
            if not pacing.pause():
                self._out_of_time(job_id, failure)

    def _load(self, state: object) -> None:
        if not isinstance(state, dict) or state.get("v") != STATE_VERSION:
            raise ValueError("Not a warehouse journal state of this SDK.")
        if state.get("key") != self._digest:
            raise ValueError("The warehouse journal state belongs to another step or attempt.")
        location, schemas, calls = state.get("location"), state.get("schemas"), state.get("calls")
        if not (location is None or isinstance(location, str)):
            raise ValueError("The warehouse journal state's location is malformed.")
        self._location = location
        for fields in _list(schemas, "schemas"):
            # Kept as they were written, and parsed only when a call needs one (see
            # :meth:`schema`): a type Ibis writes and cannot read back must not stop a step
            # whose later legs never ask for it.
            raw = [[str(name), str(dtype)] for name, dtype in _list(fields, "schema")]
            self._schema_keys[json.dumps(raw)] = len(self._schemas)
            self._schemas.append(raw)
        entries = _list(calls, "calls")
        for number, entry in enumerate(entries):
            _check_entry(entry, last=number == len(entries) - 1)
        self._calls = [list(entry) for entry in entries]


def _list(value: object, what: str) -> list[Any]:
    if not isinstance(value, list):
        raise ValueError(f"The warehouse journal state's {what} are malformed.")
    return value


def _check_entry(entry: object, *, last: bool) -> None:
    if (
        not isinstance(entry, list)
        or len(entry) not in (4, 5)
        or entry[0] not in KINDS
        or not isinstance(entry[1], str)
        or entry[2] not in (_RUNNING, _DONE, _FAILED)
        or (entry[2] == _RUNNING and not last)
        or (entry[0] in (SCRATCH, STAGING, COMMIT) and len(entry) != 5 and entry[1] != "")
    ):
        raise ValueError(f"The warehouse journal state holds a malformed call: {entry!r}.")


def _fingerprint(kind: str, text: str) -> str:
    digest = hashlib.sha256(f"{kind}\0{text}".encode()).digest()[:16]
    return base64.urlsafe_b64encode(digest).decode().rstrip("=")


def _answered[R](
    entry: list[Any],
    job_ref: JobRef,
    publication: LocatedJobs | None,
    answer: Callable[[Any, JobRef], R],
) -> R:
    """A finished call's answer, from the journal: BigQuery said its job is done, or refused it,
    so the publication hears a commit's ended. A failed commit a step gets past is one its writer
    tolerated (a creation another writer won, its job done; a snapshot's job that failed and was
    tried again under another id); any other ends the step."""
    if publication is not None:
        publication.ended(job_ref[0])
    if entry[2] == _FAILED:
        raise replayed_failure(entry[3])
    return answer(entry[3], job_ref)


def _submission(
    client: Any,
    start: Callable[..., Any] | None,
    statement: Callable[[], str],
    location: str | None,
    work: _deadline.Deadline | None = None,
) -> Callable[[str], Any]:
    """What submits a call's job under a given id in ``location``: ``start``, else a query of
    ``statement``'s SQL, prepared here, before anything is submitted. A named job cannot be
    retried by the client under another id, so its own job retry is off, as for publication
    jobs.

    Under ``work`` (a leg's budget) the submission keeps to a deadline of its own
    (:func:`_submitting`), which governs each of its requests: the client's own retry ends with
    it, each request is given what is left of it once any refresh of credentials is done, and
    none is sent once it has passed (a submission whose answer was lost so is reconciled under
    its id, see :meth:`Journal._run`). ``start`` is then given the ``retry`` and ``timeout``
    its request goes with."""
    sql = statement() if start is None else None

    def submit(job_id: str) -> Any:
        if work is None:
            if start is not None:
                return start(job_id, location)
            return client.query(sql, location=location, job_id=job_id, job_retry=None)
        deadline = _submitting(work)
        left = deadline.remaining()
        if left <= 0:
            raise _deadline.DeadlinePassed(f"No time was left to submit warehouse job {job_id}.")
        bound = {"retry": _retry_within(left), "timeout": left}
        with _deadline.sending_within(deadline):
            if start is not None:
                return start(job_id, location, **bound)
            return client.query(sql, location=location, job_id=job_id, job_retry=None, **bound)

    return submit


#: How long a submission sent in a leg's last seconds, or once its budget is spent, may still
#: take (see :func:`_submitting`).
_SUBMIT_SECONDS = 30.0


def _submitting(work: _deadline.Deadline) -> _deadline.Deadline:
    """The deadline of a job's submission: the leg's budget, or, when that leaves less than
    :data:`_SUBMIT_SECONDS`, that long from now. A step's function may run past the budget and
    then make a call, however late, and a healthy submission then still goes, as it always has;
    the wait on its job ends the leg. So a submission is always sent: one never sent would leave
    a call the leg has begun with no job under its id and, when BigQuery was to choose where
    the job runs, with nowhere for the next leg to look."""
    if work.remaining() >= _SUBMIT_SECONDS:
        return work
    return _deadline.Deadline(work.clock() + _SUBMIT_SECONDS, work.clock, work.sleep, work.end)


def _retry_within(seconds: float) -> Any:
    """The client's own retry of one request, ending ``seconds`` from now; none when no time is
    left for one. It never pauses past its end: it raises rather than sleep beyond it."""
    if seconds <= 0:
        return None
    from google.cloud.bigquery import DEFAULT_RETRY

    return DEFAULT_RETRY.with_timeout(seconds)


class _JobEnd:
    """What one call learns of its job's end: whether BigQuery said it runs no more, and the
    job it last asked about. It forwards that end to the call's publication."""

    def __init__(self, publication: LocatedJobs | None) -> None:
        self._publication = publication
        self.known = False
        self.job: Any = None

    def ended(self, job_id: str) -> None:
        self.known = True
        if self._publication is not None:
            self._publication.ended(job_id)

    @property
    def succeeded(self) -> bool:
        """Whether BigQuery said the job is done and gave no failure of its own."""
        return (
            getattr(self.job, "state", None) == "DONE"
            and getattr(self.job, "error_result", None) is None
        )

    @property
    def reason(self) -> str | None:
        """The reason BigQuery gave for the job's own failure, once it is done and failed."""
        if getattr(self.job, "state", None) != "DONE":
            return None
        failure = getattr(self.job, "error_result", None)
        reason = failure.get("reason") if isinstance(failure, dict) else None
        return str(reason) if reason else None


# ---- failures ------------------------------------------------------------------------------


def _not_found(error: BaseException) -> bool:
    from google.api_core.exceptions import NotFound

    return isinstance(error, NotFound)


def failure_record(error: BaseException, job_reason: str | None = None) -> list[Any]:
    """What the journal keeps of the error a call raised: enough to raise its like on replay,
    with its status, reasons, message and whether it passes, and, when its job itself failed,
    the reason BigQuery gave."""
    code = getattr(error, "code", None)
    entries = [entry for entry in getattr(error, "errors", None) or () if isinstance(entry, dict)]
    # A warehouse error, or a plain Python one, is what a function that catches it sees: its
    # class is kept and its message whole. Any other error reaches a function only as the
    # cause of a warehouse error, and its copy is cut.
    kept: int | str = int(isinstance(error, WarehouseMaterializationError)) or _builtin(error) or 0
    message = str(getattr(error, "message", None) or error)
    return [
        # A plain number: an API error's status is an ``HTTPStatus``, which JSON would change.
        int(code) if isinstance(code, int) else None,
        int(is_transient(error)),
        message if kept else message[:_MESSAGE_LIMIT],
        [str(entry["reason"]) for entry in entries if entry.get("reason")],
        kept,
        job_reason,
    ]


def _builtin(error: BaseException) -> str | None:
    """The name of ``error``'s class when it is one of Python's own exceptions and a copy made
    from its message reads the same, so a later leg can raise its like; else None."""
    kind = type(error)
    if kind.__module__ != "builtins" or not issubclass(kind, Exception):
        return None
    try:
        same = str(kind(str(error))) == str(error)
    except Exception:  # noqa: BLE001 - a class that cannot be built from a message
        return None
    return kind.__name__ if same else None


def replayable(error: BaseException) -> bool:
    """Whether a later leg can raise ``error`` again just as a function saw it: its class is a
    warehouse error's own or one of Python's exceptions, and its message short enough to keep
    whole. A subclass the copy would lose, or a message too long, cannot be."""
    exact = type(error) in (WarehouseMaterializationError, TransientWarehouseError)
    return (exact or _builtin(error) is not None) and not _too_long(error)


def _too_long(error: BaseException) -> bool:
    return len(str(error)) > _VISIBLE_MESSAGE_LIMIT


def schema_digest(schema: Any) -> str:
    """What tells one table's columns from another's: their names and types, in order. A
    digest, not the schema: nothing reads it back, so any type and name can go in."""
    fields = [[str(name), _shape(dtype)] for name, dtype in schema.items()]
    return hashlib.sha256(json.dumps(fields).encode()).hexdigest()[:32]


def _shape(dtype: Any) -> Any:
    """A type as nested JSON, each nested field's name apart from its type: the text Ibis
    writes for a type runs them together, so two different nested types can read the same."""
    import ibis.expr.datatypes as dt

    if isinstance(dtype, dt.Struct):
        fields = [[str(name), _shape(inner)] for name, inner in dtype.fields.items()]
        return {"struct": fields, "nullable": bool(dtype.nullable)}
    if isinstance(dtype, dt.Array):
        return {"array": _shape(dtype.value_type), "nullable": bool(dtype.nullable)}
    if isinstance(dtype, dt.Map):
        pair = [_shape(dtype.key_type), _shape(dtype.value_type)]
        return {"map": pair, "nullable": bool(dtype.nullable)}
    return str(dtype)


def _failed_unprepared(entry: list[Any]) -> bool:
    """Whether the entry records a call that failed before it had a fingerprint (see
    :meth:`Journal.invocation`)."""
    return bool(entry[2] == _FAILED and entry[1] == "")


def _unsent(entry: list[Any]) -> bool:
    """Whether the call is recorded failed with no job submitted for it (see
    :meth:`Journal._unsent_failure`)."""
    return entry[2] == _FAILED and len(entry[3]) > 6 and bool(entry[3][6])


def replayed_failure(record: list[Any]) -> Exception:
    """An error like the one a call raised in an earlier leg: a warehouse error stays one, a
    BigQuery error keeps its status and reasons (so a caller that tells a 409 apart still does),
    and any other keeps whether it passes."""
    code, transient, message, reasons, kept = record[:5]
    if kept == 1:
        return (TransientWarehouseError if transient else WarehouseMaterializationError)(message)
    if isinstance(kept, str):
        import builtins

        plain: Exception = getattr(builtins, kept)(message)
        return decided_transient(plain, bool(transient))
    if code is not None:
        from google.api_core.exceptions import from_http_status

        details = [{"reason": reason, "message": message} for reason in reasons]
        error: Exception = from_http_status(code, message, errors=details)
    else:
        error = ConnectionError(message) if transient else RuntimeError(message)
    # Whether it passes was decided from the error an earlier leg met, in full; the copy keeps
    # that decision rather than have it made again from what the journal kept of it.
    return decided_transient(error, bool(transient))


# ---- query results -------------------------------------------------------------------------


def execute_result(expression: ir.Expr, arrow: Any) -> Any:
    """The value Ibis's BigQuery ``execute`` returns for ``expression`` from its result rows."""
    from ibis.backends.bigquery.converter import BigQueryPandasData

    schema = expression.as_table().schema() - ibis.schema({"_TABLE_SUFFIX": "string"})
    frame = arrow.to_pandas(timestamp_as_object=True)
    frame = frame.drop(columns="_TABLE_SUFFIX", errors="ignore")
    # Generated aliases can differ from Ibis names. Only a permutation of the
    # same names establishes that columns would silently get each other's types.
    actual = tuple(frame.columns)
    if actual != schema.names and sorted(actual) == sorted(schema.names):
        for index, (name, expected) in enumerate(zip(actual, schema.names, strict=True), 1):
            if name != expected:
                raise WarehouseMaterializationError(
                    f"SQL schema mismatch at column {index}: query returned {name!r}, "
                    f"schema declares {expected!r}. Match the schema order to the SELECT list."
                )
    frame.columns = schema.names
    return expression.__pandas_result__(frame, schema=schema, data_mapper=BigQueryPandasData)


_DECIMAL = re.compile(r"decimal128\((\d+), (\d+)\)")


def _codec(alias: str) -> tuple[Any, Callable[[Any], Any], Callable[[Any], Any]] | None:
    """The Arrow type of ``alias`` with an exact encoding of its values in JSON, if it has one."""
    import pyarrow as pa

    def text(value: Any) -> str:
        return str(value)

    def iso(value: Any) -> str:
        return str(value.isoformat())

    codecs: dict[str, tuple[Any, Callable[[Any], Any], Callable[[Any], Any]]] = {
        "bool": (pa.bool_(), bool, bool),
        "int64": (pa.int64(), text, int),
        "double": (pa.float64(), lambda value: repr(float(value)), float),
        "string": (pa.string(), text, str),
        "large_string": (pa.large_string(), text, str),
        "date32[day]": (pa.date32(), iso, date.fromisoformat),
        "timestamp[us]": (pa.timestamp("us"), iso, datetime.fromisoformat),
        "timestamp[us, tz=UTC]": (pa.timestamp("us", tz="UTC"), iso, datetime.fromisoformat),
        "null": (pa.null(), text, str),
    }
    if alias in codecs:
        return codecs[alias]
    if decimal := _DECIMAL.fullmatch(alias):
        precision, scale = (int(group) for group in decimal.groups())
        return pa.decimal128(precision, scale), text, Decimal
    return None


def encode_scalar(arrow: Any) -> list[Any] | None:
    """A scalar query result as the journal keeps it, or None when it is read again from its
    job: a result of more than one value, or of a type without an exact JSON encoding."""
    if arrow.num_rows != 1 or arrow.num_columns != 1:
        return None
    column = arrow.column(0)
    alias = str(column.type)
    codec = _codec(alias)
    if codec is None:
        return None
    value = column[0].as_py()
    return [alias, None if value is None else codec[1](value)]


def decode_scalar(recorded: list[Any]) -> Any:
    """The one-value Arrow table a recorded scalar was read from."""
    import pyarrow as pa

    alias, value = recorded
    codec = _codec(alias)
    if codec is None:
        raise ValueError(f"The warehouse journal state holds a scalar of unknown type {alias}.")
    arrow_type, _, decode = codec
    return pa.table({"value": pa.array([None if value is None else decode(value)], arrow_type)})


def reread(client: Any, job_ref: JobRef, storage_client: Any = None) -> Any:
    """A finished query's rows, read again from its job; raises
    :class:`JournalResultUnavailable` when BigQuery no longer holds them."""
    from google.api_core.exceptions import NotFound

    job_id, location = job_ref
    try:
        rows = client.get_job(job_id, location=location).result()
        return rows.to_arrow(progress_bar_type=None, bqstorage_client=storage_client)
    except NotFound as error:
        raise JournalResultUnavailable(
            f"BigQuery no longer holds the result of warehouse query {job_id}: it keeps one for "
            "24 hours. A retry of the attempt computes it again."
        ) from error


# ---- binding -------------------------------------------------------------------------------


@dataclass(frozen=True)
class _Binding:
    owner: object
    journal: Journal
    thread: int


#: The journal bound in the current context, with the warehouse resource and the thread it is
#: bound to. A context belongs to one thread, so steps on different threads never see each
#: other's journal; a context copied to another thread carries it there and is refused.
_BOUND: ContextVar[_Binding | None] = ContextVar("segmentstream_warehouse_journal", default=None)


@contextmanager
def bind(owner: object, journal: Journal) -> Iterator[Journal]:
    """Binds ``journal`` to ``owner`` (a warehouse resource) for the calling thread until the
    block ends, however it ends."""
    if _BOUND.get() is not None:
        raise RuntimeError("A warehouse journal is already bound in this context.")
    token = _BOUND.set(_Binding(owner, journal, threading.get_ident()))
    try:
        yield journal
    finally:
        _BOUND.reset(token)


def bound(owner: object) -> Journal | None:
    """The journal bound to ``owner`` in this context, or None.

    Raises :class:`JournalRefused` when the binding was made on another thread: a step's
    warehouse calls must come from the thread its function was called on.
    """
    binding = _BOUND.get()
    if binding is None or binding.owner is not owner:
        return None
    if binding.thread != threading.get_ident():
        raise JournalRefused(
            "A warehouse call of a replayed step came from a thread other than the one its "
            "function was called on; make warehouse calls from the function's own thread."
        )
    return binding.journal


def current() -> Journal | None:
    """The journal bound in this context, whichever resource and thread it is bound to, or
    None: what a client created inside a step's function keeps (see :func:`refuse_in_replay`)."""
    binding = _BOUND.get()
    return None if binding is None else binding.journal


def refuse_in_replay(message: str, created_under: Journal | None = None) -> None:
    """Refuses, with ``message``, what the function asks for when it runs under a replaying
    leg's journal (:attr:`Journal.replaying`): a later leg of its attempt calls it again from
    the top. The journal is the one bound in this context, or ``created_under``, the one bound
    where the client asking was created, so a client handed to another thread (a thread pool's
    worker starts without the step's context) is refused there too. The refusal is held by
    that journal (:meth:`Journal.unreplayable`), so the attempt fails with it, not retried,
    even when the function catches it.

    It does nothing outside a journal, and in an attempt's first leg: a step that fits one leg
    is never replayed, and an ingestion's later pages are never called under the step's
    journal. A client created where no journal is bound (in such a thread) is not refused."""
    for journal in (current(), created_under):
        if journal is not None and journal.replaying:
            raise journal.unreplayable(ReplayRefused(message))


__all__ = [
    "COMMIT",
    "KINDS",
    "PROBE",
    "QUERY",
    "RELEASE",
    "SCRATCH",
    "STAGING",
    "STATE_VERSION",
    "JobEndUnknown",
    "Journal",
    "JournalMismatch",
    "ReplayRefused",
    "JournalRefused",
    "JournalResultUnavailable",
    "RunningJob",
    "bind",
    "bound",
    "current",
    "refuse_in_replay",
    "decode_scalar",
    "encode_scalar",
    "execute_result",
    "reread",
]
