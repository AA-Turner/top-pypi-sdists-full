from __future__ import annotations

import asyncio
import base64
import contextlib
import itertools
from dataclasses import dataclass, field
from typing import Any

from bitfab.browserbase_cdp import (
    BrowserTarget,
    BrowserTargets,
    CdpConnection,
    CdpError,
    Commands,
)
from bitfab.browserbase_web_data import (
    MAX_BODY_BYTES,
    MAX_LISTED_REQUESTS,
    RECORDED_TYPES,
    Exchange,
    KeepsBody,
    PageState,
    Redact,
    build_web_data,
    is_web_address,
    kept_headers,
    page_script,
    web_data_budget,
    without_fragment,
)

SETTLE_SECONDS = 1.0
QUIET_SECONDS = 0.1
CAPTURE_SECONDS = 3.0
IDLE_SECONDS = 300.0
BROWSER_BUFFER_BYTES = 100_000_000
WORLD_NAME = "bitfab"


async def read_page(
    connection: CdpConnection, target: BrowserTarget, with_html: bool
) -> PageState | None:
    return PageState.read(
        await run_beside_page(connection, target, page_script(with_html))
    )


async def run_beside_page(
    connection: CdpConnection, target: BrowserTarget, script: str
) -> Any:
    try:
        world = await connection.send(
            "Page.createIsolatedWorld",
            {"frameId": target.target_id, "worldName": WORLD_NAME},
            target.session,
            CAPTURE_SECONDS,
        )
        answer = await connection.send(
            "Runtime.evaluate",
            {
                "expression": script,
                "contextId": world["executionContextId"],
                "returnByValue": True,
            },
            target.session,
            CAPTURE_SECONDS,
        )
    except CdpError:
        return None
    return (answer.get("result") or {}).get("value")


@dataclass
class _Page:
    document_url: str = ""
    loaded_from: int = 0
    untouched: bool = True
    navigations: int = 0
    documents: dict[str, tuple[int, str]] = field(default_factory=dict)


@dataclass
class StepStart:
    target: BrowserTarget | None
    page: PageState | None
    order: int
    loaded_from: int
    document_url: str
    untouched: bool
    navigations: int
    redact: Redact | None = None


@dataclass
class StepRecord:
    web_data: dict[str, Any]
    before: PageState | None
    after: PageState | None
    problems: list[dict[str, Any]]


