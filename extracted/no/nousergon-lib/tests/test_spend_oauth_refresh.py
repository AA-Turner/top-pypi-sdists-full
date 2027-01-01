"""The rules that keep a one-use refresh token from being sent twice or lost.

Every file is under ``tmp_path`` and every token is invented.
"""

from __future__ import annotations

import json
import os
import urllib.request
from collections.abc import Generator
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace
from typing import cast

import pytest

from nousergon_lib.spend import claude_oauth as co
from nousergon_lib.spend.models import ClaudeOAuthSource

NOW = datetime(2026, 6, 1, 12, 0, tzinfo=timezone.utc)
SOON = timedelta(minutes=5)  # the access token still works, and a refresh is due
ENDED = timedelta(minutes=-5)
OLD_SCOPES = ["user:profile", "invented:scope"]


class FakeTransport:
    """Counts what reaches each endpoint and answers as configured."""

    def __init__(self, *, status: int = 200, scope: str | None = None) -> None:
        self.refreshes = 0
        self.usage_reads = 0
        self.status = status
        self.scope = scope

    def __call__(self, request: urllib.request.Request, timeout: float) -> co.Reply:
        if request.full_url != co.TOKEN_URL:
            self.usage_reads += 1
            return co.Reply(status=200, body=b"{}")
        self.refreshes += 1
        if self.status != 200:
            return co.Reply(status=self.status, body=b"")  # the real transport drops an error's body
        answer: dict[str, object] = {
            "access_token": "invented-access-new",
            "refresh_token": "invented-refresh-new",
            "expires_in": 3600,
        }
        if self.scope is not None:
            answer["scope"] = self.scope
        return co.Reply(status=200, body=json.dumps(answer).encode())


def _source(home: Path, reset_at: datetime | None = None) -> ClaudeOAuthSource:
    """The four settings the sign-in code reads."""
    fields = SimpleNamespace(home=str(home), client_id="invented-client", timeout_seconds=0.0, login_reset_at=reset_at)
    return cast(ClaudeOAuthSource, fields)


def _sign_in(home: Path, *, access: str = "invented-access-old", ttl: timedelta = SOON, **changes: object) -> Path:
    path = co.credentials_path(str(home))
    path.parent.mkdir(exist_ok=True)
    oauth: dict[str, object] = {
        "accessToken": access,
        "refreshToken": "invented-refresh-old",
        "expiresAt": int((NOW + ttl).timestamp() * 1000),
        "scopes": OLD_SCOPES,
        **changes,
    }
    path.write_text(json.dumps({"claudeAiOauth": oauth}))
    return path


def _stored(path: Path) -> dict[str, object]:
    return cast(dict[str, object], json.loads(path.read_bytes())["claudeAiOauth"])


def _files(path: Path) -> dict[str, bytes]:
    return {entry.name: entry.read_bytes() for entry in path.parent.iterdir()}


def _fail_saves(monkeypatch: pytest.MonkeyPatch, target: Path, *errors: BaseException) -> None:
    """Each rename onto ``target`` raises the next of ``errors``; once they run out it works."""
    real = os.replace
    waiting = list(errors)

    def replace(src: str, dst: Path) -> None:
        if Path(dst) == target and waiting:
            raise waiting.pop(0)
        real(src, dst)

    monkeypatch.setattr(os, "replace", replace)


def _defer(path: Path) -> None:
    record = {"failures": 1, "next_attempt_at": (NOW + timedelta(hours=1)).isoformat()}
    co.backoff_path(path).write_text(json.dumps(record))


def _spend(path: Path) -> None:
    """The marker a failed save leaves over this very file."""
    marker = {"needs_sign_in": True, "cred_mtime_ns": path.stat().st_mtime_ns}
    co.backoff_path(path).write_text(json.dumps(marker))


def test_token_saved_elsewhere_is_used_without_waiting_for_a_busy_lock(tmp_path: Path) -> None:
    path = _sign_in(tmp_path, access="invented-access-other")
    fake = FakeTransport()
    with co.sign_in_lock(path, 0):
        before = _files(path)
        result = co.refresh_if_needed(_source(tmp_path), NOW, transport=fake, rejected_token="invented-access-old")
    assert result == (False, None)
    assert fake.refreshes == 0
    assert _files(path) == before


