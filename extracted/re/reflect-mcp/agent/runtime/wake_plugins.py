# <!-- @scry.entry
# id: code.wake-plugins~687f4207
# kind: code
# status: active
# weight: 0.8
# tags:
#   - "topic:plugins"
#   - "plugins"
#   - "topic:skills"
#   - "skills"
#   - "topic:wake-runtime"
#   - "wake-runtime"
#   - "scope:runtime"
#   - "runtime"
# summary: >
#   What a wake passes to ClaudeAgentOptions so it loads only the plugins,
#   skills, MCP servers and hook it is given (agent plugins unit U4,
#   design.agent-plugins~9d22c61e sections 3 and 4). plugin_options()
#   resolves agent_plugins.select for the track, returns setting_sources=[],
#   strict_mcp_config=True, plugins=, skills= (always a list), settings=
#   with the git-state PreToolUse hook, the reflect MCP server, writes
#   plugins.json to the transcript folder, gives one briefing line per
#   problem and sends the originator one Blocked message per problem,
#   guarded by an exclusive-create marker file. REFLECT_PLUGINS_LEGACY=1
#   turns all of it off and the wake loads every settings source as
#   before. Also: wake plugins, setting_sources empty, strict_mcp_config,
#   skills allowlist, plugins.json, Plugins not loaded, plugin problem
#   marker, Blocked plugin not loading, REFLECT_PLUGINS_LEGACY rollback,
#   reflect-manage server, check_git_state hook settings.
# rationale: >
#   Before U4 a wake loaded every user plugin, skill and MCP server on the
#   box. Keeping the switch in one small module lets the tests build the
#   real option kwargs without running a wake, and gives the rollback one
#   place to live.
# applies: >
#   changing which plugins or skills a wake loads, debugging a wake that
#   lost mcp__reflect tools or the git-state hook, rolling back agent
#   plugins U4, reading a wake's plugins.json, changing the plugin
#   problem alert
# seeded_questions:
#   - "How does wake.py pass plugins and skills to the SDK?"
#   - "How do I roll back agent plugins U4?"
#   - "REFLECT_PLUGINS_LEGACY rollback switch"
#   - "Why did the originator get a Blocked plugin not loading message?"
#   - "wake plugins.json transcript record"
# depends_on:
#   - "code.agent-plugins~06d35350"
#   - "design.agent-plugins~9d22c61e"
# @scry.entry.end -->
"""Agent plugins U4: the plugin, skill, MCP and hook options of a wake."""
from __future__ import annotations

import json
import os
import shlex
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

from agent.lib import agent_plugins

LEGACY_ENV = "REFLECT_PLUGINS_LEGACY"
RECORD_NAME = "plugins.json"
SUBJECT_MAX = 120


def legacy_enabled(env=None) -> bool:
    """True when REFLECT_PLUGINS_LEGACY is set on (read every wake)."""
    env = os.environ if env is None else env
    return str(env.get(LEGACY_ENV, "")).strip().lower() in {"1", "true", "yes", "on"}


# The hook scripts ship inside the package, next to this file. They are
# found from the package, never from the project root: on a customer
# install the project root is the customer's project, which has no
# agent/runtime/hooks/, and `python3 <missing file>` exits 2, which a
# PreToolUse hook reads as "refuse this tool call". Lesson:
# lesson.packaged-files-resolve-from-package-not-project-root~fdad605b
HOOKS_DIR = Path(__file__).resolve().parent / "hooks"

# (matcher, script) for each PreToolUse hook a wake and a voice ask run.
HOOK_SCRIPTS = (
    ("Bash", "check_git_state.py"),
    ("Bash|Read|Edit|MultiEdit|Write|NotebookEdit|Grep|Glob", "check_secret_access.py"),
)

# Runs the hook script given as argv[1]. When the file is not there it
# prints why to stderr and exits 1. Claude Code treats exit 1 from a
# PreToolUse hook as a hook error and lets the tool call run; only exit 2
# refuses. So a missing script never refuses every tool call.
_RUNNER = (
    "import os,runpy,sys;p=sys.argv[1];"
    "os.path.isfile(p) or (print('reflect: hook script missing, tool call "
    "allowed without it: '+p,file=sys.stderr),sys.exit(1));"
    "sys.argv=sys.argv[1:];runpy.run_path(p,run_name='__main__')"
)


def hook_command(script: Path, python: str | None = None) -> str:
    """The shell command that runs one hook script with this Python."""
    py = python or sys.executable or "python3"
    return f"{shlex.quote(py)} -I -c {shlex.quote(_RUNNER)} {shlex.quote(str(script))}"


