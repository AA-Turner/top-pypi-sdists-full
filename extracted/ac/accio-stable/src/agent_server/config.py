"""Agent Server command-line configuration parsing."""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Optional, Sequence

from agent_server.types.config import (
    AgentServerConfig,
    ModelProxyLauncherConfig,
    TimeoutConfig,
)
from agent_server.utils.cli import (
    absolute_path,
    optional_port,
    positive_float,
    positive_int,
    server_port,
)
from model_proxy.types.telemetry import LangfuseConfig, validate_instance_name


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="stable-agent-server")
    parser.add_argument("--host", default="0.0.0.0")
    parser.add_argument("--port", type=server_port, default=8080)
    parser.add_argument(
        "--log-level",
        choices=("debug", "info", "warning", "error"),
        default="info",
    )
    parser.add_argument("--max-turn-records", type=positive_int, default=200)
    parser.add_argument(
        "--server-runtime-root",
        type=absolute_path,
        default=Path("/agent-server"),
    )
    parser.add_argument("--initialize-timeout", type=positive_float, default=60.0)
    parser.add_argument("--turn-timeout", type=positive_float, default=960.0)
    parser.add_argument("--stop-timeout", type=positive_float, default=30.0)
    parser.add_argument("--proxy-start-timeout", type=positive_float, default=60.0)
    parser.add_argument("--proxy-drain-timeout", type=positive_float, default=30.0)
    parser.add_argument("--shutdown-timeout", type=positive_float, default=30.0)
    parser.add_argument("--model-proxy-port", type=optional_port, default=0)
    parser.add_argument(
        "--model-proxy-health-check-interval",
        type=positive_float,
        default=0.2,
    )
    parser.add_argument("--model-proxy-name", default="agent")
    parser.add_argument("--langfuse-base-url")
    parser.add_argument("--langfuse-public-key")
    parser.add_argument("--langfuse-secret-key")
    parser.add_argument("--langfuse-environment", default="default")
    return parser


def parse_config(argv: Optional[Sequence[str]] = None) -> AgentServerConfig:
    parser = build_parser()
    args = parser.parse_args(argv)
    langfuse = None
    try:
        validate_instance_name(args.model_proxy_name)
        if any(value is not None for value in (
                args.langfuse_base_url, args.langfuse_public_key, args.langfuse_secret_key)):
            langfuse = LangfuseConfig(args.langfuse_base_url or "", args.langfuse_public_key or "",
                                     args.langfuse_secret_key or "", args.langfuse_environment)
            langfuse.validate()
    except ValueError as exc:
        parser.error(str(exc))
    return AgentServerConfig(
        host=args.host,
        port=args.port,
        log_level=args.log_level,
        server_root=args.server_runtime_root,
        max_turn_records=args.max_turn_records,
        timeouts=TimeoutConfig(
            initialize_seconds=args.initialize_timeout,
            turn_seconds=args.turn_timeout,
            stop_seconds=args.stop_timeout,
            proxy_start_seconds=args.proxy_start_timeout,
            proxy_drain_seconds=args.proxy_drain_timeout,
            shutdown_seconds=args.shutdown_timeout,
        ),
        model_proxy=ModelProxyLauncherConfig(
            port=args.model_proxy_port,
            health_check_interval_seconds=args.model_proxy_health_check_interval,
            langfuse=langfuse, instance_name=args.model_proxy_name,
        ),
    )
