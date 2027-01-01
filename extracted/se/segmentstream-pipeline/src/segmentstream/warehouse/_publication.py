"""The warehouse jobs a publication commits by, named by its caller and ordered after older ones.

A job submitted to BigQuery runs to its end whatever becomes of the process that submitted it,
so a commit's order cannot rest on who holds a lock when. A caller that needs its commits
ordered (the SegmentStream engine, for the attempts of one step) hands the warehouse
:class:`PublicationJobs`: every job that mutates the target is submitted under an id the caller
names and registers before submission, and before its first mutation the warehouse waits until
every job an older publisher registered has finished. A registered id no job carries yet is
taken by a job that does nothing, so the older publisher's late submission under it is refused
and can never run. Submission is idempotent: an id BigQuery already knows means the job was
submitted, and the warehouse waits on that job instead of submitting another.

Every job of a publication lives in one concrete location, resolved before the first id is
registered (the configured location, else the target dataset's) and registered with each id:
a job is found only in its own location, and a placeholder submitted elsewhere would not stop
it. So an older job registered without a location fails the publication rather than being
looked for, or filled, in a default one.

The warehouse also tells the caller which of the publication's jobs are known to have ended
(:meth:`PublicationJobs.ended`): a job ends when it finishes, successfully or not, or when
BigQuery refused its submission and has no job under its id. A failed submission is settled by
looking the job up, not by its error: a job found was submitted and is waited on. A job whose
submission went unanswered, whose lookup failed, or whose wait failed while it ran, is never
reported: it may still be running, and the caller (the engine, holding a seat of the target
table's publication pool) assumes it is.
"""

from __future__ import annotations

from collections.abc import Callable, Iterator, Sequence
from contextlib import contextmanager
from dataclasses import dataclass
from typing import Any, Protocol

from segmentstream.warehouse._errors import WarehouseMaterializationError

#: What fills a registered id that no job carries, so no job can be submitted under it later.
_PLACEHOLDER_QUERY = "SELECT 1"


class PublicationRefused(Exception):
    """The publication may no longer write: nothing more is registered or submitted.

    Warehouse code lets it through unwrapped, so its caller tells it from a failed write.
    """


class PublicationJobs(Protocol):
    """Names the jobs that mutate a publication's target, and lists the older ones."""

    def prior(self) -> Sequence[tuple[str, str]]:
        """``(job id, location)`` of jobs older publishers registered; each must end first."""
        ...

    def next_id(self, location: str) -> str:
        """The id of the next job that mutates the target in ``location``, registered first.

        Raises :class:`PublicationRefused` when the publication may no longer write.
        """
        ...

    def ended(self, job_id: str) -> None:
        """The job under ``job_id``, an id :meth:`next_id` gave, is known to run no more.

        It finished, successfully or not, or BigQuery refused its submission, so nothing runs
        under the id. An id never reported so may still have a job running.
        """
        ...


class JobEnds(Protocol):
    """Hears that a job is known to run no more: :class:`LocatedJobs`, or a step's journal."""

    def ended(self, job_id: str) -> None: ...


@dataclass(frozen=True)
class LocatedJobs:
    """A publication's jobs bound to the one location its target's jobs run in."""

    jobs: PublicationJobs
    location: str

    def next_id(self) -> str:
        return self.jobs.next_id(self.location)

    def ended(self, job_id: str) -> None:
        self.jobs.ended(job_id)


def resolve_location(client: Any, configured: str | None, catalog: str, namespace: str) -> str:
    """The one location a publication's jobs run in: the configured one, else the dataset's."""
    if configured:
        return configured
    location = getattr(client.get_dataset(f"{catalog}.{namespace}"), "location", None)
    if not location:
        raise RuntimeError(f"The location of dataset {catalog}.{namespace} is unknown.")
    return str(location)


def await_prior(
    client: Any, jobs: PublicationJobs, wait: Callable[[Any], object] | None = None
) -> None:
    """Waits until every job an older publisher registered has finished, or never can run.

    Every older job's location is checked before any is settled, so a refusal claims nothing.
    ``wait``, when given, waits on each job in place of its ``result()``: a step's journal
    waits only until its leg's budget is spent (see :mod:`._journal`).
    """
    prior = list(jobs.prior())
    for job_id, location in prior:
        _require_location(job_id, location)
    for job_id, location in prior:
        settle(client, job_id, location, wait)


def settle(
    client: Any, job_id: str, location: str, wait: Callable[[Any], object] | None = None
) -> None:
    """Waits until the job is done, successful or not; an unused id is taken by a no-op job."""
    from google.api_core.exceptions import Conflict, NotFound

    _require_location(job_id, location)
    try:
        job = client.get_job(job_id, location=location)
    except NotFound:
        try:
            job = client.query(_PLACEHOLDER_QUERY, location=location, job_id=job_id, job_retry=None)
        except Conflict:
            job = client.get_job(job_id, location=location)
    wait_done(job, wait)


