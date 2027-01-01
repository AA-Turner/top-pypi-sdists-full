"""An app's configuration and the commits of the files beside it."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel

from action_platform.remote.schemas.apps import AppIntegration
from action_platform.remote.schemas.base import Open


class Configuration(BaseModel):
    tables: dict[str, Any]


class ConfigurationChanged(Open):
    installed: list[str] | None = None


class Committed(Open):
    sha: str
    branch: str
    pushed: bool
    pull_request: dict[str, Any] | None = None


class Initialized(Open):
    id: str
    registry_id: str
    name: str
    pushed: bool
    integration: AppIntegration | None = None
