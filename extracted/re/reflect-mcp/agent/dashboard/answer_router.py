# @scry.entry
# id: code.answer-fork-runner~a19a5bab
# kind: code
# status: active
# weight: 0.85
# tags: ["scope:dashboard", "dashboard", "topic:question-registry",
#        "question-registry", "topic:answer-delivery", "answer-delivery",
#        "question-848", "fork", "ask-fork", "answer-routing"]
# summary: >
#   The dashboard's answer fork runner (question 848, fh, step 3). Every 5
#   seconds tick() asks the registry which answers are still undelivered
#   and due, claims up to five of them under the registry lock, and starts
#   one reflect fork (an ask with no call) whose message is build_text():
#   each question, its options, the originator's answer exactly as given,
#   the tracks that care, and the three ways to settle it (a directive
#   sent with --question, a no-action note, or a clarifying question).
#   on_job_done() closes the claims when the fork ends: an answer still
#   undelivered is a failed try. One routing fork runs at a time, one
#   answer never has two forks, and the day's cap is checked before a
#   start. Also: answer router, answer routing fork, ANSWER ROUTING,
#   dashboard tap with no ask running, route an answer, tick, loop,
#   create_answer_job, fork per answer.
# rationale: >
#   On 2026-12-24 about 25 answers were tapped on the dashboard with no
#   fork running and reached no track. The originator chose (848 fh) that
#   a reflect fork writes each directive from the answer itself.
# applies: >
#   changing what the answer routing fork is told, changing when it
#   starts, debugging an answer that got no directive, restarting the
#   dashboard after this landed
# seeded_questions:
#   - "What starts a fork when I tap an answer on the dashboard?"
#   - "What is the answer routing fork told to do?"
#   - "Why did an answer get no directive?"
#   - "answer router tick loop dashboard"
# depends_on:
#   - "code.question-delivery-sweep~871c1e7d"
#   - "code.question-delivery-state~a3ef4ccb"
# @scry.entry.end
"""The dashboard's answer fork runner (question 848, option fh, step 3)."""
from __future__ import annotations

import asyncio
import logging
import os
from typing import Callable, Optional

from agent.lib import question_delivery as QD
from agent.lib import question_delivery_sweep as QS
from agent.lib import questions as Q

_log = logging.getLogger(__name__)
POLL_S = 5.0

HEAD = """[ANSWER ROUTING]
The originator answered the question(s) below, and no session has acted \
on the answer: no directive and no note is recorded against it. Nobody is \
on a call and nobody reads your reply aloud. Your one job is to get each \
answer to the work it decides.

Write the product and entity name as 'reflect', all lowercase.

For each question below:

1. Read the answer exactly as given. An option letter means that \
option's text, word for word. Free text is the originator's own words: \
quote them in the directive, and act on what they say even when it fits \
none of the options.

2. Check that the directive has not been sent already: search the tracks' \
inboxes and followups for the question's number (for example `grep -rl \
"question <N>" agent/runtime/tracks/*/inbox agent/runtime/tracks/*/followup \
agent/runtime/tracks/*/.instances/*/followup`). If it was sent, do not \
send a second one. Run `reflect question delivered <N> --no-action \
"already sent: <file name>"`.

3. If the answer decides work for a track, send that track one directive \
that a track with none of this conversation can act on: the goal and the \
why, the question and its context, the chosen option's full text or the \
originator's words in quotes, what to build or do, and the callback. Send \
it with

    reflect track send <track> "<directive>" --kind request \
--subject "<subject>" --summary "<1 to 3 sentences>" --question <N>

`--question <N>` is what records the answer as delivered; a directive \
sent without it leaves the answer undelivered. Send one to every track \
listed under "Cares". Add a track only when the answer calls for one. \
When no track is listed, choose it from the question, its context and \
the page.

4. If nobody has to act (the chosen option is to hold, leave or drop \
it, or the answer records a preference that no track has to build), run \
`reflect question delivered <N> --no-action "<why, in a sentence>"`.

5. If the answer is not an answer (a question back, "?", or words you \
cannot act on), do not guess. Mint one clarifying question with \
`reflect question mint` (pass the same `--cares`), then run `reflect \
question delivered <N> --clarification "asked question <M>: <the \
question>"`.

Do not answer any open question yourself, do not start other work, and \
do not restart anything. End with one line per question: its number and \
what you recorded.
"""


def _root():
    return os.environ.get("REFLECT_ASK_QUESTIONS_ROOT") or None


def _poser(by: dict) -> str:
    if by.get("track"):
        return f"track {by['track']}"
    if by.get("ask_id"):
        return f"ask {by['ask_id']}"
    return by.get("kind") or "unknown"


