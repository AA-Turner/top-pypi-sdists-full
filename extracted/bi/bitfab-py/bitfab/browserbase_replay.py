from __future__ import annotations

import asyncio
import base64
import contextlib
from collections.abc import Callable, Collection
from typing import Any
from urllib.parse import urlsplit

from bitfab.browserbase_cdp import (
    AUTO_ATTACH,
    EXTENSION_URL,
    BrowserTarget,
    BrowserTargets,
    CdpConnection,
    CdpError,
    CdpRefusedError,
    Commands,
    RequiredCommands,
)
from bitfab.browserbase_recorder import WORLD_NAME, read_page, run_beside_page
from bitfab.browserbase_web_data import (
    MAX_LISTED_REQUESTS,
    RECORDED_TYPES,
    RecordedResponses,
    Redact,
    body_hash,
    hashed_before_prefixes,
    hashed_with_key,
    is_web_address,
    restore_fields_script,
    same_page,
    unkeyed_body_hash,
    unpack,
    without_fragment,
)

LOAD_SECONDS = 20.0
QUIET_SECONDS = 0.5
MAX_QUIET_WAIT_SECONDS = 5.0
CHECK_EVERY_SECONDS = 5.0
CHECK_ANSWER_SECONDS = 10.0
_BLOCKS_REQUESTS = ("Fetch.enable", AUTO_ATTACH)
_BLOCKS_EVERYTHING = (*_BLOCKS_REQUESTS, "Network.emulateNetworkConditions")
_BLOCKS_A_PAGE = (
    *_BLOCKS_EVERYTHING,
    "Network.setBypassServiceWorker",
    "Page.addScriptToEvaluateOnNewDocument",
)
_REQUIRED_BY_TYPE: dict[str, Collection[str]] = {
    "page": _BLOCKS_A_PAGE,
    "iframe": _BLOCKS_A_PAGE,
    "worker": (AUTO_ATTACH,),
    "service_worker": _BLOCKS_REQUESTS,
}
_NO_SOCKETS_SCRIPT = """(() => {
  const refused = (name) => class {
    constructor() { throw new DOMException(name + " is off in a Bitfab scenario run", "NetworkError") }
  }
  for (const name of ["WebTransport", "RTCPeerConnection", "webkitRTCPeerConnection"]) {
    if (name in globalThis) globalThis[name] = refused(name)
  }
  Object.defineProperty(Navigator.prototype, "onLine", { get: () => true, configurable: true })
})()"""


def _required_commands(target: BrowserTarget) -> Collection[str]:
    return _REQUIRED_BY_TYPE.get(target.type, _BLOCKS_EVERYTHING)


def _nobody_told(_what_happened: str) -> None:
    return None


class BlockLostError(RuntimeError):
    pass


