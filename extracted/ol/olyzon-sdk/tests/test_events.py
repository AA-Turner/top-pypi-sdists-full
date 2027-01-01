"""Server-sent events (`text/event-stream`, typed by OpenAPI 3.2's `itemSchema`),
through the API `just codegen` generates from sdk/fixtures/openapi/feeds.json,
the STS the fake platform's: each event parsed as its model, comments skipped,
a dropped connection resumed from the last event's `id` with a new signed
request, a 4xx raised (but a 404 after an answer, which ends the events). Then,
from sdk/fixtures/openapi/commands.json, the streams that end: a terminal event
ends them, its data the result of the plain method, one that is neither a `GET`
nor followed is sent once, whatever fails, and work that has a name
(`x-olyzon-follow`) is followed after a cut. The TypeScript SDK's
`test/events.test.ts` and `test/follow.test.ts`."""

from __future__ import annotations

import json
import re
from collections.abc import AsyncIterator, Callable, Iterator
from typing import Any

import anyio
import httpx2
import pytest

from olyzon import AsyncClient, Client, ServerSentEvent, ServiceError, StreamCutShortError
from olyzon._core import transport as core
from olyzon._core.transport import AsyncTransport, CallScope, Transport

from ._generated.commands._facade import AsyncCommandsApi, CommandsApi
from ._generated.commands.models import (
    BashResult,
    CommandInput,
    CommandOutput,
    CommandStarted,
    DeployInput,
    RunStarted,
)
from ._generated.feeds._facade import AsyncFeedsApi, FeedsApi
from ._generated.feeds.models import Post, Removed
from .fake_platform import FakePlatform, decode_jwt

FEEDS = "https://feeds.us.stg.api.olyzon.ai"
SETTINGS: dict[str, Any] = {
    "api_key": "ak_test",
    "org_id": "org_agency",
    "environment": "stg",
    "region": "us",
    "from_environment": False,
}
SCOPE = CallScope(org_id="org_agency")
STREAM = {"Content-Type": "text/event-stream"}


