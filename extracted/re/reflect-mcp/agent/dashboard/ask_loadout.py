# <!-- @scry.entry
# id: code.ask-loadout~d95bb369
# kind: code
# status: active
# weight: 0.8
# tags: ["topic:voice-asks", "voice-asks", "topic:ask-fork", "ask-fork",
#        "topic:weblab", "weblab", "voice-ask-loadout", "scope:dashboard",
#        "dashboard", "topic:cost", "cost"]
# summary: >
#   The load-out of a voice ask fork under weblab voice-ask-loadout T1: no
#   settings files are loaded, CLAUDE.md's own text and MEMORY.md go into the
#   system prompt, skills come from agent/plugins for loop:ask, MCP servers
#   are scry, reflect and those named in agent/runtime/ask-loadout.yaml, and
#   four hooks are passed in. Four built-in tools no fork has called are
#   disallowed (UNUSED_TOOLS). prepare() does every step that can fail; a
#   failure means the fork is built under C. The two files it writes (server
#   entries, system prompt with MEMORY.md) go under ~/.local/state/reflect/,
#   outside the project root, which the Files page serves and scry indexes. Also: ask fork load-out,
#   setting_sources empty, strict MCP config, ask-loadout-mcp.json,
#   loadout_fallback, loadout_missing, unit A1.
# rationale: >
#   Without settings files the CLI adds no instructions block and no long
#   skill listing, about 26 percent of an ask's cost. Everything a fork took
#   from those files is given here, so it can be read in one place.
# applies: >
#   changing what an ask fork loads, adding a skill or MCP server to ask
#   forks, debugging a loadout_fallback in the control event log
# seeded_questions:
#   - "What does an ask fork load under voice-ask-loadout T1?"
#   - "Why did an ask fork fall back to load-out C?"
#   - "How do I give ask forks another MCP server?"
# depends_on:
#   - "design.ask-fork-load-out~e8179119"
# @scry.entry.end -->
"""What a voice ask fork loads under weblab ``voice-ask-loadout`` T1."""
from __future__ import annotations

import hashlib
import json
import os
import re
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

CONTROL = "C"
TREATMENT = "T1"
# The name agent/plugins grants are matched against for this surface.
SKILL_NAME = "loop:ask"
AUTO_MEMORY_ENV = "CLAUDE_CODE_DISABLE_AUTO_MEMORY"
CONFIG_PARTS = ("agent", "runtime", "ask-loadout.yaml")
MCP_FILE_NAME = "ask-loadout-mcp.json"
PROMPT_FILE_NAME = "ctrl-system-prompt-ask-t1.md"
FORKS_FILE_NAME = "ask-loadout-forks.jsonl"
BUILT_IN_SERVERS = ("scry", "reflect")
# Built-in tools a T1 fork is built without: no ask fork had called any of
# them, 0 calls in 2,906 forks (every agent/runtime/state/ctrl-*.jsonl,
# counted 2026-12-25). Without settings files the Workflow description alone
# is 22,863 characters.
UNUSED_TOOLS = ("Workflow", "ScheduleWakeup", "ListAgents", "ReportFindings")
QUESTION_HOOKS = (
    ("UserPromptSubmit", "question-answers-injector.py"),
    ("Stop", "question-reply-lint.py"),
)
# Imports the system prompt already holds.
HELD_IMPORTS = ("wake.md", "principles.md")


class LoadoutError(Exception):
    """T1 cannot be built. The message holds no value from an MCP entry."""


@dataclass
class Prepared:
    """What T1 changes in a fork's options; applied by apply()."""

    prompt_file: Path
    skills: list[str]
    plugins: list[dict]
    settings: str
    mcp_file: Path | None = None
    missing: list[str] = field(default_factory=list)

    def apply(self, options: dict) -> None:
        """Change ClaudeAgentOptions keyword arguments to T1 in place."""
        options["setting_sources"] = []
        options["strict_mcp_config"] = True
        options["disallowed_tools"] = list(dict.fromkeys(
            [*(options.get("disallowed_tools") or []), *UNUSED_TOOLS]))
        options["env"] = {**(options.get("env") or {}), AUTO_MEMORY_ENV: "1"}
        options["system_prompt"] = {"type": "file", "path": str(self.prompt_file)}
        options["skills"] = list(self.skills)  # never None: None lists every skill
        options["plugins"] = list(self.plugins)
        options["settings"] = self.settings
        options["mcp_servers"] = {
            name: cfg for name, cfg in options["mcp_servers"].items()
            if name in BUILT_IN_SERVERS
        }
        if self.mcp_file is not None:
            # A second --mcp-config: a file, so that no value of a server
            # entry is on the command line.
            options["extra_args"] = {
                **(options.get("extra_args") or {}),
                "mcp-config": str(self.mcp_file),
            }


