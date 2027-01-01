"""Between openapi-python-client's generated modules and the session layer: a
facade builds a request with the generated `_get_kwargs`, sends it here, where
an httpx2 auth flow signs its final method, URL, query and body bytes (DPoP)
with the session of the call's scope, and parses a success with the generated
`_parse_response`; an error answer is a `ServiceError`. A raw body (`raw_body`)
its operation takes unsigned is left out of the proof (`unsigned_body`), and
may then be an iterator of chunks, sent as they come. The TypeScript SDK's
`core/transport.ts`. Nothing here knows any service.
"""

from __future__ import annotations

import json
import time
import uuid
from collections.abc import (
    AsyncGenerator,
    AsyncIterable,
    Callable,
    Collection,
    Generator,
    Iterable,
    Mapping,
)
from contextlib import aclosing, closing
from dataclasses import dataclass, field
from typing import Any, Generic, TypeVar

import anyio
import httpx2

from .contracts import BODY_HEADER, FORWARDED_PROOF_HEADER, FORWARDED_SESSION_HEADER
from .dpop import UNSIGNED, forwarded_hash
from .errors import ServiceError, StreamCutShortError, StsError
from .session import (
    ForwardedCredentials,
    GrantReference,
    ProofAuth,
    Session,
    SessionRequest,
    UserClient,
    error_of,
)


@dataclass(frozen=True)
class CallScope:
    """Whom an API's calls are for: the session to sign with (`org_id`),
    a grant this client is the actor of (calls run as its subject, spec §6.3),
    and the credentials of the caller a service is calling for, when it is
    (spec §6.1)."""

    org_id: str | None = None
    grant: GrantReference | None = None
    forward: ForwardedCredentials | None = None


#: A scope, or what a function returns at each call (a machine without an org
#: raises a `ConfigurationError` then, not when the client is made).
Scope = CallScope | Callable[[], CallScope]


class SessionAuth(httpx2.Auth):
    """Signs every request with the scope's session (`Authorization: DPoP`) and a
    proof of this exact method, URL, query and body, computed for each attempt;
    with the forwarded credentials of the scope's caller, covered by the proof
    (`obo`). `unsigned_body`: the proof leaves the body out (`X-Olyzon-Body:
    unsigned`), which is sent as it is, never read here: only for an operation
    that accepts it (`x-olyzon-body: "unsigned"`). Each flow yields its request
    once: a call is never sent again, so an iterator body is never needed twice."""

    def __init__(
        self, user: UserClient, scope: Scope, service: str, *, unsigned_body: bool = False
    ) -> None:
        self._user = user
        self._scope = scope
        self._service = service
        self._unsigned_body = unsigned_body
        #: httpx2 reads the body before the flow only when the proof covers it.
        self.requires_request_body = not unsigned_body

    def _call_scope(self) -> tuple[SessionRequest, ForwardedCredentials | None]:
        scope = self._scope() if callable(self._scope) else self._scope
        if scope.grant is not None:
            request = SessionRequest(grant=scope.grant, audience=self._service)
        else:
            request = SessionRequest(org_id=scope.org_id)
        return request, scope.forward

    def _sign(
        self, request: httpx2.Request, session: Session, forward: ForwardedCredentials | None
    ) -> None:
        request.headers["Authorization"] = f"DPoP {session.token}"
        request.headers["DPoP"] = self._user.key.proof(
            request.method,
            str(request.url),
            UNSIGNED if self._unsigned_body else request.content,
            access_token=session.token,
            obo=forwarded_hash(forward.token, forward.proof) if forward else None,
        )
        # The header says what the proof covers, whatever the request had.
        if self._unsigned_body:
            request.headers[BODY_HEADER] = "unsigned"
        else:
            request.headers.pop(BODY_HEADER, None)
        if forward:
            request.headers[FORWARDED_SESSION_HEADER] = forward.token
            request.headers[FORWARDED_PROOF_HEADER] = forward.proof

    def sync_auth_flow(
        self, request: httpx2.Request
    ) -> Generator[httpx2.Request, httpx2.Response, None]:
        if not self._unsigned_body:
            request.read()
        session_request, forward = self._call_scope()
        self._sign(request, self._user.get_session(session_request), forward)
        yield request

    async def async_auth_flow(
        self, request: httpx2.Request
    ) -> AsyncGenerator[httpx2.Request, httpx2.Response]:
        if not self._unsigned_body:
            await request.aread()
        session_request, forward = self._call_scope()
        self._sign(request, await self._user.aget_session(session_request), forward)
        yield request


