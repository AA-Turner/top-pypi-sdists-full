# @scry.entry
# id: code.voice-answer-check-log~bd2593d1
# kind: code
# status: active
# weight: 0.6
# tags: ["topic:voice", "voice", "topic:question-registry", "question-registry",
#        "scope:dashboard", "dashboard", "already-answered", "answer-check-log",
#        "topic:measurement", "measurement"]
# summary: >
#   The log of the already-answered check (unit U3 of
#   design.check-already-answered~e96be37c): one row per
#   check_already_answered call in
#   agent/runtime/state/answer-check-log.jsonl with time, call (voice
#   session or typed-line id), question number or null, claim, outcome and
#   seconds from the call to the result. The outcome is recorded,
#   said-not-recorded or not-found from the first words of the result,
#   unlabelled for any other result, error for a call or ask that failed,
#   was cancelled or did not finish. A write failure never fails the check.
#   No answer text and no spoken lines are stored. Also: answer check log,
#   check outcomes, seconds from claim to result, already answered
#   measurement, one row per check, REFLECT_ANSWER_CHECK_LOG_FILE.
# rationale: >
#   The check's four measures need a log; without it a check sent through
#   the tool cannot be told from any other ask without reading it.
# applies: >
#   measuring the already-answered check, reading
#   answer-check-log.jsonl, changing what a check row holds, changing how
#   an ask job ends
# seeded_questions:
#   - "Where is the already-answered check logged?"
#   - "answer-check-log.jsonl outcome seconds"
#   - "How often did check_already_answered find a recorded answer?"
# depends_on:
#   - "design.check-already-answered~e96be37c"
# @scry.entry.end
"""One log row for each ``check_already_answered`` call.

The check writes a row itself when it has the result at once; for a check
that starts an ask, the row's fields ride on the job record (key
``answer_check``) and ``job_ended`` writes it when the job ends.
"""
from __future__ import annotations

import json
import logging
import os
import re
import time
from pathlib import Path
from typing import Optional

_log = logging.getLogger(__name__)

LOG_NAME = "answer-check-log.jsonl"
JOB_KEY = "answer_check"

_OPENINGS = (("recorded:", "recorded"),
             ("said, not recorded:", "said-not-recorded"),
             ("not found:", "not-found"))
_LEADING_MARKUP = re.compile(r"^[\s*_>#`\"'-]+")


def log_file(root: Optional[Path]) -> Path:
    """The log. REFLECT_ANSWER_CHECK_LOG_FILE overrides it (tests); a
    dashboard process that does not own the live state writes a private
    copy, like the ask ledger (voice_state.path)."""
    override = os.environ.get("REFLECT_ANSWER_CHECK_LOG_FILE")
    if override:
        return Path(override)
    if root is None:
        from agent.lib.root import resolve_project_root  # noqa: PLC0415
        root = resolve_project_root()
    live = Path(root) / "agent" / "runtime" / "state" / LOG_NAME
    try:
        from agent.dashboard import voice_state  # noqa: PLC0415
        return voice_state.path(live)
    except Exception:  # noqa: BLE001
        return live


def outcome_of(result: object) -> str:
    """The outcome named by the first words of a check's result."""
    head = _LEADING_MARKUP.sub("", str(result or "")).lower()
    # "**Recorded**: yes" reads as "recorded:".
    head = head[:60].replace("*", "").replace("_", "")
    for opening, name in _OPENINGS:
        if head.startswith(opening):
            return name
    return "unlabelled"


def pending(at: float, call: str, question: Optional[int], claim: str,
            root: Optional[Path]) -> dict:
    """What a job record carries until its row can be written."""
    return {"at": at, "call": call, "question": question, "claim": claim,
            "root": str(root) if root is not None else None}


def write(entry: dict, outcome: str, now: Optional[float] = None) -> None:
    """Append one row. Never raises: the log must not fail a check."""
    try:
        now = time.time() if now is None else now
        at = float(entry.get("at") or now)
        row = {"ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(at)),
               "call": entry.get("call") or "",
               "question": entry.get("question"),
               "claim": entry.get("claim") or "",
               "outcome": outcome,
               "seconds": round(max(0.0, now - at), 3)}
        root = entry.get("root")
        path = log_file(Path(root) if root else None)
        path.parent.mkdir(parents=True, exist_ok=True)
        line = (json.dumps(row, ensure_ascii=False) + "\n").encode("utf-8")
        fd = os.open(path, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o644)
        try:
            os.write(fd, line)
        finally:
            os.close(fd)
    except Exception as exc:  # noqa: BLE001
        _log.warning("answer check log not written: %s", type(exc).__name__)


def job_ended(job: dict) -> None:
    """Write the row of a check's ask, once, however the job ended."""
    entry = job.get(JOB_KEY) if isinstance(job, dict) else None
    if not isinstance(entry, dict) or entry.get("logged"):
        return
    entry["logged"] = True
    status = job.get("status")
    write(entry, outcome_of(job.get("result")) if status == "done" else "error")
