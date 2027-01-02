from __future__ import annotations

import asyncio
import base64
import builtins
import contextlib
import copy
import functools
import hashlib
import inspect
import io
import itertools
import json
import math
import os
import socket
import tarfile
import tempfile
import threading
import time
import types
import warnings
from collections.abc import (
    AsyncGenerator,
    AsyncIterator,
    Callable,
    Coroutine,
    Generator,
    Iterator,
    Mapping,
    Sequence,
)
from contextvars import ContextVar
from dataclasses import dataclass, replace
from datetime import UTC, datetime
from functools import cache
from importlib.metadata import version
from pathlib import Path, PurePath
from typing import (
    Any,
    Concatenate,
    Literal,
    ParamSpec,
    Protocol,
    Self,
    TypeVar,
    Unpack,
    cast,
    overload,
)
from urllib.parse import quote
from weakref import WeakKeyDictionary, WeakMethod, WeakSet

import httpx2
from pydantic import (
    AwareDatetime,
    BaseModel,
    ConfigDict,
    NonNegativeInt,
    TypeAdapter,
    ValidationError,
)

from . import _models as models
from ._attach import (
    MAX_MESSAGE_BYTES,
    ProcessAttachment,
    Sink,
    _AsyncAttachment,
    _Attachment,
)
from ._errors import SandcoveryError, _checked, _swept
from ._machines import Machine
from ._names import ProviderPath
from ._types import (
    github_id_segment,
    key_id_segment,
    port_segment,
    position_segment,
    prefixed_id_segment,
    uuid_segment,
)

CAPY_CACHE_FILE_MODE = 0o600
CAPY_CACHE_FOLDER_MODE = 0o700
CAPY_TOKEN_RECHECK_SECONDS = 5
CAPY_RENEW_AHEAD_SECONDS = 30
CAPY_FAILED_TRADE_SECONDS = 15
CAPY_KEY_ENDING_SECONDS = 30
CAPY_REFUSED_RETRY_SECONDS = 4
CAPY_REFUSED_SECONDS = 60
CAPY_NEVER = datetime(9999, 12, 31, 23, 59, 59, tzinfo=UTC)
CLIENT_CLOSED = "Cannot send a request, as the client has been closed."
DEFAULT_TIMEOUT_SECONDS = 60.0
ATTACH_TIMEOUT = httpx2.Timeout(
    DEFAULT_TIMEOUT_SECONDS, read=models.FETCH_LIMIT_SECONDS
)
PROBE_SECONDS = 60
KEEPALIVE_OPTIONS = {
    "TCP_KEEPIDLE": PROBE_SECONDS,
    "TCP_KEEPALIVE": PROBE_SECONDS,
    "TCP_KEEPINTVL": PROBE_SECONDS,
    "TCP_KEEPCNT": models.FETCH_LIMIT_SECONDS // PROBE_SECONDS - 1,
}

_adapter = cache(TypeAdapter)
_credential_fields = TypeAdapter(
    models.CredentialFields, config=ConfigDict(hide_input_in_errors=True)
)
_credential_choices = TypeAdapter(
    models.CredentialChoicesRequest, config=ConfigDict(hide_input_in_errors=True)
)
_hackathon_slug_path = TypeAdapter(models.HackathonSlugPath)
_provider_path = TypeAdapter(ProviderPath)
_share_token_path = TypeAdapter(
    models.ShareTokenPath, config=ConfigDict(hide_input_in_errors=True)
)
_api_error = TypeAdapter(models.ApiError)
_exec_event_adapter = TypeAdapter(models.ExecEvent)
_byte_count = TypeAdapter(NonNegativeInt)

P = ParamSpec("P")
R = TypeVar("R")
Item_co = TypeVar("Item_co", covariant=True)
T = TypeVar("T", bound="_Transport | _AsyncTransport")

USER_AGENT = f"{models.SDK_AGENT_PREFIX}{{}}/{version('sandcovery')}"
UPLOAD_PART: models.Operation[None] = models.Operation("PUT", "{url}", None, None)


def _slugged(value: Any) -> Any:
    if isinstance(value, Machine):
        return str(value)
    if isinstance(value, Mapping):
        return {key: _slugged(item) for key, item in value.items()}
    if isinstance(value, list | tuple):
        return [_slugged(item) for item in value]
    return value


def _payload(model: type[BaseModel], fields: Mapping[str, Any]) -> dict[str, Any]:
    body = {
        key: _slugged(value)
        for key, value in fields.items()
        if value is not None or key not in model.model_fields
    }
    return model.model_validate(body, extra="forbid").model_dump(
        mode="json", exclude_unset=True
    )


class FileTooLargeError(ValueError):
    pass


class _AnswerMessage(BaseModel):
    message: str


def _failure(response: httpx2.Response) -> SandcoveryError:
    try:
        body: models.ApiError | None = _api_error.validate_json(response.content)
    except ValueError:
        body = None
    try:
        message = _AnswerMessage.model_validate_json(response.content).message
    except ValueError:
        message = ""
    return SandcoveryError(
        response.status_code,
        body,
        message or f"Sandcovery answered {response.status_code}",
        response.text,
    )


@dataclass(frozen=True, repr=False)
class _Call[R]:
    operation: models.Operation[Any]
    path_params: Mapping[str, str]
    options: Mapping[str, Any]
    answer: Literal["model", "bytes", "events", "chunks", "attach"]
    limit: int | None


_Flow = Generator[list[_Call[Any]], list[Any], R]


@overload
def _call[R](
    operation: models.Operation[R],
    path_params: Mapping[str, str],
    *,
    answer: Literal["model"] = "model",
    limit: int | None = None,
    **options: Any,
) -> _Call[R]: ...
@overload
def _call(
    operation: models.Operation[Any],
    path_params: Mapping[str, str],
    *,
    answer: Literal["bytes", "events", "chunks", "attach"],
    limit: int | None = None,
    **options: Any,
) -> _Call[Any]: ...
def _call(
    operation: models.Operation[Any],
    path_params: Mapping[str, str],
    *,
    answer: Literal["model", "bytes", "events", "chunks", "attach"] = "model",
    limit: int | None = None,
    **options: Any,
) -> _Call[Any]:
    return _Call(operation, path_params, options, answer, limit)


@_swept
def _request(
    transport: _Transport | _AsyncTransport, call: _Call[Any]
) -> dict[str, Any]:
    client = transport.http.timeout
    read = client.read
    if transport.timeout is None:
        read = call.operation.read_seconds
    write = None if "content" in call.options else client.write
    intent = transport.intent.get()
    headers = dict(call.options.get("headers", {}))
    if intent is not None and call.operation is not UPLOAD_PART:
        headers[models.TOOL_INTENT_HEADER] = quote(intent, safe="")
    options: dict[str, Any] = {
        "timeout": httpx2.Timeout(
            connect=client.connect, read=read, write=write, pool=client.pool
        ),
        **call.options,
        "headers": headers,
    }
    auth = options.pop("auth", httpx2.USE_CLIENT_DEFAULT)
    request = transport.http.build_request(
        call.operation.method,
        call.operation.path.format_map(call.path_params),
        **options,
    )
    return {"request": request, "auth": auth}


def _connected(event: str, info: Mapping[str, Any]) -> None:
    if not event.endswith(".connect_tcp.complete"):
        return
    raw = info["return_value"].get_extra_info("socket")
    if raw is None or raw.getsockopt(socket.SOL_SOCKET, socket.SO_KEEPALIVE):
        return
    with contextlib.suppress(OSError):
        raw.setsockopt(socket.SOL_SOCKET, socket.SO_KEEPALIVE, 1)
        for name, value in KEEPALIVE_OPTIONS.items():
            if hasattr(socket, name):
                raw.setsockopt(socket.IPPROTO_TCP, getattr(socket, name), value)


async def _async_connected(event: str, info: Mapping[str, Any]) -> None:
    _connected(event, info)


def _keep_alive(request: httpx2.Request) -> None:
    request.extensions["trace"] = _connected


async def _async_keep_alive(request: httpx2.Request) -> None:
    request.extensions["trace"] = _async_connected


def _answer(call: _Call[Any], response: httpx2.Response) -> Any:
    if not response.is_success:
        raise _failure(response)
    if call.answer == "bytes":
        return response.content
    if call.operation.response is None:
        return None
    adapter = _adapter(call.operation.response)
    adapter.rebuild(raise_errors=False)
    return adapter.validate_json(response.content)


def _exec_event(status: int, event: httpx2.ServerSentEvent) -> Any:
    if event.event == models.STREAM_FAILURE_EVENT:
        raise SandcoveryError(status, None, "Sandcovery failed the stream", event.data)
    return _exec_event_adapter.validate_json(event.data)


def _unended(status: int) -> SandcoveryError:
    return SandcoveryError(
        status, None, "Sandcovery ended the command stream before an exit.", ""
    )


def _unready(error: SandcoveryError) -> bool:
    if isinstance(error.body, models.NotFoundError):
        return False
    if error.body is None:
        return True
    raise error


def _socket(http: Any, call: _Call[Any], issued: models.AttachTicket | None) -> Any:
    if issued is None or issued.url is None:
        return http.websocket(
            models.ISSUE_ATTACH_TICKET.path.format_map(call.path_params),
            subprotocols=[models.ATTACH_PROTOCOL],
            max_message_size_bytes=MAX_MESSAGE_BYTES,
            follow_redirects=False,
            timeout=models.UNOPENED_SECONDS,
        )
    return http.websocket(
        issued.url.replace("ws", "http", 1),
        subprotocols=[
            models.ATTACH_PROTOCOL,
            f"{models.TICKET_PROTOCOL_PREFIX}{issued.ticket}",
        ],
        max_message_size_bytes=MAX_MESSAGE_BYTES,
        follow_redirects=False,
        timeout=models.UNOPENED_SECONDS,
        auth=httpx2.Auth(),
    )


def _leaving[A: ProcessAttachment](
    attachments: Mapping[A, Mapping[str, str]], call: _Call[Any]
) -> list[A]:
    return [
        attachment
        for attachment, target in attachments.items()
        if attachment._closing and not attachment._over() and target == call.path_params
    ]


_transports: WeakSet[_Transport | _AsyncTransport] = WeakSet()


def _renew_after_fork() -> None:
    for transport in list(_transports):
        transport.renew()


if hasattr(os, "register_at_fork"):
    os.register_at_fork(after_in_child=_renew_after_fork)


def _hidden[V](value: V) -> Callable[[], V]:
    return lambda: value


