"""The signed-in browser profile — where the user's sessions live and who may
use them (bots B2, 2026-09-03).

**No Chromium profile on disk.** A persistent profile directory would put
the user's live logins in a plaintext folder any process can read, with no
notion of which vault or which agent they belong to. Instead the browser
runs on Playwright's ``storage_state`` (cookies + localStorage + IndexedDB)
materialised into a fresh context every time, and that state is persisted
ONLY through ``CredentialStore`` (Rule 7) — in its own encrypted file
(``~/.agntspace/browser_sessions.json``), so a large session blob never
widens the write window of the main credential file — under a key
namespaced by ``vault_id`` so two vaults on one machine never share a login.

**Sign-in is the user's act, in a headed window the agent cannot see.** The
engine opens a real window on the current state, the user signs in (with
passkeys, their password manager, 2FA — whatever they use), and the engine
polls the window's storage state until it is closed. Nothing typed there is
observed; the window is never a screen and never streamed. What is kept is
the site's cookies and storage, merged into the profile.

**Sign-out is the user's act too.** Removing a site deletes its cookies and
origins from the state and closes any screen that had them. Nothing expires
on a timer (Rule 30): a stale session is PROPOSED for sign-out by the
``site_session_stale`` detector and leaves the user's view only by their
click.

**Sites are the boundary between agents.** The vault overlay
``agntspace/system/browser/sites.yaml`` records, per host, the policy
(allow / never), the vision policy (cloud / local / text_only) and the
AGENTS that receive that site's session. ``state_for_agent`` filters the
profile down to the hosts a given agent may use — the career coach gets
LinkedIn, the bookkeeper does not — before a context is ever created.
"""

from __future__ import annotations

import fnmatch
import logging
import os
import tempfile
import time
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

import yaml

from agntspace.integrations.browser_vision import VISION_POLICIES

log = logging.getLogger(__name__)

__all__ = [
    "SESSION_STORE_FILENAME",
    "SITE_POLICIES",
    "BrowserProfileManager",
    "SitePolicy",
    "host_of",
    "session_service_key",
]

SESSION_STORE_FILENAME = "browser_sessions.json"
SITE_POLICIES = ("allow", "confirm", "never")  # arch:deterministic — closed vocabulary; confirm = every ACT on the host asks (B3, 2026-09-05)
_VISION_POLICIES = VISION_POLICIES  # one vocabulary, declared once in browser_vision
_ALL_AGENTS = "*"


def session_service_key(vault_id: str) -> str:
    """The CredentialStore key one vault's browser sessions live under."""
    return f"browser_session:{vault_id}"


def host_of(url_or_host: str) -> str:
    """Bare lowercase hostname for a URL or a host (``.example.com`` → ``example.com``)."""
    raw = (url_or_host or "").strip()
    if "://" in raw:
        raw = urlsplit(raw).hostname or ""
    else:
        raw = raw.split("/", 1)[0].split(":", 1)[0]
    return raw.strip().lstrip(".").lower()


def _host_matches(host: str, pattern: str) -> bool:
    """``pattern`` is a host or a glob; a bare host also matches its subdomains."""
    host, pattern = host.lower(), (pattern or "").lower().lstrip(".")
    if not host or not pattern:
        return False
    if any(ch in pattern for ch in "*?["):
        return fnmatch.fnmatchcase(host, pattern)
    return host == pattern or host.endswith("." + pattern)


def _cookie_host(cookie: dict) -> str:
    return str(cookie.get("domain") or "").lstrip(".").lower()


def _origin_host(origin: dict) -> str:
    return host_of(str(origin.get("origin") or ""))


def _now_iso() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


@dataclass
class SitePolicy:
    host: str
    policy: str = "allow"
    vision: str = "cloud"
    agents: list[str] = field(default_factory=list)
    signed_in_at: str = ""
    source: str = "default"  # default | site_default | user

    def allows_agent(self, agent_key: str) -> bool:
        return _ALL_AGENTS in self.agents or (agent_key or "main") in self.agents

    def to_dict(self) -> dict[str, Any]:
        return {"host": self.host, "policy": self.policy, "vision": self.vision, "agents": list(self.agents),
                "signed_in_at": self.signed_in_at, "source": self.source}


