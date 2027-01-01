# @scry.entry
# id: code.inbox-notifier~7e3f9a12
# kind: code
# status: active
# weight: 0.9
# tags: ["scope:reflect", "reflect", "topic:inbox", "inbox",
#        "topic:email", "email", "topic:notification", "notification",
#        "topic:dispatcher", "dispatcher", "inbox-email", "inbox-notifier",
#        "tid8", "reply-to", "watermark", "msgid-index", "send-record",
#        "future-timestamp", "skip-logging", "send-cap", "watermark-floor"]
# summary: >
#   Outbound inbox email notifier. Called by bin/reflect-dispatch each
#   minute tick. Scans originator inbox for new files, uses summary:
#   frontmatter field (written by sender, no model call), emails each
#   inbox_emails() recipient with a signed Reply-To token (tid8 scheme),
#   writes msgid index entry. Summary appears visibly at top of email
#   (under from-track line) and also as a hidden preheader for notification
#   preview. No Haiku call. Dual-gate dedup: launch floor (inbox-email.floor,
#   permanent, never changes) excludes pre-launch files; send record
#   (inbox-email-msgid.jsonl) deduplicates post-floor files. Future-dated
#   filenames advance the watermark but the floor stays fixed, so real files
#   sorting before the future-dated name remain candidates on later ticks.
#   Hard per-tick cap: SEND_CAP_PER_TICK=20.
#   Also: inbox-email-notify, inbox_notifier, notify_new, make_reply_to,
#   track_tid8, watermark, msgid-index, preheader, from-track-line,
#   inbox-email-msgid.jsonl, inbox-email.floor, inbox-reply.secret,
#   summary-visible, send-record dedup, future-dated filename fix,
#   skip logging, per-tick send cap, launch floor, pre-launch backlog
#   guard, 2026-12-11 inbox storm fix.
# rationale: >
#   Phase 2 of design.inbox-email-reply~ed4e99ea. Without this, inbox
#   messages are only visible on the dashboard. This module gives the
#   originator email notification with a signed reply token for email
#   response routing. Dual-gate design (launch floor + send-record
#   dedup) prevents both pre-launch backlog storms and future-dated
#   filename suppression of real notifications. The floor file is the
#   safe, permanent fence; the watermark is used for locking only.
# applies: >
#   emailing inbox notifications, adding dispatcher hook for inbox email,
#   generating reply-to token, computing tid8, debugging notification gaps,
#   investigating why emails were skipped after a future-dated file,
#   diagnosing inbox email storms from pre-launch messages
# seeded_questions:
#   - "How does inbox email notification work?"
#   - "Where is the dispatcher hook for inbox email?"
#   - "How is the Reply-To token computed?"
#   - "What is the msgid index file?"
#   - "inbox_notifier notify_new"
#   - "Why were emails not sent after a future-dated inbox file?"
#   - "How does notify_new decide what files to send?"
#   - "Why did inbox notifier send 1200 pre-launch emails?"
#   - "inbox notifier watermark floor send cap"
# @scry.entry.end
"""
Outbound inbox email notifier — called by bin/reflect-dispatch each
minute tick.

Scans agent/runtime/tracks/originator/inbox/ for files not yet
emailed and emails inbox_emails() recipients with a signed Reply-To
address (inbox+{tid8}.{ts8hex}.{hmac12}@reflecttech.ai).

## Deduplication — dual-gate design

Two gates must both pass for a file to become a candidate:

1. **Launch floor** (``f > floor``): permanent lower fence written to
   ``inbox-email.floor`` at first run and **never changed**. Files that
   existed before the email feature launched are behind this fence and
   can never be retroactively emailed, even if the send record is wiped
   or the dedup logic changes.

2. **Send record** (inbox-email-msgid.jsonl): tracks every file that
   has been emailed. Files already in the record are skipped.

The launch floor prevents the 2026-12-11 inbox storm (commit
5dc55ef67 removed the watermark fence, retroactively exposing ~1,200
pre-launch messages as candidates; the floor replaces it with a fence
that is immune to code changes).

## Future-dated filenames

If an inbox file has a filename timestamp in the future, it still
becomes a send candidate (it passes the floor fence, is not in the send
record). After sending, it is added to the send record as normal and
advances the watermark. Because the floor (not the watermark) is the
lower fence, real files whose names sort before the future-dated file
remain candidates on subsequent ticks.

## Per-tick send cap

SEND_CAP_PER_TICK = 20. When the candidate count exceeds the cap, a
warning is logged and only the first 20 are sent. The rest are deferred
to subsequent ticks (they remain unsent and pass both gates next time).

Summary source: the message's own ``summary:`` frontmatter field (1-3
plain sentences written by the sender). No model call in the dispatcher.
If ``summary:`` is absent, the first paragraph of the body is used.

An flock on the watermark file prevents double-send on concurrent ticks.
On first run, the watermark is set to the most-recent filename without
sending emails -- no backfill.

Design: design.inbox-email-reply~ed4e99ea 2.
"""
from __future__ import annotations

