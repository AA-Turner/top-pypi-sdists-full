from __future__ import annotations

from pathlib import Path
from typing import Any
from uuid import uuid4

from agent_server.harnesses.base import BaseHarness, home_path
from agent_server.harnesses.openclaw.tool import mcp_server_definition
from agent_server.harnesses.registry import HarnessRegister
from agent_server.types import harness as HarnessType
from agent_server.types.errors import HarnessTransportError
from agent_server.utils.process import (
    deep_merge,
    merge_environment,
    read_settings,
    resolve_executable,
    write_json,
)


@HarnessRegister(harness_id="openclaw")
class OpenClawHarness(BaseHarness):
    def __init__(
        self,
        config: HarnessType.HarnessConfig,
        context: HarnessType.HarnessContext,
    ) -> None:
        super().__init__(config, context)
        self.resume_session_id = "agent:main:%s" % uuid4()

    @classmethod
    def defaults(cls) -> HarnessType.HarnessDefaults:
        home = home_path(".openclaw")
        workspace = home / "workspace"
        return HarnessType.HarnessDefaults(
            agent_workspace=workspace,
            agent_home=home,
            skills_path=workspace / "skills",
        )

    def build_config(self) -> dict[str, Any]:
        if isinstance(self.config.settings, Path):
            user = read_settings(self.config.settings)
        else:
            user = dict(self.config.settings)
        model_id = self.config.model_id or "default"
        model_ref = "model-proxy/" + model_id
        managed = {
            "agents": {
                "defaults": {
                    "workspace": str(self.config.runtime.agent_workspace),
                    "model": {"primary": model_ref},
                    "models": {model_ref: {"alias": "Proxy Model"}},
                }
            },
            "models": {
                "mode": "merge",
                "providers": {
                    "model-proxy": {
                        "baseUrl": "%s/v1" % self.model_proxy_url,
                        "apiKey": "local-key",
                        "api": "openai-completions",
                        "models": [{"id": model_id, "name": "Proxy Model"}],
                    }
                },
            },
            "mcp": {
                "servers": {
                    name: mcp_server_definition(item)
                    for name, item in self.config.mcp_servers.items()
                }
            },
        }
        result = deep_merge(user, managed)
        result.pop("gateway", None)
        result["mcp"] = managed["mcp"]
        return result

    async def initialize(self) -> None:
        try:
            self.executable = resolve_executable(self.config, "openclaw")
            await self.check_version()
            write_json(
                self.config.runtime.agent_home / "openclaw.json",
                self.build_config(),
            )
        except BaseException:
            self.status = HarnessType.HarnessStatus.ERROR
            raise

    def build_command(self, prompt: str) -> list[str]:
        session_id = self.resume_session_id
        if self.closed:
            raise HarnessTransportError("OpenClaw Harness is closed")
        if self.executable is None or session_id is None:
            raise HarnessTransportError("OpenClaw is not initialized")
        return [
            self.executable,
            "agent",
            "--local",
            "--agent",
            "main",
            "--session-key",
            session_id,
            "--message",
            prompt,
            "--json",
            "--timeout",
            "0",
        ]

    async def _run(self, turn_input: HarnessType.HarnessInput) -> None:
        command = self.build_command(turn_input.prompt)
        runtime = self.config.runtime
        await self.execute_cli_turn(
            command,
            env=merge_environment(
                self.config.env,
                {
                    "HOME": str(runtime.agent_home.parent),
                    "OPENCLAW_CONFIG_PATH": str(runtime.agent_home / "openclaw.json"),
                    "OPENCLAW_STATE_DIR": str(runtime.agent_home),
                },
            ),
        )

    async def stop(self) -> HarnessType.HarnessStopResult:
        return await self.stop_cli_turn()

    async def close(self) -> None:
        if self.closed:
            return
        await super().close()
