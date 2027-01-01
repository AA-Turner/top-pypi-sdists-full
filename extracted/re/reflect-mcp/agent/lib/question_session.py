# @scry.entry
# id: code.question-session-notices~826f4383
# kind: code
# status: active
# weight: 0.6
# tags: ["scope:runtime", "runtime", "topic:question-registry", "question-registry", "control-session", "B6", "topic:hooks", "hooks"]
# summary: >
#   What a control session is told between turns about its own questions (B6):
#   answers given elsewhere since its last prompt, read from the registry through
#   agent/lib/questions.py with a per-session cursor in
#   agent/runtime/state/question-cursors/, and a flag that its last reply held a
#   question block with no registry number. Also: answered elsewhere, question
#   cursor, question-session, UserPromptSubmit notice, reply lint flag,
#   CLAUDE_CODE_SESSION_ID, notice, record_reply, reply_text, safe_id.
# rationale: >
#   A control session that minted a question never heard an answer given by voice,
#   email or the dashboard, so it asked again (design.question-registry~9b310be9
#   section 8, step 4).
# applies: >
#   changing what a control session hears about answers, changing the cursor format, changing the unregistered-question notice
# seeded_questions:
#   - "How does a control session learn an answer was given elsewhere?"
#   - "question-cursors file format"
#   - "Where is the control session's last-seen answer position kept?"
# implements:
#   - "design.question-registry~9b310be9"
# @scry.entry.end
"""What a control session is told between turns about its own questions.

Two notices, both shown by the UserPromptSubmit hook
(agent/runtime/hooks/question-answers-injector.py):

- a question this session posed was answered somewhere else (voice, email,
  the dashboard) since the session's last prompt;
- the session's last reply held a lettered question block that is not in
  the registry (found by the Stop hook, agent/runtime/hooks/
  question-reply-lint.py, which never blocks a turn).

The registry is read only through agent.lib.questions. The per-session
cursor and the lint flag live in agent/runtime/state/question-cursors/,
never in the log. Every function here may raise; the hook scripts catch
everything and exit 0.
"""
from __future__ import annotations

import json
import os
import re
import tempfile
from pathlib import Path

from agent.lib import question_lint as L
from agent.lib import questions as Q

LINT_NOTICE = ("Your last reply asked a question that is not in the "
               "registry; mint it with `reflect question mint`.")
MAX_LINES = 8
_SAFE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,127}$")


def safe_id(session_id) -> str | None:
    """The session id as a file stem, or None when it is not usable."""
    s = str(session_id or "").strip()
    return s if _SAFE.match(s) and ".." not in s else None


def cursor_dir(root=None) -> Path:
    return Q.main_root(root) / "agent" / "runtime" / "state" / "question-cursors"


def _read(path: Path) -> dict:
    try:
        d = json.loads(path.read_text())
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def _write(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=str(path.parent), suffix=".tmp")
    try:
        with os.fdopen(fd, "w") as f:
            json.dump(data, f)
        os.replace(tmp, path)
    except Exception:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def _answer_line(n: int, doc: dict, ans: dict) -> str:
    keys = [k for k in ans.get("keys") or [] if k]
    labels = []
    for k in keys:
        for o in doc.get("options") or []:
            if o.get("key") == k and o.get("label"):
                labels.append(o["label"])
    text = (ans.get("text") or "").strip()
    given = ",".join(keys) if keys else f'"{text}"'
    detail = "; ".join(labels) if labels else (text if keys and text else "")
    via = f" via {ans['via']}" if ans.get("via") else ""
    return f"{n} = {given}" + (f" ({detail})" if detail else "") + via + "."


def answered_lines(session_id: str, seen: dict, root=None) -> tuple[list[str], dict]:
    """Lines for the answers this session has not been told about, and the
    updated ``seen`` map (question number -> answers already counted)."""
    got = Q.list_questions("all", poser=session_id, root=root)
    seen = dict(seen)
    lines: list[str] = []
    for doc in sorted(got["questions"], key=lambda d: d["n"]):
        answers = doc.get("answers") or []
        n = str(doc["n"])
        have = int(seen.get(n, 0))
        if len(answers) <= have:
            continue
        seen[n] = len(answers)
        fresh = [a for a in answers[have:]
                 if (a.get("by") or {}).get("session") != session_id]
        if fresh:
            lines.append(_answer_line(doc["n"], doc, fresh[-1]))
    return lines, seen


def notice(session_id, root=None) -> str:
    """The text for this session's next prompt: answers given elsewhere,
    then the lint flag. Empty when there is nothing. Advances the cursor
    only after the notice was computed."""
    sid = safe_id(session_id)
    if sid is None:
        return ""
    path = cursor_dir(root) / f"{sid}.json"
    cur = _read(path)
    parts: list[str] = []
    lines, seen = answered_lines(sid, cur.get("seen") or {}, root)
    if lines:
        shown = lines[:MAX_LINES]
        if len(lines) > MAX_LINES:
            shown.append(f"...and {len(lines) - MAX_LINES} more.")
        parts.append("Answered elsewhere since your last turn: "
                     + " ".join(shown) if len(shown) == 1 else
                     "Answered elsewhere since your last turn:\n"
                     + "\n".join(shown))
    if cur.get("lint"):
        parts.append(LINT_NOTICE)
    # No file for a session that has nothing to remember.
    new = {"seen": seen}
    if seen != (cur.get("seen") or {}) or cur.get("lint"):
        _write(path, new)
    return "\n".join(parts) + ("\n" if parts else "")


