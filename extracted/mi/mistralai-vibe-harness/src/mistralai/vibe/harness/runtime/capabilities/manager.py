"""Prepare and restore matched capability materializations and live handlers."""

import asyncio
from collections import defaultdict
from collections.abc import Mapping, Sequence
from collections.abc import Set as AbstractSet
from dataclasses import dataclass
from typing import Literal

from pydantic import TypeAdapter

from ...app_server.session.procedures.session import ToolsRefreshResponse
from ...app_server.session.transport import SessionBusyError
from ...core import protocol as core_protocol
from ...core._native import hook_tool_catalog
from ..errors import (
    AgentConfigurationError,
    ToolNameCollisionError,
    UnboundCapabilityRouteError,
)
from ..logging import get_logger
from ..model import has_unknown_fields, without_unknown_fields
from .binding import RuntimeCapabilityBinder
from .callbacks import namespace_kind
from .handlers import LiveCapabilityBindings
from .identifiers import normalize_core_tool_identifier
from .listing_reuse import (
    PLUGIN_SOURCES_NOTICE_ID,
    ListingReuse,
    keeps_plugin_listing,
    warn_of_listings_on_adoption,
    warn_of_plugin_listing_on_adoption,
)
from .models import (
    AlwaysHookMatcher,
    CapabilityConfiguration,
    CapabilitySourceNotice,
    ConnectorAllowlistSelection,
    FailedMcpSourceSnapshot,
    FailedMistralConnectorSourceSnapshot,
    HarnessHookDefinition,
    HookExecutionRoute,
    McpSourceSnapshot,
    McpSourceSnapshotResult,
    MistralConnectorConfiguration,
    MistralConnectorSourceSnapshot,
    ModelAccess,
    PluginCapabilityConfiguration,
    PluginMountTarget,
    ProvidedToolDefinition,
    ProvidedToolExecutionRoute,
    ProvidedToolNamespaceOwner,
    SessionMaterialization,
    ToolNameHookMatcher,
)
from .plugin_mount import PluginCatalog, PluginMount, PluginMountingSkillHost, located_plugin
from .plugins.mcp import (
    McpCapabilityHost,
    McpProcessReleaser,
    McpSourceListing,
    list_mcp_sources,
    mcp_failures_changed,
    prepare_mcp_sources,
    restore_mcp_callable_adapters,
    unchanged_mcp_listings,
)
from .plugins.mistral_connectors import (
    ConnectorSignInHandler,
    MistralConnectorHost,
    MistralConnectorHostListing,
    MistralConnectorListing,
    build_sign_in_handler,
    connector_listing_configuration,
    connector_snapshot,
    given_tool_source_ids,
    keep_mounted_connectors,
    list_connector_catalog,
    list_recovered_connectors,
    log_connector_probe_failure,
    prepare_mistral_connectors,
    unavailable_connector_ids,
    unchanged_connector_listings,
)
from .skills import (
    SkillCatalogState,
    SkillHost,
    SkillReadHandler,
    _prepare_skill_sources,
    restore_materialized_skills,
    skill_definitions,
)
from .tool_input_schemas import keeping_stored_tools_taking_objects

_HOOK_TOOL_CATALOG_ADAPTER = TypeAdapter(list[core_protocol.HarnessHookToolKey])

logger = get_logger(__name__)


@dataclass(frozen=True, slots=True)
class ListedSources:
    """What came back from listing some of a catalog's sources again.

    `mcp` holds each MCP source's new listing that finished, by source id: its catalog, or the
    error listing it raised. `connectors` is the new connector listing to install, else None:
    the connectors were not listed, their listing failed, or, for the probe of failed sources,
    it recovers nothing.
    """

    mcp: dict[str, McpSourceListing]
    connectors: MistralConnectorHostListing | None = None

    def changed(self, notices: Sequence[CapabilitySourceNotice]) -> bool:
        """Whether a source answers, or an MCP source now fails for another reason than its
        notice in `notices` says, so the catalog must be prepared again."""

        return mcp_failures_changed(self.mcp, notices) or self.connectors is not None


type CapabilityRefreshOutcome = Literal["installed", "unchanged", "superseded"]
"""What a refresh did to the catalog: "installed", a new catalog revision is active;
"unchanged", the prepared catalog equals the active one, so nothing is installed;
"superseded", another revision replaced the one the refresh was prepared from, so nothing is
installed."""


@dataclass(frozen=True, slots=True)
class CapabilityRelistResult:
    """What listing sources again did (`SessionRuntime.refresh_tools`).

    `outcome`: what the install of their listing did; "unchanged" also when every listing
    failed. `failures` says which listings failed, whatever the outcome.
    """

    outcome: CapabilityRefreshOutcome
    failures: "CapabilityListingFailures"


