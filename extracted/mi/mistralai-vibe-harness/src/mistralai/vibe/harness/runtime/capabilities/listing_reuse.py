"""Which saved source listings a refresh reuses instead of listing again."""

from collections.abc import Mapping
from typing import Literal

from ...app_server.session.models.configuration import PluginSourceDefinition
from ..logging import get_logger
from .models import (
    CapabilityConfiguration,
    MistralConnectorConfiguration,
    SessionMaterialization,
)
from .plugins.mcp import McpSourceListing
from .plugins.mistral_connectors import MistralConnectorListing

# A replay on edited code is where an adoption lists what its history lacks, and gets stuck.
logger = get_logger(__name__, during_replay=True)


type ListingReuse = Literal["healthy_mcp", "unchanged", "active"]
"""Which saved listings a refresh reuses instead of listing again. `healthy_mcp`: the healthy
`http` and `stdio` MCP sources whose listing inputs are unchanged; a local refresh, where
listing again costs only time. `unchanged`: every source whose listing inputs are unchanged,
failed or not, the plugins and the connectors included; a restored Session adopting another
agent, whose replay must list nothing its run did not. `active`: when the MCP sources and the
connectors are configured as in the active revision, every one of them keeps its active
listing, a failed one its failure, Host-owned sources included; a change of the model alone,
which a slow or failing source must not hold or strip of its tools. Otherwise as
`healthy_mcp`."""


PLUGIN_SOURCES_NOTICE_ID = "plugin_sources"
"""The source ID of the notice a failed plugin listing leaves."""


def keeps_plugin_listing(
    configuration: CapabilityConfiguration, previous: SessionMaterialization, *, keep_failed: bool
) -> bool:
    """Whether `configuration` keeps the plugins `previous` listed instead of listing again."""

    return (
        previous.configuration.plugin_sources == configuration.plugin_sources
        and previous.configuration.plugin_listing_key == configuration.plugin_listing_key
        # A failed listing is not kept: the next revision lists again, unless it must list
        # nothing the active revision listed (`keep_failed`).
        and (
            keep_failed
            or not any(
                notice.source_id == PLUGIN_SOURCES_NOTICE_ID for notice in previous.source_notices
            )
        )
    )


def warn_of_plugin_listing_on_adoption(plugin_sources: list[PluginSourceDefinition]) -> None:
    """Warn, before it is scheduled, of the plugin listing an adoption that must list nothing
    makes all the same: a replay fails at that listing, before any later warning."""

    if plugin_sources:
        _warn(
            plugin_source_ids=[f"{source.kind}:{source.name or '*'}" for source in plugin_sources]
        )


def warn_of_listings_on_adoption(
    configuration: CapabilityConfiguration,
    connectors: MistralConnectorConfiguration | None,
    known_mcp_listings: Mapping[str, McpSourceListing] | None,
    known_connector_listing: MistralConnectorListing | None,
) -> None:
    """Warn of the MCP sources and connectors an adoption that must list nothing lists all the
    same: on a durable host, a replay that adopts where its run did not then schedules work its
    history lacks. The plugins are listed, and warned of, before."""

    mcp_source_ids = sorted(
        source.id for source in configuration.mcps if source.id not in (known_mcp_listings or {})
    )
    lists_connectors = connectors is not None and known_connector_listing is None
    if mcp_source_ids or lists_connectors:
        _warn(mcp_source_ids=mcp_source_ids, lists_connectors=lists_connectors)


def _warn(
    *,
    mcp_source_ids: list[str] | None = None,
    plugin_source_ids: list[str] | None = None,
    lists_connectors: bool = False,
) -> None:
    logger.warning(
        "adopted_agent_lists_sources",
        mcp_source_ids=mcp_source_ids or [],
        plugin_source_ids=plugin_source_ids or [],
        lists_connectors=lists_connectors,
    )