def reply_text(payload: dict) -> str:
    """The session's last reply: from the hook payload, else from the end
    of the transcript (the assistant text since the last user message)."""
    t = payload.get("last_assistant_message")
    if isinstance(t, str) and t.strip():
        return t
    tp = payload.get("transcript_path")
    if not tp:
        return ""
    chunks: list[str] = []
    with open(tp, "rb") as f:
        f.seek(0, 2)
        size = f.tell()
        f.seek(max(0, size - 400_000))
        raw = f.read().decode("utf-8", "replace")
    for line in raw.splitlines():
        try:
            row = json.loads(line)
        except ValueError:
            continue
        msg = row.get("message") if isinstance(row, dict) else None
        if not isinstance(msg, dict) or row.get("isSidechain"):
            continue
        if msg.get("role") == "user" and row.get("type") == "user":
            c = msg.get("content")
            if isinstance(c, str) or any(
                    isinstance(b, dict) and b.get("type") == "text" for b in c or []):
                chunks = []
        elif msg.get("role") == "assistant":
            for b in msg.get("content") or []:
                if isinstance(b, dict) and b.get("type") == "text":
                    chunks.append(b.get("text") or "")
    return "\n".join(chunks)


def record_reply(session_id, text: str, root=None) -> bool:
    """Set or clear this session's lint flag from its last reply. True
    when the reply holds a question block with no registry number."""
    sid = safe_id(session_id)
    if sid is None:
        return False
    res = L.lint(text, root=root)
    bad = [v for v in res["violations"]
           if v["code"] in ("no_number", "unknown_number")]
    path = cursor_dir(root) / f"{sid}.json"
    cur = _read(path)
    if bool(cur.get("lint")) != bool(bad):
        cur["lint"] = [L.describe(v) for v in bad[:3]] or None
        if not cur["lint"]:
            cur.pop("lint")
        cur.setdefault("seen", {})
        _write(path, cur)
    return bool(bad)


# --------------------------------------------------------------------
# "Answered since your last turn" for a running ask and the reflect chat
# (question 848, step 5)
# --------------------------------------------------------------------
SINCE_FOOT = (
    "An answer marked NOT delivered has no directive yet. If it is yours "
    "to act on, send its directive with `reflect track send <track> "
    "\"<directive>\" --kind request --question <N>`; if nobody has to "
    "act, run `reflect question delivered <N> --no-action \"<why>\"`. Do "
    "not send a second directive for an answer marked delivered.")


def answered_since(key, *, default_since: str | None = None,
                   own_ask: str | None = None, own_session: str | None = None,
                   root=None, now: float | None = None) -> str:
    """The "Answered since your last turn" block for the reader ``key``
    (``ask-<id>`` or ``chat-<session>``), or "" when nothing was answered.

    Every answer recorded after the reader's cursor is listed, whoever
    posed the question, except the answers the reader recorded itself
    (``own_ask``, ``own_session``). Each line says whether the answer was
    delivered. A reader with no cursor starts at ``default_since`` (an
    ask: the time it began), or now. The cursor is the newest answer time
    shown and the numbers shown at that second, so an answer recorded in
    the same second as the last one is not skipped."""
    from agent.lib import question_delivery as QD  # noqa: PLC0415
    kid = safe_id(key)
    if kid is None:
        return ""
    path = cursor_dir(root) / f"{kid}.json"
    cur = _read(path)
    since = str(cur.get("through") or default_since or QD.iso_of(now))[:20]
    seen = set(cur.get("seen") or []) if cur.get("through") else set()
    rows = []
    for v in Q.list_questions("answered", root=root)["questions"]:
        ans = v["answers"][-1]
        ts = str(ans.get("ts") or "")
        if ts < since or (ts == since and v["n"] in seen):
            continue
        by = ans.get("by") or {}
        mine = ((own_ask and by.get("ask_id") == own_ask)
                or (own_session and by.get("session") == own_session))
        rows.append((ts, v["n"], v, ans, bool(mine)))
    rows.sort(key=lambda r: (r[0], r[1]))
    if not cur.get("through") and not default_since:
        # A reader that begins now has heard nothing and is owed nothing:
        # what was answered up to this second is on the page it starts from.
        seen, rows = {r[1] for r in rows}, []
    if rows:
        last = rows[-1][0]
        new = {"through": last,
               "seen": sorted({r[1] for r in rows if r[0] == last}
                              | (seen if last == since else set()))}
    else:
        new = {"through": since, "seen": sorted(seen)}
    if new != {"through": cur.get("through"), "seen": cur.get("seen") or []}:
        _write(path, new)
    shown = [r for r in rows if not r[4]]
    if not shown:
        return ""
    lines = [_answer_line(n, v, ans).rstrip(".") + "; "
             + QD.describe(v.get("delivery") or {}) + "."
             for _, n, v, ans, _ in shown[:MAX_LINES]]
    if len(shown) > MAX_LINES:
        lines.append(f"...and {len(shown) - MAX_LINES} more "
                     "(`reflect question list --state answered`).")
    return ("Answered since your last turn (question = answer; delivery):\n"
            + "\n".join(lines) + "\n" + SINCE_FOOT + "\n\n")