class _Transport:
    def __init__(
        self,
        connect: Callable[[], httpx2.Client],
        max_read_bytes: int,
        timeout: float | None,
        capy: _CapyHeld,
    ) -> None:
        self._http = _hidden(connect())
        self._connect = connect
        self._capy = capy
        capy.renew = WeakMethod(self._renew_key)
        self.timeout = timeout
        self.max_read_bytes = max_read_bytes
        self.intent = ContextVar[str | None]("tool_intent", default=None)
        self.attachments = WeakKeyDictionary[_Attachment, Mapping[str, str]]()
        self.unreported: set[_Attachment] = set()
        self.attaching = threading.Lock()
        _transports.add(self)

    @property
    def http(self) -> httpx2.Client:
        return self._http()

    def renew(self) -> None:
        for attachment in list(self.attachments):
            attachment._forked()
        self.attachments = WeakKeyDictionary()
        self.unreported = set()
        self.attaching = threading.Lock()
        if not self.http.is_closed:
            agent = self.http.headers["user-agent"]
            self._http = _hidden(self._connect())
            self.name(agent)
        self._capy.arm()

    def _renew_key(self) -> None:
        cast("_KeyAuth", self.http.auth)._sync_key()

    def name(self, agent: str) -> None:
        self.http.headers["user-agent"] = agent

    def close(self) -> None:
        with self.attaching:
            attachments = list(self.attachments)
        with contextlib.ExitStack() as closing:
            closing.callback(self.http.close)
            closing.callback(self._capy.close)
            for attachment in attachments:
                closing.callback(attachment.close)

    def events(self, build: Callable[[], _Call[Any]]) -> Iterator[Any]:
        yield from self._stream(build())

    def pages(self, page: Callable[[str | None], _Call[Any]]) -> Iterator[Any]:
        listing = self.run(page(None))
        yield from listing.data
        while listing.next_cursor is not None:
            listing = self.run(page(listing.next_cursor))
            yield from listing.data

    def run(self, call: _Call[Any]) -> Any:
        if call.answer == "chunks":
            chunks = self._stream(call)
            next(chunks)
            return chunks
        if call.answer == "attach":

            def check() -> str | None:
                try:
                    return self.run(
                        replace(
                            call, answer="model", options={"timeout": ATTACH_TIMEOUT}
                        )
                    ).status
                except SandcoveryError as error:
                    if error.body is None:
                        return None
                    raise
                except (httpx2.HTTPError, ValueError):
                    return None

            def connect() -> Any:
                try:
                    issued = self.run(
                        _call(
                            models.ISSUE_ATTACH_TICKET,
                            call.path_params,
                            timeout=ATTACH_TIMEOUT,
                        )
                    )
                except SandcoveryError as error:
                    if _unready(error):
                        return None
                    issued = None
                except (httpx2.HTTPError, ValueError):
                    return None
                return _socket(self.http, call, issued)

            with self.attaching:
                attachment = _Attachment(
                    connect=connect,
                    check=check,
                    leaving=_leaving(self.attachments, call),
                    unreported=self.unreported,
                    stdout=call.options["stdout"],
                    stderr=call.options["stderr"],
                )
                self.attachments[attachment] = call.path_params
            return attachment
        if call.limit is not None:
            body = bytearray()
            with contextlib.closing(self._stream(call)) as chunks:
                for chunk in chunks:
                    body += memoryview(chunk)[: call.limit - len(body)]
                    if len(body) == call.limit:
                        break
            return bytes(body)
        return _answer(call, self.http.send(**_request(self, call)))

    def drive(self, flow: _Flow[R]) -> R:
        try:
            calls = next(flow)
            while True:
                try:
                    answers = [self.run(call) for call in calls]
                except BaseException as error:
                    cleanup = flow.throw(error)
                    with contextlib.suppress(SandcoveryError, httpx2.HTTPError):
                        for call in cleanup:
                            self.run(call)
                    raise
                calls = flow.send(answers)
        except StopIteration as done:
            return done.value
        finally:
            flow.close()

    def _stream(self, call: _Call[Any]) -> Generator[Any]:
        with contextlib.closing(
            self.http.send(**_request(self, call), stream=True)
        ) as response:
            if not response.is_success:
                response.read()
                raise _failure(response)
            if call.answer == "events":
                for event in httpx2.EventSource(response):
                    decoded = _exec_event(response.status_code, event)
                    yield decoded
                    if isinstance(
                        decoded, (models.ExecEventExit, models.ExecEventError)
                    ):
                        return
                raise _unended(response.status_code)
            yield b""
            yield from response.iter_bytes()


class _AsyncTransport:
    def __init__(
        self,
        connect: Callable[[], httpx2.AsyncClient],
        max_read_bytes: int,
        timeout: float | None,
        capy: _CapyHeld,
        *,
        shared: bool,
    ) -> None:
        self._connect = connect
        self._capy = capy
        self._shared = shared
        capy.renew = WeakMethod(self._renew_key)
        self._agent: str | None = None
        self._closed: Callable[[], httpx2.AsyncClient] | None = None
        self._https: Callable[
            [], dict[asyncio.AbstractEventLoop | None, httpx2.AsyncClient]
        ] = _hidden({asyncio._get_running_loop(): connect()})
        self._used = WeakSet[asyncio.AbstractEventLoop]()
        self.timeout = timeout
        self.max_read_bytes = max_read_bytes
        self.intent = ContextVar[str | None]("tool_intent", default=None)
        self.attachments = WeakKeyDictionary[_AsyncAttachment, Mapping[str, str]]()
        self.unreported: set[_AsyncAttachment] = set()
        _transports.add(self)

    @property
    def http(self) -> httpx2.AsyncClient:
        if self._closed is not None:
            return self._closed()
        loop = asyncio._get_running_loop()
        https = self._https()
        http = https.pop(loop, None)
        if http is None:
            for known in list(https):
                if known is not None and known.is_closed():
                    https.pop(known, None)
            http = self._connect()
            if self._agent is not None:
                http.headers["user-agent"] = self._agent
        https[loop] = http
        if loop is not None:
            self._used.add(loop)
        return http

    def renew(self) -> None:
        for attachment in list(self.attachments):
            attachment._forked()
        self.attachments = WeakKeyDictionary()
        self.unreported = set()
        self._https = _hidden({})
        self._capy.arm()

    def _renew_key(self) -> None:
        if not self._shared:
            asyncio.run(self._renewed_key())
            return
        for loop, http in reversed(list(self._https().items())):
            if loop is not None and loop in self._used and loop.is_running():
                asyncio.run_coroutine_threadsafe(
                    cast("_KeyAuth", http.auth)._async_key(), loop
                ).result(DEFAULT_TIMEOUT_SECONDS)
                return

    async def _renewed_key(self) -> None:
        async with self._connect() as http:
            await cast("_KeyAuth", http.auth)._async_key()

    def name(self, agent: str) -> None:
        self._agent = agent
        for http in list(self._https().values()):
            http.headers["user-agent"] = agent

    async def aclose(self) -> None:
        attachments = list(self.attachments)
        await asyncio.gather(
            *(attachment._close_quietly() for attachment in attachments)
        )
        self._capy.close()
        self._closed = _hidden(self.http)
        await self.http.aclose()
        for attachment in attachments:
            await attachment.close()

    async def events(self, build: Callable[[], _Call[Any]]) -> AsyncIterator[Any]:
        async for event in self._stream(build()):
            yield event

    async def pages(
        self, page: Callable[[str | None], _Call[Any]]
    ) -> AsyncIterator[Any]:
        listing = await self._send(page(None))
        for item in listing.data:
            yield item
        while listing.next_cursor is not None:
            listing = await self._send(page(listing.next_cursor))
            for item in listing.data:
                yield item

    def run(self, call: _Call[Any]) -> Any:
        return self._stream(call) if call.answer == "chunks" else self._send(call)

    async def _send(self, call: _Call[Any]) -> Any:
        if call.answer == "attach":

            async def check() -> str | None:
                try:
                    return (
                        await self._send(
                            replace(
                                call,
                                answer="model",
                                options={"timeout": ATTACH_TIMEOUT},
                            )
                        )
                    ).status
                except SandcoveryError as error:
                    if error.body is None:
                        return None
                    raise
                except (httpx2.HTTPError, ValueError):
                    return None

            async def connect() -> Any:
                try:
                    issued = await self._send(
                        _call(
                            models.ISSUE_ATTACH_TICKET,
                            call.path_params,
                            timeout=ATTACH_TIMEOUT,
                        )
                    )
                except SandcoveryError as error:
                    if _unready(error):
                        return None
                    issued = None
                except (httpx2.HTTPError, ValueError):
                    return None
                return _socket(self.http, call, issued)

            attachment = _AsyncAttachment(
                connect=connect,
                check=check,
                leaving=_leaving(self.attachments, call),
                unreported=self.unreported,
                stdout=call.options["stdout"],
                stderr=call.options["stderr"],
            )
            self.attachments[attachment] = call.path_params
            return attachment
        if call.limit is not None:
            body = bytearray()
            async with contextlib.aclosing(self._stream(call)) as chunks:
                async for chunk in chunks:
                    body += memoryview(chunk)[: call.limit - len(body)]
                    if len(body) == call.limit:
                        break
            return bytes(body)
        return _answer(call, await self.http.send(**_request(self, call)))

    async def drive(self, flow: _Flow[R]) -> R:
        settled = _settled(flow)
        step = asyncio.ensure_future(asyncio.to_thread(settled.send, None))
        try:
            calls = await asyncio.shield(step)
            while inspect.getgeneratorstate(flow) != inspect.GEN_CLOSED:
                try:
                    answers = await asyncio.gather(
                        *(self._send(call) for call in calls)
                    )
                except BaseException as error:
                    step = asyncio.ensure_future(
                        asyncio.to_thread(settled.throw, error)
                    )
                    cleanup = await asyncio.shield(step)
                    with contextlib.suppress(SandcoveryError, httpx2.HTTPError):
                        await asyncio.gather(*(self._send(call) for call in cleanup))
                    raise
                step = asyncio.ensure_future(asyncio.to_thread(settled.send, answers))
                calls = await asyncio.shield(step)
            return calls
        finally:
            if not step.done():
                await asyncio.wait([step])
            await asyncio.to_thread(settled.close)

    async def _stream(self, call: _Call[Any]) -> AsyncGenerator[Any]:
        async with contextlib.aclosing(
            await self.http.send(**_request(self, call), stream=True)
        ) as response:
            if not response.is_success:
                await response.aread()
                raise _failure(response)
            if call.answer == "events":
                async for event in httpx2.EventSource(response):
                    decoded = _exec_event(response.status_code, event)
                    yield decoded
                    if isinstance(
                        decoded, (models.ExecEventExit, models.ExecEventError)
                    ):
                        return
                raise _unended(response.status_code)
            async for chunk in response.aiter_bytes():
                yield chunk