class BrowserRecorder:
    def __init__(
        self,
        session_id: str | None,
        redact: Redact | None,
        keeps_body: KeepsBody | None = None,
        body_key: bytes | None = None,
    ) -> None:
        self._session_id = session_id
        self._redact = redact
        self._body_key = body_key
        self._keeps_body = keeps_body
        self._connection: CdpConnection | None = None
        self._targets = BrowserTargets(self._commands)
        self._order = itertools.count(1)
        self._last_order = 0
        self._last_request = 0.0
        self._exchanges: list[Exchange] = []
        self._open: dict[tuple[str, str], Exchange] = {}
        self._pages: dict[str, _Page] = {}
        self._steps_running = 0
        self._stopped = False
        self._idle: asyncio.TimerHandle | None = None

    @property
    def connected(self) -> bool:
        return self._connection is not None and not self._connection.closed.is_set()

    async def connect(self, url: str) -> None:
        connection = await CdpConnection.open(url, self._on_event)
        if self._stopped:
            await connection.close()
            return
        self._connection = connection
        await self._targets.start(self._connection)
        for target in self._targets.pages():
            await self._read_loaded_page(target)
        self._rest()

    async def close(self) -> None:
        self._stopped = True
        if self._idle is not None:
            self._idle.cancel()
        if self._connection is not None:
            await self._connection.close()

    def _rest(self) -> None:
        if self._idle is not None:
            self._idle.cancel()
        if self._stopped:
            return
        self._idle = asyncio.get_running_loop().call_later(
            IDLE_SECONDS, self._close_when_idle
        )

    def _close_when_idle(self) -> None:
        if self._steps_running:
            self._rest()
        elif self._connection is not None:
            self._connection.spawn(self.close())

    def _commands(self, target: BrowserTarget) -> Commands:
        commands: Commands = [
            (
                "Network.enable",
                {
                    "maxTotalBufferSize": BROWSER_BUFFER_BYTES,
                    "maxResourceBufferSize": MAX_BODY_BYTES,
                },
            )
        ]
        if target.type == "page":
            self._pages[target.session] = _Page(document_url=target.url)
            commands.append(("Page.enable", {}))
        return commands

    async def _read_loaded_page(self, target: BrowserTarget) -> None:
        assert self._connection is not None
        if not is_web_address(target.url):
            return
        page = self._pages[target.session]
        page.untouched = False
        with contextlib.suppress(CdpError):
            tree = await self._connection.send(
                "Page.getResourceTree", {}, target.session
            )
            frame = tree["frameTree"]["frame"]
            for resource in tree["frameTree"].get("resources", []):
                if (
                    resource["type"] != "Stylesheet"
                    or not is_web_address(resource["url"])
                    or not self._keeps(resource["url"])
                ):
                    continue
                with contextlib.suppress(CdpError):
                    content = await self._connection.send(
                        "Page.getResourceContent",
                        {"frameId": frame["id"], "url": resource["url"]},
                        target.session,
                    )
                    self._exchanges.append(
                        Exchange(
                            order=self._next_order(),
                            method="GET",
                            url=resource["url"],
                            type=resource["type"],
                            status=200,
                            headers={"content-type": resource["mimeType"]},
                            body=_body_bytes(content, "content"),
                            finished=True,
                        )
                    )

    def _keeps(self, url: str) -> bool:
        return self._keeps_body is None or self._keeps_body(url)

    def _next_order(self) -> int:
        self._last_order = next(self._order)
        return self._last_order

    def _on_event(
        self, method: str, params: dict[str, Any], session: str | None
    ) -> None:
        if method.startswith("Target."):
            self._targets.on_event(method, params)
            if method == "Target.detachedFromTarget":
                self._forget(params.get("sessionId", ""))
        elif method == "Page.frameNavigated":
            self._on_navigated(params, session or "")
        elif method.startswith("Network."):
            self._on_network(method, params, session or "")

    def _forget(self, session: str) -> None:
        self._pages.pop(session, None)
        for key in [k for k in self._open if k[0] == session]:
            self._fail(self._open.pop(key), "The page closed.")

    def _fail(self, exchange: Exchange, reason: str) -> None:
        exchange.failure = reason
        exchange.finished = True

    def _on_network(self, method: str, params: dict[str, Any], session: str) -> None:
        key = (session, params.get("requestId", ""))
        if method == "Network.requestWillBeSent":
            self._on_request(key, params)
            return
        exchange = self._open.get(key)
        if exchange is None:
            return
        if method == "Network.responseReceived":
            response = params["response"]
            exchange.type = params.get("type", exchange.type)
            exchange.status = response["status"]
            exchange.headers = kept_headers(response.get("headers") or {})
        elif method == "Network.loadingFailed":
            del self._open[key]
            self._fail(
                exchange,
                params.get("blockedReason") or params.get("errorText") or "failed",
            )
        elif method == "Network.loadingFinished":
            del self._open[key]
            size = params.get("encodedDataLength") or 0
            if exchange.type in RECORDED_TYPES and not self._keeps(exchange.url):
                exchange.body = b""
                exchange.body_skipped = True
                exchange.finished = True
            elif exchange.type in RECORDED_TYPES and size <= MAX_BODY_BYTES:
                assert self._connection is not None
                self._connection.spawn(self._read_body(exchange, key))
            else:
                exchange.finished = True

    def _on_request(self, key: tuple[str, str], params: dict[str, Any]) -> None:
        request = params["request"]
        redirect = params.get("redirectResponse")
        earlier = self._open.pop(key, None)
        if earlier is not None and redirect is not None:
            earlier.status = redirect["status"]
            earlier.headers = kept_headers(redirect.get("headers") or {})
            earlier.body = b""
            earlier.finished = True
        if not is_web_address(request["url"]):
            return
        self._last_request = asyncio.get_running_loop().time()
        exchange = Exchange(
            order=self._next_order(),
            method=request["method"],
            url=request["url"],
            type=params.get("type", "Other"),
            request_body=request.get("postData"),
        )
        self._open[key] = exchange
        self._exchanges.append(exchange)
        page = self._pages.get(key[0])
        loader = params.get("loaderId", "")
        if (
            page is not None
            and exchange.type == "Document"
            and redirect is None
            and self._is_main_frame(key[0], params.get("frameId"))
        ):
            page.documents[loader] = (exchange.order, exchange.url)

    def _is_main_frame(self, session: str, frame_id: str | None) -> bool:
        target = self._targets.get(session)
        return target is not None and target.target_id == frame_id

    async def _read_body(self, exchange: Exchange, key: tuple[str, str]) -> None:
        assert self._connection is not None
        try:
            answer = await self._connection.send(
                "Network.getResponseBody", {"requestId": key[1]}, key[0]
            )
            exchange.body = _body_bytes(answer, "body")
        finally:
            exchange.finished = True

    def _on_navigated(self, params: dict[str, Any], session: str) -> None:
        frame = params["frame"]
        page = self._pages.get(session)
        if page is None or frame.get("parentId"):
            return
        order, url = page.documents.get(
            frame.get("loaderId", ""), (self._last_order + 1, frame.get("url", ""))
        )
        page.documents.clear()
        page.loaded_from = order
        page.document_url = url
        page.untouched = True
        page.navigations += 1
        if not self._steps_running:
            self._drop_before(min(p.loaded_from for p in self._pages.values()))

    def _drop_before(self, order: int) -> None:
        self._exchanges = [e for e in self._exchanges if e.order >= order]

    def _current_page(self, url: str | None) -> BrowserTarget | None:
        pages = self._targets.pages()
        if url:
            wanted = without_fragment(url)
            named = [
                t
                for t in pages
                if without_fragment(self._pages[t.session].document_url) == wanted
            ]
            pages = named or pages
        return pages[-1] if pages else None

    async def begin_step(
        self, page_url: str | None, redact: Redact | None = None
    ) -> StepStart:
        self._steps_running += 1
        try:
            start = await self._step_start(page_url)
            start.redact = redact if redact is not None else self._redact
            return start
        except BaseException:
            self._step_over()
            raise

    async def _step_start(self, page_url: str | None) -> StepStart:
        assert self._connection is not None
        self._rest()
        await self._targets.prepared()
        target = self._current_page(page_url)
        state = (
            await read_page(self._connection, target, with_html=True)
            if target is not None
            else None
        )
        page = (self._pages.get(target.session) if target else None) or _Page()
        if state is None and is_web_address(page.document_url):
            state = PageState(url=page.document_url)
        return StepStart(
            target=target,
            page=state,
            order=self._last_order + 1,
            loaded_from=page.loaded_from,
            document_url=page.document_url,
            untouched=page.untouched,
            navigations=page.navigations,
        )

    async def end_step(
        self, start: StepStart, changes_page: bool, settle: bool, result_bytes: int
    ) -> StepRecord:
        try:
            if settle:
                await self._settle(start.order, changes_page)
            target = start.target
            if target is None or self._targets.get(target.session) is None:
                target = self._current_page(None)
            after = (
                await read_page(self._connection, target, with_html=False)
                if settle and target is not None and self._connection is not None
                else None
            )
            return self._record(start, after, result_bytes)
        finally:
            self._finish_step(start, changes_page)

    async def abandon_step(self, start: StepStart) -> None:
        self._finish_step(start, False)

    def _finish_step(self, start: StepStart, changes_page: bool) -> None:
        page = self._pages.get(start.target.session) if start.target else None
        if page is not None and changes_page and page.navigations == start.navigations:
            page.untouched = False
        self._step_over()

    def _step_over(self) -> None:
        self._steps_running -= 1
        if not self._steps_running and self._pages:
            self._drop_before(min(p.loaded_from for p in self._pages.values()))
        self._rest()

    async def _settle(self, order: int, changes_page: bool) -> None:
        clock = asyncio.get_running_loop().time
        ended = clock()

        def still_loading() -> bool:
            return any(
                e.order >= order and not e.finished and e.type in RECORDED_TYPES
                for e in self._exchanges
            )

        def just_requested() -> bool:
            quiet_since = max(ended, self._last_request)
            return changes_page and clock() - quiet_since < QUIET_SECONDS

        while clock() - ended < SETTLE_SECONDS and (
            still_loading() or just_requested()
        ):
            await asyncio.sleep(0.02)

    def _record(
        self, start: StepStart, after: PageState | None, result_bytes: int
    ) -> StepRecord:
        during = [e for e in self._exchanges if e.order >= start.order]
        return StepRecord(
            web_data=build_web_data(
                page=start.page,
                document_url=start.document_url,
                loading=[
                    e
                    for e in self._exchanges
                    if start.loaded_from <= e.order < start.order
                ],
                during=during,
                page_untouched=start.untouched,
                session_id=self._session_id,
                redact=start.redact if start.redact is not None else self._redact,
                key=self._body_key,
                budget=web_data_budget(result_bytes),
            ),
            before=start.page,
            after=after,
            problems=[p for e in during if (p := e.problem()) is not None][
                :MAX_LISTED_REQUESTS
            ],
        )


def _body_bytes(answer: dict[str, Any], name: str) -> bytes:
    if answer.get("base64Encoded"):
        return base64.b64decode(answer[name])
    return answer[name].encode("utf-8", "surrogatepass")
