"""Fail-open rules for S3 dedup markers, exercised against an in-memory store."""

from __future__ import annotations

import io
import json
from datetime import datetime, timedelta, timezone

import pytest
from botocore.exceptions import ClientError

from krepis import _dedup

pytestmark = pytest.mark.chat_cooldown

BUCKET = "bucket"
KEY = "p/k.json"


class _FakeS3Store:
    """Small in-memory S3 store with per-object ETags and conditional puts."""

    def __init__(self) -> None:
        self.objects: dict[str, tuple[bytes, str]] = {}
        self.fail_get: str | None = None
        self.fail_put: str | None = None
        self.omit_put_etag = False
        self._etag_number = 0

    def put_marker(self, key: str, payload: dict[str, object]) -> str:
        etag = self._new_etag()
        self.objects[key] = (json.dumps(payload).encode("utf-8"), etag)
        return etag

    def _new_etag(self) -> str:
        self._etag_number += 1
        return f'"e{self._etag_number}"'

    @staticmethod
    def _error(code: str, operation: str) -> ClientError:
        return ClientError({"Error": {"Code": code}}, operation)

    def get_object(self, *, Bucket: str, Key: str) -> dict[str, object]:
        if self.fail_get is not None:
            raise self._error(self.fail_get, "GetObject")
        if Key not in self.objects:
            raise self._error("NoSuchKey", "GetObject")
        body, etag = self.objects[Key]
        return {"Body": io.BytesIO(body), "ETag": etag}

    def put_object(
        self,
        *,
        Bucket: str,
        Key: str,
        Body: bytes,
        ContentType: str,
        **conditions: str,
    ) -> dict[str, object]:
        if self.fail_put is not None:
            raise self._error(self.fail_put, "PutObject")
        current = self.objects.get(Key)
        if "IfNoneMatch" in conditions:
            if conditions["IfNoneMatch"] == "*":
                if current is not None:
                    raise self._error("PreconditionFailed", "PutObject")
            elif current is not None and current[1] == conditions["IfNoneMatch"]:
                raise self._error("PreconditionFailed", "PutObject")
        if "IfMatch" in conditions:
            if current is None or current[1] != conditions["IfMatch"]:
                raise self._error("PreconditionFailed", "PutObject")
        etag = self._new_etag()
        self.objects[Key] = (Body if isinstance(Body, bytes) else Body.encode("utf-8"), etag)
        if self.omit_put_etag:
            return {}
        return {"ETag": etag}


@pytest.fixture
def s3(monkeypatch: pytest.MonkeyPatch) -> _FakeS3Store:
    store = _FakeS3Store()
    monkeypatch.setattr("boto3.client", lambda *args, **kwargs: store)
    return store


def _freeze_now(monkeypatch: pytest.MonkeyPatch, now: datetime) -> None:
    class _FrozenDateTime(datetime):
        @classmethod
        def now(cls, tz: timezone | None = None) -> datetime:
            return now

    monkeypatch.setattr(_dedup, "datetime", _FrozenDateTime)


@pytest.mark.parametrize(
    ("seconds_until_end", "claimed"),
    [(1, False), (0, True), (-1, True)],
)
def test_chat_claim_is_refused_until_the_lease_ends(
    s3: _FakeS3Store,
    monkeypatch: pytest.MonkeyPatch,
    seconds_until_end: int,
    claimed: bool,
) -> None:
    now = datetime(2026, 12, 27, 12, 0, 0, tzinfo=timezone.utc)
    lease_until = now + timedelta(seconds=seconds_until_end)
    s3.put_marker(
        KEY,
        {
            "dedup_key": "k",
            "generation": "other",
            "lease_until": lease_until.isoformat(),
        },
    )
    _freeze_now(monkeypatch, now)

    got, reason, settle = _dedup.claim_chat_marker(
        BUCKET, KEY, dedup_key="k", dedup_window_min=1440,
    )

    assert got is claimed
    if claimed:
        assert reason == "claimed"
        assert callable(settle)
    else:
        assert reason == "another sender holds the chat claim"
        assert settle is None


@pytest.mark.parametrize("code", ["AccessDenied", "SlowDown"])
def test_non_conditional_put_error_grants_the_claim(
    s3: _FakeS3Store, code: str,
) -> None:
    s3.fail_put = code

    claimed, reason = _dedup.claim_marker(
        BUCKET, KEY, dedup_key="k", dedup_window_min=60,
    )

    assert claimed is True
    assert reason.startswith("claim error:")


@pytest.mark.parametrize(
    "code", ["PreconditionFailed", "ConditionalRequestConflict", "412"],
)
def test_conditional_put_error_refuses_the_claim(
    s3: _FakeS3Store, code: str,
) -> None:
    s3.fail_put = code

    claimed, reason = _dedup.claim_marker(
        BUCKET, KEY, dedup_key="k", dedup_window_min=60,
    )

    assert claimed is False
    assert reason == "another sender claimed this condition first"


