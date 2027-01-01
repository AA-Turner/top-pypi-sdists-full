# @scry.entry
# id: code.question-filing~8e35e055
# kind: code
# status: active
# weight: 0.7
# tags: ["topic:question-registry", "question-registry", "scope:cli", "cli",
#        "topic:blocked-work", "blocked-work", "followup"]
# summary: >
#   `reflect question mint --followup` (MCP: question action=mint with
#   followup): how a track says it waits on the originator. It files each
#   question in the registry with the followup as its waiter, blocks the
#   followup on the number and sends the originator one message. It takes
#   the place of `reflect action-item create`. Also: file a question and
#   block a followup, --work finished stopped, --criteria, --act
#   dashboard-restart, request to do something.
# rationale: >
#   Action items were retired for questions (originator, 2026-12-30), and a
#   mint alone neither blocks the followup nor tells the originator.
# applies: >
#   blocking a followup on the originator, changing what question mint
#   does with a followup, changing the need type a filing defaults to
# seeded_questions:
#   - "How does a track block a followup on a question for the originator?"
#   - "What replaces reflect action-item create?"
#   - "question mint followup work criteria"
# depends_on:
#   - "code.action-request-file~a75dd5c2"
# @scry.entry.end
"""Mint questions that a followup waits on."""
from __future__ import annotations

from pathlib import Path
from typing import Optional

from agent.cli.ops import action_item as ai

#: Placeholder letters for a filing: the registry gives the real ones.
_LETTERS = "asdfjklqweruiop"


def _labelled(options, rec) -> tuple[list[str], Optional[str]]:
    labels = [str(o).strip() for o in options or [] if str(o).strip()]
    if len(labels) > len(_LETTERS):
        raise ai.ItemError("argument", f"at most {len(_LETTERS)} options")
    said = [f"{_LETTERS[i]}={label}" for i, label in enumerate(labels)]
    if rec is None or str(rec).strip() == "":
        return said, None
    text = str(rec).strip()
    if text.isdigit() and int(text) < len(labels):
        return said, _LETTERS[int(text)]
    if text in labels:
        return said, _LETTERS[labels.index(text)]
    raise ai.ItemError("argument", f"the recommendation {text!r} is not one of the options")


def _need_type(q: dict, labels: int) -> str:
    named = str(q.get("need_type") or "").strip()
    if named:
        return named
    if q.get("kind") == "do":
        raise ai.ItemError("argument", "a do request needs a need type: test, key or drop")
    if labels == 1:
        raise ai.ItemError("argument", "give two or more options, or none")
    return "pick" if labels else "info"


def _need(q: dict) -> dict:
    """One question of a mint as the filing code takes it."""
    text = q.get("q") or q.get("question")
    if not text:
        raise ai.ItemError("argument", "a question needs its text")
    if q.get("topic") or q.get("cares") or q.get("supersedes"):
        raise ai.ItemError("argument", "a question a followup waits on takes no topic, "
                                       "cares or supersedes")
    options, rec = _labelled(q.get("options"), q.get("rec"))
    return {"need": text, "need_type": _need_type(q, len(options)), "options": options,
            "recommend": rec, "links": q.get("links") or q.get("link"),
            "body": q.get("body") or q.get("context"), "due": q.get("due"),
            ai.WORK_KEY: q.get(ai.WORK_KEY), "criteria": q.get("criteria"),
            "no_link_needed": q.get("no_link_needed"),
            "no_context_needed": q.get("no_context_needed")}


def mint_for_followup(args: dict, *, tracks_dir: Optional[Path] = None,
                      questions_root=None) -> dict:
    """``args``: followup, work, criteria and either one question (question,
    options, rec, context, body, need_type, kind, link), a list of them
    (questions), or act. Returns {ok, followup, questions: [{n, keys,
    options}], message_id, warnings} or {ok: False, error, message}."""
    try:
        if not str(args.get("followup") or "").strip():
            raise ai.ItemError("argument", "followup is required")
        if args.get("act"):
            needs = ai._needs_from({k: args.get(k) for k in (
                "act", "followup", ai.WORK_KEY, "criteria", "link", "links", "body")})
        else:
            listed = args.get("questions")
            listed = listed if listed is not None else [args]
            needs = []
            for q in listed:
                need = _need(q)
                need[ai.WORK_KEY] = need[ai.WORK_KEY] or args.get(ai.WORK_KEY)
                need["criteria"] = need["criteria"] or args.get("criteria")
                needs.append(need)
        res = ai.create_items(
            needs, track=args.get("track") or None, followup=args["followup"],
            followup_track=args.get("followup_track") or None,
            instance=args.get("instance"), tracks_dir=tracks_dir,
            questions_root=questions_root)
    except ai.ItemError as exc:
        return exc.result()
    if not res.get("ok"):
        return res
    out = [{"n": n, "keys": [o["key"] for o in res["options"][ref]],
            "options": res["options"][ref]} for ref, n in res["questions"].items()]
    return {"ok": True, "followup": res["followup"], "questions": out,
            "message_id": res.get("message_id"),
            **{k: res[k] for k in ("warnings", "existing", "waiting") if res.get(k)}}
