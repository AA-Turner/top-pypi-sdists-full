"""One optimization run's record rows, streamed to serve as the producer writes them.

``POST /api/v1/optimizations/{id}/iterations`` takes pieces of rows numbered from a
sequence, each naming the record attempt that wrote them, and answers the sequence the
next row takes (docs/ingest-protocol.md, "The run record streams in pieces"). A piece
serve already holds is a no-op there, so a piece whose answer was lost is sent again
without asking first.

The stream keeps every row the producer appended, not only the ones serve has not
acknowledged, so a serve that holds fewer rows than this side sent (a 409 naming the
sequence it expects) gets every row from that sequence again and the record never has
a hole. One sender thread sends one piece at a time, oldest rows first, and the
producer never waits on it except in ``flush``.

The sender stops for good when the producer closes the stream at the run's end, when
the run settled or is paused (a 409 whose ``code`` says so, logged at INFO with the
run's status), when serve says the run takes no more rows (404, 401), when
another attempt holds the record (410), when serve has no record route (405, which
sets ``unsupported`` so the producer sends its rows in the settle instead), and when a
serve that stays unreachable outlasts the transport's retry budget. A row serve
refuses outright (any other 4xx) is found by sending the piece's rows one at a time,
and dropped, so the rest still reach serve.
"""

from __future__ import annotations

import json
import logging
import threading
from collections.abc import Callable
from typing import Any

import httpx

from .run_closed import closed_run_status

logger = logging.getLogger(__name__)

# How much one piece carries, at least one row: far below serve's body limit.
PIECE_BYTES = 1 << 20

# Sends one piece (attempt, sequence, rows) and returns the sequence serve says the
# next row takes. Raises httpx.HTTPStatusError for a refusal, and anything else when
# serve could not be reached within the transport's retry budget.
PostPiece = Callable[[int, int, list[dict[str, Any]]], int]


