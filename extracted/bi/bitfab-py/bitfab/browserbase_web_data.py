from __future__ import annotations

import base64
import gzip
import hashlib
import hmac
import json
import re
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from html.parser import HTMLParser
from typing import Any
from urllib.parse import parse_qsl, urldefrag, urlsplit

from bitfab.payload_budget import MAX_SPAN_CARRIER_BYTES

MAX_WEB_DATA_SHARE = 0.7
MIN_WEB_DATA_SHARE = 0.35
MAX_RECORDED_SHARE = 0.9
MAX_BODY_BYTES = 8_000_000
MAX_PAGE_TEXT_CHARS = 20_000
MAX_LISTED_REQUESTS = 20
UNRECORDED_PASSWORD = "password-not-recorded"
KEYED_HASH_PREFIX = "hmac-sha256:"
PLAIN_HASH_PREFIX = "sha256:"
SAME_PAGE_WORD_SHARE = 0.9
RECORDED_TYPES = frozenset({"Document", "Stylesheet", "Script", "XHR", "Fetch"})
_DROPPED_HEADERS = frozenset(
    {
        "set-cookie",
        "content-length",
        "content-encoding",
        "transfer-encoding",
        "connection",
        "alt-svc",
        "report-to",
        "reporting-endpoints",
        "nel",
    }
)
_PAGE_PRIORITY = {"Document": 1, "Stylesheet": 2, "XHR": 3, "Fetch": 3, "Script": 4}
Redact = Callable[[str], str]
KeepsBody = Callable[[str], bool]

PAGE_SCRIPT = r"""(() => {
  const root = document.documentElement
  const base = {
    url: location.href,
    title: document.title,
    width: innerWidth,
    height: innerHeight,
    scrollX: Math.round(scrollX),
    scrollY: Math.round(scrollY),
    text: (document.body ? document.body.innerText : "").slice(0, __TEXT_CHARS__),
  }
  if (!root || !__WITH_HTML__) return { ...base, html: "" }
  const copy = (node, into) => {
    for (const child of node.childNodes) {
      if (child.nodeType !== 1) {
        into.appendChild(document.importNode(child, false))
        continue
      }
      const made = document.importNode(child, false)
      const tag = child.localName
      if (tag === "input") {
        const type = (child.getAttribute("type") || "").toLowerCase()
        if (type === "password") {
          if (child.value) made.setAttribute("value", "__PASSWORD__")
          else made.removeAttribute("value")
        }
        else if (type === "checkbox" || type === "radio") made.toggleAttribute("checked", child.checked)
        else if (type !== "file") made.setAttribute("value", child.value)
      }
      if (tag === "script" && /^$|module|(java|ecma)script/i.test(child.type)) {
        made.setAttribute("type", "text/not-run")
      }
      if (tag === "option") made.toggleAttribute("selected", child.selected)
      if (tag === "details" || tag === "dialog") made.toggleAttribute("open", child.open)
      into.appendChild(made)
      if (tag === "textarea") {
        made.textContent = child.value
        continue
      }
      if (tag === "style" && child.sheet) {
        try {
          made.textContent = [...child.sheet.cssRules].map((rule) => rule.cssText).join("\n")
          continue
        } catch {}
      }
      if (child.shadowRoot) {
        const template = document.createElement("template")
        template.setAttribute("shadowrootmode", "open")
        sheets(child.shadowRoot, template.content)
        copy(child.shadowRoot, template.content)
        made.appendChild(template)
      }
      copy(tag === "template" ? child.content : child, tag === "template" ? made.content : made)
    }
  }
  const sheets = (from, into) => {
    for (const sheet of from.adoptedStyleSheets || []) {
      const style = document.createElement("style")
      style.textContent = [...sheet.cssRules].map((rule) => rule.cssText).join("\n")
      into.appendChild(style)
    }
  }
  const made = document.importNode(root, false)
  copy(root, made)
  sheets(document, made.querySelector("head") || made)
  const doctype = document.doctype ? new XMLSerializer().serializeToString(document.doctype) : ""
  return { ...base, html: doctype + made.outerHTML }
})()"""


