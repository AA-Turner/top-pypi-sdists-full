"""timer_days reads a systemd timer and counts its finished runs from the journal.

Every test replaces the host commands with fakes, so no test needs systemd, and each test is named
for the production failure it prevents.
"""

from __future__ import annotations

import re
import sys
from datetime import datetime, timedelta, timezone

import pytest

from nousergon_lib import success_share
from nousergon_lib.success_share import Counts

T0 = datetime(2030, 3, 1, tzinfo=timezone.utc)
MINUTE, HOUR, DAY = timedelta(minutes=1), timedelta(hours=1), timedelta(days=1)
D = [T0.date() + timedelta(days=step) for step in range(9)]
WEEKDAYS = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
SPAN_UNITS = {"us": timedelta(microseconds=1), "ms": timedelta(milliseconds=1), "s": timedelta(seconds=1),
              "min": timedelta(minutes=1), "h": timedelta(hours=1), "d": timedelta(days=1)}


def _parse_span(text: str) -> timedelta:
    if text == "0":
        return timedelta(0)
    found = re.fullmatch(r"(\d+)([a-z]+)", text)
    if found is None:
        raise AssertionError(text)
    return int(found[1]) * SPAN_UNITS[found[2]]


class FakeHost:
    """The host commands timer_days calls, answered from what a test declares."""

    def __init__(self) -> None:
        self.begins: datetime | None = T0
        self.shown = ""
        self.entries: list[dict[str, object]] = []
        self.boot = "b1"
        self.calendars: dict[str, list[datetime]] = {}
        self.bad_spans: set[str] = set()

    def command(self, *argv: str) -> str:
        if argv[0] == "systemctl":
            return self.shown
        if argv[:2] == ("systemd-analyze", "timespan"):
            return self.timespan(argv[2])
        if argv[:2] == ("systemd-analyze", "calendar"):
            iterations = int(argv[2].split("=", 1)[1])
            base = datetime.strptime(argv[3].split("=", 1)[1].removesuffix(" UTC"), "%Y-%m-%d %H:%M:%S")
            return self.calendar(argv[4], base.replace(tzinfo=timezone.utc), iterations)
        raise AssertionError(f"unexpected command: {argv!r}")

    def timespan(self, text: str) -> str:
        if text in self.bad_spans:
            return f"Original: {text}\n   Human: {text}\n"
        microseconds = _parse_span(text) // timedelta(microseconds=1)
        return f"Original: {text}\n      μs: {microseconds}\n   Human: {text}\n"

    def calendar(self, expression: str, base: datetime, iterations: int) -> str:
        times = [moment for moment in self.calendars.get(expression, []) if moment > base][:iterations]
        lines = [f"Normalized form: {expression}"]
        for index, moment in enumerate(times):
            label = "Next elapse" if index == 0 else f"Iteration #{index + 1}"
            lines.append(f"{label}: {WEEKDAYS[moment.weekday()]} {moment:%Y-%m-%d %H:%M:%S} UTC")
        return "\n".join(lines) + "\n"


@pytest.fixture
def host(monkeypatch: pytest.MonkeyPatch) -> FakeHost:
    fake = FakeHost()
    monkeypatch.setattr(success_share, "_command", fake.command)
    monkeypatch.setattr(success_share, "_journal", lambda *match: fake.entries)
    monkeypatch.setattr(success_share, "_journal_begins", lambda: fake.begins)
    monkeypatch.setattr(success_share, "_boot", lambda: fake.boot)
    return fake


def shown(*, calendar: tuple[str, ...] = (), monotonic: tuple[tuple[str, str], ...] = (),
          load: str = "loaded", unit: str | None = "a.service",
          accuracy: str | None = "0", delay: str | None = "0") -> str:
    lines = [f"LoadState={load}"]
    if unit is not None:
        lines.append(f"Unit={unit}")
    lines += [f"TimersCalendar={{ OnCalendar={expression} ; next_elapse=0 }}" for expression in calendar]
    lines += [f"TimersMonotonic={{ {kind}USec={text} ; next_elapse=0 }}" for kind, text in monotonic]
    if accuracy is not None:
        lines.append(f"AccuracyUSec={accuracy}")
    if delay is not None:
        lines.append(f"RandomizedDelayUSec={delay}")
    return "\n".join(lines) + "\n"