def missing_hooks(hooks_dir: Path | None = None) -> list[Path]:
    """The hook scripts that are not on disk (empty on a sound install)."""
    d = Path(hooks_dir) if hooks_dir is not None else HOOKS_DIR
    return [d / name for _, name in HOOK_SCRIPTS if not (d / name).is_file()]


def hook_problem_lines(hooks_dir: Path | None = None) -> list[str]:
    """One briefing line per missing hook script."""
    return [f"Hook script {p} is missing: tool calls run without that check. "
            f"Reinstall reflect-mcp." for p in missing_hooks(hooks_dir)]


def wake_settings(root: Path | None = None, *, hooks_dir: Path | None = None,
                  python: str | None = None) -> dict:
    """The --settings JSON a wake or voice ask passes: the git-state and
    secret hooks, with scripts found in the installed package.

    ``root`` is accepted for old callers and not used: the scripts are
    package files, not project files.
    """
    d = Path(hooks_dir) if hooks_dir is not None else HOOKS_DIR
    for p in missing_hooks(d):
        print(f"⚠️  hook script missing (tool calls run without it): {p}",
              file=sys.stderr)
    return {"hooks": {"PreToolUse": [
        {"matcher": matcher,
         "hooks": [{"type": "command", "command": hook_command(d / name, python)}]}
        for matcher, name in HOOK_SCRIPTS
    ]}}


def reflect_server() -> dict:
    """The reflect MCP server that .mcp.json gave wakes before U4."""
    return {"type": "stdio", "command": "reflect-manage"}


def resolve(track: str, root: Path, select: Callable | None = None) -> agent_plugins.Selection:
    """agent_plugins.select, with any exception turned into one problem."""
    select = select or agent_plugins.select
    try:
        return select(track, root=Path(root))
    except Exception as exc:  # noqa: BLE001 - the wake runs on
        return agent_plugins.Selection(problems=[{
            "plugin": "*", "reason": f"select failed: {type(exc).__name__}: {exc}",
            "skills": [],
        }])


def option_kwargs(sel: agent_plugins.Selection, root: Path) -> dict:
    """ClaudeAgentOptions keyword arguments for a wake that uses ``sel``."""
    return {
        "setting_sources": [],
        "strict_mcp_config": True,
        "plugins": list(sel.plugins),
        "skills": list(sel.skills or []),  # never None: None lists every skill
        "settings": json.dumps(wake_settings(root)),
    }


def write_record(transcript_dir: Path, sel: agent_plugins.Selection) -> Path | None:
    """Write ``sel.record`` to <transcript_dir>/plugins.json; never raises."""
    path = Path(transcript_dir) / RECORD_NAME
    try:
        path.write_text(json.dumps(sel.record, indent=2, sort_keys=True) + "\n")
        return path
    except OSError as exc:
        print(f"⚠️  plugins.json write failed (non-fatal): {exc}", file=sys.stderr)
        return None


def problem_lines(sel: agent_plugins.Selection) -> list[str]:
    return [agent_plugins.briefing_line(p) for p in sel.problems]


def marker_for(problem: dict, root: Path, cache: Path) -> Path:
    """The marker file that says this problem was already reported."""
    name = problem.get("plugin") or "*"
    if name != "*":
        path = Path(root) / "agent" / "plugins" / f"{name}.yaml"
        try:
            pf = agent_plugins.load_file(path)
        except Exception:  # noqa: BLE001 - invalid file: key on its bytes
            try:
                data = path.read_bytes()
            except OSError:
                data = str(problem.get("reason", "")).encode()
            return agent_plugins.invalid_problem_marker(cache, name, data)
        return agent_plugins.problem_marker(cache, pf)
    return agent_plugins.invalid_problem_marker(
        cache, "*", str(problem.get("reason", "")).encode())


def _subject(name: str, reason: str) -> str:
    head = f"Blocked: plugin {name} not loading ("
    room = SUBJECT_MAX - len(head) - 1
    short = reason if len(reason) <= room else reason[: max(room - 3, 0)] + "..."
    return f"{head}{short})"


