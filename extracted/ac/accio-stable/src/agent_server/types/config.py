from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Literal
from model_proxy.types.telemetry import LangfuseConfig


@dataclass(frozen=True)
class TimeoutConfig:
    initialize_seconds: float
    turn_seconds: float
    stop_seconds: float
    proxy_start_seconds: float
    proxy_drain_seconds: float
    shutdown_seconds: float


@dataclass(frozen=True)
class ModelProxyLauncherConfig:
    port: int
    health_check_interval_seconds: float
    langfuse: LangfuseConfig | None = None
    instance_name: str = "agent"


@dataclass(frozen=True)
class AgentServerConfig:
    host: str
    port: int
    log_level: Literal["debug", "info", "warning", "error"]
    server_root: Path
    max_turn_records: int
    timeouts: TimeoutConfig
    model_proxy: ModelProxyLauncherConfig

    @property
    def max_sessions(self) -> Literal[1]:
        return 1
