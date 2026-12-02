"""ScreenPool — the agent's browser screens (bots B2, 2026-09-03).

One owner process (``process_mode.should_own_browser_runtime``) keeps ONE
headless Chromium and up to ``screens.max_screens`` contexts over the
signed-in profile. A screen is leased to an agent (``agent_key`` +
``correlation_id``); its context is built from ``profile.state_for_agent``,
so it never holds a site the user did not assign to that agent — the
boundary is the context's contents, not a check at read time.

Every navigation goes through ``classify_url_resolved`` (the DNS-resolved
SSRF gate) plus the site policy, and every sub-request the page makes is
re-classified with the pure ``classify_url`` in a route handler and aborted
when it points at a private-side address — the page cannot use the agent's
browser to reach the LAN. A redirect that lands on a blocked host is
navigated away from and reported.

Reading is text + accessibility: readable text (``extract_readable_text``
over the rendered DOM), an ARIA snapshot, and interactive elements with
``ref_N`` handles (B3's currency). Frames for the dock are JPEGs captured
only while a viewer is connected. Take-over hands the SAME screen to the
user: the agent is blinded (reads refuse) and the user's pointer/keyboard
events are forwarded — and never recorded.

Bots B3 (2026-09-05) adds the verbs. ``act`` clicks / types / presses /
selects on a ``ref_N`` handle and refuses to type into a secret-classed
field; ``submit_preview`` reads what the form holding a ref would send
(method, action, class-masked fields — the LITERAL card the contract's
confirm tier shows) and ``submit`` sends it under a REQUEST-HOLD: for the
submit window the route handler releases only non-GET requests to the
approved action's origin and aborts every other one. Outside a window a
document-type non-GET (a classic form POST) is aborted and counted as
``held_submits`` — a click that would post a form without
``browser_submit`` cannot. Financial hosts refuse ``submit`` outright.
After every navigation and act a probe looks for the moments only the
user may handle (login, CAPTCHA, one-time code, payment, passkey); a hit
opens a HANDOFF: the screen pauses for the agent, the user drives it in
the dock, and the agent learns only that the handoff completed.

Robots.txt is not consulted here: the browser acts as the user's own
user-agent on the user's own session, on a page the user or their agent
named — the same reasoning as ``media/fetcher.py`` for user-named videos
(ADR 2026-09-03 in tasks/decisions.md). The SSRF / private-IP / scheme gate
is NOT exempt.  # robots-exempt: signed-in browsing as the user's own agent — see ADR 2026-09-03
"""

from __future__ import annotations

import asyncio
import contextlib
import hashlib
import logging
import time
import uuid
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from typing import Any

from agntspace.infra.url_safety import classify_url, classify_url_resolved
from agntspace.integrations.browser_dom import (
    DESCRIBE_ELEMENT_JS,
    ELEMENT_PROBE_JS,
    FORM_PAYLOAD_JS,
    HANDOFF_PROBE_JS,
    hold_allows,
    is_financial_host,
)
from agntspace.integrations.browser_fields import (
    classify_field,
    load_field_rules,
    mask_fields,
    render_payload,
)
from agntspace.integrations.browser_handoff import HandoffBroker, detect_marker
from agntspace.integrations.browser_profile import BrowserProfileManager, host_of
from agntspace.security.prompt_guard import sanitize_for_llm
from agntspace.text.html import extract_readable_text

log = logging.getLogger(__name__)

__all__ = ["Screen", "ScreenPool", "ScreenPoolError", "chromium_status", "invalidate_chromium_status", "load_computer_config"]

SKILL_NAME = "browser-computer"
CONFIG_FILE = "computer.yaml"

_HARD_MAX_SCREENS = 8
_HARD_MAX_TEXT = 60_000

_REFS_JS = """
(max) => {
  const sel = 'a[href],button,input,select,textarea,summary,[role=button],[role=link],[role=tab],[role=menuitem],[role=checkbox],[role=radio],[role=textbox],[role=combobox],[role=switch],[contenteditable="true"]';
  document.querySelectorAll('[data-agnt-ref]').forEach(e => e.removeAttribute('data-agnt-ref'));
  const out = [];
  let n = 0;
  for (const el of document.querySelectorAll(sel)) {
    if (out.length >= max) break;
    const r = el.getBoundingClientRect();
    if (!r.width || !r.height) continue;
    const cs = getComputedStyle(el);
    if (cs.visibility === 'hidden' || cs.display === 'none') continue;
    n += 1;
    const ref = 'ref_' + n;
    el.setAttribute('data-agnt-ref', ref);
    const name = (el.getAttribute('aria-label') || el.innerText || el.value || el.placeholder || el.title || el.alt || '').trim().replace(/\\s+/g, ' ').slice(0, 120);
    const row = { ref, role: el.getAttribute('role') || el.tagName.toLowerCase(), name, x: Math.round(r.x + r.width / 2), y: Math.round(r.y + r.height / 2) };
    if (el.href) row.href = String(el.href).slice(0, 300);
    if (el.type && el.tagName.toLowerCase() === 'input') row.type = el.type;
    out.push(row);
  }
  return out;
}
"""

_PASSWORD_FIELDS_JS = "() => document.querySelectorAll('input[type=password]').length"

# ── teach-by-watching (bots B5 half 2, 2026-09-07) ─────────────────────
# The init script installed in the RECORDING window (the user's own headed
# window — never a screen). It reports clicks, changed fields, form submits
# and Enter/Escape to the Python side through ONE exposed binding, and it
# blanks a password-typed / secret-autocomplete value BEFORE the report
# leaves the page (the same rule FORM_PAYLOAD_JS applies): the recorder
# classifies the rest with browser_fields and never stores a secret. An
# editable field's `text` is its label / aria-label / placeholder — never
# its value — so a typed value cannot ride along as the element's name.
_RECORDING_BINDING = "__agntRecord"
_RECORD_INIT_JS = (
    "(() => {\n"
    "  if (window.__agntRecordInstalled) return;\n"
    "  window.__agntRecordInstalled = true;\n"
    "  const describe = (" + DESCRIBE_ELEMENT_JS.strip() + ");\n"
    "  const secretAc = ['current-password', 'new-password', 'one-time-code', 'cc-csc'];\n"
    "  const send = (evt) => { try { window." + _RECORDING_BINDING + "(evt); } catch (e) {} };\n"
    "  const roleOf = (el) => el.getAttribute('role') || el.tagName.toLowerCase();\n"
    "  const safeText = (el) => (el.getAttribute('aria-label') || el.placeholder || el.title || '').trim().replace(/\\s+/g, ' ').slice(0, 120);\n"
    "  const sel = 'a[href],button,input,select,textarea,summary,[role=button],[role=link],[role=tab],[role=menuitem],[role=checkbox],[role=radio],[role=textbox],[role=combobox],[role=switch],[contenteditable=\"true\"]';\n"
    "  document.addEventListener('click', (e) => {\n"
    "    const t = e.target; if (!(t instanceof Element)) return;\n"
    "    const el = t.closest(sel); if (!el) return;\n"
    "    const row = describe(el); row.kind = 'click'; row.role = roleOf(el); row.checked = !!el.checked;\n"
    "    if (row.editable) row.text = safeText(el);\n"
    "    delete row.options; send(row);\n"
    "  }, true);\n"
    "  document.addEventListener('change', (e) => {\n"
    "    const el = e.target; if (!(el instanceof Element)) return;\n"
    "    const row = describe(el); row.kind = 'change'; row.role = roleOf(el); row.checked = !!el.checked;\n"
    "    const type = (el.type || '').toLowerCase();\n"
    "    const ac = (el.getAttribute('autocomplete') || '').toLowerCase();\n"
    "    const secret = type === 'password' || secretAc.includes(ac);\n"
    "    row.secret = secret;\n"
    "    if (row.editable) row.text = safeText(el);\n"
    "    if (secret) { row.value = ''; }\n"
    "    else if (el.tagName.toLowerCase() === 'select') { const o = el.selectedOptions && el.selectedOptions[0]; row.value = o ? (o.label || o.text || o.value) : String(el.value || ''); }\n"
    "    else if (type === 'file') { row.value = ''; }\n"
    "    else { row.value = String(el.value || '').slice(0, 500); }\n"
    "    delete row.options; send(row);\n"
    "  }, true);\n"
    "  document.addEventListener('submit', (e) => {\n"
    "    const form = e.target; if (!(form instanceof HTMLFormElement)) return;\n"
    "    const s = e.submitter || form.querySelector('button[type=submit], input[type=submit], button:not([type])');\n"
    "    send({ kind: 'submit', role: 'form', name: form.getAttribute('name') || form.id || '', text: s ? (s.innerText || s.value || '').trim().slice(0, 80) : '' });\n"
    "  }, true);\n"
    "  document.addEventListener('keydown', (e) => {\n"
    "    if (e.key !== 'Enter' && e.key !== 'Escape') return;\n"
    "    const el = e.target; if (!(el instanceof Element)) return;\n"
    "    send({ kind: 'key', key: e.key, in_form: !!el.form });\n"
    "  }, true);\n"
    "})();\n"
)


