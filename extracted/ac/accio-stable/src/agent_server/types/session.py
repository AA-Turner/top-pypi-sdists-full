from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Mapping, Optional

from model_proxy.types.config import ModelProxyProviderConfig
from model_proxy.types.artifacts import ArtifactsConfig

from agent_server.types.harness import HarnessConfig


@dataclass(frozen=True)
class CreateSessionInput:
    harness_id: str
    session_id: Optional[str]
    model: ModelProxyProviderConfig
    harness_config: HarnessConfig
    metadata: Mapping[str, Any]
    artifacts: ArtifactsConfig


@dataclass(frozen=True)
class CreateSessionResult:
    status: str
    context: Mapping[str, Any]
    config: Mapping[str, Any]
