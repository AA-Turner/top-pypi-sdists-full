"""
Main interface for networkmanager service.

[Documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_networkmanager/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from aiobotocore.session import get_session
    from types_aiobotocore_networkmanager import (
        Client,
        DescribeGlobalNetworksPaginator,
        GetConnectPeerAssociationsPaginator,
        GetConnectionsPaginator,
        GetCoreNetworkChangeEventsPaginator,
        GetCoreNetworkChangeSetPaginator,
        GetCustomerGatewayAssociationsPaginator,
        GetDevicesPaginator,
        GetLinkAssociationsPaginator,
        GetLinksPaginator,
        GetNetworkResourceCountsPaginator,
        GetNetworkResourceRelationshipsPaginator,
        GetNetworkResourcesPaginator,
        GetNetworkRoutesPaginator,
        GetNetworkTelemetryPaginator,
        GetSitesPaginator,
        GetSseConnectRoutesPaginator,
        GetTransitGatewayConnectPeerAssociationsPaginator,
        GetTransitGatewayRegistrationsPaginator,
        ListAttachmentNatConfigurationsPaginator,
        ListAttachmentRoutingPolicyAssociationsPaginator,
        ListAttachmentsPaginator,
        ListConnectPeersPaginator,
        ListContextChangesPaginator,
        ListContextStoreAssociationsPaginator,
        ListContextStoresPaginator,
        ListContextsPaginator,
        ListCoreNetworkDryRunRoutesPaginator,
        ListCoreNetworkPolicyVersionsPaginator,
        ListCoreNetworkPrefixListAssociationsPaginator,
        ListCoreNetworkRoutingInformationPaginator,
        ListCoreNetworksPaginator,
        ListNetworkScopePrincipalsPaginator,
        ListNetworkScopesPaginator,
        ListPeeringsPaginator,
        ListSSERegionsPaginator,
        ListSseConnectTransitGatewayAttachmentsPaginator,
        ListSseConnectsPaginator,
        NetworkManagerClient,
    )

    session = get_session()
    async with session.create_client("networkmanager") as client:
        client: NetworkManagerClient
        ...


    describe_global_networks_paginator: DescribeGlobalNetworksPaginator = client.get_paginator("describe_global_networks")
    get_connect_peer_associations_paginator: GetConnectPeerAssociationsPaginator = client.get_paginator("get_connect_peer_associations")
    get_connections_paginator: GetConnectionsPaginator = client.get_paginator("get_connections")
    get_core_network_change_events_paginator: GetCoreNetworkChangeEventsPaginator = client.get_paginator("get_core_network_change_events")
    get_core_network_change_set_paginator: GetCoreNetworkChangeSetPaginator = client.get_paginator("get_core_network_change_set")
    get_customer_gateway_associations_paginator: GetCustomerGatewayAssociationsPaginator = client.get_paginator("get_customer_gateway_associations")
    get_devices_paginator: GetDevicesPaginator = client.get_paginator("get_devices")
    get_link_associations_paginator: GetLinkAssociationsPaginator = client.get_paginator("get_link_associations")
    get_links_paginator: GetLinksPaginator = client.get_paginator("get_links")
    get_network_resource_counts_paginator: GetNetworkResourceCountsPaginator = client.get_paginator("get_network_resource_counts")
    get_network_resource_relationships_paginator: GetNetworkResourceRelationshipsPaginator = client.get_paginator("get_network_resource_relationships")
    get_network_resources_paginator: GetNetworkResourcesPaginator = client.get_paginator("get_network_resources")
    get_network_routes_paginator: GetNetworkRoutesPaginator = client.get_paginator("get_network_routes")
    get_network_telemetry_paginator: GetNetworkTelemetryPaginator = client.get_paginator("get_network_telemetry")
    get_sites_paginator: GetSitesPaginator = client.get_paginator("get_sites")
    get_sse_connect_routes_paginator: GetSseConnectRoutesPaginator = client.get_paginator("get_sse_connect_routes")
    get_transit_gateway_connect_peer_associations_paginator: GetTransitGatewayConnectPeerAssociationsPaginator = client.get_paginator("get_transit_gateway_connect_peer_associations")
    get_transit_gateway_registrations_paginator: GetTransitGatewayRegistrationsPaginator = client.get_paginator("get_transit_gateway_registrations")
    list_attachment_nat_configurations_paginator: ListAttachmentNatConfigurationsPaginator = client.get_paginator("list_attachment_nat_configurations")
    list_attachment_routing_policy_associations_paginator: ListAttachmentRoutingPolicyAssociationsPaginator = client.get_paginator("list_attachment_routing_policy_associations")
    list_attachments_paginator: ListAttachmentsPaginator = client.get_paginator("list_attachments")
    list_connect_peers_paginator: ListConnectPeersPaginator = client.get_paginator("list_connect_peers")
    list_context_changes_paginator: ListContextChangesPaginator = client.get_paginator("list_context_changes")
    list_context_store_associations_paginator: ListContextStoreAssociationsPaginator = client.get_paginator("list_context_store_associations")
    list_context_stores_paginator: ListContextStoresPaginator = client.get_paginator("list_context_stores")
    list_contexts_paginator: ListContextsPaginator = client.get_paginator("list_contexts")
    list_core_network_dry_run_routes_paginator: ListCoreNetworkDryRunRoutesPaginator = client.get_paginator("list_core_network_dry_run_routes")
    list_core_network_policy_versions_paginator: ListCoreNetworkPolicyVersionsPaginator = client.get_paginator("list_core_network_policy_versions")
    list_core_network_prefix_list_associations_paginator: ListCoreNetworkPrefixListAssociationsPaginator = client.get_paginator("list_core_network_prefix_list_associations")
    list_core_network_routing_information_paginator: ListCoreNetworkRoutingInformationPaginator = client.get_paginator("list_core_network_routing_information")
    list_core_networks_paginator: ListCoreNetworksPaginator = client.get_paginator("list_core_networks")
    list_network_scope_principals_paginator: ListNetworkScopePrincipalsPaginator = client.get_paginator("list_network_scope_principals")
    list_network_scopes_paginator: ListNetworkScopesPaginator = client.get_paginator("list_network_scopes")
    list_peerings_paginator: ListPeeringsPaginator = client.get_paginator("list_peerings")
    list_sse_regions_paginator: ListSSERegionsPaginator = client.get_paginator("list_sse_regions")
    list_sse_connect_transit_gateway_attachments_paginator: ListSseConnectTransitGatewayAttachmentsPaginator = client.get_paginator("list_sse_connect_transit_gateway_attachments")
    list_sse_connects_paginator: ListSseConnectsPaginator = client.get_paginator("list_sse_connects")
    ```
"""