def _body(problem: dict, track: str, wake_id: str, marker: Path) -> str:
    name = problem.get("plugin") or "*"
    skills = ", ".join(problem.get("skills") or []) or "(none named)"
    file_hint = "agent/plugins/" if name == "*" else f"agent/plugins/{name}.yaml"
    return (
        f"# Plugin {name} not loading\n\n"
        f"Wake `{wake_id or '?'}` of track `{track}` could not load plugin "
        f"`{name}`. The wake ran on without it.\n\n"
        f"- Problem: {problem.get('reason', '')}\n"
        f"- Skills missing: {skills}\n\n"
        f"Fix: run `reflect plugins sync` in the shared checkout, which makes "
        f"the plugin tree from the pinned commit. If the file itself is "
        f"wrong, `{file_hint}` needs a correction from the originator, the "
        f"control session, or a track holding a `Grant: edit agent/plugins/` "
        f"line (question 221).\n\n"
        f"This is sent once per problem; the marker `{marker}` stops later "
        f"wakes from sending it again. `reflect plugins sync` removes it when "
        f"the tree is made.\n"
    )


def _default_send(**kw) -> dict:
    from agent.cli.ops.track import send_to_track  # noqa: PLC0415 - lazy, avoids a cycle
    return send_to_track(**kw)


def alert_problems(sel: agent_plugins.Selection, root: Path, *, track: str,
                   wake_id: str = "", send: Callable | None = None,
                   cache: Path | None = None) -> list[Path]:
    """Send the originator one Blocked message per new problem.

    Only the wake whose exclusive create of the marker succeeds sends. A
    failed send removes the marker so the next wake retries. Never raises.
    Returns the markers this call created and kept.
    """
    send = send or _default_send
    sent: list[Path] = []
    if not sel.problems:
        return sent
    try:
        cache = Path(cache) if cache is not None else agent_plugins.cache_dir(root)
    except Exception as exc:  # noqa: BLE001
        print(f"⚠️  plugin alert: no cache dir (non-fatal): {exc}", file=sys.stderr)
        return sent
    for problem in sel.problems:
        marker = None
        try:
            marker = marker_for(problem, root, cache)
            marker.parent.mkdir(parents=True, exist_ok=True)
            with open(marker, "x") as fh:
                fh.write(json.dumps({"wake": wake_id, "track": track,
                                     "problem": problem}) + "\n")
        except FileExistsError:
            continue
        except Exception as exc:  # noqa: BLE001
            print(f"⚠️  plugin alert marker failed (non-fatal): {exc}", file=sys.stderr)
            continue
        name = problem.get("plugin") or "*"
        reason = str(problem.get("reason", ""))
        try:
            res = send(
                name="originator",
                message=_body(problem, track, wake_id, marker),
                tracks_dir=Path(root) / "agent" / "runtime" / "tracks",
                sender=track,
                kind="report",
                subject=_subject(name, reason),
                summary=(f"Plugin {name} did not load for {track}; its skills "
                         f"are missing from wakes. Run reflect plugins sync, "
                         f"or fix agent/plugins/{name if name != '*' else ''}.")[:500],
                # The fix is a sync or a file correction by the originator.
                waiting_on=["originator"],
            )
            if isinstance(res, dict) and not res.get("ok", True):
                raise RuntimeError(f"send refused: {res.get('violations') or res.get('message')}")
            sent.append(marker)
        except Exception as exc:  # noqa: BLE001 - never fail the wake
            print(f"⚠️  plugin alert send failed (non-fatal): {exc}", file=sys.stderr)
            try:
                marker.unlink(missing_ok=True)
            except OSError:
                pass
    return sent


@dataclass
class PluginOptions:
    """What wake.py splices into ClaudeAgentOptions and the briefing."""
    legacy: bool
    kwargs: dict = field(default_factory=dict)
    mcp_servers: dict = field(default_factory=dict)
    problem_lines: list[str] = field(default_factory=list)
    selection: agent_plugins.Selection | None = None


def plugin_options(track: str, root: Path, transcript_dir: Path | None, *,
                   wake_id: str = "", env=None, select: Callable | None = None,
                   send: Callable | None = None, alert: bool = True) -> PluginOptions:
    """Resolve once per wake. Legacy: no select, no kwargs, no reflect server."""
    if legacy_enabled(env):
        print(f"⚠️  {LEGACY_ENV}=1: agent plugins U4 is off; this wake loads "
              f"every settings source", file=sys.stderr)
        return PluginOptions(legacy=True)
    sel = resolve(track, root, select)
    if transcript_dir is not None:
        write_record(transcript_dir, sel)
    if alert:
        alert_problems(sel, root, track=track, wake_id=wake_id, send=send)
    return PluginOptions(
        legacy=False,
        kwargs=option_kwargs(sel, root),
        mcp_servers={"reflect": reflect_server()},
        problem_lines=problem_lines(sel) + hook_problem_lines(),
        selection=sel,
    )