def entry(seconds: int, kind: str | None, run_id: str = "r1", **fields: object) -> dict[str, object]:
    stamp = str(int((T0 + timedelta(seconds=seconds)).timestamp() * 1e6))
    return {"__REALTIME_TIMESTAMP": stamp, "MESSAGE_ID": kind, "INVOCATION_ID": run_id, "_BOOT_ID": "b1", **fields}


def run(start: timedelta, outcome: str = "good", run_id: str = "r1") -> list[dict[str, object]]:
    seconds = int(start.total_seconds())
    begun = entry(seconds, success_share.STARTING, run_id)
    if outcome == "good":
        ended = entry(seconds + 5, success_share.SUCCEEDED, run_id)
    elif outcome == "bad":
        ended = entry(seconds + 5, success_share.FAILED, run_id, UNIT_RESULT="exit-code")
    else:
        raise AssertionError(outcome)
    return [begun, ended]


# ── calendar and interval timers ──


def test_a_calendar_timer_counts_each_day_and_ignores_the_day_before(host: FakeHost) -> None:
    start, end = T0, T0 + 2 * DAY
    expression = "*-*-* 06:00:00"
    host.begins = start
    host.shown = shown(calendar=(expression,))
    host.calendars[expression] = [T0 + timedelta(days=day, hours=6) for day in range(30)]
    host.entries = [
        *run(timedelta(days=-1, hours=6), "bad", "r0"),
        *run(timedelta(days=0, hours=6), "good", "r1"),
        *run(timedelta(days=1, hours=6), "good", "r2"),
    ]
    schedule, days = success_share.timer_days("a.timer", False, start, end, end)
    assert schedule == expression
    assert days == {D[0]: Counts(due=1, good=1), D[1]: Counts(due=1, good=1)}


def test_two_calendar_lines_are_both_used_and_a_shared_moment_counts_once(host: FakeHost) -> None:
    start, end = T0, T0 + DAY
    daily, twice = "*-*-* 06:00:00", "*-*-* 06:00,18:00:00"
    host.begins = start
    host.shown = shown(calendar=(daily, twice))
    host.calendars[daily] = [T0 + timedelta(days=day, hours=6) for day in range(10)]
    host.calendars[twice] = [T0 + timedelta(days=day, hours=hour) for day in range(10) for hour in (6, 18)]
    host.entries = [*run(timedelta(hours=6), "good", "r1"), *run(timedelta(hours=18), "good", "r2")]
    schedule, days = success_share.timer_days("a.timer", False, start, end, end)
    assert schedule == f"{twice}; {daily}"
    assert days == {D[0]: Counts(due=2, good=2)}


def test_a_dense_calendar_is_read_past_the_first_sixteen(host: FakeHost) -> None:
    expression = "*-*-* *:00:00"
    host.calendars[expression] = [T0 + step * HOUR for step in range(72)]
    due = success_share._due_times(expression, T0, T0 + 2 * DAY)
    assert due == [T0 + step * HOUR for step in range(48)]


def test_a_calendar_that_ends_before_the_last_day_is_an_error(host: FakeHost) -> None:
    expression = "*-*-* 06:00:00"
    host.calendars[expression] = [T0 + 6 * HOUR]
    with pytest.raises(ValueError, match="calendar ends"):
        success_share._due_times(expression, T0, T0 + 2 * DAY)


@pytest.mark.parametrize(("kind", "from_end"), [("OnUnitActive", False), ("OnUnitInactive", True)])
def test_an_interval_timer_gives_its_text_and_counts(host: FakeHost, kind: str, from_end: bool) -> None:
    start, end = T0, T0 + DAY
    host.begins = start
    host.shown = shown(monotonic=((kind, "6h"),))
    host.entries = run(HOUR, "good", "r1")
    schedule, days = success_share.timer_days("a.timer", False, start, end, end)
    assert schedule == f"{kind}=6h"
    assert days == {D[0]: Counts(due=4, good=1)}


