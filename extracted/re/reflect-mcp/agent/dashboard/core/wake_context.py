# @scry.entry
# id: code.dashboard-core-wake-context~76a2fe26
# kind: code
# status: active
# weight: 0.6
# tags: ["topic:dashboard", "dashboard", "topic:wake-page", "wake-page",
#        "topic:wake-context", "wake-context", "topic:react-migration",
#        "react-migration", "scope:reflect-mcp", "reflect-mcp"]
# summary: >
#   What the wake page's header (Header brief) shows for one wake, as data:
#   its focus, its goal and acceptance criteria (goals(): from the
#   directives it works on, else what it recorded with set_plan), the
#   newest summary, the messages that started it, the
#   followups it filed and how many more the instance holds, the messages
#   it sent, cost and turns. A running wake (the instance's current wake)
#   is read like the Instances tab card (instance_card): status.yaml,
#   progress-summary.json, turn-budget.json, the followup folder, and its
#   sends from the transcript. A finished wake is read from its
#   context.json record (agent/lib/wake_context.py), written at wake end
#   from reflect-mcp 0.10.271 on; an older wake shows its focus from the
#   transcript, the followups filed in its window and its cost, and no
#   summary, starting messages or sends. The events log is never read.
#   Originator request 90e78de0, units 2 and 3. Also: wake context,
#   GET /api/v1/tracks/{track}/wakes/{wake}/context, WakeContext, header
#   brief data, followups filed by a wake, wake sends.
# rationale: >
#   The wake page drew no focus and no summary although a running wake's
#   focus was in the data it loaded (request 90e78de0).
# applies: >
#   changing the wake page header, adding a fact to the wake context,
#   debugging a wake page with no focus or summary
# seeded_questions:
#   - "Where does the wake page header get its focus and summary?"
#   - "wake context endpoint running finished record"
#   - "Why does an old wake page show no summary?"
# @scry.entry.end
# @scry.bind dash-wake-context report.reflect-worker-n7-wake-page-context-opinion~12e2eb76
"""The context of one wake for the wake page's header."""
from __future__ import annotations

import datetime as dt
from pathlib import Path

from agent.dashboard.core import reports as core_reports
from agent.dashboard.core import track_instances as inst
from agent.dashboard.core import wakes as core_wakes
from agent.dashboard.core.reports import parse_when
from agent.lib import wake_context as rec_lib
from agent.lib import wake_id as _wid
from agent.lib.wake_goal import own_goal, read_goal

#: Directives shown with their criteria; a wake may hold several.
MAX_GOALS = 3


def _starters(track_dir: Path, n: int, ids: list[str]) -> list[dict]:
    """The messages that started a wake: subject, sender, time and body (empty
    when the file is not among the instance's consumed mail)."""
    out = []
    for mid in ids:
        mp = inst.find_consumed_msg(track_dir, n, mid)
        hdr, body = {}, ""
        if mp is not None:
            try:
                hdr, body = core_reports.split_report(mp.read_text(errors="replace"))
            except OSError:
                pass
        out.append({"title": inst.message_subject(track_dir, n, mid) or mid,
                    "name": mp.name if mp is not None else None,
                    "sender": str(hdr.get("from") or "") or None, "kind": str(hdr.get("kind") or "") or None,
                    "at": parse_when(hdr.get("at") or ""), "body": body.strip()})
    return out


def _work_file(track_dir: Path, n: int, ref: str) -> tuple[Path, bool] | None:
    """(file, is a followup) behind a followup name or message id of instance n."""
    name = ref if ref.endswith(".md") else f"{ref}.md"
    if Path(name).name != name:
        return None
    root = inst.instance_dir(track_dir, n) / "followup"
    for _, sub in inst.FU_STATE_DIRS:
        folder = root / sub
        if (folder / name).is_file():
            return folder / name, True
        # The followup BOOT writes for a message: "<read at>-<message id>.md".
        for p in sorted(folder.glob("*.md")):
            if p.name.endswith(f"Z-{name}"):
                return p, True
    mp = inst.find_consumed_msg(track_dir, n, ref)
    return (mp, False) if mp is not None else None


