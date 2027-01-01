# @scry.entry
# id: code.voice-wake-brief~1c4d7a52
# kind: code
# status: active
# weight: 0.6
# tags: ["topic:voice", "voice", "topic:voice-tools", "voice-tools",
#        "topic:wake-brief", "wake-brief", "wake-context",
#        "scope:dashboard", "dashboard", "page-action-language", "U15"]
# summary: >
#   The Overseer's wake_brief tool (U15 of the page action language
#   audit): a read-only answer to "what started this wake", "what did
#   it send" and "what is this wake doing / what did that wake do" (its
#   summary: the latest progress summary of a running wake, the sleep
#   summary or last summary of a finished one), said word for word
#   with the wake page's lead and age ("Now, 1m ago:", "Slept:"), never
#   shortened. It reads the same wake context as GET
#   /api/v1/tracks/{track}/wakes/{wake}/context (core/wake_context.py),
#   so the Wake brief chip's "Started by" list and the sent list come
#   out in words. The wake is named by its id, or by a track name (its
#   running wake, else its newest). One function, for_user, serves the
#   webhook route, the page route and the typed-chat path. Also:
#   wake summary, wake_brief summary, what is this wake doing, what did
#   that wake do, sleep summary, wake_brief tool, what started this
#   wake, why did this wake run,
#   what did the wake send, started_by, wake sent messages, wake brief
#   voice, voice_wake_brief.
# rationale: >
#   The wake page's Started by chip opens a list of messages by tap; a
#   person on a call asks "why did this wake run" and the Overseer had
#   no tool that read it (page-actions audit J1, unit U15).
# applies: >
#   changing what the Overseer says about a wake's brief, adding a fact
#   to the wake_brief tool, debugging an empty or wrong answer about
#   what started a wake
# seeded_questions:
#   - "How does the Overseer say what started a wake?"
#   - "What does the wake_brief voice tool return?"
#   - "wake_brief tool track or wake id"
#   - "How does the Overseer say what a wake is doing or did?"
#   - "wake_brief summary sleep summary"
# implements: ["audit.dashboard-page-actions~458016a0#U15"]
# @scry.entry.end
"""The Overseer's ``wake_brief`` tool: what started a wake and what it sent.

Read only. The data is ``core.wake_context.wake_context``, the same
call behind the wake page's header brief. Nothing is written.
"""
from __future__ import annotations

import datetime as dt
from pathlib import Path
from typing import Optional

from agent.dashboard.core import tracks as core_tracks
from agent.dashboard.core import wake_context as core_context
from agent.dashboard.core import reports as core_reports
from agent.dashboard.core.reports import split_frontmatter
from agent.lib import wake_id as _wid

MAX_LISTED = 20


def _clean(value) -> str:
    return str(value or "").strip()


def pick_wake(model, track: str, wake: str) -> tuple[str, str] | str:
    """(track, wake id) the caller means, or an error sentence.

    ``wake`` is a wake id (it carries its own track); ``track`` alone
    means that track's running wake, else its newest recorded wake.
    """
    track, wake = _clean(track), _clean(wake)
    if wake:
        parsed = _wid.parse(wake)
        if parsed is None:
            return f"{wake} is not a wake id; a wake id looks like 2026-12-22T22-19-39Z_reflect-worker_n006."
        track = track or getattr(parsed, "track", "") or ""
        if not track:
            return "That wake id carries no track; say which track it belongs to."
        return track, wake
    if not track:
        return "Say which track, or give a wake id."
    d = model.dirs.get(track)
    if d is None:
        return f"There is no track called {track}."
    live = sorted(model.live_ids(d), reverse=True)
    if live:
        return track, live[0]
    index = core_tracks.wake_index(model.wake_roots, track)
    if not index:
        return f"{track} has no recorded wakes."
    return track, index[0][0]


def _sent_title(root: Path, to: str, name: str) -> str:
    """The subject of a message a wake sent, from the recipient's inbox
    folders; the file name when it cannot be found."""
    base = root / "agent" / "runtime" / "tracks" / to
    folders = [base / "inbox", base / "inbox" / ".consumed", base / "inbox" / ".read"]
    try:
        for inst in sorted((base / ".instances").iterdir()):
            folders += [inst / "inbox", inst / "inbox" / ".consumed"]
    except OSError:
        pass
    fname = name if name.endswith(".md") else f"{name}.md"
    for folder in folders:
        p = folder / fname
        if p.is_file():
            try:
                hdr, _ = split_frontmatter(p.read_text(errors="replace"))
            except OSError:
                break
            if hdr.get("subject"):
                return str(hdr["subject"])
            break
    return name


def _list(items: list[str]) -> str:
    return "; ".join(f"{i}. {t}" for i, t in enumerate(items, 1))