RESTORE_FIELDS_SCRIPT = r"""((html) => {
  const recorded = new DOMParser().parseFromString(html, "text/html")
  const fieldsOf = (root) => [...root.querySelectorAll("input, textarea, select")]
  const from = fieldsOf(recorded)
  const into = fieldsOf(document)
  if (from.length !== into.length) return
  const changed = (field) => {
    field.dispatchEvent(new Event("input", { bubbles: true }))
    field.dispatchEvent(new Event("change", { bubbles: true }))
  }
  into.forEach((field, index) => {
    const before = from[index]
    if (field.localName !== before.localName) return
    const type = field.type
    if (type === "file" || type === "hidden") return
    if (type === "checkbox" || type === "radio") {
      if (field.checked !== before.checked) field.click()
    } else if (field.localName === "select") {
      const chosen = [...before.options].map((option) => option.selected)
      const options = [...field.options]
      if (options.every((option, at) => option.selected === chosen[at])) return
      options.forEach((option, at) => { option.selected = chosen[at] === true })
      changed(field)
    } else if (field.value !== before.value) {
      field.value = before.value
      changed(field)
    }
  })
})"""


def restore_fields_script(html: str) -> str:
    return f"{RESTORE_FIELDS_SCRIPT}({json.dumps(html)})"


def page_script(with_html: bool) -> str:
    return (
        PAGE_SCRIPT.replace("__TEXT_CHARS__", str(MAX_PAGE_TEXT_CHARS))
        .replace("__WITH_HTML__", "true" if with_html else "false")
        .replace("__PASSWORD__", UNRECORDED_PASSWORD)
    )


def web_data_budget(result_bytes: int) -> int:
    wanted = min(
        MAX_SPAN_CARRIER_BYTES * MAX_WEB_DATA_SHARE,
        MAX_SPAN_CARRIER_BYTES * MAX_RECORDED_SHARE - result_bytes,
    )
    return int(max(MAX_SPAN_CARRIER_BYTES * MIN_WEB_DATA_SHARE, wanted))


def without_fragment(url: str) -> str:
    return urldefrag(url).url


def is_web_address(url: str) -> bool:
    return url.startswith(("http://", "https://"))


def body_key(secret: str | bytes) -> bytes:
    given = secret.encode("utf-8") if isinstance(secret, str) else secret
    return hmac.new(given, b"bitfab-browserbase-request-body", hashlib.sha256).digest()


def body_key_id(key: bytes) -> str:
    return hmac.new(key, b"key-id", hashlib.sha256).hexdigest()[:16]


def body_hash(body: str | None, redact: Redact | None, key: bytes | None) -> str | None:
    if not body:
        return None
    if redact is not None:
        body = redact(body)
    encoded = body.encode("utf-8", "surrogatepass")
    if key is None:
        return PLAIN_HASH_PREFIX + hashlib.sha256(encoded).hexdigest()
    return KEYED_HASH_PREFIX + hmac.new(key, encoded, hashlib.sha256).hexdigest()


def unkeyed_body_hash(body: str | None, redact: Redact | None) -> str | None:
    if not body:
        return None
    if redact is not None:
        body = redact(body)
    return hashlib.sha256(body.encode("utf-8", "surrogatepass")).hexdigest()


def hashed_before_prefixes(web_data: dict[str, Any]) -> bool:
    return any(
        isinstance(found, str)
        and not found.startswith((KEYED_HASH_PREFIX, PLAIN_HASH_PREFIX))
        for found in (r.get("requestHash") for r in web_data.get("responses") or [])
    )


def hashed_with_key(web_data: dict[str, Any]) -> bool:
    return any(
        isinstance(found, str) and found.startswith(KEYED_HASH_PREFIX)
        for found in (r.get("requestHash") for r in web_data.get("responses") or [])
    )


def pack(body: bytes) -> str:
    return base64.b64encode(gzip.compress(body, 6, mtime=0)).decode("ascii")


def unpack(packed: str) -> bytes:
    return gzip.decompress(base64.b64decode(packed))


@dataclass
class Exchange:
    order: int
    method: str
    url: str
    type: str
    request_body: str | None = None
    status: int | None = None
    headers: dict[str, str] = field(default_factory=dict)
    body: bytes | None = None
    failure: str | None = None
    finished: bool = False
    body_skipped: bool = False

    @property
    def replayable(self) -> bool:
        return (
            self.type in RECORDED_TYPES
            and self.status is not None
            and self.body is not None
        )

    def problem(self) -> dict[str, Any] | None:
        if self.failure is not None:
            return {"method": self.method, "url": self.url, "error": self.failure}
        if self.status is not None and self.status >= 400:
            return {"method": self.method, "url": self.url, "status": self.status}
        return None


