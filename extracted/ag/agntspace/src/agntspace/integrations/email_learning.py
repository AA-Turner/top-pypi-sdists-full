"""Email drafts that learn from the user's edits (CLAUDE.md Rule 27).

Every draft the agent saves is recorded (``email_drafts`` in automation.db).
A heartbeat-driven matcher later reads each account's Sent folder, finds the
message the user actually sent, and stores the pair. When the user changed
the text, that is a correction (``user_override``); the ``email_style`` tool
hands those pairs to the drafter before it writes the next draft to the same
people, so one correction changes the next draft.

Strategy (cadence, windows, thresholds, folder names, reply prefixes,
quoted-reply markers, the guidance header) lives in
``_meta/email-learning/config/learning.yaml`` (Rule 12). This module only
stores, compares and matches.
"""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Iterable
from datetime import UTC, datetime, timedelta
from difflib import SequenceMatcher
from email.utils import getaddresses, parsedate_to_datetime
from typing import Any

log = logging.getLogger(__name__)

SKILL = "email-learning"
CONFIG_FILE = "learning.yaml"

# The only provenance a correction may carry: the user changed the agent's text.
USER_CORRECTION_SOURCES = frozenset({"user_override"})

OPEN = "open"
SENT_AS_IS = "sent_as_is"
SENT_EDITED = "sent_edited"
DISCARDED = "discarded"

_DDL = """
CREATE TABLE IF NOT EXISTS email_drafts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    account TEXT NOT NULL,
    to_addrs TEXT NOT NULL DEFAULT '',
    cc_addrs TEXT NOT NULL DEFAULT '',
    subject TEXT NOT NULL DEFAULT '',
    body TEXT NOT NULL DEFAULT '',
    agent_key TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'open',
    source TEXT NOT NULL DEFAULT '',
    sent_body TEXT NOT NULL DEFAULT '',
    similarity REAL,
    matched_at TEXT NOT NULL DEFAULT ''
);
CREATE INDEX IF NOT EXISTS idx_email_drafts_status ON email_drafts(status, account);
CREATE TABLE IF NOT EXISTS email_style_rules (
    rule_id TEXT PRIMARY KEY,
    kind TEXT NOT NULL,
    rule_key TEXT NOT NULL,
    text TEXT NOT NULL,
    status TEXT NOT NULL,
    decided_at TEXT NOT NULL,
    cooldown_until TEXT NOT NULL DEFAULT ''
);
"""

_FALLBACK_CONFIG: dict[str, Any] = {  # arch:deterministic — degraded-mode fallback; canonical knobs in _meta/email-learning/config/learning.yaml
    "enabled": True,
    "cadence_hours": 2,
    "match_window_days": 14,
    "max_age_days": 21,
    "clock_skew_minutes": 10,
    "sent_scan_limit": 60,
    "same_threshold": 0.97,
    "tie_margin": 0.15,
    "max_examples": 3,
    "max_examples_any_recipient": 2,
    "max_body_chars": 1500,
    "max_age_examples_days": 180,
    "sent_folder_names": [],
    "subject_prefixes": [],
    "quote_line_markers": {},
    "quote_separators": [],
    "guidance_header": "",
    "style_rules": {},
}

RULE_ACTIVE = "active"
RULE_REJECTED = "rejected"


def load_config(skill_loader: Any) -> dict[str, Any]:
    cfg: dict[str, Any] = {}
    if skill_loader is not None and hasattr(skill_loader, "load_skill_config_file"):
        try:
            loaded = skill_loader.load_skill_config_file(SKILL, CONFIG_FILE)
            cfg = loaded if isinstance(loaded, dict) else {}
        except Exception:  # noqa: BLE001 — a missing file degrades to the fallback, logged
            log.warning("email-learning: %s could not be read; using fallback config", CONFIG_FILE, exc_info=True)
    return {**_FALLBACK_CONFIG, **{k: v for k, v in cfg.items() if v is not None}}


# ── pure helpers ────────────────────────────────────────────────────────────


def addresses(*fields: str) -> list[str]:
    """Lower-case e-mail addresses from header-style fields, in order, unique."""
    out: list[str] = []
    for _name, addr in getaddresses([f for f in fields if f]):
        a = (addr or "").strip().lower()
        if "@" in a and a not in out:
            out.append(a)
    return out


