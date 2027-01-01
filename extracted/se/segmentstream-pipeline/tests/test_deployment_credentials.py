"""The deployed engine service's credentials, by the deployment's runtime identity."""

import asyncio
import http.client
import io
import json
import re
import threading
import time
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime, timedelta
from urllib.error import HTTPError
from urllib.request import Request

import pytest
from google.auth.exceptions import RefreshError

from segmentstream import (
    _deadline,
    _deployment_credentials,
    _google_credentials,
    _managed_credentials,
    _runtime_context,
)
from segmentstream._deployment_credentials import (
    GOOGLE_TOKEN,
    KEEP_BEFORE,
    ONTOLOGY_TOKEN,
    RENEW_PAUSE_SECONDS,
    SCHEDULE_ACTIVE,
    DeploymentCredentialsProvider,
    DeploymentGoogleCredentials,
    DeploymentIdentity,
    _TokenCache,
    attributed_to,
    report_run_outcome,
    report_schedule_tick,
    schedule_state,
)
from segmentstream._google_credentials import (
    GcloudCredentials,
    RuntimeGoogleCredentials,
    managed_google_credentials,
)
from segmentstream._managed_credentials import ManagedExecutionCredentialsProvider
from segmentstream._ontology_credentials import OntologyCredentials
from segmentstream._runtime_context import (
    RuntimeContextError,
    RuntimeContextRefusedError,
    RuntimeContextUnavailableError,
    RuntimeValueNotGrantedError,
)
from segmentstream.warehouse._errors import is_transient

SEGMENTSTREAM_URL = "https://segmentstream.example"
WORKSPACE_ID = "b12c66ab-e5fe-4f13-886e-9029bf89ea48"
RUN_ID = "0f4b3c3e-1f5d-4c4e-9b7d-1c2b3a4d5e6f"
NOW = datetime(2026, 11, 5, 12, 0, tzinfo=UTC)
DEPLOYED = {
    "VERCEL_ENV": "production",
    "SEGMENTSTREAM_URL": SEGMENTSTREAM_URL,
    "SEGMENTSTREAM_WORKSPACE_ID": WORKSPACE_ID,
    "SEGMENTSTREAM_ORGANIZATION_ID": "org_acme",
}
WORKSPACE_URL = f"{SEGMENTSTREAM_URL}/api/internal/v1/workspaces/{WORKSPACE_ID}"


@pytest.fixture(autouse=True)
def clean(monkeypatch):
    for name in (
        *DEPLOYED,
        "SEGMENTSTREAM_GOOGLE_CREDENTIALS",
        "SEGMENTSTREAM_RUNTIME_BROKER_URL",
        "SEGMENTSTREAM_RUNTIME_GRANT",
        "SEGMENTSTREAM_RUN_ID",
        _runtime_context.RUNTIME_CONTEXT_FD_ENV,
    ):
        monkeypatch.delenv(name, raising=False)
    _deployment_credentials._reset_for_testing()
    _runtime_context._reset_runtime_context_for_testing()
    yield
    _deployment_credentials._reset_for_testing()
    _runtime_context._reset_runtime_context_for_testing()


def deployed(monkeypatch, **overrides):
    for name, value in {**DEPLOYED, **overrides}.items():
        monkeypatch.setenv(name, value)


class Server:
    """Answers the deployment's requests in order and records them."""

    def __init__(self, *replies):
        self.replies = list(replies)
        self.requests: list[Request] = []

    def __call__(self, request, timeout, *_: object):
        self.requests.append(request)
        reply = self.replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        return json.dumps(reply).encode()


def token(value, expires_at):
    return {"accessToken": value, "expiresAt": expires_at.isoformat().replace("+00:00", "Z")}


def identity(token_source=lambda: "oidc-token"):
    return DeploymentIdentity(SEGMENTSTREAM_URL, WORKSPACE_ID, "org_acme", token_source)


# Selection


def test_selects_nothing_without_any_identity():
    assert managed_google_credentials() is None


def test_selects_the_deployment_identity_in_a_deployed_service(monkeypatch):
    deployed(monkeypatch)

    credentials = managed_google_credentials()

    assert isinstance(credentials, DeploymentGoogleCredentials)
    assert credentials._identity.workspace_url == WORKSPACE_URL


@pytest.mark.parametrize("missing", sorted(DEPLOYED))
def test_needs_every_variable_of_the_identity(monkeypatch, missing):
    deployed(monkeypatch)
    monkeypatch.delenv(missing)

    assert managed_google_credentials() is None


def test_a_local_session_keeps_its_gcloud_login(monkeypatch):
    # A dev session holds the workspace's identifiers too; its choice of gcloud wins.
    deployed(monkeypatch)
    monkeypatch.setenv("SEGMENTSTREAM_GOOGLE_CREDENTIALS", "gcloud")

    assert isinstance(managed_google_credentials(), GcloudCredentials)


def test_a_managed_run_keeps_its_broker(monkeypatch):
    deployed(monkeypatch)
    monkeypatch.setenv("SEGMENTSTREAM_RUNTIME_BROKER_URL", "https://broker.example/api/internal/v1")
    monkeypatch.setenv("SEGMENTSTREAM_RUNTIME_GRANT", "grant")
    monkeypatch.setenv("SEGMENTSTREAM_RUN_ID", RUN_ID)

    assert isinstance(managed_google_credentials(), RuntimeGoogleCredentials)
    assert isinstance(
        _runtime_context._execution_credentials_provider(), ManagedExecutionCredentialsProvider
    )


def test_connections_use_the_deployment_identity_in_a_deployed_service(monkeypatch):
    deployed(monkeypatch)

    assert isinstance(
        _runtime_context._execution_credentials_provider(), DeploymentCredentialsProvider
    )


@pytest.mark.parametrize(
    "overrides",
    [
        {"SEGMENTSTREAM_URL": "ftp://segmentstream.example"},
        {"SEGMENTSTREAM_URL": "http://segmentstream.example"},
        {"SEGMENTSTREAM_URL": "https://segmentstream.example:notaport"},
        {"SEGMENTSTREAM_URL": "https://segmentstream.example:99999"},
        {"SEGMENTSTREAM_WORKSPACE_ID": "not-a-workspace"},
        {"SEGMENTSTREAM_ORGANIZATION_ID": "org acme"},
    ],
)
def test_refuses_an_invalid_identity(monkeypatch, overrides):
    deployed(monkeypatch, **overrides)

    with pytest.raises(_runtime_context.RuntimeContextError):
        DeploymentIdentity.from_environment()


# Google tokens


def test_refresh_issues_a_token_with_the_deployment_identity(monkeypatch):
    server = Server(token("ya29.first", NOW + timedelta(minutes=10)))
    monkeypatch.setattr(_deployment_credentials, "_open", server)
    credentials = DeploymentGoogleCredentials(
        identity(), now=lambda: NOW, cache=_TokenCache(GOOGLE_TOKEN)
    )

    with attributed_to(RUN_ID):
        credentials.refresh(None)

    assert credentials.token == "ya29.first"
    assert credentials.expiry == (NOW + timedelta(minutes=10)).replace(tzinfo=None)
    [request] = server.requests
    assert request.full_url == f"{WORKSPACE_URL}/pipeline/google-token/issue"
    assert request.get_method() == "POST"
    assert request.data == b"{}"
    assert request.get_header("X-segmentstream-runtime-identity") == "oidc-token"
    assert request.get_header("X-segmentstream-organization-id") == "org_acme"
    assert request.get_header("X-segmentstream-run-id") == RUN_ID


def test_the_token_is_cached_and_renewed_minutes_before_it_expires(monkeypatch):
    clock = {"now": NOW}
    server = Server(
        token("ya29.first", NOW + timedelta(minutes=10)),
        token("ya29.second", NOW + timedelta(minutes=16)),
    )
    monkeypatch.setattr(_deployment_credentials, "_open", server)
    cache = _TokenCache(GOOGLE_TOKEN)
    first = DeploymentGoogleCredentials(identity(), now=lambda: clock["now"], cache=cache)
    second = DeploymentGoogleCredentials(identity(), now=lambda: clock["now"], cache=cache)

    first.refresh(None)
    clock["now"] = NOW + timedelta(minutes=4)
    second.refresh(None)

    # Clients share one token while more than the renewal margin remains.
    assert (first.token, second.token) == ("ya29.first", "ya29.first")
    assert len(server.requests) == 1

    clock["now"] = NOW + timedelta(minutes=5, seconds=1)
    second.refresh(None)

    assert second.token == "ya29.second"
    assert len(server.requests) == 2


def test_each_request_presents_the_current_oidc_token(monkeypatch):
    tokens = iter(["oidc-1", "oidc-2"])
    server = Server(
        token("ya29.first", NOW + timedelta(minutes=10)),
        token("ya29.second", NOW + timedelta(minutes=20)),
    )
    monkeypatch.setattr(_deployment_credentials, "_open", server)
    clock = {"now": NOW}
    credentials = DeploymentGoogleCredentials(
        identity(lambda: next(tokens)), now=lambda: clock["now"], cache=_TokenCache(GOOGLE_TOKEN)
    )

    credentials.refresh(None)
    clock["now"] = NOW + timedelta(minutes=6)
    credentials.refresh(None)

    assert [r.get_header("X-segmentstream-runtime-identity") for r in server.requests] == [
        "oidc-1",
        "oidc-2",
    ]


def answer(status, code=None):
    body = json.dumps({"error": code, "requestId": "req-1"} if code else {}).encode()
    return HTTPError("url", status, "refused", {}, io.BytesIO(body))


def unavailable():
    """The platform's retryable refusal while a promotion of the deployment is pending."""
    return answer(503, "runtime_credentials_unavailable")


class Clock:
    """The process's own monotonic clock: it moves only when the worker pauses on it, or when a
    test moves it."""

    def __init__(self):
        self.now = 100.0

    def __call__(self):
        return self.now

    def sleep(self, seconds):
        self.now += max(seconds, 0.0)


def deadline_in(clock, seconds):
    """The deadline of the work at hand, ``seconds`` from now on ``clock``."""
    return _deadline.within(_deadline.Deadline(clock() + seconds, clock, clock.sleep))


@pytest.mark.parametrize(
    ("status", "code"),
    [(401, "runtime_unauthorized"), (403, "runtime_value_not_granted"), (503, None)],
)
def test_a_refusal_fails_the_refresh_with_the_reason(monkeypatch, status, code):
    # A 503 is tried again while the work's deadline leaves time; here none is left.
    server = Server(answer(status, code))
    monkeypatch.setattr(_deployment_credentials, "_open", server)
    credentials = DeploymentGoogleCredentials(
        identity(), now=lambda: NOW, cache=_TokenCache(GOOGLE_TOKEN)
    )
    clock = Clock()

    with deadline_in(clock, 0.0), pytest.raises(RefreshError) as raised:
        credentials.refresh(None)

    assert credentials.token is None
    assert str(status) in str(raised.value)
    if code:
        assert code in str(raised.value) and "req-1" in str(raised.value)
    assert isinstance(raised.value.__cause__, _runtime_context.RuntimeContextError)
    assert len(server.requests) == 1


@pytest.mark.parametrize(
    ("status", "code"), [(401, "runtime_unauthorized"), (403, "runtime_value_not_granted")]
)
def test_a_refusal_of_the_identity_is_never_tried_again(monkeypatch, status, code):
    server = Server(answer(status, code))
    monkeypatch.setattr(_deployment_credentials, "_open", server)
    credentials = DeploymentGoogleCredentials(
        identity(), now=lambda: NOW, cache=_TokenCache(GOOGLE_TOKEN)
    )
    clock = Clock()

    with deadline_in(clock, 600.0), pytest.raises(RefreshError) as raised:
        credentials.refresh(None)

    assert len(server.requests) == 1 and clock() == 100.0, "no pause, no second request"
    assert not is_transient(raised.value)


