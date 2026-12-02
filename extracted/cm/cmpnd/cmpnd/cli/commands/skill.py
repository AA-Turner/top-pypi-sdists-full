"""`cmpnd skill install|uninstall|status`: the Cmpnd skill for coding agents.

The skill ships inside this package and has its version. These commands read
and write local files only, so they need no API key and never prompt. The one
prompt is the offer in `cmpnd login`. See `cmpnd.cli.skill` for how an install
is laid out and how it decides which files it owns.
"""

from __future__ import annotations

import json
import sys
from argparse import ArgumentParser, Namespace, _SubParsersAction
from typing import Any

from .. import api_client
from ..skill import agents, bundle, install

_AGENT_HELP = (
    "Install for this agent (repeatable), by its id in drskill's agent table, such as "
    "claude-code, codex, cursor, gemini-cli, copilot, pi, cline or opencode"
)


def register(subparsers: _SubParsersAction[ArgumentParser]) -> None:
    parser = subparsers.add_parser(
        "skill",
        help="Install the Cmpnd skill for your coding agents",
        description=(
            "The Cmpnd skill is a folder of instructions that teaches coding agents such as Claude Code, "
            "Codex and Cursor to build, deploy, optimize and call DSPy programs with this CLI. It ships "
            "with this cmpnd version and has its version. `cmpnd skill install` copies it to "
            ".agents/skills/cmpnd in your home folder and links it from each agent that does not read "
            "that folder. `cmpnd skill install --dry-run` shows which agents it finds and where the files "
            "would go, and writes nothing. These commands read and write local files only."
        ),
    )
    sub = parser.add_subparsers(dest="skill_action")

    p = sub.add_parser(
        "install",
        help="Install or update the skill for every detected agent, or the ones --agent names",
        description=(
            "Copy the skill this cmpnd version ships into .agents/skills/cmpnd and link it from each "
            "agent that does not read that folder. Without --agent, the command checks your home "
            "folder for known agents and installs for the verified ones it finds. It replaces an "
            "earlier install, a newer install and a link into a clone, and refuses to replace files "
            "you edited unless you pass --force."
        ),
    )
    _scope_args(p)
    p.add_argument("--force", action="store_true", help="Replace edited files and folders the CLI did not write")
    p.add_argument("--dry-run", action="store_true", help="Print what would change and write nothing")
    p.add_argument("--json", action="store_true", help="Print the result as JSON")
    p.set_defaults(func=handle_install, _skip_resolve_config=True)

    p = sub.add_parser(
        "uninstall",
        help="Remove the skill and the links the CLI made",
        description=(
            "Remove an install and its links. With --agent, remove only that agent's link and keep the "
            "copy for the others. Files you edited or added stay unless you pass --force."
        ),
    )
    _scope_args(p)
    p.add_argument("--force", action="store_true", help="Also remove files you edited or added")
    p.add_argument("--dry-run", action="store_true", help="Print what would be removed and remove nothing")
    p.add_argument("--json", action="store_true", help="Print the result as JSON")
    p.set_defaults(func=handle_uninstall, _skip_resolve_config=True)

    p = sub.add_parser(
        "status",
        help="List every skill install with its version and state; exit 1 when one is stale or edited",
        description=(
            "List each install this CLI knows, at user scope and in the current folder, with the "
            "version that wrote it and one state: current, stale, newer, edited, missing, linked "
            "or unowned. Exit 1 when any install is stale or edited."
        ),
    )
    p.add_argument("--json", action="store_true", help="Print the result as JSON")
    p.set_defaults(func=handle_status, _skip_resolve_config=True)


def _scope_args(p: ArgumentParser) -> None:
    p.add_argument("--agent", action="append", metavar="ID", help=_AGENT_HELP)
    where = p.add_mutually_exclusive_group()
    where.add_argument("--project", action="store_true", help="Use the current folder in place of your home folder")
    where.add_argument("--dir", metavar="PATH", help="Use a plain copy at PATH/cmpnd, with no agents and no links")


def _fail(error: install.SkillError) -> api_client.CliError:
    return api_client.CliError(str(error))


def _names(ids: list[str]) -> str:
    labels = []
    for agent_id in ids:
        agent = agents.by_id(agent_id)
        labels.append(agent.label() if agent is not None else agent_id)
    return ", ".join(labels)


# --------------------------------------------------------------------------
# install
# --------------------------------------------------------------------------


def run_install(
    *, agent_ids: list[str] | None, project: bool, directory: str | None, force: bool, dry_run: bool
) -> install.Plan:
    """Plan and, unless ``dry_run``, write one install. Raises ``SkillError``.

    ``agent_ids`` of None detects agents. An empty list names none, so the
    install keeps only the agents its record already lists.
    """
    scope = install.scope_for(project, directory)
    if scope.kind == "dir":
        if agent_ids:
            raise install.SkillError("--dir writes a plain copy for no agent, so it takes no --agent.")
        choice = install.AgentChoice([], [], [])
    elif agent_ids is not None and not agent_ids:
        choice = install.AgentChoice([], [], [])
    else:
        choice = install.choose_agents(agent_ids)
    plan = install.plan_install(scope, choice, force=force)
    if not dry_run and not plan.unchanged:
        install.execute_install(plan)
    return plan