class _ParseOptions:
    """What the generated `_parse_response` reads of its client: an undocumented
    success status gives `None` rather than raising."""

    raise_on_unexpected_status = False


_PARSE_OPTIONS = _ParseOptions()

#: A generated module's `_parse_response`.
Parse = Callable[..., object]


def _request(kwargs: dict[str, Any], origin: str, *, unsigned_body: bool) -> dict[str, Any]:
    # httpx2 would read an iterator whole to sign it: refused, as TypeScript refuses a stream.
    content = kwargs.get("content")
    if not unsigned_body and content is not None and not isinstance(content, bytes | str):
        raise TypeError(
            "a streamed body cannot be covered by the proof: this operation signs its body"
        )
    return {**kwargs, "url": origin + str(kwargs["url"])}


def raw_body(
    kwargs: dict[str, Any],
    body: bytes | Iterable[bytes] | AsyncIterable[bytes] | None,
    content_type: str | None,
) -> dict[str, Any]:
    """A generated request with a raw body (an image, a file), sent as it is with
    its `Content-Type`: openapi-python-client generates none for such an
    operation (scripts/lib/codegen/python.ts), the facade adds it. An iterator
    of chunks (an `AsyncIterable` with `AsyncClient`), where the operation takes
    its body unsigned, is sent as its chunks come, never read whole."""
    if body is None:
        return kwargs
    headers = {
        key: value
        for key, value in dict(kwargs.get("headers") or {}).items()
        if key.lower() != "content-type"
    }
    if content_type is not None:
        headers["Content-Type"] = content_type
    return {**kwargs, "content": body, "headers": headers}


def _result(service: str, response: httpx2.Response, parse: Parse) -> object:
    """The parsed success, or the `ServiceError` of an error answer."""
    if response.is_success:
        return parse(client=_PARSE_OPTIONS, response=response)
    body = error_of(response)
    code = body.get("error")
    description = body.get("error_description")
    try:
        parsed: object = response.json()
    except ValueError:
        parsed = response.text or None
    raise ServiceError(
        service=service,
        status=response.status_code,
        code=code if isinstance(code, str) else "server_error",
        message=description
        if isinstance(description, str)
        else f"{service} answered {response.status_code}",
        body=parsed,
        challenge=response.headers.get("WWW-Authenticate"),
    )


T = TypeVar("T")


@dataclass(frozen=True)
class ServerSentEvent(Generic[T]):
    """An event of an operation answering server-sent events (`text/event-stream`):
    its name, its data parsed (the operation's model for its name), and its `id`,
    where to resume after it, when the service gives one."""

    event: str
    data: T
    id: str | None = None


@dataclass
class _EventParser:
    """The SSE format, a line at a time: a comment (`: keepalive`) is skipped, an
    event without a name is `message`; a blank line ends an event."""

    event: str = ""
    data: list[str] = field(default_factory=list)
    id: str | None = None

    def feed(self, line: str) -> tuple[str, str, str | None] | None:
        if line == "":
            done = (self.event or "message", "\n".join(self.data), self.id) if self.data else None
            self.event, self.data, self.id = "", [], None
            return done
        if line.startswith(":"):
            return None
        name, _, value = line.partition(":")
        value = value.removeprefix(" ")
        if name == "event":
            self.event = value
        elif name == "data":
            self.data.append(value)
        elif name == "id":
            self.id = value
        return None


#: Each event's model, by its name: its `from_dict`.
EventParsers = Mapping[str, Callable[[dict[str, Any]], Any]]

_FIRST_DELAY = 1.0
_MAX_DELAY = 30.0
#: The requests in a row that may give nothing new before a finite stream is given
#: up: about a minute and a half.
_MAX_FAILURES = 8
#: How long a stream may give no byte, its server's keepalives included.
_SILENCE = 60.0
#: The event that names the work, always the first, sent again to who follows it.
_STARTED = "started"


