"""Unit coverage for the client half of the retryable-error contract.

The server signals a transient condition three ways in one answer — a 503, a
``Retry-After`` header, and ``retryable: true`` in the body — and emits the body
field *only* when it is true. So the rule pinned here is "retry iff it is
exactly true", plus a status fallback for proxies and older servers that never
learn the field.
"""

from __future__ import annotations

import httpx

from cmpnd import retry


def _resp(status: int, *, body: dict | None = None, headers: dict | None = None) -> httpx.Response:
    return httpx.Response(status, json=body if body is not None else {"error": "boom"}, headers=headers or {})


class TestClassification:
    def test_retryable_true_is_honoured_on_any_status(self):
        # The body field is the primary signal, so the client isn't pinned to a
        # status list the server may outgrow.
        assert retry.is_retryable(_resp(500, body={"error": "insert failed", "retryable": True}))
        assert retry.is_retryable(_resp(507, body={"retryable": True}))

    def test_absence_of_the_field_is_not_retryable(self):
        assert not retry.is_retryable(_resp(500, body={"error": "boom"}))
        assert not retry.is_retryable(_resp(400))
        assert not retry.is_retryable(_resp(404))
        assert not retry.is_retryable(_resp(422))
        assert not retry.is_retryable(_resp(429))

    def test_explicit_false_is_not_retryable(self):
        assert not retry.is_retryable(_resp(500, body={"retryable": False}))

    def test_gateway_statuses_are_retryable_without_the_field(self):
        for code in (502, 503, 504):
            assert retry.is_retryable(_resp(code)), code

    def test_non_json_body_falls_back_to_the_status(self):
        assert retry.is_retryable(httpx.Response(503, text="<html>gateway</html>"))
        assert not retry.is_retryable(httpx.Response(500, text="<html>oops</html>"))


class TestRetryAfter:
    def test_header_is_preferred_over_the_body(self):
        r = _resp(503, body={"retryable": True, "retry_after": 5}, headers={"Retry-After": "7"})
        assert retry.retry_after_seconds(r) == 7.0

    def test_body_is_the_fallback_when_headers_are_stripped(self):
        r = _resp(503, body={"retryable": True, "retry_after": 5})
        assert retry.retry_after_seconds(r) == 5.0

    def test_absent_hint_is_none(self):
        assert retry.retry_after_seconds(_resp(503)) is None

    def test_unparseable_hint_is_ignored(self):
        # The contract sends seconds; an HTTP-date form (or junk) is not a
        # number we can act on, and guessing is worse than backing off normally.
        assert retry.retry_after_seconds(_resp(503, headers={"Retry-After": "Fri, 31 Dec 1999 23:59:59 GMT"})) is None


class TestSchedule:
    def test_budget_spans_the_measured_window(self):
        """Even at the low end of its jitter, the schedule covers ~60s of wall
        clock — the floor set by the longest transient window we've measured."""
        floor = sum(min(retry.delay_for(i) for _ in range(64)) for i in range(retry.MAX_ATTEMPTS - 1))
        assert floor >= 60.0, floor

    def test_every_delay_is_capped(self):
        for i in range(retry.MAX_ATTEMPTS + 4):
            assert retry.delay_for(i) <= retry.MAX_DELAY_SECONDS

    def test_delays_are_jittered(self):
        # N exporters retrying in lockstep would re-converge on the recovering
        # server; the jitter is what spreads them.
        assert len({retry.delay_for(3) for _ in range(32)}) > 1

    def test_retry_after_raises_an_early_delay_and_is_capped(self):
        assert retry.delay_for(0, _resp(503, headers={"Retry-After": "5"})) == 5.0
        assert retry.delay_for(0, _resp(503, headers={"Retry-After": "3600"})) == retry.MAX_DELAY_SECONDS


class TestTally:
    def test_describes_count_elapsed_and_mix(self):
        tally = retry.TransientTally()
        tally.record("503", at=1.0, sample='{"error": "insert failed", "retryable": true}')
        tally.record("503", at=40.0)
        tally.record("ConnectError", at=64.0)

        described = tally.describe(64.0)
        assert "3 transient responses over 63" in described
        assert "503=2" in described
        assert "ConnectError=1" in described
        assert "insert failed" in tally.sample

    def test_one_blip_reads_as_singular(self):
        tally = retry.TransientTally()
        tally.record("503", at=0.0)
        assert "1 transient response over" in tally.describe(2.0)

    def test_exhausts_on_attempt_count(self):
        tally = retry.TransientTally()
        for _ in range(retry.MAX_ATTEMPTS):
            tally.record("503", at=0.0)
        assert tally.exhausted(0.0)

    def test_exhausts_on_elapsed_window(self):
        tally = retry.TransientTally()
        tally.record("503", at=0.0)
        assert not tally.exhausted(retry.BUDGET_SECONDS - 1)
        assert tally.exhausted(retry.BUDGET_SECONDS)