@dataclass(frozen=True, slots=True)
class CapabilityListingFailures:
    """What failed when sources were listed again; each keeps what the catalog holds for it.

    `source_ids`: the MCP sources asked for whose listing failed, apart from a connector's
    source whose tools the connectors, listed again too, gave. `connectors`: the connectors
    were asked for and their catalog failed to list, or listed itself unavailable.
    `connector_ids`: the selected connectors that listing found unavailable.
    """

    source_ids: frozenset[str] = frozenset()
    connectors: bool = False
    connector_ids: frozenset[str] = frozenset()


def tools_refresh_response(result: CapabilityRelistResult) -> ToolsRefreshResponse:
    """The Session Protocol's `tools/refresh` answer for `result`, each id list sorted.

    Raises `SessionBusyError` when other refreshes overtook the listing twice: nothing was
    installed, and the same request can be sent again.
    """

    if result.outcome == "superseded":
        raise SessionBusyError(
            "Other changes of the Session's tools landed while the tools were listed; "
            "nothing was installed"
        )
    return ToolsRefreshResponse(
        outcome=result.outcome,
        failed_mcps=sorted(result.failures.source_ids),
        connector_catalog_failed=result.failures.connectors,
        unavailable_connectors=sorted(result.failures.connector_ids),
    )


class CapabilitySourceNotFoundError(LookupError):
    """The Session has no MCP source with the ids `source_ids`, or no connectors when
    `connectors` is set."""

    def __init__(self, source_ids: AbstractSet[str], *, connectors: bool) -> None:
        missing = [f"MCP source {source_id!r}" for source_id in sorted(source_ids)]
        if connectors:
            missing.append("connectors")
        super().__init__(f"the Session has no {', '.join(missing)}")
        self.source_ids = frozenset(source_ids)
        self.connectors = connectors


@dataclass(frozen=True, slots=True)
class PreparedCapabilities:
    """Uninstalled serializable and live state prepared as one candidate."""

    materialization: SessionMaterialization
    bindings: LiveCapabilityBindings
    skill_read_handler: SkillReadHandler | None
    skill_host: SkillHost | None
    sign_in_handler: ConnectorSignInHandler | None = None

    async def close(self) -> None:
        await self.bindings.close()