import fcntl
import hashlib
import hmac as _hmac
import html
import json
import logging
import os
import re as _re
import struct
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from agent.lib.dashboard_url import dashboard_url
from agent.lib.inbox_protocol import read_kind
from agent.lib.roots import instance_root

logger = logging.getLogger(__name__)

# Hard cap on emails sent per dispatcher tick.  When exceeded a warning
# is logged and candidates beyond the cap are deferred to the next tick.
SEND_CAP_PER_TICK = 20

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------

_DEFAULT_ROOT = instance_root()


def _root() -> Path:
    return Path(os.environ.get("REFLECT_ROOT", _DEFAULT_ROOT))


def _originator_inbox() -> Path:
    return _root() / "agent" / "runtime" / "tracks" / "originator" / "inbox"


def _watermark_path() -> Path:
    state_dir = _root() / "agent" / "runtime" / "state"
    state_dir.mkdir(parents=True, exist_ok=True)
    return state_dir / "inbox-email.watermark"


def _floor_path() -> Path:
    """Permanent lower-fence file. Set once at first run, never changes."""
    state_dir = _root() / "agent" / "runtime" / "state"
    state_dir.mkdir(parents=True, exist_ok=True)
    return state_dir / "inbox-email.floor"


def _write_floor(value: str) -> None:
    """Write the launch floor value."""
    _floor_path().write_text(value, encoding="utf-8")


def _load_or_init_floor(watermark: str) -> str:
    """Return the launch floor value.

    The floor is the filename of the most-recent inbox file at bootstrap
    time (set at first run). Any file at or before this name is pre-launch
    and must never be emailed, even if the send record was wiped or the
    dedup logic changed.

    Migration: if the floor file is absent but a watermark exists (system
    upgraded from code that did not have a floor), the current watermark is
    written as the floor. This is safe because all files at or before the
    watermark have already been seen by prior runs.

    Returns the floor value as a string, or empty string when unavailable
    (no fence — treat all files as eligible).
    """
    path = _floor_path()
    if path.exists():
        val = path.read_text(encoding="utf-8").strip()
        if val:
            return val
    # Migration / first access: use watermark as floor.
    if watermark:
        try:
            path.write_text(watermark, encoding="utf-8")
            logger.info(
                "inbox_notifier: initialized launch floor from watermark %s",
                watermark,
            )
        except OSError as exc:
            logger.warning(
                "inbox_notifier: cannot write floor file: %s; "
                "using watermark as floor this tick",
                exc,
            )
        return watermark
    return ""


def _msgid_index_path() -> Path:
    return _root() / "agent" / "runtime" / "state" / "inbox-email-msgid.jsonl"


def _secret_path() -> Path:
    return _root() / "agent" / "secrets" / "inbox-reply.secret"


# ---------------------------------------------------------------------------
# Token helpers
# ---------------------------------------------------------------------------

def track_tid8(track: str) -> str:
    """SHA-256(track_name) -> first 8 hex chars (32-bit fingerprint)."""
    return hashlib.sha256(track.encode()).hexdigest()[:8]


