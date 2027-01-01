from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Literal, Mapping, Optional, Tuple, TypeAlias, Union


JSONValue: TypeAlias = Union[
    None,
    bool,
    int,
    float,
    str,
    List["JSONValue"],
    Dict[str, "JSONValue"],
]
HarnessSettings = Union[Mapping[str, JSONValue], Path]
ACCIO_WORK_START_DAEMON_TIMEOUT = 30.0


@dataclass(frozen=True)
class StandardSettings:
    subagents: Optional[bool] = None
    web_search: Optional[bool] = None
    web_fetch: Optional[bool] = None
    max_context_tokens: Optional[int] = None
    auto_compact: Optional[bool] = None
    auto_compact_window_tokens: Optional[int] = None
    auto_compact_threshold_percent: Optional[int] = None


@dataclass(frozen=True)
class MCPServerConfig:
    transport: Literal["stdio", "streamable_http", "sse"] = "stdio"
    command: Optional[str] = None
    args: Tuple[str, ...] = ()
    env: Mapping[str, str] = field(default_factory=dict)
    cwd: Optional[Path] = None
    url: Optional[str] = None
    headers: Mapping[str, str] = field(default_factory=dict)


@dataclass(frozen=True)
class HarnessRuntimeConfig:
    agent_workspace: Path
    agent_home: Path
    settings_path: Optional[Path] = None
    skills_path: Optional[Path] = None


@dataclass(frozen=True)
class HarnessDefaults:
    agent_workspace: Path
    agent_home: Path
    settings_path: Optional[Path] = None
    skills_path: Optional[Path] = None


@dataclass(frozen=True)
class LoadTrajectoryConfig:
    mode: Literal["sft", "native"]
    path: str


@dataclass(frozen=True)
class HarnessConfig:
    executor: Optional[str]
    skills: Tuple[Path, ...]
    mcp_servers: Mapping[str, MCPServerConfig]
    settings: HarnessSettings
    env: Mapping[str, str]
    runtime: HarnessRuntimeConfig
    model_id: Optional[str] = None
    accio_work_plugins: Tuple[Path, ...] = ()
    load_trajectory: Optional[LoadTrajectoryConfig] = None
    accio_work_start_daemon_timeout: float = ACCIO_WORK_START_DAEMON_TIMEOUT


@dataclass(frozen=True)
class HarnessContext:
    """Immutable Run binding supplied to one Agent Harness.

    Model routing and listener details remain private to the Session runtime.
    """

    session_id: str
    metadata: Mapping[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class ImageAttachment:
    source: Literal["path", "url"]
    value: str


@dataclass(frozen=True)
class HarnessInput:
    prompt: str
    attachments: tuple[ImageAttachment, ...] = ()


class HarnessStopStatus(str, Enum):
    UNSUPPORTED = "unsupported"
    ACCEPTED = "accepted"
    STOPPED = "stopped"
    UNKNOWN = "unknown"


class HarnessStatus(str, Enum):
    IDLE = "idle"
    RUNNING = "running"
    ERROR = "error"
    COMPLETED = "completed"


@dataclass(frozen=True)
class HarnessStopResult:
    status: HarnessStopStatus
    message: Optional[str] = None
