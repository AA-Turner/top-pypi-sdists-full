"""The live dependencies a manager builds for each local Session, and the table of the Sessions
it holds in memory."""

import asyncio
from collections.abc import Awaitable, Callable, Mapping
from dataclasses import dataclass, field
from types import MappingProxyType
from typing import TYPE_CHECKING

from ...core import protocol as core_protocol
from ...runtime.agents.models import ChildLineage
from ...runtime.capabilities import (
    CapabilityRegistrationRegistry,
    McpCapabilityHost,
    MistralConnectorHost,
    SkillHost,
)
from ...runtime.capabilities.plugin_mount import PluginCatalog, PluginMount
from ...runtime.completion.budget import CompletionBudget
from ...runtime.completion.config import CompletionConfig
from ...runtime.completion.credentials import PerProviderCredentials, ProviderCredentialProvider
from ...runtime.completion.metadata import CompletionMetadata
from ...runtime.completion.provider import CompletionProvider
from ...runtime.completion.route_catalogue import CatalogueFetcherFactory
from ...runtime.processes import DEFAULT_BACKGROUND_PROCESS_LIMIT, BackgroundProcessGateway
from ...runtime.session.definition import SessionDefinition
from ...runtime.session.journal import SessionJournal
from ...runtime.tools.handler import BuiltinToolHandler, FilesystemHandler
from ...runtime.tools.processes import BackgroundProcessToolHandler
from .local_admission import LocalMessageFiles
from .local_execution import LocalSessionExecution, LocalSessionResource
from .local_record import LocalSessionBindingContext, LocalSessionRecord
from .models.state import Session

if TYPE_CHECKING:
    from ...runtime.sandbox import SandboxResource


@dataclass(frozen=True, slots=True)
class LocalSessionWorkspace:
    """Root-owned workspace and shared registrations, never execution-owned clients."""

    definition: SessionDefinition
    registrations: CapabilityRegistrationRegistry
    runtime_builtin_tools: Mapping[core_protocol.RuntimeBuiltinToolName, BuiltinToolHandler]
    command_environment: core_protocol.CommandEnvironment
    large_output: core_protocol.LargeOutputPolicy = field(
        default_factory=core_protocol.DisabledLargeOutputPolicy
    )
    filesystem: FilesystemHandler | None = None
    process_gateway: BackgroundProcessGateway | None = None
    process_limit: int = DEFAULT_BACKGROUND_PROCESS_LIMIT
    bash: core_protocol.BashSettings = field(default_factory=core_protocol.BashSettings)
    catalogs: core_protocol.CatalogPlacement | None = None