@pytest.fixture(autouse=True)
def no_back_off(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(core, "_FIRST_DELAY", 0.0)


def service(
    answers: list[Callable[[httpx2.Request], httpx2.Response]],
) -> tuple[httpx2.MockTransport, list[httpx2.Request]]:
    """The STS the fake platform's, the feeds service each request answered by
    the next of `answers`."""
    platform = FakePlatform()
    requests: list[httpx2.Request] = []

    def handle(request: httpx2.Request) -> httpx2.Response:
        if request.url.host != "feeds.us.stg.api.olyzon.ai":
            return platform.handle(request)
        requests.append(request)
        return answers.pop(0)(request)

    return httpx2.MockTransport(handle), requests


def dropped(*chunks: bytes) -> Iterator[bytes]:
    """An answer's chunks, then its connection lost."""
    yield from chunks
    raise httpx2.RemoteProtocolError("peer closed connection")


async def adropped(*chunks: bytes) -> AsyncIterator[bytes]:
    """`dropped`, for `AsyncClient`."""
    for chunk in chunks:
        yield chunk
    raise httpx2.RemoteProtocolError("peer closed connection")


def feeds(transport: httpx2.MockTransport) -> FeedsApi:
    client = Client(transport=transport, **SETTINGS)
    return FeedsApi(Transport(client.user, SCOPE, "feeds", FEEDS))


def test_each_event_as_its_model_comments_skipped() -> None:
    transport, requests = service(
        [
            lambda _: httpx2.Response(
                200,
                headers=STREAM,
                content=b': keepalive\n\nevent: post\nid: 1\ndata: {"seq": 1, "text": "hi"}\n\n'
                b'event: removed\ndata: {"seq": 1}\n\n',
            )
        ]
    )
    events: list[ServerSentEvent[Post | Removed]] = []
    for event in feeds(transport).follow_feed("f1"):
        events.append(event)
        if len(events) == 2:
            break
    assert events == [
        ServerSentEvent("post", Post(seq=1, text="hi"), "1"),
        ServerSentEvent("removed", Removed(seq=1), None),
    ]
    assert requests[0].url.path == "/v1/feeds/f1/events"
    assert decode_jwt(requests[0].headers["DPoP"])["ath"]


def test_a_dropped_connection_resumes_from_the_last_id_with_a_new_proof() -> None:
    transport, requests = service(
        [
            lambda _: httpx2.Response(
                200,
                headers=STREAM,
                content=dropped(b'event: post\nid: 7\ndata: {"seq": 7, "text": "a"}\n\n'),
            ),
            lambda _: httpx2.Response(
                200,
                headers=STREAM,
                content=b'event: post\nid: 8\ndata: {"seq": 8, "text": "b"}\n\n',
            ),
        ]
    )
    ids = []
    for event in feeds(transport).follow_feed("f1"):
        ids.append(event.id)
        if len(ids) == 2:
            break
    assert ids == ["7", "8"]
    first, second = requests
    assert second.url.params["cursor"] == "7"
    assert second.headers["Last-Event-ID"] == "7"
    assert decode_jwt(second.headers["DPoP"])["jti"] != decode_jwt(first.headers["DPoP"])["jti"]


def test_a_4xx_raises_its_service_error_never_retried() -> None:
    transport, requests = service(
        [
            lambda _: httpx2.Response(
                404, json={"error": "not_found", "error_description": "no feed"}
            )
        ]
    )
    with pytest.raises(ServiceError) as raised:
        next(iter(feeds(transport).follow_feed("f1")))
    assert raised.value.status == 404
    assert len(requests) == 1


def test_a_404_once_the_stream_answered_ends_it() -> None:
    gone = {"error": "not_found", "error_description": "no feed"}
    transport, requests = service(
        [
            lambda _: httpx2.Response(
                200,
                headers=STREAM,
                content=b'event: post\nid: 7\ndata: {"seq": 7, "text": "a"}\n\n',
            ),
            lambda _: httpx2.Response(404, json=gone),
        ]
    )
    assert [event.id for event in feeds(transport).follow_feed("f1")] == ["7"]
    assert len(requests) == 2


def test_async_events_resume_too() -> None:
    transport, requests = service(
        [
            lambda _: httpx2.Response(
                200,
                headers=STREAM,
                content=adropped(b'event: post\nid: 7\ndata: {"seq": 7, "text": "a"}\n\n'),
            ),
            lambda _: httpx2.Response(
                200, headers=STREAM, content=b'event: removed\nid: 8\ndata: {"seq": 7}\n\n'
            ),
        ]
    )

    async def follow() -> list[str]:
        client = AsyncClient(transport=transport, **SETTINGS)
        api = AsyncFeedsApi(AsyncTransport(client.user, SCOPE, "feeds", FEEDS))
        names: list[str] = []
        async for event in api.follow_feed("f1"):
            names.append(event.event)
            if len(names) == 2:
                break
        return names

    assert anyio.run(follow) == ["post", "removed"]
    assert requests[1].headers["Last-Event-ID"] == "7"


OUTPUT = b'event: output\ndata: {"stream": "stdout", "text": "hi"}\n\n'
RESULT = {"ok": True, "exitCode": 0, "stdout": "hi"}
RESULT_EVENT = b"event: result\ndata: " + json.dumps(RESULT).encode() + b"\n\n"
COMMAND = CommandInput(command="echo hi")
DEPLOY = DeployInput(campaign="c1")
STARTED = b'event: started\ndata: {"command": "cmd_x"}\n\n'
STARTED_RUN = b'event: started\ndata: {"run": "run_1"}\n\n'


def commands(transport: httpx2.MockTransport) -> CommandsApi:
    client = Client(transport=transport, **SETTINGS)
    return CommandsApi(Transport(client.user, SCOPE, "feeds", FEEDS))


def acommands(transport: httpx2.MockTransport) -> AsyncCommandsApi:
    client = AsyncClient(transport=transport, **SETTINGS)
    return AsyncCommandsApi(AsyncTransport(client.user, SCOPE, "feeds", FEEDS))


def streamed(content: Any) -> Callable[[httpx2.Request], httpx2.Response]:
    return lambda _: httpx2.Response(200, headers=STREAM, content=content)


def test_the_plain_method_gives_the_terminal_events_data() -> None:
    transport, requests = service([streamed(dropped(OUTPUT, RESULT_EVENT))])
    result = commands(transport).deploy(body=DEPLOY)
    assert result == BashResult.from_dict(RESULT)
    assert requests[0].headers["Accept"] == "text/event-stream"


def test_a_server_that_answers_json_all_the_same() -> None:
    transport, requests = service([lambda _: httpx2.Response(200, json=RESULT)] * 2)
    api = commands(transport)
    assert api.deploy(body=DEPLOY) == BashResult.from_dict(RESULT)
    with pytest.raises(StreamCutShortError):
        list(api.deploy_stream(body=DEPLOY))
    assert len(requests) == 2


def test_a_finite_stream_ends_after_its_terminal_event() -> None:
    # What follows the terminal event is never read.
    transport, requests = service([streamed(dropped(OUTPUT, RESULT_EVENT))])
    events = list(commands(transport).deploy_stream(body=DEPLOY))
    assert [event.event for event in events] == ["output", "result"]
    assert isinstance(events[0].data, CommandOutput)
    assert events[1].data == BashResult.from_dict(RESULT)
    (request,) = requests
    assert request.method == "POST"
    assert request.url.path == "/v1/deploys"
    assert request.headers["Accept"] == "text/event-stream"
    assert json.loads(request.content) == {"campaign": "c1"}
    assert decode_jwt(request.headers["DPoP"])["hbd"]


@pytest.mark.parametrize("drops", [False, True])
def test_a_posts_stream_cut_short_is_never_sent_again(drops: bool) -> None:
    transport, requests = service(
        [streamed(dropped(STARTED_RUN, OUTPUT) if drops else STARTED_RUN + OUTPUT)]
    )
    events = commands(transport).deploy_stream(body=DEPLOY)
    assert [next(events).event, next(events).event] == ["started", "output"]
    with pytest.raises(StreamCutShortError) as raised:
        next(events)
    assert isinstance(raised.value.__cause__, httpx2.TransportError) is drops
    assert raised.value.started == RunStarted(run="run_1")
    assert len(requests) == 1


def test_a_post_failing_before_its_answer_is_never_sent_again() -> None:
    def refused(_: httpx2.Request) -> httpx2.Response:
        raise httpx2.ConnectError("refused")

    transport, requests = service(
        [lambda _: httpx2.Response(503, json={"error": "unavailable"}), refused]
    )
    api = commands(transport)
    with pytest.raises(ServiceError) as raised:
        list(api.deploy_stream(body=DEPLOY))
    assert raised.value.status == 503
    assert len(requests) == 1
    with pytest.raises(httpx2.ConnectError):
        list(api.deploy_stream(body=DEPLOY))
    assert len(requests) == 2


def test_leaving_a_posts_stream_is_no_error() -> None:
    transport, requests = service([streamed(dropped(OUTPUT))])
    for event in commands(transport).deploy_stream(body=DEPLOY):
        assert event.event == "output"
        break
    assert len(requests) == 1


def test_a_gets_finite_stream_resumes_and_ends_after_its_terminal_event() -> None:
    transport, requests = service([streamed(dropped(b"id: 4\n" + OUTPUT)), streamed(RESULT_EVENT)])
    events = list(commands(transport).follow_command_stream("s1", "c1"))
    assert [event.event for event in events] == ["output", "result"]
    assert [r.headers.get("Last-Event-ID") for r in requests] == [None, "4"]


def test_async_finite_streams_too() -> None:
    transport, requests = service(
        [
            streamed(adropped(OUTPUT, RESULT_EVENT)),
            streamed(adropped(OUTPUT)),
            streamed(OUTPUT),
            lambda _: httpx2.Response(503, json={"error": "unavailable"}),
            lambda _: httpx2.Response(200, json=RESULT),
        ]
    )

    async def run() -> None:
        api = acommands(transport)

        async def names() -> list[str]:
            return [event.event async for event in api.deploy_stream(body=DEPLOY)]

        assert await names() == ["output", "result"]
        for _ in range(2):
            with pytest.raises(StreamCutShortError):
                await names()
        with pytest.raises(ServiceError):
            await names()
        assert await api.deploy(body=DEPLOY) == BashResult.from_dict(RESULT)

    anyio.run(run)
    assert len(requests) == 5


def refused(_: httpx2.Request) -> httpx2.Response:
    raise httpx2.ConnectError("refused")


def test_a_cut_before_any_event_repeats_the_request_under_one_name() -> None:
    transport, requests = service(
        [
            refused,
            lambda _: httpx2.Response(503, json={"error": "unavailable"}),
            streamed(dropped()),
            streamed(STARTED + RESULT_EVENT),
            streamed(STARTED + RESULT_EVENT),
        ]
    )
    api = commands(transport)
    events = list(api.run_command_stream("s1", body=COMMAND))
    assert [event.event for event in events] == ["started", "result"]
    api.run_command("s1", body=COMMAND)
    assert {(r.method, r.url.path) for r in requests} == {("POST", "/v1/sessions/s1/commands")}
    *first, second = [json.loads(r.content)["id"] for r in requests]
    assert len(set(first)) == 1
    assert re.fullmatch(r"cmd_[0-9a-f-]{36}", first[0])
    assert second != first[0], "each call names its own work"
    assert len({decode_jwt(r.headers["DPoP"])["jti"] for r in requests}) == 5


def test_a_cut_after_an_event_follows_the_work_from_the_last_id() -> None:
    transport, requests = service(
        [
            streamed(dropped(STARTED)),
            streamed(dropped(STARTED, b"id: 1\n" + OUTPUT)),
            streamed(STARTED + b"id: 2\n" + OUTPUT + RESULT_EVENT),
        ]
    )
    named = CommandInput(command="echo hi", id="run_12345")
    events = list(commands(transport).run_command_stream("s1", body=named))
    assert [event.event for event in events] == ["started", "output", "output", "result"]
    assert json.loads(requests[0].content)["id"] == "run_12345"
    follow = "/v1/sessions/s1/commands/run_12345/events"
    assert [(r.method, r.url.path, r.headers.get("Last-Event-ID")) for r in requests[1:]] == [
        ("GET", follow, None),
        ("GET", follow, "1"),
    ]


@pytest.mark.parametrize("status", [403, 404, 409])
def test_an_error_answer_is_no_cut(status: int) -> None:
    def refuse(_: httpx2.Request) -> httpx2.Response:
        return httpx2.Response(status, json={"error": "refused"})

    transport, requests = service([refuse, streamed(STARTED), refuse])
    api = commands(transport)
    for sent in (1, 3):
        with pytest.raises(ServiceError) as raised:
            api.run_command("s1", body=COMMAND)
        assert raised.value.status == status
        assert len(requests) == sent


def test_given_up_after_8_requests_without_a_new_event(monkeypatch: pytest.MonkeyPatch) -> None:
    waits: list[float] = []
    monkeypatch.setattr(core, "_FIRST_DELAY", 1.0)
    monkeypatch.setattr("time.sleep", waits.append)
    transport, requests = service([streamed(STARTED)] * 8 + [refused] * 8)
    api = commands(transport)
    with pytest.raises(StreamCutShortError, match="cmd_x") as raised:
        api.run_command("s1", body=COMMAND)
    assert raised.value.started == CommandStarted(command="cmd_x")
    assert len(requests) == 8
    assert waits == [1, 2, 4, 8, 16, 30, 30]
    with pytest.raises(httpx2.ConnectError):
        api.run_command("s1", body=COMMAND)
    assert len(requests) == 16


def test_a_503_while_following_keeps_the_position_and_what_started() -> None:
    def away(_: httpx2.Request) -> httpx2.Response:
        return httpx2.Response(503, json={"error": "unavailable"})

    cut = streamed(dropped(STARTED, b"id: 5\n" + OUTPUT))
    transport, requests = service([cut, away, away, streamed(STARTED + RESULT_EVENT)])
    assert commands(transport).run_command("s1", body=COMMAND) == BashResult.from_dict(RESULT)
    assert [r.headers.get("Last-Event-ID") for r in requests] == [None, "5", "5", "5"]

    transport, requests = service([streamed(STARTED), *[away] * 7])
    with pytest.raises(StreamCutShortError) as raised:
        commands(transport).run_command("s1", body=COMMAND)
    assert raised.value.started == CommandStarted(command="cmd_x")
    assert isinstance(raised.value.__cause__, ServiceError)
    assert len(requests) == 8


def test_a_stream_waits_60_s_for_a_byte_whatever_the_clients_time_limit() -> None:
    transport, requests = service([streamed(RESULT_EVENT)])
    client = Client(transport=transport, timeout=5, **SETTINGS)
    CommandsApi(Transport(client.user, SCOPE, "feeds", FEEDS)).run_command("s1", body=COMMAND)
    limits = requests[0].extensions["timeout"]
    assert (limits["read"], limits["connect"]) == (60, 5)


def test_async_work_is_followed_too() -> None:
    transport, requests = service(
        [
            streamed(adropped(STARTED, b"id: 1\n" + OUTPUT)),
            streamed(STARTED + RESULT_EVENT),
        ]
    )

    async def run() -> object:
        return await acommands(transport).run_command("s1", body=COMMAND)

    assert anyio.run(run) == BashResult.from_dict(RESULT)
    assert [r.method for r in requests] == ["POST", "GET"]
    assert requests[1].headers["Last-Event-ID"] == "1"