def goals(track_dir: Path, track: str, n: int, refs: list[str], goal: object,
          acceptance: object) -> list[dict]:
    """What the wake is trying to do: the criteria of the directives it
    works on; with none, what the wake recorded itself; else nothing."""
    out, seen = [], set()
    for ref in refs[:10]:
        found = _work_file(track_dir, n, str(ref))
        if found is None or found[0] in seen:
            continue
        path, followup = found
        seen.add(path)
        try:
            parsed = read_goal(path.read_text(errors="replace"))
        except OSError:
            continue
        if parsed is None:
            continue
        title = (inst.followup_subject(path) if followup
                 else inst.message_subject(track_dir, n, path.stem)) or path.stem
        href = f"/f/{track}/{path.name}" if followup else f"/t/{track}/cm/{path.name}"
        out.append({"source": "directive", "title": title, "href": href,
                    "goal": parsed["goal"] or title, "criteria": parsed["criteria"]})
        if len(out) == MAX_GOALS:
            break
    if not out and (own := own_goal(goal, acceptance)):
        out.append({"source": "wake", "title": None, "href": None, **own})
    return out


def _followups(track_dir: Path, n: int, started: dt.datetime | None, ended: dt.datetime | None,
               running: bool) -> tuple[list[dict], int, int]:
    """(followups the wake filed, other open ones, other blocked ones) of instance n."""
    filed: list[tuple[Path, str]] = []
    if started is not None:
        st = {"started_at": started, "updated_at": ended}
        filed = inst.instance_wake_followups(track_dir, n, st, running)
    names = {p.name for p, _ in filed}
    root = inst.instance_dir(track_dir, n) / "followup"

    def others(d: Path) -> int:
        try:
            return sum(1 for p in d.glob("*.md") if p.name not in names)
        except OSError:
            return 0
    items = [{"name": p.name, "title": inst.followup_subject(p), "state": state,
              "at": parse_when(p.name[:20])} for p, state in filed]
    return items, others(root), others(root / "blocked-on-trigger")


def wake_context(model, track: str, wake: str) -> dict | None:
    """The header's facts for one wake; None when the wake does not exist."""
    w = core_wakes.wake_state(model, track, wake)
    d = model.dirs.get(track)
    if w is None or d is None:
        return None
    n = _wid.instance_of(wake) or 0
    path: Path = w["path"]
    started = _wid.started_at(wake)
    st = inst.instance_status(d, n)
    current = w["running"] and str(st.get("wake_id") or "").strip() == wake
    out: dict = {"wake": wake, "track": track, "instance": n, "running": bool(w["running"]),
                 "source": "none", "focus": None, "summary": None, "started_by": [],
                 "followups": [], "followups_open": 0, "followups_blocked": 0, "goals": [],
                 "sent": None, "cost_usd": None, "turns": None}

    if current:
        card = inst.instance_card(track, d, n, [], wake_roots=model.wake_roots,
                                  wake_path_fn=model.wake_path, meta={})
        ids = [str(m) for m in (st.get("initiating_messages") or [])]
        out["goals"] = goals(d, track, n, list(st.get("working_on") or ids),
                             st.get("goal"), st.get("acceptance"))
        out.update(source="live", focus=card["focus"], summary=card["summary"],
                   started_by=_starters(d, n, ids), sent=rec_lib.sent_from_transcript(path),
                   cost_usd=card["cost_usd"], turns=card["turns"])
        fu = _followups(d, n, started, None, True)
    else:
        cost = core_wakes.cost_of(w["meta"]) or {}
        out.update(cost_usd=cost.get("usd"), turns=cost.get("turns"))
        ended = None
        if w["meta"] and w["meta"].get("end"):
            try:
                ended = dt.datetime.fromtimestamp(float(w["meta"]["end"]), dt.timezone.utc)
            except (TypeError, ValueError):
                ended = None
        r = rec_lib.read_record(path.parent)
        if r is not None:
            ended = parse_when(r.get("ended_at") or "") or ended
            if r.get("sleep_summary"):
                summary = {"label": "sleep summary", "text": r["sleep_summary"], "at": ended}
            elif r.get("summary"):
                summary = {"label": "last summary", "text": r["summary"]["text"],
                           "at": parse_when(r["summary"].get("at") or "")}
            else:
                summary = None
            out["goals"] = goals(d, track, n, list(r.get("working_on") or r.get("initiating_messages") or []),
                                 r.get("goal"), r.get("acceptance"))
            out.update(source="record", focus=r.get("focus"), summary=summary,
                       started_by=_starters(d, n, [str(m) for m in r.get("initiating_messages") or []]),
                       sent=[x for x in r.get("sent") or [] if isinstance(x, dict)])
        else:
            out["focus"] = inst.transcript_last_focus(path) or None
        # A wake still running that is not the instance's current one has no end yet.
        fu = _followups(d, n, started, ended, ended is None)
    out["followups"], out["followups_open"], out["followups_blocked"] = fu
    return out