@pytest.mark.parametrize(
    ("status", "code"), [(401, "runtime_unauthorized"), (403, "runtime_value_not_granted")]
)
def test_a_refusal_of_the_identity_is_not_hidden_behind_a_token_held(monkeypatch, status, code):
    server = Server(token("ya29.first", NOW + timedelta(minutes=10)), answer(status, code))
    monkeypatch.setattr(_deployment_credentials, "_open", server)
    wall = {"now": NOW}
    credentials = DeploymentGoogleCredentials(
        identity(), now=lambda: wall["now"], cache=_TokenCache(GOOGLE_TOKEN)
    )
    credentials.refresh(None)
    wall["now"] = NOW + timedelta(minutes=6)

    with deadline_in(Clock(), 600.0), pytest.raises(RefreshError):
        credentials.refresh(None)
    assert credentials.token is None and len(server.requests) == 2


def test_a_refusal_while_a_valid_token_is_held_changes_nothing_for_the_caller(monkeypatch, caplog):
    """The live case: a renewal falls inside the seconds the platform refuses while a promotion of
    the deployment is pending. The token held is valid for minutes yet: the caller gets it, the next
    renewals wait on the process's own clock instead of asking on every call, and once the platform
    answers again the token is renewed."""
    server = Server(
        token("ya29.first", NOW + timedelta(minutes=10)),
        unavailable(),
        unavailable(),
        token("ya29.second", NOW + timedelta(minutes=16)),
    )
    monkeypatch.setattr(_deployment_credentials, "_open", server)
    wall = {"now": NOW}
    clock = Clock()
    cache = _TokenCache(GOOGLE_TOKEN, clock)
    credentials = DeploymentGoogleCredentials(identity(), now=lambda: wall["now"], cache=cache)
    credentials.refresh(None)
    wall["now"] = NOW + timedelta(minutes=5, seconds=1)

    with deadline_in(clock, 600.0):
        credentials.refresh(None)
        assert credentials.token == "ya29.first" and len(server.requests) == 2
        assert clock() == 100.0, "the caller was not held up"
        for _ in range(10):
            # google-auth asks before every request while the token is inside its threshold.
            credentials.refresh(None)
        assert credentials.token == "ya29.first" and len(server.requests) == 2, "paced"
        clock.now += RENEW_PAUSE_SECONDS
        credentials.refresh(None)
        assert credentials.token == "ya29.first" and len(server.requests) == 3
        clock.now += RENEW_PAUSE_SECONDS
        credentials.refresh(None)
    assert credentials.token == "ya29.second" and len(server.requests) == 4
    assert clock() == 100.0 + 2 * RENEW_PAUSE_SECONDS, "no pause but the test's own"
    assert [message.split(",")[0] for _, message in waits(caplog)] == [
        "Kept the workspace Google token"
    ] * 2, "one line per kept token, and no wait for a token begins"


def test_a_token_about_to_expire_is_not_kept(monkeypatch):
    """A token with less than the safety margin left is never handed out on a failed renewal:
    the request is tried again instead, so no request leaves with a token about to expire."""
    server = Server(
        token("ya29.first", NOW + timedelta(minutes=10)),
        unavailable(),
        token("ya29.second", NOW + timedelta(minutes=20)),
    )
    monkeypatch.setattr(_deployment_credentials, "_open", server)
    wall = {"now": NOW}
    clock = Clock()
    credentials = DeploymentGoogleCredentials(
        identity(), now=lambda: wall["now"], cache=_TokenCache(GOOGLE_TOKEN, clock)
    )
    credentials.refresh(None)
    wall["now"] = NOW + timedelta(minutes=10) - KEEP_BEFORE

    with deadline_in(clock, 600.0):
        credentials.refresh(None)

    assert credentials.token == "ya29.second" and len(server.requests) == 3
    assert clock() > 100.0, "it paused before asking again"


def test_a_refusal_with_no_token_held_is_tried_again_until_platform_answers(monkeypatch):
    server = Server(
        unavailable(),
        answer(502),
        OSError("connection reset"),
        unavailable(),
        token("ya29.first", NOW + timedelta(minutes=10)),
    )
    monkeypatch.setattr(_deployment_credentials, "_open", server)
    clock = Clock()
    credentials = DeploymentGoogleCredentials(
        identity(), now=lambda: NOW, cache=_TokenCache(GOOGLE_TOKEN, clock)
    )

    with deadline_in(clock, 60.0):
        credentials.refresh(None)

    assert credentials.token == "ya29.first" and len(server.requests) == 5
    pauses = clock() - 100.0
    assert 0 < pauses < 60.0, "paced on the worker's clock, within the deadline"


def test_a_refusal_with_no_token_held_gives_up_at_the_deadline_as_before(monkeypatch):
    """The platform keeps refusing: the requests stop at the work's deadline, each one's transport
    timeout within what was left, and the refresh fails with the error it always had, which
    passes."""
    replies = [unavailable() for _ in range(100)]
    server = Server(*replies)
    timeouts: list[tuple[float, float]] = []
    clock = Clock()

    def opened(request, timeout, *_: object):
        timeouts.append((clock(), timeout))
        return server(request, timeout)

    monkeypatch.setattr(_deployment_credentials, "_open", opened)
    credentials = DeploymentGoogleCredentials(
        identity(), now=lambda: NOW, cache=_TokenCache(GOOGLE_TOKEN, clock)
    )

    with deadline_in(clock, 20.0), pytest.raises(RefreshError) as raised:
        credentials.refresh(None)

    assert clock() <= 120.0, "never past the deadline"
    assert 2 < len(server.requests) < 100
    assert all(0 < timeout <= 120.0 - at for at, timeout in timeouts)
    assert "503" in str(raised.value) and "runtime_credentials_unavailable" in str(raised.value)
    assert is_transient(raised.value), "classified as before: retried under the asset's policy"


def test_without_a_deadline_a_refusal_is_tried_again_for_a_fixed_bound(monkeypatch):
    """A service route or a launch states no deadline: the refresh keeps trying for the fixed
    bound on the process's own clock."""
    clock = Clock()
    monkeypatch.setattr("time.monotonic", clock)
    monkeypatch.setattr("time.sleep", clock.sleep)
    server = Server(*[unavailable() for _ in range(200)])
    monkeypatch.setattr(_deployment_credentials, "_open", server)
    credentials = DeploymentGoogleCredentials(
        identity(), now=lambda: NOW, cache=_TokenCache(GOOGLE_TOKEN, clock)
    )

    with pytest.raises(RefreshError):
        credentials.refresh(None)

    assert clock() - 100.0 == pytest.approx(_deadline.DEFAULT_SECONDS)


class Refusing:
    """SegmentStream refusing every token request sent before ``until`` on ``clock``, as for a
    pending promotion, and issuing tokens after; records when each request was sent."""

    def __init__(self, clock, *, until, hold=None):
        self.clock, self.until, self.hold = clock, until, hold
        self.sent: list[float] = []

    def __call__(self, request, timeout, *_: object):
        self.sent.append(self.clock())
        if self.hold is not None and len(self.sent) == 1:
            self.hold()
        if self.sent[-1] < self.until:
            raise unavailable()
        return json.dumps(token("ya29.first", NOW + timedelta(minutes=10))).encode()


def waits(caplog):
    """The log lines of the token cache's waits for a token."""
    return [
        (record.levelname, record.getMessage())
        for record in caplog.records
        if record.name == _deployment_credentials.__name__
    ]


REFUSAL = (
    "SegmentStream is temporarily unavailable to the deployment "
    "(503, runtime_credentials_unavailable, request req-1)."
)


def test_one_thread_paces_its_requests_as_before(monkeypatch, caplog):
    """Refused for 16 seconds, as live: one thread asks 0.5, 1, 2 and then every 4 seconds, and
    gets the token on its eighth request. The wait is logged when it begins, with the refusal,
    and when it ends, with the time waited and the requests that failed; never a token."""
    clock = Clock()
    server = Refusing(clock, until=116.0)
    monkeypatch.setattr(_deployment_credentials, "_open", server)
    credentials = DeploymentGoogleCredentials(
        identity(), now=lambda: NOW, cache=_TokenCache(GOOGLE_TOKEN, clock)
    )

    with deadline_in(clock, 60.0):
        credentials.refresh(None)

    assert credentials.token == "ya29.first"
    assert server.sent == [100.0, 100.5, 101.5, 103.5, 107.5, 111.5, 115.5, 119.5]
    assert waits(caplog) == [
        ("WARNING", f"Waiting for the workspace Google token: {REFUSAL}"),
        ("WARNING", "Got the workspace Google token after waiting 19.5 s; failed requests: 7"),
    ]
    assert not any("ya29" in message or "oidc" in message for _, message in waits(caplog))


def test_a_wait_that_ends_at_the_deadline_is_logged_with_its_requests(monkeypatch, caplog):
    """The deadline passes first: the refresh fails with the refusal, as before, and the wait's
    end says how long it lasted and how many requests it sent."""
    clock = Clock()
    server = Refusing(clock, until=200.0)
    monkeypatch.setattr(_deployment_credentials, "_open", server)
    credentials = DeploymentGoogleCredentials(
        identity(), now=lambda: NOW, cache=_TokenCache(GOOGLE_TOKEN, clock)
    )

    with deadline_in(clock, 5.0), pytest.raises(RefreshError) as raised:
        credentials.refresh(None)

    assert server.sent == [100.0, 100.5, 101.5, 103.5] and clock() == 105.0
    assert REFUSAL in str(raised.value) and is_transient(raised.value)
    assert waits(caplog) == [
        ("WARNING", f"Waiting for the workspace Google token: {REFUSAL}"),
        (
            "WARNING",
            "Stopped waiting for the workspace Google token after 5.0 s; failed requests: 4",
        ),
    ]


def test_a_token_stored_ends_the_wait_and_its_pause(monkeypatch, caplog):
    """A wait that ended with a token leaves no pause behind: once that token is no longer
    valid, the next refusal is followed by the first pause again, and logged as a new wait."""
    clock = Clock()
    wall = {"now": NOW}
    sent: list[float] = []
    server = Server(
        unavailable(),
        unavailable(),
        token("ya29.first", NOW + timedelta(minutes=10)),
        unavailable(),
        token("ya29.second", NOW + timedelta(minutes=30)),
    )

    def opened(request, timeout, *_: object):
        sent.append(clock())
        return server(request, timeout)

    monkeypatch.setattr(_deployment_credentials, "_open", opened)
    credentials = DeploymentGoogleCredentials(
        identity(), now=lambda: wall["now"], cache=_TokenCache(GOOGLE_TOKEN, clock)
    )
    with deadline_in(clock, 600.0):
        credentials.refresh(None)
    wall["now"] = NOW + timedelta(minutes=10)

    with deadline_in(clock, 600.0):
        credentials.refresh(None)

    assert credentials.token == "ya29.second"
    assert sent == [100.0, 100.5, 101.5, 101.5, 102.0], "the pause began again at 0.5 seconds"
    assert [message for _, message in waits(caplog)] == [
        f"Waiting for the workspace Google token: {REFUSAL}",
        "Got the workspace Google token after waiting 1.5 s; failed requests: 2",
        f"Waiting for the workspace Google token: {REFUSAL}",
        "Got the workspace Google token after waiting 0.5 s; failed requests: 1",
    ]