def normalize_subject(subject: str, prefixes: Iterable[str]) -> str:
    """The subject without reply/forward prefixes ("Re: Sv: x" → "x"), folded."""
    words = {p.strip().lower() for p in prefixes if p and p.strip()}
    s = " ".join((subject or "").split())
    changed = True
    while changed and s:
        changed = False
        head, sep, rest = s.partition(":")
        if sep and head.strip().lower() in words:
            s = rest.strip()
            changed = True
    return s.casefold()


def _is_attribution(folded: str, markers: list[str]) -> bool:
    """ "On Fri, 20 Nov 2026, Anna <a@x> wrote:" and "Den fre ... skrev Anna:":
    ends with ":", names the verb, and carries a date or an address. The last
    test keeps the user's own "here is what I wrote:" from cutting their text."""
    return (
        folded.endswith(":")
        and any(m in folded for m in markers)
        and ("@" in folded or any(ch.isdigit() for ch in folded))
    )


def strip_quoted(body: str, line_markers: dict | Iterable[str], separators: Iterable[str]) -> str:
    """The part of a sent message the user wrote: everything above the quoted
    earlier message. Lines starting with ">" are quote; so is everything from
    an attribution line or a separator line on."""
    markers: list[str] = []
    if isinstance(line_markers, dict):
        for words in line_markers.values():
            markers.extend(w for w in (words or []) if isinstance(w, str))
    else:
        markers.extend(line_markers)
    markers = [m.strip().casefold() for m in markers if m and m.strip()]
    seps = [s.strip().casefold() for s in separators if s and s.strip()]
    kept: list[str] = []
    for line in (body or "").replace("\r\n", "\n").split("\n"):
        folded = line.strip().casefold()
        if folded and (_is_attribution(folded, markers) or any(folded.startswith(s) for s in seps)):
            break
        if line.lstrip().startswith(">"):
            continue
        kept.append(line)
    return "\n".join(kept).strip()


def _squash(text: str) -> str:
    return " ".join((text or "").split())


def similarity(a: str, b: str) -> float:
    """0..1, whitespace-insensitive. Deterministic (difflib)."""
    x, y = _squash(a), _squash(b)
    if x == y:
        return 1.0
    if not x or not y:
        return 0.0
    return SequenceMatcher(None, x, y, autojunk=False).ratio()


def parse_mail_date(value: str) -> datetime | None:
    """An RFC 2822 date (IMAP) or an ISO 8601 date (Graph), as aware UTC."""
    v = (value or "").strip()
    if not v:
        return None
    dt: datetime | None
    try:
        dt = datetime.fromisoformat(v.replace("Z", "+00:00"))
    except ValueError:
        try:
            dt = parsedate_to_datetime(v)
        except (TypeError, ValueError):
            return None
    if dt is None:
        return None
    return dt if dt.tzinfo else dt.replace(tzinfo=UTC)


# ── store ───────────────────────────────────────────────────────────────────