def make_reply_to(track: str, secret: bytes) -> str:
    """
    Generate inbox+{tid8}.{ts8hex}.{hmac12}@reflecttech.ai.

    tid8    = hex[:8] of SHA-256(track)
    ts8hex  = hex of uint32 unix epoch (big-endian)
    hmac12  = hex[:12] of HMAC-SHA256("{tid8}.{tshex}", secret)
    """
    tid8 = track_tid8(track)
    tshex = struct.pack(">I", int(time.time())).hex()
    payload = f"{tid8}.{tshex}"
    sig = _hmac.new(secret, payload.encode(), hashlib.sha256).hexdigest()[:12]
    return f"inbox+{payload}.{sig}@reflecttech.ai"

# ---------------------------------------------------------------------------
# Summary helpers
# ---------------------------------------------------------------------------

# Padding appended after the summary in the hidden preheader so body text
# does not leak into the email client's notification preview.
_PREHEADER_PADDING = "&#8203;&nbsp;" * 90


def _first_paragraph_plain(text: str) -> str:
    """Extract the first non-empty paragraph of *text*, stripped of Markdown.

    Used as a fallback when no ``summary:`` frontmatter field is present.
    Returns an empty string if the body is empty.
    """
    # Split on blank line(s)
    paragraphs = _re.split(r"\n{2,}", text.strip())
    for para in paragraphs:
        # Strip common Markdown: headings, bold/italic, backticks, blockquote >
        cleaned = _re.sub(r"^#+\s*", "", para.strip())
        cleaned = _re.sub(r"[*_`]", "", cleaned)
        cleaned = _re.sub(r"^>\s*", "", cleaned, flags=_re.MULTILINE)
        cleaned = cleaned.strip()
        if cleaned:
            # Collapse multiple whitespace runs and newlines
            cleaned = _re.sub(r"\s+", " ", cleaned)
            # Truncate to ~200 chars so it fits in a notification
            if len(cleaned) > 200:
                cleaned = cleaned[:197].rstrip() + "..."
            return cleaned
    return ""


# ---------------------------------------------------------------------------
# Email body builders
# ---------------------------------------------------------------------------

def _build_body(
    from_track: str,
    subject: str,
    msg_body: str,
    summary: Optional[str],
    dashboard_link: str,
    kind: str = "report",
) -> tuple[str, str]:
    """Return (text_body, html_body).

    Design (2026-12-07):
    - ``summary`` comes from the message's own frontmatter field (written
      by the sender). No model call in the dispatcher.
    - Fallback: first paragraph of the body, stripped of Markdown.
    - HTML: hidden preheader at the very top (Gmail / iOS notification
      preview), then from-track line, then visible summary block, then
      rendered Markdown body.
    - Plain text: from-track line, summary, raw Markdown body, dashboard link.
    """
    from agent.lib.md_render import render_markdown_email, truncate_at_block_boundary

    # Resolve the effective summary (frontmatter or fallback).
    effective_summary = summary if summary else _first_paragraph_plain(msg_body)

    # --- Plain text ---
    from_line = f"From: {from_track} ({kind})"
    summary_section = (
        f"{effective_summary}\n\n" if effective_summary else ""
    )
    text_body = (
        f"{from_line}\n\n"
        f"{summary_section}"
        f"--- MESSAGE ---\n"
        f"{msg_body}\n\n"
        f"[View in dashboard] {dashboard_link}"
    )

    # --- HTML ---
    # Preheader: hidden div with summary + padding characters so email client
    # previews show the summary, not the first line of body content.
    if effective_summary:
        safe_preheader = html.escape(effective_summary)
        preheader_html = (
            f'<div style="display:none;max-height:0;overflow:hidden;'
            f'mso-hide:all;font-size:1px;color:transparent;opacity:0">'
            f'{safe_preheader}{_PREHEADER_PADDING}</div>'
        )
    else:
        preheader_html = ""

    # From-track line: visible at the top of the opened email.
    safe_track = html.escape(from_track)
    safe_kind = html.escape(kind)
    track_url = html.escape(f"{dashboard_url(_root())}/t/{from_track}")
    from_track_html = (
        f'<div style="font-size:16px;line-height:1.6;margin-bottom:12px;'
        f'border-bottom:1px solid rgba(0,0,0,0.1);padding-bottom:10px">'
        f'From <a href="{track_url}" style="color:#0066cc;text-decoration:none">'
        f'<b>{safe_track}</b></a>'
        f'<span style="color:#888;font-size:14px"> &middot; {safe_kind}</span>'
        f'</div>'
    )

    # Visible summary block: shown at top of email body, under from-track line.
    if effective_summary:
        safe_sum = html.escape(effective_summary)
        summary_visible_html = (
            f'<div style="font-size:15px;line-height:1.5;color:#333;'
            f'margin-bottom:16px;padding-bottom:12px;'
            f'border-bottom:1px solid rgba(0,0,0,0.08)">'
            f'{safe_sum}'
            f'</div>'
        )
    else:
        summary_visible_html = ""

    # Body: truncate at a block boundary then render as Markdown.
    truncated_body, was_truncated = truncate_at_block_boundary(msg_body, 4000)
    body_html = render_markdown_email(truncated_body)

    # Optional truncation notice with link to dashboard.
    truncation_note = ""
    if was_truncated:
        truncation_note = (
            f'<p style="color:#666;font-size:14px;margin:0 0 12px">'
            f'<em>Message truncated -- '
            f'<a href="{html.escape(dashboard_link)}" style="color:#0066cc">'
            f'read the full message in the dashboard</a>.</em></p>'
        )

    html_body = (
        f'{preheader_html}'
        f'<div style="font-family:-apple-system,BlinkMacSystemFont,sans-serif;'
        f'font-size:16px;line-height:1.5;max-width:600px;margin:0;'
        f'padding:16px">'
        f'{from_track_html}'
        f'{summary_visible_html}'
        f'{body_html}'
        f'{truncation_note}'
        f'<hr style="border:none;border-top:1px solid #ddd;margin:16px 0">'
        f'<a href="{html.escape(dashboard_link)}" style="color:#0066cc;font-size:14px">'
        f'View in dashboard</a>'
        f'</div>'
    )
    return text_body, html_body