class _Resource[T: "_Transport | _AsyncTransport"]:
    def __init__(self, transport: T) -> None:
        self._transport = transport


@dataclass(frozen=True, repr=False)
class _Given:
    build: Callable[..., Any]
    resource: _Resource[Any]
    args: tuple[Any, ...]
    kwargs: Mapping[str, Any]

    def __call__(self) -> Any:
        return self.build(self.resource, *self.args, **self.kwargs)


class _Method[**P, S, A]:
    def __init__(
        self, build: Callable[..., Any], run: Callable[[Any, _Given], Any]
    ) -> None:
        @functools.wraps(build)
        def method(resource: _Resource[Any], *args: Any, **kwargs: Any) -> Any:
            given = _Given(build, resource, args, kwargs)
            del args, kwargs
            return run(resource._transport, given)

        self._method = method

    @overload
    def __get__(self, resource: None, owner: type) -> Self: ...
    @overload
    def __get__(
        self, resource: _Resource[_Transport], owner: type
    ) -> Callable[P, S]: ...
    @overload
    def __get__(
        self, resource: _Resource[_AsyncTransport], owner: type
    ) -> Callable[P, A]: ...
    def __get__(self, resource: _Resource[Any] | None, owner: type) -> Any:
        return self if resource is None else types.MethodType(self._method, resource)


class _endpoint(_Method[P, R, Coroutine[Any, Any, R]]):
    def __init__(self, build: Callable[Concatenate[Any, P], _Call[R]]) -> None:
        self.build = build
        super().__init__(
            build, lambda transport, given: transport.run(_checked(given)())
        )


class _flow(_Method[P, R, Coroutine[Any, Any, R]]):
    def __init__(self, build: Callable[Concatenate[Any, P], _Flow[R]]) -> None:
        self.build = build
        super().__init__(build, lambda transport, given: transport.drive(given()))


class _stream(_Method[P, Iterator[R], AsyncIterator[R]]):
    def __init__(
        self, build: Callable[Concatenate[Any, P], _Call[R]], *, lazy: bool = True
    ) -> None:
        super().__init__(
            build,
            lambda transport, given: (
                transport.events(_checked(given))
                if lazy
                else transport.run(_checked(given)())
            ),
        )


def _chunks[**P, R](build: Callable[Concatenate[Any, P], _Call[R]]) -> _stream[P, R]:
    return _stream(build, lazy=False)


class _Listing(Protocol[Item_co]):
    @property
    def data(self) -> Sequence[Item_co]: ...
    @property
    def next_cursor(self) -> str | None: ...


class _pages(_Method[P, Iterator[R], AsyncIterator[R]]):
    def __init__(
        self,
        build: Callable[
            Concatenate[Any, P], Callable[[str | None], _Call[_Listing[R]]]
        ],
    ) -> None:
        super().__init__(
            build, lambda transport, given: transport.pages(_checked(given()))
        )


def _settled[R](steps: _Flow[R]) -> Generator[Any, Any]:
    try:
        calls = next(steps)
        while True:
            try:
                answers = yield calls
            except BaseException as error:
                yield steps.throw(error)
                raise
            calls = steps.send(answers)
    except StopIteration as done:
        yield done.value
    finally:
        steps.close()


def _stays_inside(path: PurePath, target: str) -> bool:
    pointed = PurePath(target)
    climbs = sum(
        1 for _ in itertools.takewhile(lambda part: part == "..", pointed.parts)
    )
    return (
        not pointed.anchor
        and climbs < len(path.parts)
        and all(part.strip(". ") for part in pointed.parts[climbs:])
    )


def _members(
    tar: tarfile.TarFile, destination: str
) -> tuple[list[tarfile.TarInfo], dict[PurePath, str]]:
    members: list[tarfile.TarInfo] = []
    files: set[PurePath] = set()
    symlinks: dict[PurePath, str] = {}
    expanded = 0
    for count, member in enumerate(tar):
        expanded += member.size
        if count == models.MAX_ARCHIVE_MEMBERS or expanded > models.MAX_EXPANDED_BYTES:
            raise ValueError(
                f"The archive unpacks to more than {models.MAX_ARCHIVE_MEMBERS} entries or {models.MAX_EXPANDED_GIB} GiB, the most one download writes."
            )
        path = PurePath(member.name)
        linked = PurePath(member.linkname)
        if path.anchor:
            raise tarfile.AbsolutePathError(member)
        if ".." in path.parts or not (path.parts or member.isdir()):
            raise tarfile.OutsideDestinationError(member, member.name)
        if member.issym():
            symlinks[path] = member.linkname
        elif member.islnk() and linked in symlinks:
            symlinks[path] = symlinks[linked]
        elif member.islnk() and linked not in files:
            raise tarfile.LinkOutsideDestinationError(member, member.linkname)
        else:
            members.append(tarfile.data_filter(member, destination))
            if not member.isdir():
                files.add(path)
    return members, symlinks


class _BoundedArchive(io.BytesIO):
    def __init__(self, limit: int, label: str | os.PathLike[str]) -> None:
        super().__init__()
        self._limit = limit
        self._label = label

    def write(self, b: Any) -> int:
        view = memoryview(b)
        if self.tell() + view.nbytes > self._limit:
            raise ValueError(
                f"{self._label} packs to more than {models.MAX_ARCHIVE_MIB} MiB, the most one upload takes."
            )
        return super().write(view)


def _is_real_dir(path: Path) -> bool:
    return path.is_dir() and not path.is_symlink() and not path.is_junction()


def _place(staged: Path, target: Path) -> None:
    for entry in staged.iterdir():
        placed = target / entry.name
        if _is_real_dir(entry) and _is_real_dir(placed):
            _place(entry, placed)
        elif _is_real_dir(entry):
            os.rename(entry, placed)
        else:
            if os.name == "nt" and placed.is_symlink():
                placed.unlink()
            os.replace(entry, placed)


def _sandbox(sandbox_id: str) -> dict[str, str]:
    return {"sandbox_id": prefixed_id_segment(sandbox_id, "sbx_")}


def _process(sandbox_id: str, process_id: str) -> dict[str, str]:
    return {
        **_sandbox(sandbox_id),
        "process_id": prefixed_id_segment(process_id, "proc_"),
    }


def _key(key_id: str) -> dict[str, str]:
    return {"key_id": key_id_segment(key_id)}


def _oauth_app(client_id: str) -> dict[str, str]:
    return {"client_id": quote(client_id, safe="")}


def _provider(provider: str) -> dict[str, str]:
    return {"provider": quote(_provider_path.validate_python(provider), safe="")}


def _shared(token: str) -> dict[str, str]:
    return {"token": quote(_share_token_path.validate_python(token), safe="")}


def _agent(agent_id: str) -> dict[str, str]:
    return {"agent_id": prefixed_id_segment(agent_id, "agent_")}


