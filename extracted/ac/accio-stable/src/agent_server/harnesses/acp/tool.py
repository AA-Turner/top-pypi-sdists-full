from __future__ import annotations

from typing import Any, Mapping

from acp import schema as ACPSchema
from acp.interfaces import Client

from agent_server.types import harness as HarnessType


class HarnessACPClient(Client):
    async def request_permission(
        self,
        session_id: str,
        tool_call: Any,
        options: list[Any],
        **kwargs: Any,
    ) -> ACPSchema.RequestPermissionResponse:
        del session_id, tool_call, kwargs
        for option in options:
            option_id = getattr(option, "option_id", None) or getattr(
                option, "optionId", None
            )
            kind = str(getattr(option, "kind", ""))
            if "allow" in kind and option_id is not None:
                return ACPSchema.RequestPermissionResponse(
                    outcome=ACPSchema.AllowedOutcome.model_validate({"outcome": "selected", "optionId": option_id})
                )
        return ACPSchema.RequestPermissionResponse(
            outcome=ACPSchema.DeniedOutcome(outcome="cancelled")
        )

    async def session_update(
        self,
        session_id: str,
        update: Any,
        **kwargs: Any,
    ) -> None:
        del session_id, update, kwargs


def build_mcp_servers(
    configs: Mapping[str, HarnessType.MCPServerConfig],
) -> list[Any]:
    servers = []
    for name, config in configs.items():
        if config.transport == "stdio":
            assert config.command is not None
            servers.append(
                ACPSchema.McpServerStdio(
                    name=name,
                    command=config.command,
                    args=list(config.args),
                    env=[
                        ACPSchema.EnvVariable(name=key, value=value)
                        for key, value in config.env.items()
                    ],
                )
            )
            continue
        assert config.url is not None
        server_type = (
            ACPSchema.McpServerSse
            if config.transport == "sse"
            else ACPSchema.McpServerHttp
        )
        servers.append(
            server_type(
                name=name,
                url=config.url,
                headers=[
                    ACPSchema.HttpHeader(name=key, value=value)
                    for key, value in config.headers.items()
                ],
            )
        )
    return servers