from .client import NetworkManagerClient
from .paginator import (
    DescribeGlobalNetworksPaginator,
    GetConnectionsPaginator,
    GetConnectPeerAssociationsPaginator,
    GetCoreNetworkChangeEventsPaginator,
    GetCoreNetworkChangeSetPaginator,
    GetCustomerGatewayAssociationsPaginator,
    GetDevicesPaginator,
    GetLinkAssociationsPaginator,
    GetLinksPaginator,
    GetNetworkResourceCountsPaginator,
    GetNetworkResourceRelationshipsPaginator,
    GetNetworkResourcesPaginator,
    GetNetworkRoutesPaginator,
    GetNetworkTelemetryPaginator,
    GetSitesPaginator,
    GetSseConnectRoutesPaginator,
    GetTransitGatewayConnectPeerAssociationsPaginator,
    GetTransitGatewayRegistrationsPaginator,
    ListAttachmentNatConfigurationsPaginator,
    ListAttachmentRoutingPolicyAssociationsPaginator,
    ListAttachmentsPaginator,
    ListConnectPeersPaginator,
    ListContextChangesPaginator,
    ListContextsPaginator,
    ListContextStoreAssociationsPaginator,
    ListContextStoresPaginator,
    ListCoreNetworkDryRunRoutesPaginator,
    ListCoreNetworkPolicyVersionsPaginator,
    ListCoreNetworkPrefixListAssociationsPaginator,
    ListCoreNetworkRoutingInformationPaginator,
    ListCoreNetworksPaginator,
    ListNetworkScopePrincipalsPaginator,
    ListNetworkScopesPaginator,
    ListPeeringsPaginator,
    ListSseConnectsPaginator,
    ListSseConnectTransitGatewayAttachmentsPaginator,
    ListSSERegionsPaginator,
)

Client = NetworkManagerClient


__all__ = (
    "Client",
    "DescribeGlobalNetworksPaginator",
    "GetConnectPeerAssociationsPaginator",
    "GetConnectionsPaginator",
    "GetCoreNetworkChangeEventsPaginator",
    "GetCoreNetworkChangeSetPaginator",
    "GetCustomerGatewayAssociationsPaginator",
    "GetDevicesPaginator",
    "GetLinkAssociationsPaginator",
    "GetLinksPaginator",
    "GetNetworkResourceCountsPaginator",
    "GetNetworkResourceRelationshipsPaginator",
    "GetNetworkResourcesPaginator",
    "GetNetworkRoutesPaginator",
    "GetNetworkTelemetryPaginator",
    "GetSitesPaginator",
    "GetSseConnectRoutesPaginator",
    "GetTransitGatewayConnectPeerAssociationsPaginator",
    "GetTransitGatewayRegistrationsPaginator",
    "ListAttachmentNatConfigurationsPaginator",
    "ListAttachmentRoutingPolicyAssociationsPaginator",
    "ListAttachmentsPaginator",
    "ListConnectPeersPaginator",
    "ListContextChangesPaginator",
    "ListContextStoreAssociationsPaginator",
    "ListContextStoresPaginator",
    "ListContextsPaginator",
    "ListCoreNetworkDryRunRoutesPaginator",
    "ListCoreNetworkPolicyVersionsPaginator",
    "ListCoreNetworkPrefixListAssociationsPaginator",
    "ListCoreNetworkRoutingInformationPaginator",
    "ListCoreNetworksPaginator",
    "ListNetworkScopePrincipalsPaginator",
    "ListNetworkScopesPaginator",
    "ListPeeringsPaginator",
    "ListSSERegionsPaginator",
    "ListSseConnectTransitGatewayAttachmentsPaginator",
    "ListSseConnectsPaginator",
    "NetworkManagerClient",
)