def fallback_reason(exc: BaseException) -> str:
    """The text recorded as loadout_fallback. Only LoadoutError messages are
    written by this module; another exception gives its type name only."""
    if isinstance(exc, LoadoutError):
        return str(exc)[:500]
    return type(exc).__name__


def _config_dir(home: Path) -> Path:
    env = os.environ.get("CLAUDE_CONFIG_DIR", "").strip()
    return Path(env) if env else home / ".claude"


def _claude_json(home: Path) -> Path:
    env = os.environ.get("CLAUDE_CONFIG_DIR", "").strip()
    return Path(env) / ".claude.json" if env else home / ".claude.json"


def memory_file(root: Path, home: Path) -> Path:
    """The CLI's auto memory file for sessions whose cwd is *root*."""
    slug = re.sub(r"[^a-zA-Z0-9]", "-", str(root))
    return _config_dir(home) / "projects" / slug / "memory" / "MEMORY.md"


def _other_instruction_files(root: Path, home: Path) -> list[Path]:
    """Instruction files the CLI would load that T1 does not carry."""
    found = [root / "CLAUDE.local.md", root / ".claude" / "CLAUDE.md",
             _config_dir(home) / "CLAUDE.md"]
    for parent in root.parents:
        found += [parent / "CLAUDE.md", parent / "CLAUDE.local.md",
                  parent / ".claude" / "CLAUDE.md"]
    for rules in (root / ".claude" / "rules", _config_dir(home) / "rules"):
        if rules.is_dir():
            found += sorted(rules.rglob("*.md"))
    return [p for p in found if p.is_file()]


def _imported_files(text: str, base: Path, home: Path) -> list[Path]:
    """Files named by an ``@path`` in *text* outside code."""
    plain = re.sub(r"^(```|~~~).*?^\1", "", text, flags=re.M | re.S)
    plain = re.sub(r"`[^`\n]*`", "", plain)
    found: list[Path] = []
    for token in re.findall(r"(?<![\w`])@([^\s`]+)", plain):
        token = token.rstrip(".,;:!?)]")
        if not token:
            continue
        if token.startswith("~/"):
            path = home / token[2:]
        else:
            path = base / token
        if path.is_file():
            found.append(path)
    return found


def system_prompt(root: Path, base: str, home: Path) -> str:
    """*base* plus CLAUDE.md's own text and MEMORY.md."""
    extra = _other_instruction_files(root, home)
    if extra:
        raise LoadoutError(f"instruction file not carried by T1: {extra[0]}")
    parts = [base]
    claude_md = root / "CLAUDE.md"
    if claude_md.is_file():
        text = claude_md.read_text(encoding="utf-8")
        held = {(root / name).resolve() for name in HELD_IMPORTS}
        for path in _imported_files(text, root, home):
            if path.resolve() not in held:
                raise LoadoutError(f"CLAUDE.md imports a file the prompt "
                                   f"does not hold: {path}")
        parts.append(f"## Project instructions: {claude_md}\n\n{text}")
    memory = memory_file(root, home)
    if memory.is_file():
        parts.append(
            f"## Memory: {memory}\n\n"
            f"This is your memory from earlier sessions. You change memory "
            f"by editing this file and the files beside it in "
            f"{memory.parent}.\n\n{memory.read_text(encoding='utf-8')}")
    return "\n\n".join(parts)


def named_servers(root: Path) -> list[str]:
    """``mcp_servers`` of agent/runtime/ask-loadout.yaml; no file, none."""
    path = root.joinpath(*CONFIG_PARTS)
    if not path.is_file():
        return []
    import yaml  # noqa: PLC0415
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        names = data.get("mcp_servers") or []
        if not isinstance(names, list) or not all(isinstance(n, str) for n in names):
            raise ValueError("mcp_servers is not a list of names")
    except (OSError, ValueError, AttributeError, yaml.YAMLError) as exc:
        raise LoadoutError(f"{path} cannot be read: {type(exc).__name__}") from None
    return [n for n in dict.fromkeys(names) if n not in BUILT_IN_SERVERS]


def server_entries(root: Path, names: list[str], home: Path) -> tuple[dict, list[str]]:
    """(entries, names with no entry) from where the CLI keeps servers: the
    project's ``mcpServers``, then the user's."""
    if not names:
        return {}, []
    path = _claude_json(home)
    data: dict = {}
    if path.is_file():
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            project = (data.get("projects") or {}).get(str(root)) or {}
            scopes = (project.get("mcpServers") or {}, data.get("mcpServers") or {})
        except (OSError, ValueError, AttributeError):
            raise LoadoutError(f"{path} cannot be read") from None
    else:
        scopes = ({}, {})
    entries, missing = {}, []
    for name in names:
        entry = next((s[name] for s in scopes if isinstance(s.get(name), dict)), None)
        if entry is None:
            missing.append(name)
        else:
            entries[name] = entry
    return entries, missing