class CapabilityManager:
    """Build private Core capabilities and match every route to a live handler."""

    def __init__(
        self,
        *,
        capability_binder: RuntimeCapabilityBinder,
        mcp_host: McpCapabilityHost | None = None,
        connector_host: MistralConnectorHost | None = None,
        skill_host: SkillHost | None = None,
        plugin_mount: PluginMount | None = None,
        plugin_catalog: PluginCatalog | None = None,
    ) -> None:
        self._capability_binder = capability_binder
        self._mcp_host = mcp_host
        self._connector_host = connector_host
        self._skill_host = skill_host
        # Mounts a plugin before the model reads one of its skills. The MCP Host mounts it
        # before it starts one of its servers.
        self._plugin_mount = plugin_mount
        # Lists the plugins of `plugin_sources`, such as the AI Registry's.
        self._plugin_catalog = plugin_catalog

    @property
    def mcp_process_releaser(self) -> McpProcessReleaser | None:
        """The MCP Host, when it runs server processes the Runtime must stop."""
        host = self._mcp_host
        if not isinstance(host, McpProcessReleaser) or not host.releases_processes:
            return None
        return host

    def retain_callback_turns(self, turn_ids: frozenset[str]) -> None:
        self._capability_binder.retain_callback_turns(turn_ids)

    async def prepare(
        self,
        *,
        configuration: CapabilityConfiguration,
        base_config: core_protocol.HarnessConfig,
        revision: int,
        previous: SessionMaterialization | None = None,
        known_mcp_listings: Mapping[str, McpSourceListing] | None = None,
        known_connector_listing: MistralConnectorListing | None = None,
        reuse_listings: ListingReuse | None = None,
    ) -> PreparedCapabilities:
        """Prepare `configuration`'s capabilities as `revision`, listing their sources.

        A listing given in `known_mcp_listings` or `known_connector_listing` is never listed
        again. With `reuse_listings`, the sources `previous` listed keep their saved listings
        instead of listing again (`ListingReuse` says which).
        """

        if base_config.plugins:
            # Skill reads and hooks see only the plugins prepared here: they would miss these.
            raise ValueError("plugins come from the capability configuration, not the base config")
        if self._plugin_mount is None and (configuration.plugins or configuration.plugin_sources):
            # Plugins are experimental: only a Host that mounts them (the Agents SDK's) takes them.
            raise ValueError("this Host runs no plugins")
        # The revision whose every unchanged listing is kept, failed or not.
        reused = previous if reuse_listings == "unchanged" else None
        if known_mcp_listings is None and reuse_listings is not None and previous is not None:
            known_mcp_listings = unchanged_mcp_listings(
                previous, configuration.mcps, keep_failed=reused is not None
            )
        if reused is not None and not keeps_plugin_listing(configuration, reused, keep_failed=True):
            # Before the listing: a replay fails there, and would never reach a later warning.
            warn_of_plugin_listing_on_adoption(list(configuration.plugin_sources))
        configuration, plugin_notices = await _with_listed_plugins(
            configuration, self._plugin_catalog, previous, keep_failed=reused is not None
        )
        configuration = _with_named_plugins_only(configuration)
        mount = self._plugin_mount
        if mount is not None and configuration.plugins:
            # The model, the skill reads and the servers use the paths the sandbox's commands see.
            configuration = configuration.model_copy(
                update={
                    "plugins": [located_plugin(plugin, mount) for plugin in configuration.plugins]
                }
            )
        # Only the listing gets the plugins' ids: the plugins keep their own, and the
        # connector snapshot the listing's, for a recovered listing.
        connector_configuration = _with_plugin_connectors(
            configuration, has_host=self._connector_host is not None
        )
        listed_connectors = connector_listing_configuration(
            connector_configuration, self._connector_host
        )
        if reused is not None and known_connector_listing is None:
            # Decided once the plugins are listed: a plugin the edit adds may declare connectors.
            saved = unchanged_connector_listings(reused, listed_connectors)
            if saved is not None:
                known_connector_listing, saved_tools = saved
                known_mcp_listings = {**saved_tools, **(known_mcp_listings or {})}
        if reused is not None:
            warn_of_listings_on_adoption(
                configuration,
                listed_connectors,
                known_mcp_listings,
                known_connector_listing,
            )
        prepared_connectors = await prepare_mistral_connectors(
            connector_configuration,
            self._connector_host,
            known_listing=known_connector_listing,
        )
        plugin_servers = [
            server for plugin in configuration.plugins for server in plugin.mcp_servers
        ]
        prepared_mcp = await prepare_mcp_sources(
            [
                *configuration.mcps,
                *prepared_connectors.mcp_sources,
                *(server.source for server in plugin_servers),
            ],
            self._mcp_host,
            # A connector whose listing gave its tools is not listed again: on the durable
            # host each listing is an activity and connectors API calls under a rate limit.
            # A catalog the caller already knows (a retry's saved or relisted one) wins over the
            # one the connector listing carried; a failed retry says nothing about those tools.
            # A plugin server is never listed: its build-time manifest gives its tools, so the
            # Session starts no process and mounts nothing until the model calls one.
            known_listings={
                **{server.source.id: server.catalog for server in plugin_servers},
                **prepared_connectors.mcp_catalogs,
                **{
                    source_id: listing
                    for source_id, listing in (known_mcp_listings or {}).items()
                    if not (
                        isinstance(listing, Exception)
                        and source_id in prepared_connectors.mcp_catalogs
                    )
                },
            },
            allow_file_input_rewrite=configuration.sandbox_access in (None, "files", "full"),
        )
        route_tools = [*configuration.provided_tools, *prepared_mcp.tools]

        # Check that tool namespaces stay off `sessions` while enabled and remain stable.
        sessions_reserved = base_config.settings.tools.sessions.mode == "enabled"
        namespace_owners = dict(previous.namespace_owners) if previous is not None else {}
        for tool in route_tools:
            if sessions_reserved and tool.key.namespace == "sessions":
                raise ToolNameCollisionError(
                    "tool namespace 'sessions' is reserved for built-in tools"
                )
            owner = namespace_owners.setdefault(tool.key.namespace, tool.namespace_owner)
            if owner != tool.namespace_owner:
                raise ToolNameCollisionError(
                    f"tool namespace {tool.key.namespace!r} cannot hold tools of "
                    f"{_describe_owner(owner)} and of {_describe_owner(tool.namespace_owner)}: "
                    "a namespace keeps one source for the whole Session; "
                    "give each source its own namespace"
                )

        prepared_skills = await _prepare_skill_sources(
            configuration.skill_sources,
            host=self._skill_host,
            previous=previous.skill_snapshot if previous is not None else None,
        )
        skill_snapshot = prepared_skills.snapshot
        base_capabilities = (
            without_unknown_fields(base_config.capabilities.model_copy(deep=True))
            if has_unknown_fields(base_config.capabilities)
            else base_config.capabilities
        )
        core_skills = [*base_capabilities.skills, *skill_definitions(skill_snapshot)]
        model_visible_tools = [*configuration.provided_tools, *prepared_mcp.model_visible_tools]
        all_core_tools = keeping_stored_tools_taking_objects(
            _build_core_tool_groups(
                model_visible_tools, descriptions=prepared_mcp.group_descriptions
            ),
            previous,
        )
        # A plugin's tools reach Core in its plugin context, not among the agent's own groups.
        plugin_names = {
            normalize_core_tool_identifier(plugin.name) for plugin in configuration.plugins
        }
        core_tools = [group for group in all_core_tools if group.name not in plugin_names]
        core_plugins = _build_core_plugins(
            configuration,
            {group.name: group for group in all_core_tools if group.name in plugin_names},
        )
        catalog_skills = core_protocol.catalog_skills(core_skills, core_plugins)
        skill_fingerprint = (
            core_protocol.skill_catalog_fingerprint(catalog_skills) if catalog_skills else None
        )
        capabilities_without_hooks = base_capabilities.model_copy(
            update={
                "tool_groups": [*base_capabilities.tool_groups, *core_tools],
                # A Session without a callback port cannot ask the user, so a signed-in
                # connector offers no sign-in again; one still signed out needs the port.
                "sign_in": prepared_connectors.sign_in
                or (
                    prepared_connectors.reconnect
                    and self._capability_binder.callback_port is not None
                ),
                "list_unauthenticated_sources": prepared_connectors.list_unauthenticated_sources,
            }
        )
        config_with_tools = base_config.model_copy(
            update={"capabilities": capabilities_without_hooks, "plugins": core_plugins}
        )
        ordered_hooks = [*configuration.guardrails, *configuration.hooks]
        # Only a hook that names tools reads the catalog; Core builds it from the whole
        # configuration, which grows with every connector.
        catalog = (
            _HOOK_TOOL_CATALOG_ADAPTER.validate_json(
                hook_tool_catalog(config_with_tools.model_dump_json())
            )
            if any(isinstance(hook.matcher, ToolNameHookMatcher) for hook in ordered_hooks)
            else []
        )
        hook_bindings = _build_core_hook_bindings(ordered_hooks, catalog)
        core_capabilities = capabilities_without_hooks.model_copy(
            update={
                "skills": core_skills,
                "hook_bindings": [*base_capabilities.hook_bindings, *hook_bindings],
            }
        )
        routes = {
            **{
                f"provided:{tool.key.qualified_name}": ProvidedToolExecutionRoute(
                    tool=tool.key,
                    binding=tool.binding,
                    running_annotations=dict(tool.running_annotations),
                    annotations=tool.annotations,
                    required_session_input_ids=list(tool.required_session_input_ids),
                    file_input=tool.file_input,
                )
                for tool in route_tools
            },
            **{
                f"hook:{hook.id}": HookExecutionRoute(
                    hook_id=hook.id,
                    point=hook.point,
                    order=order,
                    binding=hook.binding,
                    required_session_input_ids=list(hook.required_session_input_ids),
                )
                for order, hook in enumerate(ordered_hooks)
            },
        }
        materialization = SessionMaterialization(
            revision=revision,
            configuration=configuration,
            core_capabilities=core_capabilities,
            core_plugins=core_plugins,
            routes=routes,
            source_snapshots=[
                *prepared_connectors.snapshots,
                *prepared_mcp.snapshots,
            ],
            source_notices=[
                *plugin_notices,
                *prepared_connectors.notices,
                *prepared_mcp.notices,
            ],
            skill_snapshot=skill_snapshot,
            skill_catalog_fingerprint=skill_fingerprint,
            namespace_owners=namespace_owners,
        )
        # A namespace with tools here takes its kind from this revision's sources. One without
        # tools, carried from `previous`, keeps the kind it had there: a signed-in connector's
        # owner is an MCP transport, so the owner alone would say "mcp" once its tools are gone.
        if previous is not None:
            served = {tool.key.namespace for tool in route_tools}
            materialization = materialization.model_copy(
                update={
                    "namespace_kinds": {
                        namespace: namespace_kind(previous, namespace)
                        for namespace in namespace_owners
                        if namespace not in served
                    }
                }
            )
        return self._bind(materialization)

    async def list_recovered_sources(
        self, materialization: SessionMaterialization, *, timeout: float
    ) -> ListedSources:
        """List this materialization's failed sources again, within `timeout`.

        The failed MCP sources and, when the connector catalog or a connector failed, the
        connectors are listed again together. It installs nothing: a caller that finds a
        change prepares a new revision.
        """

        saved_connectors = connector_snapshot(materialization)
        mcp_snapshots = _mcp_snapshots(materialization)

        async def list_connectors() -> MistralConnectorHostListing | None:
            if saved_connectors is None:
                return None
            # A mounted source keeps its saved tools over any catalog the probe carries, so the
            # host need not carry them again. A failed source is not mounted: its catalog lets
            # the install recover it when its own retry failed.
            mounted_source_ids = frozenset(
                snapshot.source.id
                for snapshot in mcp_snapshots
                if isinstance(snapshot, McpSourceSnapshot)
            )
            try:
                return await asyncio.wait_for(
                    list_recovered_connectors(
                        saved_connectors,
                        self._connector_host,
                        mounted_source_ids=mounted_source_ids,
                    ),
                    timeout=timeout,
                )
            except TimeoutError as error:
                # A probe that runs out of time failed too: the host may retry rate limits.
                log_connector_probe_failure(error)
                return None

        failed = [
            snapshot.source
            for snapshot in mcp_snapshots
            if isinstance(snapshot, FailedMcpSourceSnapshot)
        ]
        mcp, connectors = await asyncio.gather(
            list_mcp_sources(failed, self._mcp_host, timeout=timeout),
            list_connectors(),
        )
        return ListedSources(mcp=mcp, connectors=connectors)

    async def list_sources_again(
        self,
        materialization: SessionMaterialization,
        source_ids: AbstractSet[str],
        *,
        connectors: bool = False,
    ) -> tuple[ListedSources, CapabilityListingFailures]:
        """List the MCP sources `source_ids` names again, whether they failed or not, and the
        connectors when `connectors` is set; return what they listed and which failed.

        Listing the connectors again finds the connectors added or removed since, and each
        one's status; a connector keeps the tools it mounted unless `source_ids` names its MCP
        source. A named connector source whose own listing fails is not named failed when the
        connector listing carries its tools, since the catalog prepared from it gets them.
        Raises `CapabilitySourceNotFoundError` when the Session has no source with one
        of the ids, or no connectors, and `ValueError` when it names nothing to list. It
        installs nothing: the caller prepares a new revision from what it heard.
        """

        if not source_ids and not connectors:
            raise ValueError("name at least one MCP source, or the connectors, to list again")

        mcp_snapshots = _mcp_snapshots(materialization)
        sources = [
            snapshot.source for snapshot in mcp_snapshots if snapshot.source.id in source_ids
        ]
        unknown = source_ids - {source.id for source in sources}
        saved_connectors = connector_snapshot(materialization)
        connector_host = self._connector_host
        no_connectors = connectors and (saved_connectors is None or connector_host is None)
        if unknown or no_connectors:
            raise CapabilitySourceNotFoundError(unknown, connectors=no_connectors)
        if not connectors or saved_connectors is None or connector_host is None:
            mcp = await list_mcp_sources(sources, self._mcp_host, timeout=None)
            return ListedSources(mcp=mcp), CapabilityListingFailures(
                source_ids=_failed_source_ids(mcp)
            )

        mounted_source_ids = frozenset(
            snapshot.source.id
            for snapshot in mcp_snapshots
            if isinstance(snapshot, McpSourceSnapshot)
        )
        # A named source that failed gets its tools from the connector listing too, as a
        # fallback when its own listing fails again.
        mcp, catalog = await asyncio.gather(
            list_mcp_sources(sources, self._mcp_host, timeout=None),
            list_connector_catalog(
                saved_connectors, connector_host, mounted_source_ids=mounted_source_ids
            ),
        )
        if catalog is None:
            return ListedSources(mcp=mcp), CapabilityListingFailures(
                source_ids=_failed_source_ids(mcp), connectors=True
            )
        listing = keep_mounted_connectors(saved_connectors, catalog)
        return ListedSources(mcp=mcp, connectors=listing), CapabilityListingFailures(
            source_ids=_failed_source_ids(mcp) - given_tool_source_ids(saved_connectors, listing),
            connectors=catalog.mcp_catalog_status == "unavailable",
            connector_ids=unavailable_connector_ids(saved_connectors, catalog),
        )

    async def restore(
        self,
        materialization: SessionMaterialization,
        *,
        restore_skills: bool,
        tolerate_unbound: bool = False,
        pending_action_ids: frozenset[str] = frozenset(),
    ) -> PreparedCapabilities:
        """Rebind one pinned snapshot and rehydrate its skill files when required.

        A route with no handler in this build is refused with ``UnboundCapabilityRouteError``,
        or, with ``tolerate_unbound``, bound to a stand-in that refuses the pre-tool-call
        Hook calls in ``pending_action_ids`` (see ``RuntimeCapabilityBinder.build_live_bindings``).
        """

        try:
            prepared = self._bind(
                materialization,
                tolerate_unbound=tolerate_unbound,
                pending_action_ids=pending_action_ids,
            )
        except UnboundCapabilityRouteError as error:
            raise UnboundCapabilityRouteError(error.binding_id, saved=True) from None
        try:
            if restore_skills:
                await restore_materialized_skills(
                    materialization.skill_snapshot,
                    host=self._skill_host,
                )
        except BaseException:
            await prepared.close()
            raise
        return prepared

    def _bind(
        self,
        materialization: SessionMaterialization,
        *,
        tolerate_unbound: bool = False,
        pending_action_ids: frozenset[str] = frozenset(),
    ) -> PreparedCapabilities:
        connector_snapshots = [
            snapshot
            for snapshot in materialization.source_snapshots
            if isinstance(
                snapshot,
                MistralConnectorSourceSnapshot | FailedMistralConnectorSourceSnapshot,
            )
        ]
        callable_adapters = restore_mcp_callable_adapters(
            [
                snapshot
                for snapshot in materialization.source_snapshots
                if isinstance(snapshot, McpSourceSnapshot | FailedMcpSourceSnapshot)
            ],
            self._mcp_host,
            file_inputs_by_binding_id={
                route.binding.id: route.file_input
                for route in materialization.routes.values()
                if isinstance(route, ProvidedToolExecutionRoute) and route.file_input is not None
            },
        )
        bindings = self._capability_binder.build_live_bindings(
            materialization,
            prepared_callable_adapters=callable_adapters,
            tolerate_unbound=tolerate_unbound,
            pending_action_ids=pending_action_ids,
        )
        sign_in_handler = (
            build_sign_in_handler(
                connector_snapshots,
                self._connector_host,
                callback_port=self._capability_binder.callback_port,
                callback_timeout=self._capability_binder.callback_timeout,
                lists_sources=materialization.core_capabilities.list_unauthenticated_sources,
            )
            if materialization.core_capabilities.sign_in
            else None
        )
        skill_read_handler = None
        if self._skill_host is not None:
            skill_catalog_state = SkillCatalogState()
            skill_catalog_state.replace(materialization.all_skills())
            skill_read_handler = SkillReadHandler(
                host=(
                    PluginMountingSkillHost(self._skill_host, self._plugin_mount, materialization)
                    if self._plugin_mount is not None and materialization.configuration.plugins
                    else self._skill_host
                ),
                catalog_state=skill_catalog_state,
            )
        return PreparedCapabilities(
            materialization=materialization,
            bindings=bindings,
            skill_read_handler=skill_read_handler,
            skill_host=self._skill_host,
            sign_in_handler=sign_in_handler,
        )


