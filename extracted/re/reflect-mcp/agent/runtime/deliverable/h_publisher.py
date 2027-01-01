# @scry.bind impl~82043309 spec.deliverable~5af0b171#FR6
# @scry.bind impl~8204330a spec.deliverable~5af0b171#DR6
"""Module H — corpus publisher adapter.

Implements:

  FR6 step 6 — at close, publish the closed marker to the
               cost-estimator corpus.
  DR6        — publication is non-blocking; failure MUST NOT roll
               back the close. The marker remains source of truth;
               the publish is a second, additive write retried on
               the next wake via a ``published_at`` sentinel in
               ``extras``.

Surface:

    class CorpusPublisher(Protocol):
        def publish(self, marker: DeliverableMarker) -> None: ...

    publish_with_retry(
        marker, publisher, *, now_utc, on_published=None
    ) -> PublishOutcome

H is an *adapter*: it defines the local-machine shape the close-out
flow (G) calls. The real publisher is wired to the
cost-estimator-api's D1 upsert path
(design.cost-estimator-api~fdf6a34e §2a). Two reference impls live
here for bootstrap + tests:

  ``InMemoryCorpusPublisher`` — records published markers in-memory;
      lets G's close-out tests verify the publish edge was reached
      without standing up D1.
  ``NoopCorpusPublisher``     — accepts everything, records nothing;
      lets bootstrap wakes run before the real publisher exists.

Boundary:

- H does NOT touch the wake_cost ledger (that's F).
- H does NOT compute drift or write ``closed_at`` (that's G).
- H does NOT classify deliverables (that's I / the declarer).
- H does NOT block on publish failure (DR6).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from typing import Callable, Optional, Protocol

from .a_marker import (
    DeliverableMarker,
    MarkerValidationError,
    save_marker,
)


# ------------------------------------------------------------------
# Errors
# ------------------------------------------------------------------


class PublishError(MarkerValidationError):
    """A non-fatal publish failure surface.

    Per DR6, the close-out flow MUST NOT roll back the marker on
    publish failure. H raises this so G can log and continue.
    """


# ------------------------------------------------------------------
# Protocol
# ------------------------------------------------------------------


class CorpusPublisher(Protocol):
    """The boundary the cost-estimator-api implementation satisfies.

    A real publisher (D1 upsert into ``estimator_corpus``) MAY raise
    any exception. ``publish_with_retry`` catches and converts these
    to ``PublishOutcome.failed=True``.
    """

    def publish(self, marker: DeliverableMarker) -> None:
        ...


# ------------------------------------------------------------------
# Outcome
# ------------------------------------------------------------------


@dataclass(frozen=True)
class PublishOutcome:
    """Result of a single ``publish_with_retry`` call.

    Attributes:
        published_at: ISO 8601 UTC timestamp on success; None on
            failure or skip.
        skipped:      True iff the marker already had a
            ``published_at`` sentinel — i.e. the publish was a no-op
            because it had already succeeded on a prior attempt.
        failed:       True iff the publisher raised; ``error``
            carries the underlying exception.
        error:        The exception raised by the publisher, if any.
    """

    published_at: Optional[str] = None
    skipped: bool = False
    failed: bool = False
    error: Optional[BaseException] = None


# ------------------------------------------------------------------
# Reference publishers
# ------------------------------------------------------------------


@dataclass
class InMemoryCorpusPublisher:
    """A reference publisher that records markers in memory.

    For tests + bootstrap. The real D1 publisher satisfies the
    ``CorpusPublisher`` Protocol the same way.
    """

    published: list[DeliverableMarker] = field(default_factory=list)
    fail_next: bool = False  # test hook: simulate transient failure

    def publish(self, marker: DeliverableMarker) -> None:
        if self.fail_next:
            self.fail_next = False
            raise PublishError(
                f"InMemoryCorpusPublisher.publish: simulated failure "
                f"for {marker.id}"
            )
        self.published.append(marker)


@dataclass
class NoopCorpusPublisher:
    """A publisher that silently accepts everything.

    Useful for the bootstrap wake on which no real publisher has
    been wired yet. Distinguishable from the in-memory one because
    the close-out flow can verify a publish happened by inspecting
    the resulting ``published_at`` sentinel — not the publisher's
    own state.
    """

    def publish(self, marker: DeliverableMarker) -> None:
        return None


# ------------------------------------------------------------------
# The retry / sentinel surface
# ------------------------------------------------------------------


PUBLISHED_AT_KEY = "published_at"


# A small clock injection point so tests can pin time without
# monkeypatching datetime.utcnow.
Clock = Callable[[], datetime]


def _utc_now() -> datetime:
    return datetime.now(tz=timezone.utc)


def _iso(dt: datetime) -> str:
    if dt.tzinfo is None or dt.utcoffset() != timedelta(0):
        raise PublishError(
            "H: published_at requires a UTC datetime; "
            f"got {dt!r}"
        )
    return dt.strftime("%Y-%m-%dT%H:%M:%SZ")


def publish_with_retry(
    marker: DeliverableMarker,
    publisher: CorpusPublisher,
    *,
    now: Clock = _utc_now,
    persist: bool = True,
) -> PublishOutcome:
    """Publish *marker* via *publisher*; tolerate failure (DR6).

    On success: stamps ``extras['published_at']`` with the current
    UTC timestamp and (by default) persists the marker via
    ``a_marker.save_marker``. Returns a successful outcome.

    On failure: catches the exception, returns a failed outcome.
    The marker is NOT modified. The close-out flow (G) MUST log and
    continue.

    On already-published: detected via the ``published_at`` sentinel.
    No call is made to the publisher; returns a skipped outcome with
    the existing sentinel echoed back.

    ``persist=False`` skips the disk write — useful for tests that
    want to assert the sentinel updates without touching the
    deliverables directory.
    """
    existing = marker.extras.get(PUBLISHED_AT_KEY)
    if existing:
        return PublishOutcome(published_at=existing, skipped=True)

    try:
        publisher.publish(marker)
    except BaseException as exc:  # noqa: BLE001 — DR6 swallow boundary
        return PublishOutcome(failed=True, error=exc)

    stamp = _iso(now())
    marker.extras[PUBLISHED_AT_KEY] = stamp
    if persist:
        # The marker came from disk already-minted, so re-saving
        # with minted=True is correct (INV-5 boundary upheld upstream).
        save_marker(marker, minted=True)
    return PublishOutcome(published_at=stamp)


__all__ = [
    "CorpusPublisher",
    "InMemoryCorpusPublisher",
    "NoopCorpusPublisher",
    "PUBLISHED_AT_KEY",
    "PublishError",
    "PublishOutcome",
    "publish_with_retry",
]
