# @scry.entry
# id: code.test-prompt-instance-block-names-real-commands~bdd77757
# kind: code
# status: active
# weight: 0.85
# tags: ["scope:runtime", "runtime", "topic:prompt", "prompt",
#        "topic:multi-instance", "multi-instance", "topic:siblings", "siblings",
#        "topic:tests", "tests", "topic:cli", "cli", "instance-context",
#        "wake-prompt", "pytest"]
# summary: >
#   Tests that the wake prompt built for an instance of a multi-instance
#   track names only things that exist. They build the whole system prompt
#   for instance 1 of a track with max_instances 2, cut out the INSTANCE
#   CONTEXT and SIBLINGS blocks, and fail when a block names a `reflect
#   <group> <command>` the CLI app does not register or an
#   `mcp__reflect__<tool>` the MCP server does not list. The rest of the
#   prompt is not checked: the check reads text between backticks, and
#   over the whole prompt the backticks do not pair up reliably. Written
#   after the SIBLINGS block told every wake to run `reflect track
#   instances <track>`, which the CLI never had. Also: SIBLINGS block,
#   _instance_context_block,
#   build_system_prompt, No such command, reflect track instances,
#   unregistered command in prompt, typer app commands, MCP TOOLS list,
#   prompt names a command that does not exist.
# rationale: >
#   The prompt is read by every wake of every track with two or more
#   instances. A command it names that does not exist costs each of those
#   wakes a failed tool call, and no other test compares the prompt's text
#   with the CLI app.
# applies: >
#   changing _instance_context_block, adding a reflect command to the wake
#   prompt, renaming or removing a reflect CLI command, renaming an MCP
#   tool, debugging a prompt that names a missing command
# seeded_questions:
#   - "Which test checks that the wake prompt names only real reflect commands?"
#   - "Why did the SIBLINGS block name reflect track instances?"
#   - "prompt names command the CLI does not have"
#   - "SIBLINGS block command test"
#   - "How do I list the commands the reflect typer app registers in a test?"
# @scry.entry.end

"""The wake prompt of a multi-instance track names only commands that exist.

Request 4307c540 (architect, 2026-12-17): the SIBLINGS block said "Run
`reflect track instances {track}` for a focused view", and the CLI has no
such command.
"""
from __future__ import annotations

import ast
import importlib.util
import re
from pathlib import Path

import pytest
import typer.main

import agent.runtime.prompt as prompt_mod
from agent.cli.main import app as cli_app
from agent.runtime.prompt import build_wake_context

TRACK = "demo-worker"

# A span of text between two backticks. The prompt writes every command
# it names this way; a span may wrap onto the next line.
_BACKTICK_SPAN = re.compile(r"`([^`]+)`")
# "reflect" as a command word, followed by the words after it. "reflect-wake"
# and a path such as "bin/reflect-land" are other programs and do not match.
_REFLECT_WORDS = re.compile(r"(?<![\w/.@-])reflect((?:\s+[a-z][a-z0-9-]*)+)")
_MCP_TOOL = re.compile(r"mcp__reflect__([a-z_]+)")


def unregistered_reflect_commands(text: str) -> list[str]:
    """Return each `reflect ...` command in ``text`` the CLI app lacks.

    Only text between backticks is read. Each command is followed word by
    word through the app's groups: a word after a group has to be one of
    that group's commands. The words after a plain command are its
    arguments and are not checked.

    Give it a block whose backticks pair up. Over the whole prompt they
    do not (measured 2026-12-17: prose such as "may not reflect on their
    own" landed inside a span and was reported as a command).
    """
    root = typer.main.get_command(cli_app)
    missing: list[str] = []
    for span in _BACKTICK_SPAN.finditer(text):
        for found in _REFLECT_WORDS.finditer(span.group(1)):
            node = root
            path = ["reflect"]
            for word in found.group(1).split():
                commands = getattr(node, "commands", None)
                if commands is None:
                    break
                path.append(word)
                if word not in commands:
                    missing.append(" ".join(path))
                    break
                node = commands[word]
    return missing