class Sandboxes(_Resource[T]):
    @_endpoint
    def create(
        self,
        *,
        idempotency_key: str | None = None,
        **spec: Unpack[models.CreateSandboxRequestDict],
    ) -> _Call[models.Sandbox]:
        headers = models.CreateSandboxHeaders.model_validate(
            {"idempotency_key": idempotency_key}, by_name=True
        ).model_dump(by_alias=True, exclude_none=True)
        body = _payload(models.CREATE_SANDBOX.request, spec)
        return _call(models.CREATE_SANDBOX, {}, json=body, headers=headers)

    @_endpoint
    def list(
        self,
        *,
        status: models.SandboxStatus | None = None,
        limit: int | None = None,
        cursor: str | None = None,
        order: models.SortOrder | None = None,
    ) -> _Call[models.SandboxList]:
        params = {
            key: value
            for key, value in {
                "status": status,
                "limit": limit,
                "cursor": cursor,
                "order": order,
            }.items()
            if value is not None
        }
        return _call(models.LIST_SANDBOXES, {}, params=params)

    @_pages
    def list_all(
        self,
        *,
        status: models.SandboxStatus | None = None,
        limit: int | None = models.MAX_PAGE_LIMIT,
        order: models.SortOrder | None = None,
    ) -> Callable[[str | None], _Call[models.SandboxList]]:
        return lambda cursor: Sandboxes.list.build(
            self, status=status, limit=limit, cursor=cursor, order=order
        )

    @_endpoint
    def get(self, sandbox_id: str) -> _Call[models.Sandbox]:
        return _call(models.GET_SANDBOX, _sandbox(sandbox_id))

    @_endpoint
    def egress(self, sandbox_id: str) -> _Call[models.SandboxEgress]:
        return _call(models.GET_SANDBOX_EGRESS, _sandbox(sandbox_id))

    @_endpoint
    def destroy(self, sandbox_id: str) -> _Call[models.Sandbox]:
        return _call(models.DESTROY_SANDBOX, _sandbox(sandbox_id))

    @_endpoint
    def extend(self, sandbox_id: str, ttl_seconds: int) -> _Call[models.Sandbox]:
        return _call(
            models.EXTEND_SANDBOX,
            _sandbox(sandbox_id),
            json=_payload(models.EXTEND_SANDBOX.request, {"ttl_seconds": ttl_seconds}),
        )

    @_endpoint
    def keep_alive(self, sandbox_id: str) -> _Call[models.KeptAliveSandbox]:
        return _call(models.KEEP_SANDBOX_ALIVE, _sandbox(sandbox_id))

    @_endpoint
    def reuse(
        self,
        sandbox_id: str,
        *,
        asked_image: str | None = None,
        recorded_image: str | None = None,
    ) -> _Call[models.SandboxReuse]:
        params = {
            key: value
            for key, value in {
                "asked_image": asked_image,
                "recorded_image": recorded_image,
            }.items()
            if value is not None
        }
        return _call(models.GET_SANDBOX_REUSE, _sandbox(sandbox_id), params=params)

    @_endpoint
    def stop_command(
        self,
        sandbox_id: str,
        command_id: str,
        *,
        signal: str | None = None,
    ) -> _Call[models.StoppedCommand]:
        return _call(
            models.STOP_COMMAND,
            {**_sandbox(sandbox_id), "command_id": uuid_segment(command_id)},
            json=_payload(models.StopCommandRequest, {"signal": signal}),
        )

    @_endpoint
    def pause(self, sandbox_id: str) -> _Call[models.Sandbox]:
        return _call(models.PAUSE_SANDBOX, _sandbox(sandbox_id))

    @_endpoint
    def resume(self, sandbox_id: str) -> _Call[models.Sandbox]:
        return _call(models.RESUME_SANDBOX, _sandbox(sandbox_id))

    @_endpoint
    def snapshot(self, sandbox_id: str) -> _Call[models.Snapshot]:
        return _call(models.SNAPSHOT_SANDBOX, _sandbox(sandbox_id))

    @_endpoint
    def get_snapshot(self, snapshot_id: str) -> _Call[models.Snapshot]:
        return _call(
            models.GET_SNAPSHOT,
            {"snapshot_id": prefixed_id_segment(snapshot_id, "snap_")},
        )

    @_endpoint
    def delete_snapshot(self, snapshot_id: str) -> _Call[models.Snapshot]:
        return _call(
            models.DELETE_SNAPSHOT,
            {"snapshot_id": prefixed_id_segment(snapshot_id, "snap_")},
        )

    @_endpoint
    def list_snapshots(self) -> _Call[models.SnapshotList]:
        return _call(models.LIST_SNAPSHOTS, {})

    @_endpoint
    def monitor(self, sandbox_id: str) -> _Call[models.BoxMonitor]:
        return _call(models.MONITOR_SANDBOX, _sandbox(sandbox_id))

    @_endpoint
    def monitor_history(
        self, sandbox_id: str, *, since: str | None = None
    ) -> _Call[models.BoxSnapshotList]:
        params = {} if since is None else {"since": since}
        return _call(models.LIST_SANDBOX_SNAPSHOTS, _sandbox(sandbox_id), params=params)

    @_endpoint
    def list_usable_keys(self) -> _Call[models.UsableKeyList]:
        return _call(models.LIST_USABLE_KEYS, {})

    @_endpoint
    def exec(
        self,
        sandbox_id: str,
        command: str,
        **options: Unpack[models.ExecSandboxRequestOptionsDict],
    ) -> _Call[models.ExecResult]:
        body = _payload(models.EXEC_SANDBOX.request, {"command": command, **options})
        return _call(models.EXEC_SANDBOX, _sandbox(sandbox_id), json=body)

    @_endpoint
    def exec_detached(
        self,
        sandbox_id: str,
        command: str,
        **options: Unpack[models.DetachedExecRequestOptionsDict],
    ) -> _Call[models.DetachedExec]:
        body = _payload(
            models.DETACH_EXEC_SANDBOX.request, {"command": command, **options}
        )
        return _call(models.DETACH_EXEC_SANDBOX, _sandbox(sandbox_id), json=body)

    @_endpoint
    def start_process(
        self,
        sandbox_id: str,
        command: str,
        **options: Unpack[models.ProcessRequestOptionsDict],
    ) -> _Call[models.Process]:
        body = _payload(models.START_PROCESS.request, {"command": command, **options})
        return _call(models.START_PROCESS, _sandbox(sandbox_id), json=body)

    @_endpoint
    def ssh(self, sandbox_id: str, *, public_key: str) -> _Call[models.Process]:
        body = _payload(models.OPEN_SANDBOX_SSH.request, {"public_key": public_key})
        return _call(models.OPEN_SANDBOX_SSH, _sandbox(sandbox_id), json=body)

    @_endpoint
    def get_process(self, sandbox_id: str, process_id: str) -> _Call[models.Process]:
        return _call(models.GET_PROCESS, _process(sandbox_id, process_id))

    @_endpoint
    def attach_process(
        self,
        sandbox_id: str,
        process_id: str,
        *,
        stdout: Sink | None = None,
        stderr: Sink | None = None,
    ) -> _Call[ProcessAttachment]:
        return _call(
            models.GET_PROCESS,
            _process(sandbox_id, process_id),
            answer="attach",
            stdout=stdout,
            stderr=stderr,
        )

    @_stream
    def exec_stream(
        self,
        sandbox_id: str,
        command: str,
        **options: Unpack[models.ExecRequestOptionsDict],
    ) -> _Call[models.ExecEvent]:
        return _call(
            models.STREAM_EXEC_SANDBOX,
            _sandbox(sandbox_id),
            answer="events",
            json=_payload(
                models.STREAM_EXEC_SANDBOX.request, {"command": command, **options}
            ),
            headers={"cache-control": "no-store", "accept": "text/event-stream"},
        )

    @_endpoint
    def list_files(self, sandbox_id: str, path: str) -> _Call[models.FileList]:
        return _call(models.LIST_FILES, _sandbox(sandbox_id), params={"path": path})

    @_endpoint
    def get_file_details(self, sandbox_id: str, path: str) -> _Call[models.FileDetails]:
        return _call(
            models.GET_FILE_DETAILS, _sandbox(sandbox_id), params={"path": path}
        )

    @_endpoint
    def delete_file(self, sandbox_id: str, path: str) -> _Call[models.FileEntry]:
        return _call(models.DELETE_FILE, _sandbox(sandbox_id), params={"path": path})

    @_flow
    def read_file(
        self,
        sandbox_id: str,
        path: str,
        *,
        max_bytes: int | None = None,
        truncate: bool = False,
    ) -> _Flow[bytes]:
        params = _checked(_sandbox)(sandbox_id)
        limit = _checked(_byte_count.validate_python)(
            self._transport.max_read_bytes if max_bytes is None else max_bytes
        )
        [body] = yield [
            _call(
                models.DOWNLOAD_FILE,
                params,
                answer="bytes",
                limit=limit if truncate else limit + 1,
                params={"path": path},
            )
        ]
        if len(body) > limit:
            raise FileTooLargeError(
                f"{path} holds more than {limit} bytes, the most this read takes."
            )
        return body

    @_chunks
    def download_file(self, sandbox_id: str, path: str) -> _Call[bytes]:
        return _call(
            models.DOWNLOAD_FILE,
            _sandbox(sandbox_id),
            answer="chunks",
            params={"path": path},
        )

    @_flow
    def write_file(
        self, sandbox_id: str, path: str, content: bytes | bytearray | memoryview | str
    ) -> _Flow[models.FileEntry]:
        try:
            params = _checked(_sandbox)(sandbox_id)
            body = memoryview(
                content.encode() if isinstance(content, str) else bytes(content)
            )
        finally:
            del content
        if len(body) <= models.UPLOAD_BODY_MAX_BYTES:
            [entry] = yield [
                _call(
                    models.UPLOAD_FILE,
                    params,
                    params={"path": path},
                    content=body.obj,
                    headers={"content-type": "application/octet-stream"},
                )
            ]
            return entry
        [start] = yield [
            _call(
                models.START_UPLOAD,
                params,
                json=_checked(_payload)(
                    models.UploadStartRequest, {"size_bytes": len(body)}
                ),
            )
        ]
        for first in range(0, len(start.parts), models.UPLOAD_PARTS_AT_ONCE):
            yield [
                _call(
                    UPLOAD_PART,
                    {"url": part.url},
                    auth=httpx2.Auth(),
                    content=bytes(
                        body[
                            (part.part_number - 1) * start.part_bytes : part.part_number
                            * start.part_bytes
                        ]
                    ),
                )
                for part in start.parts[first : first + models.UPLOAD_PARTS_AT_ONCE]
            ]
        [entry] = yield [
            _call(
                models.FINISH_UPLOAD,
                params,
                json=_checked(_payload)(
                    models.UploadFinishRequest,
                    {"key": start.key, "path": path, "upload_id": start.upload_id},
                ),
            )
        ]
        return entry

    @_flow
    def upload_dir(
        self, sandbox_id: str, local_path: str | os.PathLike[str], remote_path: str
    ) -> _Flow[None]:
        params = _checked(_sandbox)(sandbox_id)
        if not Path(local_path).is_dir():
            raise NotADirectoryError(f"{local_path} is not a directory.")
        archive = _BoundedArchive(models.MAX_ARCHIVE_BYTES, local_path)
        with tarfile.open(fileobj=archive, mode="w:gz") as tar:
            for entry in os.scandir(os.path.realpath(local_path)):
                tar.add(entry.path, arcname=entry.name)
        yield [
            _call(
                models.UPLOAD_DIRECTORY,
                params,
                params={"path": remote_path},
                content=archive.getvalue(),
                headers={"content-type": "application/octet-stream"},
            )
        ]

    @_flow
    def download_dir(
        self, sandbox_id: str, remote_path: str, local_path: str | os.PathLike[str]
    ) -> _Flow[None]:
        [archive] = yield [
            _call(
                models.DOWNLOAD_DIRECTORY,
                _checked(_sandbox)(sandbox_id),
                answer="bytes",
                params={"path": remote_path},
            )
        ]
        destination = Path(local_path).absolute()
        destination.parent.mkdir(parents=True, exist_ok=True)
        with (
            tempfile.TemporaryDirectory(
                prefix=".sandcovery-", dir=destination.parent
            ) as staging,
            tarfile.open(fileobj=io.BytesIO(archive), mode="r:gz") as tar,
        ):
            members, symlinks = _members(tar, staging)
            tar.extractall(staging, members=members, filter="data")
            outside = [
                f"{path} -> {target}"
                for path, target in symlinks.items()
                if not _stays_inside(path, target)
            ]
            for path in sorted(
                symlinks, key=lambda path: len(path.parts), reverse=True
            ):
                if _stays_inside(path, symlinks[path]):
                    os.symlink(symlinks[path].replace("/", os.sep), Path(staging, path))
            destination.mkdir(exist_ok=True)
            _place(Path(staging), destination)
        if outside:
            warnings.warn(
                f"download_dir left these links out of {destination}, because they could lead outside {remote_path}: {', '.join(outside)}",
                skip_file_prefixes=(os.path.dirname(__file__),),
            )

    @_endpoint
    def port_preview(
        self, sandbox_id: str, port: int, *, ttl_seconds: int | None = None
    ) -> _Call[models.PortPreview]:
        params = {} if ttl_seconds is None else {"ttl_seconds": ttl_seconds}
        return _call(
            models.GET_PORT_PREVIEW,
            {**_sandbox(sandbox_id), "port": port_segment(port)},
            params=params,
        )