@dataclass(frozen=True, slots=True)
class LocalSessionBinding:
    """Live per-Session dependencies; only ``definition`` belongs in recovery state.

    Child factories borrow root workspace handlers, never its owned resources.
    Callable registrations are shared by default. Each Host builds its own
    capability adapters and completion provider. A binding that sets
    ``completion_provider_factory`` builds this Session's provider with it instead of the
    manager's, so Session Trees with different providers can share one manager.
    A binding that sets ``catalogue_fetcher_factory`` uses it to ask what this Session's model
    supports (limits, structured outputs, modalities, reasoning); ``no_completion_catalogue``
    asks no catalogue.
    ``completion_metadata`` goes on each of this Session's model calls, below the observation
    context's ids; when it omits ``call_type``, the Runtime supplies its default.

    A factory sets ``sandbox`` on a root Session only, and leaves it None on a child. When
    ``sandbox.durability`` is set, the root's Runtime coordinates the sandbox: it checkpoints it at
    idle and tells the model when a lost sandbox was replaced.

    A root Session's ``completion_budget`` is its Session Tree's: every model call of the root
    and of its subagents asks it before it starts. The root's first binding fixes it, or its
    absence, until the tree is forgotten: a Session that unloads and reloads keeps counting, and
    a later binding cannot give the root a budget that subagents still loaded would not see. A
    child's own budget is not read.
    """

    definition: SessionDefinition
    registrations: CapabilityRegistrationRegistry = field(
        default_factory=CapabilityRegistrationRegistry
    )
    runtime_builtin_tools: Mapping[core_protocol.RuntimeBuiltinToolName, BuiltinToolHandler] = (
        field(default_factory=dict)
    )
    command_environment: core_protocol.CommandEnvironment = field(
        default_factory=core_protocol.DisabledCommandEnvironment
    )
    large_output: core_protocol.LargeOutputPolicy = field(
        default_factory=core_protocol.DisabledLargeOutputPolicy
    )
    filesystem: FilesystemHandler | None = None
    mcp_host: McpCapabilityHost | None = None
    connector_host: MistralConnectorHost | None = None
    skill_host: SkillHost | None = None
    plugin_mount: PluginMount | None = None
    plugin_catalog: PluginCatalog | None = None
    background_process_handler: BackgroundProcessToolHandler | None = None
    owned_resources: tuple[LocalSessionResource, ...] = ()
    session_resources: tuple[LocalSessionResource, ...] = ()
    completion_provider_factory: Callable[[CompletionConfig], CompletionProvider] | None = None
    catalogue_fetcher_factory: CatalogueFetcherFactory | None = None
    # The Session's model provider credential: it replaces the environment key, and a model
    # call waits a while for it when the host cannot check it yet. One credential serves the
    # built-in Mistral provider only; ``PerProviderCredentials`` gives each built-in provider
    # the credential of the provider it calls. A ``completion_provider_factory`` brings its own.
    provider_credentials: ProviderCredentialProvider | PerProviderCredentials | None = None
    message_files: LocalMessageFiles | None = None
    completion_budget: CompletionBudget | None = None
    completion_metadata: CompletionMetadata | None = None
    sandbox: "SandboxResource | None" = None
    # The Host's bash settings for this Session's tree; a child gets its root's.
    bash: core_protocol.BashSettings = field(default_factory=core_protocol.BashSettings)
    # The Host's catalog placement for this Session's tree; a child gets its root's.
    catalogs: core_protocol.CatalogPlacement | None = None


type LocalSessionBindingFactory = Callable[
    [SessionDefinition, LocalSessionWorkspace | None], Awaitable[LocalSessionBinding]
]

type LocalSessionContextualBindingFactory = Callable[
    [SessionDefinition, LocalSessionWorkspace | None, LocalSessionBindingContext],
    Awaitable[LocalSessionBinding],
]
"""A binding factory that also gets the Session's place in its tree, before admission."""


async def default_binding(
    definition: SessionDefinition, root: LocalSessionWorkspace | None
) -> LocalSessionBinding:
    return LocalSessionBinding(
        definition=definition,
        registrations=root.registrations if root else CapabilityRegistrationRegistry(),
    )


@dataclass(slots=True)
class SessionResidency:
    """What a manager keeps for a Session it holds, loaded or not."""

    record: LocalSessionRecord
    definition: SessionDefinition
    # Only reload and disposal read the journal; disposal drops it. The retained
    # record keeps serving reads.
    journal: SessionJournal | None
    workspace: LocalSessionWorkspace
    session_resources: tuple[LocalSessionResource, ...]
    # This Session's own process gateway (falls back to the root workspace's when unset).
    process_gateway: BackgroundProcessGateway | None = None
    # The loaded execution; ``None`` while the Session is unloaded or ended.
    worker: LocalSessionExecution | None = None
    # The binding of a Session reopened without restoring its Runtime, which its first command
    # restores under; ``None`` once it has.
    unrestored_binding: LocalSessionBinding | None = None
    lock: asyncio.Lock = field(default_factory=asyncio.Lock)
    users: int = 0
    released: asyncio.Event = field(default_factory=asyncio.Event)
    idle_task: asyncio.Task[None] | None = None
    # Clients following the Session's events; a followed Session stays in memory.
    followers: int = 0
    unfollowed: asyncio.Event = field(default_factory=asyncio.Event)


@dataclass(slots=True)
class UnloadedChild:
    """Metadata of an idle or failed saved child kept unloaded until targeted."""

    session_id: str
    root_session_id: str
    parent_session_id: str
    name: str
    config_name: str | None
    agent_path: str
    creation_order: int
    session: Session | None = None
    lineage: ChildLineage | None = None

    @property
    def listed_session(self) -> Session | None:
        """Its Session as its saved summary reads, or ``None`` when that summary was not read:
        the catalog and ``session(id)`` know only a child that has one."""
        return self.session

    @property
    def open(self) -> bool:
        """Whether it is listed and its saved summary does not say it ended. A child that is
        neither loaded nor listed runs nowhere in this process, so it is not open."""
        return (session := self.listed_session) is not None and session.status != "terminated"