def served_mcp_tools() -> set[str]:
    """Names of the tools in the TOOLS list of agent/mcp/server.py.

    Read from the module's source, which is not imported. At import the
    module sets REFLECT_PROJECT for the whole process, and a test file
    that imports it makes tests in other files read the checkout's
    secrets (lesson.worktree-suite-fails-without-secrets~cf2b53f7): with
    the import at the top of this file, test_inbox_notifier.py failed in
    the land's run of agent/runtime/tests/.
    """
    spec = importlib.util.find_spec("agent.mcp.server")
    assert spec is not None and spec.origin
    tree = ast.parse(Path(spec.origin).read_text())
    names: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and getattr(node.func, "id", "") == "Tool":
            for keyword in node.keywords:
                if keyword.arg == "name" and isinstance(
                    keyword.value, ast.Constant
                ):
                    names.add(keyword.value.value)
    return names


def _block(prompt: str, first_line: str, last_line: str) -> str:
    start = prompt.index(first_line)
    return prompt[start:prompt.index(last_line, start)]


@pytest.fixture
def instance_prompt(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> str:
    """The wake context (briefing part) of instance 1 of a track with
    max_instances 2. The blocks moved there from the system prompt."""
    (tmp_path / "concept.md").write_text("concept stub\n")
    (tmp_path / "wake.md").write_text("wake stub\n")
    (tmp_path / "agent" / "design").mkdir(parents=True)
    (tmp_path / "agent" / "design" / "reflection.md").write_text(
        "reflection stub\n"
    )
    track_dir = tmp_path / "agent" / "runtime" / "tracks" / TRACK
    (track_dir / ".instances" / "1").mkdir(parents=True)
    (track_dir / "config.yaml").write_text("max_instances: 2\n")
    monkeypatch.setattr(prompt_mod, "PROJECT_ROOT", tmp_path)
    monkeypatch.setenv("REFLECT_TRACK", TRACK)
    monkeypatch.setenv("REFLECT_INSTANCE", "1")
    return build_wake_context()


@pytest.fixture
def instance_blocks(instance_prompt: str) -> str:
    """The INSTANCE CONTEXT and SIBLINGS blocks, as the wake reads them."""
    context = _block(
        instance_prompt,
        f"INSTANCE CONTEXT: you are instance n=1 of track {TRACK}",
        "END INSTANCE CONTEXT",
    )
    siblings = _block(
        instance_prompt,
        f"SIBLINGS: other running instances of {TRACK} at wake start",
        "END SIBLINGS",
    )
    return context + siblings


class TestCommandCheck:
    """The check itself finds a missing command and passes a real one."""

    def test_missing_command_of_a_real_group_is_found(self):
        text = "Run `reflect track instances demo-worker` for a view."
        assert unregistered_reflect_commands(text) == [
            "reflect track instances"
        ]

    def test_missing_group_is_found(self):
        text = "Run `reflect nosuchgroup list`."
        assert unregistered_reflect_commands(text) == ["reflect nosuchgroup"]

    def test_real_commands_pass(self):
        text = (
            "`reflect track send originator \"<body>\" --kind report`, "
            "`reflect followup close <name>` and\n"
            "`id=$(reflect spend check -p elevenlabs -e 10)`"
        )
        assert unregistered_reflect_commands(text) == []

    def test_other_programs_and_prose_are_not_commands(self):
        text = (
            "Started by `reflect-wake`; land with `bin/reflect-land status`. "
            "Directories may not reflect on their own."
        )
        assert unregistered_reflect_commands(text) == []


class TestInstanceBlocksNameWhatExists:
    def test_blocks_name_only_registered_reflect_commands(
        self, instance_blocks: str
    ):
        """Fails when a block names `reflect <group> <command>` the CLI lacks."""
        assert unregistered_reflect_commands(instance_blocks) == []

    def test_blocks_name_only_listed_mcp_tools(self, instance_blocks: str):
        """Fails when a block names an `mcp__reflect__<tool>` not served."""
        named = set(_MCP_TOOL.findall(instance_blocks))
        served = served_mcp_tools()
        assert {"track", "channel_read"} <= served, "the source was read"
        assert named, "the blocks name at least the track tool"
        assert named - served == set()
