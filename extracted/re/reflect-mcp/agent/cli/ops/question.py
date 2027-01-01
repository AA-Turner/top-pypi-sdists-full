# @scry.entry
# id: code.question-ops-dispatch~d5d68883
# kind: code
# status: active
# weight: 0.7
# tags: ["scope:cli", "cli", "scope:mcp", "mcp", "topic:question-registry",
#        "question-registry", "questions", "B2", "dispatch"]
# summary: >
#   dispatch(action, args) for the MCP `question` tool (unit B2): mint,
#   show, answer, withdraw, list, done, defer and undefer, each a thin call into
#   agent/lib/questions.py that returns the same JSON object `reflect
#   question <action> --json` prints. A refused request returns
#   {error, message, ...} as the CLI does. Also: question MCP tool,
#   mcp question dispatch, question tool parity, question action
#   arguments, mint show answer withdraw through MCP.
# rationale: >
#   A wake that calls MCP tools and does not shell out had no way to use
#   the registry, so it counted question numbers by hand. One dispatch
#   keeps the tool and the CLI to the same registry rules.
# applies: >
#   changing the arguments of the MCP question tool, adding a question
#   action, checking CLI and MCP parity for the question registry,
#   passing no_link_needed or no_context_needed through MCP
# seeded_questions:
#   - "What arguments does the MCP question tool take?"
#   - "How does the MCP question tool return an error?"
#   - "question tool parity with reflect question"
# implements:
#   - "code.questions-registry-lib~ac049a52"
# @scry.entry.end
"""The MCP `question` tool: ``dispatch(action, args)``."""
from __future__ import annotations

from typing import Any

from agent.lib import question_requests as REQ
from agent.lib import questions as Q

ACTIONS = ("mint", "show", "answer", "withdraw", "list", "watch",
           "delivered", "done", "defer", "undefer")

_REQUEST_FIELDS = ("kind", "need_type", "body", "done_by_evidence", "act",
                   "due")


def _err(code: str, message: str, **extra: Any) -> dict:
    return {"error": code, "message": message, **extra}


def _mint(a: dict, root) -> Any:
    if a.get("followup"):
        from agent.cli.ops.question_filing import mint_for_followup
        return mint_for_followup(a, questions_root=root)
    items = a.get("questions")
    if items is not None and a.get("supersedes"):
        raise Q.QuestionError(
            "argument", "with 'questions', put 'supersedes' in each object")
    if items is not None and a.get("no_link_needed"):
        raise Q.QuestionError(
            "argument", "with 'questions', put 'no_link_needed' in each object")
    if items is not None and a.get("no_context_needed"):
        raise Q.QuestionError(
            "argument",
            "with 'questions', put 'no_context_needed' in each object")
    if items is None:
        if not a.get("question"):
            raise Q.QuestionError(
                "argument", "mint needs 'question' (one) or 'questions' (a list)")
        items = [{"q": a["question"], "options": a.get("options") or [],
                  "rec": a.get("rec"), "context": a.get("context"),
                  "topic": a.get("topic"), "pin": bool(a.get("pin")),
                  "cares": a.get("cares") or [],
                  "supersedes": a.get("supersedes") or [],
                  "no_link_needed": a.get("no_link_needed"),
                  "no_context_needed": a.get("no_context_needed"),
                  **{k: a.get(k) for k in _REQUEST_FIELDS}}]
    # Only when asked: a long-lived process may hold a questions module from
    # before poser_env, and a mint without an ask must still work in it.
    extra = {"actor_env": Q.poser_env(a["ask_id"])} if a.get("ask_id") else {}
    return Q.mint(items, request_id=a.get("request_id") or None, root=root, **extra)


def _show(a: dict, root) -> dict:
    fmt = a.get("format") or "json"
    limit = a.get("limit")
    if a.get("find") is not None:
        return Q.show(find=a["find"], limit=limit, root=root)
    ref = a.get("ref")
    if REQ.item_number(ref) is not None:
        return Q.show(n=ref, fmt=fmt, root=root)
    if ref is None or str(ref).strip() == "":
        return Q.list_questions("open", limit=limit, root=root)
    parsed = Q.parse_ref(str(ref))
    if parsed is None:
        raise Q.QuestionError("bad_ref", f"not a number or key: {ref!r}")
    kind, val = parsed
    if kind == "n":
        if a.get("reopen"):
            Q.reopen(val, root=root)
        return Q.show(n=val, fmt=fmt, root=root)
    return Q.show(key=val, fmt=fmt, root=root)