def _describe_owner(owner: ProvidedToolNamespaceOwner) -> str:
    return f"{owner.type} source {owner.key!r}"


def _mcp_snapshots(materialization: SessionMaterialization) -> list[McpSourceSnapshotResult]:
    return [
        snapshot
        for snapshot in materialization.source_snapshots
        if isinstance(snapshot, McpSourceSnapshot | FailedMcpSourceSnapshot)
    ]


PLUGIN_CLASH_NOTICE_ID = "plugin_namespace_clash"
"""The source ID of the notice of listed plugins left out for their tool namespace: unlike a
failed listing, it keeps the listing, so the next revision does not list again."""


async def _with_listed_plugins(
    configuration: CapabilityConfiguration,
    catalog: PluginCatalog | None,
    previous: SessionMaterialization | None,
    *,
    keep_failed: bool = False,
) -> tuple[CapabilityConfiguration, list[CapabilitySourceNotice]]:
    """`configuration` with the plugins its `plugin_sources` list, and the notice of a failed
    listing.

    A revision with the same sources and listing key as `previous` keeps the plugins `previous`
    listed, at the same versions: the Session lists again only when its plugins are set again.
    A plugin of `configuration.plugins` wins over a listed one with the same name.
    """

    # Imported here: the configuration module builds this module's inputs.
    from ..configuration import plugin_capability_configuration  # noqa: PLC0415

    if not configuration.plugin_sources:
        return configuration, []
    if previous is not None and keeps_plugin_listing(
        configuration, previous, keep_failed=keep_failed
    ):
        kept_names = set(previous.configuration.listed_plugins)
        listed = [plugin for plugin in previous.configuration.plugins if plugin.name in kept_names]
        # The listing kept leaves the same plugins out: its clash notice stays with it.
        notices = [
            notice
            for notice in previous.source_notices
            if notice.source_id in (PLUGIN_CLASH_NOTICE_ID, PLUGIN_SOURCES_NOTICE_ID)
        ]
    elif catalog is None:
        listed = []
        notices = [_plugin_sources_notice("this host lists no plugins")]
    else:
        try:
            definitions = await catalog.list_plugins(list(configuration.plugin_sources))
            listed = [plugin_capability_configuration(plugin) for plugin in definitions]
            notices = []
        except Exception as error:
            logger.warning(
                "plugin listing failed", error_type=type(error).__name__, error=str(error)
            )
            listed = []
            notices = [_plugin_sources_notice("the plugin listing failed")]
    declared = {plugin.name for plugin in configuration.plugins}
    # A listed plugin whose tool group would take a namespace the agent uses is left out with a
    # notice: a user's Registry plugin must not fail every Session of the agent.
    taken = {
        *(normalize_core_tool_identifier(plugin.name) for plugin in configuration.plugins),
        # Normalized as the tools' namespaces will be: `pdf-studio` and `pdf_studio` collide.
        *(normalize_core_tool_identifier(source.namespace) for source in configuration.mcps),
        *(tool.key.namespace for tool in configuration.provided_tools),
    }
    kept: list[PluginCapabilityConfiguration] = []
    clashing: list[str] = []
    for plugin in listed:
        if plugin.name in declared:
            continue
        if normalize_core_tool_identifier(plugin.name) in taken:
            clashing.append(plugin.name)
            continue
        kept.append(plugin)
        # Two listed plugins can clash too: the first one listed keeps the namespace.
        taken.add(normalize_core_tool_identifier(plugin.name))
    if clashing:
        logger.warning("listed plugins clash with the agent's tool namespaces", plugins=clashing)
        notices = [
            *notices,
            _plugin_sources_notice(
                f"{', '.join(sorted(clashing))} would take a tool namespace already in use",
                source_id=PLUGIN_CLASH_NOTICE_ID,
            ),
        ]
    return (
        configuration.model_copy(
            update={
                "plugins": [*configuration.plugins, *kept],
                "listed_plugins": [plugin.name for plugin in kept],
            }
        ),
        notices,
    )


