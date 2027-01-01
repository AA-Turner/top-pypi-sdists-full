from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
from datetime import datetime
from typing import TYPE_CHECKING, Optional
from uuid import uuid4

from agent_server.store import TrajectoryStorage
from agent_server.utils.time import utcnow

if TYPE_CHECKING:
    from model_proxy.server import ModelProxyServer

    from agent_server.harnesses.base import BaseHarness
    from agent_server.types.state import ErrorInfo


@dataclass
class TurnExecution:
    """One execution owner, retained until its scope and task are settled."""

    turn_id: str
    stop_requested: asyncio.Event = field(default_factory=asyncio.Event)
    scope_id: Optional[str] = None
    run_task: Optional[asyncio.Task] = None
    cleanup_errors: list[dict] = field(default_factory=list)
    outcome_decided: bool = False


@dataclass
class SessionRuntime:
    """Process-owned objects and creation facts for the unique Session slot.

    The runtime is registered before resource initialization and intentionally
    remains registered after initialization failure or Session cleanup. This
    makes the runtime itself the durable proof that the process-wide Create
    opportunity has been consumed, while ``AgentServerState.sessions`` remains
    reserved for successfully published API state.
    """

    harness: BaseHarness
    model_proxy: ModelProxyServer
    trajectory_storage: TrajectoryStorage = field(default_factory=TrajectoryStorage)
    id: str = field(default_factory=lambda: "runtime-%s" % uuid4().hex, init=False)
    created_at: datetime = field(default_factory=utcnow, init=False)
    initialized_at: Optional[datetime] = None
    initialization_error: Optional[ErrorInfo] = None
    turn_task: Optional[asyncio.Task] = None
    cleanup_task: Optional[asyncio.Task] = None
    execution: Optional[TurnExecution] = None
    trajectory_write_failed: bool = False