def test_the_ordinary_path_neither_pauses_nor_logs(monkeypatch, caplog):
    clock = Clock()
    server = Server(token("ya29.first", NOW + timedelta(minutes=10)))
    monkeypatch.setattr(_deployment_credentials, "_open", server)
    credentials = DeploymentGoogleCredentials(
        identity(), now=lambda: NOW, cache=_TokenCache(GOOGLE_TOKEN, clock)
    )

    with deadline_in(clock, 60.0):
        credentials.refresh(None)
        credentials.refresh(None)

    assert credentials.token == "ya29.first" and len(server.requests) == 1
    assert clock() == 100.0 and waits(caplog) == []


@pytest.mark.parametrize(
    ("status", "code"), [(401, "runtime_unauthorized"), (403, "runtime_value_not_granted")]
)
def test_a_refusal_of_the_identity_during_a_wait_is_not_tried_again(
    monkeypatch, caplog, status, code
):
    clock = Clock()
    server = Server(unavailable(), answer(status, code))
    monkeypatch.setattr(_deployment_credentials, "_open", server)
    credentials = DeploymentGoogleCredentials(
        identity(), now=lambda: NOW, cache=_TokenCache(GOOGLE_TOKEN, clock)
    )

    with deadline_in(clock, 600.0), pytest.raises(RefreshError) as raised:
        credentials.refresh(None)

    assert len(server.requests) == 2 and clock() == 100.5, "no pause, no request after it"
    assert str(status) in str(raised.value) and not is_transient(raised.value)
    assert waits(caplog)[-1] == (
        "WARNING",
        "Stopped waiting for the workspace Google token after 0.5 s; failed requests: 1",
    )


def governed(clock, seconds):
    """A deadline ``seconds`` from now on ``clock`` that governs each request sent under it, as
    the engine's waits, submissions and the work that ends a leg state theirs."""
    return _deadline.sending_within(_deadline.Deadline(clock() + seconds, clock, clock.sleep))


class HeldRequest:
    """SegmentStream holding the renewing thread's token request until the test lets it answer,
    at ``answers_at`` on the clock; any other thread's request is recorded and refused."""

    def __init__(self, clock, *, answers_at, reply):
        self.clock, self.answers_at, self.reply = clock, answers_at, reply
        self.entered, self.release = threading.Event(), threading.Event()
        self.requests: list[str] = []

    def __call__(self, request, timeout, *_: object):
        self.requests.append(threading.current_thread().name)
        if threading.current_thread().name != "renewing":
            raise unavailable()
        self.entered.set()
        assert self.release.wait(10), "the test never let the request answer"
        self.clock.now = self.answers_at
        if isinstance(self.reply, Exception):
            raise self.reply
        return json.dumps(self.reply).encode()


class ObservedCondition(threading.Condition):
    """The cache's condition, telling the test when a thread waits on it, and which."""

    def __init__(self, lock):
        super().__init__(lock)
        self.waiting = threading.Event()
        self.threads: set[str] = set()

    def wait(self, timeout=None):
        self.threads.add(threading.current_thread().name)
        self.waiting.set()
        return super().wait(timeout)


def _thread(name, work, outcome):
    def run():
        try:
            outcome["value"] = work()
        except BaseException as error:  # noqa: BLE001 - the test reads what the thread met
            outcome["error"] = error

    thread = threading.Thread(target=run, name=name, daemon=True)
    thread.start()
    return thread


def test_a_caller_waiting_for_another_threads_renewal_keeps_to_its_deadline(monkeypatch):
    """Thread A's token request is held until second 30 and then refused. Thread B needs a token
    too, under a deadline at second 10. B used to wait for A's lock until second 30 and then
    send a request of its own with a fresh 30 seconds, finishing at second 60. Now B's wait for
    A counts against B's deadline, and with nothing left B starts no request: it fails at its
    deadline as a timed-out request does, retryably."""
    clock = Clock()
    held = HeldRequest(clock, answers_at=130.0, reply=unavailable())
    monkeypatch.setattr(_deployment_credentials, "_open", held)
    cache = _TokenCache(GOOGLE_TOKEN, clock)
    cache._ended = ObservedCondition(cache._lock)
    outcome_a: dict = {}
    outcome_b: dict = {}

    def renew():
        credentials = DeploymentGoogleCredentials(identity(), now=lambda: NOW, cache=cache)
        with deadline_in(clock, 30.0):
            credentials.refresh(None)

    def wait_then_refresh():
        credentials = DeploymentGoogleCredentials(identity(), now=lambda: NOW, cache=cache)
        with governed(clock, 10.0):
            try:
                credentials.refresh(None)
            finally:
                outcome_b["at"] = clock()

    a = _thread("renewing", renew, outcome_a)
    try:
        assert held.entered.wait(5)
        b = _thread("waiting", wait_then_refresh, outcome_b)
        assert cache._ended.waiting.wait(5), "B waited for A's request"
        clock.now = 110.0  # B's deadline, while A's request is still held
        with cache._ended:
            cache._ended.notify_all()
        b.join(5)
        assert not b.is_alive(), "B gave up at its deadline instead of waiting for A"
    finally:
        held.release.set()
        a.join(5)

    assert isinstance(outcome_b.get("error"), RefreshError)
    assert is_transient(outcome_b["error"]), "classified as a timed-out request: it passes"
    assert outcome_b["at"] == 110.0
    assert held.requests == ["renewing"], "B started no request"
    assert isinstance(outcome_a.get("error"), RefreshError)


def test_a_valid_token_is_handed_out_while_another_thread_renews_it(monkeypatch):
    """The token held is inside its renewal window and still valid. Thread A's renewal is held
    by SegmentStream; thread B gets the token held at once instead of waiting behind it."""
    clock = Clock()
    first = Server(token("ya29.first", NOW + timedelta(minutes=10)))
    monkeypatch.setattr(_deployment_credentials, "_open", first)
    wall = {"now": NOW}
    cache = _TokenCache(GOOGLE_TOKEN, clock)
    DeploymentGoogleCredentials(identity(), now=lambda: wall["now"], cache=cache).refresh(None)
    wall["now"] = NOW + timedelta(minutes=5, seconds=1)
    held = HeldRequest(
        clock, answers_at=clock() + 20.0, reply=token("ya29.second", NOW + timedelta(minutes=30))
    )
    monkeypatch.setattr(_deployment_credentials, "_open", held)
    outcome_a: dict = {}
    outcome_b: dict = {}

    def refresh():
        credentials = DeploymentGoogleCredentials(identity(), now=lambda: wall["now"], cache=cache)
        with deadline_in(clock, 600.0):
            credentials.refresh(None)
        return credentials.token

    a = _thread("renewing", refresh, outcome_a)
    try:
        assert held.entered.wait(5)
        b = _thread("holding", refresh, outcome_b)
        b.join(5)
        assert not b.is_alive(), "B was held up behind A's renewal"
    finally:
        held.release.set()
        a.join(5)

    assert outcome_b.get("value") == "ya29.first"
    assert outcome_a.get("value") == "ya29.second"
    assert held.requests == ["renewing"]


def test_a_caller_with_no_time_left_starts_no_token_request(monkeypatch):
    """Under a deadline that governs its request and has passed, a refresh sends nothing: with
    no valid token it fails as a timed-out request does, retryably; with one still valid it
    hands that back. Before, it sent one more request with a fresh 30 seconds."""
    clock = Clock()
    server = Server()
    monkeypatch.setattr(_deployment_credentials, "_open", server)
    credentials = DeploymentGoogleCredentials(
        identity(), now=lambda: NOW, cache=_TokenCache(GOOGLE_TOKEN, clock)
    )

    with governed(clock, 0.0), pytest.raises(RefreshError) as raised:
        credentials.refresh(None)

    assert server.requests == []
    assert is_transient(raised.value)

    wall = {"now": NOW}
    held = Server(token("ya29.first", NOW + timedelta(minutes=10)))
    monkeypatch.setattr(_deployment_credentials, "_open", held)
    cache = _TokenCache(GOOGLE_TOKEN, clock)
    kept = DeploymentGoogleCredentials(identity(), now=lambda: wall["now"], cache=cache)
    kept.refresh(None)
    wall["now"] = NOW + timedelta(minutes=6)
    with governed(clock, 0.0):
        kept.refresh(None)
    assert kept.token == "ya29.first" and len(held.requests) == 1


def test_ordinary_work_past_its_budget_still_asks_once(monkeypatch):
    """A leg's ordinary work may run past its budget, which states no deadline for its requests:
    a refresh it needs then still sends its one request, with the full timeout."""
    clock = Clock()
    timeouts: list[float] = []
    server = Server(token("ya29.first", NOW + timedelta(minutes=10)))

    def opened(request, timeout, *_: object):
        timeouts.append(timeout)
        return server(request, timeout)

    monkeypatch.setattr(_deployment_credentials, "_open", opened)
    credentials = DeploymentGoogleCredentials(
        identity(), now=lambda: NOW, cache=_TokenCache(GOOGLE_TOKEN, clock)
    )

    with deadline_in(clock, -5.0):
        credentials.refresh(None)

    assert credentials.token == "ya29.first" and timeouts == [30]


class ThreadsClock(Clock):
    """The process's own clock, shared by threads that pause on it at once: a thread's pause
    ends when its own would, measured from when it last read the clock, and the clock never
    goes back, so pauses taken side by side do not add up. A pause also takes a moment of real
    time, as it does live, so the other threads run while one pauses."""

    def __init__(self):
        super().__init__()
        self._lock = threading.Lock()
        self._read = threading.local()

    def __call__(self):
        with self._lock:
            self._read.at = self.now
            return self.now

    def sleep(self, seconds):
        time.sleep(0.002)
        with self._lock:
            began = getattr(self._read, "at", self.now)
            self.now = max(self.now, began + max(seconds, 0.0))
            self._read.at = self.now


def test_threads_with_no_token_keep_to_one_pause(monkeypatch, caplog):
    """The live case: SegmentStream refuses every token request for 16 seconds while a
    promotion of the deployment is pending, and six threads of one process need a token, none
    held. A thread that waited for another's refused request used to send its own at once:
    live, one process sent 11 refused requests in 2.3 seconds. Now the pause after a refusal is
    the process's: its requests go one after another, at least 0.5, 1, 2 and then 4 seconds
    apart, so it sends no more over the refusal than one thread would, and logs one wait."""
    clock = ThreadsClock()
    cache = _TokenCache(GOOGLE_TOKEN, clock)
    cache._ended = ObservedCondition(cache._lock)
    names = [f"step-{index}" for index in range(6)]

    def all_waiting():
        # The first request is answered once every other thread waits for it.
        others = set(names) - {threading.current_thread().name}
        give_up = time.monotonic() + 5
        while not others <= cache._ended.threads:
            assert time.monotonic() < give_up, "the other threads never waited"
            time.sleep(0.001)

    server = Refusing(clock, until=116.0, hold=all_waiting)
    monkeypatch.setattr(_deployment_credentials, "_open", server)

    def refresh():
        credentials = DeploymentGoogleCredentials(identity(), now=lambda: NOW, cache=cache)
        with deadline_in(clock, 300.0):
            credentials.refresh(None)
        return credentials.token

    outcomes: list[dict] = [{} for _ in names]
    threads = [_thread(name, refresh, outcome) for name, outcome in zip(names, outcomes)]
    for thread in threads:
        thread.join(10)
        assert not thread.is_alive()

    assert [outcome.get("value") for outcome in outcomes] == ["ya29.first"] * len(names)
    refused = [at for at in server.sent if at < 116.0]
    assert len(refused) <= 7, f"as one thread would over 16 seconds, not {len(refused)}"
    gaps = [later - earlier for earlier, later in zip(server.sent, server.sent[1:])]
    pauses = [0.5, 1.0, 2.0] + [4.0] * len(gaps)
    assert all(gap >= pause for gap, pause in zip(gaps, pauses)), server.sent
    began, ended = waits(caplog)
    assert began == ("WARNING", f"Waiting for the workspace Google token: {REFUSAL}")
    waited, failed = re.fullmatch(
        r"Got the workspace Google token after waiting ([\d.]+) s; failed requests: (\d+)",
        ended[1],
    ).groups()
    assert int(failed) == len(server.sent) - 1
    assert float(waited) >= server.sent[-1] - 100.0 - 0.05