class SessionTable:
    """The Sessions a manager holds, what it keeps for each, and the locks of their trees.

    ``reserve_tree``, ``add`` and ``forget`` are the only ways in and out, so a Session's
    record, residency and tree lock come and go together. ``records`` keeps creation order.
    """

    def __init__(self) -> None:
        self._records: dict[str, LocalSessionRecord] = {}
        self._residencies: dict[str, SessionResidency] = {}
        self._unloaded_children: dict[str, UnloadedChild] = {}
        # One per Session Tree, by root; a starting root holds its lock before it is added.
        self._tree_locks: dict[str, asyncio.Lock] = {}
        self._creation_order = 0

    @property
    def records(self) -> Mapping[str, LocalSessionRecord]:
        """The held Sessions' records, by ID; a read-only view."""
        return MappingProxyType(self._records)

    @property
    def unloaded_children(self) -> Mapping[str, UnloadedChild]:
        """Unloaded saved children of held trees, by ID; a read-only view."""
        return MappingProxyType(self._unloaded_children)

    def knows(self, session_id: str) -> bool:
        """Whether this ID is held, unloaded under a held tree, or still starting/reopening."""
        return (
            session_id in self._records
            or session_id in self._unloaded_children
            or session_id in self._tree_locks
        )

    def tree_lock(self, root_session_id: str) -> asyncio.Lock:
        return self._tree_locks[root_session_id]

    def find_tree_lock(self, root_session_id: str) -> asyncio.Lock | None:
        return self._tree_locks.get(root_session_id)

    def tree_locks(self) -> list[asyncio.Lock]:
        return list(self._tree_locks.values())

    def reserve_tree(self, root_session_id: str) -> asyncio.Lock:
        """The new lock of a tree about to start or reopen; ``forget`` of its root drops it.

        A tree has one lock for as long as it is held: replacing it would let two starts or
        reopens of the tree run at once.
        """
        if root_session_id in self._tree_locks:
            raise ValueError(f"Session Tree {root_session_id!r} already has a lock")
        lock = self._tree_locks[root_session_id] = asyncio.Lock()
        return lock

    def release_tree(self, root_session_id: str) -> None:
        """Drop the lock of a tree whose start failed before its root was added."""
        del self._tree_locks[root_session_id]

    def add(self, residency: SessionResidency, *, creation_order: int | None = None) -> None:
        record = residency.record
        prior = self._unloaded_children.pop(record.session_id, None)
        if creation_order is not None:
            record.creation_order = creation_order
        elif prior is not None:
            record.creation_order = prior.creation_order
        else:
            self._creation_order += 1
            record.creation_order = self._creation_order
        self._records[record.session_id] = record
        self._residencies[record.session_id] = residency

    def add_unloaded_child(
        self,
        *,
        session_id: str,
        root_session_id: str,
        parent_session_id: str,
        name: str,
        config_name: str | None,
        agent_path: str,
        session: Session | None = None,
    ) -> UnloadedChild:
        existing = self._unloaded_children.get(session_id)
        if existing is not None:
            if existing.listed_session is None and session is not None:
                existing.session = session
            return existing
        self._creation_order += 1
        child = UnloadedChild(
            session_id=session_id,
            root_session_id=root_session_id,
            parent_session_id=parent_session_id,
            name=name,
            config_name=config_name,
            agent_path=agent_path,
            creation_order=self._creation_order,
            session=session,
        )
        self._unloaded_children[session_id] = child
        return child

    def demote_to_unloaded_child(self, record: LocalSessionRecord, session: Session) -> None:
        """Demote a held child to ``UnloadedChild``, keeping order and unloaded descendants."""
        if record.parent_session_id is None or record.name is None:
            raise ValueError(f"Only a child Session can be demoted: {record.session_id!r}")
        self._records.pop(record.session_id, None)
        residency = self._residencies.pop(record.session_id, None)
        if residency is not None and residency.idle_task is not None:
            residency.idle_task.cancel()
        record.release_files()
        self._unloaded_children[record.session_id] = UnloadedChild(
            session_id=record.session_id,
            root_session_id=record.root_session_id,
            parent_session_id=record.parent_session_id,
            name=record.name,
            config_name=record.config_name,
            agent_path=record.agent_path,
            creation_order=record.creation_order,
            session=session,
            lineage=record.binding_context.lineage,
        )

    def restore_unloaded_child(self, child: UnloadedChild) -> None:
        self._unloaded_children.setdefault(child.session_id, child)

    def unloaded_child(self, session_id: str) -> UnloadedChild | None:
        return self._unloaded_children.get(session_id)

    def pop_unloaded_child(self, session_id: str) -> UnloadedChild | None:
        return self._unloaded_children.pop(session_id, None)

    def unloaded_descendants(self, ancestor_session_id: str) -> list[UnloadedChild]:
        seen = {ancestor_session_id}
        descendants: list[UnloadedChild] = []
        while True:
            batch = [
                child
                for child in self._unloaded_children.values()
                if child.parent_session_id in seen and child.session_id not in seen
            ]
            if not batch:
                return descendants
            for child in batch:
                seen.add(child.session_id)
                descendants.append(child)

    def forget_unloaded_descendants(self, ancestor_session_id: str) -> None:
        for child in self.unloaded_descendants(ancestor_session_id):
            self._unloaded_children.pop(child.session_id, None)

    def unloaded_tree(self, root_session_id: str) -> list[UnloadedChild]:
        return [
            child
            for child in self._unloaded_children.values()
            if child.root_session_id == root_session_id
        ]

    def has_unloaded_children(self, root_session_id: str) -> bool:
        return any(
            child.root_session_id == root_session_id for child in self._unloaded_children.values()
        )

    def forget_unloaded_tree(self, root_session_id: str) -> None:
        for child_id in [
            child.session_id
            for child in self._unloaded_children.values()
            if child.root_session_id == root_session_id
        ]:
            self._unloaded_children.pop(child_id, None)

    def forget(self, session_ids: list[str]) -> None:
        """Drop these Sessions, and the tree lock of a root among them.

        A Session still waiting to go idle stops waiting, and one that still holds its files
        lets them go, so another process can open it.
        """
        for session_id in session_ids:
            self._unloaded_children.pop(session_id, None)
            self.forget_unloaded_descendants(session_id)
            record = self._records.pop(session_id, None)
            residency = self._residencies.pop(session_id, None)
            if residency is not None and residency.idle_task is not None:
                residency.idle_task.cancel()
            if record is not None:
                record.release_files()
                if record.parent_session_id is None:
                    self.forget_unloaded_tree(session_id)
                    self._tree_locks.pop(session_id, None)

    def residency(self, session_id: str) -> SessionResidency:
        return self._residencies[session_id]

    def find_residency(self, session_id: str) -> SessionResidency | None:
        return self._residencies.get(session_id)

    def worker(self, session_id: str) -> LocalSessionExecution | None:
        residency = self._residencies.get(session_id)
        return residency.worker if residency is not None else None

    def tree(self, root_session_id: str) -> list[LocalSessionRecord]:
        """The Sessions of this tree, in creation order."""
        return [
            record
            for record in tuple(self._records.values())
            if record.root_session_id == root_session_id
        ]

    def live_tree(self, root_session_id: str) -> list[LocalSessionRecord]:
        """The Sessions of this tree that have neither ended nor failed."""
        return [
            record
            for record in self.tree(root_session_id)
            if not record.closed and record.failure is None
        ]

    def tree_closed(self, root_session_id: str) -> bool:
        """Whether every Session of this tree is closed: each loaded one, and no subagent kept
        unloaded is open (``UnloadedChild.open``). A root disposed of alone leaves its
        subagents open."""
        return all(record.closed for record in self.tree(root_session_id)) and not any(
            child.open for child in self.unloaded_tree(root_session_id)
        )


__all__ = [
    "LocalSessionBinding",
    "LocalSessionBindingFactory",
    "LocalSessionContextualBindingFactory",
    "LocalSessionWorkspace",
    "SessionResidency",
    "SessionTable",
    "UnloadedChild",
    "default_binding",
]