def handle_install(_client: Any, args: Namespace) -> None:
    try:
        plan = run_install(
            agent_ids=args.agent, project=args.project, directory=args.dir, force=args.force, dry_run=args.dry_run
        )
    except install.SkillError as e:
        raise _fail(e) from e
    if args.json:
        print(json.dumps(_install_json(plan, dry_run=args.dry_run), indent=2))
        return
    for line in describe_install(plan, dry_run=args.dry_run):
        print(line)


def _install_json(plan: install.Plan, *, dry_run: bool) -> dict[str, Any]:
    out: dict[str, Any] = {
        "path": str(plan.copy_path),
        "version": plan.version,
        "result": "unchanged" if plan.unchanged else ("planned" if dry_run else "installed"),
        "agents": [a.id for a in plan.agents],
        "unverified_agents": [a.id for a in plan.agents if not a.verified],
        "links": [{"path": str(s.site), "agents": s.agent_ids} for s in plan.links],
    }
    if plan.old_version is not None:
        out["replaced_version"] = plan.old_version
    if plan.old_target is not None:
        out["replaced_link_to"] = str(plan.old_target)
    replaced_links = {str(s.site): str(s.old_target) for s in plan.links if s.old_target is not None}
    if replaced_links:
        out["replaced_links"] = replaced_links
    if plan.unverified_found:
        out["unverified_found"] = [a.id for a in plan.unverified_found]
    if dry_run:
        out["checked"] = [str(p) for p in plan.checked]
        out["files"] = {rel: data.decode("utf-8", errors="replace") for rel, data in plan.files.items()}
    return out


def describe_install(plan: install.Plan, *, dry_run: bool) -> list[str]:
    where = install.short(plan.copy_path)
    who = _names([a.id for a in plan.agents])
    if plan.unchanged:
        lines = [f"The Cmpnd skill {plan.version} at {where} is already current."]
    else:
        verb = "Would install" if dry_run else "Installed"
        lines = [f"{verb} the Cmpnd skill {plan.version} at {where}" + (f" for {who}." if who else ".")]
        if plan.old_version is not None and plan.old_version != plan.version:
            lines.append(f"  It replaces version {plan.old_version}.")
        if plan.old_target is not None:
            lines.append(f"  It replaces a link to {install.short(plan.old_target)}, which is left as it was.")
        for step in plan.links:
            link_verb = "Would link" if dry_run else "Linked"
            lines.append(f"  {link_verb} {install.short(step.site)} for {_names(step.agent_ids)}.")
            if step.old_target is not None and step.old_target != plan.copy_path.resolve():
                lines.append(f"    It replaces a link to {install.short(step.old_target)}, which is left as it was.")
        if plan.carried:
            lines.append(f"  Kept your files: {', '.join(plan.carried)}.")
    if plan.unverified_found:
        ids = " ".join(f"--agent {a.id}" for a in plan.unverified_found)
        lines.append(
            f"Also found agents with unverified skill folders: {_names([a.id for a in plan.unverified_found])}. "
            f"To install for them too, run `cmpnd skill install {ids}`."
        )
    if dry_run and plan.checked:
        lines.append("Checked these paths for agents:")
        lines.extend(f"  {install.short(p)}" for p in plan.checked)
    return lines


# --------------------------------------------------------------------------
# uninstall
# --------------------------------------------------------------------------


def handle_uninstall(_client: Any, args: Namespace) -> None:
    try:
        scope = install.scope_for(args.project, args.dir)
        removal = install.uninstall(scope, args.agent, force=args.force, dry_run=args.dry_run)
    except install.SkillError as e:
        raise _fail(e) from e
    if args.json:
        out = {
            "path": str(removal.copy),
            "result": "planned" if args.dry_run else "removed",
            "removed_copy": removal.removed_copy,
            "removed_links": [str(p) for p in removal.removed_links],
            "agents_left": removal.agents_left,
        }
        print(json.dumps(out, indent=2))
        return
    verb = "Would remove" if args.dry_run else "Removed"
    for site in removal.removed_links:
        print(f"{verb} {install.short(site)}.")
    if removal.removed_copy:
        print(f"{verb} {install.short(removal.copy)}.")
    else:
        print(f"Kept {install.short(removal.copy)} for {_names(removal.agents_left) or 'no agent'}.")


# --------------------------------------------------------------------------
# status
# --------------------------------------------------------------------------


def handle_status(_client: Any, args: Namespace) -> None:
    version = bundle.cli_version()
    entries = install.status(version=version)
    if args.json:
        print(json.dumps({"cli_version": version, "installs": [e.as_json() for e in entries]}, indent=2))
    elif not entries:
        print(f"No Cmpnd skill install found. Run `cmpnd skill install` to install the skill {version}.")
    else:
        print(f"This cmpnd is {version}.")
        for entry in entries:
            print(_status_line(entry))
    if install.failing(entries):
        sys.exit(1)


def _status_line(entry: install.InstallStatus) -> str:
    where = install.short(entry.path)
    if entry.state == install.LINKED and entry.target is not None:
        return f"  {entry.state:8} {where} -> {install.short(entry.target)} (a link the CLI did not make)"
    if entry.state in (install.MISSING, install.UNOWNED):
        return f"  {entry.state:8} {where}"
    line = f"  {entry.state:8} {entry.version or '?':10} {where}"
    if entry.agents:
        line += f" for {_names(entry.agents)}"
    if entry.edited:
        line += f"; edited: {', '.join(entry.edited)}"
    return line