def held_pause(clock):
    """A pause on ``clock`` that lasts until the test ends it, and the events that tell it was
    entered and end it."""
    entered, end = threading.Event(), threading.Event()

    def sleep(seconds):
        began = clock()
        entered.set()
        assert end.wait(5), "the test never ended the pause"
        clock.now = max(clock.now, began + seconds)

    return sleep, entered, end


def test_a_caller_whose_deadline_ends_in_the_pause_sends_nothing(monkeypatch):
    """Thread A's request is refused, and A pauses half a second before asking again. Thread B
    needs a token too, under a deadline that governs its request and ends sooner. B used to
    send a request of its own at once. Now B waits in the pause, and at its deadline fails as a
    timed-out request does, retryably, having sent nothing; A asks again after the pause."""
    clock = Clock()
    server = Server(unavailable(), token("ya29.first", NOW + timedelta(minutes=10)))
    sent: list[tuple[str, float]] = []

    def opened(request, timeout, *_: object):
        sent.append((threading.current_thread().name, clock()))
        return server(request, timeout)

    monkeypatch.setattr(_deployment_credentials, "_open", opened)
    cache = _TokenCache(GOOGLE_TOKEN, clock)
    sleep, pausing, resume = held_pause(clock)
    outcome_a: dict = {}
    outcome_b: dict = {}

    def first():
        credentials = DeploymentGoogleCredentials(identity(), now=lambda: NOW, cache=cache)
        with _deadline.within(_deadline.Deadline(clock() + 600.0, clock, sleep)):
            credentials.refresh(None)
        return credentials.token

    def second():
        credentials = DeploymentGoogleCredentials(identity(), now=lambda: NOW, cache=cache)
        with governed(clock, 0.3):
            try:
                credentials.refresh(None)
            finally:
                outcome_b["at"] = clock()

    a = _thread("first", first, outcome_a)
    try:
        assert pausing.wait(5), "A's request was refused and A paused"
        b = _thread("second", second, outcome_b)
        b.join(5)
        assert not b.is_alive()
    finally:
        resume.set()
        a.join(5)

    assert isinstance(outcome_b.get("error"), RefreshError)
    assert is_transient(outcome_b["error"]), "classified as a timed-out request: it passes"
    assert outcome_b["at"] == pytest.approx(100.3)
    assert sent == [("first", 100.0), ("first", 100.5)], "B sent nothing"
    assert outcome_a.get("value") == "ya29.first"


def test_a_caller_whose_deadline_passes_before_its_request_is_sent_sends_nothing(monkeypatch):
    """A caller under a deadline that governs its request finds no token and no request in
    flight, with a second left, and is then held up two seconds before it sends. Its deadline is
    read again where the request is sent: it sends none, and fails as a timed-out request does."""
    clock = Clock()
    server = Server(token("ya29.first", NOW + timedelta(minutes=10)))
    monkeypatch.setattr(_deployment_credentials, "_open", server)
    renew = _TokenCache._renew

    def held_up(cache, *arguments):
        clock.sleep(2.0)
        return renew(cache, *arguments)

    monkeypatch.setattr(_TokenCache, "_renew", held_up)
    credentials = DeploymentGoogleCredentials(
        identity(), now=lambda: NOW, cache=_TokenCache(GOOGLE_TOKEN, clock)
    )

    with governed(clock, 1.0), pytest.raises(RefreshError) as raised:
        credentials.refresh(None)

    assert server.requests == [], "no request after the deadline"
    assert is_transient(raised.value), "classified as a timed-out request: it passes"


def test_nothing_holds_a_request_up_after_its_deadline_is_read(monkeypatch):
    """Between the last reading of a caller's deadline and its request the cache takes no lock:
    a thread that holds the cache's lock then does not hold the request up. The request is sent
    while the lock is still held."""
    clock = Clock()
    cache = _TokenCache(GOOGLE_TOKEN, clock)
    locked, sent = threading.Event(), threading.Event()
    held_when_sent: list[bool] = []

    def opened(request, timeout, *_: object):
        held_when_sent.append(cache._lock.locked())
        sent.set()
        return json.dumps(token("ya29.first", NOW + timedelta(minutes=10))).encode()

    def hold():
        with cache._lock:
            locked.set()
            sent.wait(2)

    monkeypatch.setattr(_deployment_credentials, "_open", opened)
    renew = _TokenCache._renew

    def contended(self, *arguments):
        holder = threading.Thread(target=hold, daemon=True)
        holder.start()
        assert locked.wait(5)
        try:
            return renew(self, *arguments)
        finally:
            holder.join(5)

    monkeypatch.setattr(_TokenCache, "_renew", contended)
    credentials = DeploymentGoogleCredentials(identity(), now=lambda: NOW, cache=cache)

    with governed(clock, 1.0):
        credentials.refresh(None)

    assert credentials.token == "ya29.first"
    assert held_when_sent == [True], "the request did not wait for the lock"


def test_a_request_that_was_never_sent_is_not_counted(monkeypatch, caplog):
    """A wait's end counts the requests that met a passing failure, and no other: a try that
    ends before its request is sent, here for want of an OIDC token, is not among them."""
    clock = Clock()
    server = Server(unavailable())
    monkeypatch.setattr(_deployment_credentials, "_open", server)
    tokens = iter(["oidc-token"])

    def source():
        try:
            return next(tokens)
        except StopIteration:
            raise _runtime_context.RuntimeContextUnavailableError("no OIDC token") from None

    credentials = DeploymentGoogleCredentials(
        identity(source), now=lambda: NOW, cache=_TokenCache(GOOGLE_TOKEN, clock)
    )

    with deadline_in(clock, 600.0), pytest.raises(RefreshError):
        credentials.refresh(None)

    assert len(server.requests) == 1
    assert waits(caplog)[-1] == (
        "WARNING",
        "Stopped waiting for the workspace Google token after 0.5 s; failed requests: 1",
    )


def test_the_pause_outlasts_the_caller_that_met_the_refusal(monkeypatch, caplog):
    """Ten callers come one after another, each under a deadline that governs its request and
    leaves a quarter of a second, while SegmentStream refuses. The pause a refusal leaves is the
    process's, not the caller's: a caller that comes while it lasts sends nothing, and the pause
    grows from refusal to refusal though each caller gave up. Each caller used to start afresh
    and send a request of its own, ten in all."""
    clock = Clock()
    server = Refusing(clock, until=200.0)
    monkeypatch.setattr(_deployment_credentials, "_open", server)
    credentials = DeploymentGoogleCredentials(
        identity(), now=lambda: NOW, cache=_TokenCache(GOOGLE_TOKEN, clock)
    )

    for _ in range(10):
        with governed(clock, 0.25), pytest.raises(RefreshError) as raised:
            credentials.refresh(None)
        assert is_transient(raised.value)

    assert clock() == 102.5, "each caller kept to its own deadline"
    assert server.sent == [100.0, 100.5, 101.5], "half a second, then a second apart"
    assert [message for _, message in waits(caplog)] == [
        f"Waiting for the workspace Google token: {REFUSAL}",
        "Stopped waiting for the workspace Google token after 0.2 s; failed requests: 1",
    ] * 3, "a caller that sent nothing logs nothing"


def test_a_cleared_cache_leaves_a_wait_to_its_callers(monkeypatch, caplog):
    """Thread A's request is refused and A pauses. The cache is cleared, which forgets the
    pause, and thread B gets a token at once. The wait A began is still logged to its end."""
    clock = Clock()
    server = Server(unavailable(), token("ya29.first", NOW + timedelta(minutes=10)))
    monkeypatch.setattr(_deployment_credentials, "_open", server)
    cache = _TokenCache(GOOGLE_TOKEN, clock)
    sleep, pausing, resume = held_pause(clock)
    outcome: dict = {}

    def first():
        credentials = DeploymentGoogleCredentials(identity(), now=lambda: NOW, cache=cache)
        with _deadline.within(_deadline.Deadline(clock() + 600.0, clock, sleep)):
            credentials.refresh(None)
        return credentials.token

    a = _thread("first", first, outcome)
    try:
        assert pausing.wait(5), "A's request was refused and A paused"
        cache.clear()
        credentials = DeploymentGoogleCredentials(identity(), now=lambda: NOW, cache=cache)
        with deadline_in(clock, 600.0):
            credentials.refresh(None)
    finally:
        resume.set()
        a.join(5)

    assert credentials.token == "ya29.first" and outcome.get("value") == "ya29.first"
    assert len(server.requests) == 2, "B asked at once, and A found B's token"
    assert [message for _, message in waits(caplog)] == [
        f"Waiting for the workspace Google token: {REFUSAL}",
        "Got the workspace Google token after waiting 0.0 s; failed requests: 1",
    ]


def test_ordinary_work_past_its_budget_asks_once_the_pause_is_over(monkeypatch):
    """A refresh for a leg's ordinary work past its budget still gets its one request, with the
    full timeout, but no sooner than the pause another thread's refusal left."""
    clock = Clock()
    server = Server(unavailable(), token("ya29.first", NOW + timedelta(minutes=10)))
    sent: list[tuple[str, float, float]] = []

    def opened(request, timeout, *_: object):
        sent.append((threading.current_thread().name, clock(), timeout))
        return server(request, timeout)

    monkeypatch.setattr(_deployment_credentials, "_open", opened)
    cache = _TokenCache(GOOGLE_TOKEN, clock)
    sleep, pausing, resume = held_pause(clock)
    outcome_a: dict = {}
    outcome_b: dict = {}

    def first():
        credentials = DeploymentGoogleCredentials(identity(), now=lambda: NOW, cache=cache)
        with _deadline.within(_deadline.Deadline(clock() + 600.0, clock, sleep)):
            credentials.refresh(None)
        return credentials.token

    def late():
        credentials = DeploymentGoogleCredentials(identity(), now=lambda: NOW, cache=cache)
        with deadline_in(clock, -5.0):
            credentials.refresh(None)
        return credentials.token

    a = _thread("first", first, outcome_a)
    try:
        assert pausing.wait(5)
        b = _thread("late", late, outcome_b)
        b.join(5)
        assert not b.is_alive()
    finally:
        resume.set()
        a.join(5)

    assert sent == [("first", 100.0, 30), ("late", 100.5, 30)]
    assert outcome_b.get("value") == "ya29.first" and outcome_a.get("value") == "ya29.first"


