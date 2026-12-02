"""Plugin base classes and context."""

from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import aiosqlite
    from fastapi import APIRouter

    from agntspace.activity.decisions import DecisionLogger
    from agntspace.activity.logger import ActivityLogger
    from agntspace.agent.registry import ToolRegistry
    from agntspace.automation.work_queue import WorkQueue
    from agntspace.infra.config import Settings
    from agntspace.infra.credentials import CredentialStore
    from agntspace.llm.base import LLMProvider
    from agntspace.memory.conversation import ConversationMemory
    from agntspace.plugins.hooks import HookBus
    from agntspace.skills.loader import SkillLoader
    from agntspace.vault.reader import VaultReader
    from agntspace.vault.writer import VaultWriter


@dataclass
class PluginContext:
    """Everything a plugin needs. Passed to init()."""

    registry: ToolRegistry
    vault: VaultReader
    vault_writer: VaultWriter
    llm: LLMProvider
    settings: Settings
    db: aiosqlite.Connection
    skill_loader: SkillLoader
    plugin_data_dir: Path
    log: logging.Logger
    hooks: HookBus | None = None
    activity_logger: ActivityLogger | None = None
    decisions: DecisionLogger | None = None
    # Optional: lets plugins post follow-up messages into chat conversations
    # (e.g. fire-and-forget jobs reporting completion into the originating
    # chat thread). Agent-origin callers are expected to look up the active
    # conversation id via ``agent.agent.current_conversation_id()``.
    conversation_memory: ConversationMemory | None = None
    # Optional: the central persistent work queue (PRD-P9). Lets plugins
    # route long-running jobs through it for restart-survival + retry +
    # fair scheduling instead of a bare in-process asyncio task. Register a
    # handler in ``async_init`` (``work_queue.register_handler(...)``) and
    # enqueue from the tool/route. Absent in minimal installs / tests, so
    # plugins must fall back to their own path when this is None.
    work_queue: WorkQueue | None = None
    # Optional: the encrypted credential store (Fernet AES-128). Lets plugins
    # that integrate a third-party OAuth provider (e.g. Microsoft Graph) store
    # tokens + client config encrypted at rest via one mechanism (Rule 7), per
    # CredentialStore.set/get/delete. Absent in minimal installs / tests; such
    # plugins must degrade gracefully when this is None.
    credential_store: CredentialStore | None = None


@dataclass
class PluginMeta:
    """Parsed from plugin.yaml."""

    name: str
    version: str
    title: str
    description: str
    author: str = ""
    license: str = "MIT"
    provides: dict = field(default_factory=lambda: {"tools": [], "skills": [], "integrations": [], "routes": []})
    contract_actions: list[str] = field(default_factory=list)
    # Fail CLOSED: a meta nobody explicitly enabled must not run. Every live
    # path sets this — discover() applies the user's persisted decision, or
    # `trusted` (True only for the wheel's bundled/) for never-seen plugins —
    # so this default is reached only by a future construction site that
    # forgets, which is exactly when it must be False. It WAS True, and that
    # default enabled-and-exec_module'd never-seen third-party plugins
    # (threat-model §9.15).
    enabled: bool = False
    path: Path = field(default_factory=Path)
    error: str = ""
    # Optional declarative UI panel descriptor — see plugins/UI_PANEL_SCHEMA.md.
    # When present, the /plugins page renders a generic <PluginPanel> using
    # the spec instead of (just) showing the enable/disable toggle. Format
    # is opaque to the loader: validated at render time on the frontend so
    # plugin authors get fail-soft behavior on schema drift.
    ui: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "version": self.version,
            "title": self.title,
            "description": self.description,
            "author": self.author,
            "license": self.license,
            "provides": self.provides,
            "contract_actions": self.contract_actions,
            "enabled": self.enabled,
            "path": str(self.path),
            "error": self.error,
            "ui": self.ui,
        }


class PluginBase(ABC):
    """Interface every plugin.py must implement."""

    @abstractmethod
    def init(self, ctx: PluginContext) -> None:
        """Initialize the plugin. Register tools, hooks, routes, etc.

        Sync — use this for tool/hook registration and lightweight setup.
        For async setup (DB connections, API calls, cache warming), override
        ``async_init`` instead.
        """

    async def async_init(self, ctx: PluginContext) -> None:
        """Optional async initialization, called after init().

        Override this when your plugin needs to do async work during setup —
        open aiosqlite connections, call external APIs, warm caches, etc.
        The default implementation is a no-op.
        """

    def get_router(self) -> APIRouter | None:
        """Optional: return a FastAPI APIRouter for custom endpoints."""
        return None

    def shutdown(self) -> None:
        """Optional cleanup on server shutdown."""
