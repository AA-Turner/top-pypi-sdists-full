"""New work starts on a subscription only while its use is below its line, and never when that can't be told."""
from __future__ import annotations

import asyncio
import io
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import pytest

from krepis.router_host.plan_line import PlanLine
from krepis.router_host.settings import PlanUsage

START = datetime(2030, 1, 7, 4, tzinfo=timezone.utc)
LIMITS = "write = ['a']\n[x-usage-line]\npercent = 98\nhours = 153\n"


def _record(used: float | None, *, written: datetime, start: datetime = START) -> bytes:
    return json.dumps({"utc": written.isoformat(), "reason": None, "weekly": used is not None and {
        "used_percent": used, "week_start": start.isoformat(), "resets_at": (start + timedelta(days=7)).isoformat()}}).encode()


class Store:
    def __init__(self, *bodies: bytes | None) -> None:
        self.bodies, self.asked = list(bodies), 0

    def get_object(self, *, Bucket: str, Key: str) -> dict[str, Any]:
        assert (Bucket, Key) == ("example", "plan/current.json")
        self.asked += 1
        body = self.bodies.pop(0) if len(self.bodies) > 1 else self.bodies[0]
        if body is None:
            raise OSError("no such object")
        return {"Body": io.BytesIO(body)}


METER = "check_id: plan\nrecord: s3:" + "//example/plan/current.json\n"


def _line(folder: Path, store: Store, now: datetime, limits: str | None = LIMITS, meter: str | None = METER) -> PlanLine:
    file = folder / "models.conf"
    if limits is not None:
        file.write_text(limits, encoding="utf-8")
    settings = folder / "plan.yaml"
    if meter is not None:
        settings.write_text(meter, encoding="utf-8")
    usage = PlanUsage(limits=str(file), meters={"claude-plan": str(settings)})
    return PlanLine(usage, lambda: store, lambda: now)


def _said(line: PlanLine) -> dict[str, object]:
    name, value = line.header()
    assert name == b"krepis-plan-usage"
    return json.loads(value)["claude-plan"]


@pytest.mark.parametrize(("used", "hours", "said"), [
    (0, 0, {"open": True}),
    (49, 76.6, {"open": True}),
    (49, 76, {"open": False, "resets_at": "2030-01-10T08:30:00Z"}),  # 49% is due 76.5 hours after the week began
    (97.9, 160, {"open": True}),
    (98, 160, {"open": False, "resets_at": "2030-01-14T04:00:00Z"}),
    (100, 153, {"open": False, "resets_at": "2030-01-14T04:00:00Z"}),
    (0, 168, {"open": False, "resets_at": "2030-01-14T05:00:00Z"}),  # the week is over and the meter has not seen the new one yet
    (0, 169, {"open": None}),  # nor an hour later
    (0, -1, {"open": None}),
], ids=["a new week", "below the line", "above it", "the line's end", "at the limit", "past the limit", "next week", "a meter that misses it", "before"])
def test_new_work_waits_until_the_line_reaches_the_use(tmp_path: Path, used: float, hours: float, said: object) -> None:
    now = START + timedelta(hours=hours)
    assert _said(_line(tmp_path, Store(_record(used, written=now)), now)) == said


@pytest.mark.parametrize(("body", "limits"), [
    (None, LIMITS), (b"{", LIMITS), (_record(None, written=START), LIMITS),
    (_record(0, written=START - timedelta(hours=5)), LIMITS),
    (_record(0, written=START + timedelta(hours=1)), None),
    (_record(0, written=START + timedelta(hours=1)), "write = ['a']"),
    (_record(0, written=START + timedelta(hours=1)), LIMITS.replace("98", "980")),
], ids=["no record", "half a record", "a meter that failed", "an old record", "no limits file", "no line in it", "a wrong line"])
def test_no_work_starts_when_the_use_or_the_line_is_unknown(tmp_path: Path, body: bytes | None, limits: str | None) -> None:
    assert _said(_line(tmp_path, Store(body), START + timedelta(hours=2), limits)) == {"open": None}


