from __future__ import annotations

import asyncio
import json
import os
import re
import sys
from collections.abc import Mapping
from pathlib import Path
from uuid import uuid4

from agent_server.harnesses.accio_work.session_history import read_conversation
from agent_server.harnesses.base import BaseHarness, home_path
from agent_server.harnesses.session_history import LoadedTrajectory, NativeHistory
from agent_server.harnesses.registry import HarnessRegister
from agent_server.types import harness as HarnessType
from agent_server.types.errors import HarnessTransportError
from agent_server.types.llmcall import LLMAgentRole, LLMCallAttribution
from agent_server.utils.process import merge_environment, resolve_executable
from model_proxy.types.llmcall import LLMCallContext


_CLEANUP_FILE_ENV = "ACCIO_WORK_CLEANUP_FILE"
_ATTRIBUTION_PREFIX = "x-accio-work-"
_ATTRIBUTION_FIELDS = ("agent-role", "agent-id", "parent-agent-id", "agent-type")
_ATTRIBUTION_VALUE = re.compile(r"[!-~]{1,512}")


@HarnessRegister(harness_id="accio-work", implemented=True, version=">=0.36.0")
class AccioWorkHarness(BaseHarness):
    """Run native Accio Work inside the Stable Turn lifecycle."""

    def __init__(self, config: HarnessType.HarnessConfig, context: HarnessType.HarnessContext) -> None:
        super().__init__(config, context)
        self._cleanup_receipt: Path | None = None

    async def load_trajectory(self, trajectory: LoadedTrajectory | NativeHistory) -> None:
        packet: dict = {"plugins": [str(path) for path in self.config.accio_work_plugins]}
        if isinstance(trajectory, NativeHistory):
            packet.update(messages=trajectory.history, version=trajectory.version)
        else:
            packet["messages"] = trajectory.messages
        await self.execute_cli_turn(
            self._native_command("--load-trajectory"), env=self._launch_environment(),
            input_bytes=await asyncio.to_thread(lambda: json.dumps(packet, ensure_ascii=False).encode()),
        )
        self.status = HarnessType.HarnessStatus.IDLE

    async def export_native_history(self) -> NativeHistory:
        assert self.resume_session_id
        home = self.config.runtime.agent_home / ("native-" + self.resume_session_id)
        return await asyncio.to_thread(read_conversation, home)

    def register_model_proxy_hooks(self) -> None:
        super().register_model_proxy_hooks()
        if self._llmcall_preparation_disposer is None:
            proxy = self.session_runtime.model_proxy
            self._llmcall_preparation_disposer = proxy.register_llmcall_request_preparation(
                self.prepare_llmcall_request,
                request_headers=tuple(_ATTRIBUTION_PREFIX + field for field in _ATTRIBUTION_FIELDS),
                can_skip_step=False,
            )

    @staticmethod
    def normalize_llmcall_headers(request_headers: Mapping[str, str]) -> dict[str, str]:
        """Map only verified execution metadata supplied by the Work bridge."""
        native = {name.lower(): value for name, value in request_headers.items()}

        def value(field: str) -> str | None:
            item = native.get(_ATTRIBUTION_PREFIX + field, "")
            return item if _ATTRIBUTION_VALUE.fullmatch(item) else None

        role = value("agent-role")
        agent_id = value("agent-id")
        if agent_id is None or role not in (LLMAgentRole.MAIN, LLMAgentRole.SUBAGENT):
            return LLMCallAttribution().headers()
        parent = value("parent-agent-id") if role == LLMAgentRole.SUBAGENT else None
        return LLMCallAttribution(
            agent_role=LLMAgentRole(role),
            agent_id=agent_id,
            parent_agent_id=parent if parent != agent_id else None,
            agent_type=value("agent-type"),
        ).headers()

    def _prepare_llmcall_headers(self, context: LLMCallContext) -> dict[str, str]:
        return self.normalize_llmcall_headers(context.request_headers)

    @classmethod
    def defaults(cls) -> HarnessType.HarnessDefaults:
        home = home_path(".accio-work")
        return HarnessType.HarnessDefaults(
            agent_workspace=Path.cwd(),
            agent_home=home,
        )

    async def initialize(self) -> None:
        if not self.config.model_id:
            raise HarnessTransportError("Accio Work requires a model ID")
        executable = resolve_executable(self.config, "accio-cli")
        if not os.access(executable, os.X_OK):
            raise HarnessTransportError("Accio Work executor is not executable")
        self.executable = executable
        self.resume_session_id = uuid4().hex
        if self.config.accio_work_plugins and self.config.load_trajectory is None:
            await self.execute_cli_turn(
                self._native_command("--prepare-plugins"),
                env=self._launch_environment(),
                input_bytes=json.dumps([str(path) for path in self.config.accio_work_plugins]).encode(),
            )
            self.status = HarnessType.HarnessStatus.IDLE

    def _native_command(self, *options: str) -> list[str]:
        assert self.executable is not None
        return [
            sys.executable, "-I", "-m", "agent_server.harnesses.accio_work.native", self.executable,
            "--start-daemon-timeout", str(self.config.accio_work_start_daemon_timeout), *options,
        ]

    def _launch_environment(self) -> dict[str, str]:
        assert self.resume_session_id is not None and self.config.model_id is not None
        return merge_environment(self.config.env, {
            "ACCIO_WORK_MODEL_ID": self.config.model_id,
            "ACCIO_WORK_SESSION_ID": self.resume_session_id,
            "ACCIO_WORK_HOME": str(self.config.runtime.agent_home),
        })

    def supports_attachments(self, turn_input: HarnessType.HarnessInput) -> bool:
        return self.config.executor is None and all(item.source == "url" for item in turn_input.attachments)

    async def _run(self, turn_input: HarnessType.HarnessInput) -> list[dict] | None:
        if self.executable is None or self.resume_session_id is None or self.config.model_id is None:
            raise HarnessTransportError("Accio Work is not initialized")
        self._release_receipt()
        home = self.config.runtime.agent_home
        env = self._launch_environment()
        env["ACCIO_WORK_MODEL_PROXY_ENDPOINT"] = f"{self.model_proxy_url}/v1/chat/completions"
        if self.config.executor is None:
            options = ["--use-plugins"] if self.config.accio_work_plugins else []
            if self.config.load_trajectory is not None:
                options.append("--require-resume")
            if turn_input.attachments:
                options.append("--attachments")
                packet = json.dumps({
                    "prompt": turn_input.prompt, "attachments": [item.value for item in turn_input.attachments],
                }).encode()
            else:
                packet = turn_input.prompt.encode("utf-8")
            return await self._run_cli_turn_with_events(
                self._native_command(*options), env=env, input_bytes=packet,
            )
        receipt = home / f".work-cleanup-{uuid4().hex}"
        await self.execute_cli_turn(
            [self.executable],
            env={**env, _CLEANUP_FILE_ENV: str(receipt)},
            input_bytes=turn_input.prompt.encode("utf-8"),
        )
        if not receipt.is_file():
            self.status = HarnessType.HarnessStatus.ERROR
            raise HarnessTransportError("Accio Work executor did not confirm cleanup")

    async def _start_cli_turn(
        self, command: list[str], env: dict[str, str], pipe_stdin: bool,
    ) -> asyncio.subprocess.Process:
        process = await super()._start_cli_turn(command, env, pipe_stdin)
        receipt = env.get(_CLEANUP_FILE_ENV) if self.config.executor else None
        self._cleanup_receipt = Path(receipt) if receipt else None
        return process

    async def stop(self) -> HarnessType.HarnessStopResult:
        result = await self.stop_cli_turn()
        if (result.status is HarnessType.HarnessStopStatus.STOPPED
                and self._cleanup_receipt is not None and not self._cleanup_receipt.is_file()):
            return HarnessType.HarnessStopResult(
                HarnessType.HarnessStopStatus.UNKNOWN, "Accio Work executor did not confirm cleanup",
            )
        return result

    async def close(self) -> None:
        await super().close()
        self._release_receipt()

    def _release_receipt(self) -> None:
        if self._cleanup_receipt is not None:
            if not self._cleanup_receipt.is_file():
                raise HarnessTransportError("Accio Work executor did not confirm cleanup")
            self._cleanup_receipt.unlink()
            self._cleanup_receipt = None