class EmailLearning:
    """The draft log and the read-back. ``db`` is the automation.db connection."""

    def __init__(self, db: Any, *, config: dict | None = None) -> None:
        self._db = db
        self.config = {**_FALLBACK_CONFIG, **(config or {})}
        self._ready = False

    @property
    def enabled(self) -> bool:
        return bool(self.config.get("enabled", True))

    async def ensure_schema(self) -> None:
        if self._ready or self._db is None:
            return
        await self._db.executescript(_DDL)
        await self._db.commit()
        self._ready = True

    async def record_draft(
        self, *, account: str, to: str, cc: str = "", subject: str, body: str, agent_key: str = "",
        now: datetime | None = None,
    ) -> int:
        """Store one draft the agent saved. Returns its id (0 when disabled)."""
        if self._db is None or not self.enabled:
            return 0
        await self.ensure_schema()
        cursor = await self._db.execute(
            "INSERT INTO email_drafts (account, to_addrs, cc_addrs, subject, body, agent_key, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (
                account or "",
                ",".join(addresses(to)),
                ",".join(addresses(cc)),
                subject or "",
                body or "",
                agent_key or "",
                (now or datetime.now(UTC)).isoformat(),
            ),
        )
        await self._db.commit()
        return int(cursor.lastrowid or 0)

    async def open_drafts(self) -> list[dict[str, Any]]:
        if self._db is None:
            return []
        await self.ensure_schema()
        cursor = await self._db.execute(
            "SELECT id, account, to_addrs, cc_addrs, subject, body, created_at FROM email_drafts "
            "WHERE status = ? ORDER BY id",
            (OPEN,),
        )
        return [
            {"id": r[0], "account": r[1], "to": r[2], "cc": r[3], "subject": r[4], "body": r[5], "created_at": r[6]}
            for r in await cursor.fetchall()
        ]

    async def resolve(
        self, draft_id: int, *, status: str, sent_body: str = "", score: float | None = None,
        now: datetime | None = None,
    ) -> None:
        """Close an open draft. A changed body is a correction: ``source=user_override``."""
        if self._db is None:
            return
        await self.ensure_schema()
        source = "user_override" if status == SENT_EDITED else ""
        await self._db.execute(
            "UPDATE email_drafts SET status = ?, source = ?, sent_body = ?, similarity = ?, matched_at = ? "
            "WHERE id = ? AND status = ?",
            (status, source, sent_body or "", score, (now or datetime.now(UTC)).isoformat(), draft_id, OPEN),
        )
        await self._db.commit()

    async def guidance(self, recipients: str, *, now: datetime | None = None) -> dict[str, Any]:
        """What the drafter reads before writing to ``recipients``: the user's
        own edits of earlier drafts to them, else the latest edits to anyone."""
        empty = {"rules": [], "rules_header": "", "examples": [], "scope": "none", "sent_as_is": 0, "header": ""}
        if self._db is None or not self.enabled:
            return empty
        await self.ensure_schema()
        rules = await self.active_rules()
        rules_header = str((self.config.get("style_rules") or {}).get("rules_header") or "") if rules else ""
        cap = int(self.config["max_body_chars"])
        since = ((now or datetime.now(UTC)) - timedelta(days=int(self.config["max_age_examples_days"]))).isoformat()
        placeholders = ",".join("?" for _ in USER_CORRECTION_SOURCES)
        cursor = await self._db.execute(
            "SELECT to_addrs, subject, body, sent_body, matched_at FROM email_drafts "
            f"WHERE status = ? AND source IN ({placeholders}) AND matched_at >= ? ORDER BY id DESC LIMIT 200",
            (SENT_EDITED, *sorted(USER_CORRECTION_SOURCES), since),
        )
        rows = await cursor.fetchall()
        wanted = set(addresses(recipients))

        def _shape(r: Any, scope: str) -> dict[str, Any]:
            return {"to": r[0], "subject": r[1], "your_draft": r[2][:cap], "user_sent": r[3][:cap], "scope": scope}

        own = [r for r in rows if wanted & set(filter(None, r[0].split(",")))]
        if own:
            examples, scope = [_shape(r, "these recipients") for r in own[: int(self.config["max_examples"])]], "recipient"
        else:
            n = int(self.config["max_examples_any_recipient"])
            examples, scope = [_shape(r, "another recipient") for r in rows[:n]], ("any" if rows else "none")

        as_is = 0
        if wanted:
            c2 = await self._db.execute("SELECT to_addrs FROM email_drafts WHERE status = ?", (SENT_AS_IS,))
            as_is = sum(1 for (t,) in await c2.fetchall() if wanted & set(filter(None, t.split(","))))
        return {
            "rules": rules,
            "rules_header": rules_header,
            "examples": examples,
            "scope": scope,
            "sent_as_is": as_is,
            "header": str(self.config.get("guidance_header") or "") if examples else "",
        }

    # ── style rules (A4) ──

    async def edited_pairs(self, *, since: datetime) -> list[dict[str, Any]]:
        """The user's corrections since ``since``: the agent's draft and what was
        sent. Only ``user_override`` rows — never the agent's own text (Rule 27d)."""
        if self._db is None:
            return []
        await self.ensure_schema()
        placeholders = ",".join("?" for _ in USER_CORRECTION_SOURCES)
        cursor = await self._db.execute(
            "SELECT id, body, sent_body, matched_at FROM email_drafts "
            f"WHERE status = ? AND source IN ({placeholders}) AND matched_at >= ? ORDER BY id DESC",
            (SENT_EDITED, *sorted(USER_CORRECTION_SOURCES), since.isoformat()),
        )
        return [{"id": r[0], "body": r[1], "sent_body": r[2], "matched_at": r[3]} for r in await cursor.fetchall()]

    async def decide_rule(
        self, *, rule_id: str, kind: str, key: str, text: str, approved: bool, cooldown_days: int = 0,
        now: datetime | None = None,
    ) -> None:
        """Record the user's decision on a proposed rule: active, or rejected
        until ``cooldown_days`` have passed."""
        if self._db is None:
            return
        await self.ensure_schema()
        now = now or datetime.now(UTC)
        until = "" if approved else (now + timedelta(days=max(0, int(cooldown_days)))).isoformat()
        await self._db.execute(
            "INSERT INTO email_style_rules (rule_id, kind, rule_key, text, status, decided_at, cooldown_until) "
            "VALUES (?, ?, ?, ?, ?, ?, ?) ON CONFLICT(rule_id) DO UPDATE SET "
            "text = excluded.text, status = excluded.status, decided_at = excluded.decided_at, "
            "cooldown_until = excluded.cooldown_until",
            (rule_id, kind, key, text, RULE_ACTIVE if approved else RULE_REJECTED, now.isoformat(), until),
        )
        await self._db.commit()

    async def blocked_rule_ids(self, *, now: datetime | None = None) -> set[str]:
        """Rules not to propose: already active, or rejected and still cooling down."""
        if self._db is None:
            return set()
        await self.ensure_schema()
        now_iso = (now or datetime.now(UTC)).isoformat()
        cursor = await self._db.execute(
            "SELECT rule_id FROM email_style_rules WHERE status = ? OR (status = ? AND cooldown_until > ?)",
            (RULE_ACTIVE, RULE_REJECTED, now_iso),
        )
        return {r[0] for r in await cursor.fetchall()}

    async def active_rules(self) -> list[dict[str, str]]:
        if self._db is None:
            return []
        await self.ensure_schema()
        cursor = await self._db.execute(
            "SELECT rule_id, kind, text, decided_at FROM email_style_rules WHERE status = ? ORDER BY decided_at",
            (RULE_ACTIVE,),
        )
        return [{"rule_id": r[0], "kind": r[1], "text": r[2], "approved_at": r[3]} for r in await cursor.fetchall()]

    async def summary(self, *, limit: int = 20) -> dict[str, Any]:
        """Counts per status and the newest drafts, for the route and the CLI."""
        if self._db is None:
            return {"counts": {}, "items": [], "total": 0, "has_more": False}
        await self.ensure_schema()
        cursor = await self._db.execute("SELECT status, COUNT(*) FROM email_drafts GROUP BY status")
        counts = {s: int(n) for s, n in await cursor.fetchall()}
        total = sum(counts.values())
        cursor = await self._db.execute(
            "SELECT id, account, to_addrs, subject, status, similarity, created_at, matched_at "
            "FROM email_drafts ORDER BY id DESC LIMIT ?",
            (max(1, int(limit)),),
        )
        items = [
            {"id": r[0], "account": r[1], "to": r[2], "subject": r[3], "status": r[4],
             "similarity": r[5], "created_at": r[6], "matched_at": r[7]}
            for r in await cursor.fetchall()
        ]
        # bounded by domain — rules the user approved one by one; never paginated
        rules = await self.active_rules()
        return {"counts": counts, "items": items, "total": total, "has_more": total > len(items), "rules": rules}

    async def remove_rule(self, rule_id: str, *, now: datetime | None = None) -> dict[str, str] | None:
        """Stop following an approved rule. It becomes rejected with the same
        cooldown as a discarded proposal: the edits that produced it still
        repeat, so without the cooldown it would be proposed again tomorrow.
        Returns the removed rule, or None when no active rule has that id."""
        if self._db is None:
            return None
        await self.ensure_schema()
        rule = next((r for r in await self.active_rules() if r["rule_id"] == rule_id), None)
        if rule is None:
            return None
        cursor = await self._db.execute("SELECT rule_key FROM email_style_rules WHERE rule_id = ?", (rule_id,))
        row = await cursor.fetchone()
        days = int((self.config.get("style_rules") or {}).get("cooldown_days", 60))
        await self.decide_rule(rule_id=rule_id, kind=rule["kind"], key=row[0] if row else "", text=rule["text"],
                               approved=False, cooldown_days=days, now=now)
        return rule