@pytest.mark.parametrize("meter", [None, "check_id: plan", "record: plan/current.json"], ids=["no settings", "no record", "no object"])
def test_no_work_starts_when_the_meter_does_not_say_where_it_writes(tmp_path: Path, meter: str | None) -> None:
    now = START + timedelta(hours=2)
    store = Store(_record(0, written=now))
    assert (_said(_line(tmp_path, store, now, meter=meter)), store.asked) == ({"open": None}, 0)


def test_a_record_that_its_meter_moves_is_read_at_its_new_place(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    clock, now = [1000.0], START + timedelta(hours=2)
    monkeypatch.setattr("krepis.router_host.plan_line.time.monotonic", lambda: clock[0])
    store = Store(_record(0, written=now))
    line = _line(tmp_path, store, now, meter=METER.replace("plan/current", "old/current"))
    monkeypatch.setattr(store, "get_object", lambda **at: Store.get_object(store, **at) if at["Key"].startswith("plan") else {})
    assert _said(line) == {"open": None}
    (tmp_path / "plan.yaml").write_text(METER, encoding="utf-8")
    clock[0] += 31
    assert _said(line) == {"open": True}


def test_a_record_is_kept_for_minutes_and_a_failure_for_seconds(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    clock = [1000.0]
    monkeypatch.setattr("krepis.router_host.plan_line.time.monotonic", lambda: clock[0])
    store = Store(None, _record(1, written=START + timedelta(hours=2)))
    line = _line(tmp_path, store, START + timedelta(hours=2))
    seen = []
    for clock[0] in (1000.0, 1029.0, 1031.0, 1330.0, 1332.0):
        seen.append((_said(line)["open"], store.asked))
    assert seen == [(None, 1), (None, 1), (True, 2), (True, 2), (True, 3)]


@pytest.mark.parametrize(("written", "hours", "limits", "outcome"), [
    (0, 7, LIMITS, "stale"), (169, 169, LIMITS, "another_week"), (2, 2, "", "failed")])
def test_what_is_wrong_is_logged_once_for_each_read_and_not_for_each_request(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str],
        written: int, hours: int, limits: str, outcome: str) -> None:
    clock = [1000.0]
    monkeypatch.setattr("krepis.router_host.plan_line.time.monotonic", lambda: clock[0])
    line = _line(tmp_path, Store(_record(0, written=START + timedelta(hours=written))), START + timedelta(hours=hours), limits)
    for clock[0] in (1000.0, 1001.0, 1029.0, 1301.0):
        assert _said(line) == {"open": None}
    assert [json.loads(row)["outcome"] for row in capsys.readouterr().err.splitlines()] == [outcome] * 2


@pytest.mark.parametrize(("path", "status", "told"), [("/v1/models", 200, True), ("/v1/models", 401, False), ("/v1/model/info", 200, False)])
def test_the_model_list_says_it_to_a_caller_that_was_let_in(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, path: str, status: int, told: bool) -> None:
    pytest.importorskip("litellm")
    from krepis.router_host import request_scan

    now = START + timedelta(hours=2)
    monkeypatch.setattr(request_scan, "LINE", _line(tmp_path, Store(_record(1, written=now)), now))
    sent: list[Any] = []

    async def app(_scope: object, _receive: object, send: Any) -> None:
        await send({"type": "http.response.start", "status": status, "headers": [(b"a", b"b")]})
        await send({"type": "http.response.body", "body": b"{}"})

    async def send(message: Any) -> None:
        sent.append(message)

    scope: Any = {"type": "http", "method": "GET", "path": path, "headers": []}
    asyncio.run(request_scan._Gate(app)(scope, None, send))  # type: ignore[arg-type]
    assert sent[0]["headers"] == [(b"a", b"b"), *([(b"krepis-plan-usage", b'{"claude-plan": {"open": true}}')] if told else [])]