def _with_named_plugins_only(configuration: CapabilityConfiguration) -> CapabilityConfiguration:
    """`configuration` with only the plugins `plugin_names` names, when it names some.

    The listing stays whole in `listed_plugins`: a subagent narrows what its parent listed
    without changing what a later revision keeps pinned.
    """

    names = configuration.plugin_names
    if names is None:
        return configuration
    kept = set(names)
    return configuration.model_copy(
        update={"plugins": [plugin for plugin in configuration.plugins if plugin.name in kept]}
    )


def requests_same_capabilities(
    requested: CapabilityConfiguration, prepared: CapabilityConfiguration
) -> bool:
    """Whether `requested` asks for the capabilities `prepared` was prepared from.

    `prepare` adds the plugins the plugin sources listed, keeps only the plugins `plugin_names`
    names, and moves each one where the Host mounted it. So a declared plugin compares by its
    name, version and mount ref, and the listed ones by the sources and key they came from.
    """

    return _request_shape(_with_named_plugins_only(requested)) == _request_shape(prepared)


def _request_shape(
    configuration: CapabilityConfiguration,
) -> tuple[CapabilityConfiguration, list[PluginMountTarget]]:
    listed = set(configuration.listed_plugins)
    declared = [plugin.target for plugin in configuration.plugins if plugin.name not in listed]
    return configuration.model_copy(update={"plugins": [], "listed_plugins": []}), declared