@pytest.mark.parametrize("code", ["AccessDenied", "SlowDown"])
def test_non_missing_read_error_grants_the_claim(
    s3: _FakeS3Store, code: str,
) -> None:
    s3.fail_get = code

    claimed, reason = _dedup.claim_marker(
        BUCKET, KEY, dedup_key="k", dedup_window_min=60,
    )

    assert claimed is True
    assert reason.startswith("claim error:")
    assert KEY not in s3.objects


@pytest.mark.parametrize("state", [True, False])
def test_state_read_error_is_raised(s3: _FakeS3Store, state: bool) -> None:
    s3.fail_get = "AccessDenied"

    with pytest.raises(ClientError):
        _dedup.claim_state_marker(BUCKET, KEY, dedup_key="k", state=state)


@pytest.mark.parametrize("state", [True, False])
def test_state_write_error_is_raised(s3: _FakeS3Store, state: bool) -> None:
    if state is False:
        s3.put_marker(
            KEY,
            {"dedup_key": "k", "state": True, "generation": "old"},
        )
    s3.fail_put = "AccessDenied"

    with pytest.raises(ClientError):
        _dedup.claim_state_marker(BUCKET, KEY, dedup_key="k", state=state)


def test_state_false_without_a_marker_refuses_no_open_episode(
    s3: _FakeS3Store,
) -> None:
    claimed, reason, settle = _dedup.claim_state_marker(
        BUCKET, KEY, dedup_key="k", state=False,
    )

    assert claimed is False
    assert reason == "no open episode"
    assert settle is None


def test_state_claim_expires_until_settled(
    s3: _FakeS3Store, monkeypatch: pytest.MonkeyPatch,
) -> None:
    now = datetime(2026, 12, 27, 12, 0, 0, tzinfo=timezone.utc)
    _freeze_now(monkeypatch, now)

    claimed, reason, settle = _dedup.claim_state_marker(
        BUCKET, KEY, dedup_key="k", state=True,
    )
    assert claimed is True
    assert reason == "claimed"
    assert callable(settle)

    again, held, no_settle = _dedup.claim_state_marker(
        BUCKET, KEY, dedup_key="k", state=True,
    )
    assert again is False
    assert held == "another sender holds the transition claim"
    assert no_settle is None

    _freeze_now(monkeypatch, now + timedelta(minutes=5))
    clear_claimed, reason, no_settle = _dedup.claim_state_marker(
        BUCKET, KEY, dedup_key="k", state=False,
    )
    assert clear_claimed is False
    assert reason == "episode state unchanged"
    assert no_settle is None

    retried, _, retry_settle = _dedup.claim_state_marker(
        BUCKET, KEY, dedup_key="k", state=True,
    )
    assert retried is True
    assert callable(retry_settle)
    if retry_settle is not None:
        retry_settle(True)

    _freeze_now(monkeypatch, now + timedelta(days=30))
    final, reason, final_settle = _dedup.claim_state_marker(
        BUCKET, KEY, dedup_key="k", state=True,
    )
    assert final is False
    assert reason == "episode state unchanged"
    assert final_settle is None


def test_legacy_state_marker_without_lease_counts_as_announced(
    s3: _FakeS3Store,
) -> None:
    s3.put_marker(KEY, {"dedup_key": "k", "state": True, "generation": "old"})

    claimed, reason, settle = _dedup.claim_state_marker(
        BUCKET, KEY, dedup_key="k", state=True,
    )

    assert claimed is False
    assert reason == "episode state unchanged"
    assert settle is None


def test_check_marker_uses_first_published_at_when_last_is_absent(
    s3: _FakeS3Store,
) -> None:
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    s3.put_marker(KEY, {"first_published_at": now})

    within, reason = _dedup.check_marker(
        BUCKET, KEY, dedup_window_min=60,
    )

    assert within is True
    assert "within 60min window" in reason


def test_check_marker_without_any_time_is_not_within_window(
    s3: _FakeS3Store,
) -> None:
    s3.put_marker(KEY, {"dedup_key": "k"})

    within, reason = _dedup.check_marker(
        BUCKET, KEY, dedup_window_min=60,
    )

    assert within is False
    assert reason == "marker missing timestamp"


def test_window_claim_uses_first_published_at_when_last_is_absent(
    s3: _FakeS3Store,
) -> None:
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    s3.put_marker(KEY, {"first_published_at": now})

    claimed, reason = _dedup.claim_marker(
        BUCKET, KEY, dedup_key="k", dedup_window_min=60,
    )

    assert claimed is False
    assert reason.startswith("within 60min window")


def test_window_claim_without_any_time_is_granted(s3: _FakeS3Store) -> None:
    s3.put_marker(KEY, {"dedup_key": "k"})

    claimed, reason = _dedup.claim_marker(
        BUCKET, KEY, dedup_key="k", dedup_window_min=60,
    )

    assert claimed is True
    assert reason == "claimed"


def test_chat_claim_without_put_etag_is_granted_without_settle(
    s3: _FakeS3Store,
) -> None:
    s3.omit_put_etag = True

    claimed, reason, settle = _dedup.claim_chat_marker(
        BUCKET, KEY, dedup_key="k", dedup_window_min=60,
    )

    assert claimed is True
    assert reason == "claimed"
    assert settle is None
