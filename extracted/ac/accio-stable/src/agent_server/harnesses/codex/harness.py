from __future__ import annotations

from pathlib import Path

from agent_server.harnesses.base import BaseHarness, home_path
from agent_server.harnesses.codex.tool import (
    config_arguments,
    mcp_server_definition,
)
from agent_server.harnesses.registry import HarnessRegister
from agent_server.types import harness as HarnessType
from agent_server.types.errors import HarnessTransportError
from agent_server.utils.process import merge_environment, resolve_executable


@HarnessRegister(harness_id="codex")
class CodexHarness(BaseHarness):
    def __init__(
        self,
        config: HarnessType.HarnessConfig,
        context: HarnessType.HarnessContext,
    ) -> None:
        super().__init__(config, context)
        self._config_arguments: list[str] = []

    @classmethod
    def defaults(cls) -> HarnessType.HarnessDefaults:
        home = home_path(".codex")
        return HarnessType.HarnessDefaults(
            agent_workspace=Path.cwd(),
            agent_home=home,
            settings_path=home / "config.toml",
            skills_path=home / "skills",
        )

    async def initialize(self) -> None:
        try:
            self.executable = resolve_executable(self.config, "codex")
            await self.check_version()
            managed_config = {
                "model": self.config.model_id or "default",
                "model_provider": "accio-model-proxy",
                "model_providers": {
                    "accio-model-proxy": {
                        "name": "Accio Model Proxy",
                        "base_url": "%s/v1" % self.model_proxy_url,
                        "env_key": "ACCIO_MODEL_PROXY_API_KEY",
                        "wire_api": "responses",
                    }
                },
                "mcp_servers": {
                    name: mcp_server_definition(server)
                    for name, server in self.config.mcp_servers.items()
                },
            }
            self._config_arguments = config_arguments(managed_config)
        except BaseException:
            self.status = HarnessType.HarnessStatus.ERROR
            raise

    def build_command(self, prompt: str) -> list[str]:
        if self.closed:
            raise HarnessTransportError("Codex Harness is closed")
        if self.executable is None:
            raise HarnessTransportError("Codex is not initialized")
        command = [self.executable, "exec"]
        if self.status is not HarnessType.HarnessStatus.IDLE:
            command.extend(["resume", "--last"])
        command.extend(
            [
                "--json",
                "--skip-git-repo-check",
                "--dangerously-bypass-approvals-and-sandbox",
                *self._config_arguments,
                prompt,
            ]
        )
        return command

    async def _run(self, turn_input: HarnessType.HarnessInput) -> None:
        runtime = self.config.runtime
        await self.execute_cli_turn(
            self.build_command(turn_input.prompt),
            env=merge_environment(
                self.config.env,
                {
                    "CODEX_HOME": str(runtime.agent_home),
                    "ACCIO_MODEL_PROXY_API_KEY": "local-key",
                },
            ),
        )

    async def stop(self) -> HarnessType.HarnessStopResult:
        return await self.stop_cli_turn()

    async def close(self) -> None:
        if self.closed:
            return
        await super().close()
        self._config_arguments = []
