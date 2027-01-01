from __future__ import annotations

import contextlib
from typing import Callable, cast
from pathlib import Path

from acp import PROTOCOL_VERSION, schema as ACPSchema, spawn_agent_process
from agent_server.harnesses.acp.tool import HarnessACPClient, build_mcp_servers
from agent_server.harnesses.base import BaseHarness, home_path
from agent_server.harnesses.registry import HarnessRegister
from agent_server.types import harness as HarnessType
from agent_server.types.errors import HarnessTransportError
from agent_server.utils.process import (
    materialize_skills,
    merge_environment,
    resolve_executable,
)
@HarnessRegister(
    harness_id="acp"
)
class ACPHarness(BaseHarness):
    def __init__(
        self,
        config: HarnessType.HarnessConfig,
        context: HarnessType.HarnessContext,
    ) -> None:
        super().__init__(config, context)
        # ACP Client is a Protocol with optional callbacks; the SDK permits partial
        # clients at runtime. Preserve its inherited defaults and concrete constructor.
        self._client = cast(Callable[[], HarnessACPClient], HarnessACPClient)()
        self._manager = None
        self._connection = None
        self._process = None

    @classmethod
    def defaults(cls) -> HarnessType.HarnessDefaults:
        home = home_path(".agents")
        return HarnessType.HarnessDefaults(
            agent_workspace=Path.cwd(),
            agent_home=home,
        )

    async def initialize(self) -> None:
        self.executable = resolve_executable(self.config, "acp-agent")
        await self.check_version()
        materialize_skills(
            self.config,
            self.config.runtime.agent_workspace / ".agents" / "skills",
        )
        env = merge_environment(
            self.config.env,
            {"MODEL_PROXY_URL": self.model_proxy_url},
        )
        if self.config.model_id is not None:
            env["MODEL_PROXY_MODEL_ID"] = self.config.model_id
        self._manager = spawn_agent_process(
            self._client,
            self.executable,
            env=env,
            cwd=self.config.runtime.agent_workspace,
        )
        try:
            self._connection, self._process = await self._manager.__aenter__()
            await self._connection.initialize(protocol_version=PROTOCOL_VERSION)
            session = await self._connection.new_session(
                cwd=str(self.config.runtime.agent_workspace),
                mcp_servers=build_mcp_servers(self.config.mcp_servers),
            )
            self.resume_session_id = str(session.session_id)
        except BaseException:
            self.status = HarnessType.HarnessStatus.ERROR
            await self.close()
            raise

    async def _run(self, turn_input: HarnessType.HarnessInput) -> None:
        session_id = self.resume_session_id
        if self._connection is None or session_id is None:
            raise HarnessTransportError("ACP Harness is not initialized")
        self.status = HarnessType.HarnessStatus.RUNNING
        try:
            await self._connection.prompt(
                session_id=session_id,
                prompt=[ACPSchema.TextContentBlock(type="text", text=turn_input.prompt)],
            )
        except BaseException:
            self.status = HarnessType.HarnessStatus.ERROR
            raise
        self.status = HarnessType.HarnessStatus.COMPLETED

    async def stop(self) -> HarnessType.HarnessStopResult:
        session_id = self.resume_session_id
        if (
            self.status
            in {
                HarnessType.HarnessStatus.IDLE,
                HarnessType.HarnessStatus.COMPLETED,
            }
            or self._connection is None
            or session_id is None
        ):
            return HarnessType.HarnessStopResult(
                HarnessType.HarnessStopStatus.STOPPED
            )
        try:
            self.status = HarnessType.HarnessStatus.ERROR
            await self._connection.cancel(session_id=session_id)
            return HarnessType.HarnessStopResult(
                HarnessType.HarnessStopStatus.ACCEPTED
            )
        except Exception as exc:
            return HarnessType.HarnessStopResult(
                HarnessType.HarnessStopStatus.UNKNOWN,
                str(exc),
            )

    async def close(self) -> None:
        manager = self._manager
        self._manager = None
        self._connection = None
        self._process = None
        self.resume_session_id = None
        if manager is not None:
            with contextlib.suppress(Exception):
                await manager.__aexit__(None, None, None)
        await super().close()