class ReplayBrowser:
    def __init__(
        self,
        web_data: dict[str, Any],
        redact: Redact | None = None,
        body_key: bytes | None = None,
        unkeyed_hash_redact: Redact | None = None,
        ignores_hashes: bool = False,
        max_listed: int = MAX_LISTED_REQUESTS,
        on_lost: Callable[[str], None] = _nobody_told,
    ) -> None:
        self.lost: str | None = None
        self._on_lost = on_lost
        self._ending = False
        self._redact = redact
        self._max_listed = max_listed
        self._body_key = body_key
        self._unkeyed = hashed_before_prefixes(web_data)
        self._keyed = hashed_with_key(web_data)
        self._unkeyed_hash_redact = unkeyed_hash_redact or redact
        self._web_data = web_data
        self._page: dict[str, Any] = web_data.get("page") or {}
        self._responses = RecordedResponses(
            web_data.get("responses") or [], ignores_hashes
        )
        self.ignores_hashes = ignores_hashes
        self._connection: CdpConnection | None = None
        self._targets = BrowserTargets(
            self._commands,
            RequiredCommands(of=_required_commands, on_failure=self._could_not_block),
        )
        self._loaded = asyncio.Event()
        self._last_request = 0.0
        self._serves_snapshot = False
        self.unrecorded: list[dict[str, Any]] = []
        self.unrecorded_count = 0
        self.started_from = "blank"
        self._reached = False
        self._worlds: list[dict[str, Any]] = []
        self._globals_before: dict[str, set[str]] = {}

    def _commands(self, target: BrowserTarget) -> Commands:
        commands: Commands = [
            ("Fetch.enable", {"patterns": [{"urlPattern": "*"}]}),
            ("Network.enable", {}),
            ("Network.setBypassServiceWorker", {"bypass": True}),
            (
                "Network.emulateNetworkConditions",
                {
                    "offline": True,
                    "latency": 0,
                    "downloadThroughput": -1,
                    "uploadThroughput": -1,
                },
            ),
        ]
        if target.type in ("page", "iframe"):
            commands += [
                ("Page.enable", {}),
                (
                    "Page.addScriptToEvaluateOnNewDocument",
                    {"source": _NO_SOCKETS_SCRIPT},
                ),
            ]
        return commands

    async def _connect(self, url: str) -> None:
        self._connection = await CdpConnection.open(
            url, self._on_event, self._on_closed
        )
        await self._targets.start(self._connection)
        self._raise_if_lost()
        self._connection.spawn(self._keep_checking(self._connection))

    def _on_closed(self) -> None:
        self._lose("closed")

    def _could_not_block(self, target: BrowserTarget) -> None:
        self._lose(f"could not block the network of a new {target.type}")

    def _lose(self, what_happened: str) -> None:
        if self._ending or self.lost is not None:
            return
        self.lost = what_happened
        self._on_lost(what_happened)

    def _raise_if_lost(self) -> None:
        if self.lost is not None:
            raise BlockLostError(f"Bitfab's browser connection {self.lost}")

    def expect_close(self) -> None:
        self._ending = True

    async def check(self) -> None:
        if self._connection is None or self._ending or self.lost is not None:
            return
        try:
            await self._connection.send(
                "Browser.getVersion", timeout=CHECK_ANSWER_SECONDS
            )
        except CdpRefusedError:
            return
        except CdpError:
            self._lose(
                "closed" if self._connection.closed.is_set() else "stopped answering"
            )
        except Exception:
            self._lose("closed")

    async def _keep_checking(self, connection: CdpConnection) -> None:
        while not connection.closed.is_set() and self.lost is None:
            await asyncio.sleep(CHECK_EVERY_SECONDS)
            await self.check()

    async def open(self, url: str) -> None:
        await self._connect(url)
        if not self._targets.pages():
            await self._connection.send("Target.createTarget", {"url": "about:blank"})
            await self._targets.prepared()
        await self._restore_page(self._targets.pages()[0])
        self._responses.step_running = True
        self.unrecorded.clear()
        self.unrecorded_count = 0
        for target in self._targets.pages():
            with contextlib.suppress(CdpError):
                self._globals_before[target.session] = await self._globals(target)
        self._reached = False
        self._raise_if_lost()

    async def mark_pages(self, marker: str) -> None:
        assert self._connection is not None
        await self._connection.send("Target.getTargets")
        await self._targets.prepared()
        await self._on_pages(
            f"Object.defineProperty(globalThis, '{marker}', "
            "{ value: true, configurable: true }) && true"
        )

    async def unmark_pages(self, marker: str) -> None:
        await self._on_pages(f"delete globalThis['{marker}']")

    async def _on_pages(self, expression: str) -> None:
        assert self._connection is not None
        for target in self._targets.pages():
            await self._connection.send(
                "Runtime.evaluate", {"expression": expression}, target.session
            )

    async def was_reached(self) -> bool:
        try:
            for target in self._targets.pages():
                if self._reached or await self._was_touched(target):
                    return True
        except CdpError:
            return True
        return self._reached

    async def _was_touched(self, target: BrowserTarget) -> bool:
        assert self._connection is not None
        before = self._globals_before.get(target.session)
        if before is None or await self._globals(target) - before:
            return True
        self._worlds.clear()
        await self._connection.send("Runtime.enable", session=target.session)
        await self._connection.send("Runtime.disable", session=target.session)
        return any(_made_by_another_client(world) for world in self._worlds)

    async def _globals(self, target: BrowserTarget) -> set[str]:
        assert self._connection is not None
        answer = await self._connection.send(
            "Runtime.evaluate",
            {
                "expression": "Object.getOwnPropertyNames(globalThis)",
                "returnByValue": True,
            },
            target.session,
        )
        return set(answer["result"].get("value") or [])

    async def close(self) -> None:
        self._ending = True
        if self._connection is not None:
            await self._connection.close()

    async def _restore_page(self, target: BrowserTarget) -> None:
        starts_from = self._web_data.get("startsFrom")
        if starts_from == "missing":
            raise RuntimeError(
                "This step's page was not recorded (it was too large, or the "
                "browser closed before Bitfab could read it), so the step cannot "
                "be run again."
            )
        if starts_from not in ("load", "snapshot"):
            return
        if starts_from == "load":
            await self._go_to(target, self._page["documentUrl"])
            if await self._on_recorded_page(target) or (
                await self._fill_in_recorded_fields(target)
                and await self._on_recorded_page(target)
            ):
                self.started_from = "load"
                return
            if not self._page.get("html"):
                raise RuntimeError(
                    f"The recorded page {self._page['url']} did not load again "
                    "from its recorded responses, so the step was not run."
                )
        self._serves_snapshot = True
        await self._go_to(target, self._page["url"])
        self._serves_snapshot = False
        self.started_from = "snapshot"

    async def _go_to(self, target: BrowserTarget, url: str) -> None:
        assert self._connection is not None
        self._loaded.clear()
        answer = await self._connection.send(
            "Page.navigate", {"url": url}, target.session, LOAD_SECONDS
        )
        if answer.get("errorText"):
            return
        try:
            await asyncio.wait_for(self._loaded.wait(), LOAD_SECONDS)
        except asyncio.TimeoutError:
            return
        await self._quiet()
        await self._connection.send(
            "Runtime.evaluate",
            {
                "expression": f"scrollTo({int(self._page.get('scrollX') or 0)}, "
                f"{int(self._page.get('scrollY') or 0)})"
            },
            target.session,
        )

    async def _quiet(self) -> None:
        clock = asyncio.get_running_loop().time
        deadline = clock() + MAX_QUIET_WAIT_SECONDS
        while clock() < deadline and clock() - self._last_request < QUIET_SECONDS:
            await asyncio.sleep(0.05)

    async def _fill_in_recorded_fields(self, target: BrowserTarget) -> bool:
        html = self._page.get("html")
        if self._connection is None or not html:
            return False
        await run_beside_page(
            self._connection,
            target,
            restore_fields_script(unpack(html).decode("utf-8")),
        )
        await self._quiet()
        return True

    async def _on_recorded_page(self, target: BrowserTarget) -> bool:
        assert self._connection is not None
        html = self._page.get("html")
        state = await read_page(self._connection, target, with_html=bool(html))
        if state is None:
            return False
        here = urlsplit(self._redacted(state.url))
        recorded = urlsplit(self._page["url"])
        if (here.netloc, here.path) != (recorded.netloc, recorded.path):
            return False
        return not html or same_page(
            unpack(html).decode("utf-8"), self._redacted(state.html)
        )

    def _request_hash(self, body: str | None) -> str | None:
        if self._unkeyed:
            return unkeyed_body_hash(body, self._unkeyed_hash_redact)
        return body_hash(body, self._redact, self._body_key if self._keyed else None)

    def _redacted(self, text: str) -> str:
        return self._redact(text) if self._redact else text

    def _on_event(
        self, method: str, params: dict[str, Any], session: str | None
    ) -> None:
        if method == "Runtime.executionContextCreated":
            self._worlds.append(params["context"])
        elif method.startswith("Target."):
            self._reached = True
            self._targets.on_event(method, params)
        elif method == "Page.loadEventFired":
            self._loaded.set()
        elif method == "Fetch.requestPaused" and self._connection is not None:
            self._reached = True
            self._last_request = asyncio.get_running_loop().time()
            self._connection.spawn(self._answer(params, session))

    async def _answer(self, params: dict[str, Any], session: str | None) -> None:
        assert self._connection is not None
        method, answer = self._answer_for(params)
        try:
            await self._connection.send(
                method, {"requestId": params["requestId"], **answer}, session
            )
        except CdpError:
            if method == "Fetch.fulfillRequest":
                await self._connection.send(
                    "Fetch.failRequest",
                    {"requestId": params["requestId"], "errorReason": "Failed"},
                    session,
                )

    def _answer_for(self, params: dict[str, Any]) -> tuple[str, dict[str, Any]]:
        request = params["request"]
        url, kind = request["url"], params.get("resourceType", "Other")
        if not is_web_address(url):
            return "Fetch.continueRequest", {}
        if (
            self._serves_snapshot
            and kind == "Document"
            and without_fragment(url) == without_fragment(self._page["url"])
        ):
            return _fulfilled(
                200,
                {
                    "content-type": "text/html; charset=utf-8",
                    "content-security-policy": "script-src 'none'",
                },
                unpack(self._page["html"]),
            )
        if request["method"] == "OPTIONS":
            return _fulfilled(204, _preflight_headers(request["headers"]), b"")
        found = self._responses.find(
            request["method"],
            self._redacted(url),
            self._request_hash(request.get("postData")),
        )
        if found is not None and not found.get("bodySkipped"):
            return _fulfilled(found["status"], found["headers"], unpack(found["body"]))
        if kind in RECORDED_TYPES or found is not None:
            self.unrecorded_count += 1
            if len(self.unrecorded) < self._max_listed:
                listed = {"method": request["method"], "url": self._redacted(url)}
                if found is not None:
                    listed["bodySkipped"] = True
                self.unrecorded.append(listed)
        return "Fetch.failRequest", {"errorReason": "BlockedByClient"}


