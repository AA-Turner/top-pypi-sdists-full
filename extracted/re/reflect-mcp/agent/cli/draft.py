# @scry.entry
# id: code.cli-draft~2b7f4e91
# kind: code
# status: active
# weight: 0.5
# tags: ["topic:directive-draft", "directive-draft", "scope:cli", "cli", "reflect-draft"]
# summary: >
#   `reflect draft save|send|drop|list|show`, and the dispatch() the MCP tool `draft` calls: the
#   command face of agent/lib/drafts.py. Also: reflect draft, save directive draft command, send draft,
#   unsent drafts list.
# rationale: >
#   Voice ask forks, the reflect chat and control sessions save and send drafts from a shell or MCP.
# applies: >
#   changing the draft command's flags or the MCP draft tool
# seeded_questions:
#   - "How do I save a directive draft?"
#   - "reflect draft send"
# @scry.entry.end
# @scry.bind cli-draft~2b7f4e91 code.directive-drafts~6e3a9c15
"""`reflect draft`: directive drafts as files."""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Annotated, Any, Optional

import typer

from agent.lib import drafts

draft_app = typer.Typer(no_args_is_help=True, help="Directive drafts saved as files before they are sent.")


def _sender(explicit: Optional[str]) -> str:
    """As `reflect track send`: the running track inside a wake, else the originator."""
    track = os.environ.get("REFLECT_TRACK", "")
    return explicit or (track if track not in ("", "main") else "originator")


def dispatch(action: str, args: dict) -> dict:
    """One draft action as the MCP tool and the CLI run it; never raises for a refusal."""
    try:
        if action == "save":
            q = args.get("question")
            return drafts.save(
                args.get("to") or "", args.get("body") or "", args.get("subject") or "",
                args.get("summary") or "", kind=args.get("kind") or "request",
                sender=_sender(args.get("sender")), questions=[q] if isinstance(q, int) else q,
                ask_id=args.get("ask_id") or os.environ.get("REFLECT_ASK_ID", ""),
                replace=args.get("replace") or "")
        if action == "send":
            return drafts.send(args.get("id") or "", ask_id=args.get("ask_id") or os.environ.get("REFLECT_ASK_ID", ""))
        if action == "drop":
            return drafts.drop(args.get("id") or "", args.get("reason") or "")
        if action == "list":
            return {"ok": True, "drafts": drafts.list_drafts(include_closed=bool(args.get("all")))}
        if action == "show":
            d = drafts.find(args.get("id") or "")
            return {"ok": True, "id": d["id"], "path": str(d["path"]), "link": drafts.link(d["id"]),
                    **d["extras"], "body": d["body"]}
        return {"ok": False, "code": "argument", "error": f"unknown action: {action}"}
    except drafts.DraftError as exc:
        return {"ok": False, "code": exc.code, "error": str(exc)}


def _run(action: str, args: dict) -> dict:
    res = dispatch(action, args)
    if not res.get("ok"):
        typer.echo(f"error: {res.get('error') or res.get('message')}", err=True)
        raise typer.Exit(1)
    return res


@draft_app.command("save")
def draft_save(
    to: Annotated[str, typer.Argument(help="The track the directive is for")],
    subject: Annotated[str, typer.Option("--subject", "-s", help="The directive's subject")],
    summary: Annotated[str, typer.Option("--summary", help="1-3 plain sentences (required to send from a track)")] = "",
    file: Annotated[Optional[str], typer.Option("--file", "-F", help="File with the body; '-' reads stdin (default)")] = None,
    message: Annotated[Optional[str], typer.Option("--message", "-m", help="The body as one argument")] = None,
    kind: Annotated[str, typer.Option("--kind", "-k")] = "request",
    sender: Annotated[Optional[str], typer.Option("--from", "-f")] = None,
    question: Annotated[Optional[list[int]], typer.Option("--question", help="Answered question number; repeat")] = None,
    replace: Annotated[str, typer.Option("--replace", help="Rewrite this unsent draft")] = "",
    ask_id: Annotated[Optional[str], typer.Option("--ask-id")] = None,
) -> None:
    """Save a directive draft as a file and print the link to read it."""
    if message is None:
        message = sys.stdin.read() if file in (None, "-") else Path(file).read_text(encoding="utf-8")
    res = _run("save", {"to": to, "subject": subject, "summary": summary, "body": message, "kind": kind,
                        "sender": sender, "question": question, "replace": replace, "ask_id": ask_id})
    typer.echo(f"saved: {res['id']}")
    typer.echo(f"file: {res['path']}")
    typer.echo(f"link: {res['link']}")


@draft_app.command("send")
def draft_send(
    draft_id: Annotated[str, typer.Argument(help="The draft's scry id (or its 8 hex digits)")],
    ask_id: Annotated[Optional[str], typer.Option("--ask-id")] = None,
) -> None:
    """Send the draft file's body as it is now and mark the file sent."""
    res = _run("send", {"id": draft_id, "ask_id": ask_id})
    typer.echo(res.get("message") or "sent")
    typer.echo(f"link: {res.get('dashboard_link') or ''}")
    for w in res.get("warnings") or ():
        typer.echo(f"warning: {w.get('message')}")


@draft_app.command("drop")
def draft_drop(
    draft_id: Annotated[str, typer.Argument()],
    reason: Annotated[str, typer.Argument(help="Why it is dropped")],
) -> None:
    """Mark an unsent draft dropped; the file stays."""
    res = _run("drop", {"id": draft_id, "reason": reason})
    typer.echo(f"dropped: {res['id']}")


@draft_app.command("list")
def draft_list(
    all_: Annotated[bool, typer.Option("--all", help="Sent and dropped drafts too")] = False,
    as_json: Annotated[bool, typer.Option("--json")] = False,
) -> None:
    """The unsent drafts, newest first."""
    res = _run("list", {"all": all_})
    if as_json:
        typer.echo(json.dumps(res["drafts"], indent=2))
        return
    if not res["drafts"]:
        typer.echo("No unsent drafts." if not all_ else "No drafts.")
    for d in res["drafts"]:
        typer.echo(f"{d['created']}  {d['state']:7}  {d['to']}  {d['subject']}\n    {d['id']}\n    {d['link']}")


@draft_app.command("show")
def draft_show(draft_id: Annotated[str, typer.Argument()]) -> None:
    """One draft's text."""
    res = _run("show", {"id": draft_id})
    typer.echo(f"{res['lifecycle']} draft to {res['draft_to']}: {res['draft_subject']}\n{res['link']}\n\n{res['body']}")