@pytest.mark.parametrize(
    "reply",
    [
        {"accessToken": "", "expiresAt": "2026-11-05T12:10:00Z"},
        {"accessToken": "ya29", "expiresAt": "2026-11-05T12:00:10Z"},
        {"accessToken": "ya29", "expiresAt": "2026-11-05T12:10:00"},
        {"accessToken": "ya29"},
    ],
)
def test_an_invalid_token_fails_the_refresh(monkeypatch, reply):
    monkeypatch.setattr(_deployment_credentials, "_open", Server(reply))
    credentials = DeploymentGoogleCredentials(
        identity(), now=lambda: NOW, cache=_TokenCache(GOOGLE_TOKEN)
    )

    with pytest.raises(RefreshError):
        credentials.refresh(None)


def test_a_missing_oidc_token_fails_the_refresh(monkeypatch):
    def unavailable():
        raise _runtime_context.RuntimeContextUnavailableError("no token")

    server = Server()
    monkeypatch.setattr(_deployment_credentials, "_open", server)
    credentials = DeploymentGoogleCredentials(
        identity(unavailable), now=lambda: NOW, cache=_TokenCache(GOOGLE_TOKEN)
    )

    with pytest.raises(RefreshError):
        credentials.refresh(None)
    assert server.requests == []


def test_the_oidc_token_falls_back_to_the_environment(monkeypatch):
    monkeypatch.setitem(__import__("sys").modules, "vercel.oidc", None)
    monkeypatch.setenv("VERCEL_OIDC_TOKEN", "from-env")

    assert _deployment_credentials._vercel_oidc_token() == "from-env"


# Transport


@contextmanager
def responding(raw: bytes, *, stall: bool = False) -> Iterator[DeploymentIdentity]:
    """A local SegmentStream that writes ``raw`` as its whole answer to every request, then
    closes the connection or, with ``stall``, holds it open sending nothing more; and the
    identity that reaches it through the real opener."""
    import http.server

    released = threading.Event()

    class Handler(http.server.BaseHTTPRequestHandler):
        def do_POST(self) -> None:  # noqa: N802 - the standard library's name
            self.rfile.read(int(self.headers.get("Content-Length") or 0))
            self.wfile.write(raw)
            self.wfile.flush()
            if stall:
                released.wait(10)
            self.close_connection = True

        def log_message(self, *_: object) -> None:
            pass

    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        url = f"http://127.0.0.1:{server.server_address[1]}"
        yield DeploymentIdentity(url, WORKSPACE_ID, "org_acme", lambda: "oidc-token")
    finally:
        released.set()
        server.shutdown()
        server.server_close()


#: A chunked answer that breaks off inside its first chunk.
TRUNCATED_CHUNKED = (
    b"HTTP/1.1 200 OK\r\nContent-Type: application/json\r\nTransfer-Encoding: chunked\r\n\r\n"
    b'40\r\n{"name": "orders'
)
#: A refusal whose body never arrives.
STALLED_REFUSAL = (
    b"HTTP/1.1 503 Service Unavailable\r\nContent-Type: application/json\r\n"
    b"Content-Length: 200\r\n\r\n"
)


def test_a_truncated_chunked_answer_reads_as_an_unreachable_segmentstream():
    with responding(TRUNCATED_CHUNKED) as reached:
        with pytest.raises(_deployment_credentials.SegmentStreamUnavailableError) as raised:
            reached.send("/pipeline/schedules/check", timeout=5)

    assert str(raised.value) == "SegmentStream is temporarily unreachable from the deployment."
    assert isinstance(raised.value.__cause__, http.client.IncompleteRead)


def test_a_refusal_whose_body_times_out_reads_as_an_unreachable_segmentstream():
    with responding(STALLED_REFUSAL, stall=True) as reached:
        with pytest.raises(_deployment_credentials.SegmentStreamUnavailableError) as raised:
            reached.send("/pipeline/schedules/check", timeout=0.5)

    assert str(raised.value) == "SegmentStream is temporarily unreachable from the deployment."
    assert isinstance(raised.value.__cause__, TimeoutError)
    # The refusal stays in the chain behind the failure to read it.
    assert isinstance(raised.value.__cause__.__context__, HTTPError)
    assert raised.value.__cause__.__context__.code == 503


class Breaking:
    """A response body whose read fails with ``error``."""

    def __init__(self, error: BaseException) -> None:
        self.error = error

    def read(self, *_: object) -> bytes:
        raise self.error

    def close(self) -> None:
        pass


def refusal_unread(status: int, error: BaseException) -> HTTPError:
    """SegmentStream's refusal with ``status``, whose body fails to arrive with ``error``."""
    return HTTPError("url", status, "refused", {}, Breaking(error))  # type: ignore[arg-type]


TRANSPORT_FAILURES = [
    http.client.IncompleteRead(b"{", 63),
    http.client.BadStatusLine("garbage"),
    http.client.LineTooLong("header line"),
    http.client.RemoteDisconnected("closed"),
    ConnectionResetError("reset"),
    TimeoutError("timed out"),
]
TRANSPORT_IDS = [type(error).__name__ for error in TRANSPORT_FAILURES]


@pytest.mark.parametrize("failure", TRANSPORT_FAILURES, ids=TRANSPORT_IDS)
def test_a_failed_transport_reads_as_an_unreachable_segmentstream(monkeypatch, failure):
    server = Server(failure)
    monkeypatch.setattr(_deployment_credentials, "_open", server)

    with pytest.raises(_deployment_credentials.SegmentStreamUnavailableError) as raised:
        identity().post("/pipeline/schedules/check")

    assert raised.value.__cause__ is failure
    # Never sent again here.
    assert len(server.requests) == 1


def test_a_url_the_transport_cannot_use_is_configuration_and_never_tried_again(monkeypatch):
    failure = http.client.InvalidURL("nonnumeric port: 'notaport'")
    server = Server(failure, failure, token("ya29.first", NOW + timedelta(minutes=10)))
    monkeypatch.setattr(_deployment_credentials, "_open", server)
    clock = Clock()
    credentials = DeploymentGoogleCredentials(
        identity(), now=lambda: NOW, cache=_TokenCache(GOOGLE_TOKEN, clock)
    )

    with pytest.raises(_runtime_context.RuntimeContextError) as raised:
        identity().post("/pipeline/schedules/check")
    assert not isinstance(raised.value, _deployment_credentials.SegmentStreamUnavailableError)
    assert raised.value.__cause__ is failure

    # A token request is not sent again for it, as it is for a failed transport.
    with deadline_in(clock, 600.0), pytest.raises(RefreshError) as refused:
        credentials.refresh(None)
    assert not is_transient(refused.value)
    assert len(server.requests) == 2 and clock() == 100.0, "no pause, no second token request"


@pytest.mark.parametrize("status", [503, 403, 400])
@pytest.mark.parametrize("failure", TRANSPORT_FAILURES, ids=TRANSPORT_IDS)
def test_a_refusal_whose_body_fails_to_arrive_reads_as_unreachable(monkeypatch, status, failure):
    server = Server(refusal_unread(status, failure))
    monkeypatch.setattr(_deployment_credentials, "_open", server)

    with pytest.raises(_deployment_credentials.SegmentStreamUnavailableError) as raised:
        identity().post("/pipeline/schedules/check")

    assert raised.value.__cause__ is failure
    assert len(server.requests) == 1


@pytest.mark.parametrize(
    "interruption",
    [asyncio.CancelledError(), KeyboardInterrupt(), SystemExit(1)],
    ids=["cancelled", "interrupted", "exiting"],
)
@pytest.mark.parametrize("where", ["request", "refusal body"])
def test_cancellation_and_interrupts_propagate_as_they_are(monkeypatch, interruption, where):
    def interrupted(*_: object) -> bytes:
        raise interruption if where == "request" else refusal_unread(503, interruption)

    monkeypatch.setattr(_deployment_credentials, "_open", interrupted)

    with pytest.raises(type(interruption)) as raised:
        identity().post("/pipeline/schedules/check")

    assert raised.value is interruption


# The callers of the transport, for the failures it now reads as an unreachable SegmentStream.


@pytest.mark.parametrize(
    "failure",
    [http.client.IncompleteRead(b"{", 63), refusal_unread(503, TimeoutError("timed out"))],
    ids=["truncated", "refusal unread"],
)
def test_a_token_request_whose_answer_breaks_off_is_tried_again(monkeypatch, failure):
    server = Server(failure, token("ya29.first", NOW + timedelta(minutes=10)))
    monkeypatch.setattr(_deployment_credentials, "_open", server)
    clock = Clock()
    credentials = DeploymentGoogleCredentials(
        identity(), now=lambda: NOW, cache=_TokenCache(GOOGLE_TOKEN, clock)
    )

    with deadline_in(clock, 60.0):
        credentials.refresh(None)

    assert credentials.token == "ya29.first" and len(server.requests) == 2
    assert clock() > 100.0, "it paused before asking again, as after any passing failure"


def test_a_token_request_whose_answer_breaks_off_fails_retryably_at_the_deadline(monkeypatch):
    server = Server(http.client.IncompleteRead(b"{", 63))
    monkeypatch.setattr(_deployment_credentials, "_open", server)
    clock = Clock()
    credentials = DeploymentGoogleCredentials(
        identity(), now=lambda: NOW, cache=_TokenCache(GOOGLE_TOKEN, clock)
    )

    with deadline_in(clock, 0.0), pytest.raises(RefreshError) as raised:
        credentials.refresh(None)

    assert is_transient(raised.value)
    assert len(server.requests) == 1


@pytest.mark.parametrize(
    "failure",
    [http.client.IncompleteRead(b"{", 63), refusal_unread(503, TimeoutError("timed out"))],
    ids=["truncated", "refusal unread"],
)
def test_a_secret_whose_answer_breaks_off_passes_to_the_step(monkeypatch, failure):
    server = Server(failure)
    monkeypatch.setattr(_deployment_credentials, "_open", server)

    with pytest.raises(_deployment_credentials.SegmentStreamUnavailableError) as raised:
        DeploymentCredentialsProvider(identity()).get_secret("acme-api-token")

    assert is_transient(raised.value)
    assert len(server.requests) == 1


@pytest.mark.parametrize(
    "failure",
    [http.client.IncompleteRead(b"{", 63), refusal_unread(503, TimeoutError("timed out"))],
    ids=["truncated", "refusal unread"],
)
def test_an_evaluation_whose_answer_breaks_off_reads_as_unanswered(monkeypatch, failure):
    server = Server(failure)
    monkeypatch.setattr(_deployment_credentials, "_open", server)

    with pytest.raises(RuntimeContextUnavailableError) as raised:
        DeploymentCredentialsProvider(identity()).evaluation_request("acme_evaluation", EVALUATION)

    assert type(raised.value) is RuntimeContextUnavailableError
    assert str(raised.value) == "Evaluation service is unavailable."
    # Never sent again: whether it was made, and billed, is unknown.
    assert len(server.requests) == 1


# Schedules


def test_a_schedule_s_state_is_asked_by_name_with_the_deployment_identity(monkeypatch):
    server = Server({"name": "orders_morning", "state": "active"})
    monkeypatch.setattr(_deployment_credentials, "_open", server)

    assert schedule_state(identity(), "orders_morning") == SCHEDULE_ACTIVE

    [request] = server.requests
    assert request.full_url == f"{WORKSPACE_URL}/pipeline/schedules/check"
    assert request.get_method() == "POST"
    assert json.loads(request.data) == {"name": "orders_morning"}
    assert request.get_header("Content-type") == "application/json"
    assert request.get_header("X-segmentstream-runtime-identity") == "oidc-token"
    assert request.get_header("X-segmentstream-organization-id") == "org_acme"


