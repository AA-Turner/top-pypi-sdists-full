# @scry.entry
# id: code.summary-attempt~0037a28d
# kind: code
# status: active
# weight: 0.7
# tags: ["topic:voice", "voice", "topic:running-context", "running-context", "topic:summary-writer", "summary-writer", "scope:dashboard", "dashboard", "model-switch", "sonnet", "R6"]
# summary: >
#   The attempt function of the running context summary writer (units R6, R17): attempt(item,
#   summarize) makes the one checked call for a thing (a segment through summarize_segment, a voice
#   call through R12's function) and retries a wrong reply once, telling it what failed. A thing
#   whose attempt and retry are both wrong has failed; after two things in a row one call tries
#   claude-sonnet-5-5 and the switch is written only if it answers, else switch_failed. Two failed
#   things in a row on Sonnet write "degraded": true and stop the calls. A switch one thing alone
#   made is written back once. At most 3 calls an attempt. Also: attempt, failed_things,
#   read_state, switch to Sonnet 5.5, switch_failed, switch_undone, retry once, degraded flag,
#   ask-summary-model.json, ask-summary-checks.jsonl, send_originator, S2-2.
# rationale: >
#   A summary model that keeps failing the code checks leaves the page on plain lines; the switch
#   replaces it once without a person, and the degraded stop keeps a second failing model from
#   being called for every segment.
# applies: >
#   building the summary runner (R7) or the call summary (R12), changing the retry or the switch
#   rule, clearing a degraded writer, reading a switch line in ask-summary-checks.jsonl
# seeded_questions:
#   - "When does the summary writer switch to Sonnet 5.5?"
#   - "Does R17 switch a qwen model to Claude? (no: switch_failed, addendum d76ec048)"
#   - "What does degraded mean in ask-summary-model.json?"
#   - "Which function does the summary runner call for a segment?"
#   - "summary attempt retry wrong count switch"
# depends_on:
#   - "design.running-context-page-final~5c45e304"
#   - "code.running-summary-writer~89ace7ad"
# @scry.entry.end
"""The attempt for one thing to summarize: the call, the one retry, the
count of ``wrong`` verdicts and the switch of model (unit R6).

``attempt(item, summarize)`` is what the runner (unit R7) calls for a
segment and what the call summary (unit R12) calls for a voice call. It
does not know what ``item`` is. ``summarize`` is the function that makes
one call for it, runs that thing's checks and appends one line to
``ask-summary-checks.jsonl``: ``running_summary.summarize_segment`` for a
segment. It is called as ``summarize(item, attempt=n, now=now, **kw)``,
reads the model from ``ask-summary-model.json`` itself, and returns a dict
with ``verdict`` (``ok``, ``wrong`` or ``error``) and ``model``. The retry
also gets ``failed``, the failed checks of the attempt (unit R17), and
``reply``, the text that failed them, when ``summarize`` returned it (R23).
The one call that tries a switch gets ``model``, the model to call.

One model file and one count serve segments and calls, so a model that
is failing is replaced for both. The count is of things, not verdicts: a
thing has failed when its attempt and its retry are both ``wrong``, and
two things in a row that failed are needed for a switch (R17).
"""

from __future__ import annotations

import json
import logging
import os
from pathlib import Path
from typing import Callable, Iterator, Optional

from agent.dashboard import running_summary as rs

FALLBACK_MODEL = "claude-sonnet-5-5"
FAILED_IN_A_ROW = 2      # things, each with a wrong attempt and a wrong retry
MAX_CALLS = 3            # the call, its one retry, one call that tries a switch
_CHUNK = 65536

_log = logging.getLogger(__name__)


# ---- the state file ----------------------------------------------------

def read_state(now: Optional[float] = None) -> dict:
    """``ask-summary-model.json`` as a dict. The file is made on first use
    (by unit R5's ``read_model``) with the pinned model."""
    model = rs.read_model(now)
    try:
        state = json.loads(rs.model_file().read_text(encoding="utf-8"))
        if isinstance(state, dict) and isinstance(state.get("model"), str):
            return state
    except (OSError, ValueError):
        pass
    return {"model": model, "since": rs._iso(now), "reason": "initial"}


def _write_state(state: dict) -> None:
    """Replace the state file in one rename, so a reader sees the old file
    or the new one."""
    path = rs.model_file()
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + f".{os.getpid()}.tmp")
    tmp.write_text(json.dumps(state, ensure_ascii=False) + "\n", encoding="utf-8")
    os.replace(tmp, path)