class RecordStream:
    """The streamed rows of one run's record, for one record attempt."""

    def __init__(self, post: PostPiece, *, attempt: int, next_sequence: int, piece_bytes: int = PIECE_BYTES):
        self.attempt = int(attempt)
        self.unsupported = False
        self._post = post
        self._piece_bytes = piece_bytes
        self._cond = threading.Condition()
        # _rows[i] takes sequence _base + i; serve holds rows up to _acked.
        self._rows: list[dict[str, Any]] = []
        self._base = int(next_sequence)
        self._acked = int(next_sequence)
        self._single = False
        self._stopped: str | None = None
        self._thread: threading.Thread | None = None

    def append(self, row: dict[str, Any]) -> None:
        """Hand one row to the stream. Never blocks on the network."""
        with self._cond:
            if self._stopped is not None:
                return
            self._rows.append(row)
            if self._thread is None:
                self._thread = threading.Thread(target=self._send, name="cmpnd-record-stream", daemon=True)
                self._thread.start()
            self._cond.notify_all()

    def next_sequence(self) -> int:
        """The sequence serve holds rows up to, as far as this side knows."""
        with self._cond:
            return self._acked

    def written(self) -> int:
        """The sequence the next appended row takes: every row appended so far, sent or not."""
        with self._cond:
            return self._base + len(self._rows)

    def flush(self, timeout: float | None) -> bool:
        """Wait until serve holds every row appended, or the stream stopped. True when serve holds them."""
        with self._cond:
            self._cond.wait_for(lambda: self._stopped is not None or self._caught_up(), timeout)
            return self._caught_up()

    def close(self, timeout: float | None = None) -> None:
        """Stop the sender and wait up to ``timeout`` for it to exit, releasing the rows.

        The run's end calls it once serve holds every row it will get (``flush``). A piece
        on the wire when it is called still applies its answer before the sender exits.
        """
        with self._cond:
            if self._stopped is None:
                self._stop("the stream was closed")
            self._cond.notify_all()
            thread = self._thread
        if thread is not None and thread is not threading.current_thread():
            thread.join(timeout)

    @property
    def stopped(self) -> str | None:
        """Why serve takes no more rows from this stream, or None while it does."""
        with self._cond:
            return self._stopped

    def _caught_up(self) -> bool:
        return self._acked >= self._base + len(self._rows)

    def _take(self) -> tuple[int, list[dict[str, Any]]]:
        """The next piece: the oldest rows serve does not hold, up to the piece size, at least one."""
        start = self._acked - self._base
        piece: list[dict[str, Any]] = []
        size = 0
        for row in self._rows[start:]:
            size += len(json.dumps(row, default=str))
            if piece and (size > self._piece_bytes or self._single):
                break
            piece.append(row)
        return self._acked, piece

    def _send(self) -> None:
        while True:
            with self._cond:
                self._cond.wait_for(lambda: self._stopped is not None or not self._caught_up())
                if self._stopped is not None:
                    return
                sequence, piece = self._take()
            try:
                answer: int | Exception = self._post(self.attempt, sequence, piece)
            except Exception as e:
                answer = e
            with self._cond:
                try:
                    self._answer(sequence, piece, answer)
                except Exception as e:
                    # A sender that died here would leave flush waiting on a stream
                    # nothing stops, so the stream stops instead.
                    self._stop(f"the record sender failed ({e!r})")
                    self._cond.notify_all()
                    return
                self._cond.notify_all()

    def _answer(self, sequence: int, piece: list[dict[str, Any]], answer: int | Exception) -> None:
        """Apply serve's answer to one piece. Called with the lock held."""
        if isinstance(answer, int):
            self._single = False
            self._adopt(answer)
            return
        response = answer.response if isinstance(answer, httpx.HTTPStatusError) else None
        status = response.status_code if response is not None else None
        if status == 409 and response is not None:
            closed = closed_run_status(response)
            if closed is not None:
                # A cancel settles the run while its last rows are in flight: the
                # normal end of a cancelled run's record, so INFO, and nothing resends.
                self._stopped = f"the run is {closed} and takes no more record rows"
                logger.info("cmpnd: %s; stopped sending them", self._stopped)
                return
            expected = expected_sequence(response)
            if expected is not None:
                logger.warning(
                    "cmpnd: serve holds this run's record rows up to sequence %d, not %d; sending from there",
                    expected,
                    sequence,
                )
                if expected < self._base:
                    # Rows an earlier attempt or process sent are missing, and nothing
                    # here holds them; this attempt's rows continue after what serve holds.
                    self._base = expected
                self._acked = expected
                return
        if status == 405:
            self.unsupported = True
            self._stop("serve has no route for streamed record rows")
            return
        if status in (401, 404):
            self._stop(f"serve takes no more record rows for this run ({status})")
            return
        if status == 410:
            self._stop("another attempt holds this run's record now")
            return
        if status is not None and 400 <= status < 500:
            if len(piece) > 1:
                self._single = True
                return
            logger.error("cmpnd: serve refused record row %d, so the run's record lacks it (%s)", sequence, answer)
            del self._rows[sequence - self._base]
            self._single = False
            return
        self._stop(f"serve could not be reached ({answer})")

    def _adopt(self, next_sequence: int) -> None:
        """Move the acknowledged position to serve's next sequence."""
        if next_sequence > self._base + len(self._rows):
            # serve holds rows this side never sent; the rows held here are behind them.
            self._base = next_sequence - len(self._rows)
        self._acked = max(next_sequence, self._base)

    def _stop(self, why: str) -> None:
        unsent = self._base + len(self._rows) - self._acked
        if unsent:
            logger.warning("cmpnd: %s; %d record rows are not on serve", why, unsent)
        self._stopped = why


def expected_sequence(response: httpx.Response) -> int | None:
    """The sequence a 409 says serve holds rows up to."""
    try:
        expected = response.json().get("expected_sequence")
    except (ValueError, AttributeError):
        return None
    if isinstance(expected, bool) or not isinstance(expected, int) or expected < 0:
        return None
    return expected
