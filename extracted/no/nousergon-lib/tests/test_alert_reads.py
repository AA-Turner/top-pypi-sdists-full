"""Each test names the production failure it prevents. All names and figures are invented."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Callable
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import psycopg2
import pytest
from botocore.exceptions import ClientError, EndpointConnectionError

from nousergon_lib import alert_delivery, alerts_catalog

NOW = datetime(2026, 12, 27, 12, 0, tzinfo=timezone.utc)


class _ListingS3:
    """Answers list_objects_v2 from pages keyed by the continuation token."""

    def __init__(self, pages: dict[str | None, dict[str, object]]) -> None:
        self.pages = pages
        self.tokens: list[str | None] = []

    def list_objects_v2(self, *, Bucket: str, Prefix: str, Delimiter: str = "",
                        **kwargs: object) -> dict[str, object]:
        del Bucket, Prefix, Delimiter
        token = kwargs.get("ContinuationToken")
        if not isinstance(token, str):
            token = None
        if token in self.tokens:
            raise AssertionError(f"page {token!r} was asked for twice")
        self.tokens.append(token)
        return self.pages[token]


def test_list_reads_every_page_and_passes_each_token_on() -> None:
    s3 = _ListingS3({
        None: {"Contents": [{"Key": "k1"}], "CommonPrefixes": [{"Prefix": "p1/"}],
               "IsTruncated": True, "NextContinuationToken": "t1"},
        "t1": {"Contents": [{"Key": "k2"}], "CommonPrefixes": [{"Prefix": "p2/"}],
               "IsTruncated": True, "NextContinuationToken": "t2"},
        "t2": {"Contents": [{"Key": "k3"}], "CommonPrefixes": [{"Prefix": "p3/"}], "IsTruncated": False},
    })
    assert alerts_catalog._list(s3, "bucket", "catalog/") == (
        ["k1", "k2", "k3"], ["p1/", "p2/", "p3/"])
    assert s3.tokens == [None, "t1", "t2"]


def test_list_stops_on_a_page_that_is_not_truncated_even_with_a_token() -> None:
    s3 = _ListingS3({
        None: {"Contents": [{"Key": "k1"}], "CommonPrefixes": [{"Prefix": "p1/"}],
               "IsTruncated": False, "NextContinuationToken": "ignored"},
    })
    assert alerts_catalog._list(s3, "bucket", "catalog/") == (["k1"], ["p1/"])
    assert s3.tokens == [None]


def test_list_stops_on_a_truncated_page_without_a_token() -> None:
    s3 = _ListingS3({
        None: {"Contents": [{"Key": "k1"}], "CommonPrefixes": [{"Prefix": "p1/"}], "IsTruncated": True},
    })
    assert alerts_catalog._list(s3, "bucket", "catalog/") == (["k1"], ["p1/"])
    assert s3.tokens == [None]


class _FoldersS3:
    def __init__(self, pages: dict[str, dict[str, object]], errors: dict[str, Exception] | None = None) -> None:
        self.pages = pages
        self.errors = errors or {}

    def list_objects_v2(self, *, Bucket: str, Prefix: str, Delimiter: str = "",
                        **kwargs: object) -> dict[str, object]:
        del Bucket, Delimiter, kwargs
        if Prefix in self.errors:
            raise self.errors[Prefix]
        return self.pages[Prefix]


def test_run_folders_reads_yesterday_and_today_oldest_first() -> None:
    yesterday = "catalog/dt=2026-12-26/"
    today = "catalog/dt=2026-12-27/"
    y_early = f"{yesterday}2026-12-26T01:00:00Z/"
    y_late = f"{yesterday}2026-12-26T23:00:00Z/"
    t_early = f"{today}2026-12-27T01:00:00Z/"
    s3 = _FoldersS3({
        yesterday: {"CommonPrefixes": [{"Prefix": y_late}, {"Prefix": y_early}]},
        today: {"CommonPrefixes": [{"Prefix": t_early}]},
    })
    assert alerts_catalog.run_folders(s3, "bucket", "catalog/", NOW) == (
        [y_early, y_late, t_early], {})


def test_run_folders_keeps_the_other_day_and_names_the_day_it_could_not_list() -> None:
    yesterday = "catalog/dt=2026-12-26/"
    today = "catalog/dt=2026-12-27/"
    y_key = f"{yesterday}2026-12-26T01:00:00Z/"
    error = ClientError({"Error": {"Code": "AccessDenied", "Message": "secret message"}}, "ListObjectsV2")
    s3 = _FoldersS3({yesterday: {"CommonPrefixes": [{"Prefix": y_key}]}}, {today: error})
    found, failed = alerts_catalog.run_folders(s3, "bucket", "catalog/", NOW)
    assert found == [y_key]
    assert failed == {"2026-12-27": "aws AccessDenied"}


def test_reason_names_the_aws_code_and_connection_type_but_never_the_error_text() -> None:
    secret = "secret-role-and-host"
    client_error = ClientError({"Error": {"Code": "AccessDenied", "Message": f"denied for {secret}"}}, "ListObjectsV2")
    connection_error = EndpointConnectionError(endpoint_url=f"https://{secret}.example")
    assert alerts_catalog.reason(client_error) == "aws AccessDenied"
    assert alerts_catalog.reason(connection_error) == "aws EndpointConnectionError"
    assert secret not in alerts_catalog.reason(client_error) + alerts_catalog.reason(connection_error)


class _EmptyS3:
    def list_objects_v2(self, **_kwargs: object) -> dict[str, object]:
        return {"IsTruncated": False}


def test_measure_without_publish_opens_no_database_and_says_it_loaded_nothing(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setitem(sys.modules, "boto3", SimpleNamespace(client=lambda _name: _EmptyS3()))
    monkeypatch.setenv("DATABASE_URL", "postgresql://must-not-connect")

    def refuse(*_args: object, **_kwargs: object) -> object:
        raise AssertionError("opened the database without --publish")

    monkeypatch.setattr(psycopg2, "connect", refuse)
    options = alerts_catalog.Options(bucket="bucket", prefix="catalog/", check_id="alerts-catalog-load",
                                     stale_after_minutes=180, console_schema="console", publish=False)
    measured = {item.key: item for item in alerts_catalog.measure(options, NOW)}
    assert measured["runs"].state == "ok"
    assert measured["runs"].detail == "nothing loaded: a dry run; 0 run folders"
    assert measured["freshness"].state == "unknown"
    assert measured["freshness"].detail == "not read: a dry run"
    assert "would_read" in capsys.readouterr().out


class _Body:
    def __init__(self, data: bytes) -> None:
        self.data = data

    def read(self) -> bytes:
        return self.data


class _Paginator:
    def __init__(self, s3: _FakeLogS3) -> None:
        self.s3 = s3

    def paginate(self, *, Bucket: str, Prefix: str) -> list[dict[str, object]]:
        del Bucket
        return self.s3.pages(Prefix)


class _FakeLogS3:
    def __init__(self, contents: dict[str, tuple[datetime, bytes]] | None = None, *,
                 land_at_look: int | None = None,
                 landing: Callable[[], tuple[str, datetime, bytes]] | None = None) -> None:
        self.contents = dict(contents or {})
        self.land_at_look = land_at_look
        self.landing = landing
        self.looks = 0
        self.get_calls: list[str] = []

    def get_paginator(self, name: str) -> _Paginator:
        assert name == "list_objects_v2"
        return _Paginator(self)

    def pages(self, prefix: str) -> list[dict[str, object]]:
        self.looks += 1
        if self.looks == self.land_at_look and self.landing is not None:
            key, modified, body = self.landing()
            self.contents[key] = (modified, body)
        items = [{"Key": key, "LastModified": modified}
                 for key, (modified, _body) in self.contents.items() if key.startswith(prefix)]
        return [{"Contents": items}]

    def get_object(self, *, Bucket: str, Key: str) -> dict[str, _Body]:
        del Bucket
        self.get_calls.append(Key)
        return {"Body": _Body(self.contents[Key][1])}


class _Events:
    def __init__(self, state: dict[str, str]) -> None:
        self.state = state

    def put_events(self, *, Entries: list[dict[str, str]]) -> dict[str, object]:
        self.state["detail"] = Entries[0]["Detail"]
        return {"FailedEntryCount": 0}


def _clock(monkeypatch: pytest.MonkeyPatch) -> tuple[list[datetime], list[float]]:
    clock = [NOW]
    sleeps: list[float] = []

    def sleep(seconds: float) -> None:
        sleeps.append(seconds)
        clock[0] += timedelta(seconds=seconds)

    monkeypatch.setattr(alert_delivery, "_now", lambda: clock[0])
    monkeypatch.setattr(alert_delivery, "time", SimpleNamespace(sleep=sleep))
    return clock, sleeps


def test_deliver_reads_a_probe_that_lands_on_the_third_look_as_ok(monkeypatch: pytest.MonkeyPatch) -> None:
    clock, sleeps = _clock(monkeypatch)
    state: dict[str, str] = {"detail": ""}
    events = _Events(state)
    key = f"alerts/dt={NOW.date().isoformat()}/probe"
    s3 = _FakeLogS3(land_at_look=3, landing=lambda: (key, NOW, state["detail"].encode()))
    aws = SimpleNamespace(client=lambda name: s3 if name == "s3" else events)
    result, detail = alert_delivery.deliver(
        aws, bus="example-bus", log=("bucket", "alerts/"), identity="example-host", wait_seconds=45, publish=True)
    assert result == "ok"
    assert detail == "a probe arrived in the alert log within 30 s"
    assert clock[0] - NOW == timedelta(seconds=30)
    assert sleeps == [alert_delivery.POLL_SECONDS, alert_delivery.POLL_SECONDS]
    assert s3.looks == 3


def test_deliver_calls_a_probe_that_never_lands_attention_only_at_the_wait_end(
    monkeypatch: pytest.MonkeyPatch
) -> None:
    clock, sleeps = _clock(monkeypatch)
    events = _Events({"detail": ""})
    s3 = _FakeLogS3()
    aws = SimpleNamespace(client=lambda name: s3 if name == "s3" else events)
    result, detail = alert_delivery.deliver(
        aws, bus="example-bus", log=("bucket", "alerts/"), identity="example-host", wait_seconds=45, publish=True)
    assert result == "attention"
    assert detail == "the bus took the probe, but it is not in the alert log after 45 s"
    assert clock[0] - NOW == timedelta(seconds=45)
    assert sleeps == [alert_delivery.POLL_SECONDS] * 3
    assert s3.looks == 4


def test_log_reads_an_object_once_however_often_the_log_is_looked_at(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(alert_delivery, "_now", lambda: NOW)
    key = f"alerts/dt={NOW.date().isoformat()}/a"
    s3 = _FakeLogS3({key: (NOW, b"nothing here")})
    log = alert_delivery.Log(s3, "bucket", "alerts/", NOW)
    assert not log.holds(b"needle")
    assert not log.holds(b"needle")
    assert s3.get_calls == [key]


def test_log_does_not_read_an_object_older_than_the_allowed_difference(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(alert_delivery, "_now", lambda: NOW)
    key = f"alerts/dt={NOW.date().isoformat()}/old"
    s3 = _FakeLogS3({key: (NOW - alert_delivery.SKEW - timedelta(seconds=1), b"needle")})
    log = alert_delivery.Log(s3, "bucket", "alerts/", NOW)
    assert not log.holds(b"needle")
    assert s3.get_calls == []


def test_log_must_be_an_s3_folder_and_a_bad_value_ends_with_two() -> None:
    with pytest.raises(argparse.ArgumentTypeError):
        alert_delivery._log("not-an-s3-folder")
    with pytest.raises(SystemExit) as raised:
        alert_delivery.main(["--bus", "example-bus", "--log", "not-an-s3-folder", "--identity", "example-host",
                             "--bucket", "bucket", "--cadence-minutes", "180", "--grace-minutes", "30"])
    assert raised.value.code == 2
