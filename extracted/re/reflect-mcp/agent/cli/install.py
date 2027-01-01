# @scry.entry
# id: code.cli-install~08c8f440
# kind: code
# status: active
# weight: 0.7
# tags: ["scope:cli", "cli", "topic:install-id", "install-id"]
# summary: >
#   `reflect install show`, `init` and `claim --move|--fork`, and the one
#   question asked at a terminal when the instance is on a machine that has
#   not claimed it. Also: reflect install show, install id, rfx, claim
#   move, claim fork, machine mismatch prompt.
# rationale: >
#   The person at the terminal is the one who knows whether the folder was
#   moved or copied.
# applies: >
#   looking up this install's id, claiming an instance on a new machine,
#   changing what `reflect install` prints
# seeded_questions:
#   - "What is this install's id?"
#   - "reflect install claim --move --fork"
# depends_on:
#   - "code.install-id~15d352f6"
# @scry.entry.end
"""`reflect install`: this instance's id and the machine that claimed it."""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Optional

import typer
from typing_extensions import Annotated

from agent.lib import install_id as iid
from agent.lib.roots import instance_root

install_app = typer.Typer(
    help="This install's id, and the machine that claimed it.",
    no_args_is_help=True,
)


def _fail(text: str) -> None:
    typer.echo(f"reflect install: {text}", err=True)
    raise typer.Exit(1)


def _view(root: Path) -> dict:
    st = iid.state(root)
    data = iid.read_install(root) if st.status in (iid.MATCH, iid.MISMATCH) else None
    return {"status": st.status, "install_id": st.install_id,
            "claimed_by": st.claimed_by, "this_machine": st.machine,
            "claimed_at": str((data or {}).get("claimed_at") or "") or None,
            "lineage": (data or {}).get("lineage") or [],
            "moves": (data or {}).get("moves") or [],
            "detail": st.detail}


@install_app.command("show")
def show(
    as_json: Annotated[bool, typer.Option("--json", help="Print JSON")] = False,
) -> None:
    """The install id, and whether this machine claimed it."""
    root = instance_root()
    view = _view(root)
    if as_json:
        typer.echo(json.dumps(view, default=str))
    elif view["status"] == iid.NONE:
        typer.echo("no install id; run `reflect install init`")
    elif view["status"] == iid.UNKNOWN:
        _fail(view["detail"])
    else:
        here = "this machine" if view["status"] == iid.MATCH else (
            f"NOT this machine ({view['this_machine']}): run "
            "`reflect install claim --move` or `--fork`")
        typer.echo(f"install id: {view['install_id']}")
        typer.echo(f"claimed by: {view['claimed_by']}, {here}")
        typer.echo(f"claimed at: {view['claimed_at']}")
        for row in view["lineage"]:
            parent = f" from {row['parent']}" if row.get("parent") else ""
            typer.echo(f"lineage: {row.get('id')} {row.get('reason')}{parent}")
        for row in view["moves"]:
            typer.echo(f"move: {row.get('from_machine')} to {row.get('to_machine')}")


@install_app.command("init")
def init() -> None:
    """Give this instance an install id. One that has an id keeps it."""
    try:
        data, made = iid.mint(instance_root())
    except iid.InstallError as exc:
        _fail(str(exc))
    typer.echo(f"{data['install_id']} ({'minted' if made else 'already set'})")


def _claim(root: Path, mode: str) -> str:
    from agent.runtime.lib import install_hold

    data = iid.claim(root, mode)
    install_hold.held(root)        # closes the action item of an ended hold
    text = f"{data['install_id']} is claimed by this machine ({mode})"
    if mode == "move":
        text += ". Shut off the old copy: two machines with one id write under one name"
    return text


@install_app.command("claim")
def claim(
    move: Annotated[bool, typer.Option(
        "--move", help="The same install on a new machine; the id stays")] = False,
    fork: Annotated[bool, typer.Option(
        "--fork", help="A second install made from a copy; a new id")] = False,
) -> None:
    """Claim this instance for this machine."""
    if move == fork:
        _fail("give one of --move and --fork")
    try:
        typer.echo(_claim(instance_root(), "move" if move else "fork"))
    except iid.InstallError as exc:
        _fail(str(exc))


def on_command(command: Optional[str]) -> None:
    """Run by every `reflect` command: the machine gets its id, and a person
    at a terminal is asked once when the instance is another machine's.
    Never stops the command."""
    try:
        iid.machine_id()
        if command == "install" or not (sys.stdin.isatty() and sys.stderr.isatty()):
            return
        root = instance_root()
        st = iid.state(root)
        if st.status != iid.MISMATCH:
            return
        typer.echo(
            f"Install {st.install_id} was claimed by machine {st.claimed_by}; this "
            f"is {st.machine}. No wake starts here until it is claimed.", err=True)
        answer = typer.prompt("Was it moved or forked? [move/fork/later]",
                              default="later", err=True).strip().lower()
        if answer in ("move", "fork"):
            typer.echo(_claim(root, answer), err=True)
    except (Exception, typer.Abort):  # noqa: BLE001
        return
