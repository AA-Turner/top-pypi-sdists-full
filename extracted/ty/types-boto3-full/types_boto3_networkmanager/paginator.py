"""
Type annotations for networkmanager service client paginators.

[Documentation](https://youtype.github.io/types_boto3_docs/types_boto3_networkmanager/paginators/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from boto3.session import Session

    from types_boto3_networkmanager.client import NetworkManagerClient
    from types_boto3_networkmanager.paginator import (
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
    )

    session = Session()
    client: NetworkManagerClient = session.client("networkmanager")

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

from __future__ import annotations

import sys
from typing import TYPE_CHECKING

from botocore.paginate import PageIterator, Paginator

from .type_defs import (
    DescribeGlobalNetworksRequestPaginateTypeDef,
    DescribeGlobalNetworksResponseTypeDef,
    GetConnectionsRequestPaginateTypeDef,
    GetConnectionsResponseTypeDef,
    GetConnectPeerAssociationsRequestPaginateTypeDef,
    GetConnectPeerAssociationsResponseTypeDef,
    GetCoreNetworkChangeEventsRequestPaginateTypeDef,
    GetCoreNetworkChangeEventsResponseTypeDef,
    GetCoreNetworkChangeSetRequestPaginateTypeDef,
    GetCoreNetworkChangeSetResponseTypeDef,
    GetCustomerGatewayAssociationsRequestPaginateTypeDef,
    GetCustomerGatewayAssociationsResponseTypeDef,
    GetDevicesRequestPaginateTypeDef,
    GetDevicesResponseTypeDef,
    GetLinkAssociationsRequestPaginateTypeDef,
    GetLinkAssociationsResponseTypeDef,
    GetLinksRequestPaginateTypeDef,
    GetLinksResponseTypeDef,
    GetNetworkResourceCountsRequestPaginateTypeDef,
    GetNetworkResourceCountsResponseTypeDef,
    GetNetworkResourceRelationshipsRequestPaginateTypeDef,
    GetNetworkResourceRelationshipsResponseTypeDef,
    GetNetworkResourcesRequestPaginateTypeDef,
    GetNetworkResourcesResponseTypeDef,
    GetNetworkRoutesRequestPaginateTypeDef,
    GetNetworkRoutesResponseTypeDef,
    GetNetworkTelemetryRequestPaginateTypeDef,
    GetNetworkTelemetryResponseTypeDef,
    GetSitesRequestPaginateTypeDef,
    GetSitesResponseTypeDef,
    GetSseConnectRoutesRequestPaginateTypeDef,
    GetSseConnectRoutesResponseTypeDef,
    GetTransitGatewayConnectPeerAssociationsRequestPaginateTypeDef,
    GetTransitGatewayConnectPeerAssociationsResponseTypeDef,
    GetTransitGatewayRegistrationsRequestPaginateTypeDef,
    GetTransitGatewayRegistrationsResponseTypeDef,
    ListAttachmentNatConfigurationsRequestPaginateTypeDef,
    ListAttachmentNatConfigurationsResponseTypeDef,
    ListAttachmentRoutingPolicyAssociationsRequestPaginateTypeDef,
    ListAttachmentRoutingPolicyAssociationsResponseTypeDef,
    ListAttachmentsRequestPaginateTypeDef,
    ListAttachmentsResponseTypeDef,
    ListConnectPeersRequestPaginateTypeDef,
    ListConnectPeersResponseTypeDef,
    ListContextChangesRequestPaginateTypeDef,
    ListContextChangesResponseTypeDef,
    ListContextsRequestPaginateTypeDef,
    ListContextsResponseTypeDef,
    ListContextStoreAssociationsRequestPaginateTypeDef,
    ListContextStoreAssociationsResponseTypeDef,
    ListContextStoresRequestPaginateTypeDef,
    ListContextStoresResponseTypeDef,
    ListCoreNetworkDryRunRoutesRequestPaginateTypeDef,
    ListCoreNetworkDryRunRoutesResponseTypeDef,
    ListCoreNetworkPolicyVersionsRequestPaginateTypeDef,
    ListCoreNetworkPolicyVersionsResponseTypeDef,
    ListCoreNetworkPrefixListAssociationsRequestPaginateTypeDef,
    ListCoreNetworkPrefixListAssociationsResponseTypeDef,
    ListCoreNetworkRoutingInformationRequestPaginateTypeDef,
    ListCoreNetworkRoutingInformationResponseTypeDef,
    ListCoreNetworksRequestPaginateTypeDef,
    ListCoreNetworksResponseTypeDef,
    ListNetworkScopePrincipalsRequestPaginateTypeDef,
    ListNetworkScopePrincipalsResponseTypeDef,
    ListNetworkScopesRequestPaginateTypeDef,
    ListNetworkScopesResponseTypeDef,
    ListPeeringsRequestPaginateTypeDef,
    ListPeeringsResponseTypeDef,
    ListSseConnectsRequestPaginateTypeDef,
    ListSseConnectsResponseTypeDef,
    ListSseConnectTransitGatewayAttachmentsRequestPaginateTypeDef,
    ListSseConnectTransitGatewayAttachmentsResponseTypeDef,
    ListSSERegionsRequestPaginateTypeDef,
    ListSSERegionsResponseTypeDef,
)

if sys.version_info >= (3, 12):
    from typing import Unpack
else:
    from typing_extensions import Unpack


__all__ = (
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
)


if TYPE_CHECKING:
    _DescribeGlobalNetworksPaginatorBase = Paginator[DescribeGlobalNetworksResponseTypeDef]
else:
    _DescribeGlobalNetworksPaginatorBase = Paginator  # type: ignore[assignment]


class DescribeGlobalNetworksPaginator(_DescribeGlobalNetworksPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/networkmanager/paginator/DescribeGlobalNetworks.html#NetworkManager.Paginator.DescribeGlobalNetworks)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_networkmanager/paginators/#describeglobalnetworkspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[DescribeGlobalNetworksRequestPaginateTypeDef]
    ) -> PageIterator[DescribeGlobalNetworksResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/networkmanager/paginator/DescribeGlobalNetworks.html#NetworkManager.Paginator.DescribeGlobalNetworks.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_networkmanager/paginators/#describeglobalnetworkspaginator)
        """