def _with_plugin_connectors(
    configuration: CapabilityConfiguration, *, has_host: bool
) -> MistralConnectorConfiguration | None:
    """The connector configuration to list with: `configuration`'s, with the connector ids its
    plugins declare, for the connector host to match.

    An agent with no connector of its own gets an empty selection, as the Session user, so only
    its plugins' connectors are listed. A Host without a connector host mounts none of them, and
    neither does one whose connectors run as its deployment: a plugin's connectors are the
    Session user's, and as the deployment they would be the deployer's, for every user.
    """

    declared = list(
        dict.fromkeys(
            connector_id for plugin in configuration.plugins for connector_id in plugin.connectors
        )
    )
    if not declared:
        return configuration.connectors
    if not has_host:
        logger.warning("plugin connectors need a connector host; none is mounted")
        return configuration.connectors
    if (
        configuration.connectors is not None
        and configuration.connectors.execution_identity == "deployment"
    ):
        logger.warning("plugin connectors run as the Session user; a deployment mounts none")
        return configuration.connectors
    # The union of the tools every plugin declares for one id.
    tools: dict[str, list[str]] = {}
    for plugin in configuration.plugins:
        for connector_id, declared_tools in plugin.connector_tools.items():
            tools[connector_id] = list(
                dict.fromkeys([*tools.get(connector_id, []), *declared_tools])
            )
    connectors = configuration.connectors or MistralConnectorConfiguration(
        selection=ConnectorAllowlistSelection(connector_ids=[])
    )
    return connectors.model_copy(
        update={"plugin_connectors": declared, "plugin_connector_tools": tools}
    )