def test_a_schedule_s_state_is_never_kept(monkeypatch):
    server = Server(
        {"name": "orders_morning", "state": "paused"},
        {"name": "orders_morning", "state": "active"},
    )
    monkeypatch.setattr(_deployment_credentials, "_open", server)

    assert schedule_state(identity(), "orders_morning") == "paused"
    assert schedule_state(identity(), "orders_morning") == "active"
    assert len(server.requests) == 2


@pytest.mark.parametrize(
    ("reply", "error"),
    [
        (unavailable(), _deployment_credentials.SegmentStreamUnavailableError),
        (answer(403, "runtime_value_not_granted"), RuntimeValueNotGrantedError),
        (answer(401, "runtime_unauthorized"), RuntimeContextRefusedError),
        (answer(400, "invalid_request"), RuntimeContextError),
        (OSError("unreachable"), _deployment_credentials.SegmentStreamUnavailableError),
    ],
)
def test_a_schedule_s_state_segmentstream_refuses_is_raised_once(monkeypatch, reply, error):
    server = Server(reply)
    monkeypatch.setattr(_deployment_credentials, "_open", server)

    with pytest.raises(error):
        schedule_state(identity(), "orders_morning")
    assert len(server.requests) == 1


@pytest.mark.parametrize(
    "reply",
    [
        {"name": "orders_evening", "state": "active"},
        {"state": "active"},
        {"name": "orders_morning", "state": None},
        {"name": "orders_morning", "state": "ACTIVE"},
        {"name": "orders_morning", "state": "x" * 65},
        ["active"],
    ],
)
def test_an_invalid_schedule_state_is_refused(monkeypatch, reply):
    monkeypatch.setattr(_deployment_credentials, "_open", Server(reply))

    with pytest.raises(RuntimeContextError, match="invalid schedule state"):
        schedule_state(identity(), "orders_morning")


TICK = datetime(2026, 11, 17, 6, 0, tzinfo=UTC)


@pytest.mark.parametrize(
    ("outcome", "sent"),
    [
        (
            {"run_id": "8b9cad0e-1f2a-5b3c-8d4e-5f6a7b8c9d0e"},
            {"outcome": "started", "runId": "8b9cad0e-1f2a-5b3c-8d4e-5f6a7b8c9d0e"},
        ),
        ({"reason": "PlanError"}, {"outcome": "failed", "reason": "PlanError"}),
    ],
    ids=["started", "failed"],
)
def test_a_tick_s_outcome_is_reported_once_with_the_deployment_identity(monkeypatch, outcome, sent):
    server = Server({"name": "orders_morning", "state": "active"})
    monkeypatch.setattr(_deployment_credentials, "_open", server)

    assert report_schedule_tick(identity(), "orders_morning", TICK, **outcome) == SCHEDULE_ACTIVE

    [request] = server.requests
    assert request.full_url == f"{WORKSPACE_URL}/pipeline/schedules/ticks"
    assert request.get_method() == "POST"
    assert json.loads(request.data) == {
        "name": "orders_morning",
        "tick": "2026-11-17T06:00:00+00:00",
        **sent,
    }
    assert request.get_header("X-segmentstream-runtime-identity") == "oidc-token"
    assert request.get_header("X-segmentstream-organization-id") == "org_acme"


@pytest.mark.parametrize("outcome", [{}, {"run_id": "run", "reason": "PlanError"}])
def test_a_tick_s_outcome_is_a_run_or_a_reason(monkeypatch, outcome):
    server = Server()
    monkeypatch.setattr(_deployment_credentials, "_open", server)

    with pytest.raises(ValueError):
        report_schedule_tick(identity(), "orders_morning", TICK, **outcome)
    assert server.requests == []


def test_a_refused_tick_report_is_raised_once_and_an_invalid_answer_refused(monkeypatch):
    server = Server(answer(403, "runtime_value_not_granted"))
    monkeypatch.setattr(_deployment_credentials, "_open", server)

    with pytest.raises(RuntimeValueNotGrantedError):
        report_schedule_tick(identity(), "orders_morning", TICK, reason="PlanError")
    assert len(server.requests) == 1

    monkeypatch.setattr(
        _deployment_credentials, "_open", Server({"name": "orders_evening", "state": "active"})
    )
    with pytest.raises(RuntimeContextError, match="invalid schedule state"):
        report_schedule_tick(identity(), "orders_morning", TICK, reason="PlanError")


RUN_FAILED = {
    "id": "6f1c1d2e-3a4b-5c6d-7e8f-9a0b1c2d3e4f",
    "type": "job_run.failed",
    "at": "2026-11-17T06:04:00.000000+00:00",
    "run": {"id": "8b9cad0e-1f2a-5b3c-8d4e-5f6a7b8c9d0e", "job": "daily_ads_sync"},
    "failure": {"code": "pipeline_step_failed", "steps": ["load_campaigns"]},
}


def test_a_run_s_outcome_is_reported_once_as_its_platform_event(monkeypatch):
    server = Server({"recorded": True})
    monkeypatch.setattr(_deployment_credentials, "_open", server)

    report_run_outcome(identity(), RUN_FAILED)

    [request] = server.requests
    assert request.full_url == f"{WORKSPACE_URL}/pipeline/runs/outcomes"
    assert request.get_method() == "POST"
    assert json.loads(request.data) == {"event": RUN_FAILED}
    assert request.get_header("X-segmentstream-runtime-identity") == "oidc-token"
    assert request.get_header("X-segmentstream-organization-id") == "org_acme"


def test_a_refused_run_report_is_raised_once(monkeypatch):
    server = Server(answer(403, "runtime_value_not_granted"))
    monkeypatch.setattr(_deployment_credentials, "_open", server)

    with pytest.raises(RuntimeValueNotGrantedError):
        report_run_outcome(identity(), RUN_FAILED)
    assert len(server.requests) == 1


# Connections


def test_connections_are_described_once_and_called_through_the_ontology_grant(monkeypatch):
    server = Server(
        {"key": "acme_api", "apis": {"rest": "https://api.acme.example/v1"}, "defaultApi": "rest"}
    )
    monkeypatch.setattr(_deployment_credentials, "_open", server)
    provider = DeploymentCredentialsProvider(identity())

    with attributed_to(RUN_ID):
        first = provider.get_connection_configuration("acme_api")
        url, headers = provider.get_connection_request("acme_api")

    assert first.apis == {"rest": "https://api.acme.example/v1/"}
    assert first.default_api == "rest"
    assert url == f"{WORKSPACE_URL}/ontology/connections/acme_api/request"
    assert headers == {
        "X-SegmentStream-Runtime-Identity": "oidc-token",
        "X-SegmentStream-Organization-Id": "org_acme",
        "X-SegmentStream-Run-Id": RUN_ID,
    }
    [described] = server.requests
    assert described.full_url == f"{WORKSPACE_URL}/ontology/connections/acme_api/describe"


def test_an_undeclared_connection_is_not_granted(monkeypatch):
    body = json.dumps({"error": "connection_not_granted"}).encode()
    monkeypatch.setattr(
        _deployment_credentials,
        "_open",
        Server(HTTPError("url", 403, "Forbidden", {}, io.BytesIO(body))),
    )

    with pytest.raises(RuntimeValueNotGrantedError):
        DeploymentCredentialsProvider(identity()).get_connection_configuration("other_api")


def test_a_description_of_another_connection_is_refused(monkeypatch):
    monkeypatch.setattr(
        _deployment_credentials,
        "_open",
        Server(
            {
                "key": "other_api",
                "apis": {"rest": "https://api.acme.example/v1"},
                "defaultApi": None,
            }
        ),
    )

    with pytest.raises(_runtime_context.RuntimeContextError):
        DeploymentCredentialsProvider(identity()).get_connection_configuration("acme_api")


# Secrets


def secret(name, value, version=1):
    return {"name": name, "value": value, "version": version}


def test_a_declared_secret_is_resolved_with_the_deployment_identity(monkeypatch):
    server = Server(secret("acme-api-token", "first-value", 3))
    monkeypatch.setattr(_deployment_credentials, "_open", server)
    provider = DeploymentCredentialsProvider(identity())

    with attributed_to(RUN_ID):
        assert provider.get_secret("acme-api-token") == "first-value"

    [request] = server.requests
    assert request.full_url == f"{WORKSPACE_URL}/pipeline/secrets/acme-api-token/resolve"
    assert request.get_method() == "POST"
    assert request.data == b"{}"
    assert request.get_header("X-segmentstream-runtime-identity") == "oidc-token"
    assert request.get_header("X-segmentstream-organization-id") == "org_acme"
    assert request.get_header("X-segmentstream-run-id") == RUN_ID


def test_a_secret_is_kept_for_the_run_and_read_again_by_the_next(monkeypatch):
    server = Server(
        secret("acme-api-token", "first-value"),
        secret("acme-api-token", "rotated-value", 2),
    )
    monkeypatch.setattr(_deployment_credentials, "_open", server)
    provider = DeploymentCredentialsProvider(identity())

    with attributed_to(RUN_ID):
        assert provider.get_secret("acme-api-token") == "first-value"
        assert provider.get_secret("acme-api-token") == "first-value"
    assert len(server.requests) == 1

    # The process outlives the run: the next run reads the secret as it is now.
    with attributed_to("1f4b3c3e-1f5d-4c4e-9b7d-1c2b3a4d5e6f"):
        assert provider.get_secret("acme-api-token") == "rotated-value"
    assert len(server.requests) == 2


def test_outside_a_run_a_secret_is_read_each_time(monkeypatch):
    server = Server(secret("acme-api-token", "first-value"), secret("acme-api-token", "second"))
    monkeypatch.setattr(_deployment_credentials, "_open", server)
    provider = DeploymentCredentialsProvider(identity())

    assert provider.get_secret("acme-api-token") == "first-value"
    assert provider.get_secret("acme-api-token") == "second"
    assert server.requests[0].get_header("X-segmentstream-run-id") is None


def test_only_the_runs_read_most_recently_keep_their_secrets(monkeypatch):
    runs = [f"{index:08x}-1f5d-4c4e-9b7d-1c2b3a4d5e6f" for index in range(18)]
    server = Server(*(secret("acme-api-token", f"value-{index}") for index in range(19)))
    monkeypatch.setattr(_deployment_credentials, "_open", server)
    provider = DeploymentCredentialsProvider(identity())

    for run in runs[:16]:
        with attributed_to(run):
            provider.get_secret("acme-api-token")
    with attributed_to(runs[0]):
        # Read most recently now, so it is not the one forgotten next.
        assert provider.get_secret("acme-api-token") == "value-0"
    for run in runs[16:]:
        with attributed_to(run):
            provider.get_secret("acme-api-token")
    assert len(server.requests) == 18

    with attributed_to(runs[0]):
        assert provider.get_secret("acme-api-token") == "value-0"
    with attributed_to(runs[1]):
        assert provider.get_secret("acme-api-token") == "value-18", "forgotten, read again"
    assert len(server.requests) == 19


def test_concurrent_callers_of_a_run_share_one_request(monkeypatch):
    release = threading.Event()
    sent = threading.Event()
    requests = []

    def opened(request, timeout, *_: object):
        requests.append(request)
        sent.set()
        assert release.wait(5)
        return json.dumps(secret("acme-api-token", "shared-value")).encode()

    monkeypatch.setattr(_deployment_credentials, "_open", opened)
    provider = DeploymentCredentialsProvider(identity())
    values: list[str] = []

    def read():
        with attributed_to(RUN_ID):
            values.append(provider.get_secret("acme-api-token"))

    threads = [threading.Thread(target=read) for _ in range(4)]
    threads[0].start()
    assert sent.wait(5)
    for thread in threads[1:]:
        thread.start()
    time.sleep(0.05)
    release.set()
    for thread in threads:
        thread.join(5)

    assert values == ["shared-value"] * 4
    assert len(requests) == 1