class BrowserProfileManager:
    """Storage state + per-site policy for ONE vault. Sync, filesystem +
    encrypted-store only; the async Playwright side lives in
    ``browser_screens``."""

    def __init__(
        self,
        store: Any,
        vault_id: str,
        overlay_path: Path,
        config: dict | None = None,
        activity: Any = None,
    ) -> None:
        self._store = store
        self._key = session_service_key(vault_id)
        self._vault_id = vault_id
        self._overlay_path = Path(overlay_path)
        self._config = dict(config or {})
        self._activity = activity
        self._overlay: dict[str, dict] | None = None
        self._sign_ins: dict[str, dict[str, Any]] = {}

    # ── config ────────────────────────────────────────────────────────
    @property
    def vault_id(self) -> str:
        return self._vault_id

    def _sites_cfg(self) -> dict:
        return dict(self._config.get("sites") or {})

    def _vision_cfg(self) -> dict:
        return dict(self._config.get("vision") or {})

    def default_agents(self) -> list[str]:
        agents = self._sites_cfg().get("default_agents")
        return [str(a) for a in agents] if isinstance(agents, list) and agents else ["main"]

    def never_hosts(self) -> list[str]:
        never = self._sites_cfg().get("never")
        return [str(p) for p in never] if isinstance(never, list) else []

    # ── storage state ─────────────────────────────────────────────────
    def storage_state(self) -> dict[str, Any]:
        """The whole vault's state — ``{"cookies": [...], "origins": [...]}``."""
        record = self._store.get(self._key) if self._store is not None else None
        if not isinstance(record, dict):
            return {"cookies": [], "origins": []}
        return {
            "cookies": [dict(c) for c in record.get("cookies") or [] if isinstance(c, dict)],
            "origins": [dict(o) for o in record.get("origins") or [] if isinstance(o, dict)],
        }

    def has_sessions(self) -> bool:
        state = self.storage_state()
        return bool(state["cookies"] or state["origins"])

    def save_storage_state(self, state: dict[str, Any]) -> None:
        if self._store is None:
            return
        record = {
            "cookies": [dict(c) for c in state.get("cookies") or [] if isinstance(c, dict)],
            "origins": [dict(o) for o in state.get("origins") or [] if isinstance(o, dict)],
            "updated_at": _now_iso(),
        }
        self._store.set(self._key, record)

    @staticmethod
    def merge_storage_state(base: dict[str, Any], captured: dict[str, Any]) -> dict[str, Any]:
        """Fold a captured state into the profile: cookies keyed by
        (domain, path, name) — captured wins; origins keyed by origin —
        captured wins. Nothing in ``base`` is dropped unless the capture
        replaces it, so a sign-in on site A never forgets site B."""
        cookies: dict[tuple[str, str, str], dict] = {}
        for c in list(base.get("cookies") or []) + list(captured.get("cookies") or []):
            if not isinstance(c, dict):
                continue
            key = (_cookie_host(c), str(c.get("path") or "/"), str(c.get("name") or ""))
            cookies[key] = dict(c)
        origins: dict[str, dict] = {}
        for o in list(base.get("origins") or []) + list(captured.get("origins") or []):
            if isinstance(o, dict) and o.get("origin"):
                origins[str(o["origin"])] = dict(o)
        return {"cookies": list(cookies.values()), "origins": list(origins.values())}

    def absorb(self, captured: dict[str, Any]) -> dict[str, Any]:
        """Merge a live context's capture into the profile and persist."""
        merged = self.merge_storage_state(self.storage_state(), captured)
        self.save_storage_state(merged)
        return merged

    def state_for_agent(self, agent_key: str) -> dict[str, Any]:
        """The subset of the profile ``agent_key`` may use — only hosts whose
        policy names it (or ``*``). This is the per-agent boundary: a
        context built from this state simply never holds the other sites."""
        state = self.storage_state()
        cookies = [c for c in state["cookies"] if self.site_policy(_cookie_host(c)).allows_agent(agent_key)]
        origins = [o for o in state["origins"] if self.site_policy(_origin_host(o)).allows_agent(agent_key)]
        return {"cookies": cookies, "origins": origins}

    def sites(self) -> list[dict[str, Any]]:
        """Signed-in sites, one row per registrable host, with what the user
        needs to decide about each: since when, how many cookies, whether the
        newest cookie has expired (needs re-login), policy, vision, agents."""
        state = self.storage_state()
        by_host: dict[str, dict[str, Any]] = {}
        now = time.time()
        for c in state["cookies"]:
            host = _cookie_host(c)
            if not host:
                continue
            row = by_host.setdefault(host, {"host": host, "cookie_count": 0, "origin_count": 0, "expires_at": None, "newest_expires": 0.0})
            row["cookie_count"] += 1
            exp = c.get("expires")
            try:
                exp_f = float(exp) if exp not in (None, -1, "-1") else 0.0
            except (TypeError, ValueError):
                exp_f = 0.0
            if exp_f > row["newest_expires"]:
                row["newest_expires"] = exp_f
        for o in state["origins"]:
            host = _origin_host(o)
            if not host:
                continue
            # An origin under a subdomain (www.linkedin.com) belongs to the row of
            # the cookie host that covers it (linkedin.com) — one site, one row.
            owner = next((h for h in by_host if host == h or host.endswith("." + h)), host)
            by_host.setdefault(owner, {"host": owner, "cookie_count": 0, "origin_count": 0, "expires_at": None, "newest_expires": 0.0})["origin_count"] += 1
        rows = []
        for host, row in sorted(by_host.items()):
            pol = self.site_policy(host)
            newest = row.pop("newest_expires")
            row["expires_at"] = datetime.fromtimestamp(newest, UTC).isoformat(timespec="seconds") if newest > 0 else None
            # Session cookies (no expiry) are not "expired"; a host whose
            # every dated cookie is in the past needs a re-login.
            row["needs_relogin"] = bool(newest > 0 and newest < now)
            row.update(pol.to_dict())
            rows.append(row)
        return rows

    def sign_out(self, host: str) -> dict[str, Any]:
        """Remove one host's cookies + origins (subdomains included) and the
        overlay's signed-in stamp. Returns what was removed. Rule-13 event."""
        host = host_of(host)
        state = self.storage_state()
        keep_c = [c for c in state["cookies"] if not _host_matches(_cookie_host(c), host)]
        keep_o = [o for o in state["origins"] if not _host_matches(_origin_host(o), host)]
        removed = {"host": host, "cookies": len(state["cookies"]) - len(keep_c), "origins": len(state["origins"]) - len(keep_o)}
        self.save_storage_state({"cookies": keep_c, "origins": keep_o})
        overlay = self._load_overlay()
        entry = overlay.get(host)
        if isinstance(entry, dict) and entry.get("signed_in_at"):
            entry = dict(entry)
            entry.pop("signed_in_at", None)
            overlay[host] = entry
            self._write_overlay(overlay)
        self._emit("browser_site_signed_out", f"Signed out of {host} in the agent browser ({removed['cookies']} cookies, {removed['origins']} origins removed)", removed, "high")
        return removed

    # ── policy overlay ────────────────────────────────────────────────
    def _load_overlay(self) -> dict[str, dict]:
        if self._overlay is not None:
            return self._overlay
        data: dict[str, dict] = {}
        try:
            if self._overlay_path.is_file():
                raw = yaml.safe_load(self._overlay_path.read_text(encoding="utf-8")) or {}
                sites = raw.get("sites") if isinstance(raw, dict) else None
                if isinstance(sites, dict):
                    data = {host_of(str(h)): dict(v) for h, v in sites.items() if isinstance(v, dict)}
        except Exception:
            log.warning("browser sites overlay unreadable at %s — treating as empty", self._overlay_path, exc_info=True)
        self._overlay = data
        return data

    def _write_overlay(self, overlay: dict[str, dict]) -> None:
        self._overlay = overlay
        self._overlay_path.parent.mkdir(parents=True, exist_ok=True)
        payload = "# Browser sites — the user's per-site decisions (policy, vision, agents).\n# Written by Settings → Computer and `agntspace computer`; never shipped.\n" + yaml.safe_dump({"sites": overlay}, sort_keys=True, allow_unicode=True)
        fd, tmp = tempfile.mkstemp(prefix=".sites-", suffix=".yaml", dir=str(self._overlay_path.parent))
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as fh:
                fh.write(payload)
            os.replace(tmp, self._overlay_path)
        finally:
            if os.path.exists(tmp):
                os.unlink(tmp)

    def _site_default_vision(self, host: str) -> str | None:
        for entry in self._vision_cfg().get("site_defaults") or []:
            if not isinstance(entry, dict):
                continue
            patterns = entry.get("match") or []
            if any(_host_matches(host, str(p)) for p in (patterns if isinstance(patterns, list) else [patterns])):
                vision = str(entry.get("vision") or "").strip().lower()
                if vision in _VISION_POLICIES:
                    return vision
        return None

    def site_policy(self, host: str) -> SitePolicy:
        """Overlay (the user's decision) → YAML site defaults → global defaults."""
        host = host_of(host)
        default_vision = str(self._vision_cfg().get("default") or "cloud").strip().lower()
        if default_vision not in _VISION_POLICIES:
            default_vision = "cloud"
        default_policy = str(self._sites_cfg().get("default_policy") or "allow").strip().lower()
        if default_policy not in SITE_POLICIES:
            default_policy = "allow"
        pol = SitePolicy(host=host, policy=default_policy, vision=default_vision, agents=self.default_agents())
        if any(_host_matches(host, p) for p in self.never_hosts()):
            pol.policy, pol.source = "never", "site_default"
        site_vision = self._site_default_vision(host)
        if site_vision:
            pol.vision, pol.source = site_vision, "site_default"
        overlay = self._load_overlay()
        # Longest matching overlay entry wins (an exact host over a glob).
        match = None
        for key, entry in overlay.items():
            if _host_matches(host, key) and (match is None or len(key) > len(match[0])):
                match = (key, entry)
        if match is not None:
            entry = match[1]
            if str(entry.get("policy") or "").lower() in SITE_POLICIES:
                pol.policy = str(entry["policy"]).lower()
            if str(entry.get("vision") or "").lower() in _VISION_POLICIES:
                pol.vision = str(entry["vision"]).lower()
            if isinstance(entry.get("agents"), list):
                pol.agents = [str(a) for a in entry["agents"]]
            pol.signed_in_at = str(entry.get("signed_in_at") or "")
            pol.source = "user"
        return pol

    def set_site_policy(self, host: str, *, policy: str | None = None, vision: str | None = None,
                        agents: list[str] | None = None) -> SitePolicy:
        host = host_of(host)
        if not host:
            raise ValueError("host required")
        if policy is not None and policy not in SITE_POLICIES:
            raise ValueError(f"policy must be one of {SITE_POLICIES}")
        if vision is not None and vision not in _VISION_POLICIES:
            raise ValueError(f"vision must be one of {_VISION_POLICIES}")
        overlay = self._load_overlay()
        entry = dict(overlay.get(host) or {})
        if policy is not None:
            entry["policy"] = policy
        if vision is not None:
            entry["vision"] = vision
        if agents is not None:
            entry["agents"] = [str(a).strip() for a in agents if str(a).strip()]
        overlay[host] = entry
        self._write_overlay(overlay)
        pol = self.site_policy(host)
        self._emit("browser_site_policy_changed", f"Browser policy for {host}: {pol.policy}, vision {pol.vision}, agents {', '.join(pol.agents) or 'none'}", pol.to_dict(), "medium")
        return pol

    def note_signed_in(self, host: str, agents: list[str] | None) -> SitePolicy:
        """Record a completed sign-in: stamp + the agents the user chose."""
        host = host_of(host)
        overlay = self._load_overlay()
        entry = dict(overlay.get(host) or {})
        entry["signed_in_at"] = _now_iso()
        entry["agents"] = [str(a).strip() for a in (agents if agents is not None else self.default_agents()) if str(a).strip()]
        entry.setdefault("policy", "allow")
        overlay[host] = entry
        self._write_overlay(overlay)
        return self.site_policy(host)

    # ── sign-in bookkeeping (the headed window itself runs in browser_screens) ──
    def begin_sign_in(self, host: str, agents: list[str] | None) -> dict[str, Any]:
        host = host_of(host)
        if not host:
            raise ValueError("host required")
        sid = f"signin-{int(time.time() * 1000):x}"
        rec = {"id": sid, "host": host, "agents": list(agents or self.default_agents()), "status": "opening",
               "started_at": _now_iso(), "finished_at": "", "error": "", "cookies": 0}
        self._sign_ins[sid] = rec
        self._emit("browser_sign_in_started", f"Sign-in window opened for {host} — the agent cannot see this window", {"host": host, "agents": rec["agents"]}, "high")
        return dict(rec)

    def update_sign_in(self, sid: str, **changes: Any) -> None:
        rec = self._sign_ins.get(sid)
        if rec is not None:
            rec.update(changes)

    def finish_sign_in(self, sid: str, captured: dict[str, Any] | None, error: str = "") -> dict[str, Any]:
        rec = self._sign_ins.get(sid)
        if rec is None:
            return {}
        rec["finished_at"] = _now_iso()
        if error == "cancelled":
            rec["status"], rec["error"] = "cancelled", ""
            self._emit("browser_sign_in_cancelled", f"Sign-in window for {rec['host']} cancelled — nothing kept", {"host": rec["host"]}, "medium")
            return dict(rec)
        if error or captured is None:
            rec["status"], rec["error"] = "failed", error or "no state captured"
            self._emit("browser_sign_in_failed", f"Sign-in window for {rec['host']} closed without a captured session ({rec['error']})", {"host": rec["host"], "error": rec["error"]}, "medium")
            return dict(rec)
        merged = self.absorb(captured)
        host_cookies = [c for c in merged["cookies"] if _host_matches(_cookie_host(c), rec["host"])]
        rec["cookies"] = len(host_cookies)
        rec["status"] = "signed_in" if host_cookies else "closed_without_session"
        if host_cookies:
            self.note_signed_in(rec["host"], rec.get("agents"))
        self._emit("browser_sign_in_finished", f"Sign-in window for {rec['host']} closed — {rec['cookies']} cookies kept for agents {', '.join(rec.get('agents') or []) or 'none'}",
                   {"host": rec["host"], "cookies": rec["cookies"], "status": rec["status"]}, "high")
        return dict(rec)

    def sign_ins(self) -> list[dict[str, Any]]:
        return [dict(r) for r in self._sign_ins.values()]

    def sign_in(self, sid: str) -> dict[str, Any] | None:
        rec = self._sign_ins.get(sid)
        return dict(rec) if rec else None

    def signing_in_hosts(self) -> set[str]:
        return {r["host"] for r in self._sign_ins.values() if r.get("status") in ("opening", "open")}

    # ── events ────────────────────────────────────────────────────────
    def _emit(self, action: str, summary: str, details: dict, importance: str) -> None:
        if self._activity is None:
            return
        try:
            self._activity.log(category="security", action=action, summary=summary, details=details, importance=importance)
        except Exception:
            log.exception("browser profile: failed to record %s (Rule 13 event LOST)", action)