def _made_by_another_client(world: dict[str, Any]) -> bool:
    return (
        not (world.get("auxData") or {}).get("isDefault")
        and world.get("name") != WORLD_NAME
        and not str(world.get("origin")).startswith(EXTENSION_URL)
    )


def _fulfilled(
    status: int, headers: dict[str, str], body: bytes
) -> tuple[str, dict[str, Any]]:
    return "Fetch.fulfillRequest", {
        "responseCode": status,
        "responseHeaders": [
            {"name": name, "value": line}
            for name, value in headers.items()
            for line in value.split("\n")
        ],
        "body": base64.b64encode(body).decode("ascii"),
    }


def _preflight_headers(request_headers: dict[str, str]) -> dict[str, str]:
    asked = {name.lower(): value for name, value in request_headers.items()}
    return {
        "access-control-allow-origin": asked.get("origin", "*"),
        "access-control-allow-credentials": "true",
        "access-control-allow-methods": asked.get(
            "access-control-request-method", "GET"
        ),
        "access-control-allow-headers": asked.get("access-control-request-headers", ""),
    }


class SessionReplayBrowser(ReplayBrowser):
    async def open(self, url: str) -> None:
        await self._connect(url)
        self._responses.step_running = True

    def use_redact(self, redact: Redact | None) -> None:
        self._redact = redact

    async def settle(self) -> None:
        await self._quiet()