if TYPE_CHECKING:
    _GetConnectPeerAssociationsPaginatorBase = Paginator[GetConnectPeerAssociationsResponseTypeDef]
else:
    _GetConnectPeerAssociationsPaginatorBase = Paginator  # type: ignore[assignment]


class GetConnectPeerAssociationsPaginator(_GetConnectPeerAssociationsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/networkmanager/paginator/GetConnectPeerAssociations.html#NetworkManager.Paginator.GetConnectPeerAssociations)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_networkmanager/paginators/#getconnectpeerassociationspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[GetConnectPeerAssociationsRequestPaginateTypeDef]
    ) -> PageIterator[GetConnectPeerAssociationsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/networkmanager/paginator/GetConnectPeerAssociations.html#NetworkManager.Paginator.GetConnectPeerAssociations.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_networkmanager/paginators/#getconnectpeerassociationspaginator)
        """


if TYPE_CHECKING:
    _GetConnectionsPaginatorBase = Paginator[GetConnectionsResponseTypeDef]
else:
    _GetConnectionsPaginatorBase = Paginator  # type: ignore[assignment]


class GetConnectionsPaginator(_GetConnectionsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/networkmanager/paginator/GetConnections.html#NetworkManager.Paginator.GetConnections)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_networkmanager/paginators/#getconnectionspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[GetConnectionsRequestPaginateTypeDef]
    ) -> PageIterator[GetConnectionsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/networkmanager/paginator/GetConnections.html#NetworkManager.Paginator.GetConnections.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_networkmanager/paginators/#getconnectionspaginator)
        """


if TYPE_CHECKING:
    _GetCoreNetworkChangeEventsPaginatorBase = Paginator[GetCoreNetworkChangeEventsResponseTypeDef]
else:
    _GetCoreNetworkChangeEventsPaginatorBase = Paginator  # type: ignore[assignment]


class GetCoreNetworkChangeEventsPaginator(_GetCoreNetworkChangeEventsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/networkmanager/paginator/GetCoreNetworkChangeEvents.html#NetworkManager.Paginator.GetCoreNetworkChangeEvents)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_networkmanager/paginators/#getcorenetworkchangeeventspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[GetCoreNetworkChangeEventsRequestPaginateTypeDef]
    ) -> PageIterator[GetCoreNetworkChangeEventsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/networkmanager/paginator/GetCoreNetworkChangeEvents.html#NetworkManager.Paginator.GetCoreNetworkChangeEvents.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_networkmanager/paginators/#getcorenetworkchangeeventspaginator)
        """


if TYPE_CHECKING:
    _GetCoreNetworkChangeSetPaginatorBase = Paginator[GetCoreNetworkChangeSetResponseTypeDef]
else:
    _GetCoreNetworkChangeSetPaginatorBase = Paginator  # type: ignore[assignment]


class GetCoreNetworkChangeSetPaginator(_GetCoreNetworkChangeSetPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/networkmanager/paginator/GetCoreNetworkChangeSet.html#NetworkManager.Paginator.GetCoreNetworkChangeSet)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_networkmanager/paginators/#getcorenetworkchangesetpaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[GetCoreNetworkChangeSetRequestPaginateTypeDef]
    ) -> PageIterator[GetCoreNetworkChangeSetResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/networkmanager/paginator/GetCoreNetworkChangeSet.html#NetworkManager.Paginator.GetCoreNetworkChangeSet.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_networkmanager/paginators/#getcorenetworkchangesetpaginator)
        """


if TYPE_CHECKING:
    _GetCustomerGatewayAssociationsPaginatorBase = Paginator[
        GetCustomerGatewayAssociationsResponseTypeDef
    ]
else:
    _GetCustomerGatewayAssociationsPaginatorBase = Paginator  # type: ignore[assignment]


class GetCustomerGatewayAssociationsPaginator(_GetCustomerGatewayAssociationsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/networkmanager/paginator/GetCustomerGatewayAssociations.html#NetworkManager.Paginator.GetCustomerGatewayAssociations)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_networkmanager/paginators/#getcustomergatewayassociationspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[GetCustomerGatewayAssociationsRequestPaginateTypeDef]
    ) -> PageIterator[GetCustomerGatewayAssociationsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/networkmanager/paginator/GetCustomerGatewayAssociations.html#NetworkManager.Paginator.GetCustomerGatewayAssociations.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_networkmanager/paginators/#getcustomergatewayassociationspaginator)
        """


if TYPE_CHECKING:
    _GetDevicesPaginatorBase = Paginator[GetDevicesResponseTypeDef]
else:
    _GetDevicesPaginatorBase = Paginator  # type: ignore[assignment]


class GetDevicesPaginator(_GetDevicesPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/networkmanager/paginator/GetDevices.html#NetworkManager.Paginator.GetDevices)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_networkmanager/paginators/#getdevicespaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[GetDevicesRequestPaginateTypeDef]
    ) -> PageIterator[GetDevicesResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/networkmanager/paginator/GetDevices.html#NetworkManager.Paginator.GetDevices.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_networkmanager/paginators/#getdevicespaginator)
        """


if TYPE_CHECKING:
    _GetLinkAssociationsPaginatorBase = Paginator[GetLinkAssociationsResponseTypeDef]
else:
    _GetLinkAssociationsPaginatorBase = Paginator  # type: ignore[assignment]


class GetLinkAssociationsPaginator(_GetLinkAssociationsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/networkmanager/paginator/GetLinkAssociations.html#NetworkManager.Paginator.GetLinkAssociations)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_networkmanager/paginators/#getlinkassociationspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[GetLinkAssociationsRequestPaginateTypeDef]
    ) -> PageIterator[GetLinkAssociationsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/networkmanager/paginator/GetLinkAssociations.html#NetworkManager.Paginator.GetLinkAssociations.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_networkmanager/paginators/#getlinkassociationspaginator)
        """


if TYPE_CHECKING:
    _GetLinksPaginatorBase = Paginator[GetLinksResponseTypeDef]
else:
    _GetLinksPaginatorBase = Paginator  # type: ignore[assignment]


class GetLinksPaginator(_GetLinksPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/networkmanager/paginator/GetLinks.html#NetworkManager.Paginator.GetLinks)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_networkmanager/paginators/#getlinkspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[GetLinksRequestPaginateTypeDef]
    ) -> PageIterator[GetLinksResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/networkmanager/paginator/GetLinks.html#NetworkManager.Paginator.GetLinks.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_networkmanager/paginators/#getlinkspaginator)
        """


if TYPE_CHECKING:
    _GetNetworkResourceCountsPaginatorBase = Paginator[GetNetworkResourceCountsResponseTypeDef]
else:
    _GetNetworkResourceCountsPaginatorBase = Paginator  # type: ignore[assignment]


class GetNetworkResourceCountsPaginator(_GetNetworkResourceCountsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/networkmanager/paginator/GetNetworkResourceCounts.html#NetworkManager.Paginator.GetNetworkResourceCounts)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_networkmanager/paginators/#getnetworkresourcecountspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[GetNetworkResourceCountsRequestPaginateTypeDef]
    ) -> PageIterator[GetNetworkResourceCountsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/networkmanager/paginator/GetNetworkResourceCounts.html#NetworkManager.Paginator.GetNetworkResourceCounts.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_networkmanager/paginators/#getnetworkresourcecountspaginator)
        """


if TYPE_CHECKING:
    _GetNetworkResourceRelationshipsPaginatorBase = Paginator[
        GetNetworkResourceRelationshipsResponseTypeDef
    ]
else:
    _GetNetworkResourceRelationshipsPaginatorBase = Paginator  # type: ignore[assignment]


class GetNetworkResourceRelationshipsPaginator(_GetNetworkResourceRelationshipsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/networkmanager/paginator/GetNetworkResourceRelationships.html#NetworkManager.Paginator.GetNetworkResourceRelationships)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_networkmanager/paginators/#getnetworkresourcerelationshipspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[GetNetworkResourceRelationshipsRequestPaginateTypeDef]
    ) -> PageIterator[GetNetworkResourceRelationshipsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/networkmanager/paginator/GetNetworkResourceRelationships.html#NetworkManager.Paginator.GetNetworkResourceRelationships.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_networkmanager/paginators/#getnetworkresourcerelationshipspaginator)
        """


if TYPE_CHECKING:
    _GetNetworkResourcesPaginatorBase = Paginator[GetNetworkResourcesResponseTypeDef]
else:
    _GetNetworkResourcesPaginatorBase = Paginator  # type: ignore[assignment]


class GetNetworkResourcesPaginator(_GetNetworkResourcesPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/networkmanager/paginator/GetNetworkResources.html#NetworkManager.Paginator.GetNetworkResources)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_networkmanager/paginators/#getnetworkresourcespaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[GetNetworkResourcesRequestPaginateTypeDef]
    ) -> PageIterator[GetNetworkResourcesResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/networkmanager/paginator/GetNetworkResources.html#NetworkManager.Paginator.GetNetworkResources.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_networkmanager/paginators/#getnetworkresourcespaginator)
        """


if TYPE_CHECKING:
    _GetNetworkRoutesPaginatorBase = Paginator[GetNetworkRoutesResponseTypeDef]
else:
    _GetNetworkRoutesPaginatorBase = Paginator  # type: ignore[assignment]


class GetNetworkRoutesPaginator(_GetNetworkRoutesPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/networkmanager/paginator/GetNetworkRoutes.html#NetworkManager.Paginator.GetNetworkRoutes)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_networkmanager/paginators/#getnetworkroutespaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[GetNetworkRoutesRequestPaginateTypeDef]
    ) -> PageIterator[GetNetworkRoutesResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/networkmanager/paginator/GetNetworkRoutes.html#NetworkManager.Paginator.GetNetworkRoutes.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_networkmanager/paginators/#getnetworkroutespaginator)
        """


if TYPE_CHECKING:
    _GetNetworkTelemetryPaginatorBase = Paginator[GetNetworkTelemetryResponseTypeDef]
else:
    _GetNetworkTelemetryPaginatorBase = Paginator  # type: ignore[assignment]


class GetNetworkTelemetryPaginator(_GetNetworkTelemetryPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/networkmanager/paginator/GetNetworkTelemetry.html#NetworkManager.Paginator.GetNetworkTelemetry)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_networkmanager/paginators/#getnetworktelemetrypaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[GetNetworkTelemetryRequestPaginateTypeDef]
    ) -> PageIterator[GetNetworkTelemetryResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/networkmanager/paginator/GetNetworkTelemetry.html#NetworkManager.Paginator.GetNetworkTelemetry.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_networkmanager/paginators/#getnetworktelemetrypaginator)
        """


if TYPE_CHECKING:
    _GetSitesPaginatorBase = Paginator[GetSitesResponseTypeDef]
else:
    _GetSitesPaginatorBase = Paginator  # type: ignore[assignment]


class GetSitesPaginator(_GetSitesPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/networkmanager/paginator/GetSites.html#NetworkManager.Paginator.GetSites)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_networkmanager/paginators/#getsitespaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[GetSitesRequestPaginateTypeDef]
    ) -> PageIterator[GetSitesResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/networkmanager/paginator/GetSites.html#NetworkManager.Paginator.GetSites.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_networkmanager/paginators/#getsitespaginator)
        """


if TYPE_CHECKING:
    _GetSseConnectRoutesPaginatorBase = Paginator[GetSseConnectRoutesResponseTypeDef]
else:
    _GetSseConnectRoutesPaginatorBase = Paginator  # type: ignore[assignment]


class GetSseConnectRoutesPaginator(_GetSseConnectRoutesPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/networkmanager/paginator/GetSseConnectRoutes.html#NetworkManager.Paginator.GetSseConnectRoutes)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_networkmanager/paginators/#getsseconnectroutespaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[GetSseConnectRoutesRequestPaginateTypeDef]
    ) -> PageIterator[GetSseConnectRoutesResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/networkmanager/paginator/GetSseConnectRoutes.html#NetworkManager.Paginator.GetSseConnectRoutes.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_networkmanager/paginators/#getsseconnectroutespaginator)
        """


if TYPE_CHECKING:
    _GetTransitGatewayConnectPeerAssociationsPaginatorBase = Paginator[
        GetTransitGatewayConnectPeerAssociationsResponseTypeDef
    ]
else:
    _GetTransitGatewayConnectPeerAssociationsPaginatorBase = Paginator  # type: ignore[assignment]


class GetTransitGatewayConnectPeerAssociationsPaginator(
    _GetTransitGatewayConnectPeerAssociationsPaginatorBase
):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/networkmanager/paginator/GetTransitGatewayConnectPeerAssociations.html#NetworkManager.Paginator.GetTransitGatewayConnectPeerAssociations)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_networkmanager/paginators/#gettransitgatewayconnectpeerassociationspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[GetTransitGatewayConnectPeerAssociationsRequestPaginateTypeDef]
    ) -> PageIterator[GetTransitGatewayConnectPeerAssociationsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/networkmanager/paginator/GetTransitGatewayConnectPeerAssociations.html#NetworkManager.Paginator.GetTransitGatewayConnectPeerAssociations.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_networkmanager/paginators/#gettransitgatewayconnectpeerassociationspaginator)
        """


if TYPE_CHECKING:
    _GetTransitGatewayRegistrationsPaginatorBase = Paginator[
        GetTransitGatewayRegistrationsResponseTypeDef
    ]
else:
    _GetTransitGatewayRegistrationsPaginatorBase = Paginator  # type: ignore[assignment]


class GetTransitGatewayRegistrationsPaginator(_GetTransitGatewayRegistrationsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/networkmanager/paginator/GetTransitGatewayRegistrations.html#NetworkManager.Paginator.GetTransitGatewayRegistrations)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_networkmanager/paginators/#gettransitgatewayregistrationspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[GetTransitGatewayRegistrationsRequestPaginateTypeDef]
    ) -> PageIterator[GetTransitGatewayRegistrationsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/networkmanager/paginator/GetTransitGatewayRegistrations.html#NetworkManager.Paginator.GetTransitGatewayRegistrations.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_networkmanager/paginators/#gettransitgatewayregistrationspaginator)
        """


if TYPE_CHECKING:
    _ListAttachmentNatConfigurationsPaginatorBase = Paginator[
        ListAttachmentNatConfigurationsResponseTypeDef
    ]
else:
    _ListAttachmentNatConfigurationsPaginatorBase = Paginator  # type: ignore[assignment]


class ListAttachmentNatConfigurationsPaginator(_ListAttachmentNatConfigurationsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/networkmanager/paginator/ListAttachmentNatConfigurations.html#NetworkManager.Paginator.ListAttachmentNatConfigurations)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_networkmanager/paginators/#listattachmentnatconfigurationspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListAttachmentNatConfigurationsRequestPaginateTypeDef]
    ) -> PageIterator[ListAttachmentNatConfigurationsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/networkmanager/paginator/ListAttachmentNatConfigurations.html#NetworkManager.Paginator.ListAttachmentNatConfigurations.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_networkmanager/paginators/#listattachmentnatconfigurationspaginator)
        """


if TYPE_CHECKING:
    _ListAttachmentRoutingPolicyAssociationsPaginatorBase = Paginator[
        ListAttachmentRoutingPolicyAssociationsResponseTypeDef
    ]
else:
    _ListAttachmentRoutingPolicyAssociationsPaginatorBase = Paginator  # type: ignore[assignment]


class ListAttachmentRoutingPolicyAssociationsPaginator(
    _ListAttachmentRoutingPolicyAssociationsPaginatorBase
):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/networkmanager/paginator/ListAttachmentRoutingPolicyAssociations.html#NetworkManager.Paginator.ListAttachmentRoutingPolicyAssociations)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_networkmanager/paginators/#listattachmentroutingpolicyassociationspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListAttachmentRoutingPolicyAssociationsRequestPaginateTypeDef]
    ) -> PageIterator[ListAttachmentRoutingPolicyAssociationsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/networkmanager/paginator/ListAttachmentRoutingPolicyAssociations.html#NetworkManager.Paginator.ListAttachmentRoutingPolicyAssociations.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_networkmanager/paginators/#listattachmentroutingpolicyassociationspaginator)
        """


if TYPE_CHECKING:
    _ListAttachmentsPaginatorBase = Paginator[ListAttachmentsResponseTypeDef]
else:
    _ListAttachmentsPaginatorBase = Paginator  # type: ignore[assignment]


class ListAttachmentsPaginator(_ListAttachmentsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/networkmanager/paginator/ListAttachments.html#NetworkManager.Paginator.ListAttachments)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_networkmanager/paginators/#listattachmentspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListAttachmentsRequestPaginateTypeDef]
    ) -> PageIterator[ListAttachmentsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/networkmanager/paginator/ListAttachments.html#NetworkManager.Paginator.ListAttachments.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_networkmanager/paginators/#listattachmentspaginator)
        """


if TYPE_CHECKING:
    _ListConnectPeersPaginatorBase = Paginator[ListConnectPeersResponseTypeDef]
else:
    _ListConnectPeersPaginatorBase = Paginator  # type: ignore[assignment]


class ListConnectPeersPaginator(_ListConnectPeersPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/networkmanager/paginator/ListConnectPeers.html#NetworkManager.Paginator.ListConnectPeers)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_networkmanager/paginators/#listconnectpeerspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListConnectPeersRequestPaginateTypeDef]
    ) -> PageIterator[ListConnectPeersResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/networkmanager/paginator/ListConnectPeers.html#NetworkManager.Paginator.ListConnectPeers.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_networkmanager/paginators/#listconnectpeerspaginator)
        """


if TYPE_CHECKING:
    _ListContextChangesPaginatorBase = Paginator[ListContextChangesResponseTypeDef]
else:
    _ListContextChangesPaginatorBase = Paginator  # type: ignore[assignment]


class ListContextChangesPaginator(_ListContextChangesPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/networkmanager/paginator/ListContextChanges.html#NetworkManager.Paginator.ListContextChanges)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_networkmanager/paginators/#listcontextchangespaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListContextChangesRequestPaginateTypeDef]
    ) -> PageIterator[ListContextChangesResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/networkmanager/paginator/ListContextChanges.html#NetworkManager.Paginator.ListContextChanges.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_networkmanager/paginators/#listcontextchangespaginator)
        """


if TYPE_CHECKING:
    _ListContextStoreAssociationsPaginatorBase = Paginator[
        ListContextStoreAssociationsResponseTypeDef
    ]
else:
    _ListContextStoreAssociationsPaginatorBase = Paginator  # type: ignore[assignment]


class ListContextStoreAssociationsPaginator(_ListContextStoreAssociationsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/networkmanager/paginator/ListContextStoreAssociations.html#NetworkManager.Paginator.ListContextStoreAssociations)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_networkmanager/paginators/#listcontextstoreassociationspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListContextStoreAssociationsRequestPaginateTypeDef]
    ) -> PageIterator[ListContextStoreAssociationsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/networkmanager/paginator/ListContextStoreAssociations.html#NetworkManager.Paginator.ListContextStoreAssociations.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_networkmanager/paginators/#listcontextstoreassociationspaginator)
        """


if TYPE_CHECKING:
    _ListContextStoresPaginatorBase = Paginator[ListContextStoresResponseTypeDef]
else:
    _ListContextStoresPaginatorBase = Paginator  # type: ignore[assignment]


class ListContextStoresPaginator(_ListContextStoresPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/networkmanager/paginator/ListContextStores.html#NetworkManager.Paginator.ListContextStores)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_networkmanager/paginators/#listcontextstorespaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListContextStoresRequestPaginateTypeDef]
    ) -> PageIterator[ListContextStoresResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/networkmanager/paginator/ListContextStores.html#NetworkManager.Paginator.ListContextStores.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_networkmanager/paginators/#listcontextstorespaginator)
        """


if TYPE_CHECKING:
    _ListContextsPaginatorBase = Paginator[ListContextsResponseTypeDef]
else:
    _ListContextsPaginatorBase = Paginator  # type: ignore[assignment]


class ListContextsPaginator(_ListContextsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/networkmanager/paginator/ListContexts.html#NetworkManager.Paginator.ListContexts)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_networkmanager/paginators/#listcontextspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListContextsRequestPaginateTypeDef]
    ) -> PageIterator[ListContextsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/networkmanager/paginator/ListContexts.html#NetworkManager.Paginator.ListContexts.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_networkmanager/paginators/#listcontextspaginator)
        """


if TYPE_CHECKING:
    _ListCoreNetworkDryRunRoutesPaginatorBase = Paginator[
        ListCoreNetworkDryRunRoutesResponseTypeDef
    ]
else:
    _ListCoreNetworkDryRunRoutesPaginatorBase = Paginator  # type: ignore[assignment]


class ListCoreNetworkDryRunRoutesPaginator(_ListCoreNetworkDryRunRoutesPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/networkmanager/paginator/ListCoreNetworkDryRunRoutes.html#NetworkManager.Paginator.ListCoreNetworkDryRunRoutes)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_networkmanager/paginators/#listcorenetworkdryrunroutespaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListCoreNetworkDryRunRoutesRequestPaginateTypeDef]
    ) -> PageIterator[ListCoreNetworkDryRunRoutesResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/networkmanager/paginator/ListCoreNetworkDryRunRoutes.html#NetworkManager.Paginator.ListCoreNetworkDryRunRoutes.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_networkmanager/paginators/#listcorenetworkdryrunroutespaginator)
        """


if TYPE_CHECKING:
    _ListCoreNetworkPolicyVersionsPaginatorBase = Paginator[
        ListCoreNetworkPolicyVersionsResponseTypeDef
    ]
else:
    _ListCoreNetworkPolicyVersionsPaginatorBase = Paginator  # type: ignore[assignment]


class ListCoreNetworkPolicyVersionsPaginator(_ListCoreNetworkPolicyVersionsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/networkmanager/paginator/ListCoreNetworkPolicyVersions.html#NetworkManager.Paginator.ListCoreNetworkPolicyVersions)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_networkmanager/paginators/#listcorenetworkpolicyversionspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListCoreNetworkPolicyVersionsRequestPaginateTypeDef]
    ) -> PageIterator[ListCoreNetworkPolicyVersionsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/networkmanager/paginator/ListCoreNetworkPolicyVersions.html#NetworkManager.Paginator.ListCoreNetworkPolicyVersions.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_networkmanager/paginators/#listcorenetworkpolicyversionspaginator)
        """


if TYPE_CHECKING:
    _ListCoreNetworkPrefixListAssociationsPaginatorBase = Paginator[
        ListCoreNetworkPrefixListAssociationsResponseTypeDef
    ]
else:
    _ListCoreNetworkPrefixListAssociationsPaginatorBase = Paginator  # type: ignore[assignment]


class ListCoreNetworkPrefixListAssociationsPaginator(
    _ListCoreNetworkPrefixListAssociationsPaginatorBase
):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/networkmanager/paginator/ListCoreNetworkPrefixListAssociations.html#NetworkManager.Paginator.ListCoreNetworkPrefixListAssociations)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_networkmanager/paginators/#listcorenetworkprefixlistassociationspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListCoreNetworkPrefixListAssociationsRequestPaginateTypeDef]
    ) -> PageIterator[ListCoreNetworkPrefixListAssociationsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/networkmanager/paginator/ListCoreNetworkPrefixListAssociations.html#NetworkManager.Paginator.ListCoreNetworkPrefixListAssociations.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_networkmanager/paginators/#listcorenetworkprefixlistassociationspaginator)
        """


if TYPE_CHECKING:
    _ListCoreNetworkRoutingInformationPaginatorBase = Paginator[
        ListCoreNetworkRoutingInformationResponseTypeDef
    ]
else:
    _ListCoreNetworkRoutingInformationPaginatorBase = Paginator  # type: ignore[assignment]


class ListCoreNetworkRoutingInformationPaginator(_ListCoreNetworkRoutingInformationPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/networkmanager/paginator/ListCoreNetworkRoutingInformation.html#NetworkManager.Paginator.ListCoreNetworkRoutingInformation)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_networkmanager/paginators/#listcorenetworkroutinginformationpaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListCoreNetworkRoutingInformationRequestPaginateTypeDef]
    ) -> PageIterator[ListCoreNetworkRoutingInformationResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/networkmanager/paginator/ListCoreNetworkRoutingInformation.html#NetworkManager.Paginator.ListCoreNetworkRoutingInformation.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_networkmanager/paginators/#listcorenetworkroutinginformationpaginator)
        """


if TYPE_CHECKING:
    _ListCoreNetworksPaginatorBase = Paginator[ListCoreNetworksResponseTypeDef]
else:
    _ListCoreNetworksPaginatorBase = Paginator  # type: ignore[assignment]


class ListCoreNetworksPaginator(_ListCoreNetworksPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/networkmanager/paginator/ListCoreNetworks.html#NetworkManager.Paginator.ListCoreNetworks)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_networkmanager/paginators/#listcorenetworkspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListCoreNetworksRequestPaginateTypeDef]
    ) -> PageIterator[ListCoreNetworksResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/networkmanager/paginator/ListCoreNetworks.html#NetworkManager.Paginator.ListCoreNetworks.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_networkmanager/paginators/#listcorenetworkspaginator)
        """


if TYPE_CHECKING:
    _ListNetworkScopePrincipalsPaginatorBase = Paginator[ListNetworkScopePrincipalsResponseTypeDef]
else:
    _ListNetworkScopePrincipalsPaginatorBase = Paginator  # type: ignore[assignment]


class ListNetworkScopePrincipalsPaginator(_ListNetworkScopePrincipalsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/networkmanager/paginator/ListNetworkScopePrincipals.html#NetworkManager.Paginator.ListNetworkScopePrincipals)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_networkmanager/paginators/#listnetworkscopeprincipalspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListNetworkScopePrincipalsRequestPaginateTypeDef]
    ) -> PageIterator[ListNetworkScopePrincipalsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/networkmanager/paginator/ListNetworkScopePrincipals.html#NetworkManager.Paginator.ListNetworkScopePrincipals.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_networkmanager/paginators/#listnetworkscopeprincipalspaginator)
        """


if TYPE_CHECKING:
    _ListNetworkScopesPaginatorBase = Paginator[ListNetworkScopesResponseTypeDef]
else:
    _ListNetworkScopesPaginatorBase = Paginator  # type: ignore[assignment]


class ListNetworkScopesPaginator(_ListNetworkScopesPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/networkmanager/paginator/ListNetworkScopes.html#NetworkManager.Paginator.ListNetworkScopes)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_networkmanager/paginators/#listnetworkscopespaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListNetworkScopesRequestPaginateTypeDef]
    ) -> PageIterator[ListNetworkScopesResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/networkmanager/paginator/ListNetworkScopes.html#NetworkManager.Paginator.ListNetworkScopes.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_networkmanager/paginators/#listnetworkscopespaginator)
        """


if TYPE_CHECKING:
    _ListPeeringsPaginatorBase = Paginator[ListPeeringsResponseTypeDef]
else:
    _ListPeeringsPaginatorBase = Paginator  # type: ignore[assignment]


class ListPeeringsPaginator(_ListPeeringsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/networkmanager/paginator/ListPeerings.html#NetworkManager.Paginator.ListPeerings)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_networkmanager/paginators/#listpeeringspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListPeeringsRequestPaginateTypeDef]
    ) -> PageIterator[ListPeeringsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/networkmanager/paginator/ListPeerings.html#NetworkManager.Paginator.ListPeerings.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_networkmanager/paginators/#listpeeringspaginator)
        """


if TYPE_CHECKING:
    _ListSSERegionsPaginatorBase = Paginator[ListSSERegionsResponseTypeDef]
else:
    _ListSSERegionsPaginatorBase = Paginator  # type: ignore[assignment]


class ListSSERegionsPaginator(_ListSSERegionsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/networkmanager/paginator/ListSSERegions.html#NetworkManager.Paginator.ListSSERegions)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_networkmanager/paginators/#listsseregionspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListSSERegionsRequestPaginateTypeDef]
    ) -> PageIterator[ListSSERegionsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/networkmanager/paginator/ListSSERegions.html#NetworkManager.Paginator.ListSSERegions.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_networkmanager/paginators/#listsseregionspaginator)
        """


if TYPE_CHECKING:
    _ListSseConnectTransitGatewayAttachmentsPaginatorBase = Paginator[
        ListSseConnectTransitGatewayAttachmentsResponseTypeDef
    ]
else:
    _ListSseConnectTransitGatewayAttachmentsPaginatorBase = Paginator  # type: ignore[assignment]


class ListSseConnectTransitGatewayAttachmentsPaginator(
    _ListSseConnectTransitGatewayAttachmentsPaginatorBase
):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/networkmanager/paginator/ListSseConnectTransitGatewayAttachments.html#NetworkManager.Paginator.ListSseConnectTransitGatewayAttachments)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_networkmanager/paginators/#listsseconnecttransitgatewayattachmentspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListSseConnectTransitGatewayAttachmentsRequestPaginateTypeDef]
    ) -> PageIterator[ListSseConnectTransitGatewayAttachmentsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/networkmanager/paginator/ListSseConnectTransitGatewayAttachments.html#NetworkManager.Paginator.ListSseConnectTransitGatewayAttachments.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_networkmanager/paginators/#listsseconnecttransitgatewayattachmentspaginator)
        """


if TYPE_CHECKING:
    _ListSseConnectsPaginatorBase = Paginator[ListSseConnectsResponseTypeDef]
else:
    _ListSseConnectsPaginatorBase = Paginator  # type: ignore[assignment]


class ListSseConnectsPaginator(_ListSseConnectsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/networkmanager/paginator/ListSseConnects.html#NetworkManager.Paginator.ListSseConnects)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_networkmanager/paginators/#listsseconnectspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListSseConnectsRequestPaginateTypeDef]
    ) -> PageIterator[ListSseConnectsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/networkmanager/paginator/ListSseConnects.html#NetworkManager.Paginator.ListSseConnects.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_networkmanager/paginators/#listsseconnectspaginator)
        """