class Keys(_Resource[T]):
    @_endpoint
    def list(self) -> _Call[models.KeyList]:
        return _call(models.LIST_KEYS, {})

    @_endpoint
    def create(
        self, name: str, **fields: Unpack[models.CreateKeyRequestOptionsDict]
    ) -> _Call[models.CreatedKey]:
        body = _payload(models.CREATE_KEY.request, {"name": name, **fields})
        return _call(models.CREATE_KEY, {}, json=body)

    @_endpoint
    def get(self, key_id: str) -> _Call[models.Key]:
        return _call(models.GET_KEY, _key(key_id))

    @_endpoint
    def update(
        self, key_id: str, **fields: Unpack[models.UpdateKeyRequestDict]
    ) -> _Call[models.Key]:
        body = models.UPDATE_KEY.request.model_validate(
            fields, extra="forbid"
        ).model_dump(mode="json", exclude_unset=True)
        return _call(models.UPDATE_KEY, _key(key_id), json=body)

    @_endpoint
    def revoke(self, key_id: str) -> _Call[models.Key]:
        return _call(models.REVOKE_KEY, _key(key_id))


class OAuthApps(_Resource[T]):
    @_endpoint
    def list(self) -> _Call[models.OAuthAppList]:
        return _call(models.LIST_O_AUTH_APPS, {})

    @_endpoint
    def create(
        self, name: str, redirect_uris: builtins.list[str]
    ) -> _Call[models.OAuthApp]:
        body = _payload(
            models.CREATE_O_AUTH_APP.request,
            {"name": name, "redirect_uris": redirect_uris},
        )
        return _call(models.CREATE_O_AUTH_APP, {}, json=body)

    @_endpoint
    def get(self, client_id: str) -> _Call[models.OAuthApp]:
        return _call(models.GET_O_AUTH_APP, _oauth_app(client_id))

    @_endpoint
    def update(
        self, client_id: str, **fields: Unpack[models.UpdateOAuthAppRequestDict]
    ) -> _Call[models.OAuthApp]:
        body = models.UPDATE_O_AUTH_APP.request.model_validate(
            fields, extra="forbid"
        ).model_dump(mode="json", exclude_unset=True)
        return _call(models.UPDATE_O_AUTH_APP, _oauth_app(client_id), json=body)

    @_endpoint
    def delete(self, client_id: str) -> _Call[None]:
        return _call(models.DELETE_O_AUTH_APP, _oauth_app(client_id))


class Credentials(_Resource[T]):
    @_endpoint
    def list(self) -> _Call[models.ProviderCredentialList]:
        return _call(models.LIST_PROVIDER_CREDENTIALS, {})

    @_endpoint
    def set(
        self, provider: models.Provider, **fields: str
    ) -> _Call[models.ProviderCredential]:
        return _call(
            models.SET_PROVIDER_CREDENTIAL,
            _provider(provider),
            json=_credential_fields.validate_python(fields),
        )

    @_endpoint
    def add(
        self, provider: models.Provider, **fields: str
    ) -> _Call[models.ProviderCredential]:
        return _call(
            models.ADD_PROVIDER_CREDENTIAL,
            _provider(provider),
            json=_credential_fields.validate_python(fields),
        )

    @_endpoint
    def delete(self, provider: models.Provider) -> _Call[None]:
        return _call(models.DELETE_PROVIDER_CREDENTIAL, _provider(provider))

    @_endpoint
    def delete_one(self, provider: models.Provider, credential_id: str) -> _Call[None]:
        return _call(
            models.DELETE_ONE_PROVIDER_CREDENTIAL,
            {**_provider(provider), "id": prefixed_id_segment(credential_id, "cred_")},
        )

    @_endpoint
    def list_choices(
        self, provider: models.Provider, field: str, **fields: str
    ) -> _Call[models.CredentialChoices]:
        return _call(
            models.LIST_CREDENTIAL_CHOICES,
            {**_provider(provider), "field": quote(field, safe="")},
            json=_credential_choices.validate_python(fields),
        )

    @_endpoint
    def start_device_sign_in(
        self, provider: models.Provider
    ) -> _Call[models.DeviceSignIn]:
        return _call(models.START_DEVICE_SIGN_IN, _provider(provider))

    @_endpoint
    def poll_device_sign_in(
        self, provider: models.Provider, *, device_code: str
    ) -> _Call[models.DeviceSignInState]:
        body = _payload(
            models.POLL_DEVICE_SIGN_IN.request, {"device_code": device_code}
        )
        return _call(models.POLL_DEVICE_SIGN_IN, _provider(provider), json=body)

    @_endpoint
    def choose_device_sign_in_pool(
        self, provider: models.Provider, *, choice: str, pool: str
    ) -> _Call[models.ProviderCredential]:
        body = _payload(
            models.CHOOSE_DEVICE_SIGN_IN_POOL.request, {"choice": choice, "pool": pool}
        )
        return _call(models.CHOOSE_DEVICE_SIGN_IN_POOL, _provider(provider), json=body)

    @_endpoint
    def start_redirect_sign_in(
        self, provider: models.Provider
    ) -> _Call[models.RedirectSignIn]:
        return _call(models.START_REDIRECT_SIGN_IN, _provider(provider))

    @_endpoint
    def complete_redirect_sign_in(
        self, provider: models.Provider, *, code: str, iss: str, state: str, ticket: str
    ) -> _Call[models.ProviderCredential]:
        body = _payload(
            models.COMPLETE_REDIRECT_SIGN_IN.request,
            {"code": code, "iss": iss, "state": state, "ticket": ticket},
        )
        return _call(models.COMPLETE_REDIRECT_SIGN_IN, _provider(provider), json=body)

    @_endpoint
    def aws_role_grant(self) -> _Call[models.AwsRoleGrant]:
        return _call(models.GET_AWS_ROLE_GRANT, {})

    @_endpoint
    def azure_role_grant(self) -> _Call[models.AzureRoleGrant]:
        return _call(models.GET_AZURE_ROLE_GRANT, {})

    @_endpoint
    def google_role_grant(self) -> _Call[models.GoogleRoleGrant]:
        return _call(models.GET_GOOGLE_ROLE_GRANT, {})

    @_endpoint
    def offer(self) -> _Call[models.Offer]:
        return _call(models.GET_OFFER, {})

    @_endpoint
    def sponsored_grants(self) -> _Call[models.SponsoredGrantList]:
        return _call(models.LIST_SPONSORED_GRANTS, {})

    @_endpoint
    def webhook(self) -> _Call[models.Webhook]:
        return _call(models.GET_WEBHOOK, {})

    @_endpoint
    def set_webhook(
        self, url: str, events: builtins.list[str] | None = None
    ) -> _Call[models.CreatedWebhook]:
        return _call(
            models.SET_WEBHOOK,
            {},
            json=_payload(models.SET_WEBHOOK.request, {"events": events, "url": url}),
        )

    @_endpoint
    def delete_webhook(self) -> _Call[None]:
        return _call(models.DELETE_WEBHOOK, {})


class Billing(_Resource[T]):
    @_endpoint
    def get(self) -> _Call[models.Billing]:
        return _call(models.GET_BILLING, {})

    @_endpoint
    def balance(self) -> _Call[models.Balance]:
        return _call(models.GET_BALANCE, {})

    @_endpoint
    def buy_credits(self, *, amount_micro_usd: int) -> _Call[models.CreditCheckout]:
        body = _payload(
            models.BUY_CREDITS.request, {"amount_micro_usd": amount_micro_usd}
        )
        return _call(models.BUY_CREDITS, {}, json=body)

    @_endpoint
    def start_subscription(
        self, *, plan: models.PaidPlan
    ) -> _Call[models.SubscriptionCheckout]:
        body = _payload(models.START_SUBSCRIPTION.request, {"plan": plan})
        return _call(models.START_SUBSCRIPTION, {}, json=body)

    @_endpoint
    def start_hosted_agent(
        self,
        *,
        interval: models.HostedAgentInterval,
        preset: str,
        intent: str | None = None,
    ) -> _Call[models.HostedAgentCheckout]:
        body = _payload(
            models.START_HOSTED_AGENT.request,
            {"intent": intent, "interval": interval, "preset": preset},
        )
        return _call(models.START_HOSTED_AGENT, {}, json=body)

    @_endpoint
    def list_open_source_repositories(self) -> _Call[models.OpenSourceRepositoryList]:
        return _call(models.LIST_OPEN_SOURCE_REPOSITORIES, {})

    @_endpoint
    def claim_open_source(self, *, repository_id: int) -> _Call[models.OpenSourceGrant]:
        body = _payload(
            models.CLAIM_OPEN_SOURCE.request, {"repository_id": repository_id}
        )
        return _call(models.CLAIM_OPEN_SOURCE, {}, json=body)

    @_endpoint
    def redeem_sponsored_code(self, *, code: str) -> _Call[models.SponsoredHoursGrant]:
        body = _payload(models.REDEEM_SPONSORED_CODE.request, {"code": code})
        return _call(models.REDEEM_SPONSORED_CODE, {}, json=body)

    @_endpoint
    def apply_for_startups(
        self,
        *,
        website: str,
        utm_campaign: str | None = None,
        utm_content: str | None = None,
        utm_medium: str | None = None,
        utm_source: str | None = None,
        utm_term: str | None = None,
    ) -> _Call[models.StartupApplication]:
        body = _payload(
            models.APPLY_FOR_STARTUPS.request,
            {
                "utm_campaign": utm_campaign,
                "utm_content": utm_content,
                "utm_medium": utm_medium,
                "utm_source": utm_source,
                "utm_term": utm_term,
                "website": website,
            },
        )
        return _call(models.APPLY_FOR_STARTUPS, {}, json=body)

    @_endpoint
    def open_billing_portal(self) -> _Call[models.BillingPortalSession]:
        return _call(models.OPEN_BILLING_PORTAL, {})

    @_endpoint
    def set_auto_top_up(
        self,
        *,
        amount_micro_usd: int,
        threshold_micro_usd: int,
        **options: Unpack[models.AutoTopUpRequestOptionsDict],
    ) -> _Call[models.AutoTopUpChange]:
        body = models.SET_AUTO_TOP_UP.request.model_validate(
            {
                "amount_micro_usd": amount_micro_usd,
                "threshold_micro_usd": threshold_micro_usd,
                **options,
            },
            extra="forbid",
        ).model_dump(mode="json", exclude_unset=True)
        return _call(models.SET_AUTO_TOP_UP, {}, json=body)

    @_endpoint
    def stop_auto_top_up(self) -> _Call[models.AutoTopUp]:
        return _call(models.STOP_AUTO_TOP_UP, {})