def _event(wire: tuple[str, str, str | None], parsers: EventParsers) -> ServerSentEvent[Any]:
    name, data, id_ = wire
    parsed = json.loads(data)
    parse = parsers.get(name)
    # An event this build does not know (a newer service's) keeps its JSON.
    return ServerSentEvent(name, parse(parsed) if parse else parsed, id_)


def _resumed(kwargs: dict[str, Any], last: str | None, cursor: bool) -> dict[str, Any]:
    """The request for the events, from the last one's `id` once there is one:
    `Last-Event-ID`, and the operation's `cursor` when it takes one."""
    headers = {**dict(kwargs.get("headers") or {}), "Accept": "text/event-stream"}
    if last is None:
        return {**kwargs, "headers": headers}
    headers["Last-Event-ID"] = last
    params = (
        {**dict(kwargs.get("params") or {}), "cursor": last} if cursor else kwargs.get("params")
    )
    return {**kwargs, "headers": headers, "params": params}


def _transient(error: Exception | None) -> bool:
    """Whether a failure is the connection's, which a later request may not have:
    the network, the answer ending (`None`), or a 5xx, the STS's included, but a
    501, which no retry mends."""
    if isinstance(error, ServiceError | StsError):
        return error.status is not None and error.status >= 500 and error.status != 501
    return True


@dataclass(frozen=True)
class Follow:
    """How an operation's work is followed after a cut (`x-olyzon-follow`)."""

    #: The followed operation's generated request, for the work of that name.
    request: Callable[[str], dict[str, Any]]
    #: The body's property naming it.
    body: str
    #: Its default name: this, then a UUID.
    prefix: str


def _silence(timeout: httpx2.Timeout) -> httpx2.Timeout:
    """The client's time limits, but 60 s for a byte: three of the keepalives every
    service sends on every stream (20 s). Longer, the connection is dead."""
    return httpx2.Timeout(
        connect=timeout.connect, read=_SILENCE, write=timeout.write, pool=timeout.pool
    )


def _is_json(response: httpx2.Response) -> bool:
    return "json" in response.headers.get("Content-Type", "")


class _Reading:
    """One call's stream of events, from a request to the next: what both
    transports' `events` send, yield, and do after a cut."""

    def __init__(
        self,
        service: str,
        kwargs: dict[str, Any],
        parsers: EventParsers,
        *,
        cursor: bool,
        terminal: Collection[str],
        resumes: bool,
        follow: Follow | None,
    ) -> None:
        self._service = service
        self._kwargs = kwargs
        self._parsers = parsers
        self._cursor = cursor
        #: Whether it ends: a live feed never does.
        self.finite = bool(terminal)
        self._resumes = resumes
        self._following: dict[str, Any] | None = None
        if follow is not None:
            # Named once per call; `uuid4` draws from the kernel (`os.urandom`).
            body = dict(kwargs.get("json") or {})
            name = body.setdefault(follow.body, f"{follow.prefix}{uuid.uuid4()}")
            self._kwargs = {**kwargs, "json": body}
            self._following = follow.request(name)
        self._last: str | None = None
        self._wait = _FIRST_DELAY
        self._failures = 0
        self._started: object = None
        #: Whether an answer began, an error's aside.
        self.answered = False

    def request(self) -> dict[str, Any]:
        """The next request, from the last event's `id`."""
        return _resumed(self._kwargs, self._last, self._cursor)

    def event(self, wire: tuple[str, str, str | None]) -> ServerSentEvent[Any] | None:
        """The event to yield, if it is one."""
        event = _event(wire, self._parsers)
        if event.id is not None:
            self._last = event.id
        if self.finite and event.event == _STARTED:
            # Following the work starts with it again: told once.
            if self._started is not None:
                return None
            self._started = event.data
        if self._following is not None:
            # Something came: its work is followed from here, never asked for again.
            self._kwargs = self._following
        self._wait = _FIRST_DELAY
        self._failures = 0
        return event

    def cut(self, error: Exception | None) -> float | None:
        """How long to wait before the next request, after `error` or the answer's
        end; `None` when the events simply end. Raises when there is none."""
        if error is not None and not _transient(error):
            # What a live feed followed is gone (deleted).
            gone = isinstance(error, ServiceError) and error.status == 404
            if gone and self.answered and not self.finite:
                return None
            raise error
        self._failures += 1
        if not self._resumes or (self.finite and self._failures >= _MAX_FAILURES):
            if self.answered or error is None:
                raise StreamCutShortError(self._service, self._started) from error
            raise error
        wait = self._wait
        self._wait = min(wait * 2, _MAX_DELAY)
        return wait