def test_concurrent_callers_share_a_failure_which_is_not_kept(monkeypatch):
    release = threading.Event()
    sent = threading.Event()
    replies = [unavailable(), secret("acme-api-token", "later-value")]

    def opened(request, timeout, *_: object):
        reply = replies.pop(0)
        if isinstance(reply, Exception):
            sent.set()
            assert release.wait(5)
            raise reply
        return json.dumps(reply).encode()

    monkeypatch.setattr(_deployment_credentials, "_open", opened)
    provider = DeploymentCredentialsProvider(identity())
    failures: list[BaseException] = []

    def read():
        with attributed_to(RUN_ID):
            try:
                provider.get_secret("acme-api-token")
            except _deployment_credentials.SegmentStreamUnavailableError as error:
                failures.append(error)

    threads = [threading.Thread(target=read) for _ in range(3)]
    threads[0].start()
    assert sent.wait(5)
    for thread in threads[1:]:
        thread.start()
    time.sleep(0.05)
    release.set()
    for thread in threads:
        thread.join(5)

    assert len(failures) == 3 and len({id(error) for error in failures}) == 1
    with attributed_to(RUN_ID):
        assert provider.get_secret("acme-api-token") == "later-value"
    assert replies == []


def test_an_undeclared_secret_is_not_granted(monkeypatch):
    monkeypatch.setattr(
        _deployment_credentials, "_open", Server(answer(403, "runtime_value_not_granted"))
    )

    with attributed_to(RUN_ID), pytest.raises(RuntimeValueNotGrantedError) as raised:
        DeploymentCredentialsProvider(identity()).get_secret("other-token")
    assert "runtime_value_not_granted" in str(raised.value)


def test_a_passing_failure_reaches_the_caller_as_it_is(monkeypatch):
    """Through the public accessor too: a retryable refusal is not mistaken for a missing run."""
    monkeypatch.setattr(_deployment_credentials, "_open", Server(unavailable()))
    monkeypatch.setattr(
        _runtime_context,
        "_cached_provider",
        DeploymentCredentialsProvider(identity()),
    )

    with (
        attributed_to(RUN_ID),
        pytest.raises(_deployment_credentials.SegmentStreamUnavailableError) as raised,
    ):
        _runtime_context.get_secret("acme-api-token")
    assert "runtime_credentials_unavailable" in str(raised.value)


@pytest.mark.parametrize(
    "reply",
    [
        secret("other-token", "must-not-leak"),
        {"name": "acme-api-token", "value": "must-not-leak"},
        {"name": "acme-api-token", "value": "must-not-leak", "version": 1, "extra": True},
        ["must-not-leak"],
    ],
)
def test_an_invalid_secret_is_refused_without_its_value(monkeypatch, reply):
    monkeypatch.setattr(_deployment_credentials, "_open", Server(reply))

    with attributed_to(RUN_ID), pytest.raises(_runtime_context.RuntimeContextError) as raised:
        DeploymentCredentialsProvider(identity()).get_secret("acme-api-token")
    assert "must-not-leak" not in str(raised.value)
    assert raised.value.__cause__ is None and raised.value.__context__ is None


@pytest.mark.parametrize("character", ["a", "\n", "\x01", "\u20ac"])
def test_the_longest_secret_is_read_however_its_json_is_escaped(monkeypatch, character):
    # A value may hold 65,536 UTF-8 bytes, and JSON writes a control character as six.
    value = character * (65_536 // len(character.encode()))
    server = Server(secret("acme-api-token", value))
    monkeypatch.setattr(_deployment_credentials, "_open", server)

    with attributed_to(RUN_ID):
        assert DeploymentCredentialsProvider(identity()).get_secret("acme-api-token") == value


def test_a_secret_answer_past_its_limit_is_refused(monkeypatch):
    def server(request, timeout, *_: object):
        return b" " * (6 * 65_536 + 1_024 + 1)

    monkeypatch.setattr(_deployment_credentials, "_open", server)

    with attributed_to(RUN_ID), pytest.raises(_runtime_context.RuntimeContextError) as raised:
        DeploymentCredentialsProvider(identity()).get_secret("acme-api-token")
    assert str(raised.value) == "SegmentStream returned an invalid response."


def test_other_answers_keep_the_shorter_limit(monkeypatch):
    def server(request, timeout, *_: object):
        return b" " * 65_537

    monkeypatch.setattr(_deployment_credentials, "_open", server)

    with pytest.raises(_runtime_context.RuntimeContextError) as raised:
        DeploymentCredentialsProvider(identity()).get_connection_configuration("acme")
    assert str(raised.value) == "SegmentStream returned an invalid response."


# Evaluations

QUESTIONS = {"relevant": {"type": "boolean", "instructions": "Is this a buyer?"}}
EVALUATION = {"state": {"title": "Head of Learning"}, "questions": QUESTIONS}


class Evaluating(Server):
    """Answers as :class:`Server` does, and records the timeout each request is sent with."""

    def __init__(self, *replies):
        super().__init__(*replies)
        self.timeouts: list[float] = []

    def __call__(self, request, timeout, *_: object):
        self.timeouts.append(timeout)
        return super().__call__(request, timeout)


def test_an_evaluation_is_sent_once_with_the_deployment_identity(monkeypatch):
    answers = {"relevant": {"type": "boolean", "probability": 0.7}}
    server = Evaluating({"answers": answers, "usage": {"inputTokens": 9}})
    monkeypatch.setattr(_deployment_credentials, "_open", server)

    with attributed_to(RUN_ID):
        result = DeploymentCredentialsProvider(identity()).evaluation_request(
            "acme_evaluation", EVALUATION
        )

    assert result == {"answers": answers, "usage": {"inputTokens": 9}}
    [request] = server.requests
    assert request.full_url == f"{WORKSPACE_URL}/pipeline/connections/acme_evaluation/evaluate"
    assert request.get_method() == "POST"
    assert json.loads(request.data) == EVALUATION
    assert request.get_header("Content-type") == "application/json"
    assert request.get_header("X-segmentstream-runtime-identity") == "oidc-token"
    assert request.get_header("X-segmentstream-organization-id") == "org_acme"
    assert request.get_header("X-segmentstream-run-id") == RUN_ID
    # A managed run's timeout for an evaluation, which a model may need minutes of.
    assert server.timeouts == [_managed_credentials._BROKER_REQUEST_TIMEOUT_SECONDS] == [285]


def test_an_evaluation_late_in_a_leg_keeps_its_whole_timeout(monkeypatch):
    """One try with a managed run's timeout, whatever the leg's budget has left: a billed call
    is never cut short by the leg."""
    clock = Clock()
    server = Evaluating({"answers": {}}, {"answers": {}})
    monkeypatch.setattr(_deployment_credentials, "_open", server)

    with deadline_in(clock, 2):
        DeploymentCredentialsProvider(identity()).evaluation_request("acme_evaluation", EVALUATION)
    with deadline_in(clock, -5):
        DeploymentCredentialsProvider(identity()).evaluation_request("acme_evaluation", EVALUATION)

    assert server.timeouts == [285, 285]
    assert clock.now == 100.0


def managed_evaluation_failure(monkeypatch, reply):
    """What a managed run's provider raises for the same answer from SegmentStream."""
    from segmentstream import _managed_credentials

    class Opener:
        def open(self, request, timeout):
            raise reply

    monkeypatch.setattr(_managed_credentials, "build_opener", lambda *_handlers: Opener())
    provider = ManagedExecutionCredentialsProvider(
        broker_url="https://broker.example.test/api/internal/v1", grant="grant", run_id=RUN_ID
    )
    try:
        provider.evaluation_request("acme_evaluation", EVALUATION)
    except Exception as error:  # noqa: BLE001 - the error is what is compared
        return error
    raise AssertionError("the managed provider did not fail")


@pytest.mark.parametrize(
    ("status", "code", "error", "message"),
    [
        (400, "invalid_connection", ValueError, "was rejected; check its state and questions"),
        (403, "connection_not_granted", RuntimeValueNotGrantedError, "was not granted"),
        (403, "runtime_value_not_granted", RuntimeValueNotGrantedError, "was not granted"),
        (409, "runtime_credentials_unavailable", RuntimeContextError, "Declare this key"),
        (503, "connection_provider_refused", RuntimeContextRefusedError, "will not succeed"),
        (503, "runtime_credentials_unavailable", RuntimeContextUnavailableError, "temporarily"),
        (429, "rate_limited", RuntimeContextUnavailableError, "temporarily unavailable"),
        (401, "runtime_unauthorized", RuntimeContextError, "rejected this execution"),
    ],
)
def test_an_evaluations_failure_reads_as_a_managed_runs(monkeypatch, status, code, error, message):
    server = Server(answer(status, code))
    monkeypatch.setattr(_deployment_credentials, "_open", server)

    with pytest.raises(error, match=message) as raised:
        DeploymentCredentialsProvider(identity()).evaluation_request("acme_evaluation", EVALUATION)

    managed = managed_evaluation_failure(monkeypatch, answer(status, code))
    assert type(raised.value) is type(managed)
    assert str(raised.value) == str(managed)
    assert str(raised.value).endswith("(request req-1).")
    # Never sent again: an evaluation is billed once it is made.
    assert len(server.requests) == 1


def test_a_refused_evaluation_disallows_retries(monkeypatch):
    monkeypatch.setattr(
        _deployment_credentials, "_open", Server(answer(503, "connection_provider_refused"))
    )

    with pytest.raises(RuntimeContextRefusedError) as raised:
        DeploymentCredentialsProvider(identity()).evaluation_request("acme_evaluation", EVALUATION)
    assert raised.value.allow_retries is False


@pytest.mark.parametrize("failure", [TimeoutError("timed out"), OSError("unreachable")])
def test_an_evaluation_segmentstream_does_not_answer_reads_as_a_managed_runs(monkeypatch, failure):
    server = Server(failure)
    monkeypatch.setattr(_deployment_credentials, "_open", server)

    with pytest.raises(RuntimeContextUnavailableError) as raised:
        DeploymentCredentialsProvider(identity()).evaluation_request("acme_evaluation", EVALUATION)

    managed = managed_evaluation_failure(monkeypatch, failure)
    assert type(raised.value) is type(managed) is RuntimeContextUnavailableError
    assert str(raised.value) == str(managed) == "Evaluation service is unavailable."
    # Never sent again: whether it was made, and billed, is unknown.
    assert len(server.requests) == 1


@pytest.mark.parametrize("reply", [{"usage": {}}, {"answers": []}, ["answers"]])
def test_an_invalid_evaluation_answer_is_refused(monkeypatch, reply):
    monkeypatch.setattr(_deployment_credentials, "_open", Server(reply))

    with pytest.raises(RuntimeContextError, match="Invalid evaluation response"):
        DeploymentCredentialsProvider(identity()).evaluation_request("acme_evaluation", EVALUATION)


def test_the_evaluation_client_works_in_a_deployed_service(monkeypatch):
    deployed(monkeypatch, VERCEL_OIDC_TOKEN="oidc-token")
    monkeypatch.setitem(__import__("sys").modules, "vercel.oidc", None)
    server = Server({"answers": {"relevant": {"type": "boolean", "probability": 0.2}}})
    monkeypatch.setattr(_deployment_credentials, "_open", server)

    result = (
        _runtime_context.get_connection("acme_evaluation")
        .evaluation_client()
        .evaluate(state="Head of Learning", questions=QUESTIONS)
    )

    assert result == {"answers": {"relevant": {"type": "boolean", "probability": 0.2}}}
    [request] = server.requests
    assert request.full_url == f"{WORKSPACE_URL}/pipeline/connections/acme_evaluation/evaluate"
    assert json.loads(request.data) == {"state": "Head of Learning", "questions": QUESTIONS}


@contextmanager
def answering(body: bytes) -> Iterator[DeploymentIdentity]:
    """A local SegmentStream that answers every request with ``body``, and the identity that
    reaches it through the real opener."""
    import http.server

    class Handler(http.server.BaseHTTPRequestHandler):
        def do_POST(self) -> None:  # noqa: N802 - the standard library's name
            self.rfile.read(int(self.headers.get("Content-Length") or 0))
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *_: object) -> None:
            pass

    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        url = f"http://127.0.0.1:{server.server_address[1]}"
        yield DeploymentIdentity(url, WORKSPACE_ID, "org_acme", lambda: "oidc-token")
    finally:
        server.shutdown()
        server.server_close()