@dataclass
class PageState:
    url: str = ""
    title: str = ""
    text: str = ""
    html: str = ""
    width: int = 0
    height: int = 0
    scroll_x: int = 0
    scroll_y: int = 0

    @classmethod
    def read(cls, value: Any) -> PageState | None:
        if not isinstance(value, dict):
            return None
        return cls(
            url=str(value.get("url") or ""),
            title=str(value.get("title") or ""),
            text=str(value.get("text") or ""),
            html=str(value.get("html") or ""),
            width=int(value.get("width") or 0),
            height=int(value.get("height") or 0),
            scroll_x=int(value.get("scrollX") or 0),
            scroll_y=int(value.get("scrollY") or 0),
        )


def kept_headers(headers: dict[str, Any]) -> dict[str, str]:
    return {
        name: str(value)
        for name, value in headers.items()
        if name.lower() not in _DROPPED_HEADERS and not name.startswith(":")
    }


def _redacted_body(body: bytes, redact: Redact | None) -> bytes:
    if redact is None:
        return body
    try:
        return redact(body.decode("utf-8")).encode("utf-8")
    except UnicodeError:
        return redact(body.decode("latin-1")).encode("latin-1", "replace")


def _recorded(
    exchange: Exchange,
    during_step: bool,
    redact: Redact | None,
    key: bytes | None,
) -> dict[str, Any]:
    recorded: dict[str, Any] = {
        "method": exchange.method,
        "url": redact(exchange.url) if redact else exchange.url,
        "type": exchange.type,
        "status": 200 if exchange.status == 304 else exchange.status,
        "headers": {
            name: redact(value) if redact else value
            for name, value in exchange.headers.items()
        },
        "body": (
            ""
            if exchange.body_skipped
            else pack(_redacted_body(exchange.body or b"", redact))
        ),
        "duringStep": during_step,
    }
    if exchange.body_skipped:
        recorded["bodySkipped"] = True
    request_hash = body_hash(exchange.request_body, redact, key)
    if request_hash is not None:
        recorded["requestHash"] = request_hash
    return recorded


def build_web_data(
    *,
    page: PageState | None,
    document_url: str,
    loading: Iterable[Exchange],
    during: Iterable[Exchange],
    page_untouched: bool,
    session_id: str | None,
    redact: Redact | None = None,
    key: bytes | None = None,
    budget: int,
) -> dict[str, Any]:
    loading = list(loading)
    has_page = page is not None and is_web_address(page.url)
    used = 0
    dropped: list[str] = []
    html = ""
    if has_page and page is not None and page.html:
        html = pack((redact(page.html) if redact else page.html).encode("utf-8"))
        if len(html) > budget:
            dropped.append(page.url)
            html = ""
        used = len(html)

    wanted = [(0, exchange, True) for exchange in during if exchange.replayable]
    if has_page:
        wanted += [
            (_PAGE_PRIORITY[exchange.type], exchange, False)
            for exchange in loading
            if exchange.replayable
        ]
    load_complete = (page_untouched or bool(html)) and any(
        e.type == "Document"
        and e.replayable
        and without_fragment(e.url) == without_fragment(document_url)
        for e in loading
    )
    if any(
        (e.type in RECORDED_TYPES and not e.replayable and e.failure is None)
        or e.body_skipped
        for e in loading
    ):
        load_complete = False

    kept: list[tuple[int, dict[str, Any]]] = []
    for _, exchange, during_step in sorted(wanted, key=lambda w: (w[0], w[1].order)):
        recorded = _recorded(exchange, during_step, redact, key)
        size = len(recorded["body"]) + len(json.dumps({**recorded, "body": ""}))
        if used + size > budget:
            dropped.append(recorded["url"])
            load_complete = load_complete and during_step
            continue
        used += size
        kept.append((exchange.order, recorded))

    starts_from = "blank"
    if has_page:
        starts_from = "load" if load_complete else "snapshot" if html else "missing"
    data: dict[str, Any] = {
        "startsFrom": starts_from,
        "responses": [
            recorded
            for _, recorded in sorted(kept, key=lambda k: k[0])
            if recorded["duringStep"]
            or starts_from == "load"
            or recorded["type"] == "Stylesheet"
        ],
    }
    if session_id is not None:
        data["sessionId"] = session_id
    if key is not None and any("requestHash" in r for r in data["responses"]):
        data["requestHashKey"] = body_key_id(key)
    if page is not None:
        data["page"] = {
            "url": redact(page.url) if redact else page.url,
            "title": redact(page.title) if redact else page.title,
            "documentUrl": redact(document_url) if redact else document_url,
            "width": page.width,
            "height": page.height,
            "scrollX": page.scroll_x,
            "scrollY": page.scroll_y,
            **({"html": html} if html else {}),
        }
    if dropped:
        data["droppedResponses"] = dropped[:MAX_LISTED_REQUESTS]
        data["droppedResponseCount"] = len(dropped)
    return data


