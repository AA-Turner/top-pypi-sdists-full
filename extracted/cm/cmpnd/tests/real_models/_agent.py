"""Headless Claude Code as the agent under test, one owner turn at a time.

`test_skill_agent.py` drives it in the release lanes, and the skill-update
harness (`.agents/skills/cmpnd-skill-update/scripts/run_tasks.py`) drives it
against a local stack. Each turn runs `claude -p` in the workspace, resumes the
previous turn's session, and parses the stream for the commands the agent ran,
the files it read and its reply.
"""

from __future__ import annotations

import contextlib
import dataclasses
import json
import os
import signal
import subprocess
import time
from collections.abc import Callable
from pathlib import Path


@dataclasses.dataclass
class Turn:
    message: str
    commands: list[str]
    reply: str
    skills: list[str]
    is_error: bool
    #: Files the agent opened with its Read tool, such as the skill's references.
    reads: list[str] = dataclasses.field(default_factory=list)
    #: Skills the agent invoked with its Skill tool.
    skills_loaded: list[str] = dataclasses.field(default_factory=list)
    cost_usd: float = 0.0
    seconds: float = 0.0
    #: Why the turn ended before the agent finished, or "" when it finished.
    stopped: str = ""


def _stop_session(proc: subprocess.Popen[str]) -> None:
    """End an agent turn's process group: politely, then by force."""
    if proc.poll() is not None:
        return
    with contextlib.suppress(ProcessLookupError):
        os.killpg(proc.pid, signal.SIGTERM)
    try:
        proc.wait(timeout=30)
    except subprocess.TimeoutExpired:
        with contextlib.suppress(ProcessLookupError):
            os.killpg(proc.pid, signal.SIGKILL)
        proc.wait(timeout=30)


@dataclasses.dataclass
class Agent:
    workspace: Path
    env: dict[str, str]
    model: str
    #: Seconds one turn may take.
    turn_timeout: int = 420
    #: Seconds between checks of a turn's stop condition.
    stop_poll_seconds: int = 5
    session_id: str | None = None
    turns: list[Turn] = dataclasses.field(default_factory=list)

    def say(self, message: str, stop_when: Callable[[], bool] | None = None) -> Turn:
        """Run one agent turn, and end it early when ``stop_when`` turns true.

        ``stop_when`` is polled every few seconds while the agent works. A caller
        uses it to end a turn as soon as serve accepts an optimization, so no
        search runs however long the agent would wait on it.
        """
        cmd = [
            "claude",
            "-p",
            message,
            "--output-format",
            "stream-json",
            "--verbose",
            "--model",
            self.model,
            # Load the workspace's settings and skills only, and no MCP server.
            "--setting-sources",
            "project,local",
            "--strict-mcp-config",
            "--mcp-config",
            '{"mcpServers":{}}',
            # The caller answers for the owner, so the agent asks no permission.
            # Nothing in the skill or the CLI uses this flag.
            "--dangerously-skip-permissions",
        ]
        if self.session_id:
            cmd += ["--resume", self.session_id]
        out_path = self.workspace.parent / "turn.stdout"
        err_path = self.workspace.parent / "turn.stderr"
        stopped = ""
        began = time.monotonic()
        with out_path.open("w") as out, err_path.open("w") as err:
            # A session of its own, so stopping the turn also stops any command the
            # agent left running, such as a `cmpnd optimize` waiting on its run.
            proc = subprocess.Popen(
                cmd,
                cwd=self.workspace,
                env=self.env,
                stdin=subprocess.DEVNULL,
                stdout=out,
                stderr=err,
                text=True,
                start_new_session=True,
            )
            deadline = began + self.turn_timeout
            try:
                while proc.poll() is None:
                    if time.monotonic() > deadline:
                        stopped = f"turn stopped after {self.turn_timeout}s"
                    elif stop_when is not None and stop_when():
                        stopped = "turn ended by the caller"
                    if stopped:
                        break
                    time.sleep(self.stop_poll_seconds)
            finally:
                # Whatever ended the loop, a failed check included, nothing the agent
                # started outlives the turn.
                _stop_session(proc)
        # A stopped turn still leaves its stream, and the caller's check decides
        # whether what it did was enough.
        stdout = out_path.read_text(errors="replace")
        stderr = stopped or err_path.read_text(errors="replace")
        code = 0 if stopped == "turn ended by the caller" else proc.returncode
        turn = Turn(message, [], "", [], code != 0, stopped=stopped, seconds=time.monotonic() - began)
        for line in stdout.splitlines():
            try:
                event = json.loads(line)
            except ValueError:
                continue
            kind = event.get("type")
            if kind == "system" and event.get("subtype") == "init":
                self.session_id = self.session_id or event.get("session_id")
                turn.skills = [str(s) for s in event.get("skills", [])]
            elif kind == "assistant":
                for block in event.get("message", {}).get("content", []):
                    if block.get("type") != "tool_use":
                        continue
                    if block.get("name") == "Bash":
                        turn.commands.append(str(block.get("input", {}).get("command", "")))
                    elif block.get("name") == "Read":
                        turn.reads.append(str(block.get("input", {}).get("file_path", "")))
                    elif block.get("name") == "Skill":
                        turn.skills_loaded.append(str(block.get("input", {}).get("skill", "")))
            elif kind == "result":
                turn.reply = str(event.get("result", ""))
                turn.is_error = turn.is_error or bool(event.get("is_error"))
                turn.cost_usd = float(event.get("total_cost_usd") or 0.0)
        if code != 0:
            turn.reply += f"\n[claude exited {code}] {stderr[-2000:]}"
        self.turns.append(turn)
        return turn

    def transcript(self) -> str:
        parts: list[str] = []
        for i, turn in enumerate(self.turns, 1):
            parts.append(f"--- turn {i}\nOWNER: {turn.message}")
            parts.extend(f"  skill {s}" for s in turn.skills_loaded)
            parts.extend(f"  read {r}" for r in turn.reads)
            parts.extend(f"  $ {c[:400]}" for c in turn.commands)
            parts.append(f"AGENT: {turn.reply[:3000]}")
        return "\n".join(parts)