def answer_of(size: int) -> bytes:
    """A valid evaluation answer of exactly ``size`` bytes."""
    empty = json.dumps({"answers": {"relevant": {"reason": ""}}}).encode()
    return json.dumps({"answers": {"relevant": {"reason": "x" * (size - len(empty))}}}).encode()


MAXIMUM_EVALUATION_BYTES = 4 * 1_048_576


@pytest.mark.parametrize("size", [498_903, MAXIMUM_EVALUATION_BYTES])
def test_an_evaluation_answer_up_to_a_managed_runs_limit_is_read_whole(size):
    body = answer_of(size)
    assert len(body) == size

    with answering(body) as reached:
        result = DeploymentCredentialsProvider(reached).evaluation_request(
            "acme_evaluation", EVALUATION
        )

    assert result == json.loads(body)


@pytest.mark.parametrize(
    ("body", "message"),
    [
        (answer_of(MAXIMUM_EVALUATION_BYTES + 1), "Evaluation response is too large."),
        (b"{not json", "Invalid evaluation response."),
        (json.dumps({"usage": {}}).encode(), "Invalid evaluation response."),
    ],
    ids=["over-the-limit", "not-json", "no-answers"],
)
def test_an_unusable_evaluation_answer_reads_as_a_managed_runs(body, message):
    with answering(body) as reached, pytest.raises(RuntimeContextError) as raised:
        DeploymentCredentialsProvider(reached).evaluation_request("acme_evaluation", EVALUATION)
    assert type(raised.value) is RuntimeContextError
    assert str(raised.value) == message


def test_other_routes_keep_their_own_limit_through_the_real_opener():
    with answering(b" " * 65_537) as reached, pytest.raises(RuntimeContextError) as raised:
        DeploymentCredentialsProvider(reached).get_connection_configuration("acme")
    assert str(raised.value) == "SegmentStream returned an invalid response."


# Ontology tokens


def ontology_token(value, expires_at, url="https://workspace.acme.example"):
    return {"ontologyUrl": url, **token(value, expires_at)}


def ontology_provider(clock=None, wall=None):
    cache = _TokenCache(ONTOLOGY_TOKEN, clock or Clock())
    return DeploymentCredentialsProvider(
        identity(),
        now=(lambda: wall["now"]) if wall is not None else (lambda: NOW),
        ontology_tokens=cache,
    )


def test_ontology_credentials_are_issued_with_the_deployment_identity(monkeypatch):
    server = Server(ontology_token("ontology-first", NOW + timedelta(minutes=5)))
    monkeypatch.setattr(_deployment_credentials, "_open", server)

    with attributed_to(RUN_ID):
        credentials = ontology_provider().get_ontology_credentials()

    assert credentials == OntologyCredentials(
        "https://workspace.acme.example/", "ontology-first", NOW + timedelta(minutes=5)
    )
    [request] = server.requests
    assert request.full_url == f"{WORKSPACE_URL}/pipeline/ontology-token/issue"
    assert request.get_method() == "POST"
    assert request.data == b"{}"
    assert request.get_header("X-segmentstream-runtime-identity") == "oidc-token"
    assert request.get_header("X-segmentstream-run-id") == RUN_ID


def test_an_ontology_token_is_shared_and_renewed_a_minute_before_it_expires(monkeypatch):
    wall = {"now": NOW}
    server = Server(
        ontology_token("ontology-first", NOW + timedelta(minutes=5)),
        ontology_token("ontology-second", NOW + timedelta(minutes=9)),
    )
    monkeypatch.setattr(_deployment_credentials, "_open", server)
    provider = ontology_provider(wall=wall)

    assert provider.get_ontology_credentials().access_token == "ontology-first"
    wall["now"] = NOW + timedelta(minutes=3, seconds=59)
    # Every run of the process uses the token while more than the renewal margin remains.
    with attributed_to("1f4b3c3e-1f5d-4c4e-9b7d-1c2b3a4d5e6f"):
        assert provider.get_ontology_credentials().access_token == "ontology-first"
    assert len(server.requests) == 1

    wall["now"] = NOW + timedelta(minutes=4, seconds=1)
    assert provider.get_ontology_credentials().access_token == "ontology-second"
    assert len(server.requests) == 2


def test_an_ontology_token_is_kept_through_a_passing_refusal(monkeypatch, caplog):
    wall = {"now": NOW}
    clock = Clock()
    server = Server(
        ontology_token("ontology-first", NOW + timedelta(minutes=5)),
        unavailable(),
        ontology_token("ontology-second", NOW + timedelta(minutes=9)),
    )
    monkeypatch.setattr(_deployment_credentials, "_open", server)
    provider = ontology_provider(clock, wall)
    provider.get_ontology_credentials()
    wall["now"] = NOW + timedelta(minutes=4, seconds=10)

    with caplog.at_level("WARNING", logger=_deployment_credentials.__name__):
        assert provider.get_ontology_credentials().access_token == "ontology-first"
        # Within the pause, SegmentStream is not asked again.
        assert provider.get_ontology_credentials().access_token == "ontology-first"
    assert len(server.requests) == 2
    assert caplog.records[0].getMessage().startswith("Kept the workspace ontology token")

    clock.now += RENEW_PAUSE_SECONDS
    assert provider.get_ontology_credentials().access_token == "ontology-second"


def test_with_no_ontology_token_held_a_passing_refusal_is_tried_again(monkeypatch, caplog):
    clock = Clock()
    server = Server(
        unavailable(),
        answer(502),
        ontology_token("ontology-first", NOW + timedelta(minutes=5)),
    )
    monkeypatch.setattr(_deployment_credentials, "_open", server)
    provider = ontology_provider(clock)

    with caplog.at_level("WARNING", logger=_deployment_credentials.__name__):
        with deadline_in(clock, 60.0):
            assert provider.get_ontology_credentials().access_token == "ontology-first"
    assert len(server.requests) == 3
    assert [record.getMessage() for record in caplog.records] == [
        f"Waiting for the workspace ontology token: {REFUSAL}",
        "Got the workspace ontology token after waiting 1.5 s; failed requests: 2",
    ]


def test_an_ontology_token_refused_until_the_deadline_fails_retryably(monkeypatch):
    clock = Clock()
    server = Server(*(unavailable() for _ in range(100)))
    monkeypatch.setattr(_deployment_credentials, "_open", server)
    provider = ontology_provider(clock)

    with (
        deadline_in(clock, 10.0),
        pytest.raises(_deployment_credentials.SegmentStreamUnavailableError) as raised,
    ):
        provider.get_ontology_credentials()
    assert clock() <= 110.0, "never past the deadline"
    assert 2 < len(server.requests) < 100
    assert "runtime_credentials_unavailable" in str(raised.value)


@pytest.mark.parametrize(
    ("status", "code", "error"),
    [
        (401, "runtime_unauthorized", RuntimeContextRefusedError),
        (403, "connection_not_granted", RuntimeValueNotGrantedError),
        (409, "ontology_runtime_upgrade_required", _runtime_context.RuntimeContextError),
    ],
)
def test_a_final_refusal_of_an_ontology_token_is_not_tried_again(monkeypatch, status, code, error):
    server = Server(answer(status, code), ontology_token("never", NOW + timedelta(minutes=5)))
    monkeypatch.setattr(_deployment_credentials, "_open", server)
    clock = Clock()

    with deadline_in(clock, 60.0), pytest.raises(error) as raised:
        ontology_provider(clock).get_ontology_credentials()
    assert code in str(raised.value)
    assert len(server.requests) == 1
    assert not isinstance(raised.value, _deployment_credentials.SegmentStreamUnavailableError)


@pytest.mark.parametrize(
    "reply",
    [
        ontology_token("must-not-leak", NOW + timedelta(minutes=5), url="http://workspace.example"),
        ontology_token("must not leak", NOW + timedelta(minutes=5)),
        {"ontologyUrl": "https://workspace.acme.example", "accessToken": "must-not-leak"},
        {
            "ontologyUrl": "https://workspace.acme.example",
            "accessToken": "must-not-leak",
            "expiresAt": "2026-11-05T12:05:00",
        },
        ontology_token("must-not-leak", NOW + timedelta(seconds=10)),
    ],
)
def test_an_invalid_ontology_token_is_refused_without_the_token(monkeypatch, reply):
    monkeypatch.setattr(_deployment_credentials, "_open", Server(reply))

    with pytest.raises(_runtime_context.RuntimeContextError) as raised:
        ontology_provider().get_ontology_credentials()
    assert "must-not-leak" not in str(raised.value) and "must not leak" not in str(raised.value)
    assert not isinstance(raised.value, _deployment_credentials.SegmentStreamUnavailableError)


def test_the_deployed_engine_has_automatic_ontology_access(monkeypatch):
    deployed(monkeypatch)

    handle = _runtime_context.get_ontology()

    assert isinstance(handle._provider, DeploymentCredentialsProvider)


def test_google_credentials_module_keeps_its_sources():
    # The managed per-run provider and the gcloud hook are unchanged.
    assert _google_credentials.GOOGLE_CREDENTIALS_ENV == "SEGMENTSTREAM_GOOGLE_CREDENTIALS"


def test_the_service_keeps_a_request_oidc_token_for_later_steps(monkeypatch):
    import base64
    import contextvars
    import time

    from starlette.requests import Request as StarletteRequest
    from vercel.oidc import get_vercel_oidc_token_sync
    from vercel.oidc import token as vercel_token

    from segmentstream.engine import service

    def segment(value):
        return base64.urlsafe_b64encode(json.dumps(value).encode()).rstrip(b"=").decode()

    jwt = f"{segment({'alg': 'RS256'})}.{segment({'exp': int(time.time()) + 600})}.signature"
    monkeypatch.setenv("VERCEL_ENV", "production")
    monkeypatch.setenv("CRON_SECRET", "secret")
    monkeypatch.delenv("VERCEL_OIDC_TOKEN", raising=False)
    vercel_token._clear_cached_oidc_token()
    request = StarletteRequest(
        {
            "type": "http",
            "headers": [
                (b"authorization", b"Bearer secret"),
                (b"x-vercel-oidc-token", jwt.encode()),
            ],
        }
    )
    try:
        # As FastAPI runs the dependency: in a context of its own.
        contextvars.copy_context().run(service.require_caller, request)

        # A step in another context still presents the deployment's token.
        assert contextvars.Context().run(get_vercel_oidc_token_sync) == jwt
    finally:
        vercel_token._clear_cached_oidc_token()
