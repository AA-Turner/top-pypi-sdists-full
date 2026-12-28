from __future__ import annotations

import asyncio
import concurrent.futures
import contextlib
import itertools
import json
import threading
from collections.abc import Awaitable, Callable, Collection, Coroutine
from dataclasses import dataclass
from typing import Any, TypeVar, Union

COMMAND_TIMEOUT_SECONDS = 10.0
EXTENSION_URL = "chrome-extension://"
T = TypeVar("T")
EventHandler = Callable[[str, dict[str, Any], Union[str, None]], None]

_lock = threading.Lock()
_loop: asyncio.AbstractEventLoop | None = None


def on_browser_loop(work: Coroutine[Any, Any, T]) -> concurrent.futures.Future[T]:
    global _loop
    with _lock:
        if _loop is None or _loop.is_closed():
            _loop = asyncio.new_event_loop()
            threading.Thread(
                target=_loop.run_forever, name="bitfab-browserbase", daemon=True
            ).start()
        loop = _loop
    return asyncio.run_coroutine_threadsafe(work, loop)


class CdpError(RuntimeError):
    pass


class CdpRefusedError(CdpError):
    pass


def _nothing() -> None:
    return None


class CdpConnection:
    def __init__(
        self,
        socket: Any,
        on_event: EventHandler,
        on_closed: Callable[[], None] = _nothing,
    ) -> None:
        self._socket = socket
        self._on_event = on_event
        self._on_closed = on_closed
        self._ids = itertools.count(1)
        self._waiting: dict[int, asyncio.Future[dict[str, Any]]] = {}
        self._tasks: set[asyncio.Task[Any]] = set()
        self._reader = asyncio.create_task(self._read())
        self.closed = asyncio.Event()

    @classmethod
    async def open(
        cls,
        url: str,
        on_event: EventHandler,
        on_closed: Callable[[], None] = _nothing,
    ) -> CdpConnection:
        from websockets.asyncio.client import connect

        return cls(
            await connect(url, max_size=None, ping_interval=None), on_event, on_closed
        )

    async def _read(self) -> None:
        try:
            async for raw in self._socket:
                message = json.loads(raw)
                if "id" not in message:
                    with contextlib.suppress(Exception):
                        self._on_event(
                            message["method"],
                            message.get("params") or {},
                            message.get("sessionId"),
                        )
                    continue
                answer = self._waiting.pop(message["id"], None)
                if answer is None or answer.done():
                    continue
                if "error" in message:
                    answer.set_exception(
                        CdpRefusedError(str(message["error"].get("message", "refused")))
                    )
                else:
                    answer.set_result(message.get("result") or {})
        except Exception:
            pass
        finally:
            self.closed.set()
            for answer in self._waiting.values():
                if not answer.done():
                    answer.set_exception(CdpError("The browser connection closed."))
                    answer.exception()
            self._waiting.clear()
            self._on_closed()

    async def send(
        self,
        method: str,
        params: dict[str, Any] | None = None,
        session: str | None = None,
        timeout: float = COMMAND_TIMEOUT_SECONDS,
    ) -> dict[str, Any]:
        if self.closed.is_set():
            raise CdpError("The browser connection closed.")
        command_id = next(self._ids)
        message: dict[str, Any] = {
            "id": command_id,
            "method": method,
            "params": params or {},
        }
        if session is not None:
            message["sessionId"] = session
        answer = asyncio.get_running_loop().create_future()
        self._waiting[command_id] = answer
        try:
            await self._socket.send(json.dumps(message))
            return await asyncio.wait_for(answer, timeout)
        except asyncio.TimeoutError as err:
            raise CdpError(f"The browser did not answer {method}.") from err
        finally:
            self._waiting.pop(command_id, None)

    def spawn(self, work: Awaitable[Any]) -> asyncio.Task[Any]:
        async def quietly() -> None:
            with contextlib.suppress(Exception):
                await work

        task = asyncio.create_task(quietly())
        self._tasks.add(task)
        task.add_done_callback(self._tasks.discard)
        return task

    async def close(self) -> None:
        with contextlib.suppress(Exception):
            await self._socket.close()


@dataclass
class BrowserTarget:
    session: str
    target_id: str
    type: str
    url: str


Commands = list[tuple[str, dict[str, Any]]]
AUTO_ATTACH = "Target.setAutoAttach"


@dataclass(frozen=True)
class RequiredCommands:
    of: Callable[[BrowserTarget], Collection[str]]
    on_failure: Callable[[BrowserTarget], None]


class BrowserTargets:
    def __init__(
        self,
        prepare: Callable[[BrowserTarget], Commands],
        required: RequiredCommands | None = None,
    ) -> None:
        self._prepare = prepare
        self._required = required
        self._connection: CdpConnection | None = None
        self._attached: dict[str, BrowserTarget] = {}
        self._preparing: set[asyncio.Task[Any]] = set()

    async def start(self, connection: CdpConnection) -> None:
        self._connection = connection
        await connection.send(AUTO_ATTACH, self._auto_attach())
        await self.prepared()

    def _auto_attach(self) -> dict[str, Any]:
        return {"autoAttach": True, "waitForDebuggerOnStart": True, "flatten": True}

    async def prepared(self) -> None:
        while self._preparing:
            await asyncio.wait(set(self._preparing))

    def pages(self) -> list[BrowserTarget]:
        return [t for t in self._attached.values() if t.type == "page"]

    def get(self, session: str | None) -> BrowserTarget | None:
        return self._attached.get(session or "")

    def on_event(self, method: str, params: dict[str, Any]) -> None:
        if method == "Target.attachedToTarget":
            info = params["targetInfo"]
            target = BrowserTarget(
                session=params["sessionId"],
                target_id=info["targetId"],
                type=info["type"],
                url=info.get("url", ""),
            )
            assert self._connection is not None
            if target.url.startswith(EXTENSION_URL):
                self._connection.spawn(
                    self._connection.send(
                        "Runtime.runIfWaitingForDebugger", session=target.session
                    )
                )
                return
            self._attached[target.session] = target
            task = self._connection.spawn(self._attach(target))
            self._preparing.add(task)
            task.add_done_callback(self._preparing.discard)
        elif method == "Target.detachedFromTarget":
            self._attached.pop(params.get("sessionId", ""), None)

    async def _attach(self, target: BrowserTarget) -> None:
        assert self._connection is not None
        connection = self._connection
        sent = {
            method: asyncio.create_task(connection.send(method, params, target.session))
            for method, params in [
                *self._prepare(target),
                (AUTO_ATTACH, self._auto_attach()),
            ]
        }
        answered = asyncio.gather(*sent.values(), return_exceptions=True)
        if self._required is not None:
            answers = await asyncio.gather(
                *(sent[method] for method in self._required.of(target)),
                return_exceptions=True,
            )
            if any(isinstance(answer, BaseException) for answer in answers):
                if await self._is_still_attached(target):
                    self._required.on_failure(target)
                return
        await asyncio.gather(
            answered,
            connection.send("Runtime.runIfWaitingForDebugger", session=target.session),
            return_exceptions=True,
        )

    async def _is_still_attached(self, target: BrowserTarget) -> bool:
        assert self._connection is not None
        with contextlib.suppress(Exception):
            await self._connection.send("Target.getTargets")
        return target.session in self._attached
