# @scry.entry
# id: code.inbox-answers-record~6ab7ebbb
# kind: code
# status: active
# weight: 0.7
# tags: ["topic:inbox", "inbox", "topic:question-registry", "question-registry",
#        "topic:inbox-reply-answers", "inbox-reply-answers", "scope:runtime", "runtime"]
# summary: >
#   Unit U4 of design.inbox-reply-answers: what the reply pass does with a
#   stamped reply that reads as answer letters. Records each gated answer in
#   the question registry (via="inbox-reply", the reply id as the note, no
#   wait), so the decision message goes to the replied-to track as an
#   addendum to the reply. Sends the originator one message, from that
#   track, when a token was not recorded (names no open question, or one
#   the reply is not linked to) or disagrees with an answer already recorded
#   from an earlier reply. Also: record inbox answers, letters mode,
#   not recorded message, later reply disagrees, already_answered second
#   writer, one record.
# rationale: >
#   An answer typed into an inbox reply waited for a wake to record it, and
#   a wake that died on a rate limit lost it.
# applies: >
#   changing what the reply pass records or sends, debugging a reply that
#   was not recorded, building the prose unit (U5)
# seeded_questions:
#   - "How is an inbox reply's letter answer recorded?"
#   - "Why was my typed reply not recorded?"
#   - "inbox answers record letters disagree message"
# implements:
#   - "design.inbox-reply-answers~8d930f4b#U4"
# @scry.entry.end
"""Record what the reply pass read, and tell the originator what it did
not record. Design sections 5 to 7; the gate is in inbox_answers."""
from __future__ import annotations

import datetime as _dt
from pathlib import Path

from agent.lib import questions as Q

VIA = "inbox-reply"


def record(root: Path, records: list[dict], reply_id: str,
           track: str, text: str | None = None) -> tuple[list[dict], list[dict]]:
    """Record ``records`` (``{n, keys}``) from the reply ``reply_id`` sent
    to ``track``. Returns ``(recorded, refused)``. A question this same
    reply already recorded (a retried pass) counts as recorded; one that
    another writer answered first is refused and left as it is. ``text``
    (a prose reply) is kept with the letter."""
    recorded: list[dict] = []
    refused: list[dict] = []
    for rec in records:
        out = Q.answer(n=rec["n"], keys=rec["keys"], via=VIA,
                       note=f"reply {reply_id}", text=text,
                       reply={"id": reply_id, "track": track}, root=root)
        if out["answered"]:
            recorded.append(rec)
            continue
        view = Q.show(n=rec["n"], root=root).get("question") or {}
        last = (view.get("answers") or [{}])[-1]
        if (last.get("reply") or {}).get("id") == reply_id:
            recorded.append(rec)
        else:
            reason = (out["rejected"] or out["unresolved"] or [{}])[0]
            refused.append({"n": rec["n"], "keys": rec["keys"],
                            "reason": reason.get("reason") or "refused"})
    return recorded, refused


def recorded_by(root: Path, tokens: str, reply_id: str) -> list[dict]:
    """``{n, keys}`` of answered questions this same reply recorded that a
    token of it named: what a retried pass no longer sees as open."""
    res = Q.answer(tokens, dry_run=True, root=root)
    out: list[dict] = []
    for miss in res["unresolved"]:
        holder = miss.get("last_holder") or {}
        if holder.get("state") != "answered":
            continue
        view = Q.show(n=holder["n"], root=root).get("question") or {}
        last = (view.get("answers") or [{}])[-1]
        if (last.get("reply") or {}).get("id") == reply_id:
            out.append({"n": view["n"], "keys": last.get("keys") or []})
    return out


def not_held(root: Path, tokens: str) -> list[str]:
    """Tokens of a reply that no open question holds."""
    res = Q.answer(tokens, dry_run=True, root=root)
    return [u["token"] for u in res["unresolved"] if u["token"] != "?"]


def disagreements(root: Path, tokens: str, reply_id: str,
                  since: _dt.datetime, when) -> list[dict]:
    """Letters of this reply that last named a question already answered
    from an earlier reply with other letters: ``[{token, view}]``.
    ``when`` parses a registry time."""
    res = Q.answer(tokens, dry_run=True, root=root)
    out: list[dict] = []
    for miss in res["unresolved"]:
        holder = miss.get("last_holder") or {}
        if holder.get("state") != "answered":
            continue
        view = Q.show(n=holder["n"], root=root).get("question") or {}
        last = (view.get("answers") or [{}])[-1]
        first = last.get("reply") or {}
        answered = when(last.get("ts"))
        if (not first or first.get("id") == reply_id or not answered
                or answered < since
                or miss["token"] in (last.get("keys") or [])
                or miss["token"] not in [o["key"] for o in view["options"]]):
            continue
        out.append({"token": miss["token"], "view": view})
    return out


def _label(view: dict, key: str) -> str:
    return next((o["label"] for o in view["options"] if o["key"] == key), "")


def message(words: str, recorded: list[dict], missed: list[str],
            unlinked: list[dict], differs: list[dict],
            root: Path) -> tuple[str, str, str] | None:
    """(subject, summary, body) of the one message about a reply, or None
    when everything in it was recorded."""
    if not (missed or unlinked or differs):
        return None
    lines = [f'Your reply: "{words}"', ""]
    for rec in recorded:
        lines.append(f"Recorded: question {rec['n']}, "
                     f"{', '.join(rec['keys'])}.")
    for diff in differs:
        view, key = diff["view"], diff["token"]
        held = (view["answers"][-1].get("keys") or [])
        had = ", ".join(f"{k} ({_label(view, k)})" for k in held)
        lines.append(
            f"Not changed: question {view['n']} already holds {had} from "
            f"your earlier reply, and this one says {key} "
            f"({_label(view, key)}). To change it, say: change question "
            f"{view['n']} to {key}.")
    if missed:
        lines.append("Not recorded, because no open question holds it: "
                     + ", ".join(missed) + ".")
    for item in unlinked:
        view = Q.show(n=item["n"], root=root)["question"]
        lines += ["", f"Not recorded, because nothing links your reply to "
                  f"question {item['n']}: {', '.join(item['keys'])}. If you "
                  "meant it, reply with the letters again, in reply to this "
                  "message.", "", Q.render_block(view).rstrip()]
    numbers = ([d["view"]["n"] for d in differs]
               + [u["n"] for u in unlinked])
    about = f" (question {numbers[0]})" if numbers else ""
    subject = f"Part of your reply was not recorded{about}"
    said = words if len(words) <= 120 else words[:117] + "..."
    summary = (f'Your reply "{said}" was not recorded in full{about}. '
               "Nothing else is needed unless you meant an answer.")
    return subject[:120], summary[:500], "\n".join(lines) + "\n"


def tell(tracks_dir: Path, track: str, reply_id: str,
         text: tuple[str, str, str]) -> str:
    """Send ``text`` to the originator from the track the reply went to.
    Returns the message's file name; raises when the send is refused."""
    from agent.cli.ops.track import send_to_track  # noqa: PLC0415
    subject, summary, body = text
    send = dict(tracks_dir=tracks_dir, sender=track, kind="report",
                subject=subject, summary=summary, question=False)
    res = send_to_track("originator", body, in_reply_to=reply_id or None,
                        **send)
    if not res.get("ok"):
        res = send_to_track("originator", body, **send)
    if not res.get("ok"):
        raise RuntimeError(str(res.get("message") or res.get("violations")))
    return Path(res.get("inbox_path") or "").name
