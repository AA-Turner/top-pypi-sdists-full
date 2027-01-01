# @scry.entry
# id: code.answer-routing-asks~2f4219d7
# kind: code
# status: active
# weight: 0.6
# tags: ["topic:answer-routing", "answer-routing", "topic:asks", "asks", "topic:questions", "questions", "scope:dashboard", "dashboard"]
# summary: >
#   Says which asks are answer routing forks (the "Deliver your answer to question N" asks the dashboard
#   starts by itself) and lists the forks of one question. A job-store record is one when it holds
#   answer_questions; an ask ledger row when it holds answer_questions or source "answer-routing". A ledger
#   row written before rows carried a source is classified by its title, and only such a row. The forks are
#   left out of the Asks list and its counts, the voice ask page and the Overseer's ask list, and are shown
#   under the question they deliver and under the Asks page's "Answer routing" filter (question 1124, hk).
#   Also: routing fork, hidden asks, is_routing_job, is_routing_row, forks_for, source field.
# rationale: >
#   The forks are machinery, not asks of the originator: about 15 of the asks on the voice page of one
#   night were forks. One predicate keeps every list agreeing on which they are.
# applies: >
#   listing asks anywhere, changing what a question's page shows about its delivery, adding a reader of
#   the ask job store or ask ledger
# seeded_questions:
#   - "Why is a Deliver your answer ask missing from the Asks list?"
#   - "How is an answer routing fork marked in the ask ledger?"
#   - "routing forks of a question"
# @scry.entry.end
"""Which asks are answer routing forks, and the forks of one question."""
from __future__ import annotations

import re
from typing import Iterable

#: The ``source`` of an ask ledger row written by a routing fork.
SOURCE = "answer-routing"

# Only for ledger rows written before they carried ``source``.
_OLD_TITLE = re.compile(r"Deliver your answers? to questions? (\d+(?:, \d+)*)")


def is_routing_job(job: dict) -> bool:
    """A record of the job store (voice_page._jobs): the router sets
    ``answer_questions`` on every fork it starts, and only on those."""
    return bool(job.get("answer_questions"))


def numbers_of(rec: dict) -> list[int]:
    """The question numbers a fork delivers; [] for any other record."""
    if rec.get("answer_questions"):
        return [int(n) for n in rec["answer_questions"]]
    if "source" in rec or rec.get("kind") != "ask":
        return []
    m = _OLD_TITLE.fullmatch(str(rec.get("text") or ""))
    return [int(n) for n in m.group(1).split(", ")] if m else []


def is_routing_row(row: dict) -> bool:
    """An ``ask`` line of the ask ledger."""
    return row.get("source") == SOURCE or bool(numbers_of(row))


def forks_for(n: int, jobs: Iterable[dict], rows: Iterable[dict]) -> list[dict]:
    """The routing forks of question ``n``, oldest first: {ask_id, status,
    result, started_at, finished_at, directives}. ``rows`` are the ledger's,
    which keep a finished fork; ``jobs`` the job store's, which also hold
    the running ones. The job store wins where both know a fork."""
    found: dict[str, dict] = {}
    for r in rows:
        if r.get("kind") == "ask" and n in numbers_of(r):
            found[r.get("ask_id") or ""] = {
                "ask_id": r.get("ask_id") or "", "status": r.get("status") or "",
                "result": r.get("result") or "", "started_at": r.get("started_at") or "",
                "finished_at": r.get("at") or "", "directives": list(r.get("directives") or [])}
    for j in jobs:
        if not is_routing_job(j) or n not in numbers_of(j):
            continue
        jid = j.get("job_id") or ""
        running = j.get("status") == "running"
        found[jid] = {
            "ask_id": jid, "status": j.get("status") or "",
            "result": "" if running else (j.get("result") or ""),
            "started_at": j.get("started_at") or "",
            "finished_at": j.get("finished_at") or "",
            "directives": list(j.get("directives") or (found.get(jid) or {}).get("directives") or [])}
    found.pop("", None)
    return sorted(found.values(), key=lambda f: (f["started_at"], f["ask_id"]))