class Activity(_Resource[T]):
    @_endpoint
    def list(
        self,
        *,
        cursor: str | None = None,
        limit: int | None = None,
        outcome: models.ActivityOutcome | None = None,
        sandbox_id: str | None = None,
        order: models.SortOrder | None = None,
        action: models.ActivityAction | None = None,
        since: str | None = None,
    ) -> _Call[models.ActivityList]:
        params = {
            key: value
            for key, value in {
                "action": action,
                "cursor": cursor,
                "limit": limit,
                "outcome": outcome,
                "sandbox_id": sandbox_id,
                "order": order,
                "since": since,
            }.items()
            if value is not None
        }
        return _call(models.LIST_ACTIVITY, {}, params=params)

    @_pages
    def list_all(
        self,
        *,
        limit: int | None = models.MAX_PAGE_LIMIT,
        outcome: models.ActivityOutcome | None = None,
        sandbox_id: str | None = None,
        order: models.SortOrder | None = None,
        action: models.ActivityAction | None = None,
        since: str | None = None,
    ) -> Callable[[str | None], _Call[models.ActivityList]]:
        return lambda cursor: Activity.list.build(
            self,
            cursor=cursor,
            limit=limit,
            outcome=outcome,
            sandbox_id=sandbox_id,
            order=order,
            action=action,
            since=since,
        )

    @_endpoint
    def summary(self, *, since: str) -> _Call[models.ActivitySummary]:
        return _call(models.GET_ACTIVITY_SUMMARY, {}, params={"since": since})


class Ci(_Resource[T]):
    @_endpoint
    def list_jobs(
        self, *, cursor: str | None = None, limit: int | None = None
    ) -> _Call[models.CiJobList]:
        params = {
            key: value
            for key, value in {"cursor": cursor, "limit": limit}.items()
            if value is not None
        }
        return _call(models.LIST_CI_JOBS, {}, params=params)

    @_pages
    def list_all_jobs(
        self, *, limit: int | None = models.MAX_PAGE_LIMIT
    ) -> Callable[[str | None], _Call[models.CiJobList]]:
        return lambda cursor: Ci.list_jobs.build(self, cursor=cursor, limit=limit)

    @_endpoint
    def get_job(self, job_id: str) -> _Call[models.CiJob]:
        return _call(models.GET_CI_JOB, {"job_id": prefixed_id_segment(job_id, "cij_")})

    @_endpoint
    def list_accounts(self) -> _Call[models.CiAccountList]:
        return _call(models.LIST_CI_ACCOUNTS, {})

    @_endpoint
    def list_installations(self) -> _Call[models.CiInstallationList]:
        return _call(models.LIST_CI_INSTALLATIONS, {})

    @_endpoint
    def list_providers(self) -> _Call[models.CiProviderList]:
        return _call(models.LIST_CI_PROVIDERS, {})

    @_endpoint
    def unlink_installation(self, installation_id: int) -> _Call[None]:
        return _call(
            models.UNLINK_CI_INSTALLATION,
            {"installation_id": github_id_segment(installation_id)},
        )


class Agents(_Resource[T]):
    @_endpoint
    def presets(self) -> _Call[models.AgentPresetList]:
        return _call(models.LIST_AGENT_PRESETS, {})

    @_endpoint
    def create(
        self,
        *,
        preset: str,
        routing: models.AgentRouting | None = None,
        hosted: bool | None = None,
        checkout_session_id: str | None = None,
        intent: str | None = None,
    ) -> _Call[models.Agent]:
        body = _payload(
            models.CREATE_AGENT.request,
            {
                "checkout_session_id": checkout_session_id,
                "hosted": hosted,
                "intent": intent,
                "preset": preset,
                "routing": routing,
            },
        )
        return _call(models.CREATE_AGENT, {}, json=body)

    @_endpoint
    def list(self) -> _Call[models.AgentList]:
        return _call(models.LIST_AGENTS, {})

    @_endpoint
    def get(self, agent_id: str) -> _Call[models.Agent]:
        return _call(models.GET_AGENT, _agent(agent_id))

    @_endpoint
    def delete(self, agent_id: str) -> _Call[None]:
        return _call(models.DELETE_AGENT, _agent(agent_id))

    @_endpoint
    def start(self, agent_id: str) -> _Call[models.Agent]:
        return _call(models.START_AGENT, _agent(agent_id))

    @_endpoint
    def stop(self, agent_id: str) -> _Call[models.Agent]:
        return _call(models.STOP_AGENT, _agent(agent_id))

    @_endpoint
    def restart(self, agent_id: str) -> _Call[models.Agent]:
        return _call(models.RESTART_AGENT, _agent(agent_id))

    @_endpoint
    def logs(
        self, agent_id: str, *, lines: int | None = None
    ) -> _Call[models.AgentLogs]:
        params = {
            key: value for key, value in {"lines": lines}.items() if value is not None
        }
        return _call(models.GET_AGENT_LOGS, _agent(agent_id), params=params)

    @_endpoint
    def session(self, agent_id: str, *, cols: int, rows: int) -> _Call[models.Process]:
        body = _payload(models.OPEN_AGENT_SESSION.request, {"cols": cols, "rows": rows})
        return _call(models.OPEN_AGENT_SESSION, _agent(agent_id), json=body)

    @_endpoint
    def setup(self, agent_id: str) -> _Call[models.AgentSetup]:
        return _call(models.GET_AGENT_SETUP, _agent(agent_id))

    @_endpoint
    def answer_setup(
        self,
        agent_id: str,
        *,
        choice: int | None = None,
        start_over: bool = False,
        **options: Unpack[models.AgentSetupRequestOptionsDict],
    ) -> _Call[models.AgentSetup]:
        body = models.ANSWER_AGENT_SETUP.request.model_validate(
            {"choice": choice, "start_over": start_over, **options}, extra="forbid"
        ).model_dump(mode="json", exclude_unset=True)
        return _call(models.ANSWER_AGENT_SETUP, _agent(agent_id), json=body)

    @_endpoint
    def ssh(self, agent_id: str, *, public_key: str) -> _Call[models.Process]:
        body = _payload(models.OPEN_AGENT_SSH.request, {"public_key": public_key})
        return _call(models.OPEN_AGENT_SSH, _agent(agent_id), json=body)

    @_endpoint
    def web(self, agent_id: str) -> _Call[models.AgentWebLink]:
        return _call(models.OPEN_AGENT_WEB, _agent(agent_id))

    @_endpoint
    def web_sign_in(
        self, agent_id: str, *, state: str, host: str | None = None
    ) -> _Call[models.AgentWebLink]:
        body = _payload(
            models.SIGN_IN_AGENT_WEB.request, {"state": state, "host": host}
        )
        return _call(models.SIGN_IN_AGENT_WEB, _agent(agent_id), json=body)


class Pricing(_Resource[T]):
    @_endpoint
    def get(self) -> _Call[models.Pricing]:
        return _call(models.GET_PRICING, {})

    @_endpoint
    def monthly(
        self,
        *,
        size: str,
        hours_per_day: float,
        arch: models.ArchitecturePick | None = None,
        os: models.OperatingSystemPick | None = None,
        region: models.PricedRegion | None = None,
    ) -> _Call[models.MonthlyCostList]:
        params = {
            key: value
            for key, value in {
                "arch": arch,
                "hours_per_day": hours_per_day,
                "os": os,
                "region": region,
                "size": size,
            }.items()
            if value is not None
        }
        return _call(models.ESTIMATE_MONTHLY_COST, {}, params=params)


class Accountless(_Resource[T]):
    @_endpoint
    def start(self, *, source: str | None = None) -> _Call[models.AccountlessTrial]:
        body = _payload(models.PROVISION_ACCOUNTLESS.request, {"source": source})
        return _call(models.PROVISION_ACCOUNTLESS, {}, json=body, auth=httpx2.Auth())

    @_endpoint
    def claim(self) -> _Call[models.ClaimedOrganization]:
        return _call(models.COMPLETE_ACCOUNTLESS, {})


class Health(_Resource[T]):
    @_endpoint
    def check(self) -> _Call[models.Health]:
        return _call(models.HEALTH, {}, auth=httpx2.Auth())


class Problems(_Resource[T]):
    @_endpoint
    def report(
        self, message: str, *, path: str | None = None
    ) -> _Call[models.ProblemReportReceipt]:
        body = _payload(
            models.REPORT_PROBLEM.request, {"message": message, "path": path}
        )
        return _call(models.REPORT_PROBLEM, {}, json=body)


class Providers(_Resource[T]):
    @_endpoint
    def benchmark_history(self) -> _Call[models.BenchmarkHistory]:
        return _call(models.LIST_BENCHMARK_HISTORY, {})

    @_endpoint
    def list(
        self, *, os: models.OperatingSystemPick | None = None
    ) -> _Call[models.ProviderBoard]:
        params = {} if os is None else {"os": os}
        return _call(models.LIST_PROVIDERS, {}, params=params)

    @_endpoint
    def catalog(
        self, *, os: models.OperatingSystemPick | None = None
    ) -> _Call[models.ProviderCatalog]:
        params = {} if os is None else {"os": os}
        return _call(models.LIST_CATALOG, {}, params=params)

    @_endpoint
    def get(self, provider: models.Provider) -> _Call[models.ProviderBoardEntry]:
        return _call(models.GET_PROVIDER, _provider(provider))

    @_endpoint
    def preview_route(
        self,
        *,
        os: models.OperatingSystemPick | None = None,
        region: str | None = None,
        route: models.RouteSort | None = None,
        size: str | None = None,
        without: str | None = None,
    ) -> _Call[models.RoutePreview]:
        params = {
            key: value
            for key, value in {
                "os": os,
                "region": region,
                "route": route,
                "size": size,
                "without": without,
            }.items()
            if value is not None
        }
        return _call(models.PREVIEW_ROUTE, {}, params=params)

    @_endpoint
    def uptime_history(
        self, provider: models.Provider
    ) -> _Call[models.ProviderUptimeHistory]:
        return _call(models.GET_PROVIDER_UPTIME_HISTORY, _provider(provider))