# ---- the count ---------------------------------------------------------

def _newest_first(path: Path) -> Iterator[dict]:
    """The lines of a JSON-lines file, newest first, read from the end a
    block at a time so a long log is not read whole."""
    try:
        f = open(path, "rb")
    except OSError:
        return
    with f:
        end = f.seek(0, os.SEEK_END)
        carry = b""
        while end > 0:
            start = max(0, end - _CHUNK)
            f.seek(start)
            parts = (f.read(end - start) + carry).split(b"\n")
            carry = parts.pop(0) if start > 0 else b""
            for raw in reversed(parts):
                if not raw.strip():
                    continue
                try:
                    line = json.loads(raw)
                except ValueError:
                    continue
                if isinstance(line, dict):
                    yield line
            end = start


def _thing_id(line: dict) -> str:
    return str(line.get("segment_id") or line.get("call_id") or line.get("id") or "")


def failed_things(state: Optional[dict] = None) -> list[list[dict]]:
    """The things that failed in a row on the current model, oldest first,
    at most two, each as the ``wrong`` lines of its attempt and its retry.
    A thing has failed when its retry (``attempt`` 2) is ``wrong``; a retry
    is made only after a wrong attempt. A voice call whose summary is
    refreshed is one thing however often it fails. Read from the end of
    ``ask-summary-checks.jsonl``: ``error`` lines and other models' lines
    are skipped, and an ``ok`` line, a line of a switch or a ``degraded``
    write, or a line from before the state file's ``since`` ends the run."""
    state = state or read_state()
    model, since = state["model"], str(state.get("since") or "")
    failed: dict[str, list[dict]] = {}
    for line in _newest_first(rs.checks_file()):
        verdict = line.get("verdict")
        if verdict in ("switch", "degraded", "switch_undone"):
            break
        if verdict not in ("ok", "wrong") or line.get("model") != model:
            continue
        if verdict == "ok" or (since and str(line.get("at") or since) < since):
            break
        thing, number = _thing_id(line), line.get("attempt")
        if number == 2 and thing not in failed and len(failed) < FAILED_IN_A_ROW:
            failed[thing] = [line]
        elif number == 1 and len(failed.get(thing, ())) == 1:
            failed[thing].insert(0, line)
        if (len(failed) == FAILED_IN_A_ROW
                and all(len(x) == 2 for x in failed.values())):
            break
    return list(failed.values())[::-1]


# ---- the switch and the message ----------------------------------------

def _send(subject: str, summary: str, body: str,
          tracks_dir: Optional[Path] = None) -> None:
    """One inbox message to the originator. Raises when it is refused."""
    from agent.cli.ops.track import send_to_track
    res = send_to_track("originator", body, tracks_dir=tracks_dir,
                        sender="reflect-worker", kind="report",
                        subject=subject, summary=summary)
    if not res.get("ok"):
        raise RuntimeError(f"send refused: {res.get('violations') or res}")


# The name ``attempt`` sends through when no ``send`` is passed. The test
# suite replaces it (tests/conftest.py), so no test mails the originator.
send_originator = _send


def _checks(line: dict) -> list[int]:
    return sorted({int(f["check"]) for f in line.get("failed") or []
                   if isinstance(f, dict) and "check" in f})


def _named(nums: list[int]) -> str:
    if not nums:
        return "a check"
    if len(nums) == 1:
        return f"check {nums[0]}"
    return "checks " + ", ".join(map(str, nums[:-1])) + f" and {nums[-1]}"


def _wrong_refs(run: list[dict]) -> list[dict]:
    return [{"id": _thing_id(x),
             "attempt": x.get("attempt"), "at": x.get("at"),
             "checks": _checks(x)} for x in run]


def _failed_lines(refs: list[dict]) -> str:
    return "\n".join(f"- `{r['id']}`, attempt {r['attempt']}: failed "
                     f"{_named(r['checks'])}" for r in refs)


def _tell(send: Optional[Callable], subject: str, summary: str, body: str) -> Optional[str]:
    """Send the one message; a failure to send is returned as text and
    logged, and never undoes what was written."""
    try:
        (send_originator if send is None else send)(subject, summary, body)
        return None
    except Exception as exc:  # noqa: BLE001
        _log.exception("summary writer: message to the originator failed")
        return f"{type(exc).__name__}: {exc}"[:300]