def _is_document_request(request: Any) -> bool:
    """A main-frame navigation request (a classic form POST) — the one
    non-GET shape that is unambiguously a submit."""
    try:
        return bool(request.is_navigation_request())
    except Exception:  # noqa: BLE001
        return str(getattr(request, "resource_type", "") or "") == "document"


class ScreenPoolError(Exception):
    def __init__(self, code: str, detail: str) -> None:
        super().__init__(detail)
        self.code = code
        self.detail = detail


def load_computer_config(skill_loader: Any) -> dict[str, Any]:
    """The ``_meta/browser-computer`` YAML, or ``{}`` (engine defaults) when
    unreadable — a missing knob file can only make the caps stricter."""
    if skill_loader is None:
        return {}
    try:
        raw = skill_loader.load_skill_config_file(SKILL_NAME, CONFIG_FILE)
        return dict(raw) if isinstance(raw, dict) else {}
    except Exception:
        log.debug("browser-computer config unavailable; using engine defaults", exc_info=True)
        return {}


_STATUS_CACHE: dict[str, Any] = {"at": 0.0, "value": None}
_STATUS_TTL_SECONDS = 20.0


def _probe_chromium() -> dict[str, Any]:
    """The blocking probe: import Playwright, start its driver, ask for the
    Chromium executable. Runs OUTSIDE any event loop — the sync driver
    refuses to start inside one (measured live 2026-09-03: the web process
    reported ``playwright_driver_failed`` for a perfectly installed runtime
    because the route called this on the loop)."""
    try:
        import playwright  # noqa: F401
        from playwright.sync_api import sync_playwright
    except Exception as exc:  # noqa: BLE001 — an import failure IS the answer
        return {"ok": False, "reason": "playwright_missing", "detail": f"{type(exc).__name__}: {exc}", "executable": None, "version": None}
    try:
        import importlib.metadata as _md

        version = _md.version("playwright")
    except Exception:  # noqa: BLE001
        version = None
    try:
        with sync_playwright() as p:
            exe = p.chromium.executable_path
    except Exception as exc:  # noqa: BLE001 — the driver itself can be broken
        return {"ok": False, "reason": "playwright_driver_failed", "detail": f"{type(exc).__name__}: {exc}", "executable": None, "version": version}
    import os

    if not exe or not os.path.exists(exe):
        return {"ok": False, "reason": "chromium_missing", "detail": f"Chromium build not installed (expected at {exe or '?'})", "executable": exe, "version": version}
    return {"ok": True, "reason": "", "detail": "", "executable": exe, "version": version}


def chromium_status(*, fresh: bool = False) -> dict[str, Any]:
    """Is the browser runtime usable here? Measured, never assumed (Rule 26):
    the Playwright package must import AND its Chromium build must exist on
    disk. Reasons are stable codes the remediation catalog keys off.

    Safe to call from a coroutine: when an event loop is running in this
    thread the probe runs on a worker thread (the sync driver cannot start
    on the loop). Cached for a few seconds — the probe spawns the node
    driver, and Settings polls this."""
    now = time.time()
    if not fresh and _STATUS_CACHE["value"] is not None and now - _STATUS_CACHE["at"] < _STATUS_TTL_SECONDS:
        return dict(_STATUS_CACHE["value"])
    in_loop = True
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        in_loop = False
    if in_loop:
        import threading

        holder: dict[str, Any] = {}

        def _run() -> None:
            holder["value"] = _probe_chromium()

        t = threading.Thread(target=_run, name="agntspace-chromium-probe", daemon=True)
        t.start()
        t.join(timeout=20)
        value = holder.get("value") or {"ok": False, "reason": "playwright_driver_failed", "detail": "probe timed out", "executable": None, "version": None}
    else:
        value = _probe_chromium()
    _STATUS_CACHE["at"], _STATUS_CACHE["value"] = now, dict(value)
    return dict(value)


def invalidate_chromium_status() -> None:
    """After an install finishes, the next status must re-probe."""
    _STATUS_CACHE["value"] = None


@dataclass
class Screen:
    id: str
    agent_key: str
    correlation_id: str = ""
    created_at: float = field(default_factory=time.time)
    last_used: float = field(default_factory=time.time)
    status: str = "idle"  # idle | working | taken_over | handoff | closed
    conversation_id: str = ""
    url: str = ""
    title: str = ""
    context: Any = None
    page: Any = None
    blocked_requests: int = 0
    last_block: str = ""
    viewers: int = 0
    # B3: form POSTs aborted outside a submit window, the active submit
    # window (None when closed), the pending handoff, the last previewed
    # submit payload (what the user approved must be what is sent).
    held_submits: int = 0
    hold: dict[str, Any] | None = None
    handoff_id: str = ""
    submit_preview: dict[str, Any] | None = None

    def touch(self) -> None:
        self.last_used = time.time()

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id, "agent_key": self.agent_key, "correlation_id": self.correlation_id,
            "status": self.status, "url": self.url, "title": self.title,
            "created_at": self.created_at, "last_used": self.last_used, "idle_seconds": round(time.time() - self.last_used),
            "blocked_requests": self.blocked_requests, "last_block": self.last_block, "viewers": self.viewers,
            "held_submits": self.held_submits, "handoff_id": self.handoff_id, "conversation_id": self.conversation_id,
        }


@dataclass
class RecordingSession:
    """A teach-by-watching recording (bots B5 half 2): a HEADED window the
    USER drives. It is deliberately NOT a Screen — it has no id an agent
    tool can act on, nothing is streamed, and the agent stays blind to it
    the way it is blind to a sign-in window. ``steps`` is what the user did,
    already classified: a secret field is a marker with no value."""

    id: str
    host: str
    agent_key: str
    name: str
    task: str = ""
    url: str = ""
    status: str = "starting"  # starting | recording | stopped | cancelled | failed
    steps: list[str] = field(default_factory=list)
    truncated: bool = False
    started_at: float = field(default_factory=time.time)
    ended_at: float | None = None
    error: str = ""
    draft_id: str = ""
    stop_event: asyncio.Event = field(default_factory=asyncio.Event, repr=False)

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id, "host": self.host, "agent_key": self.agent_key, "name": self.name, "task": self.task, "url": self.url,
            "status": self.status, "steps": list(self.steps), "step_count": len(self.steps), "truncated": self.truncated,
            "started_at": self.started_at, "ended_at": self.ended_at, "error": self.error, "draft_id": self.draft_id,
        }