def _require_location(job_id: str, location: str | None) -> None:
    if not location:
        raise WarehouseMaterializationError(
            f"Publication job {job_id} was registered without a location, so it can be neither "
            "found nor fenced; the publication stops rather than look for it elsewhere."
        )


def submit(client: Any, jobs: LocatedJobs, start: Callable[[str], Any]) -> Any:
    """Submits a mutation under the publication's next id in its location and waits for it to
    succeed, reporting the job ended once that is known (see :func:`start_job`, :func:`awaiting`).

    When BigQuery knows the id already, the job was submitted before (a lost response, a
    repeated publication): the warehouse waits on that job rather than submitting another.
    """
    job_id = jobs.next_id()
    job = start_job(client, job_id, jobs.location, start, jobs)
    with awaiting(job_id, job, jobs):
        job.result()
    return job


def start_job(
    client: Any,
    job_id: str,
    location: str | None,
    start: Callable[[str], Any],
    jobs: JobEnds | None = None,
    look_up: Callable[[str, str | None], Any] | None = None,
) -> Any:
    """Submits a job under ``job_id``; when BigQuery knows the id already, the job it knows.

    A failed submission is settled by looking the job up, never by its error alone: the client
    retries an insert on its own, so a final refusal may answer a retry of an insert BigQuery
    accepted. A job found under the id was submitted, and is returned to be waited on like
    any other. Only a refusal whose id BigQuery has no job under means nothing runs under it,
    and ``jobs`` hears that the job ended; any other failure (an unanswered submission, whose
    job may still be on its way, or a lookup that failed) leaves the job's end unknown, and the
    submission's own error is raised. ``look_up`` looks a job up in place of the client's own
    ``get_job`` (a step's journal bounds it by its leg's budget).
    """
    from google.api_core.exceptions import Conflict

    find = look_up or (lambda name, where: client.get_job(name, location=where))
    try:
        return start(job_id)
    except Conflict:
        return find(job_id, location)
    except Exception as error:
        job = _look_up(find, job_id, location)
        if job is _UNREAD:
            raise
        if job is not None:
            return job
        if jobs is not None and _refused(error):
            jobs.ended(job_id)
        raise


#: A job lookup that failed: whether the job exists is unknown.
_UNREAD = object()


def _look_up(find: Callable[[str, str | None], Any], job_id: str, location: str | None) -> Any:
    """BigQuery's job under ``job_id``; None when it has none; :data:`_UNREAD` when the lookup
    itself failed."""
    from google.api_core.exceptions import NotFound

    try:
        return find(job_id, location)
    except NotFound:
        return None
    except Exception:  # noqa: BLE001 - an unread job is an unknown one; the caller raises
        return _UNREAD


@contextmanager
def awaiting(job_id: str, job: Any, jobs: JobEnds | None = None) -> Iterator[None]:
    """Around a wait for a submitted job: ``jobs`` hears the job ended once that is known.

    It is known when the wait returns, or raises with the job done (the job failed); a wait
    that raises while the job is not done (polling it failed) leaves its end unknown.
    """
    try:
        yield
    except Exception:
        if jobs is not None and getattr(job, "state", None) == "DONE":
            jobs.ended(job_id)
        raise
    if jobs is not None:
        jobs.ended(job_id)


def _refused(error: BaseException) -> bool:
    """Whether BigQuery answered a submission by turning it down: an error response with a
    client status other than a request timeout. It counts only once a lookup found no job under
    the id (see :func:`start_job`). A dropped connection, a timeout, a 408 or 5xx answer, or
    the client's retries running out leave open whether a job is still on its way.
    """
    from google.api_core.exceptions import GoogleAPICallError

    code = getattr(error, "code", None)
    return (
        isinstance(error, GoogleAPICallError)
        and isinstance(code, int)
        and 400 <= code < 500
        and code != 408
    )


def wait_done(job: Any, wait: Callable[[Any], object] | None = None) -> None:
    """Blocks until the job is done; its own failure counts as done, a lost wait does not.

    ``wait`` waits on the job in place of its ``result()``; a :class:`LegEnded` it raises is no
    ``Exception`` and passes, the job still running.
    """
    try:
        job.result() if wait is None else wait(job)
    except Exception:
        if getattr(job, "state", None) != "DONE":
            raise


__all__ = [
    "JobEnds",
    "LocatedJobs",
    "PublicationJobs",
    "PublicationRefused",
    "await_prior",
    "awaiting",
    "resolve_location",
    "settle",
    "start_job",
    "submit",
    "wait_done",
]