def _plugin_sources_notice(
    reason: str, *, source_id: str = PLUGIN_SOURCES_NOTICE_ID
) -> CapabilitySourceNotice:
    return CapabilitySourceNotice(
        source_id=source_id,
        public_message=f"Some plugins are unavailable: {reason}.",
        context_message=(
            f"Some plugins of this session are unavailable ({reason}): their skills and tools "
            "are not listed."
        ),
    )


def _build_core_plugins(
    configuration: CapabilityConfiguration,
    groups: Mapping[str, core_protocol.ToolGroupDefinition],
) -> list[core_protocol.PluginContextDefinition]:
    """One Core plugin context per plugin: its skills, and its tools as one group.

    The group takes the plugin's name as a Core tool identifier: `pdf-studio` tools are
    `pdf_studio.<tool>`.
    """
    contexts: list[core_protocol.PluginContextDefinition] = []
    for plugin in configuration.plugins:
        group = groups.get(normalize_core_tool_identifier(plugin.name))
        contexts.append(
            core_protocol.PluginContextDefinition(
                name=plugin.name,
                description=plugin.description,
                path=plugin.root,
                capabilities=core_protocol.HarnessCapabilitySet(
                    tool_groups=[group] if group is not None else [],
                    skills=list(plugin.skills),
                ),
            )
        )
    return contexts