# ---------------------------------------------------------------------------
# Msgid index
# ---------------------------------------------------------------------------

def _append_msgid_index(msg_hash: str, inbox_file: str) -> None:
    """Append one line to inbox-email-msgid.jsonl (append-only, never pruned)."""
    record = {
        "msg_hash": msg_hash,
        "inbox_file": inbox_file,
        "sent_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H-%M-%SZ"),
    }
    with open(_msgid_index_path(), "a", encoding="utf-8") as fh:
        fh.write(json.dumps(record) + "\n")


def _load_sent_set() -> set[str]:
    """Return the set of inbox filenames already in the send record.

    Reads every line of inbox-email-msgid.jsonl and collects
    ``inbox_file`` values. Used by :func:`notify_new` as the
    deduplication gate for files that pass the watermark floor.

    Returns an empty set when the index does not exist or cannot be read.
    Corrupt / unparseable lines are skipped with a warning.
    """
    path = _msgid_index_path()
    if not path.exists():
        return set()
    sent: set[str] = set()
    try:
        with open(path, encoding="utf-8") as fh:
            for lineno, line in enumerate(fh, 1):
                line = line.strip()
                if not line:
                    continue
                try:
                    record = json.loads(line)
                    name = record.get("inbox_file")
                    if name:
                        sent.add(name)
                except json.JSONDecodeError:
                    logger.warning(
                        "inbox_notifier: msgid index line %d unparseable; "
                        "skipping",
                        lineno,
                    )
    except OSError as exc:
        logger.warning("inbox_notifier: cannot read msgid index: %s", exc)
    return sent


# ---------------------------------------------------------------------------
# Subject helpers
# ---------------------------------------------------------------------------

def _filename_to_subject(fname: str) -> str:
    """Build a human-readable subject from an inbox filename.

    Strips the leading ISO timestamp(s) (YYYY-MM-DDTHH-MM-SSZ-) and the
    .md suffix, then converts kebab-case to Title Case.  Handles filenames
    that carry two timestamps (e.g. followup-style filenames like
    ``2026-12-07T20-53Z-2026-12-07T20-52Z-some-slug.md``).

    Examples:
      "2026-12-07T20-40-31Z-iris-play-button-parity-restored.md"
        -> "Iris Play Button Parity Restored"
      "2026-12-07T20-53Z-2026-12-07T20-52Z-some-slug.md"
        -> "Some Slug"
    """
    name = fname.removesuffix(".md")
    # Strip up to two leading timestamps (ISO format with dashes for colons)
    name = _re.sub(r"^\d{4}-\d{2}-\d{2}T\d{2}-\d{2}-\d{2}Z-", "", name)
    name = _re.sub(r"^\d{4}-\d{2}-\d{2}T\d{2}-\d{2}-\d{2}Z-", "", name)
    return name.replace("-", " ").title()