def _summary(ctx: dict) -> Optional[dict]:
    """{text, label, at} of the wake's summary, or None. ``at`` is an
    ISO time string (or None); the text is whole."""
    raw = ctx.get("summary")
    if not isinstance(raw, dict) or not _clean(raw.get("text")):
        return None
    at = raw.get("at")
    return {"text": _clean(raw["text"]), "label": _clean(raw.get("label")) or "summary",
            "at": at.isoformat() if hasattr(at, "isoformat") else (at or None)}


def ago(iso: Optional[str], now: Optional[dt.datetime] = None) -> str:
    """"42s ago", "5m ago", "3h ago", "2d ago": the wake page's ``ago``
    (dashboard-ui/src/lib/time.ts), so the words match what it shows."""
    when = core_reports.parse_when(iso) if iso else None
    if when is None:
        return ""
    now = now or dt.datetime.now(dt.timezone.utc)
    s = int((now - when).total_seconds())
    if s < 90:
        return f"{max(s, 0)}s ago"
    if s < 5400:
        return f"{s // 60}m ago"
    if s < 172800:
        return f"{s // 3600}h ago"
    return f"{s // 86400}d ago"


def _lead(summary: dict, running: bool, now: Optional[dt.datetime]) -> str:
    """The lead the wake page draws before the summary (summaryLead in
    dashboard-ui/src/routes/-wake-brief.tsx)."""
    when = ago(summary.get("at"), now)
    if running:
        return f"Now, {when}:" if when else "Now:"
    if summary["label"] == "sleep summary":
        return "Slept:"
    return f"Last summary, {when}:" if when else "Last summary:"


def _spoken_summary(summary: Optional[dict], running: bool,
                    now: Optional[dt.datetime] = None) -> str:
    """The summary line as the wake page shows it: its lead, then the
    whole text, word for word."""
    if summary is None:
        return "It has no summary yet." if running else "It has no summary; it is an older wake."
    return f"{_lead(summary, running, now)} {summary['text']}"


def answer(ctx: dict, sent_titles: Optional[list[str]] = None,
           now: Optional[dt.datetime] = None) -> dict:
    """What ``wake_brief`` returns: {text, track, wake, running, source,
    focus, summary, started_by, sent, followups_filed, cost_usd, turns}.

    ``ctx`` is ``wake_context``'s dict; ``sent_titles`` are the subjects
    of its sends, in order. ``text`` is what the Overseer can say, and it
    says when the record has no starting messages, sends or summary
    instead of leaving it out. ``summary`` is {text, label, at}, or None.
    ``text`` carries the summary line as the wake page shows it, with
    the page's lead and its age, and the whole summary text.
    """
    started = [str(x.get("title") or "") for x in ctx.get("started_by") or []][:MAX_LISTED]
    sent_raw = ctx.get("sent")
    sends = [{"to": str(x.get("to") or ""), "title": (sent_titles or [])[i]
              if sent_titles and i < len(sent_titles) else str(x.get("name") or "")}
             for i, x in enumerate(sent_raw or [])][:MAX_LISTED]
    who = f"Wake {ctx['wake']} of {ctx['track']}"
    parts = []
    if started:
        parts.append(f"{who} was started by {len(started)} message"
                     f"{'' if len(started) == 1 else 's'}: {_list(started)}.")
    elif ctx.get("source") == "none":
        parts.append(f"{who} has no record of what started it; it is an older wake.")
    else:
        parts.append(f"{who} was not started by a message (it ran on a schedule or by hand).")
    if sent_raw is None:
        parts.append("What it sent was not recorded.")
    elif not sends:
        parts.append("It has sent nothing" + (" yet." if ctx.get("running") else "."))
    else:
        parts.append(f"It sent {len(sends)} message{'' if len(sends) == 1 else 's'}: "
                     + _list([f"to {s['to']}, {s['title']}" for s in sends]) + ".")
    if ctx.get("focus"):
        parts.append(f"Its focus: {ctx['focus']}.")
    summary = _summary(ctx)
    parts.append(_spoken_summary(summary, bool(ctx.get("running")), now))
    return {
        "text": " ".join(parts), "track": ctx["track"], "wake": ctx["wake"],
        "running": bool(ctx.get("running")), "source": ctx.get("source"),
        "focus": ctx.get("focus"), "summary": summary, "started_by": started, "sent": sends,
        "followups_filed": len(ctx.get("followups") or []),
        "cost_usd": ctx.get("cost_usd"), "turns": ctx.get("turns"),
    }


def for_user(root: Path, user: str = "", track: str = "", wake: str = "",
             model=None) -> dict:
    """``answer`` for the wake named by ``wake`` or ``track``; {"error"}
    when it names none. ``model`` is for tests."""
    model = model or core_tracks.Tracks(root)
    picked = pick_wake(model, track, wake)
    if isinstance(picked, str):
        return {"error": picked}
    track, wake = picked
    ctx = core_context.wake_context(model, track, wake)
    if ctx is None:
        return {"error": f"There is no wake {wake} on track {track}."}
    titles = [_sent_title(root, str(x.get("to") or ""), str(x.get("name") or ""))
              for x in (ctx.get("sent") or [])[:MAX_LISTED]]
    return answer(ctx, titles)
