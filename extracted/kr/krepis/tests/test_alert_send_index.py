"""The S3 send-index: where it is read, when it is read again, and a broken one's fallback."""

from __future__ import annotations

import json
from collections.abc import Iterator
from io import BytesIO

import boto3
import pytest

from krepis import alert_send

pytestmark = pytest.mark.send_gate


class _FakeS3:
    def __init__(self) -> None:
        self.documents: dict[tuple[str, str], object] = {}
        self.client_calls: list[str] = []
        self.get_calls: list[tuple[str, str]] = []
        self.fail = False

    def client(self, service: str, **_: object) -> _FakeS3:
        self.client_calls.append(service)
        return self

    def get_object(self, *, Bucket: str, Key: str) -> dict[str, object]:  # noqa: N803
        self.get_calls.append((Bucket, Key))
        if self.fail:
            raise RuntimeError("s3 down")
        return {"Body": BytesIO(json.dumps(self.documents[(Bucket, Key)]).encode())}


def _doc(kinds: object) -> dict[str, object]:
    return {"schema_version": 1, "kinds": kinds}


@pytest.fixture(autouse=True)
def s3(monkeypatch: pytest.MonkeyPatch) -> Iterator[_FakeS3]:
    fake = _FakeS3()
    monkeypatch.setattr(boto3, "client", fake.client)
    alert_send._cache.update(at=None, kinds=None, address=None)
    yield fake
    alert_send._cache.update(at=None, kinds=None, address=None)


@pytest.fixture(autouse=True)
def clock(monkeypatch: pytest.MonkeyPatch) -> list[float]:
    now = [1000.0]
    monkeypatch.setattr(alert_send.time, "monotonic", lambda: now[0])
    return now


def test_an_s3_address_is_read_as_bucket_and_key(s3, monkeypatch):
    monkeypatch.setenv(alert_send.INDEX_ENV, "s3://bucket/folder/list.json")
    s3.documents[("bucket", "folder/list.json")] = _doc({"box-health": {"send": "page"}})

    decision = alert_send.decide("box-health")

    assert decision.rule == "row" and decision.send == "page"
    assert s3.client_calls == ["s3"]
    assert s3.get_calls == [("bucket", "folder/list.json")]


def test_a_changed_list_is_read_again_at_the_ttl_boundary(s3, clock, monkeypatch):
    monkeypatch.setenv(alert_send.INDEX_ENV, "s3://bucket/list.json")
    key = ("bucket", "list.json")
    s3.documents[key] = _doc({"k": {"send": "page"}})
    assert alert_send.decide("k").send == "page"
    assert len(s3.get_calls) == 1

    s3.documents[key] = _doc({"k": {"send": "stored"}})
    clock[0] = 1000.0 + alert_send.CACHE_TTL_SEC - 0.001
    before = alert_send.decide("k")
    assert before.rule == "row" and before.send == "page"
    assert len(s3.get_calls) == 1

    clock[0] = 1000.0 + alert_send.CACHE_TTL_SEC
    at = alert_send.decide("k")
    assert at.rule == "row" and at.send == "stored"
    assert len(s3.get_calls) == 2


def test_another_address_is_read_without_waiting_for_the_ttl(s3, monkeypatch):
    s3.documents[("bucket", "one.json")] = _doc({"k": {"send": "page"}})
    s3.documents[("bucket", "two.json")] = _doc({"k": {"send": "stored"}})
    monkeypatch.setenv(alert_send.INDEX_ENV, "s3://bucket/one.json")
    assert alert_send.decide("k").send == "page"
    assert len(s3.get_calls) == 1

    monkeypatch.setenv(alert_send.INDEX_ENV, "s3://bucket/two.json")
    decision = alert_send.decide("k")

    assert decision.rule == "row" and decision.send == "stored"
    assert s3.get_calls == [("bucket", "one.json"), ("bucket", "two.json")]


def test_a_failed_read_is_cached_and_tried_again_after_the_ttl(s3, clock, monkeypatch):
    monkeypatch.setenv(alert_send.INDEX_ENV, "s3://bucket/list.json")
    s3.documents[("bucket", "list.json")] = _doc({"k": {"send": "page"}})
    s3.fail = True

    first = alert_send.decide("k")
    assert first.rule == "unreadable" and first.send is None
    assert len(s3.get_calls) == 1

    s3.fail = False
    clock[0] = 1000.0 + alert_send.CACHE_TTL_SEC - 1
    within = alert_send.decide("k")
    assert within.rule == "unreadable" and within.send is None
    assert len(s3.get_calls) == 1

    clock[0] = 1000.0 + alert_send.CACHE_TTL_SEC + 1
    after = alert_send.decide("k")
    assert after.rule == "row" and after.send == "page"
    assert len(s3.get_calls) == 2


@pytest.mark.parametrize("address", ["s3://bucket", "s3://bucket/", "s3:///key"])
def test_a_malformed_s3_address_is_unreadable_without_asking_s3(s3, monkeypatch, address):
    monkeypatch.setenv(alert_send.INDEX_ENV, address)

    decision = alert_send.decide("k")

    assert decision.rule == "unreadable" and decision.send is None
    assert s3.client_calls == [] and s3.get_calls == []


@pytest.mark.parametrize("document", [
    [],
    {"schema_version": 1},
    {"schema_version": 1, "kinds": []},
])
def test_an_unusable_index_is_unreadable(s3, monkeypatch, document):
    monkeypatch.setenv(alert_send.INDEX_ENV, "s3://bucket/list.json")
    s3.documents[("bucket", "list.json")] = document

    decision = alert_send.decide("k")

    assert decision.rule == "unreadable" and decision.send is None


def test_a_kind_without_a_row_is_unset(s3, monkeypatch):
    monkeypatch.setenv(alert_send.INDEX_ENV, "s3://bucket/list.json")
    s3.documents[("bucket", "list.json")] = _doc({"other": {"send": "page"}})

    decision = alert_send.decide("missing")

    assert decision.rule == "unset" and decision.send is None


@pytest.mark.parametrize("component_id, expected", [
    ("box-health", "box-health"),
    (123, None),
])
def test_component_id_is_kept_only_when_it_is_text(s3, monkeypatch, component_id, expected):
    monkeypatch.setenv(alert_send.INDEX_ENV, "s3://bucket/list.json")
    s3.documents[("bucket", "list.json")] = _doc({
        "k": {"send": "page", "component_id": component_id},
    })

    decision = alert_send.decide("k")

    assert decision.rule == "row" and decision.send == "page"
    assert decision.component_id == expected
