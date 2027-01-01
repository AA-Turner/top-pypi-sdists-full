from __future__ import annotations

import asyncio
import base64
import json
from collections.abc import Mapping
from pathlib import Path
from uuid import uuid4

from agent_server.harnesses.attachments import validated_images
from agent_server.harnesses.base import BaseHarness, home_path
from agent_server.harnesses.claudecode.compaction import TrajectoryCompaction
from agent_server.harnesses.claudecode.session_history import read_transcript, write_transcript
from agent_server.harnesses.claudecode.tool import mcp_server_definition
from agent_server.harnesses.session_history import LoadedTrajectory, NativeHistory
from agent_server.harnesses.registry import HarnessRegister
from agent_server.types import harness as HarnessType
from agent_server.types.errors import HarnessTransportError
from agent_server.types.llmcall import (
    LLMAgentRole, LLMCallAttribution, LLMCompactionTrigger, LLMRequestType,
)
from agent_server.utils.process import (
    merge_environment,
    resolve_executable,
    write_json,
)
from model_proxy.types.llmcall import LLMCallContext


@HarnessRegister(
    harness_id="claudecode",
    implemented=True,
    version=">=2.1.273",
)
class ClaudeCodeHarness(BaseHarness):
    def __init__(
        self,
        config: HarnessType.HarnessConfig,
        context: HarnessType.HarnessContext
    ) -> None:
        super().__init__(config, context)
        self.resume_session_id = str(uuid4())
        self._cli_started = False
        self._trajectory_compaction = (TrajectoryCompaction(config.runtime.agent_home, self.resume_session_id)
                                       if config.load_trajectory is not None else None)

    def register_model_proxy_hooks(self) -> None:
        super().register_model_proxy_hooks()
        if self._llmcall_preparation_disposer is None:
            self._llmcall_preparation_disposer = self.session_runtime.model_proxy.register_llmcall_request_preparation(
                self.prepare_llmcall_request,
                request_headers=(
                    "x-claude-code-request-class", "x-claude-code-agent-id", "x-claude-code-parent-agent-id",
                    "x-claude-code-agent-type", "x-claude-code-compaction", "x-claude-code-context-compacted",
                ),
            )

    def _prepare_llmcall_headers(self, context: LLMCallContext) -> dict[str, str]:
        headers = self.normalize_llmcall_headers(context.request_headers)
        provider = self.session_runtime.model_proxy.config.provider
        # run() supplies a local Claude token, not an upstream gateway credential.
        # Explicit provider headers and api_key remain authoritative.
        if not any(name.lower() == "authorization" for name in provider.headers):
            headers["authorization"] = ""
        if self._trajectory_compaction is not None:
            self._trajectory_compaction.apply(headers)
        return headers

    @classmethod
    def defaults(cls) -> HarnessType.HarnessDefaults:
        home = home_path(".claude")
        return HarnessType.HarnessDefaults(
            agent_workspace=Path.cwd(),
            agent_home=home,
            settings_path=home / "settings.json",
            skills_path=home / "skills",
        )

    async def initialize(self) -> None:
        try:
            self.executable = resolve_executable(self.config, "claude")
            await self.check_version()
            runtime = self.config.runtime
            write_json(
                runtime.agent_home / "mcp.json",
                {
                    "mcpServers": {
                        name: mcp_server_definition(item)
                        for name, item in self.config.mcp_servers.items()
                    }
                },
            )
        except BaseException:
            self.status = HarnessType.HarnessStatus.ERROR
            raise

    async def load_trajectory(self, trajectory: LoadedTrajectory | NativeHistory) -> None:
        assert self.resume_session_id and self.detected_version
        self.resume_session_id, boundaries = await write_transcript(
            trajectory, self.config, self.resume_session_id, self.detected_version,
        )
        if isinstance(trajectory, NativeHistory):
            assert self._trajectory_compaction is not None
            self._trajectory_compaction.seed(self.resume_session_id, boundaries)

    async def export_native_history(self) -> NativeHistory:
        assert self.resume_session_id and self.detected_version
        return await asyncio.to_thread(read_transcript, self.config, self.resume_session_id, self.detected_version)

    @staticmethod
    def normalize_llmcall_headers(request_headers: Mapping[str, str]) -> dict[str, str]:
        """Translate Claude's native attribution into Agent Server's header contract.

        This is the Harness-owned semantic mapping, independent of HTTP transport.
        Missing or future classifications stay unknown; no prompt inspection or
        native Session-to-platform Session identity substitution is performed.
        """
        native = {name.lower(): value for name, value in request_headers.items()}
        category = native.get("x-claude-code-request-class", "")
        request_type = {
            "main": LLMRequestType.AGENT_LOOP,
            "subagent": LLMRequestType.AGENT_LOOP,
            "workflow": LLMRequestType.AGENT_LOOP,
            "compaction": LLMRequestType.COMPACTION,
            "auxiliary": LLMRequestType.AUXILIARY,
        }.get(category, LLMRequestType.UNKNOWN)
        agent_id = native.get("x-claude-code-agent-id")
        if category == "workflow":
            role = LLMAgentRole.WORKFLOW
        elif agent_id or category == "subagent":
            role = LLMAgentRole.SUBAGENT
        elif request_type is not LLMRequestType.UNKNOWN:
            role = LLMAgentRole.MAIN
        else:
            role = LLMAgentRole.UNKNOWN

        def trigger(name: str) -> LLMCompactionTrigger | None:
            value = native.get(name)
            return LLMCompactionTrigger(value) if value in {item.value for item in LLMCompactionTrigger} else None

        return LLMCallAttribution(
            request_type=request_type, agent_role=role, agent_id=agent_id,
            parent_agent_id=native.get("x-claude-code-parent-agent-id"),
            agent_type=native.get("x-claude-code-agent-type"),
            compaction_trigger=trigger("x-claude-code-compaction")
            if request_type is LLMRequestType.COMPACTION else None,
            context_compacted=trigger("x-claude-code-context-compacted"),
        ).headers()

    def build_command(self, prompt: str | None) -> list[str]:
        runtime = self.config.runtime
        session_id = self.resume_session_id
        if self.closed:
            raise HarnessTransportError("Claude Code Harness is closed")
        if (
            self.executable is None
            or session_id is None
            or runtime.settings_path is None
        ):
            raise HarnessTransportError("Claude Code is not initialized")

        command = [
            self.executable,
            "-p",
            *([prompt] if prompt is not None else ["--input-format", "stream-json"]),
            "--output-format",
            "stream-json",
            "--verbose",
            "--settings",
            str(runtime.settings_path),
            "--strict-mcp-config",
            "--mcp-config",
            str(runtime.agent_home / "mcp.json"),
        ]
        if self.config.load_trajectory is not None or self._cli_started:
            command.extend(["--resume", session_id])
        else:
            command.extend(["--session-id", session_id])
        return command

    async def _start_cli_turn(
        self, command: list[str], env: dict[str, str], pipe_stdin: bool,
    ) -> asyncio.subprocess.Process:
        # A failed input check also settles the Turn as ERROR, before any CLI session exists.
        process = await super()._start_cli_turn(command, env, pipe_stdin)
        self._cli_started = True
        return process

    def supports_attachments(self, turn_input: HarnessType.HarnessInput) -> bool:
        return all(item.source == "path" for item in turn_input.attachments)

    def _image_input(self, turn_input: HarnessType.HarnessInput) -> bytes:
        # Native @mentions alter the prompt and collapse duplicate files.
        paths = [item.value for item in turn_input.attachments]
        content: list[dict] = [{"type": "text", "text": turn_input.prompt}]
        for image in validated_images(self.config.runtime.agent_workspace, paths):
            content.append({"type": "image", "source": {
                "type": "base64", "media_type": f"image/{image.kind}",
                "data": base64.b64encode(image.read()).decode("ascii"),
            }})
        message = {"type": "user", "message": {"role": "user", "content": content}}
        return json.dumps(message).encode() + b"\n"

    async def _run(self, turn_input: HarnessType.HarnessInput) -> list[dict]:
        command = self.build_command(None if turn_input.attachments else turn_input.prompt)
        packet = await asyncio.to_thread(self._image_input, turn_input) if turn_input.attachments else None
        runtime = self.config.runtime
        if self._trajectory_compaction is not None:
            await self._trajectory_compaction.refresh()
        environment = {
            "HOME": str(runtime.agent_home.parent),
            "CLAUDE_CONFIG_DIR": str(runtime.agent_home),
            "ANTHROPIC_BASE_URL": self.model_proxy_url,
            "ANTHROPIC_AUTH_TOKEN": "local-key",
            "ANTHROPIC_API_KEY": "",
            "CLAUDE_CODE_TOTAL_TOKENS_REMINDER": "off",
            "CLAUDE_CODE_GATEWAY_HINT_HEADERS": "1",
        }
        if self.config.model_id is not None:
            for name in ("ANTHROPIC_MODEL", "ANTHROPIC_DEFAULT_OPUS_MODEL",
                         "ANTHROPIC_DEFAULT_SONNET_MODEL", "ANTHROPIC_DEFAULT_HAIKU_MODEL",
                         "ANTHROPIC_DEFAULT_FABLE_MODEL",
                         "ANTHROPIC_SMALL_FAST_MODEL", "CLAUDE_CODE_SUBAGENT_MODEL"):
                environment[name] = self.config.model_id
            environment["CLAUDE_CODE_SUBAGENT_MODEL_FORCE"] = "1"
        env = merge_environment(self.config.env, environment)
        return await self._run_cli_turn_with_events(command, env=env, input_bytes=packet)

    def _parse_events(self, output) -> list[dict]:
        events = super()._parse_events(output)
        completed = False
        for event in events:
            if (event.get("type") != "result" or event.get("parent_tool_use_id") is not None
                    or event.get("session_id", self.resume_session_id) != self.resume_session_id):
                continue
            if event.get("is_error"):
                reason = str(event.get("result", event.get("errors", "unknown failure")))[:4000]
                raise HarnessTransportError(f"Claude Code reported an unsuccessful result: {reason}")
            completed = True
        if events and not completed:
            raise HarnessTransportError("Claude Code stream ended before the result")
        return events

    async def stop(self) -> HarnessType.HarnessStopResult:
        return await self.stop_cli_turn()

    async def close(self) -> None:
        if self.closed:
            return
        await super().close()