def _hours(span: timedelta) -> str:
    return f"{int(span // HOUR)}h"


def test_an_interval_of_exactly_the_maximum_is_accepted(host: FakeHost) -> None:
    start, end = T0, T0 + DAY
    text = _hours(success_share.MAX_INTERVAL)
    host.begins = start
    host.shown = shown(monotonic=(("OnUnitActive", text),))
    host.entries = []
    schedule, days = success_share.timer_days("a.timer", False, start, end, end)
    assert schedule == f"OnUnitActive={text}"
    assert days == {D[0]: Counts(due=int(DAY // success_share.MAX_INTERVAL))}


def test_an_occasion_on_the_day_in_progress_is_not_counted(host: FakeHost) -> None:
    start, end, now = T0, T0 + DAY, T0 + DAY + 12 * HOUR
    expression = "*-*-* 06:00:00"
    host.begins = start
    host.shown = shown(calendar=(expression,))
    host.calendars[expression] = [T0 + timedelta(days=day, hours=6) for day in range(30)]
    host.entries = [*run(timedelta(hours=6), "good", "r1"), *run(timedelta(days=1, hours=6), "good", "r2")]
    _, days = success_share.timer_days("a.timer", False, start, end, now)
    assert days == {D[0]: Counts(due=1, good=1)}


# ── refusals ──


def test_a_journal_that_cannot_be_read_is_an_error(host: FakeHost) -> None:
    host.begins = None
    host.shown = shown(calendar=("*-*-* 06:00:00",))
    with pytest.raises(ValueError, match="journal holds none"):
        success_share.timer_days("a.timer", False, T0, T0 + DAY, T0 + DAY)


def test_a_journal_that_begins_after_the_days_read_is_an_error_and_not_a_quiet_week(host: FakeHost) -> None:
    host.begins = T0 + DAY
    host.shown = shown(calendar=("*-*-* 06:00:00",))
    with pytest.raises(ValueError, match="journal holds none"):
        success_share.timer_days("a.timer", False, T0, T0 + DAY, T0 + 2 * DAY)


@pytest.mark.parametrize("schedule", [{"calendar": ("hourly",)}, {"monotonic": (("OnUnitActive", "1h"),)}])
def test_the_first_day_of_a_new_disk_does_not_stay_unmeasured_for_the_whole_window(host: FakeHost, schedule: dict) -> None:
    host.begins = T0 + DAY + 12 * HOUR + 10 * MINUTE  # the first timer starts two hours later, once its product is installed
    host.shown = shown(**schedule)
    host.calendars["hourly"] = [T0 + hour * HOUR for hour in range(24 * 9)]
    host.entries = [part for hour in range(38, 48) if hour != 40 for part in run(hour * HOUR + timedelta(seconds=5), "good", f"r{hour}")]
    _, days = success_share.timer_days("a.timer", False, T0, T0 + 2 * DAY, T0 + 2 * DAY)
    assert days == {D[1]: Counts(due=10, good=9, whole=False)}


@pytest.mark.parametrize("schedule", [{"calendar": ("hourly",)}, {"monotonic": (("OnUnitActive", "1h"),)}])
def test_starts_missing_after_the_journals_first_day_are_not_hidden_by_a_late_first_run(host: FakeHost, schedule: dict) -> None:
    host.begins = T0 + 12 * HOUR
    host.shown = shown(**schedule)
    host.calendars["hourly"] = [T0 + hour * HOUR for hour in range(24 * 9)]
    host.entries = [part for hour in range(36, 48) for part in run(hour * HOUR + timedelta(seconds=5), "good", f"r{hour}")]
    _, days = success_share.timer_days("a.timer", False, T0, T0 + 2 * DAY, T0 + 2 * DAY)
    assert days == {D[0]: Counts(due=12, whole=False), D[1]: Counts(due=24, good=12)}


def test_a_timer_that_never_starts_on_a_new_disk_is_missing_from_the_first_hour(host: FakeHost) -> None:
    host.begins = T0 + 12 * HOUR
    host.shown = shown(calendar=("hourly",))
    host.calendars["hourly"] = [T0 + hour * HOUR for hour in range(24 * 9)]
    assert success_share.timer_days("a.timer", False, T0, T0 + DAY, T0 + DAY)[1] == {D[0]: Counts(due=12, whole=False)}


@pytest.mark.parametrize(("load", "unit"), [("masked", "a.service"), ("loaded", None)], ids=["not-loaded", "no-unit"])
def test_an_unloaded_timer_or_a_missing_unit_is_an_error(host: FakeHost, load: str, unit: str | None) -> None:
    expression = "*-*-* 06:00:00"
    host.begins = T0
    host.shown = shown(calendar=(expression,), load=load, unit=unit)
    host.calendars[expression] = [T0 + timedelta(days=day, hours=6) for day in range(30)]
    host.entries = []
    with pytest.raises(ValueError, match="timer is not loaded"):
        success_share.timer_days("a.timer", False, T0, T0 + DAY, T0 + DAY)


def test_a_timer_with_no_repeating_schedule_is_an_error(host: FakeHost) -> None:
    host.begins = T0
    host.shown = shown()
    with pytest.raises(ValueError, match="no repeating schedule"):
        success_share.timer_days("a.timer", False, T0, T0 + DAY, T0 + DAY)


def test_a_timer_with_both_a_calendar_and_an_interval_is_an_error(host: FakeHost) -> None:
    expression = "*-*-* 06:00:00"
    host.begins = T0
    host.shown = shown(calendar=(expression,), monotonic=(("OnUnitActive", "6h"),))
    host.calendars[expression] = [T0 + timedelta(days=day, hours=6) for day in range(30)]
    host.entries = []
    with pytest.raises(ValueError, match="no repeating schedule, or both kinds"):
        success_share.timer_days("a.timer", False, T0, T0 + DAY, T0 + DAY)


def test_two_intervals_are_an_error(host: FakeHost) -> None:
    host.begins = T0
    host.shown = shown(monotonic=(("OnUnitActive", "6h"), ("OnUnitInactive", "6h")))
    with pytest.raises(ValueError, match="more than one interval"):
        success_share.timer_days("a.timer", False, T0, T0 + DAY, T0 + DAY)


@pytest.mark.parametrize(("accuracy", "delay"), [("0", None), (None, "0")], ids=["no-delay", "no-accuracy"])
def test_an_interval_without_its_accuracy_or_delay_is_an_error(
    host: FakeHost, accuracy: str | None, delay: str | None
) -> None:
    host.begins = T0
    host.shown = shown(monotonic=(("OnUnitActive", "6h"),), accuracy=accuracy, delay=delay)
    with pytest.raises(ValueError, match="no accuracy and delay"):
        success_share.timer_days("a.timer", False, T0, T0 + DAY, T0 + DAY)


@pytest.mark.parametrize("offset", [timedelta(0), HOUR], ids=["zero", "over-max"])
def test_an_interval_of_zero_or_over_the_maximum_is_an_error(host: FakeHost, offset: timedelta) -> None:
    text = "0" if offset == timedelta(0) else _hours(success_share.MAX_INTERVAL + offset)
    host.begins = T0
    host.shown = shown(monotonic=(("OnUnitActive", text),))
    with pytest.raises(ValueError, match="interval of zero or over"):
        success_share.timer_days("a.timer", False, T0, T0 + DAY, T0 + DAY)


def test_a_timespan_without_a_number_is_an_error(host: FakeHost) -> None:
    host.bad_spans.add("6h")
    with pytest.raises(ValueError, match="time span"):
        success_share._span("6h")


def test_a_failed_command_reports_only_its_name_and_status() -> None:
    script = "import sys; sys.stderr.write('secret token'); sys.exit(1)"
    with pytest.raises(RuntimeError) as caught:
        success_share._command(sys.executable, "-c", script)
    assert str(caught.value) == f"{sys.executable} exited 1"