def question_text(v: dict, d: dict) -> str:
    """One question as the fork reads it."""
    ans = v["answers"][-1]
    lines = [f"### Question {v['n']}",
             f"Posed {v.get('ts')} by {_poser(v.get('by') or {})}.",
             f"Question: {v.get('q')}"]
    if v.get("context"):
        lines.append(f"Context: {v['context']}")
    if v.get("options"):
        lines.append("Options:")
        lines += [f"- {o['key']}: {o['label']}"
                  + ("  (reflect's recommendation)" if o["key"] == v.get("rec")
                     else "") for o in v["options"]]
    lines.append(f"The originator's answer, recorded {ans.get('ts')} via "
                 f"{ans.get('via') or 'unstated'}: {Q._answer_text(v, ans)}")
    if ans.get("note"):
        lines.append(f"Note kept with the answer: {ans['note']}")
    lines.append("Cares: " + (", ".join(v.get("cares") or [])
                              or "no track listed"))
    if d.get("reached"):
        lines.append("Already sent to: " + ", ".join(d["reached"])
                     + ". Still owed: " + (", ".join(d.get("owed") or [])
                                           or "nothing"))
    if d.get("attempts"):
        lines.append(f"An earlier fork (try {d['attempts']}) ended without "
                     "a directive or a note for this answer.")
    return "\n".join(lines)


def build_text(rows: list[tuple[dict, dict]]) -> str:
    """The fork's whole message for these (view, delivery state) rows."""
    return HEAD + "\n" + "\n\n".join(question_text(v, d) for v, d in rows) + "\n"


def title_of(ns: list[int]) -> str:
    nums = ", ".join(str(n) for n in ns)
    return ("Deliver your answer to question " if len(ns) == 1
            else "Deliver your answers to questions ") + nums


def tick(create_job: Callable[[str, list[int], str], str], *,
         busy: Optional[Callable[[], bool]] = None, root=None,
         now: float | None = None) -> dict:
    """One round. ``create_job(message, numbers, title)`` starts the fork
    and returns its ask id. Returns {started, questions, skipped}."""
    out: dict = {"started": None, "questions": [], "skipped": None}
    if busy is not None and busy():
        out["skipped"] = "a routing fork is running"
        return out
    QD.ensure_epoch(root, now)
    due = QS.due_for_fork(root, now)[:QS.FORK_BATCH]
    if not due:
        return out
    if QS.fork_budget(root, now) < 1:
        out["skipped"] = "the day's fork cap is used up"
        return out
    ns = QS.claim_fork([v["n"] for v in due], root=root, now=now)
    if not ns:
        return out
    since = QD.epoch(root)
    rows = [(v, QD.state(v, since=since, now=now)) for v in due if v["n"] in ns]
    QS.fork_budget(root, now, take=1)
    try:
        ask_id = create_job(build_text(rows), ns, title_of(ns))
    except Exception as exc:  # noqa: BLE001
        QS.end_fork(ns, error=f"the fork did not start: "
                    f"{type(exc).__name__}: {exc}", root=root, now=now)
        out["skipped"] = f"the fork did not start: {exc}"
        return out
    QS.bind_fork(ns, ask_id, root=root)
    out.update(started=ask_id, questions=ns)
    return out


def on_job_done(job: dict, *, root=None, now: float | None = None) -> dict:
    """Close the claims of a routing fork that ended. Never raises."""
    ns = [int(n) for n in job.get("answer_questions") or []]
    if not ns:
        return {}
    try:
        status = job.get("status")
        err = (None if status == "done"
               else f"the fork ended with status {status}")
        return QS.end_fork(ns, error=err, root=root or _root(), now=now)
    except Exception:  # noqa: BLE001
        _log.exception("answer router: claims of ask %s not closed",
                       job.get("job_id"))
        return {}


async def loop(create_job: Callable[[str, list[int], str], str],
               busy: Callable[[], bool], poll_s: float = POLL_S) -> None:
    """Run tick() every ``poll_s`` seconds for as long as the dashboard
    runs. The registry read is off the event loop."""
    while True:
        await asyncio.sleep(poll_s)
        try:
            res = await asyncio.to_thread(tick, create_job, busy=busy,
                                          root=_root())
            if res.get("started"):
                _log.info("answer router: ask %s routes questions %s",
                          res["started"], res["questions"])
            elif res.get("skipped") and "cap" in res["skipped"]:
                _log.warning("answer router: %s", res["skipped"])
        except asyncio.CancelledError:
            raise
        except Exception:  # noqa: BLE001
            _log.exception("answer router: round failed")