def private_dir(root: Path, home: Path) -> Path:
    """The folder for the two files T1 writes, one per project root, mode
    0700. It is outside the project root and the linked projects: the Files
    page serves what is under them and scry indexes it."""
    base = os.environ.get("XDG_STATE_HOME") or home / ".local" / "state"
    digest = hashlib.sha256(str(root.resolve()).encode("utf-8")).hexdigest()[:12]
    path = Path(base) / "reflect" / f"ask-loadout-{digest}"
    served = [root] + list((root / "agent" / "projects").glob("*"))
    for folder in served:
        if path.resolve().is_relative_to(folder.resolve()):
            raise LoadoutError(f"{path} is inside {folder}, which the Files "
                               f"page serves")
    path.mkdir(parents=True, exist_ok=True)
    path.chmod(0o700)
    return path


def _write_private(path: Path, text: str) -> None:
    """Replace *path* atomically with a file only its owner can read."""
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=path.name + ".")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:  # mkstemp: mode 0600
            fh.write(text)
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def hook_settings(hooks_dir: Path | None = None) -> str:
    """The --settings JSON: the two PreToolUse hooks every ask fork has and
    the two question registry hooks a fork took from project settings."""
    from agent.runtime import wake_plugins  # noqa: PLC0415
    d = Path(hooks_dir) if hooks_dir is not None else wake_plugins.HOOKS_DIR
    scripts = [name for _, name in wake_plugins.HOOK_SCRIPTS]
    scripts += [name for _, name in QUESTION_HOOKS]
    for name in scripts:
        if not (d / name).is_file():
            raise LoadoutError(f"hook script missing: {d / name}")
    settings = wake_plugins.wake_settings(hooks_dir=d)
    for event, name in QUESTION_HOOKS:
        command = wake_plugins.hook_command(d / name)
        settings["hooks"][event] = [
            {"hooks": [{"type": "command", "command": command}]}]
    return json.dumps(settings)


def prepare(
    root: Path,
    base_prompt: str,
    *,
    select: Callable | None = None,
    home: Path | None = None,
    hooks_dir: Path | None = None,
) -> Prepared:
    """Do every step of T1 that can fail and write its two files. Raises;
    the caller then builds the fork under C."""
    root = Path(root)
    home = Path(home) if home is not None else Path.home()
    if select is None:
        from agent.lib import agent_plugins  # noqa: PLC0415
        select = agent_plugins.select
    try:
        # Without the reflect server the fork would lose its tools.
        from agent.runtime.tools import reflect_mcp_server  # noqa: F401, PLC0415
    except ImportError:
        raise LoadoutError("the reflect MCP server cannot be imported") from None
    try:
        selection = select(SKILL_NAME, root=root)
    except Exception as exc:  # noqa: BLE001
        raise LoadoutError(f"select failed: {type(exc).__name__}: {exc}") from None
    if selection.problems:
        first = selection.problems[0]
        raise LoadoutError(f"plugin {first.get('plugin')}: {first.get('reason')}")
    prompt = system_prompt(root, base_prompt, home)
    settings = hook_settings(hooks_dir)
    entries, missing = server_entries(root, named_servers(root), home)

    folder = private_dir(root, home)
    prompt_file = folder / PROMPT_FILE_NAME
    _write_private(prompt_file, prompt)
    mcp_file = None
    if entries:
        mcp_file = folder / MCP_FILE_NAME
        _write_private(mcp_file, json.dumps({"mcpServers": entries}))
    else:
        (folder / MCP_FILE_NAME).unlink(missing_ok=True)
    return Prepared(prompt_file=prompt_file,
                    skills=list(selection.skills or []),
                    plugins=list(selection.plugins),
                    settings=settings, mcp_file=mcp_file, missing=missing)


def remember_fork(state_dir: Path, fork_sid: str) -> None:
    """Record that the fork with this SDK session id started under T1, so an
    addendum to it is built the same way. A fork not in the file is C."""
    path = Path(state_dir) / FORKS_FILE_NAME
    try:
        with open(path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps({"sid": fork_sid, "loadout": TREATMENT}) + "\n")
    except OSError:
        pass  # the addendum is then built under C


def recorded(state_dir: Path, fork_sid: str) -> str:
    """The load-out the fork *fork_sid* started with."""
    path = Path(state_dir) / FORKS_FILE_NAME
    needle = json.dumps(fork_sid)
    try:
        with open(path, encoding="utf-8") as fh:
            for line in fh:
                if needle in line:
                    return TREATMENT
    except OSError:
        pass
    return CONTROL
