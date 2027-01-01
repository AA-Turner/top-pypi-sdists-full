from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Mapping, Optional

from agent_server.types.harness import HarnessInput
from model_proxy.types.reports import TurnScopeReport


class ServerStatus(str, Enum):
    IDLE = "idle"
    INITIALIZING = "initializing"
    READY = "ready"
    ERROR = "error"
    SHUTTING_DOWN = "shutting_down"


class CleanupStatus(str, Enum):
    NOT_STARTED = "not_started"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


@dataclass(frozen=True)
class ErrorInfo:
    code: str
    message: str
    details: Mapping[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class SessionContextRecord:
    runtime_id: str
    harness_id: str
    session_id: str
    metadata: Mapping[str, Any]
    created_at: datetime


@dataclass
class TurnRecord:
    turn_id: str
    request_fingerprint: str
    input: HarnessInput
    metadata: Mapping[str, Any]
    outputs: Optional[List[Mapping[str, Any]]]
    usage: Optional[Mapping[str, Any]]
    backend_session_id: Optional[str]
    error: Optional[ErrorInfo]
    stop_requested_at: Optional[datetime]
    created_at: datetime
    updated_at: datetime
    completed_at: Optional[datetime] = None
    proxy_report: Optional[TurnScopeReport] = None


@dataclass
class CleanupRecord:
    status: CleanupStatus = CleanupStatus.NOT_STARTED
    reason: Optional[str] = None
    error: Optional[ErrorInfo] = None
    started_at: Optional[datetime] = None
    finished_at: Optional[datetime] = None


@dataclass
class SessionRecord:
    session_id: str
    harness_id: str
    backend_session_id: Optional[str]
    history: List[Mapping[str, Any]]
    turns: Dict[str, TurnRecord]
    active_turn_id: Optional[str]
    cleanup: CleanupRecord
    created_at: datetime
    updated_at: datetime


@dataclass
class StateLocks:
    lifecycle: asyncio.Lock = field(default_factory=asyncio.Lock)
    turn: asyncio.Lock = field(default_factory=asyncio.Lock)
    runtime: asyncio.Lock = field(default_factory=asyncio.Lock)


@dataclass
class AgentServerState:
    server_status: ServerStatus = ServerStatus.IDLE
    contexts: Dict[str, SessionContextRecord] = field(default_factory=dict)
    sessions: Dict[str, SessionRecord] = field(default_factory=dict)
    last_error: Optional[ErrorInfo] = None
    locks: StateLocks = field(default_factory=StateLocks)