def check_direct_tool_names(tools: Sequence[ProvidedToolDefinition]) -> None:
    """Refuse two tools that the model calls directly under the same name.

    A Session runs this check on all the tools its model sees, once their sources listed
    them. Run it on the tools of an agent configuration to refuse the configuration before
    any Session: it then sees no tool that an MCP server or a connector lists.
    """
    direct_names: dict[str, str] = {}
    for tool in tools:
        if tool.model_access not in {"direct", "both"}:
            continue
        direct_name = tool.direct_function_name
        previous = direct_names.get(direct_name)
        if previous is not None:
            raise ToolNameCollisionError(
                f"direct tools {previous!r} and {tool.key.qualified_name!r} both take the "
                f"name {direct_name!r}; rename one of them or make it programmatic"
            )
        direct_names[direct_name] = tool.key.qualified_name


def _build_core_tool_groups(
    tools: list[ProvidedToolDefinition],
    *,
    descriptions: Mapping[str, str],
) -> list[core_protocol.ToolGroupDefinition]:
    check_direct_tool_names(tools)
    grouped: dict[str, list[ProvidedToolDefinition]] = defaultdict(list)
    for tool in tools:
        grouped[tool.key.namespace].append(tool)

    return [
        core_protocol.ToolGroupDefinition(
            name=namespace,
            description=descriptions.get(namespace, ""),
            tools=[
                core_protocol.ProvidedToolDefinition(
                    name=tool.key.name,
                    description=tool.description,
                    input_schema=tool.input_schema,
                    output_schema=tool.output_schema,
                    exposure=_to_core_exposure(tool.model_access),
                    direct_name=tool.direct_name,
                )
                for tool in namespace_tools
            ],
        )
        for namespace, namespace_tools in grouped.items()
    ]


def _to_core_exposure(
    model_access: ModelAccess,
) -> Literal["programmatic", "direct", "direct_and_programmatic"]:
    if model_access == "both":
        return "direct_and_programmatic"
    return model_access


def _build_core_hook_bindings(
    hooks: list[HarnessHookDefinition],
    catalog: list[core_protocol.HarnessHookToolKey],
) -> list[core_protocol.HarnessHookBinding]:
    by_name: dict[str, list[core_protocol.HarnessHookToolKey]] = defaultdict(list)
    for tool_key in catalog:
        by_name[tool_key.qualified_name].append(tool_key)

    bindings: list[core_protocol.HarnessHookBinding] = []
    seen_ids: set[str] = set()
    for order, hook in enumerate(hooks):
        if hook.id in seen_ids:
            raise AgentConfigurationError(f"duplicate Harness Hook id {hook.id!r}")
        seen_ids.add(hook.id)
        if isinstance(hook.matcher, AlwaysHookMatcher):
            selector: core_protocol.HarnessHookSelector = core_protocol.AlwaysHookSelector()
        else:
            assert isinstance(hook.matcher, ToolNameHookMatcher)
            selected: list[core_protocol.HarnessHookToolKey] = []
            for name in hook.matcher.tool_names:
                matches = by_name.get(name, [])
                if not matches and name in core_protocol.ALWAYS_RESERVED_RUNTIME_BUILTIN_TOOL_NAMES:
                    # The Session does not expose this built-in, so the hook cannot see it.
                    continue
                if not matches:
                    raise ValueError(f"Harness Hook {hook.id!r} matches unknown tool {name!r}")
                if len(matches) > 1:
                    targets = ", ".join(sorted(match.target for match in matches))
                    raise ValueError(
                        f"Harness Hook {hook.id!r} matches ambiguous tool {name!r}: {targets}"
                    )
                selected.append(matches[0])
            if not selected:
                continue
            selector = core_protocol.ToolKeysHookSelector(tool_keys=selected)
        bindings.append(
            core_protocol.HarnessHookBinding(
                id=hook.id,
                point=hook.point,
                order=order,
                selector=selector,
            )
        )
    return bindings


def _failed_source_ids(listings: Mapping[str, object]) -> frozenset[str]:
    return frozenset(
        source_id for source_id, listing in listings.items() if isinstance(listing, Exception)
    )


__all__ = [
    "CapabilityListingFailures",
    "CapabilityManager",
    "CapabilityRefreshOutcome",
    "CapabilityRelistResult",
    "CapabilitySourceNotFoundError",
    "PreparedCapabilities",
    "requests_same_capabilities",
]