def _no_parse(**_: Any) -> object:
    return None


class _Auths:
    """The auth flow of each call of one service and scope: with its session, the
    body signed or not, or with only a proof."""

    def __init__(self, user: UserClient, scope: Scope, service: str) -> None:
        self._user = user
        self._signed = SessionAuth(user, scope, service)
        self._unsigned = SessionAuth(user, scope, service, unsigned_body=True)

    def of(self, *, anonymous: bool, unsigned_body: bool) -> httpx2.Auth:
        if anonymous and unsigned_body:
            raise TypeError("an unsigned body needs a session")
        if anonymous:
            return ProofAuth(self._user)
        return self._unsigned if unsigned_body else self._signed


class Transport:
    """How a generated API sends its requests, for `Client`: one service, one scope."""

    def __init__(self, user: UserClient, scope: Scope, service: str, origin: str) -> None:
        self.service = service
        #: The service's origin: `https://sts.us.stg.api.olyzon.ai`.
        self.origin = origin
        self._user = user
        self._auths = _Auths(user, scope, service)

    def send(
        self,
        kwargs: dict[str, Any],
        parse: Parse,
        *,
        anonymous: bool = False,
        unsigned_body: bool = False,
    ) -> object:
        """Sends a generated request, with the scope's session, or with only a
        proof (`anonymous`: operations open to anyone, the token endpoint);
        `unsigned_body`: its proof leaves the body out, where the operation
        accepts it."""
        auth = self._auths.of(anonymous=anonymous, unsigned_body=unsigned_body)
        response = self._user.http.request(
            **_request(kwargs, self.origin, unsigned_body=unsigned_body), auth=auth
        )
        return _result(self.service, response, parse)

    def events(
        self,
        kwargs: dict[str, Any],
        parsers: EventParsers,
        *,
        cursor: bool = False,
        terminal: Collection[str] = (),
        resumes: bool = True,
        follow: Follow | None = None,
        parse: Parse | None = None,
    ) -> Generator[ServerSentEvent[Any]]:
        """Sends a generated request answering server-sent events, and yields them
        as they arrive, until one of `terminal`, or until the caller stops
        iterating, which ends the reading alone: work that has a name goes on. A
        cut (a dropped connection, the answer ending, a 5xx, or 60 s without a
        byte) is followed by a new request, its own proof, after a back-off (1 s,
        doubling to 30 s, from 1 s again once an event arrives), from the last
        event's `id` (`Last-Event-ID`, and `cursor` where the operation takes one).
        A finite stream is given up after 8 requests in a row without a new event.
        With `follow`, the body names the work, once per call when the caller did
        not: the same request is sent again until an event came, then the one that
        follows the work, whose repeated `started` is left out. A 4xx raises its
        `ServiceError`, but a live feed's 404 once it had answered: what it
        followed is gone (deleted), and the events simply end. Without `resumes`
        (any method but `GET`, without `follow`), the request is sent once: a failure
        before an answer is raised, a 5xx included, and an answer that ends or
        drops before a terminal event is a `StreamCutShortError`. `parse` is
        `result`'s alone: a server that answers JSON all the same has given the
        result, yielded as an event without a name; without it, such an answer is
        a stream cut short."""
        reading = _Reading(
            self.service,
            kwargs,
            parsers,
            cursor=cursor,
            terminal=terminal,
            resumes=resumes,
            follow=follow,
        )
        http = self._user.http
        while True:
            failure: Exception | None = None
            try:
                with http.stream(
                    **_request(reading.request(), self.origin, unsigned_body=False),
                    auth=self._auths.of(anonymous=False, unsigned_body=False),
                    timeout=_silence(http.timeout),
                ) as response:
                    if not response.is_success:
                        response.read()
                        _result(self.service, response, _no_parse)
                    reading.answered = True
                    if reading.finite and _is_json(response):
                        if parse is None:
                            raise StreamCutShortError(self.service)
                        response.read()
                        yield ServerSentEvent("", _result(self.service, response, parse))
                        return
                    parser = _EventParser()
                    for line in response.iter_lines():
                        wire = parser.feed(line)
                        event = reading.event(wire) if wire else None
                        if event is None:
                            continue
                        yield event
                        if event.event in terminal:
                            return
            except (ServiceError, StsError, httpx2.TransportError) as error:
                failure = error
            wait = reading.cut(failure)
            if wait is None:
                return
            time.sleep(wait)

    def result(
        self,
        kwargs: dict[str, Any],
        parsers: EventParsers,
        parse: Parse,
        *,
        terminal: Collection[str],
        cursor: bool = False,
        resumes: bool = True,
        follow: Follow | None = None,
    ) -> object:
        """The data of the terminal event of `events`, read to their end; or, parsed
        with `parse`, the JSON of a server that answers that instead."""
        with closing(
            self.events(
                kwargs,
                parsers,
                cursor=cursor,
                terminal=terminal,
                resumes=resumes,
                follow=follow,
                parse=parse,
            )
        ) as events:
            for event in events:
                if event.event == "" or event.event in terminal:
                    return event.data
        raise AssertionError("a finite stream ends with a terminal event, or raises")