class Stats(_Resource[T]):
    @_endpoint
    def get(self) -> _Call[models.Stats]:
        return _call(models.GET_STATS, {})

    @_endpoint
    def get_visibility(self) -> _Call[models.StatsVisibility]:
        return _call(models.GET_STATS_VISIBILITY, {})

    @_endpoint
    def set_visibility(
        self, visibility: models.StatsVisibilityLevel
    ) -> _Call[models.StatsVisibility]:
        body = _payload(models.SET_STATS_VISIBILITY.request, {"visibility": visibility})
        return _call(models.SET_STATS_VISIBILITY, {}, json=body)

    @_endpoint
    def hackathon_leaderboard(self, slug: str) -> _Call[models.HackathonBoard]:
        return _call(
            models.GET_HACKATHON_LEADERBOARD,
            {"slug": _hackathon_slug_path.validate_python(slug)},
        )

    @_endpoint
    def leaderboard(self) -> _Call[models.Leaderboard]:
        return _call(models.GET_LEADERBOARD, {})

    @_endpoint
    def get_unit(self, position: int) -> _Call[models.StatsUnit]:
        return _call(models.GET_STATS_UNIT, {"position": position_segment(position)})

    @_endpoint
    def get_shared(self, token: str) -> _Call[models.SharedStats]:
        return _call(models.GET_SHARED_STATS, _shared(token))


class Templates(_Resource[T]):
    @_endpoint
    def create(
        self, *, image: str | None = None, dockerfile: str | None = None
    ) -> _Call[models.Template]:
        source = {
            key: value
            for key, value in {"image": image, "dockerfile": dockerfile}.items()
            if value is not None
        }
        chosen = (
            models.TemplateImageSource
            if dockerfile is None
            else models.TemplateDockerfileSource
        )
        return _call(
            models.CREATE_TEMPLATE, {}, json=source and _payload(chosen, source)
        )

    @_endpoint
    def list(self) -> _Call[models.TemplateList]:
        return _call(models.LIST_TEMPLATES, {})

    @_endpoint
    def get(self, template_id: str) -> _Call[models.Template]:
        return _call(
            models.GET_TEMPLATE,
            {"template_id": prefixed_id_segment(template_id, "tpl_")},
        )

    @_endpoint
    def delete(self, template_id: str) -> _Call[models.Template]:
        return _call(
            models.DELETE_TEMPLATE,
            {"template_id": prefixed_id_segment(template_id, "tpl_")},
        )


class Usage(_Resource[T]):
    @_endpoint
    def get(
        self, *, from_: str, to: str, api_key_id: str | None = None
    ) -> _Call[models.Usage]:
        params = {"from": from_, "to": to}
        if api_key_id is not None:
            params["api_key_id"] = api_key_id
        return _call(models.GET_USAGE, {}, params=params)

    @_endpoint
    def history(
        self, *, from_: str, to: str, api_key_id: str | None = None
    ) -> _Call[models.UsageHistory]:
        params = {"from": from_, "to": to}
        if api_key_id is not None:
            params["api_key_id"] = api_key_id
        return _call(models.GET_USAGE_HISTORY, {}, params=params)

    @_endpoint
    def live(self, *, api_key_id: str | None = None) -> _Call[models.LiveUsage]:
        params = {} if api_key_id is None else {"api_key_id": api_key_id}
        return _call(models.GET_LIVE_USAGE, {}, params=params)

    @_endpoint
    def totals(self, *, api_key_id: str | None = None) -> _Call[models.UsageTotals]:
        params = {} if api_key_id is None else {"api_key_id": api_key_id}
        return _call(models.GET_USAGE_TOTALS, {}, params=params)

    @_endpoint
    def list_shares(self) -> _Call[models.UsageShareList]:
        return _call(models.LIST_USAGE_SHARES, {})

    @_endpoint
    def share(
        self, *, figures: list[models.UsageShareFigure], period: models.UsagePeriod
    ) -> _Call[models.UsageShare]:
        body = _payload(
            models.CREATE_USAGE_SHARE.request, {"figures": figures, "period": period}
        )
        return _call(models.CREATE_USAGE_SHARE, {}, json=body)

    @_endpoint
    def revoke_share(self, share_id: str) -> _Call[None]:
        return _call(
            models.REVOKE_USAGE_SHARE,
            {"share_id": prefixed_id_segment(share_id, "ush_")},
        )

    @_endpoint
    def get_shared(self, token: str) -> _Call[models.SharedUsage]:
        return _call(models.GET_SHARED_USAGE, _shared(token))

    @_endpoint
    def estimate(
        self, **spec: Unpack[models.EstimateRequestDict]
    ) -> _Call[models.EstimateList]:
        body = _payload(models.ESTIMATE_COST.request, spec)
        return _call(models.ESTIMATE_COST, {}, json=body)


class _CapyCacheEntry(BaseModel):
    model_config = ConfigDict(strict=True)
    api_key: str
    expires_at: AwareDatetime
    key_id: str | None = None
    refused_from: AwareDatetime | None = None
    renew_before: AwareDatetime | None = None
    token_sha256: str

    def left(self) -> float:
        return (self.expires_at - datetime.now(UTC)).total_seconds()

    def newer(self, answered: _CapyCacheEntry, token_file: str) -> bool:
        if self.token_sha256 == answered.token_sha256:
            return False
        try:
            token = Path(token_file).read_text().strip()
        except (OSError, ValueError):
            return False
        return self.token_sha256 == _digest(token)


class _CapyClaims(BaseModel):
    model_config = ConfigDict(strict=True)
    aud: str


class _CapyHeld:
    entry: _CapyCacheEntry | None = None
    file: Path
    renew: Callable[[], Callable[[], None] | None]
    tried: str = ""
    tried_at: float = -math.inf
    closed: bool = False
    _due: datetime | None = None
    _pid: int = 0
    _timer: threading.Timer | None = None

    def arm(self) -> None:
        due = self.entry.renew_before if self.entry is not None else None
        pid = os.getpid()
        if due is None or self.closed or (due, pid) == (self._due, self._pid):
            return
        self._stop()
        self._due, self._pid = due, pid
        if due == CAPY_NEVER:
            return
        left = (due - datetime.now(UTC)).total_seconds() - CAPY_RENEW_AHEAD_SECONDS
        self._timer = threading.Timer(
            left if left > 0 else CAPY_TOKEN_RECHECK_SECONDS,
            _look_again,
            [WeakMethod(self._look)],
        )
        self._timer.daemon = True
        self._timer.start()

    def close(self) -> None:
        self.closed = True
        self._stop()

    def _look(self) -> None:
        self._due = None
        renew = self.renew()
        if renew is None or _capy_entry(self.file, self.entry) is None:
            return
        with contextlib.suppress(Exception):
            renew()
        self.arm()

    def _stop(self) -> None:
        if self._timer is not None and self._pid == os.getpid():
            self._timer.cancel()

    def __del__(self) -> None:
        self._stop()

    def tried_lately(self, token: str) -> bool:
        return (
            self.tried == _digest(token)
            and time.monotonic() - self.tried_at < CAPY_FAILED_TRADE_SECONDS
        )


@dataclass(repr=False)
class _CapyToken:
    token: str
    file: Path
    entry: _CapyCacheEntry | None
    shared: _CapyHeld
    held: _CapyCacheEntry | None = None

    def trades(self) -> bool:
        if self.entry is None:
            return True
        if not self.token:
            return False
        if self.entry.token_sha256 == _digest(self.token):
            return False
        return self.entry.renew_before is None or not self.shared.tried_lately(
            self.token
        )

    def renewing(self) -> _CapyCacheEntry | None:
        if (
            self.entry is None
            or self.entry.renew_before is None
            or self.entry.left() <= CAPY_KEY_ENDING_SECONDS
        ):
            return None
        return self.entry