# ── matcher ─────────────────────────────────────────────────────────────────


class EmailDraftMatcher:
    """Pairs open drafts with the messages the user sent (heartbeat-driven)."""

    def __init__(self, learning: EmailLearning, registry: Any, *, activity: Any = None) -> None:
        self._learning = learning
        self._registry = registry
        self._activity = activity

    @property
    def enabled(self) -> bool:
        return self._learning.enabled

    @property
    def cadence_hours(self) -> float:
        return float(self._learning.config.get("cadence_hours") or 2)

    async def run_cycle(self, *, now: datetime | None = None) -> dict[str, int]:
        now = now or datetime.now(UTC)
        cfg = self._learning.config
        result = {"checked": 0, "sent_as_is": 0, "sent_edited": 0, "discarded": 0, "unreadable": 0}
        drafts = await self._learning.open_drafts()
        by_account: dict[str, list[dict[str, Any]]] = {}
        for d in drafts:
            by_account.setdefault(d["account"], []).append(d)

        for account_id, items in by_account.items():
            account = self._registry.get(account_id) if self._registry is not None else None
            oldest = min((parse_mail_date(d["created_at"]) or now) for d in items)
            since = oldest - timedelta(minutes=int(cfg["clock_skew_minutes"]))
            sent: list[Any] | None = None
            if account is not None and getattr(account, "is_connected", False) and hasattr(account, "list_sent"):
                try:
                    sent = await asyncio.to_thread(
                        account.list_sent, since, int(cfg["sent_scan_limit"]), list(cfg["sent_folder_names"]),
                    )
                except Exception:  # noqa: BLE001 — one unreadable mailbox must not stop the others
                    log.warning("email-learning: Sent folder of %s could not be read", account_id, exc_info=True)
            if sent is None:
                result["unreadable"] += len(items)
            for draft in items:
                result["checked"] += 1
                created = parse_mail_date(draft["created_at"]) or now
                if sent is not None:
                    outcome = await self._match(account, draft, sent, created)
                    if outcome:
                        result[outcome] += 1
                        continue
                if now - created > timedelta(days=int(cfg["max_age_days"])):
                    await self._learning.resolve(draft["id"], status=DISCARDED, now=now)
                    result["discarded"] += 1
        return result

    async def _match(self, account: Any, draft: dict[str, Any], sent: list[Any], created: datetime) -> str:
        cfg = self._learning.config
        prefixes = cfg["subject_prefixes"]
        subject = normalize_subject(draft["subject"], prefixes)
        wanted = set(filter(None, draft["to"].split(",")))
        skew = timedelta(minutes=int(cfg["clock_skew_minutes"]))
        window = timedelta(days=int(cfg["match_window_days"]))
        candidates = []
        for m in sent:
            when = parse_mail_date(getattr(m, "date", ""))
            if when is None or when < created - skew or when > created + window:
                continue
            if normalize_subject(getattr(m, "subject", ""), prefixes) != subject:
                continue
            headers = getattr(m, "headers", {}) or {}
            if not wanted & set(addresses(getattr(m, "to", ""), str(headers.get("cc") or ""))):
                continue
            candidates.append(m)
        if not candidates:
            return ""

        scored = []
        for m in candidates[:5]:
            full = await asyncio.to_thread(account.read_sent, m.uid, m.folder)
            body = strip_quoted(getattr(full, "body", "") or "", cfg["quote_line_markers"], cfg["quote_separators"])
            scored.append((similarity(draft["body"], body), body))
        scored.sort(key=lambda s: s[0], reverse=True)
        if len(scored) > 1 and scored[0][0] - scored[1][0] < float(cfg["tie_margin"]):
            return ""  # two equally likely messages: never guess
        score, body = scored[0]
        if score >= float(cfg["same_threshold"]):
            await self._learning.resolve(draft["id"], status=SENT_AS_IS, sent_body=body, score=score)
            return SENT_AS_IS
        await self._learning.resolve(draft["id"], status=SENT_EDITED, sent_body=body, score=score)
        if self._activity is not None:
            self._activity.log(
                category="user_override",
                action="email_draft_corrected",
                summary=f"User edited the agent's draft before sending: {draft['subject'][:80]}",
                details={"draft_id": draft["id"], "account": draft["account"], "to": draft["to"],
                         "similarity": round(score, 3)},
                importance="medium",
            )
        return SENT_EDITED