class AsyncTransport:
    """`Transport`, for `AsyncClient`."""

    def __init__(self, user: UserClient, scope: Scope, service: str, origin: str) -> None:
        self.service = service
        self.origin = origin
        self._user = user
        self._auths = _Auths(user, scope, service)

    async def send(
        self,
        kwargs: dict[str, Any],
        parse: Parse,
        *,
        anonymous: bool = False,
        unsigned_body: bool = False,
    ) -> object:
        auth = self._auths.of(anonymous=anonymous, unsigned_body=unsigned_body)
        response = await self._user.async_http.request(
            **_request(kwargs, self.origin, unsigned_body=unsigned_body), auth=auth
        )
        return _result(self.service, response, parse)

    async def events(
        self,
        kwargs: dict[str, Any],
        parsers: EventParsers,
        *,
        cursor: bool = False,
        terminal: Collection[str] = (),
        resumes: bool = True,
        follow: Follow | None = None,
        parse: Parse | None = None,
    ) -> AsyncGenerator[ServerSentEvent[Any]]:
        """`Transport.events`, for `AsyncClient`."""
        reading = _Reading(
            self.service,
            kwargs,
            parsers,
            cursor=cursor,
            terminal=terminal,
            resumes=resumes,
            follow=follow,
        )
        http = self._user.async_http
        while True:
            failure: Exception | None = None
            try:
                async with http.stream(
                    **_request(reading.request(), self.origin, unsigned_body=False),
                    auth=self._auths.of(anonymous=False, unsigned_body=False),
                    timeout=_silence(http.timeout),
                ) as response:
                    if not response.is_success:
                        await response.aread()
                        _result(self.service, response, _no_parse)
                    reading.answered = True
                    if reading.finite and _is_json(response):
                        if parse is None:
                            raise StreamCutShortError(self.service)
                        await response.aread()
                        yield ServerSentEvent("", _result(self.service, response, parse))
                        return
                    parser = _EventParser()
                    async for line in response.aiter_lines():
                        wire = parser.feed(line)
                        event = reading.event(wire) if wire else None
                        if event is None:
                            continue
                        yield event
                        if event.event in terminal:
                            return
            except (ServiceError, StsError, httpx2.TransportError) as error:
                failure = error
            wait = reading.cut(failure)
            if wait is None:
                return
            await anyio.sleep(wait)

    async def result(
        self,
        kwargs: dict[str, Any],
        parsers: EventParsers,
        parse: Parse,
        *,
        terminal: Collection[str],
        cursor: bool = False,
        resumes: bool = True,
        follow: Follow | None = None,
    ) -> object:
        """`Transport.result`, for `AsyncClient`."""
        async with aclosing(
            self.events(
                kwargs,
                parsers,
                cursor=cursor,
                terminal=terminal,
                resumes=resumes,
                follow=follow,
                parse=parse,
            )
        ) as events:
            async for event in events:
                if event.event == "" or event.event in terminal:
                    return event.data
        raise AssertionError("a finite stream ends with a terminal event, or raises")