def _digest(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def _capy_token(token_file: str, entry: _CapyCacheEntry | None) -> str | None:
    try:
        token = Path(token_file).read_text().strip()
        claims = _CapyClaims.model_validate(
            json.loads(base64.urlsafe_b64decode(token.split(".")[1] + "=="))
        )
    except (OSError, IndexError, ValueError) as error:
        if entry is not None and entry.renew_before is not None:
            return ""
        if isinstance(error, OSError):
            raise
        return None
    return token if claims.aud.startswith(models.CAPY_AUDIENCE_PREFIX) else None


def _capy_file(base_url: httpx2.URL) -> Path:
    cache_home = os.environ.get("XDG_CACHE_HOME", "")
    origin = f"{base_url.scheme}://{base_url.netloc.decode()}"
    return (
        (Path(cache_home) if os.path.isabs(cache_home) else Path.home() / ".cache")
        / "sandcovery"
        / f"capy-{_digest(origin)[: models.ORIGIN_DIGEST_CHARACTERS]}.json"
    )


def _capy_entry(file: Path, held: _CapyCacheEntry | None) -> _CapyCacheEntry | None:
    if held is not None and held.left() <= 0:
        held = None
    try:
        kept = _CapyCacheEntry.model_validate_json(file.read_bytes())
    except (OSError, ValueError, ValidationError):
        return held
    if kept.left() <= 0 or (
        held is not None
        and held.renew_before is not None
        and (held.api_key != kept.api_key or held.expires_at >= kept.expires_at)
    ):
        return held
    return kept


def _capy_store(
    capy: _CapyToken, response: httpx2.Response, token_file: str
) -> _CapyCacheEntry:
    if not response.is_success:
        raise _failure(response)
    created = models.CapyKey.model_validate_json(response.content)
    old, now = capy.held, datetime.now(UTC)
    ends = _moment(created.key.expires_at)
    entry = _CapyCacheEntry(
        api_key=created.secret,
        expires_at=ends or CAPY_NEVER,
        key_id=created.key.id,
        refused_from=_refused_from(old, now)
        if old is not None and old.key_id == created.key.id
        else None,
        renew_before=_moment(created.renew_before) if ends else CAPY_NEVER,
        token_sha256=_digest(capy.token),
    )
    del created
    stored = _capy_entry(capy.file, None)
    latest = stored if stored and stored.newer(entry, token_file) else entry
    if old is None:
        capy.entry = latest
    elif same := [key for key in (latest, entry) if key.api_key == old.api_key]:
        capy.entry = same[0]
    elif old.left() > 0:
        capy.entry = old.model_copy(update={"token_sha256": entry.token_sha256})
    else:
        capy.entry = latest
    if latest is stored:
        return capy.entry
    capy.file.parent.mkdir(mode=CAPY_CACHE_FOLDER_MODE, parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=f".{capy.file.name}.", dir=capy.file.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as out:
            if hasattr(os, "fchmod"):
                os.fchmod(out.fileno(), CAPY_CACHE_FILE_MODE)
            out.write(entry.model_dump_json(exclude_none=True))
            out.flush()
        os.replace(tmp_name, capy.file)
    except BaseException:
        with contextlib.suppress(OSError):
            os.unlink(tmp_name)
        raise
    return capy.entry


def _refused_from(old: _CapyCacheEntry, now: datetime) -> datetime | None:
    late = old.renew_before is not None and old.renew_before <= now
    return old.expires_at if late else old.refused_from


def _moment(text: str | None) -> datetime | None:
    return datetime.fromisoformat(text) if text else None


class _KeyAuth(httpx2.Auth):
    _http: httpx2.Client | httpx2.AsyncClient
    _exchanging: asyncio.Lock
    _sync_exchanging: threading.Lock
    _token_file: str

    def __init__(self, key: str | None) -> None:
        self._key = key
        self.shared = _CapyHeld()

    def connect(self, base_url: str | None) -> httpx2.URL:
        self._key = (
            os.environ.get("SANDCOVERY_API_KEY", "") if self._key is None else self._key
        ).strip()
        if not all("!" <= character <= "~" for character in self._key):
            raise ValueError(
                "The API key in api_key or SANDCOVERY_API_KEY holds a space, a line break, "
                "or another character a key never holds."
            )
        self._token_file = (
            "" if self._key else os.environ.get("CAPY_OIDC_TOKEN_FILE", "")
        )
        return httpx2.URL(base_url or models.SANDCOVERY_ORIGIN).join("/")

    def attach[C: httpx2.Client | httpx2.AsyncClient](self, http: C) -> C:
        auth = copy.copy(self)
        auth._http = http
        auth._exchanging = asyncio.Lock()
        auth._sync_exchanging = threading.Lock()
        http.auth = auth
        return http

    def _capy(self) -> _CapyToken | None:
        file = _capy_file(self._http.base_url)
        entry = _capy_entry(file, self.shared.entry)
        token = _capy_token(self._token_file, entry)
        if token is None:
            return None
        if entry is not None:
            entry = self._keep(entry, file)
        return _CapyToken(token, file, entry, self.shared)

    def _exchange(self, capy: _CapyToken) -> httpx2.Request:
        capy.held = capy.renewing()
        capy.shared.tried = _digest(capy.token)
        capy.shared.tried_at = time.monotonic()
        return self._http.build_request(
            "POST",
            models.CAPY_KEYS_PATH,
            json={"token": capy.token},
            headers={"authorization": f"Bearer {capy.held.api_key}"}
            if capy.held is not None
            else None,
        )

    def _hold(self, capy: _CapyToken, error: Exception | None) -> _CapyCacheEntry:
        digest = _digest(capy.token)
        if error is not None and (
            capy.entry is None or capy.entry.token_sha256 != digest
        ):
            capy.entry = _capy_entry(capy.file, self.shared.entry)
        entry = capy.entry
        if entry is None or (
            entry.renew_before is None and entry.token_sha256 != digest
        ):
            raise error or AssertionError("a trade without an error leaves a key")
        return self._keep(entry, capy.file)

    def _keep(self, entry: _CapyCacheEntry, file: Path) -> _CapyCacheEntry:
        newest = self.shared.entry
        if (
            newest is not None
            and newest.api_key == entry.api_key
            and newest.newer(entry, self._token_file)
        ):
            entry = newest
        self.shared.entry, self.shared.file = entry, file
        self.shared.arm()
        return entry

    def _refused_for(self, request: httpx2.Request, response: httpx2.Response) -> float:
        if not self._token_file or response.status_code != httpx2.codes.UNAUTHORIZED:
            return 0
        sent = request.headers.get("authorization")
        own = self.shared.entry
        held = _capy_entry(_capy_file(self._http.base_url), own)
        if (
            held is not None
            and held.refused_from is not None
            and sent == f"Bearer {held.api_key}"
        ):
            since = (datetime.now(UTC) - held.refused_from).total_seconds()
            if 0 <= since < CAPY_REFUSED_SECONDS:
                replays = isinstance(request.stream, httpx2.ByteStream)
                return CAPY_REFUSED_SECONDS - since if replays else 0
        if own is not None and sent == f"Bearer {own.api_key}":
            self.shared.entry = None
        return 0

    def _repeats(
        self, request: httpx2.Request, response: httpx2.Response, until: float
    ) -> bool:
        return (
            not self.shared.closed
            and time.monotonic() < until
            and self._refused_for(request, response) > 0
        )

    def _unclosed(self) -> None:
        if self.shared.closed:
            raise RuntimeError(CLIENT_CLOSED)

    def _sync_key(self) -> str | None:
        if not self._token_file:
            return self._key
        http = cast("httpx2.Client", self._http)
        with self._sync_exchanging:
            capy, failure = self._capy(), None
            self._unclosed()
            if capy is None:
                return None
            if capy.trades():
                try:
                    _capy_store(
                        capy,
                        http.send(self._exchange(capy), auth=None),
                        self._token_file,
                    )
                except (
                    httpx2.HTTPError,
                    SandcoveryError,
                    OSError,
                    ValueError,
                ) as error:
                    failure = error
            entry = self._hold(capy, failure)
            self._unclosed()
            return entry.api_key

    def sync_auth_flow(
        self, request: httpx2.Request
    ) -> Generator[httpx2.Request, httpx2.Response]:
        if key := self._sync_key():
            request.headers["authorization"] = f"Bearer {key}"
        response = yield request
        until = time.monotonic() + self._refused_for(request, response)
        while self._repeats(request, response, until):
            response.read()
            time.sleep(CAPY_REFUSED_RETRY_SECONDS)
            if not self._repeats(request, response, until):
                return
            response = yield request

    async def _async_key(self) -> str | None:
        if not self._token_file:
            return self._key
        http = cast("httpx2.AsyncClient", self._http)
        async with self._exchanging:
            capy, failure = self._capy(), None
            self._unclosed()
            if capy is None:
                return None
            if capy.trades():
                try:
                    _capy_store(
                        capy,
                        await http.send(self._exchange(capy), auth=None),
                        self._token_file,
                    )
                except (
                    httpx2.HTTPError,
                    SandcoveryError,
                    OSError,
                    ValueError,
                ) as error:
                    failure = error
            entry = self._hold(capy, failure)
            self._unclosed()
            return entry.api_key

    async def async_auth_flow(
        self, request: httpx2.Request
    ) -> AsyncGenerator[httpx2.Request, httpx2.Response]:
        if key := await self._async_key():
            request.headers["authorization"] = f"Bearer {key}"
        response = yield request
        until = time.monotonic() + self._refused_for(request, response)
        while self._repeats(request, response, until):
            await response.aread()
            await asyncio.sleep(CAPY_REFUSED_RETRY_SECONDS)
            if not self._repeats(request, response, until):
                return
            response = yield request


def _look_again(method: WeakMethod[Callable[[], None]]) -> None:
    if (look := method()) is not None:
        look()


class _Resources[T: "_Transport | _AsyncTransport"]:
    def __init__(self, calls: T) -> None:
        self._intent = calls.intent
        self.sandboxes = Sandboxes(calls)
        self.accountless = Accountless(calls)
        self.activity = Activity(calls)
        self.agents = Agents(calls)
        self.billing = Billing(calls)
        self.ci = Ci(calls)
        self.credentials = Credentials(calls)
        self.health = Health(calls)
        self.keys = Keys(calls)
        self.oauth_apps = OAuthApps(calls)
        self.pricing = Pricing(calls)
        self.problems = Problems(calls)
        self.providers = Providers(calls)
        self.stats = Stats(calls)
        self.templates = Templates(calls)
        self.usage = Usage(calls)

    @contextlib.contextmanager
    def intent(self, label: str | None) -> Generator[None]:
        token = self._intent.set(label)
        try:
            yield
        finally:
            self._intent.reset(token)


class Sandcovery(_Resources[_Transport]):
    def __init__(
        self,
        api_key: str | None = None,
        *,
        base_url: str | None = None,
        timeout: float | None = None,
        max_read_bytes: int = models.MAX_ARCHIVE_BYTES,
        transport: httpx2.BaseTransport | None = None,
    ) -> None:
        auth = _KeyAuth(api_key)
        del api_key
        url = auth.connect(base_url)
        self._transport = _Transport(
            lambda: auth.attach(
                httpx2.Client(
                    base_url=url,
                    headers={"user-agent": USER_AGENT.format("python")},
                    timeout=DEFAULT_TIMEOUT_SECONDS if timeout is None else timeout,
                    transport=transport,
                    event_hooks={"request": [_keep_alive]},
                )
            ),
            max_read_bytes,
            timeout,
            auth.shared,
        )
        super().__init__(self._transport)
        self.send_feedback = self.problems.report

    def close(self) -> None:
        self._transport.close()

    def __enter__(self) -> Self:
        return self

    def __exit__(self, kind: type[BaseException] | None, *_: object) -> None:
        with contextlib.suppress(*(() if kind is None else (Exception,))):
            self.close()


class AsyncSandcovery(_Resources[_AsyncTransport]):
    def __init__(
        self,
        api_key: str | None = None,
        *,
        base_url: str | None = None,
        timeout: float | None = None,
        max_read_bytes: int = models.MAX_ARCHIVE_BYTES,
        transport: httpx2.AsyncBaseTransport | None = None,
    ) -> None:
        auth = _KeyAuth(api_key)
        del api_key
        url = auth.connect(base_url)
        self._transport = _AsyncTransport(
            lambda: auth.attach(
                httpx2.AsyncClient(
                    base_url=url,
                    headers={"user-agent": USER_AGENT.format("python")},
                    timeout=DEFAULT_TIMEOUT_SECONDS if timeout is None else timeout,
                    transport=transport,
                    event_hooks={"request": [_async_keep_alive]},
                )
            ),
            max_read_bytes,
            timeout,
            auth.shared,
            shared=transport is not None,
        )
        super().__init__(self._transport)
        self.send_feedback = self.problems.report

    async def aclose(self) -> None:
        await self._transport.aclose()

    async def __aenter__(self) -> Self:
        return self

    async def __aexit__(self, kind: type[BaseException] | None, *_: object) -> None:
        with contextlib.suppress(*(() if kind is None else (Exception,))):
            await self.aclose()


def named[C: Sandcovery | AsyncSandcovery](sandcovery: C, name: str) -> C:
    sandcovery._transport.name(USER_AGENT.format(name))
    return sandcovery