def _switch(state: dict, run: list[dict], now: Optional[float],
            send: Optional[Callable]) -> dict:
    """Write the switch, after the second model has answered (R17)."""
    old, at, refs = state["model"], rs._iso(now), _wrong_refs(run)
    new = {"model": FALLBACK_MODEL, "since": at, "reason": "two things failed in a row",
           "from": old, "wrong": refs}
    _write_state(new)
    checks = sorted({c for r in refs for c in r["checks"]})
    body = (
        f"# Summary writer switched from {old} to {FALLBACK_MODEL}\n\n"
        f"At {at} two summaries in a row from `{old}` failed a code check\n"
        "twice each (the attempt and its retry), and the second model\n"
        f"answered, so the writer of the running context summaries now calls\n"
        f"`{FALLBACK_MODEL}`.\n\n{_failed_lines(refs)}\n\n"
        "No wrong summary was shown; those segments show their plain lines.\n"
        "Nothing moves back by itself. The model is in\n"
        "`agent/runtime/state/ask-summary-model.json`, and each attempt is a\n"
        "line of `agent/runtime/state/ask-summary-checks.jsonl`. Nothing is\n"
        "needed from you.\n")
    err = _tell(send, f"Summary writer switched from {old} to {FALLBACK_MODEL}",
                (f"Two summaries in a row from {old} failed {_named(checks)}, so "
                 f"the running context summary writer now uses {FALLBACK_MODEL}. "
                 "Nothing is needed from you."), body)
    line = {"at": at, "verdict": "switch", "model": FALLBACK_MODEL, "from": old,
            "failed_checks": checks, "wrong": refs}
    if err:
        line["message_error"] = err
    rs._append(rs.checks_file(), line)
    return new


def _degrade(state: dict, run: list[dict], now: Optional[float],
             send: Optional[Callable]) -> dict:
    at, refs, model = rs._iso(now), _wrong_refs(run), state["model"]
    new = dict(state, degraded=True, degraded_at=at, degraded_wrong=refs)
    _write_state(new)
    checks = sorted({c for r in refs for c in r["checks"]})
    body = (
        f"# Summary writer is degraded: {model} also failed twice\n\n"
        f"At {at} two summaries in a row from `{model}` failed a code\n"
        "check, after the writer had already switched to it. There is no\n"
        "further model to switch to, so the writer has stopped calling a\n"
        "model: the page shows plain lines for every segment that has no\n"
        "summary yet.\n\n"
        f"{_failed_lines(refs)}\n\n"
        "This is `\"degraded\": true` in\n"
        "`agent/runtime/state/ask-summary-model.json`. The checks or the\n"
        "prompt need a look before it is cleared. To start the writer\n"
        "again, remove `degraded` from that file and set `since` to the\n"
        "current UTC time.\n")
    err = _tell(send, f"Summary writer is degraded: {model} also failed twice",
                (f"Two summaries in a row from {model} failed {_named(checks)} "
                 "after the switch. The summary writer has stopped calling a "
                 "model and the page shows plain lines. The checks or the "
                 "prompt need a look."), body)
    line = {"at": at, "verdict": "degraded", "model": model,
            "failed_checks": checks, "wrong": refs}
    if err:
        line["message_error"] = err
    rs._append(rs.checks_file(), line)
    return new


def _switch_failed(state: dict, run: list[dict], error: str,
                   now: Optional[float], send: Optional[Callable]) -> dict:
    """The second model did not answer: keep the first one, note it in the
    state file so no switch is tried again, and send the one message."""
    at, refs, model = rs._iso(now), _wrong_refs(run), state["model"]
    new = dict(state, switch_failed=True, switch_error=error,
               switch_failed_at=at)
    _write_state(new)
    checks = sorted({c for r in refs for c in r["checks"]})
    body = (
        f"# Summary writer could not switch to {FALLBACK_MODEL}\n\n"
        f"At {at} two summaries in a row from `{model}` failed a code check\n"
        f"twice each, and the second model, `{FALLBACK_MODEL}`, did not\n"
        f"answer: {error}\n\n{_failed_lines(refs)}\n\n"
        f"The writer goes on with `{model}` and tries no switch while\n"
        "`switch_failed` is set in\n"
        "`agent/runtime/state/ask-summary-model.json`. A segment that fails\n"
        "shows its plain lines. Which model is second is yours to name.\n")
    err = _tell(send, f"Summary writer: the second model {FALLBACK_MODEL} did not answer",
                (f"Two summaries in a row from {model} failed {_named(checks)} and "
                 f"{FALLBACK_MODEL} did not answer, so the writer stays on {model}. "
                 "Nothing is shown wrong; say if another model should be second."),
                body)
    line = {"at": at, "verdict": "switch_failed", "model": model,
            "to": FALLBACK_MODEL, "error": error, "failed_checks": checks,
            "wrong": refs}
    if err:
        line["message_error"] = err
    rs._append(rs.checks_file(), line)
    return new