# ---------------------------------------------------------------------------
# Parse frontmatter
# ---------------------------------------------------------------------------

def _parse_frontmatter(text: str) -> dict:
    """
    Extract YAML frontmatter between first pair of '---' lines.

    Returns empty dict if frontmatter is absent. When yaml.safe_load
    fails (e.g., an unquoted colon-space in a subject value), falls back
    to a line-by-line key: value parser that splits on the first ': '
    -- this handles the common "subject: iris: ..." case gracefully.
    Logs a warning when the fallback is used.
    """
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return {}
    end = -1
    for i, line in enumerate(lines[1:], 1):
        if line.strip() == "---":
            end = i
            break
    if end == -1:
        return {}
    fm_text = "\n".join(lines[1:end])
    try:
        import yaml  # type: ignore
        return yaml.safe_load(fm_text) or {}
    except Exception:
        logger.warning(
            "inbox_notifier: YAML parse failed for frontmatter; "
            "falling back to line-by-line parser"
        )
        result: dict = {}
        for line in lines[1:end]:
            if ": " in line:
                key, _, value = line.partition(": ")
                result[key.strip()] = value.strip()
            elif line.rstrip().endswith(":") and line.strip() != "---":
                result[line.rstrip()[:-1].strip()] = ""
        return result


# ---------------------------------------------------------------------------
# Main entry point
# ---------------------------------------------------------------------------