def test_token_saved_while_waiting_for_the_lock_is_not_refreshed_again(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = _sign_in(tmp_path)
    fake = FakeTransport()
    real_lock = co.sign_in_lock
    saved: list[bytes] = []

    @contextmanager
    def other_process_first(credentials: Path, wait_seconds: float) -> Generator[None]:
        saved.append(_sign_in(tmp_path, access="invented-access-other").read_bytes())
        with real_lock(credentials, wait_seconds):
            yield

    monkeypatch.setattr(co, "sign_in_lock", other_process_first)
    result = co.refresh_if_needed(_source(tmp_path), NOW, transport=fake, rejected_token="invented-access-old")
    assert result == (False, None)
    assert fake.refreshes == 0
    assert [path.read_bytes()] == saved


def test_one_failed_save_that_succeeds_on_retry_is_a_refresh(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    path = _sign_in(tmp_path)
    fake = FakeTransport()
    _fail_saves(monkeypatch, path, OSError("invented"))
    assert co.refresh_if_needed(_source(tmp_path), NOW, transport=fake) == (True, None)
    assert _stored(path)["refreshToken"] == "invented-refresh-new"
    assert fake.refreshes == 1


def test_interrupted_save_keeps_the_new_sign_in_and_still_stops(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = _sign_in(tmp_path)
    _fail_saves(monkeypatch, path, KeyboardInterrupt())
    with pytest.raises(KeyboardInterrupt):
        co.refresh_if_needed(_source(tmp_path), NOW, transport=FakeTransport())
    assert _stored(path)["refreshToken"] == "invented-refresh-new"


def test_spent_token_is_never_resent_after_both_saves_fail(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    path = _sign_in(tmp_path)
    fake = FakeTransport()
    source = _source(tmp_path)
    _fail_saves(monkeypatch, path, OSError("invented"), OSError("invented"))
    with pytest.raises(co.SignInError) as first:
        co.refresh_if_needed(source, NOW, transport=fake)
    assert first.value.kind == "refused"
    refreshed, warning = co.refresh_if_needed(source, NOW, transport=fake)
    assert not refreshed
    assert warning is not None and "could not be saved" in warning
    with pytest.raises(co.SignInError) as ended:
        co.refresh_if_needed(source, NOW + timedelta(hours=1), transport=fake)
    assert ended.value.kind == "refused"
    assert fake.refreshes == 1


def test_deferred_refresh_warns_while_the_access_token_works(tmp_path: Path) -> None:
    _defer(_sign_in(tmp_path))
    fake = FakeTransport()
    refreshed, warning = co.refresh_if_needed(_source(tmp_path), NOW, transport=fake)
    assert not refreshed
    assert warning is not None and warning.startswith("refresh deferred until ")
    assert fake.refreshes == 0


def test_deferred_refresh_is_an_error_once_the_access_token_ends(tmp_path: Path) -> None:
    _defer(_sign_in(tmp_path, ttl=ENDED))
    fake = FakeTransport()
    with pytest.raises(co.SignInError) as error:
        co.refresh_if_needed(_source(tmp_path), NOW, transport=fake)
    assert error.value.kind == "deferred"
    assert fake.refreshes == 0


def test_failed_refresh_does_not_stop_a_working_access_token(tmp_path: Path) -> None:
    _sign_in(tmp_path)
    refreshed, warning = co.refresh_if_needed(_source(tmp_path), NOW, transport=FakeTransport(status=500))
    assert not refreshed
    assert warning is not None and warning.startswith("refresh failed (HTTP 500)")


def test_unwritable_directory_does_not_stop_a_working_access_token(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _sign_in(tmp_path)
    fake = FakeTransport()

    def refuse(**_kwargs: object) -> tuple[int, str]:
        raise PermissionError("invented")

    monkeypatch.setattr(co.tempfile, "mkstemp", refuse)
    refreshed, warning = co.refresh_if_needed(_source(tmp_path), NOW, transport=fake)
    assert not refreshed
    assert warning is not None and warning.startswith("refresh not sent")
    assert fake.refreshes == 0


@pytest.mark.parametrize("scope", [None, "", "   "])
def test_answer_that_names_no_scope_keeps_the_old_scopes(tmp_path: Path, scope: str | None) -> None:
    path = _sign_in(tmp_path)
    co.refresh_if_needed(_source(tmp_path), NOW, transport=FakeTransport(scope=scope))
    assert _stored(path)["scopes"] == OLD_SCOPES


def test_answer_that_names_scopes_replaces_the_old_ones(tmp_path: Path) -> None:
    path = _sign_in(tmp_path)
    co.refresh_if_needed(_source(tmp_path), NOW, transport=FakeTransport(scope="user:profile invented:other"))
    assert _stored(path)["scopes"] == ["user:profile", "invented:other"]


@pytest.mark.parametrize("refresh_token", [None, "", 12345])
def test_sign_in_without_a_usable_refresh_token_sends_nothing(tmp_path: Path, refresh_token: object) -> None:
    path = _sign_in(tmp_path, refreshToken=refresh_token)
    before = path.read_bytes()
    fake = FakeTransport()
    with pytest.raises(co.SignInError) as error:
        co.refresh_if_needed(_source(tmp_path), NOW, transport=fake)
    assert error.value.kind == "no_refresh_token"
    assert fake.refreshes == 0
    assert path.read_bytes() == before


@pytest.mark.parametrize("publish", [True, False])
@pytest.mark.parametrize("blocked", [False, True])
def test_no_sign_in_file_is_reported_as_missing(tmp_path: Path, publish: bool, blocked: bool) -> None:
    if blocked:  # a file where the directory belongs: opening the sign-in fails with ENOTDIR, not ENOENT
        (tmp_path / ".claude").write_text("")
    fake = FakeTransport()
    with pytest.raises(co.SignInError) as error:
        co.read_usage(_source(tmp_path), NOW, transport=fake, publish=publish)
    assert error.value.kind == "missing"
    assert fake.refreshes == 0
    assert fake.usage_reads == 0


@pytest.mark.parametrize("home", ["absent", "invented\0home"])
def test_login_age_is_unknown_without_a_sign_in_file(tmp_path: Path, home: str) -> None:
    # A home with a NUL byte cannot even be looked up: it must read as unknown, not raise ValueError.
    assert co.track_login(_source(tmp_path / home), NOW) is None
    assert list(tmp_path.iterdir()) == []


def test_dry_run_warns_of_a_failed_save(tmp_path: Path) -> None:
    path = _sign_in(tmp_path)
    _spend(path)
    before = _files(path)
    fake = FakeTransport()
    usage = co.read_usage(_source(tmp_path), NOW, transport=fake, publish=False)
    assert usage.warning is not None and "could not be saved" in usage.warning
    assert fake.refreshes == 0
    assert _files(path) == before


def test_dry_run_asks_for_a_person_after_a_failed_save_once_the_token_ends(tmp_path: Path) -> None:
    path = _sign_in(tmp_path, ttl=ENDED)
    _spend(path)
    before = _files(path)
    fake = FakeTransport()
    with pytest.raises(co.SignInError) as error:
        co.read_usage(_source(tmp_path), NOW, transport=fake, publish=False)
    assert error.value.kind == "refused"
    assert fake.refreshes == 0
    assert fake.usage_reads == 0
    assert _files(path) == before


def test_confirmed_login_date_clears_the_estimate_without_repeating_the_alert(tmp_path: Path) -> None:
    path = _sign_in(tmp_path)
    reset_at = NOW - timedelta(days=3)
    alerted_at = (NOW - timedelta(days=1)).isoformat()
    record = {"issued_at": reset_at.isoformat(), "estimated": True, "alerted_at": alerted_at}
    co.login_meta_path(path).write_text(json.dumps(record))
    assert co.track_login(_source(tmp_path, reset_at), NOW) == co.LoginAge(issued_at=reset_at, estimated=False)
    saved = json.loads(co.login_meta_path(path).read_bytes())
    assert saved["estimated"] is False
    assert saved["alerted_at"] == alerted_at