def undo_one_thing_switch(state: dict, now: Optional[float] = None) -> dict:
    """Write back, once, a switch that one thing alone made (the rule before
    R17 counted verdicts). The state goes back to the first model, without
    ``degraded``; no log line is changed."""
    ids = {str(w.get("id")) for w in state.get("wrong") or []
           if isinstance(w, dict)}
    if not state.get("from") or len(ids) != 1:
        return state
    at = rs._iso(now)
    new = {"model": state["from"], "since": at,
           "reason": "switch undone: one thing is not two in a row (R17)"}
    _write_state(new)
    rs._append(rs.checks_file(), {
        "at": at, "verdict": "switch_undone", "model": state["from"],
        "from": state["model"], "id": ids.pop(),
        "rule": "a switch needs two things in a row that failed (R17)"})
    return new


# ---- the attempt -------------------------------------------------------

def attempt(item, summarize: Callable[..., dict], *, now: Optional[float] = None,
            send: Optional[Callable] = None, **kw) -> dict:
    """Make the attempt for one thing: the call, the one retry and the
    switch rule. See the module text for what ``summarize`` is.

    - A ``wrong`` reply is retried once, straight away, with the same model,
      and the retry is told what failed. ``ok`` and ``error`` are not
      retried.
    - A thing whose attempt and retry are both ``wrong`` has failed. Two in
      a row on the current model call for a switch: one more call is made
      for this thing with ``FALLBACK_MODEL``, not retried. The switch is
      written only when that model answers (``ok`` or ``wrong``); when it
      does not, ``switch_failed`` is written instead and no switch is tried
      again. Two in a row on ``FALLBACK_MODEL`` write ``degraded``.
    - While the state file says ``degraded`` no call is made.

    Returns ``{"verdict", "model", "calls", "lines", "switched",
    "degraded"}``: the last call's verdict (``degraded`` when no call was
    made), the model of the last call, how many calls were made (at most
    ``MAX_CALLS``), each call's returned line, and whether this attempt
    switched the model or the writer is degraded."""
    state = undo_one_thing_switch(read_state(now), now)
    if state.get("degraded"):
        return {"verdict": "degraded", "model": state["model"], "calls": 0,
                "lines": [], "switched": False, "degraded": True}
    lines = [summarize(item, attempt=1, now=now, **kw)]
    switched = False
    # the failed reply's text goes to the retry in memory only
    said = lines[0].pop("reply", "")
    if lines[0].get("verdict") == "wrong":
        lines.append(summarize(item, attempt=2, now=now,
                               failed=lines[0].get("failed") or [],
                               **({"reply": said} if said else {}), **kw))
        lines[-1].pop("reply", None)
    if len(lines) == 2 and lines[1].get("verdict") == "wrong":
        state = read_state(now)
        things = failed_things(state)
        if len(things) >= FAILED_IN_A_ROW:
            run = [line for thing in things for line in thing]
            if state["model"] == FALLBACK_MODEL:
                state = _degrade(state, run, now, send)
            elif "/" in str(state.get("model") or ""):
                # A provider-qualified baseline (the summary role on
                # OpenRouter) has no Claude fallback: a failing or
                # rate-limited Qwen call must not switch to a Claude
                # model (directive 306ab606, addendum d76ec048). The
                # writer stays on its model and tries no switch again.
                state = _switch_failed(
                    state, run,
                    "the pinned model is provider-qualified; no Claude "
                    "fallback (addendum d76ec048)", now, send)
            elif not state.get("switch_failed"):
                got = summarize(item, attempt=3, now=now, model=FALLBACK_MODEL, **kw)
                got.pop("reply", None)
                lines.append(got)
                if (got.get("verdict") in ("ok", "wrong")
                        and got.get("model") == FALLBACK_MODEL):
                    state = _switch(state, run, now, send)
                    switched = True
                else:
                    why = got.get("error") or (
                        f"answered by {got.get('model')} after a rate limit")
                    state = _switch_failed(state, run, str(why)[:300], now, send)
    return {"verdict": lines[-1].get("verdict"),
            "model": lines[-1].get("model") or state["model"],
            "calls": len(lines), "lines": lines, "switched": switched,
            "degraded": bool(state.get("degraded"))}