class ScreenPool:
    """Owns the Playwright runtime and the leased screens. All methods run on
    the owner process's event loop. ``launcher`` is injectable so the pool
    can be driven by a fake in tests without a Chromium on the machine."""

    def __init__(
        self,
        profile: BrowserProfileManager,
        config: dict | None = None,
        *,
        launcher: Callable[[dict], Awaitable[Any]] | None = None,
        url_safety: dict | None = None,
        handoffs: HandoffBroker | None = None,
    ) -> None:
        self._profile = profile
        cfg = dict(config or {})
        screens = dict(cfg.get("screens") or {})
        frames = dict(cfg.get("frames") or {})
        read = dict(cfg.get("read") or {})
        sign_in = dict(cfg.get("sign_in") or {})
        self.max_screens = max(1, min(int(screens.get("max_screens", 4) or 4), _HARD_MAX_SCREENS))
        vp = dict(screens.get("viewport") or {})
        self.viewport = {"width": int(vp.get("width", 1280) or 1280), "height": int(vp.get("height", 800) or 800)}
        self.navigation_timeout_ms = int(float(screens.get("navigation_timeout_seconds", 30) or 30) * 1000)
        self.idle_reclaim_seconds = int(screens.get("idle_reclaim_seconds", 900) or 900)
        self.headless = bool(screens.get("headless", True))
        self.fps = max(0.2, min(float(frames.get("fps", 2) or 2), 10.0))
        self.jpeg_quality = max(1, min(int(frames.get("jpeg_quality", 55) or 55), 100))
        self.max_text_chars = max(500, min(int(read.get("max_text_chars", 12000) or 12000), _HARD_MAX_TEXT))
        self.max_refs = max(10, min(int(read.get("max_refs", 150) or 150), 1000))
        self.snapshot_max_chars = max(500, min(int(read.get("snapshot_max_chars", 8000) or 8000), _HARD_MAX_TEXT))
        self.sign_in_timeout_seconds = int(sign_in.get("timeout_seconds", 600) or 600)
        self.sign_in_poll_seconds = max(1.0, float(sign_in.get("poll_seconds", 2) or 2))
        # B5 half 2: the recording window
        recording = dict(cfg.get("recording") or {})
        self.recording_timeout_seconds = int(recording.get("timeout_seconds", 900) or 900)
        self.recording_poll_seconds = max(0.2, float(recording.get("poll_seconds", 1) or 1))
        self.recording_max_steps = max(1, min(int(recording.get("max_steps", 200) or 200), 2000))
        # B3 knobs
        actions = dict(cfg.get("actions") or {})
        submit = dict(cfg.get("submit") or {})
        self.settle_timeout_ms = int(float(actions.get("settle_timeout_seconds", 8) or 8) * 1000)
        self.max_type_chars = max(1, min(int(actions.get("max_type_chars", 2000) or 2000), 20000))
        self.hold_scope = "path" if str(submit.get("hold_scope") or "origin").lower() == "path" else "origin"
        self.submit_window_ms = int(float(submit.get("window_seconds", 15) or 15) * 1000)
        self.financial_hosts = [str(g) for g in (submit.get("financial_hosts") or []) if str(g).strip()]
        self._field_rules = load_field_rules(cfg)
        self._handoffs = handoffs
        if handoffs is not None:
            handoffs.on_change(self._on_handoff_change)
        self._launcher = launcher or self._playwright_launcher
        self._url_safety = dict(url_safety or {})
        self._browser: Any = None
        self._playwright: Any = None
        self._screens: dict[str, Screen] = {}
        self._lock = asyncio.Lock()
        self._sign_in_tasks: dict[str, asyncio.Task[None]] = {}
        self._recordings: dict[str, RecordingSession] = {}
        self._recording_tasks: dict[str, asyncio.Task[None]] = {}
        self.started_at: float | None = None

    # ── runtime ───────────────────────────────────────────────────────
    async def _playwright_launcher(self, opts: dict) -> Any:
        from playwright.async_api import async_playwright

        self._playwright = await async_playwright().start()
        return await self._playwright.chromium.launch(headless=bool(opts.get("headless", True)))

    async def _ensure_browser(self) -> Any:
        if self._browser is not None:
            return self._browser
        status = chromium_status() if self._launcher == self._playwright_launcher else {"ok": True}
        if not status.get("ok"):
            raise ScreenPoolError(status.get("reason", "chromium_missing"), status.get("detail", "browser runtime unavailable"))
        try:
            self._browser = await self._launcher({"headless": self.headless})
        except Exception as exc:  # noqa: BLE001 — the driver's own failure is the reason
            raise ScreenPoolError("browser_launch_failed", f"{type(exc).__name__}: {exc}") from exc
        self.started_at = time.time()
        return self._browser

    @property
    def running(self) -> bool:
        return self._browser is not None

    async def shutdown(self) -> None:
        """Fold every live screen's state into the profile, then close."""
        for sid in list(self._screens):
            with contextlib.suppress(Exception):
                await self.stop(sid, reason="shutdown")
        for task in list(self._sign_in_tasks.values()):
            task.cancel()
        if self._browser is not None:
            with contextlib.suppress(Exception):
                await self._browser.close()
        if self._playwright is not None:
            with contextlib.suppress(Exception):
                await self._playwright.stop()
        self._browser = None
        self._playwright = None

    # ── leases ────────────────────────────────────────────────────────
    def get(self, screen_id: str) -> Screen | None:
        return self._screens.get(screen_id)

    def list_screens(self) -> list[dict[str, Any]]:
        return [s.to_dict() for s in sorted(self._screens.values(), key=lambda s: s.created_at)]

    def active_work(self) -> int:
        """Open screens + open sign-in and recording windows — what the
        keep-awake hold counts in this process (bots B6)."""
        windows = sum(1 for t in self._sign_in_tasks.values() if not t.done())
        windows += sum(1 for r in self._recordings.values() if r.status in ("starting", "recording"))
        return len(self._screens) + windows

    async def lease(self, agent_key: str, correlation_id: str = "", screen_id: str | None = None,
                    *, conversation_id: str = "") -> Screen:
        """An existing screen (by id, same agent) or a fresh context built
        from the AGENT'S slice of the profile."""
        agent_key = (agent_key or "main").strip() or "main"
        if screen_id:
            screen = self._screens.get(screen_id)
            if screen is None or screen.status == "closed":
                raise ScreenPoolError("unknown_screen", f"No screen {screen_id!r}.")
            if screen.agent_key != agent_key:
                raise ScreenPoolError("screen_not_yours", f"Screen {screen_id} belongs to agent {screen.agent_key!r}.")
            if conversation_id and not screen.conversation_id:
                screen.conversation_id = conversation_id
            screen.touch()
            return screen
        async with self._lock:
            await self.reclaim_idle()
            if len(self._screens) >= self.max_screens:
                raise ScreenPoolError("screens_exhausted", f"All {self.max_screens} screens are in use; stop one in the dock or wait for an idle one to be reclaimed.")
            browser = await self._ensure_browser()
            state = self._profile.state_for_agent(agent_key)
            kwargs: dict[str, Any] = {"viewport": dict(self.viewport)}
            if state.get("cookies") or state.get("origins"):
                kwargs["storage_state"] = state
            try:
                context = await browser.new_context(**kwargs)
                page = await context.new_page()
            except Exception as exc:  # noqa: BLE001
                raise ScreenPoolError("context_failed", f"{type(exc).__name__}: {exc}") from exc
            screen = Screen(id=f"scr-{uuid.uuid4().hex[:8]}", agent_key=agent_key, correlation_id=correlation_id,
                            conversation_id=conversation_id, context=context, page=page)
            await self._install_request_gate(screen)
            self._screens[screen.id] = screen
            return screen

    async def stop(self, screen_id: str, *, reason: str = "stopped") -> dict[str, Any]:
        screen = self._screens.pop(screen_id, None)
        if screen is None:
            raise ScreenPoolError("unknown_screen", f"No screen {screen_id!r}.")
        if screen.handoff_id and self._handoffs is not None:
            with contextlib.suppress(Exception):
                self._handoffs.cancel(screen.handoff_id, reason=f"screen {reason}")
        captured = None
        with contextlib.suppress(Exception):
            captured = await self._capture_state(screen.context)
        if captured:
            with contextlib.suppress(Exception):
                self._profile.absorb(captured)
        with contextlib.suppress(Exception):
            await screen.context.close()
        screen.status = "closed"
        return {"id": screen.id, "reason": reason, "captured": bool(captured)}

    async def reclaim_idle(self) -> list[str]:
        now = time.time()
        gone = []
        for sid, screen in list(self._screens.items()):
            if screen.viewers == 0 and screen.status in ("idle", "working") and now - screen.last_used > self.idle_reclaim_seconds:
                with contextlib.suppress(Exception):
                    await self.stop(sid, reason="idle")
                gone.append(sid)
        return gone

    async def close_host(self, host: str) -> list[str]:
        """Stop every screen currently on ``host`` (sign-out follow-through)."""
        host = host_of(host)
        gone = []
        for sid, screen in list(self._screens.items()):
            if host and host_of(screen.url) and (host_of(screen.url) == host or host_of(screen.url).endswith("." + host)):
                with contextlib.suppress(Exception):
                    await self.stop(sid, reason="signed_out")
                gone.append(sid)
        return gone

    async def _capture_state(self, context: Any) -> dict[str, Any] | None:
        try:
            state = await context.storage_state(indexed_db=True)
        except TypeError:
            state = await context.storage_state()
        return dict(state) if isinstance(state, dict) else None

    # ── URL gate ──────────────────────────────────────────────────────
    def _classify_kwargs(self) -> dict[str, Any]:
        uc = dict(self._url_safety.get("url_classification") or {})
        out: dict[str, Any] = {}
        if uc.get("scheme_allowlist"):
            out["scheme_allowlist"] = list(uc["scheme_allowlist"])
        if uc.get("extra_blocklist"):
            out["hostname_blocklist"] = list(uc["extra_blocklist"])
        if uc.get("allowlist"):
            out["hostname_allowlist"] = list(uc["allowlist"])
        if "block_private_ips" in uc:
            out["block_private_ips"] = bool(uc["block_private_ips"])
        return out

    async def _gate_navigation(self, url: str, agent_key: str, *, for_sign_in: bool = False) -> None:
        """Refuse before any network: scheme + host + private-IP (DNS-resolved),
        then the site policy, then — for the AGENT — a sign-in in progress on
        that host (the sign-in window itself is exempt from that last check:
        it is the window the rule protects)."""
        if not url or "://" not in url:
            url = "https://" + (url or "").strip()
        kwargs = self._classify_kwargs()
        verdict = await asyncio.to_thread(classify_url_resolved, url, **kwargs)
        if not verdict.allowed:
            raise ScreenPoolError("url_unsafe", f"Refused {url!r}: {verdict.reason} — {verdict.detail or 'not a public http(s) address'}")
        host = host_of(url)
        pol = self._profile.site_policy(host)
        if pol.policy == "never":
            raise ScreenPoolError("site_policy_never", f"{host} is on your browser's never list (Settings → Computer).")
        if not for_sign_in and host in self._profile.signing_in_hosts():
            raise ScreenPoolError("sign_in_in_progress", f"You are signing in to {host} right now; the agent cannot read that site until the window closes.")

    async def _install_request_gate(self, screen: Screen) -> None:
        """Every sub-request the page makes is classified with the PURE gate
        (no DNS on the loop) and aborted when it points inside. A redirect
        of the main frame is re-checked with the resolved gate."""
        kwargs = self._classify_kwargs()

        async def _route(route: Any, request: Any) -> None:
            try:
                verdict = classify_url(request.url, **kwargs)
            except Exception:  # noqa: BLE001
                verdict = None
            if verdict is not None and not verdict.allowed:
                screen.blocked_requests += 1
                screen.last_block = f"{verdict.reason}: {request.url[:120]}"
                with contextlib.suppress(Exception):
                    await route.abort("blockedbyclient")
                return
            # B3 request-hold. While the USER drives (take-over / handoff)
            # their own submits are theirs and pass untouched. For the agent:
            # inside a submit window only the approved action's origin (or
            # path) may receive a non-GET; outside one, a document-type
            # non-GET — a form POST — is aborted and counted, because the
            # only sanctioned way to send a form is browser_submit's card.
            method = str(getattr(request, "method", "GET") or "GET").upper()
            if method not in ("GET", "HEAD", "OPTIONS") and screen.status not in ("taken_over", "handoff"):
                hold = screen.hold
                if hold is not None:
                    entry = {"method": method, "url": str(request.url)[:300]}
                    if hold_allows(hold, method, str(request.url)):
                        hold.setdefault("released", []).append(entry)
                    else:
                        hold.setdefault("unexpected", []).append(entry)
                        with contextlib.suppress(Exception):
                            await route.abort("blockedbyclient")
                        return
                elif _is_document_request(request):
                    screen.held_submits += 1
                    screen.last_block = f"submit_held: {method} {str(request.url)[:120]}"
                    with contextlib.suppress(Exception):
                        await route.abort("blockedbyclient")
                    return
            with contextlib.suppress(Exception):
                await route.continue_()

        with contextlib.suppress(Exception):
            await screen.context.route("**/*", _route)

        def _on_nav(frame: Any) -> None:
            try:
                if frame != screen.page.main_frame:
                    return
            except Exception:  # noqa: BLE001
                return
            screen.url = str(getattr(frame, "url", "") or "")
            asyncio.get_running_loop().create_task(self._check_redirect(screen))

        with contextlib.suppress(Exception):
            screen.page.on("framenavigated", _on_nav)

    async def _check_redirect(self, screen: Screen) -> None:
        url = screen.url
        if not url or url.startswith("about:"):
            return
        try:
            verdict = await asyncio.to_thread(classify_url_resolved, url, **self._classify_kwargs())
            if verdict.allowed and self._profile.site_policy(host_of(url)).policy != "never":
                return
            screen.blocked_requests += 1
            screen.last_block = f"redirect blocked: {verdict.reason or 'site_policy_never'}: {url[:120]}"
            log.warning("screen %s: redirect to %s refused (%s)", screen.id, url[:120], screen.last_block)
            with contextlib.suppress(Exception):
                await screen.page.goto("about:blank")
        except Exception:  # noqa: BLE001
            log.debug("redirect re-check failed", exc_info=True)

    # ── reading ───────────────────────────────────────────────────────
    async def navigate(self, screen: Screen, url: str) -> dict[str, Any]:
        self._agent_may_drive(screen, "drive it")
        if not url or "://" not in url:
            url = "https://" + (url or "").strip()
        await self._gate_navigation(url, screen.agent_key)
        screen.status = "working"
        screen.touch()
        try:
            resp = await screen.page.goto(url, wait_until="domcontentloaded", timeout=self.navigation_timeout_ms)
            with contextlib.suppress(Exception):
                await screen.page.wait_for_load_state("networkidle", timeout=min(self.navigation_timeout_ms, 8000))
        except Exception as exc:  # noqa: BLE001 — a navigation failure is a result the agent must see
            screen.status = "idle"
            raise ScreenPoolError("navigation_failed", f"{type(exc).__name__}: {str(exc).splitlines()[0][:200]}") from exc
        screen.url = str(screen.page.url or url)
        with contextlib.suppress(Exception):
            screen.title = str(await screen.page.title() or "")
        screen.status = "idle"
        status = None
        with contextlib.suppress(Exception):
            status = resp.status if resp is not None else None
        handoff = await self._probe_handoff(screen)
        return {"url": screen.url, "title": screen.title, "status": status, "blocked_requests": screen.blocked_requests,
                "last_block": screen.last_block, "handoff": handoff}

    async def read(self, screen: Screen, *, envelope: bool = True) -> dict[str, Any]:
        """Text + a11y snapshot + refs. Enveloped as untrusted web content."""
        self._agent_may_drive(screen, "read it")
        screen.touch()
        page = screen.page
        html = ""
        with contextlib.suppress(Exception):
            html = await page.content()
        text = ""
        with contextlib.suppress(Exception):
            text = extract_readable_text(html) if html else ""
        truncated = len(text) > self.max_text_chars
        text = text[: self.max_text_chars]
        snapshot = ""
        with contextlib.suppress(Exception):
            snapshot = await page.locator("body").aria_snapshot()
        snapshot = (snapshot or "")[: self.snapshot_max_chars]
        refs: list[dict[str, Any]] = []
        with contextlib.suppress(Exception):
            refs = list(await page.evaluate(_REFS_JS, self.max_refs) or [])
        password_fields = 0
        with contextlib.suppress(Exception):
            password_fields = int(await page.evaluate(_PASSWORD_FIELDS_JS) or 0)
        url = str(page.url or screen.url)
        screen.url = url
        with contextlib.suppress(Exception):
            screen.title = str(await page.title() or "")
        ctx = f"browser:{url}"
        out = {
            "url": url,
            "title": screen.title,
            "text": sanitize_for_llm(text, source="untrusted_web", context=ctx) if envelope else text,
            "text_truncated": truncated,
            "snapshot": sanitize_for_llm(snapshot, source="untrusted_web", context=ctx + "#a11y") if envelope and snapshot else snapshot,
            "refs": refs,
            "login_wall": password_fields > 0,
            "blocked_requests": screen.blocked_requests,
            "held_submits": screen.held_submits,
        }
        return out

    async def screenshot(self, screen: Screen, *, full_page: bool = False, kind: str = "png") -> bytes:
        self._agent_may_drive(screen, "capture it")
        screen.touch()
        if kind == "jpeg":
            return await screen.page.screenshot(type="jpeg", quality=self.jpeg_quality, full_page=full_page)
        return await screen.page.screenshot(type="png", full_page=full_page)

    async def frame(self, screen: Screen) -> bytes:
        """A dock frame — allowed during take-over and during a handoff (the
        USER is watching their own screen); only the agent is blinded then."""
        if self._handoffs is not None:
            with contextlib.suppress(Exception):
                self._handoffs.expire()
        return await screen.page.screenshot(type="jpeg", quality=self.jpeg_quality)


    # ── B3: acting, submitting, handing off ───────────────────────────
    def _agent_may_drive(self, screen: Screen, verb: str) -> None:
        """The agent's blindness rule in ONE place: a screen the user has
        taken over, or that is handed to the user, refuses every agent verb
        (navigate, read, screenshot, act, submit) with the reason the dock
        and the catalog explain."""
        if screen.status == "taken_over":
            raise ScreenPoolError("screen_taken_over", f"The user has taken this screen over; the agent cannot {verb} until they press Resume.")
        if screen.status == "handoff":
            ho = self.handoff_for(screen.id)
            what = f" ({ho.kind} on {ho.host})" if ho is not None else ""
            raise ScreenPoolError("handoff_pending", f"This screen is handed to the user{what}; the agent cannot {verb} until they press Done in the dock.")

    def handoff_for(self, screen_id: str) -> Any:
        if self._handoffs is None:
            return None
        return self._handoffs.pending_for_screen(screen_id)

    def _on_handoff_change(self, rec: Any) -> None:
        """Broker → pool: when a handoff leaves ``pending`` (Done, Cancel or
        the timeout) the screen returns to the agent. One path for all three."""
        if getattr(rec, "status", "pending") == "pending":
            return
        screen = self._screens.get(getattr(rec, "screen_id", ""))
        if screen is None or screen.handoff_id != getattr(rec, "id", ""):
            return
        screen.handoff_id = ""
        if screen.status == "handoff":
            screen.status = "idle"
        screen.touch()

    async def _probe_handoff(self, screen: Screen) -> dict[str, Any] | None:
        """After a navigation or an act: does the page ask for something only
        the user may give? A hit opens a handoff and pauses the agent."""
        broker = self._handoffs
        if broker is None or not broker.enabled or screen.status in ("handoff", "taken_over", "closed"):
            return None
        markers = broker.markers
        selectors = sorted({sel for m in markers for sel in m.selectors})
        try:
            probe = await screen.page.evaluate(HANDOFF_PROBE_JS, {"selectors": selectors, "text_chars": broker.text_probe_chars})
        except Exception:  # noqa: BLE001 — a probe that cannot run is "no marker", never a crash mid-navigation
            return None
        marker = detect_marker(markers, probe or {})
        if marker is None:
            return None
        url = str(screen.page.url or screen.url)
        rec = broker.open(
            screen_id=screen.id, agent_key=screen.agent_key, kind=marker.kind, url=url, host=host_of(url),
            conversation_id=screen.conversation_id, correlation_id=screen.correlation_id, reason=marker.label,
        )
        screen.status = "handoff"
        screen.handoff_id = rec.id
        screen.touch()
        return rec.to_dict()

    async def complete_handoff(self, screen_id: str) -> dict[str, Any]:
        """The user pressed Done: fold whatever they signed in to into the
        profile (so the session outlives this screen), stamp the site for the
        agent whose screen it was when the step was a sign-in, and give the
        screen back. The agent learns only ``completed``."""
        screen = self._screens.get(screen_id)
        if screen is None:
            raise ScreenPoolError("unknown_screen", f"No screen {screen_id!r}.")
        rec = self.handoff_for(screen_id)
        if rec is None:
            raise ScreenPoolError("no_handoff", "This screen is not handed to you right now.")
        captured = None
        with contextlib.suppress(Exception):
            captured = await self._capture_state(screen.context)
        if captured:
            with contextlib.suppress(Exception):
                self._profile.absorb(captured)
        if rec.kind in ("login", "two_factor", "webauthn"):
            with contextlib.suppress(Exception):
                self._profile.note_signed_in(host_of(str(screen.page.url or screen.url)), [screen.agent_key])
        done = self._handoffs.complete(rec.id)
        with contextlib.suppress(Exception):
            screen.url = str(screen.page.url or screen.url)
            screen.title = str(await screen.page.title() or screen.title)
        return {"handoff": done.to_dict(), "screen": screen.to_dict()}

    async def cancel_handoff(self, screen_id: str, *, reason: str = "cancelled") -> dict[str, Any]:
        screen = self._screens.get(screen_id)
        if screen is None:
            raise ScreenPoolError("unknown_screen", f"No screen {screen_id!r}.")
        rec = self.handoff_for(screen_id)
        if rec is None:
            raise ScreenPoolError("no_handoff", "This screen is not handed to you right now.")
        done = self._handoffs.cancel(rec.id, reason=reason)
        return {"handoff": done.to_dict(), "screen": screen.to_dict()}

    async def element(self, screen: Screen, ref: str) -> dict[str, Any]:
        """Facts about the element behind a ref — or ``stale_ref`` when the
        page has moved on (refs are re-numbered on every read)."""
        ref = (ref or "").strip()
        if not ref.startswith("ref_"):
            raise ScreenPoolError("bad_action", f"{ref!r} is not a ref_N handle from browser_read.")
        try:
            el = await screen.page.evaluate(ELEMENT_PROBE_JS, ref)
        except Exception as exc:  # noqa: BLE001
            raise ScreenPoolError("act_failed", f"{type(exc).__name__}: {str(exc).splitlines()[0][:160]}") from exc
        if not el:
            raise ScreenPoolError("stale_ref", f"{ref} is not on the page any more — call browser_read again and use a fresh ref.")
        return dict(el)

    async def act(self, screen: Screen, action: dict[str, Any]) -> dict[str, Any]:
        """ONE act on the screen. ``kind`` ∈ click | type | press | select |
        scroll | hover; ``ref`` names the target (press and scroll may omit
        it); ``label`` (optional) is what the CALLER believes the target
        says — checked against the element, because the confirmation card
        that approved this act named that label."""
        self._agent_may_drive(screen, "act on it")
        kind = str(action.get("kind") or "").strip().lower()
        ref = str(action.get("ref") or "").strip()
        label = str(action.get("label") or "").strip()
        if kind not in ("click", "type", "press", "select", "scroll", "hover"):
            raise ScreenPoolError("bad_action", f"Unknown act {kind!r} (click, type, press, select, scroll, hover).")
        if kind in ("click", "type", "select", "hover") and not ref:
            raise ScreenPoolError("bad_action", f"{kind} needs a ref_N target from browser_read.")
        page = screen.page
        el: dict[str, Any] = {}
        if ref:
            el = await self.element(screen, ref)
            shown = f"{el.get('text') or ''} {el.get('label') or ''} {el.get('name') or ''}".lower()
            if label and label.lower() not in shown:
                raise ScreenPoolError("ref_label_mismatch", f"{ref} reads {el.get('text') or el.get('name') or '(no text)'!r}, not {label!r} — re-read the page before acting.")
            if el.get("disabled"):
                raise ScreenPoolError("bad_action", f"{ref} is disabled.")
        text = str(action.get("text") or "")
        if kind == "type":
            if not text:
                raise ScreenPoolError("bad_action", "type needs text.")
            if len(text) > self.max_type_chars:
                raise ScreenPoolError("bad_action", f"type is capped at {self.max_type_chars} characters per act.")
            cls = classify_field(self._field_rules, name=str(el.get("name") or ""), type=str(el.get("type") or ""),
                                 autocomplete=str(el.get("autocomplete") or ""), placeholder=str(el.get("placeholder") or ""),
                                 label=str(el.get("label") or ""))
            if cls == "secret" or str(el.get("type") or "") == "password":
                raise ScreenPoolError("secret_field", f"{el.get('name') or ref} is a {cls or 'password'} field; the agent never types a secret — the user does, in a handoff.")
            if not el.get("editable"):
                raise ScreenPoolError("bad_action", f"{ref} is not an editable field.")
        key = str(action.get("key") or "").strip()
        if kind == "press" and (not key or len(key) > 40):
            raise ScreenPoolError("bad_action", "press needs a key name (Enter, Tab, Escape, ArrowDown, …).")
        held_before = screen.held_submits
        screen.status = "working"
        screen.touch()
        loc = page.locator(f'[data-agnt-ref="{ref}"]') if ref else None
        try:
            if kind == "click":
                await loc.click(timeout=self.settle_timeout_ms)
            elif kind == "hover":
                await loc.hover(timeout=self.settle_timeout_ms)
            elif kind == "type":
                if action.get("append"):
                    await loc.press_sequentially(text, timeout=self.settle_timeout_ms)
                else:
                    await loc.fill(text, timeout=self.settle_timeout_ms)
            elif kind == "select":
                value = str(action.get("value") or text or "")
                if not value:
                    raise ScreenPoolError("bad_action", "select needs a value.")
                await loc.select_option(value, timeout=self.settle_timeout_ms)
            elif kind == "press":
                await page.keyboard.press(key)
            elif kind == "scroll":
                dx, dy = float(action.get("dx", 0) or 0), float(action.get("dy", 600) or 600)
                if el:
                    await page.mouse.move(float(el.get("x", 0) or 0), float(el.get("y", 0) or 0))
                await page.mouse.wheel(dx, dy)
            with contextlib.suppress(Exception):
                await page.wait_for_load_state("networkidle", timeout=self.settle_timeout_ms)
        except ScreenPoolError:
            screen.status = "idle"
            raise
        except Exception as exc:  # noqa: BLE001 — the driver's failure is the result the agent must see
            screen.status = "idle"
            raise ScreenPoolError("act_failed", f"{type(exc).__name__}: {str(exc).splitlines()[0][:160]}") from exc
        screen.status = "idle"
        with contextlib.suppress(Exception):
            screen.url = str(page.url or screen.url)
            screen.title = str(await page.title() or screen.title)
        handoff = await self._probe_handoff(screen)
        return {
            "kind": kind, "ref": ref, "target": (el.get("text") or el.get("name") or el.get("label") or "")[:120] if el else "",
            "url": screen.url, "title": screen.title,
            "held_submits": screen.held_submits - held_before, "handoff": handoff,
        }

    async def form_payload(self, screen: Screen, ref: str) -> dict[str, Any]:
        """What the form holding ``ref`` would send. Secret values are blank
        already (the probe blanks them); nothing here is masked yet."""
        ref = (ref or "").strip()
        if not ref.startswith("ref_"):
            raise ScreenPoolError("bad_action", f"{ref!r} is not a ref_N handle from browser_read.")
        try:
            raw = await screen.page.evaluate(FORM_PAYLOAD_JS, ref)
        except Exception as exc:  # noqa: BLE001
            raise ScreenPoolError("act_failed", f"{type(exc).__name__}: {str(exc).splitlines()[0][:160]}") from exc
        if not raw:
            el = await self.element(screen, ref)  # stale_ref when gone; else it is simply not in a form
            raise ScreenPoolError("no_form", f"{ref} ({el.get('text') or el.get('name') or el.get('tag')}) is not inside a form; use browser_act to click it.")
        return dict(raw)

    @staticmethod
    def _payload_digest(raw: dict[str, Any]) -> str:
        h = hashlib.sha256()
        h.update(str(raw.get("method") or "").upper().encode())
        h.update(b"|" + str(raw.get("action") or "").encode())
        for f in raw.get("fields") or []:
            h.update(b"|" + str(f.get("name") or "").encode() + b"=" + ("" if f.get("secret") else str(f.get("value") or "")).encode())
        return h.hexdigest()[:24]

    async def submit_preview(self, screen: Screen, ref: str) -> dict[str, Any]:
        """The literal, class-masked payload the confirmation card shows. It
        is remembered on the screen so ``submit`` can refuse when the form
        changed between the ask and the approval."""
        self._agent_may_drive(screen, "submit from it")
        raw = await self.form_payload(screen, ref)
        action_url = str(raw.get("action") or screen.url)
        host = host_of(action_url)
        if is_financial_host(host, self.financial_hosts):
            raise ScreenPoolError("financial_site_blocked", f"{host} is a financial site: forms there are sent only by your own hand (the contract blocks access_financial_account). Read and act are still fine.")
        masked = mask_fields(self._field_rules, list(raw.get("fields") or []))
        text = render_payload(str(raw.get("method") or "POST"), action_url, masked, host_line=f"from {screen.url}" if screen.url and screen.url != action_url else "")
        preview = {
            "ref": ref, "digest": self._payload_digest(raw), "method": str(raw.get("method") or "POST").upper(), "url": action_url,
            "fields": masked, "text": text, "at": time.time(), "submit_text": str(raw.get("submit_text") or ""),
            "screen_id": screen.id,
        }
        screen.submit_preview = preview
        return dict(preview)

    async def submit(self, screen: Screen, ref: str) -> dict[str, Any]:
        """Send the previewed form under the request-hold. Refuses when there
        is no preview for this ref or the form no longer matches it — what the
        user approved must be what leaves."""
        self._agent_may_drive(screen, "submit from it")
        preview = screen.submit_preview
        if preview is None or preview.get("ref") != ref:
            raise ScreenPoolError("submit_not_previewed", "Preview the form first (browser_submit does this before it asks).")
        raw = await self.form_payload(screen, ref)
        if self._payload_digest(raw) != preview.get("digest"):
            screen.submit_preview = None
            raise ScreenPoolError("submit_payload_changed", "The form changed since it was approved; ask again with the current payload.")
        el = await self.element(screen, ref)
        page = screen.page
        hold: dict[str, Any] = {"method": preview["method"], "url": preview["url"], "scope": self.hold_scope, "released": [], "unexpected": [], "opened": time.time()}
        screen.hold = hold
        screen.status = "working"
        screen.touch()
        try:
            if el.get("is_submit"):
                await page.locator(f'[data-agnt-ref="{ref}"]').click(timeout=self.settle_timeout_ms)
            else:
                await page.evaluate(
                    "(ref) => { const el = document.querySelector('[data-agnt-ref=\"' + ref + '\"]'); const f = el && (el.form || el.closest('form')); "
                    "if (!f) return false; if (f.requestSubmit) f.requestSubmit(); else f.submit(); return true; }",
                    ref,
                )
            with contextlib.suppress(Exception):
                await page.wait_for_load_state("networkidle", timeout=self.submit_window_ms)
        except Exception as exc:  # noqa: BLE001
            screen.hold = None
            screen.status = "idle"
            raise ScreenPoolError("act_failed", f"{type(exc).__name__}: {str(exc).splitlines()[0][:160]}") from exc
        finally:
            screen.submit_preview = None
        screen.hold = None
        screen.status = "idle"
        with contextlib.suppress(Exception):
            screen.url = str(page.url or screen.url)
            screen.title = str(await page.title() or screen.title)
        handoff = await self._probe_handoff(screen)
        released, unexpected = list(hold["released"]), list(hold["unexpected"])
        return {
            "ref": ref, "method": preview["method"], "url": preview["url"], "released": released, "unexpected": unexpected,
            "sent": bool(released), "page_url": screen.url, "title": screen.title, "handoff": handoff,
        }

    # ── take-over ─────────────────────────────────────────────────────
    async def take_over(self, screen_id: str) -> Screen:
        screen = self._screens.get(screen_id)
        if screen is None:
            raise ScreenPoolError("unknown_screen", f"No screen {screen_id!r}.")
        screen.status = "taken_over"
        screen.touch()
        return screen

    async def resume(self, screen_id: str) -> Screen:
        screen = self._screens.get(screen_id)
        if screen is None:
            raise ScreenPoolError("unknown_screen", f"No screen {screen_id!r}.")
        if screen.status == "taken_over":
            screen.status = "idle"
        screen.touch()
        with contextlib.suppress(Exception):
            screen.url = str(screen.page.url or screen.url)
            screen.title = str(await screen.page.title() or screen.title)
        return screen

    async def dispatch_input(self, screen: Screen, event: dict[str, Any]) -> None:
        """Forward ONE user input event to a taken-over screen. The payload
        is never logged: what the user types into their own session is not
        the app's to record."""
        if screen.status not in ("taken_over", "handoff"):
            raise ScreenPoolError("not_taken_over", "Press Take over before driving the screen.")
        kind = str(event.get("kind") or "")
        page = screen.page
        screen.touch()
        try:
            if kind == "click":
                await page.mouse.click(float(event.get("x", 0)), float(event.get("y", 0)), button=str(event.get("button") or "left"))
            elif kind == "move":
                await page.mouse.move(float(event.get("x", 0)), float(event.get("y", 0)))
            elif kind == "wheel":
                await page.mouse.move(float(event.get("x", 0)), float(event.get("y", 0)))
                await page.mouse.wheel(float(event.get("dx", 0)), float(event.get("dy", 0)))
            elif kind == "key":
                await page.keyboard.press(str(event.get("key") or ""))
            elif kind == "type":
                await page.keyboard.type(str(event.get("text") or ""))
            elif kind == "navigate":
                url = str(event.get("url") or "")
                await self._gate_navigation(url, screen.agent_key)
                if "://" not in url:
                    url = "https://" + url
                await page.goto(url, wait_until="domcontentloaded", timeout=self.navigation_timeout_ms)
            elif kind == "back":
                await page.go_back(timeout=self.navigation_timeout_ms)
            elif kind == "forward":
                await page.go_forward(timeout=self.navigation_timeout_ms)
            else:
                raise ScreenPoolError("bad_input", f"Unknown input kind {kind!r}.")
        except ScreenPoolError:
            raise
        except Exception as exc:  # noqa: BLE001
            raise ScreenPoolError("input_failed", f"{type(exc).__name__}: {str(exc).splitlines()[0][:160]}") from exc
        with contextlib.suppress(Exception):
            screen.url = str(page.url or screen.url)

    # ── headed sign-in (the user's window; the agent is blinded) ──────
    async def sign_in(self, host: str, agents: list[str] | None, *, start_url: str = "") -> dict[str, Any]:
        """Open a HEADED window on the profile for the user to sign in to
        ``host``. ``start_url`` (optional) is the page the window opens on —
        a site's login page, say — and MUST be on that host; the default is
        the host's root. Returns the sign-in record; the window runs in the
        background until closed or the YAML timeout, and the captured state
        is folded into the profile when it ends."""
        host = host_of(host)
        if not host:
            raise ScreenPoolError("bad_host", "A hostname is required.")
        url = (start_url or "").strip() or f"https://{host}/"
        if "://" not in url:
            url = "https://" + url
        if host_of(url) != host and not host_of(url).endswith("." + host):
            raise ScreenPoolError("bad_host", f"The start page must be on {host}, not {host_of(url)!r}.")
        await self._gate_navigation(url, "main", for_sign_in=True)
        rec = self._profile.begin_sign_in(host, agents)
        task = asyncio.get_running_loop().create_task(self._run_sign_in(rec["id"], host, url))
        self._sign_in_tasks[rec["id"]] = task
        return rec

    async def cancel_sign_in(self, sid: str) -> dict[str, Any]:
        """Close an in-flight sign-in window without keeping anything — the
        user's way out of a window they opened by mistake (Rule 29: an
        outcome in progress carries its standard verbs)."""
        task = self._sign_in_tasks.get(sid)
        rec = self._profile.sign_in(sid)
        if rec is None:
            raise ScreenPoolError("unknown_sign_in", f"No sign-in {sid!r}.")
        if task is None or task.done():
            return {"id": sid, "status": rec.get("status", ""), "cancelled": False}
        task.cancel()
        with contextlib.suppress(asyncio.CancelledError, Exception):
            await task
        return {"id": sid, "status": (self._profile.sign_in(sid) or {}).get("status", "cancelled"), "cancelled": True}

    async def _run_sign_in(self, sid: str, host: str, start_url: str = "") -> None:
        captured: dict[str, Any] | None = None
        error = ""
        browser = None
        playwright = None
        try:
            if self._launcher == self._playwright_launcher:
                status = chromium_status()
                if not status.get("ok"):
                    raise ScreenPoolError(status.get("reason", "chromium_missing"), status.get("detail", ""))
                from playwright.async_api import async_playwright

                playwright = await async_playwright().start()
                browser = await playwright.chromium.launch(headless=False)
            else:
                browser = await self._launcher({"headless": False, "sign_in": True})
            kwargs: dict[str, Any] = {"viewport": None}
            state = self._profile.storage_state()
            if state.get("cookies") or state.get("origins"):
                kwargs["storage_state"] = state
            context = await browser.new_context(**kwargs)
            page = await context.new_page()
            self._profile.update_sign_in(sid, status="open")
            url = start_url or f"https://{host}/"
            await self._gate_navigation(url, "main", for_sign_in=True)
            with contextlib.suppress(Exception):
                await page.goto(url, wait_until="domcontentloaded", timeout=self.navigation_timeout_ms)
            deadline = time.time() + self.sign_in_timeout_seconds
            while time.time() < deadline:
                # Capture FIRST, then look for the window: the user closing it
                # between two polls must keep the last good state, not lose it.
                snap = None
                with contextlib.suppress(Exception):
                    snap = await self._capture_state(context)
                if snap:
                    captured = snap
                pages = []
                with contextlib.suppress(Exception):
                    pages = list(context.pages)
                if not pages:
                    break
                await asyncio.sleep(self.sign_in_poll_seconds)
            else:
                error = "timed out — the window stayed open past the sign-in budget"
        except asyncio.CancelledError:
            error = "cancelled"
            captured = None
        except ScreenPoolError as exc:
            error = f"{exc.code}: {exc.detail}"
        except Exception as exc:  # noqa: BLE001
            error = f"{type(exc).__name__}: {str(exc).splitlines()[0][:160]}"
        finally:
            with contextlib.suppress(Exception):
                if browser is not None:
                    await browser.close()
            with contextlib.suppress(Exception):
                if playwright is not None:
                    await playwright.stop()
            self._sign_in_tasks.pop(sid, None)
            self._profile.finish_sign_in(sid, captured, error=error if captured is None else "")

    # ── teach-by-watching (bots B5 half 2, 2026-09-07) ─────────────────
    def recording(self, rid: str) -> RecordingSession | None:
        return self._recordings.get(rid)

    def list_recordings(self) -> list[dict[str, Any]]:
        # bounded by domain — one open recording at a time; finished ones live
        # only for this process's lifetime (their draft is the durable thing)
        return [r.to_dict() for r in sorted(self._recordings.values(), key=lambda r: r.started_at)]

    async def record(self, host: str, agent_key: str, *, name: str, task: str = "", start_url: str = "") -> dict[str, Any]:
        """Open a HEADED window on ``host`` for the USER to do a task once.
        The window is not a screen: no agent tool can read, act on or see it
        (the same blindness a sign-in window has). Its init script reports
        what the user does; the recorder turns that into steps; ``stop``
        hands the steps to the routine-draft path. The window opens with the
        AGENT's slice of the profile — the routine will run as that agent, so
        the recording should see what the agent will see."""
        host = host_of(host)
        if not host:
            raise ScreenPoolError("bad_host", "A hostname is required.")
        agent_key = (agent_key or "").strip() or "main"
        name = " ".join((name or "").split())
        if not name:
            raise ScreenPoolError("bad_input", "A recording needs a name — it becomes the routine draft's name.")
        url = (start_url or "").strip() or f"https://{host}/"
        if "://" not in url:
            url = "https://" + url
        if host_of(url) != host and not host_of(url).endswith("." + host):
            raise ScreenPoolError("bad_host", f"The start page must be on {host}, not {host_of(url)!r}.")
        for other in self._recordings.values():
            if other.status in ("starting", "recording"):
                raise ScreenPoolError("recording_in_progress", f"Recording {other.id!r} ({other.name}) is still open — stop it first.")
        await self._gate_navigation(url, agent_key, for_sign_in=True)
        rec = RecordingSession(id=uuid.uuid4().hex[:12], host=host, agent_key=agent_key, name=name, task=" ".join((task or "").split()), url=url)
        self._recordings[rec.id] = rec
        task_ = asyncio.get_running_loop().create_task(self._run_recording(rec))
        self._recording_tasks[rec.id] = task_
        return rec.to_dict()

    async def stop_recording(self, rid: str) -> dict[str, Any]:
        """End the capture (the window closes) and return the session with
        its steps. Idempotent: a recording the user already ended by closing
        the window just reports itself."""
        rec = self._recordings.get(rid)
        if rec is None:
            raise ScreenPoolError("unknown_recording", f"No recording {rid!r}.")
        task_ = self._recording_tasks.get(rid)
        if rec.status in ("starting", "recording"):
            rec.stop_event.set()
            if task_ is not None and not task_.done():
                with contextlib.suppress(asyncio.TimeoutError, asyncio.CancelledError, Exception):
                    await asyncio.wait_for(asyncio.shield(task_), timeout=15)
        return rec.to_dict()

    async def cancel_recording(self, rid: str) -> dict[str, Any]:
        """Close the window and keep NOTHING — the user's way out of a
        recording started by mistake (Rule 29)."""
        rec = self._recordings.get(rid)
        if rec is None:
            raise ScreenPoolError("unknown_recording", f"No recording {rid!r}.")
        task_ = self._recording_tasks.get(rid)
        if task_ is not None and not task_.done():
            task_.cancel()
            with contextlib.suppress(asyncio.CancelledError, Exception):
                await task_
        rec.steps = []
        rec.status = "cancelled"
        rec.ended_at = rec.ended_at or time.time()
        return rec.to_dict()

    async def _run_recording(self, rec: RecordingSession) -> None:
        from agntspace.skillschool.recorder import SessionRecorder

        recorder = SessionRecorder(self._field_rules, max_steps=self.recording_max_steps)
        browser = None
        playwright = None
        error = ""

        def _on_report(_source: Any, evt: Any = None) -> None:
            if rec.status not in ("starting", "recording"):
                return
            recorder.on_event(evt if isinstance(evt, dict) else {})
            rec.steps = recorder.steps
            rec.truncated = recorder.truncated

        try:
            if self._launcher == self._playwright_launcher:
                status = chromium_status()
                if not status.get("ok"):
                    raise ScreenPoolError(status.get("reason", "chromium_missing"), status.get("detail", ""))
                from playwright.async_api import async_playwright

                playwright = await async_playwright().start()
                browser = await playwright.chromium.launch(headless=False)
            else:
                browser = await self._launcher({"headless": False, "record": True})
            kwargs: dict[str, Any] = {"viewport": None}
            state = self._profile.state_for_agent(rec.agent_key)
            if state.get("cookies") or state.get("origins"):
                kwargs["storage_state"] = state
            context = await browser.new_context(**kwargs)
            # Both BEFORE the first page: the script must be in every document
            # the user opens, and the binding must exist when it first fires.
            await context.add_init_script(_RECORD_INIT_JS)
            await context.expose_binding(_RECORDING_BINDING, _on_report)
            # The `open <start url>` step is written HERE, from the start URL the
            # caller already gated — NOT from the first framenavigated event. That
            # event fires after an awaited gate call; on a loop where the await
            # yields (Linux CI, 2026-09-07) the user's first inputs land before it,
            # and the recorder then folds the navigation into the preceding submit
            # — no open step at all. The event for the same URL de-duplicates.
            _on_report(None, {"kind": "navigate", "url": rec.url})
            page = await context.new_page()

            def _watch(p: Any) -> None:
                def _on_nav(frame: Any) -> None:
                    with contextlib.suppress(Exception):
                        if frame == p.main_frame:
                            _on_report(None, {"kind": "navigate", "url": str(getattr(frame, "url", "") or "")})
                with contextlib.suppress(Exception):
                    p.on("framenavigated", _on_nav)

            _watch(page)
            with contextlib.suppress(Exception):
                context.on("page", _watch)  # a popup the user opens is part of the task
            rec.status = "recording"
            await self._gate_navigation(rec.url, rec.agent_key, for_sign_in=True)
            with contextlib.suppress(Exception):
                await page.goto(rec.url, wait_until="domcontentloaded", timeout=self.navigation_timeout_ms)
            deadline = time.time() + self.recording_timeout_seconds
            while time.time() < deadline:
                if rec.stop_event.is_set():
                    break
                pages = []
                with contextlib.suppress(Exception):
                    pages = list(context.pages)
                if not pages:
                    break  # the user closed the window: that IS the stop
                with contextlib.suppress(asyncio.TimeoutError):
                    await asyncio.wait_for(rec.stop_event.wait(), timeout=self.recording_poll_seconds)
            else:
                error = "timed out — the window stayed open past the recording budget"
        except asyncio.CancelledError:
            error = "cancelled"
        except ScreenPoolError as exc:
            error = f"{exc.code}: {exc.detail}"
        except Exception as exc:  # noqa: BLE001
            error = f"{type(exc).__name__}: {str(exc).splitlines()[0][:160]}"
        finally:
            with contextlib.suppress(Exception):
                if browser is not None:
                    await browser.close()
            with contextlib.suppress(Exception):
                if playwright is not None:
                    await playwright.stop()
            self._recording_tasks.pop(rec.id, None)
            rec.ended_at = time.time()
            if error == "cancelled":
                rec.status, rec.steps, rec.error = "cancelled", [], ""
            else:
                rec.steps = recorder.steps
                rec.truncated = recorder.truncated
                rec.error = error
                rec.status = "failed" if (error and not rec.steps) else "stopped"

    async def replay_steps(self, screen: Screen, steps: list[str]) -> dict[str, Any]:
        """The DRY RUN of a recorded draft: replay the steps on an agent
        screen through the SAME navigate / act verbs the agent uses — same
        gates, same refusals, same audit — and STOP before anything that
        would leave the machine or needs the user: a submit (the routine's
        confirm-tier business at run time), a secret field (the user's, in a
        handoff), a step it cannot find or parse. A dry run never sends a
        form. Every step reports its own outcome (Rule 26)."""
        from agntspace.skillschool.recorder import replay_plan

        plan = replay_plan([str(s) for s in steps])
        results: list[dict[str, Any]] = []
        completed = True
        for i, step in enumerate(plan):
            row: dict[str, Any] = {"index": i, "step": str(steps[i]), "kind": step.kind, "status": "done", "detail": ""}
            try:
                if step.kind == "open":
                    await self.navigate(screen, step.url)
                elif step.kind in ("click", "type", "select"):
                    ref = await self._find_ref(screen, step.name, step.role)
                    if not ref:
                        row.update(status="stale_ref", detail=f"no {step.role or 'element'} named {step.name!r} on {screen.url}")
                        results.append(row)
                        completed = False
                        break
                    action: dict[str, Any] = {"kind": step.kind, "ref": ref}
                    if step.kind in ("type", "select"):
                        action["text"] = step.text
                    await self.act(screen, action)
                elif step.kind == "press":
                    await self.act(screen, {"kind": "press", "key": step.text})
                elif step.kind == "secret":
                    row.update(status="needs_user", detail=f"{step.name!r} is a secret field — the user types it in a handoff; the dry run stops here")
                    results.append(row)
                    completed = False
                    break
                elif step.kind == "submit":
                    row.update(status="stopped_before_submit", detail="a dry run never sends a form; the routine asks at run time")
                    results.append(row)
                    completed = False
                    break
                else:
                    row.update(status="unparseable", detail="not a step the engine can replay — edit it")
                    results.append(row)
                    completed = False
                    break
            except ScreenPoolError as exc:
                row.update(status=exc.code, detail=exc.detail)
                results.append(row)
                completed = False
                break
            results.append(row)
        return {
            "mode": "replay", "screen_id": screen.id, "url": screen.url, "completed": completed,
            "steps": results, "total": len(plan), "done": sum(1 for r in results if r["status"] == "done"),
        }

    async def _find_ref(self, screen: Screen, name: str, role: str) -> str:
        """The ref on the CURRENT page for a recorded (name, role): refs are
        re-numbered on every read, so a step is anchored by what the user
        saw, never by a number. Exact name first, then the element probe's
        label / placeholder (a field's visible name is often its <label>,
        which the refs list does not carry), then a contains match."""
        want = " ".join((name or "").split()).lower()
        want_role = (role or "").strip().lower()
        if not want:
            return ""
        refs = list((await self.read(screen, envelope=False)).get("refs") or [])

        def _norm(v: Any) -> str:
            return " ".join(str(v or "").split()).lower()

        def _role_ok(r: dict[str, Any]) -> bool:
            return not want_role or _norm(r.get("role")) == want_role

        for r in refs:
            if _norm(r.get("name")) == want and _role_ok(r):
                return str(r.get("ref") or "")
        for r in refs[:60]:
            if not _role_ok(r):
                continue
            try:
                el = await self.element(screen, str(r.get("ref") or ""))
            except ScreenPoolError:
                continue
            for key in ("label", "text", "placeholder", "name", "id"):
                if _norm(el.get(key)) == want:
                    return str(r.get("ref") or "")
        for r in refs:
            if want in _norm(r.get("name")) and _role_ok(r):
                return str(r.get("ref") or "")
        return ""