def _answer(a: dict, root) -> dict:
    followups = a.get("followups") or "release"
    if a.get("redeliver") is not None:
        if a.get("tokens") is not None or a.get("n") is not None:
            raise Q.QuestionError(
                "argument", "redeliver takes only the question number")
        return Q.redeliver(int(a["redeliver"]), followups=followups, root=root)
    if (a.get("tokens") is None) == (a.get("n") is None):
        raise Q.QuestionError(
            "argument", "give 'tokens', or 'n' with 'keys' or 'text'")
    return Q.answer(a.get("tokens"), n=a.get("n"), keys=a.get("keys") or None,
                    outcome=a.get("outcome") or None,
                    evidence=a.get("evidence") or None,
                    text=a.get("text"), via=a.get("via"), note=a.get("note"),
                    change=bool(a.get("change")), reopen=bool(a.get("reopen")),
                    followups=followups, root=root)


def _withdraw(a: dict, root) -> dict:
    if a.get("n") is None:
        raise Q.QuestionError("argument", "withdraw needs 'n'")
    return Q.withdraw(a["n"], reason=a.get("reason") or "withdrawn",
                      why=a.get("why"), superseded_by=a.get("superseded_by"),
                      root=root)


def _list(a: dict, root) -> dict:
    if a.get("undelivered") or a.get("state") == "undelivered":
        from agent.lib import question_delivery_sweep as QS  # noqa: PLC0415
        rows = QS.undelivered(root)
        return {"count": len(rows), "state": "undelivered",
                "questions": [{**v, "delivery": d} for v, d in rows]}
    return Q.list_questions(a.get("state") or "open", limit=a.get("limit"),
                            poser=a.get("poser"), kind=a.get("kind") or None,
                            need_type=a.get("need_type") or None,
                            waiting=a.get("waiting"),
                            deferred=a.get("deferred"), root=root)


def _need_n(a: dict, action: str) -> Any:
    if a.get("n") is None:
        raise Q.QuestionError("argument", f"{action} needs 'n'")
    return a["n"]


def _done(a: dict, root) -> dict:
    return REQ.done(_need_n(a, "done"), a.get("evidence") or None,
                    a.get("via") or None, root=root)


def _defer(a: dict, root) -> dict:
    n = _need_n(a, "defer")
    if not a.get("until"):
        raise Q.QuestionError("argument", "defer needs 'until'")
    return REQ.defer(n, a["until"], root=root)


def _undefer(a: dict, root) -> dict:
    return REQ.undefer(_need_n(a, "undefer"), root=root)


def _watch(a: dict, root) -> dict:
    if a.get("n") is None:
        raise Q.QuestionError("argument", "watch needs 'n'")
    return Q.watch(int(a["n"]), track=a.get("track") or None, root=root)


def _delivered(a: dict, root) -> dict:
    """Record a note against an answer, or return its delivery state."""
    from agent.lib import question_delivery as QD  # noqa: PLC0415
    if a.get("n") is None:
        raise Q.QuestionError("argument", "delivered needs 'n'")
    n = int(a["n"])
    if a.get("no_action") and a.get("clarification"):
        raise Q.QuestionError("argument",
                              "give no_action or clarification, not both")
    if a.get("no_action"):
        d = QD.record_note(n, "no-action", a["no_action"], root=root)
    elif a.get("clarification"):
        d = QD.record_note(n, "clarification", a["clarification"], root=root)
    else:
        got = Q.show(n=n, root=root)
        if not got.get("found"):
            raise Q.QuestionError("unknown_question", f"no question {n}")
        d = got["question"]["delivery"]
    return {"n": n, "delivery": d, "text": QD.describe(d)}


_HANDLERS = {"mint": _mint, "show": _show, "answer": _answer,
             "withdraw": _withdraw, "list": _list, "watch": _watch,
             "delivered": _delivered, "done": _done, "defer": _defer,
             "undefer": _undefer}


def dispatch(action: str, args: dict, *, root=None) -> Any:
    """Run one action; the CLI prints the same object with --json."""
    handler = _HANDLERS.get(action)
    if handler is None:
        return _err("argument", f"unknown action: {action!r}; "
                    f"use one of {', '.join(ACTIONS)}")
    try:
        return handler(args, root)
    except Q.QuestionError as exc:
        return _err(exc.code, str(exc), **exc.extra)