def _within(host: str, domain: str) -> bool:
    return host == domain or host.endswith(f".{domain}")


def domain_names(domains: Iterable[str], argument: str) -> tuple[str, ...]:
    if isinstance(domains, str):
        raise TypeError(f"{argument} takes a list of domains, not one string.")
    names = []
    for domain in domains:
        name = domain.strip().lower().removeprefix("*.").strip(".")
        if not name or "/" in name:
            raise ValueError(
                f"{argument} takes domains such as 'example.com', got {domain!r}."
            )
        names.append(name)
    return tuple(names)


@dataclass(frozen=True)
class _BodyFilter:
    capture_from: frozenset[str] | None
    skip_from: frozenset[str]

    def __call__(self, url: str) -> bool:
        host = (urlsplit(url).hostname or "").lower()
        if any(_within(host, domain) for domain in self.skip_from):
            return False
        return self.capture_from is None or any(
            _within(host, domain) for domain in self.capture_from
        )


def body_filter(
    capture_from: tuple[str, ...] | None, skip_from: tuple[str, ...]
) -> KeepsBody | None:
    if capture_from is None and not skip_from:
        return None
    return _BodyFilter(
        None if capture_from is None else frozenset(capture_from),
        frozenset(skip_from),
    )


def _same_address_shape(url: str) -> tuple[str, str, tuple[str, ...]]:
    parts = urlsplit(url)
    names = sorted({name for name, _ in parse_qsl(parts.query, keep_blank_values=True)})
    return f"{parts.scheme}://{parts.netloc}", parts.path, tuple(names)


class RecordedResponses:
    def __init__(
        self, responses: list[dict[str, Any]], ignores_hashes: bool = False
    ) -> None:
        self._responses = responses
        self._ignores_hashes = ignores_hashes
        self._used: set[int] = set()
        self.step_running = False

    def find(
        self, method: str, url: str, request_hash: str | None
    ) -> dict[str, Any] | None:
        url = without_fragment(url)
        same_method = [
            (index, r)
            for index, r in enumerate(self._responses)
            if r["method"] == method
        ]
        same_url = [m for m in same_method if without_fragment(m[1]["url"]) == url]
        if same_url and self._ignores_hashes:
            return self._next(same_url)
        exact = [m for m in same_url if m[1].get("requestHash") == request_hash]
        if exact:
            return self._next(exact)
        if same_url:
            hashes = {r.get("requestHash") for _, r in same_url}
            return self._next(same_url) if len(hashes) == 1 else None
        if method not in ("GET", "HEAD"):
            return None
        shape = _same_address_shape(url)
        alike = [m for m in same_method if _same_address_shape(m[1]["url"]) == shape]
        if len({r["url"] for _, r in alike}) != 1:
            return None
        return self._next(alike)

    def _next(self, matches: list[tuple[int, dict[str, Any]]]) -> dict[str, Any]:
        ordered = sorted(
            matches,
            key=lambda m: (
                m[0] in self._used,
                bool(m[1].get("duringStep")) != self.step_running,
            ),
        )
        index, found = ordered[0]
        if index in self._used:
            index, found = matches[-1]
        self._used.add(index)
        return found


class _PageReader(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.words: set[str] = set()
        self.fields: list[tuple[Any, ...]] = []
        self._hidden = ""

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in ("script", "style", "noscript"):
            self._hidden = tag
        given = dict(attrs)
        if tag == "input" and given.get("type") != "hidden":
            self.fields.append((tag, given.get("value") or "", "checked" in given))
        elif tag == "option" and "selected" in given:
            self.fields.append((tag, given.get("value") or "", True))

    def handle_endtag(self, tag: str) -> None:
        if tag == self._hidden:
            self._hidden = ""

    def handle_data(self, data: str) -> None:
        if not self._hidden:
            self.words.update(re.findall(r"\w+", data))


def _read(html: str) -> _PageReader:
    reader = _PageReader()
    reader.feed(html)
    return reader


def same_page(recorded_html: str, loaded_html: str) -> bool:
    recorded, loaded = _read(recorded_html), _read(loaded_html)
    if recorded.fields != loaded.fields:
        return False
    every_word = recorded.words | loaded.words
    shared = recorded.words & loaded.words
    return not every_word or len(shared) >= SAME_PAGE_WORD_SHARE * len(every_word)