def notify_new() -> None:
    """
    Called by bin/reflect-dispatch each tick. Safe to call concurrently --
    flock on watermark prevents double-send.

    On first run: marks all existing inbox files in the send record as
    bootstrapped (no emails sent) and sets the watermark.

    Subsequent runs: candidates must pass both gates:
    1. ``f > floor`` -- launch floor from inbox-email.floor (permanent,
       never changes after first run); prevents retroactively emailing
       files that existed before the email feature launched.
    2. ``f not in already_sent`` -- send-record dedup; prevents re-sending.

    The watermark is advanced monotonically (never decreases) for
    bookkeeping and locking.  It is NOT the lower fence — the floor
    file is.  This means future-dated files advance the watermark
    without blocking real files that sort before them.

    Caps at SEND_CAP_PER_TICK (20) sends per tick; logs a warning if
    exceeded and defers the rest to subsequent ticks.
    """
    inbox_dir = _originator_inbox()
    if not inbox_dir.is_dir():
        return

    watermark_path = _watermark_path()

    # Collect candidate files (not in .consumed/)
    try:
        files = sorted(
            f.name
            for f in inbox_dir.iterdir()
            if f.is_file() and f.suffix == ".md"
        )
    except OSError as exc:
        logger.warning("inbox_notifier: cannot list inbox: %s", exc)
        return

    if not files:
        return

    # flock: exclusive lock -- prevents double-send from concurrent ticks
    lock_path = watermark_path
    try:
        lock_fh = open(lock_path, "a+", encoding="utf-8")
    except OSError as exc:
        logger.warning("inbox_notifier: cannot open watermark for flock: %s", exc)
        return

    try:
        fcntl.flock(lock_fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        # Another dispatcher tick holds the lock -- skip this tick
        lock_fh.close()
        return

    try:
        # Read current watermark
        lock_fh.seek(0)
        watermark = lock_fh.read().strip()

        if not watermark:
            # First run: mark all existing inbox files as bootstrapped in
            # the send record so they are never emailed.  No emails sent.
            # This prevents an email storm on first deploy.
            for _fname in files:
                _hash = hashlib.sha256(_fname.encode()).hexdigest()[:16]
                _append_msgid_index(_hash, _fname)
            new_watermark = files[-1]
            lock_fh.seek(0)
            lock_fh.truncate()
            lock_fh.write(new_watermark)
            lock_fh.flush()
            # Set the permanent launch floor to the most-recent file at
            # bootstrap.  Files at or before this name are pre-launch and
            # can never be retroactively emailed on future runs, even if
            # the send record is wiped or the dedup logic changes.
            _write_floor(new_watermark)
            logger.info(
                "inbox_notifier: first run; bootstrapped %d file(s) in "
                "send record; set watermark and floor to %s; no emails sent",
                len(files),
                new_watermark,
            )
            return

        # --- Dual-gate deduplication ---
        # Gate 1: launch floor (inbox-email.floor) — permanent lower fence
        #   set at first run.  Files at or before the floor are pre-launch
        #   and permanently excluded regardless of send-record state.
        #   The floor never changes after bootstrap; it does NOT track the
        #   current watermark.  This prevents future-dated files from
        #   raising the floor and blocking real files that sort before them.
        # Gate 2: send record — files already emailed are skipped.
        #
        # Both gates must pass for a file to be a candidate.
        already_sent = _load_sent_set()
        floor = _load_or_init_floor(watermark)

        new_files = []
        for f in files:
            if floor and f <= floor:
                logger.info(
                    "inbox_notifier: skip %s (at or before launch floor)",
                    f,
                )
            elif f in already_sent:
                logger.info(
                    "inbox_notifier: skip %s (already in send record)",
                    f,
                )
            else:
                new_files.append(f)

        if not new_files:
            return

        # --- Per-tick send cap ---
        if len(new_files) > SEND_CAP_PER_TICK:
            logger.warning(
                "inbox_notifier: %d candidate(s) exceed per-tick cap (%d); "
                "sending first %d; remainder deferred to next tick(s)",
                len(new_files),
                SEND_CAP_PER_TICK,
                SEND_CAP_PER_TICK,
            )
            new_files = new_files[:SEND_CAP_PER_TICK]

        # Load recipients + secret
        try:
            from agent.lib.users import inbox_emails
            recipients = inbox_emails()
        except Exception as exc:
            logger.warning("inbox_notifier: cannot load inbox_emails: %s", exc)
            return

        if not recipients:
            logger.info("inbox_notifier: no inbox recipients configured; skipping")
            # Advance watermark to the last candidate so we don't retry.
            last_candidate = max(
                (f for f in new_files if f > watermark), default=None
            )
            if last_candidate:
                lock_fh.seek(0)
                lock_fh.truncate()
                lock_fh.write(last_candidate)
                lock_fh.flush()
            return

        # Settings > Notifications: drop users who turned inbox email off.
        try:
            from agent.lib.notify_prefs import filter_recipients
            opted_in = filter_recipients(_root(), recipients)
        except Exception as exc:
            logger.warning("inbox_notifier: cannot read notification settings: %s", exc)
            opted_in = set(recipients)
        if not opted_in:
            # Everyone turned it off: record these files as handled, so
            # turning email back on does not send what arrived meanwhile.
            for fname in new_files:
                _append_msgid_index(
                    hashlib.sha256(fname.encode()).hexdigest()[:16], fname)
            logger.info(
                "inbox_notifier: every recipient has inbox email off; "
                "recorded %d file(s) as handled, no emails sent",
                len(new_files),
            )
            return
        recipients = opted_in

        try:
            secret = bytes.fromhex(_secret_path().read_text().strip())
        except Exception as exc:
            logger.warning("inbox_notifier: cannot load inbox-reply.secret: %s", exc)
            return

        try:
            from agent.lib.mailer import MailerClient
            mc = MailerClient.for_brand("reflecttech")
        except Exception as exc:
            logger.warning("inbox_notifier: cannot init MailerClient: %s", exc)
            return

        for fname in new_files:
            fpath = inbox_dir / fname
            try:
                raw = fpath.read_text(encoding="utf-8", errors="replace")
            except OSError as exc:
                logger.warning("inbox_notifier: cannot read %s: %s", fname, exc)
                continue

            fm = _parse_frontmatter(raw)
            from_track = str(fm.get("from", "unknown"))
            raw_subject = fm.get("subject")
            subject = (
                str(raw_subject).strip()
                if raw_subject
                else _filename_to_subject(fname)
            )
            kind = read_kind(fm.get("kind")) or "report"

            # Body = everything after frontmatter
            lines = raw.splitlines()
            body_start = 0
            if lines and lines[0].strip() == "---":
                for i, line in enumerate(lines[1:], 1):
                    if line.strip() == "---":
                        body_start = i + 1
                        break
            msg_body = "\n".join(lines[body_start:]).strip()

            # Message-ID: sha256(filename)[:16]
            msg_hash = hashlib.sha256(fname.encode()).hexdigest()[:16]
            message_id = f"<{msg_hash}@reflecttech.ai>"

            # Dashboard link
            # The dashboard serves originator-inbox messages at /m/<file>.md
            # (reflect_dashboard.py `message` route); /inbox/<slug> 404s.
            msg_dashboard_link = f"{dashboard_url(_root())}/m/{fname}"

            # Summary: from frontmatter field written by sender.
            # _build_body falls back to first paragraph of body when absent.
            summary: Optional[str] = None
            raw_summary = fm.get("summary")
            if raw_summary is not None:
                summary = str(raw_summary).strip() or None

            text_body, html_body = _build_body(
                from_track, subject, msg_body, summary,
                msg_dashboard_link, kind=kind,
            )
            # Use the sending track as the subject prefix.
            # Originator, empty, and unknown senders fall back to [reflect].
            subject_prefix = (
                from_track
                if from_track and from_track not in ("originator", "unknown")
                else "reflect"
            )
            email_subject = f"[{subject_prefix}] {subject}"

            # Per-kind switches (Settings > Notifications > Change): who of
            # the recipients wants this kind of message by email.
            try:
                from agent.lib import notify_prefs
                switch_kind, waits = notify_prefs.categorize(
                    fm, notify_prefs.standing_tracks(_root()))
                yours = notify_prefs.needs_you(_root(), fm, raw, fname)
                wanted = {r for r in recipients
                          if notify_prefs.allows(_root(), r, "email", switch_kind, waits, yours)}
            except Exception as exc:
                logger.warning("inbox_notifier: cannot read kind switches: %s", exc)
                wanted = set(recipients)
            if not wanted:
                # Handled, not sent: turning the switch on later sends nothing old.
                _append_msgid_index(msg_hash, fname)
                if fname > watermark:
                    lock_fh.seek(0)
                    lock_fh.truncate()
                    lock_fh.write(fname)
                    lock_fh.flush()
                    watermark = fname
                logger.info("inbox_notifier: no recipient wants %s by email; recorded", fname)
                continue

            sent_ok = False
            for recipient in sorted(wanted):
                reply_to = make_reply_to(from_track, secret)
                try:
                    mc.send(
                        to=recipient,
                        subject=email_subject,
                        text=text_body,
                        html=html_body,
                        from_addr="reflect@reflecttech.ai",
                        from_name="reflection",
                        in_reply_to=reply_to,
                        message_id=message_id,
                        tags=["reflect-inbox"],
                    )
                    sent_ok = True
                except Exception as exc:
                    logger.warning(
                        "inbox_notifier: mailer send failed for %s: %s",
                        fname,
                        exc,
                    )

            if sent_ok:
                _append_msgid_index(msg_hash, fname)
                # Advance watermark only when this file sorts after the
                # current value (monotonically non-decreasing).  Future-
                # dated files may sort after the current watermark and will
                # advance it; that is fine — subsequent real files whose
                # names sort before them are fenced by the floor (not the
                # watermark), so they remain candidates on later ticks.
                if fname > watermark:
                    lock_fh.seek(0)
                    lock_fh.truncate()
                    lock_fh.write(fname)
                    lock_fh.flush()
                    watermark = fname  # keep local tracking in sync
                logger.info("inbox_notifier: sent notification for %s", fname)
            else:
                logger.warning(
                    "inbox_notifier: all sends failed for %s; watermark not advanced",
                    fname,
                )
                # Stop processing further files -- retry on next tick
                break

    finally:
        fcntl.flock(lock_fh, fcntl.LOCK_UN)
        lock_fh.close()
