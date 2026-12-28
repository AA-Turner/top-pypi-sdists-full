"""
Type annotations for networkmanager service type definitions.

[Documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_networkmanager/type_defs/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from types_aiobotocore_networkmanager.type_defs import AWSLocationTypeDef

    data: AWSLocationTypeDef = ...
    ```
"""

from __future__ import annotations

import sys
from collections.abc import Mapping, Sequence
from datetime import datetime

from .literals import (
    AttachmentErrorCodeType,
    AttachmentStateType,
    AttachmentTypeType,
    ChangeActionType,
    ChangeSetStateType,
    ChangeStatusType,
    ChangeTypeType,
    ConnectionStateType,
    ConnectionStatusType,
    ConnectionTypeType,
    ConnectPeerAssociationStateType,
    ConnectPeerErrorCodeType,
    ConnectPeerStateType,
    ContextChangeTypeType,
    ContextStoreAssociationStateType,
    ContextStoreStateType,
    CoreNetworkPolicyAliasType,
    CoreNetworkStateType,
    CustomerGatewayAssociationStateType,
    DeviceStateType,
    DryRunChangeStateType,
    DryRunStateType,
    GlobalNetworkStateType,
    LinkAssociationStateType,
    LinkStateType,
    MultipathResilienceModeType,
    NatGatewaySupportStateType,
    NatGatewaySupportValueType,
    NatRuleStateType,
    NetworkScopeAccessModeType,
    NetworkScopePrincipalStateReasonCodeType,
    NetworkScopePrincipalStateType,
    NetworkScopeStateReasonCodeType,
    NetworkScopeStateType,
    PeeringErrorCodeType,
    PeeringStateType,
    RouteAnalysisCompletionReasonCodeType,
    RouteAnalysisCompletionResultCodeType,
    RouteAnalysisStatusType,
    RouteStateType,
    RouteTableTypeType,
    RouteTypeType,
    RoutingPolicyDirectionType,
    SegmentActionServiceInsertionType,
    SendViaModeType,
    SiteStateType,
    SseConnectPartnerLinkStatusType,
    SseConnectPeerHealthStatusType,
    SseConnectRouteSourceType,
    SseConnectStateType,
    SseConnectTransitGatewayAttachmentStateType,
    SseLicenseModelType,
    SseRouteTypeType,
    TransitGatewayConnectPeerAssociationStateType,
    TransitGatewayRegistrationStateType,
    TunnelProtocolType,
)

if sys.version_info >= (3, 12):
    from typing import Literal, NotRequired, TypedDict
else:
    from typing_extensions import Literal, NotRequired, TypedDict


__all__ = (
    "AWSLocationTypeDef",
    "AcceptAttachmentRequestTypeDef",
    "AcceptAttachmentResponseTypeDef",
    "AccountStatusTypeDef",
    "AssociateConnectPeerRequestTypeDef",
    "AssociateConnectPeerResponseTypeDef",
    "AssociateContextStoreRequestTypeDef",
    "AssociateContextStoreResponseTypeDef",
    "AssociateCustomerGatewayRequestTypeDef",
    "AssociateCustomerGatewayResponseTypeDef",
    "AssociateLinkRequestTypeDef",
    "AssociateLinkResponseTypeDef",
    "AssociateNetworkScopePrincipalRequestTypeDef",
    "AssociateNetworkScopePrincipalResponseTypeDef",
    "AssociateTransitGatewayConnectPeerRequestTypeDef",
    "AssociateTransitGatewayConnectPeerResponseTypeDef",
    "AttachmentErrorTypeDef",
    "AttachmentNatConfigurationTypeDef",
    "AttachmentRoutingPolicyAssociationSummaryTypeDef",
    "AttachmentTypeDef",
    "BandwidthTypeDef",
    "BgpOptionsTypeDef",
    "ConnectAttachmentOptionsTypeDef",
    "ConnectAttachmentTypeDef",
    "ConnectPeerAssociationTypeDef",
    "ConnectPeerBgpConfigurationTypeDef",
    "ConnectPeerConfigurationTypeDef",
    "ConnectPeerErrorTypeDef",
    "ConnectPeerSummaryTypeDef",
    "ConnectPeerTypeDef",
    "ConnectionHealthTypeDef",
    "ConnectionTypeDef",
    "ContextChangeTypeDef",
    "ContextEntryTypeDef",
    "ContextStoreAssociationTypeDef",
    "ContextStoreTypeDef",
    "CoreNetworkChangeEventTypeDef",
    "CoreNetworkChangeEventValuesTypeDef",
    "CoreNetworkChangeTypeDef",
    "CoreNetworkChangeValuesTypeDef",
    "CoreNetworkEdgeTypeDef",
    "CoreNetworkNetworkFunctionGroupIdentifierTypeDef",
    "CoreNetworkNetworkFunctionGroupTypeDef",
    "CoreNetworkPolicyErrorTypeDef",
    "CoreNetworkPolicyTypeDef",
    "CoreNetworkPolicyVersionTypeDef",
    "CoreNetworkRoutingInformationTypeDef",
    "CoreNetworkSegmentEdgeIdentifierTypeDef",
    "CoreNetworkSegmentTypeDef",
    "CoreNetworkSummaryTypeDef",
    "CoreNetworkTypeDef",
    "CreateConnectAttachmentRequestTypeDef",
    "CreateConnectAttachmentResponseTypeDef",
    "CreateConnectPeerRequestTypeDef",
    "CreateConnectPeerResponseTypeDef",
    "CreateConnectionRequestTypeDef",
    "CreateConnectionResponseTypeDef",
    "CreateContextStoreRequestTypeDef",
    "CreateContextStoreResponseTypeDef",
    "CreateCoreNetworkPrefixListAssociationRequestTypeDef",
    "CreateCoreNetworkPrefixListAssociationResponseTypeDef",
    "CreateCoreNetworkRequestTypeDef",
    "CreateCoreNetworkResponseTypeDef",
    "CreateDeviceRequestTypeDef",
    "CreateDeviceResponseTypeDef",
    "CreateDirectConnectGatewayAttachmentRequestTypeDef",
    "CreateDirectConnectGatewayAttachmentResponseTypeDef",
    "CreateGlobalNetworkRequestTypeDef",
    "CreateGlobalNetworkResponseTypeDef",
    "CreateLinkRequestTypeDef",
    "CreateLinkResponseTypeDef",
    "CreateNetworkScopeRequestTypeDef",
    "CreateNetworkScopeResponseTypeDef",
    "CreateSiteRequestTypeDef",
    "CreateSiteResponseTypeDef",
    "CreateSiteToSiteVpnAttachmentRequestTypeDef",
    "CreateSiteToSiteVpnAttachmentResponseTypeDef",
    "CreateSseConnectAttachmentRequestTypeDef",
    "CreateSseConnectAttachmentResponseTypeDef",
    "CreateSseConnectRequestTypeDef",
    "CreateSseConnectResponseTypeDef",
    "CreateSseConnectTransitGatewayAttachmentRequestTypeDef",
    "CreateSseConnectTransitGatewayAttachmentResponseTypeDef",
    "CreateTransitGatewayPeeringRequestTypeDef",
    "CreateTransitGatewayPeeringResponseTypeDef",
    "CreateTransitGatewayRouteTableAttachmentRequestTypeDef",
    "CreateTransitGatewayRouteTableAttachmentResponseTypeDef",
    "CreateVpcAttachmentRequestTypeDef",
    "CreateVpcAttachmentResponseTypeDef",
    "CustomerGatewayAssociationTypeDef",
    "DeleteAttachmentRequestTypeDef",
    "DeleteAttachmentResponseTypeDef",
    "DeleteConnectPeerRequestTypeDef",
    "DeleteConnectPeerResponseTypeDef",
    "DeleteConnectionRequestTypeDef",
    "DeleteConnectionResponseTypeDef",
    "DeleteContextStoreRequestTypeDef",
    "DeleteContextStoreResponseTypeDef",
    "DeleteCoreNetworkPolicyVersionRequestTypeDef",
    "DeleteCoreNetworkPolicyVersionResponseTypeDef",
    "DeleteCoreNetworkPrefixListAssociationRequestTypeDef",
    "DeleteCoreNetworkPrefixListAssociationResponseTypeDef",
    "DeleteCoreNetworkRequestTypeDef",
    "DeleteCoreNetworkResponseTypeDef",
    "DeleteDeviceRequestTypeDef",
    "DeleteDeviceResponseTypeDef",
    "DeleteGlobalNetworkRequestTypeDef",
    "DeleteGlobalNetworkResponseTypeDef",
    "DeleteLinkRequestTypeDef",
    "DeleteLinkResponseTypeDef",
    "DeleteNetworkScopeRequestTypeDef",
    "DeleteNetworkScopeResponseTypeDef",
    "DeletePeeringRequestTypeDef",
    "DeletePeeringResponseTypeDef",
    "DeleteResourcePolicyRequestTypeDef",
    "DeleteSiteRequestTypeDef",
    "DeleteSiteResponseTypeDef",
    "DeleteSseConnectRequestTypeDef",
    "DeleteSseConnectResponseTypeDef",
    "DeleteSseConnectTransitGatewayAttachmentRequestTypeDef",
    "DeleteSseConnectTransitGatewayAttachmentResponseTypeDef",
    "DeregisterTransitGatewayRequestTypeDef",
    "DeregisterTransitGatewayResponseTypeDef",
    "DescribeGlobalNetworksRequestPaginateTypeDef",
    "DescribeGlobalNetworksRequestTypeDef",
    "DescribeGlobalNetworksResponseTypeDef",
    "DeviceTypeDef",
    "DirectConnectGatewayAttachmentTypeDef",
    "DisassociateConnectPeerRequestTypeDef",
    "DisassociateConnectPeerResponseTypeDef",
    "DisassociateContextStoreRequestTypeDef",
    "DisassociateContextStoreResponseTypeDef",
    "DisassociateCustomerGatewayRequestTypeDef",
    "DisassociateCustomerGatewayResponseTypeDef",
    "DisassociateLinkRequestTypeDef",
    "DisassociateLinkResponseTypeDef",
    "DisassociateNetworkScopePrincipalRequestTypeDef",
    "DisassociateNetworkScopePrincipalResponseTypeDef",
    "DisassociateTransitGatewayConnectPeerRequestTypeDef",
    "DisassociateTransitGatewayConnectPeerResponseTypeDef",
    "EdgeOverrideTypeDef",
    "ExecuteCoreNetworkChangeSetRequestTypeDef",
    "GetConnectAttachmentRequestTypeDef",
    "GetConnectAttachmentResponseTypeDef",
    "GetConnectPeerAssociationsRequestPaginateTypeDef",
    "GetConnectPeerAssociationsRequestTypeDef",
    "GetConnectPeerAssociationsResponseTypeDef",
    "GetConnectPeerRequestTypeDef",
    "GetConnectPeerResponseTypeDef",
    "GetConnectionsRequestPaginateTypeDef",
    "GetConnectionsRequestTypeDef",
    "GetConnectionsResponseTypeDef",
    "GetContextStoreAssociationRequestTypeDef",
    "GetContextStoreAssociationResponseTypeDef",
    "GetContextStoreRequestTypeDef",
    "GetContextStoreResponseTypeDef",
    "GetContextVersionRequestTypeDef",
    "GetContextVersionResponseTypeDef",
    "GetCoreNetworkChangeEventsRequestPaginateTypeDef",
    "GetCoreNetworkChangeEventsRequestTypeDef",
    "GetCoreNetworkChangeEventsResponseTypeDef",
    "GetCoreNetworkChangeSetRequestPaginateTypeDef",
    "GetCoreNetworkChangeSetRequestTypeDef",
    "GetCoreNetworkChangeSetResponseTypeDef",
    "GetCoreNetworkPolicyRequestTypeDef",
    "GetCoreNetworkPolicyResponseTypeDef",
    "GetCoreNetworkRequestTypeDef",
    "GetCoreNetworkResponseTypeDef",
    "GetCustomerGatewayAssociationsRequestPaginateTypeDef",
    "GetCustomerGatewayAssociationsRequestTypeDef",
    "GetCustomerGatewayAssociationsResponseTypeDef",
    "GetDevicesRequestPaginateTypeDef",
    "GetDevicesRequestTypeDef",
    "GetDevicesResponseTypeDef",
    "GetDirectConnectGatewayAttachmentRequestTypeDef",
    "GetDirectConnectGatewayAttachmentResponseTypeDef",
    "GetLinkAssociationsRequestPaginateTypeDef",
    "GetLinkAssociationsRequestTypeDef",
    "GetLinkAssociationsResponseTypeDef",
    "GetLinksRequestPaginateTypeDef",
    "GetLinksRequestTypeDef",
    "GetLinksResponseTypeDef",
    "GetNetworkResourceCountsRequestPaginateTypeDef",
    "GetNetworkResourceCountsRequestTypeDef",
    "GetNetworkResourceCountsResponseTypeDef",
    "GetNetworkResourceRelationshipsRequestPaginateTypeDef",
    "GetNetworkResourceRelationshipsRequestTypeDef",
    "GetNetworkResourceRelationshipsResponseTypeDef",
    "GetNetworkResourcesRequestPaginateTypeDef",
    "GetNetworkResourcesRequestTypeDef",
    "GetNetworkResourcesResponseTypeDef",
    "GetNetworkRoutesRequestPaginateTypeDef",
    "GetNetworkRoutesRequestTypeDef",
    "GetNetworkRoutesResponseTypeDef",
    "GetNetworkScopeRequestTypeDef",
    "GetNetworkScopeResponseTypeDef",
    "GetNetworkTelemetryRequestPaginateTypeDef",
    "GetNetworkTelemetryRequestTypeDef",
    "GetNetworkTelemetryResponseTypeDef",
    "GetResourcePolicyRequestTypeDef",
    "GetResourcePolicyResponseTypeDef",
    "GetRouteAnalysisRequestTypeDef",
    "GetRouteAnalysisResponseTypeDef",
    "GetSiteToSiteVpnAttachmentRequestTypeDef",
    "GetSiteToSiteVpnAttachmentResponseTypeDef",
    "GetSitesRequestPaginateTypeDef",
    "GetSitesRequestTypeDef",
    "GetSitesResponseTypeDef",
    "GetSseConnectAttachmentRequestTypeDef",
    "GetSseConnectAttachmentResponseTypeDef",
    "GetSseConnectRequestTypeDef",
    "GetSseConnectResponseTypeDef",
    "GetSseConnectRoutesRequestPaginateTypeDef",
    "GetSseConnectRoutesRequestTypeDef",
    "GetSseConnectRoutesResponseTypeDef",
    "GetSseConnectTransitGatewayAttachmentRequestTypeDef",
    "GetSseConnectTransitGatewayAttachmentResponseTypeDef",
    "GetTransitGatewayConnectPeerAssociationsRequestPaginateTypeDef",
    "GetTransitGatewayConnectPeerAssociationsRequestTypeDef",
    "GetTransitGatewayConnectPeerAssociationsResponseTypeDef",
    "GetTransitGatewayPeeringRequestTypeDef",
    "GetTransitGatewayPeeringResponseTypeDef",
    "GetTransitGatewayRegistrationsRequestPaginateTypeDef",
    "GetTransitGatewayRegistrationsRequestTypeDef",
    "GetTransitGatewayRegistrationsResponseTypeDef",
    "GetTransitGatewayRouteTableAttachmentRequestTypeDef",
    "GetTransitGatewayRouteTableAttachmentResponseTypeDef",
    "GetVpcAttachmentRequestTypeDef",
    "GetVpcAttachmentResponseTypeDef",
    "GlobalNetworkTypeDef",
    "LinkAssociationTypeDef",
    "LinkTypeDef",
    "ListAttachmentNatConfigurationsRequestPaginateTypeDef",
    "ListAttachmentNatConfigurationsRequestTypeDef",
    "ListAttachmentNatConfigurationsResponseTypeDef",
    "ListAttachmentRoutingPolicyAssociationsRequestPaginateTypeDef",
    "ListAttachmentRoutingPolicyAssociationsRequestTypeDef",
    "ListAttachmentRoutingPolicyAssociationsResponseTypeDef",
    "ListAttachmentsRequestPaginateTypeDef",
    "ListAttachmentsRequestTypeDef",
    "ListAttachmentsResponseTypeDef",
    "ListConnectPeersRequestPaginateTypeDef",
    "ListConnectPeersRequestTypeDef",
    "ListConnectPeersResponseTypeDef",
    "ListContextChangesRequestPaginateTypeDef",
    "ListContextChangesRequestTypeDef",
    "ListContextChangesResponseTypeDef",
    "ListContextStoreAssociationsRequestPaginateTypeDef",
    "ListContextStoreAssociationsRequestTypeDef",
    "ListContextStoreAssociationsResponseTypeDef",
    "ListContextStoresRequestPaginateTypeDef",
    "ListContextStoresRequestTypeDef",
    "ListContextStoresResponseTypeDef",
    "ListContextsRequestPaginateTypeDef",
    "ListContextsRequestTypeDef",
    "ListContextsResponseTypeDef",
    "ListCoreNetworkDryRunRoutesRequestPaginateTypeDef",
    "ListCoreNetworkDryRunRoutesRequestTypeDef",
    "ListCoreNetworkDryRunRoutesResponseTypeDef",
    "ListCoreNetworkPolicyVersionsRequestPaginateTypeDef",
    "ListCoreNetworkPolicyVersionsRequestTypeDef",
    "ListCoreNetworkPolicyVersionsResponseTypeDef",
    "ListCoreNetworkPrefixListAssociationsRequestPaginateTypeDef",
    "ListCoreNetworkPrefixListAssociationsRequestTypeDef",
    "ListCoreNetworkPrefixListAssociationsResponseTypeDef",
    "ListCoreNetworkRoutingInformationRequestPaginateTypeDef",
    "ListCoreNetworkRoutingInformationRequestTypeDef",
    "ListCoreNetworkRoutingInformationResponseTypeDef",
    "ListCoreNetworksRequestPaginateTypeDef",
    "ListCoreNetworksRequestTypeDef",
    "ListCoreNetworksResponseTypeDef",
    "ListNetworkScopePrincipalsRequestPaginateTypeDef",
    "ListNetworkScopePrincipalsRequestTypeDef",
    "ListNetworkScopePrincipalsResponseTypeDef",
    "ListNetworkScopesRequestPaginateTypeDef",
    "ListNetworkScopesRequestTypeDef",
    "ListNetworkScopesResponseTypeDef",
    "ListOrganizationServiceAccessStatusRequestTypeDef",
    "ListOrganizationServiceAccessStatusResponseTypeDef",
    "ListPeeringsRequestPaginateTypeDef",
    "ListPeeringsRequestTypeDef",
    "ListPeeringsResponseTypeDef",
    "ListSSERegionsRequestPaginateTypeDef",
    "ListSSERegionsRequestTypeDef",
    "ListSSERegionsResponseTypeDef",
    "ListSseConnectTransitGatewayAttachmentsRequestPaginateTypeDef",
    "ListSseConnectTransitGatewayAttachmentsRequestTypeDef",
    "ListSseConnectTransitGatewayAttachmentsResponseTypeDef",
    "ListSseConnectsRequestPaginateTypeDef",
    "ListSseConnectsRequestTypeDef",
    "ListSseConnectsResponseTypeDef",
    "ListTagsForResourceRequestTypeDef",
    "ListTagsForResourceResponseTypeDef",
    "LocationTypeDef",
    "MultipathResilienceChangeValuesTypeDef",
    "NatRuleRequestTypeDef",
    "NatRuleTypeDef",
    "NetworkFunctionGroupTypeDef",
    "NetworkResourceCountTypeDef",
    "NetworkResourceSummaryTypeDef",
    "NetworkResourceTypeDef",
    "NetworkRouteDestinationTypeDef",
    "NetworkRouteTypeDef",
    "NetworkScopePrincipalStateReasonTypeDef",
    "NetworkScopePrincipalTypeDef",
    "NetworkScopeStateReasonTypeDef",
    "NetworkScopeSummaryTypeDef",
    "NetworkScopeTypeDef",
    "NetworkTelemetryTypeDef",
    "OrganizationStatusTypeDef",
    "PaginatorConfigTypeDef",
    "PathComponentTypeDef",
    "PeeringErrorTypeDef",
    "PeeringTypeDef",
    "PermissionsErrorContextTypeDef",
    "PrefixListAssociationTypeDef",
    "ProposedNetworkFunctionGroupChangeTypeDef",
    "ProposedSegmentChangeTypeDef",
    "PutAttachmentRoutingPolicyLabelRequestTypeDef",
    "PutAttachmentRoutingPolicyLabelResponseTypeDef",
    "PutCoreNetworkPolicyRequestTypeDef",
    "PutCoreNetworkPolicyResponseTypeDef",
    "PutResourcePolicyRequestTypeDef",
    "RegisterTransitGatewayRequestTypeDef",
    "RegisterTransitGatewayResponseTypeDef",
    "RejectAttachmentRequestTypeDef",
    "RejectAttachmentResponseTypeDef",
    "RelationshipTypeDef",
    "RemoveAttachmentRoutingPolicyLabelRequestTypeDef",
    "RemoveAttachmentRoutingPolicyLabelResponseTypeDef",
    "ResponseMetadataTypeDef",
    "RestoreCoreNetworkPolicyVersionRequestTypeDef",
    "RestoreCoreNetworkPolicyVersionResponseTypeDef",
    "RouteAnalysisCompletionTypeDef",
    "RouteAnalysisEndpointOptionsSpecificationTypeDef",
    "RouteAnalysisEndpointOptionsTypeDef",
    "RouteAnalysisPathTypeDef",
    "RouteAnalysisTypeDef",
    "RouteTableIdentifierTypeDef",
    "RoutingInformationNextHopTypeDef",
    "RoutingPolicyAssociationDetailTypeDef",
    "ServiceInsertionActionTypeDef",
    "ServiceInsertionSegmentsTypeDef",
    "SiteToSiteVpnAttachmentTypeDef",
    "SiteTypeDef",
    "SseConnectAttachmentRegionTypeDef",
    "SseConnectAttachmentTypeDef",
    "SseConnectRouteDestinationTypeDef",
    "SseConnectRouteTypeDef",
    "SseConnectSseRegionTypeDef",
    "SseConnectTransitGatewayAttachmentStateReasonTypeDef",
    "SseConnectTransitGatewayAttachmentTypeDef",
    "SseConnectTypeDef",
    "SseRouteCoreNetworkDestinationTypeDef",
    "SseRouteSseDestinationTypeDef",
    "SseRouteTransitGatewayDestinationTypeDef",
    "StartCoreNetworkPolicyDryRunRequestTypeDef",
    "StartCoreNetworkPolicyDryRunResponseTypeDef",
    "StartOrganizationServiceAccessUpdateRequestTypeDef",
    "StartOrganizationServiceAccessUpdateResponseTypeDef",
    "StartRouteAnalysisRequestTypeDef",
    "StartRouteAnalysisResponseTypeDef",
    "TagResourceRequestTypeDef",
    "TagTypeDef",
    "TransitGatewayConnectPeerAssociationTypeDef",
    "TransitGatewayPeeringTypeDef",
    "TransitGatewayRegistrationStateReasonTypeDef",
    "TransitGatewayRegistrationTypeDef",
    "TransitGatewayRouteTableAttachmentTypeDef",
    "UntagResourceRequestTypeDef",
    "UpdateAttachmentNatConfigurationRequestTypeDef",
    "UpdateAttachmentNatConfigurationResponseTypeDef",
    "UpdateConnectionRequestTypeDef",
    "UpdateConnectionResponseTypeDef",
    "UpdateContextStoreRequestTypeDef",
    "UpdateContextStoreResponseTypeDef",
    "UpdateCoreNetworkRequestTypeDef",
    "UpdateCoreNetworkResponseTypeDef",
    "UpdateDeviceRequestTypeDef",
    "UpdateDeviceResponseTypeDef",
    "UpdateDirectConnectGatewayAttachmentRequestTypeDef",
    "UpdateDirectConnectGatewayAttachmentResponseTypeDef",
    "UpdateGlobalNetworkRequestTypeDef",
    "UpdateGlobalNetworkResponseTypeDef",
    "UpdateLinkRequestTypeDef",
    "UpdateLinkResponseTypeDef",
    "UpdateNetworkResourceMetadataRequestTypeDef",
    "UpdateNetworkResourceMetadataResponseTypeDef",
    "UpdateNetworkScopeRequestTypeDef",
    "UpdateNetworkScopeResponseTypeDef",
    "UpdateSiteRequestTypeDef",
    "UpdateSiteResponseTypeDef",
    "UpdateSseConnectRequestTypeDef",
    "UpdateSseConnectResponseTypeDef",
    "UpdateVpcAttachmentRequestTypeDef",
    "UpdateVpcAttachmentResponseTypeDef",
    "ViaTypeDef",
    "VpcAttachmentTypeDef",
    "VpcOptionsTypeDef",
    "WhenSentToTypeDef",
)


class AWSLocationTypeDef(TypedDict):
    Zone: NotRequired[str]
    SubnetArn: NotRequired[str]


class AcceptAttachmentRequestTypeDef(TypedDict):
    AttachmentId: str


class ResponseMetadataTypeDef(TypedDict):
    RequestId: str
    HTTPStatusCode: int
    HTTPHeaders: dict[str, str]
    RetryAttempts: int
    HostId: NotRequired[str]


class AccountStatusTypeDef(TypedDict):
    AccountId: NotRequired[str]
    SLRDeploymentStatus: NotRequired[str]


class AssociateConnectPeerRequestTypeDef(TypedDict):
    GlobalNetworkId: str
    ConnectPeerId: str
    DeviceId: str
    LinkId: NotRequired[str]


class ConnectPeerAssociationTypeDef(TypedDict):
    ConnectPeerId: NotRequired[str]
    GlobalNetworkId: NotRequired[str]
    DeviceId: NotRequired[str]
    LinkId: NotRequired[str]
    State: NotRequired[ConnectPeerAssociationStateType]


class AssociateContextStoreRequestTypeDef(TypedDict):
    ContextStoreId: str
    TransitGatewayArn: NotRequired[str]


class ContextStoreAssociationTypeDef(TypedDict):
    ContextStoreId: NotRequired[str]
    TransitGatewayArn: NotRequired[str]
    CreatedAt: NotRequired[datetime]
    State: NotRequired[ContextStoreAssociationStateType]


class AssociateCustomerGatewayRequestTypeDef(TypedDict):
    CustomerGatewayArn: str
    GlobalNetworkId: str
    DeviceId: str
    LinkId: NotRequired[str]


class CustomerGatewayAssociationTypeDef(TypedDict):
    CustomerGatewayArn: NotRequired[str]
    GlobalNetworkId: NotRequired[str]
    DeviceId: NotRequired[str]
    LinkId: NotRequired[str]
    State: NotRequired[CustomerGatewayAssociationStateType]


class AssociateLinkRequestTypeDef(TypedDict):
    GlobalNetworkId: str
    DeviceId: str
    LinkId: str


class LinkAssociationTypeDef(TypedDict):
    GlobalNetworkId: NotRequired[str]
    DeviceId: NotRequired[str]
    LinkId: NotRequired[str]
    LinkAssociationState: NotRequired[LinkAssociationStateType]


class AssociateNetworkScopePrincipalRequestTypeDef(TypedDict):
    NetworkScopeId: str
    Principal: str


class NetworkScopePrincipalStateReasonTypeDef(TypedDict):
    Code: NotRequired[NetworkScopePrincipalStateReasonCodeType]
    Message: NotRequired[str]


class AssociateTransitGatewayConnectPeerRequestTypeDef(TypedDict):
    GlobalNetworkId: str
    TransitGatewayConnectPeerArn: str
    DeviceId: str
    LinkId: NotRequired[str]


class TransitGatewayConnectPeerAssociationTypeDef(TypedDict):
    TransitGatewayConnectPeerArn: NotRequired[str]
    GlobalNetworkId: NotRequired[str]
    DeviceId: NotRequired[str]
    LinkId: NotRequired[str]
    State: NotRequired[TransitGatewayConnectPeerAssociationStateType]


class AttachmentErrorTypeDef(TypedDict):
    Code: NotRequired[AttachmentErrorCodeType]
    Message: NotRequired[str]
    ResourceArn: NotRequired[str]
    RequestId: NotRequired[str]


class NatRuleTypeDef(TypedDict):
    RuleNumber: NotRequired[int]
    MatchSourceCidr: NotRequired[str]
    NatCidr: NotRequired[str]
    State: NotRequired[NatRuleStateType]


class AttachmentRoutingPolicyAssociationSummaryTypeDef(TypedDict):
    AttachmentId: NotRequired[str]
    PendingRoutingPolicies: NotRequired[list[str]]
    AssociatedRoutingPolicies: NotRequired[list[str]]
    RoutingPolicyLabel: NotRequired[str]


class TagTypeDef(TypedDict):
    Key: NotRequired[str]
    Value: NotRequired[str]


class BandwidthTypeDef(TypedDict):
    UploadSpeed: NotRequired[int]
    DownloadSpeed: NotRequired[int]


class BgpOptionsTypeDef(TypedDict):
    PeerAsn: NotRequired[int]


ConnectAttachmentOptionsTypeDef = TypedDict(
    "ConnectAttachmentOptionsTypeDef",
    {
        "Protocol": NotRequired[TunnelProtocolType],
    },
)


class ConnectPeerBgpConfigurationTypeDef(TypedDict):
    CoreNetworkAsn: NotRequired[int]
    PeerAsn: NotRequired[int]
    CoreNetworkAddress: NotRequired[str]
    PeerAddress: NotRequired[str]


class ConnectPeerErrorTypeDef(TypedDict):
    Code: NotRequired[ConnectPeerErrorCodeType]
    Message: NotRequired[str]
    ResourceArn: NotRequired[str]
    RequestId: NotRequired[str]


ConnectionHealthTypeDef = TypedDict(
    "ConnectionHealthTypeDef",
    {
        "Type": NotRequired[ConnectionTypeType],
        "Status": NotRequired[ConnectionStatusType],
        "Timestamp": NotRequired[datetime],
    },
)


class ContextEntryTypeDef(TypedDict):
    ContextId: NotRequired[str]
    ContextType: NotRequired[str]
    SegmentType: NotRequired[str]
    PublicId: NotRequired[str]
    Region: NotRequired[str]
    AvailabilityZone: NotRequired[str]
    AttachmentType: NotRequired[str]


class RoutingPolicyAssociationDetailTypeDef(TypedDict):
    RoutingPolicyNames: NotRequired[list[str]]
    SharedSegments: NotRequired[list[str]]


class MultipathResilienceChangeValuesTypeDef(TypedDict):
    Mode: NotRequired[MultipathResilienceModeType]
    EdgeSets: NotRequired[list[list[str]]]


class CoreNetworkEdgeTypeDef(TypedDict):
    EdgeLocation: NotRequired[str]
    Asn: NotRequired[int]
    InsideCidrBlocks: NotRequired[list[str]]


class CoreNetworkNetworkFunctionGroupIdentifierTypeDef(TypedDict):
    CoreNetworkId: NotRequired[str]
    NetworkFunctionGroupName: NotRequired[str]
    EdgeLocation: NotRequired[str]


class ServiceInsertionSegmentsTypeDef(TypedDict):
    SendVia: NotRequired[list[str]]
    SendTo: NotRequired[list[str]]


class CoreNetworkPolicyErrorTypeDef(TypedDict):
    ErrorCode: str
    Message: str
    Path: NotRequired[str]


class CoreNetworkPolicyVersionTypeDef(TypedDict):
    CoreNetworkId: NotRequired[str]
    PolicyVersionId: NotRequired[int]
    Alias: NotRequired[CoreNetworkPolicyAliasType]
    Description: NotRequired[str]
    CreatedAt: NotRequired[datetime]
    ChangeSetState: NotRequired[ChangeSetStateType]


class RoutingInformationNextHopTypeDef(TypedDict):
    IpAddress: NotRequired[str]
    CoreNetworkAttachmentId: NotRequired[str]
    ResourceId: NotRequired[str]
    ResourceType: NotRequired[str]
    SegmentName: NotRequired[str]
    EdgeLocation: NotRequired[str]


class CoreNetworkSegmentEdgeIdentifierTypeDef(TypedDict):
    CoreNetworkId: NotRequired[str]
    SegmentName: NotRequired[str]
    EdgeLocation: NotRequired[str]


class CoreNetworkSegmentTypeDef(TypedDict):
    Name: NotRequired[str]
    EdgeLocations: NotRequired[list[str]]
    SharedSegments: NotRequired[list[str]]


class NatRuleRequestTypeDef(TypedDict):
    RuleNumber: int
    MatchSourceCidr: str
    NatCidr: str


class CreateCoreNetworkPrefixListAssociationRequestTypeDef(TypedDict):
    CoreNetworkId: str
    PrefixListArn: str
    PrefixListAlias: str
    ClientToken: NotRequired[str]


class LocationTypeDef(TypedDict):
    Address: NotRequired[str]
    Latitude: NotRequired[str]
    Longitude: NotRequired[str]


class VpcOptionsTypeDef(TypedDict):
    Ipv6Support: NotRequired[bool]
    ApplianceModeSupport: NotRequired[bool]
    DnsSupport: NotRequired[bool]
    SecurityGroupReferencingSupport: NotRequired[bool]


class DeleteAttachmentRequestTypeDef(TypedDict):
    AttachmentId: str


class DeleteConnectPeerRequestTypeDef(TypedDict):
    ConnectPeerId: str


class DeleteConnectionRequestTypeDef(TypedDict):
    GlobalNetworkId: str
    ConnectionId: str


class DeleteContextStoreRequestTypeDef(TypedDict):
    ContextStoreId: str


class DeleteCoreNetworkPolicyVersionRequestTypeDef(TypedDict):
    CoreNetworkId: str
    PolicyVersionId: int


class DeleteCoreNetworkPrefixListAssociationRequestTypeDef(TypedDict):
    CoreNetworkId: str
    PrefixListArn: str


class DeleteCoreNetworkRequestTypeDef(TypedDict):
    CoreNetworkId: str


class DeleteDeviceRequestTypeDef(TypedDict):
    GlobalNetworkId: str
    DeviceId: str


class DeleteGlobalNetworkRequestTypeDef(TypedDict):
    GlobalNetworkId: str


class DeleteLinkRequestTypeDef(TypedDict):
    GlobalNetworkId: str
    LinkId: str


class DeleteNetworkScopeRequestTypeDef(TypedDict):
    NetworkScopeId: str


class DeletePeeringRequestTypeDef(TypedDict):
    PeeringId: str


class DeleteResourcePolicyRequestTypeDef(TypedDict):
    ResourceArn: str


class DeleteSiteRequestTypeDef(TypedDict):
    GlobalNetworkId: str
    SiteId: str


class DeleteSseConnectRequestTypeDef(TypedDict):
    SseConnectId: str
    DryRun: NotRequired[bool]


class DeleteSseConnectTransitGatewayAttachmentRequestTypeDef(TypedDict):
    SseConnectTransitGatewayAttachmentId: str
    DryRun: NotRequired[bool]


class DeregisterTransitGatewayRequestTypeDef(TypedDict):
    GlobalNetworkId: str
    TransitGatewayArn: str


class PaginatorConfigTypeDef(TypedDict):
    MaxItems: NotRequired[int]
    PageSize: NotRequired[int]
    StartingToken: NotRequired[str]


class DescribeGlobalNetworksRequestTypeDef(TypedDict):
    GlobalNetworkIds: NotRequired[Sequence[str]]
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class DisassociateConnectPeerRequestTypeDef(TypedDict):
    GlobalNetworkId: str
    ConnectPeerId: str


class DisassociateContextStoreRequestTypeDef(TypedDict):
    ContextStoreId: str
    TransitGatewayArn: str


class DisassociateCustomerGatewayRequestTypeDef(TypedDict):
    GlobalNetworkId: str
    CustomerGatewayArn: str


class DisassociateLinkRequestTypeDef(TypedDict):
    GlobalNetworkId: str
    DeviceId: str
    LinkId: str


class DisassociateNetworkScopePrincipalRequestTypeDef(TypedDict):
    NetworkScopeId: str
    Principal: str


class DisassociateTransitGatewayConnectPeerRequestTypeDef(TypedDict):
    GlobalNetworkId: str
    TransitGatewayConnectPeerArn: str


class EdgeOverrideTypeDef(TypedDict):
    EdgeSets: NotRequired[list[list[str]]]
    UseEdge: NotRequired[str]


class ExecuteCoreNetworkChangeSetRequestTypeDef(TypedDict):
    CoreNetworkId: str
    PolicyVersionId: int


class GetConnectAttachmentRequestTypeDef(TypedDict):
    AttachmentId: str


class GetConnectPeerAssociationsRequestTypeDef(TypedDict):
    GlobalNetworkId: str
    ConnectPeerIds: NotRequired[Sequence[str]]
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class GetConnectPeerRequestTypeDef(TypedDict):
    ConnectPeerId: str


class GetConnectionsRequestTypeDef(TypedDict):
    GlobalNetworkId: str
    ConnectionIds: NotRequired[Sequence[str]]
    DeviceId: NotRequired[str]
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class GetContextStoreAssociationRequestTypeDef(TypedDict):
    ContextStoreId: str
    TransitGatewayArn: str


class GetContextStoreRequestTypeDef(TypedDict):
    ContextStoreId: str


class GetContextVersionRequestTypeDef(TypedDict):
    ContextStoreId: str


class GetCoreNetworkChangeEventsRequestTypeDef(TypedDict):
    CoreNetworkId: str
    PolicyVersionId: int
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class GetCoreNetworkChangeSetRequestTypeDef(TypedDict):
    CoreNetworkId: str
    PolicyVersionId: int
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class GetCoreNetworkPolicyRequestTypeDef(TypedDict):
    CoreNetworkId: str
    PolicyVersionId: NotRequired[int]
    Alias: NotRequired[CoreNetworkPolicyAliasType]


class GetCoreNetworkRequestTypeDef(TypedDict):
    CoreNetworkId: str


class GetCustomerGatewayAssociationsRequestTypeDef(TypedDict):
    GlobalNetworkId: str
    CustomerGatewayArns: NotRequired[Sequence[str]]
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class GetDevicesRequestTypeDef(TypedDict):
    GlobalNetworkId: str
    DeviceIds: NotRequired[Sequence[str]]
    SiteId: NotRequired[str]
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class GetDirectConnectGatewayAttachmentRequestTypeDef(TypedDict):
    AttachmentId: str


class GetLinkAssociationsRequestTypeDef(TypedDict):
    GlobalNetworkId: str
    DeviceId: NotRequired[str]
    LinkId: NotRequired[str]
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


GetLinksRequestTypeDef = TypedDict(
    "GetLinksRequestTypeDef",
    {
        "GlobalNetworkId": str,
        "LinkIds": NotRequired[Sequence[str]],
        "SiteId": NotRequired[str],
        "Type": NotRequired[str],
        "Provider": NotRequired[str],
        "MaxResults": NotRequired[int],
        "NextToken": NotRequired[str],
    },
)


class GetNetworkResourceCountsRequestTypeDef(TypedDict):
    GlobalNetworkId: str
    ResourceType: NotRequired[str]
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class NetworkResourceCountTypeDef(TypedDict):
    ResourceType: NotRequired[str]
    Count: NotRequired[int]


class GetNetworkResourceRelationshipsRequestTypeDef(TypedDict):
    GlobalNetworkId: str
    CoreNetworkId: NotRequired[str]
    RegisteredGatewayArn: NotRequired[str]
    AwsRegion: NotRequired[str]
    AccountId: NotRequired[str]
    ResourceType: NotRequired[str]
    ResourceArn: NotRequired[str]
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class RelationshipTypeDef(TypedDict):
    From: NotRequired[str]
    To: NotRequired[str]


class GetNetworkResourcesRequestTypeDef(TypedDict):
    GlobalNetworkId: str
    CoreNetworkId: NotRequired[str]
    RegisteredGatewayArn: NotRequired[str]
    AwsRegion: NotRequired[str]
    AccountId: NotRequired[str]
    ResourceType: NotRequired[str]
    ResourceArn: NotRequired[str]
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class GetNetworkScopeRequestTypeDef(TypedDict):
    NetworkScopeId: str


class GetNetworkTelemetryRequestTypeDef(TypedDict):
    GlobalNetworkId: str
    CoreNetworkId: NotRequired[str]
    RegisteredGatewayArn: NotRequired[str]
    AwsRegion: NotRequired[str]
    AccountId: NotRequired[str]
    ResourceType: NotRequired[str]
    ResourceArn: NotRequired[str]
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class GetResourcePolicyRequestTypeDef(TypedDict):
    ResourceArn: str


class GetRouteAnalysisRequestTypeDef(TypedDict):
    GlobalNetworkId: str
    RouteAnalysisId: str


class GetSiteToSiteVpnAttachmentRequestTypeDef(TypedDict):
    AttachmentId: str


class GetSitesRequestTypeDef(TypedDict):
    GlobalNetworkId: str
    SiteIds: NotRequired[Sequence[str]]
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class GetSseConnectAttachmentRequestTypeDef(TypedDict):
    AttachmentId: str


class GetSseConnectRequestTypeDef(TypedDict):
    SseConnectId: str


class GetSseConnectRoutesRequestTypeDef(TypedDict):
    SseConnectId: str
    RegionName: str
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]
    DestinationFilters: NotRequired[Mapping[str, Sequence[str]]]
    ExactCidrMatches: NotRequired[Sequence[str]]


class GetSseConnectTransitGatewayAttachmentRequestTypeDef(TypedDict):
    SseConnectTransitGatewayAttachmentId: str


class GetTransitGatewayConnectPeerAssociationsRequestTypeDef(TypedDict):
    GlobalNetworkId: str
    TransitGatewayConnectPeerArns: NotRequired[Sequence[str]]
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class GetTransitGatewayPeeringRequestTypeDef(TypedDict):
    PeeringId: str


class GetTransitGatewayRegistrationsRequestTypeDef(TypedDict):
    GlobalNetworkId: str
    TransitGatewayArns: NotRequired[Sequence[str]]
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class GetTransitGatewayRouteTableAttachmentRequestTypeDef(TypedDict):
    AttachmentId: str


class GetVpcAttachmentRequestTypeDef(TypedDict):
    AttachmentId: str


class ListAttachmentNatConfigurationsRequestTypeDef(TypedDict):
    CoreNetworkId: NotRequired[str]
    AttachmentId: NotRequired[str]
    Filters: NotRequired[Mapping[str, Sequence[str]]]
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class ListAttachmentRoutingPolicyAssociationsRequestTypeDef(TypedDict):
    CoreNetworkId: str
    AttachmentId: NotRequired[str]
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class ListAttachmentsRequestTypeDef(TypedDict):
    CoreNetworkId: NotRequired[str]
    AttachmentType: NotRequired[AttachmentTypeType]
    EdgeLocation: NotRequired[str]
    State: NotRequired[AttachmentStateType]
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class ListConnectPeersRequestTypeDef(TypedDict):
    CoreNetworkId: NotRequired[str]
    ConnectAttachmentId: NotRequired[str]
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class ListContextChangesRequestTypeDef(TypedDict):
    ContextStoreId: str
    FromVersionId: str
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class ListContextStoreAssociationsRequestTypeDef(TypedDict):
    ContextStoreId: str
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class ListContextStoresRequestTypeDef(TypedDict):
    GlobalNetworkId: NotRequired[str]
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class ListContextsRequestTypeDef(TypedDict):
    ContextStoreId: str
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class ListCoreNetworkDryRunRoutesRequestTypeDef(TypedDict):
    CoreNetworkId: str
    EdgeLocation: str
    PolicyVersionId: int
    SegmentName: NotRequired[str]
    NetworkFunctionGroupName: NotRequired[str]
    ExactCidrMatches: NotRequired[Sequence[str]]
    LongestPrefixMatches: NotRequired[Sequence[str]]
    SubnetOfMatches: NotRequired[Sequence[str]]
    SupernetOfMatches: NotRequired[Sequence[str]]
    PrefixListIds: NotRequired[Sequence[str]]
    States: NotRequired[Sequence[RouteStateType]]
    Types: NotRequired[Sequence[RouteTypeType]]
    DestinationFilters: NotRequired[Mapping[str, Sequence[str]]]
    DryRunChangeStates: NotRequired[Sequence[DryRunChangeStateType]]
    IsOverlappingRoute: NotRequired[bool]
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class ListCoreNetworkPolicyVersionsRequestTypeDef(TypedDict):
    CoreNetworkId: str
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class ListCoreNetworkPrefixListAssociationsRequestTypeDef(TypedDict):
    CoreNetworkId: str
    PrefixListArn: NotRequired[str]
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class PrefixListAssociationTypeDef(TypedDict):
    CoreNetworkId: NotRequired[str]
    PrefixListArn: NotRequired[str]
    PrefixListAlias: NotRequired[str]


class ListCoreNetworkRoutingInformationRequestTypeDef(TypedDict):
    CoreNetworkId: str
    SegmentName: str
    EdgeLocation: str
    NextHopFilters: NotRequired[Mapping[str, Sequence[str]]]
    ExactPrefixMatches: NotRequired[Sequence[str]]
    LongestPrefixMatches: NotRequired[Sequence[str]]
    SubnetOfMatches: NotRequired[Sequence[str]]
    SupernetOfMatches: NotRequired[Sequence[str]]
    LocalPreferenceMatches: NotRequired[Sequence[str]]
    ExactAsPathMatches: NotRequired[Sequence[str]]
    MedMatches: NotRequired[Sequence[str]]
    CommunityMatches: NotRequired[Sequence[str]]
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class ListCoreNetworksRequestTypeDef(TypedDict):
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class ListNetworkScopePrincipalsRequestTypeDef(TypedDict):
    NetworkScopeId: str
    Principals: NotRequired[Sequence[str]]
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class ListNetworkScopesRequestTypeDef(TypedDict):
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class ListOrganizationServiceAccessStatusRequestTypeDef(TypedDict):
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class ListPeeringsRequestTypeDef(TypedDict):
    CoreNetworkId: NotRequired[str]
    PeeringType: NotRequired[Literal["TRANSIT_GATEWAY"]]
    EdgeLocation: NotRequired[str]
    State: NotRequired[PeeringStateType]
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class ListSSERegionsRequestTypeDef(TypedDict):
    SseVendor: str
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class ListSseConnectTransitGatewayAttachmentsRequestTypeDef(TypedDict):
    SseConnectId: NotRequired[str]
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class ListSseConnectsRequestTypeDef(TypedDict):
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class ListTagsForResourceRequestTypeDef(TypedDict):
    ResourceArn: str


class NetworkFunctionGroupTypeDef(TypedDict):
    Name: NotRequired[str]


class NetworkResourceSummaryTypeDef(TypedDict):
    RegisteredGatewayArn: NotRequired[str]
    ResourceArn: NotRequired[str]
    ResourceType: NotRequired[str]
    Definition: NotRequired[str]
    NameTag: NotRequired[str]
    IsMiddlebox: NotRequired[bool]


class NetworkRouteDestinationTypeDef(TypedDict):
    CoreNetworkAttachmentId: NotRequired[str]
    TransitGatewayAttachmentId: NotRequired[str]
    SegmentName: NotRequired[str]
    NetworkFunctionGroupName: NotRequired[str]
    EdgeLocation: NotRequired[str]
    ResourceType: NotRequired[str]
    ResourceId: NotRequired[str]


class NetworkScopeStateReasonTypeDef(TypedDict):
    Code: NotRequired[NetworkScopeStateReasonCodeType]
    Message: NotRequired[str]


class PermissionsErrorContextTypeDef(TypedDict):
    MissingPermission: NotRequired[str]


class PutAttachmentRoutingPolicyLabelRequestTypeDef(TypedDict):
    CoreNetworkId: str
    AttachmentId: str
    RoutingPolicyLabel: str
    ClientToken: NotRequired[str]


class PutCoreNetworkPolicyRequestTypeDef(TypedDict):
    CoreNetworkId: str
    PolicyDocument: str
    Description: NotRequired[str]
    LatestVersionId: NotRequired[int]
    ClientToken: NotRequired[str]


class PutResourcePolicyRequestTypeDef(TypedDict):
    PolicyDocument: str
    ResourceArn: str


class RegisterTransitGatewayRequestTypeDef(TypedDict):
    GlobalNetworkId: str
    TransitGatewayArn: str


class RejectAttachmentRequestTypeDef(TypedDict):
    AttachmentId: str


class RemoveAttachmentRoutingPolicyLabelRequestTypeDef(TypedDict):
    CoreNetworkId: str
    AttachmentId: str


class RestoreCoreNetworkPolicyVersionRequestTypeDef(TypedDict):
    CoreNetworkId: str
    PolicyVersionId: int


class RouteAnalysisCompletionTypeDef(TypedDict):
    ResultCode: NotRequired[RouteAnalysisCompletionResultCodeType]
    ReasonCode: NotRequired[RouteAnalysisCompletionReasonCodeType]
    ReasonContext: NotRequired[dict[str, str]]


class RouteAnalysisEndpointOptionsSpecificationTypeDef(TypedDict):
    TransitGatewayAttachmentArn: NotRequired[str]
    IpAddress: NotRequired[str]


class RouteAnalysisEndpointOptionsTypeDef(TypedDict):
    TransitGatewayAttachmentArn: NotRequired[str]
    TransitGatewayArn: NotRequired[str]
    IpAddress: NotRequired[str]


class WhenSentToTypeDef(TypedDict):
    WhenSentToSegmentsList: NotRequired[list[str]]


class SseConnectAttachmentRegionTypeDef(TypedDict):
    RegionName: NotRequired[str]


class SseRouteCoreNetworkDestinationTypeDef(TypedDict):
    SseConnectCoreNetworkAttachmentId: NotRequired[str]


class SseRouteSseDestinationTypeDef(TypedDict):
    SseRegion: NotRequired[str]
    SseVendor: NotRequired[str]
    SseRouteType: NotRequired[SseRouteTypeType]


class SseRouteTransitGatewayDestinationTypeDef(TypedDict):
    SseConnectTransitGatewayAttachmentId: NotRequired[str]


class SseConnectSseRegionTypeDef(TypedDict):
    RegionName: NotRequired[str]
    PeerHealthStatus: NotRequired[SseConnectPeerHealthStatusType]


class SseConnectTransitGatewayAttachmentStateReasonTypeDef(TypedDict):
    Code: NotRequired[Literal["TRANSIT_GATEWAY_OWNER_REJECTED"]]
    Message: NotRequired[str]


class StartCoreNetworkPolicyDryRunRequestTypeDef(TypedDict):
    CoreNetworkId: str
    PolicyVersionId: int
    ClientToken: NotRequired[str]


class StartOrganizationServiceAccessUpdateRequestTypeDef(TypedDict):
    Action: str


class TransitGatewayRegistrationStateReasonTypeDef(TypedDict):
    Code: NotRequired[TransitGatewayRegistrationStateType]
    Message: NotRequired[str]


class UntagResourceRequestTypeDef(TypedDict):
    ResourceArn: str
    TagKeys: Sequence[str]


class UpdateConnectionRequestTypeDef(TypedDict):
    GlobalNetworkId: str
    ConnectionId: str
    LinkId: NotRequired[str]
    ConnectedLinkId: NotRequired[str]
    Description: NotRequired[str]


class UpdateContextStoreRequestTypeDef(TypedDict):
    ContextStoreId: str
    Description: NotRequired[str]


class UpdateCoreNetworkRequestTypeDef(TypedDict):
    CoreNetworkId: str
    Description: NotRequired[str]


class UpdateDirectConnectGatewayAttachmentRequestTypeDef(TypedDict):
    AttachmentId: str
    EdgeLocations: NotRequired[Sequence[str]]


class UpdateGlobalNetworkRequestTypeDef(TypedDict):
    GlobalNetworkId: str
    Description: NotRequired[str]


class UpdateNetworkResourceMetadataRequestTypeDef(TypedDict):
    GlobalNetworkId: str
    ResourceArn: str
    Metadata: Mapping[str, str]


class UpdateNetworkScopeRequestTypeDef(TypedDict):
    NetworkScopeId: str
    Name: NotRequired[str]
    NetworkScopeRegions: NotRequired[Sequence[str]]


class UpdateSseConnectRequestTypeDef(TypedDict):
    SseConnectId: str
    SseRegions: NotRequired[Sequence[str]]
    Description: NotRequired[str]
    DryRun: NotRequired[bool]


class CreateCoreNetworkPrefixListAssociationResponseTypeDef(TypedDict):
    CoreNetworkId: str
    PrefixListArn: str
    PrefixListAlias: str
    ResponseMetadata: ResponseMetadataTypeDef


class DeleteCoreNetworkPrefixListAssociationResponseTypeDef(TypedDict):
    CoreNetworkId: str
    PrefixListArn: str
    ResponseMetadata: ResponseMetadataTypeDef


class GetContextVersionResponseTypeDef(TypedDict):
    VersionId: str
    ResponseMetadata: ResponseMetadataTypeDef


class GetResourcePolicyResponseTypeDef(TypedDict):
    PolicyDocument: str
    ResponseMetadata: ResponseMetadataTypeDef


class ListSSERegionsResponseTypeDef(TypedDict):
    Regions: list[str]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class PutAttachmentRoutingPolicyLabelResponseTypeDef(TypedDict):
    CoreNetworkId: str
    AttachmentId: str
    RoutingPolicyLabel: str
    ResponseMetadata: ResponseMetadataTypeDef


class RemoveAttachmentRoutingPolicyLabelResponseTypeDef(TypedDict):
    CoreNetworkId: str
    AttachmentId: str
    RoutingPolicyLabel: str
    ResponseMetadata: ResponseMetadataTypeDef


class StartCoreNetworkPolicyDryRunResponseTypeDef(TypedDict):
    CoreNetworkId: str
    PolicyVersionId: int
    DryRunState: DryRunStateType
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateNetworkResourceMetadataResponseTypeDef(TypedDict):
    ResourceArn: str
    Metadata: dict[str, str]
    ResponseMetadata: ResponseMetadataTypeDef


class OrganizationStatusTypeDef(TypedDict):
    OrganizationId: NotRequired[str]
    OrganizationAwsServiceAccessStatus: NotRequired[str]
    SLRDeploymentStatus: NotRequired[str]
    AccountStatusList: NotRequired[list[AccountStatusTypeDef]]


class AssociateConnectPeerResponseTypeDef(TypedDict):
    ConnectPeerAssociation: ConnectPeerAssociationTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class DisassociateConnectPeerResponseTypeDef(TypedDict):
    ConnectPeerAssociation: ConnectPeerAssociationTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class GetConnectPeerAssociationsResponseTypeDef(TypedDict):
    ConnectPeerAssociations: list[ConnectPeerAssociationTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class AssociateContextStoreResponseTypeDef(TypedDict):
    ContextStoreAssociation: ContextStoreAssociationTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class DisassociateContextStoreResponseTypeDef(TypedDict):
    ContextStoreAssociation: ContextStoreAssociationTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class GetContextStoreAssociationResponseTypeDef(TypedDict):
    ContextStoreAssociation: ContextStoreAssociationTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class ListContextStoreAssociationsResponseTypeDef(TypedDict):
    ContextStoreAssociations: list[ContextStoreAssociationTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class AssociateCustomerGatewayResponseTypeDef(TypedDict):
    CustomerGatewayAssociation: CustomerGatewayAssociationTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class DisassociateCustomerGatewayResponseTypeDef(TypedDict):
    CustomerGatewayAssociation: CustomerGatewayAssociationTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class GetCustomerGatewayAssociationsResponseTypeDef(TypedDict):
    CustomerGatewayAssociations: list[CustomerGatewayAssociationTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class AssociateLinkResponseTypeDef(TypedDict):
    LinkAssociation: LinkAssociationTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class DisassociateLinkResponseTypeDef(TypedDict):
    LinkAssociation: LinkAssociationTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class GetLinkAssociationsResponseTypeDef(TypedDict):
    LinkAssociations: list[LinkAssociationTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class AssociateNetworkScopePrincipalResponseTypeDef(TypedDict):
    NetworkScopeId: str
    Principal: str
    PrincipalRegions: list[str]
    State: NetworkScopePrincipalStateType
    StateReason: NetworkScopePrincipalStateReasonTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class DisassociateNetworkScopePrincipalResponseTypeDef(TypedDict):
    NetworkScopeId: str
    Principal: str
    State: NetworkScopePrincipalStateType
    StateReason: NetworkScopePrincipalStateReasonTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class NetworkScopePrincipalTypeDef(TypedDict):
    NetworkScopeId: str
    Principal: str
    PrincipalRegions: list[str]
    State: NetworkScopePrincipalStateType
    StateReason: NotRequired[NetworkScopePrincipalStateReasonTypeDef]


class AssociateTransitGatewayConnectPeerResponseTypeDef(TypedDict):
    TransitGatewayConnectPeerAssociation: TransitGatewayConnectPeerAssociationTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class DisassociateTransitGatewayConnectPeerResponseTypeDef(TypedDict):
    TransitGatewayConnectPeerAssociation: TransitGatewayConnectPeerAssociationTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class GetTransitGatewayConnectPeerAssociationsResponseTypeDef(TypedDict):
    TransitGatewayConnectPeerAssociations: list[TransitGatewayConnectPeerAssociationTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class AttachmentNatConfigurationTypeDef(TypedDict):
    AttachmentId: NotRequired[str]
    NatGatewaySupport: NotRequired[NatGatewaySupportStateType]
    NatSystemRouteSupport: NotRequired[bool]
    NatGatewayRules: NotRequired[list[NatRuleTypeDef]]


class UpdateAttachmentNatConfigurationResponseTypeDef(TypedDict):
    AttachmentId: str
    NatGatewaySupport: NatGatewaySupportStateType
    NatSystemRouteSupport: bool
    NatGatewayRules: list[NatRuleTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class ListAttachmentRoutingPolicyAssociationsResponseTypeDef(TypedDict):
    AttachmentRoutingPolicyAssociations: list[AttachmentRoutingPolicyAssociationSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class ConnectPeerSummaryTypeDef(TypedDict):
    CoreNetworkId: NotRequired[str]
    ConnectAttachmentId: NotRequired[str]
    ConnectPeerId: NotRequired[str]
    EdgeLocation: NotRequired[str]
    ConnectPeerState: NotRequired[ConnectPeerStateType]
    CreatedAt: NotRequired[datetime]
    Tags: NotRequired[list[TagTypeDef]]
    SubnetArn: NotRequired[str]


class ConnectionTypeDef(TypedDict):
    ConnectionId: NotRequired[str]
    ConnectionArn: NotRequired[str]
    GlobalNetworkId: NotRequired[str]
    DeviceId: NotRequired[str]
    ConnectedDeviceId: NotRequired[str]
    LinkId: NotRequired[str]
    ConnectedLinkId: NotRequired[str]
    Description: NotRequired[str]
    CreatedAt: NotRequired[datetime]
    State: NotRequired[ConnectionStateType]
    Tags: NotRequired[list[TagTypeDef]]


class ContextStoreTypeDef(TypedDict):
    GlobalNetworkId: NotRequired[str]
    ContextStoreId: NotRequired[str]
    ContextStoreArn: NotRequired[str]
    Description: NotRequired[str]
    CreatedAt: NotRequired[datetime]
    State: NotRequired[ContextStoreStateType]
    Tags: NotRequired[list[TagTypeDef]]


class CoreNetworkSummaryTypeDef(TypedDict):
    CoreNetworkId: NotRequired[str]
    CoreNetworkArn: NotRequired[str]
    GlobalNetworkId: NotRequired[str]
    OwnerAccountId: NotRequired[str]
    State: NotRequired[CoreNetworkStateType]
    Description: NotRequired[str]
    Tags: NotRequired[list[TagTypeDef]]


class CreateConnectionRequestTypeDef(TypedDict):
    GlobalNetworkId: str
    DeviceId: str
    ConnectedDeviceId: str
    LinkId: NotRequired[str]
    ConnectedLinkId: NotRequired[str]
    Description: NotRequired[str]
    Tags: NotRequired[Sequence[TagTypeDef]]


class CreateContextStoreRequestTypeDef(TypedDict):
    GlobalNetworkId: str
    Description: NotRequired[str]
    Tags: NotRequired[Sequence[TagTypeDef]]
    ClientToken: NotRequired[str]


class CreateCoreNetworkRequestTypeDef(TypedDict):
    GlobalNetworkId: str
    Description: NotRequired[str]
    Tags: NotRequired[Sequence[TagTypeDef]]
    PolicyDocument: NotRequired[str]
    ClientToken: NotRequired[str]


class CreateGlobalNetworkRequestTypeDef(TypedDict):
    Description: NotRequired[str]
    Tags: NotRequired[Sequence[TagTypeDef]]


class CreateNetworkScopeRequestTypeDef(TypedDict):
    Name: str
    AccessMode: NetworkScopeAccessModeType
    NetworkScopeRegions: Sequence[str]
    Tags: NotRequired[Sequence[TagTypeDef]]
    ClientToken: NotRequired[str]


class CreateSseConnectAttachmentRequestTypeDef(TypedDict):
    CoreNetworkId: str
    SseConnectArn: str
    Tags: NotRequired[Sequence[TagTypeDef]]
    ClientToken: NotRequired[str]


class CreateSseConnectRequestTypeDef(TypedDict):
    SseRegions: Sequence[str]
    SseVendor: str
    Description: NotRequired[str]
    SseLicenseModel: NotRequired[SseLicenseModelType]
    DryRun: NotRequired[bool]
    Tags: NotRequired[Sequence[TagTypeDef]]
    ClientToken: NotRequired[str]


class CreateSseConnectTransitGatewayAttachmentRequestTypeDef(TypedDict):
    SseConnectId: str
    TransitGatewayArn: str
    DryRun: NotRequired[bool]
    Tags: NotRequired[Sequence[TagTypeDef]]
    ClientToken: NotRequired[str]


class CreateTransitGatewayPeeringRequestTypeDef(TypedDict):
    CoreNetworkId: str
    TransitGatewayArn: str
    Tags: NotRequired[Sequence[TagTypeDef]]
    ClientToken: NotRequired[str]


class CreateTransitGatewayRouteTableAttachmentRequestTypeDef(TypedDict):
    PeeringId: str
    TransitGatewayRouteTableArn: str
    RoutingPolicyLabel: NotRequired[str]
    Tags: NotRequired[Sequence[TagTypeDef]]
    ClientToken: NotRequired[str]


class GlobalNetworkTypeDef(TypedDict):
    GlobalNetworkId: NotRequired[str]
    GlobalNetworkArn: NotRequired[str]
    Description: NotRequired[str]
    CreatedAt: NotRequired[datetime]
    State: NotRequired[GlobalNetworkStateType]
    Tags: NotRequired[list[TagTypeDef]]


class ListTagsForResourceResponseTypeDef(TypedDict):
    TagList: list[TagTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class NetworkResourceTypeDef(TypedDict):
    RegisteredGatewayArn: NotRequired[str]
    CoreNetworkId: NotRequired[str]
    AwsRegion: NotRequired[str]
    AccountId: NotRequired[str]
    ResourceType: NotRequired[str]
    ResourceId: NotRequired[str]
    ResourceArn: NotRequired[str]
    Definition: NotRequired[str]
    DefinitionTimestamp: NotRequired[datetime]
    Tags: NotRequired[list[TagTypeDef]]
    Metadata: NotRequired[dict[str, str]]


class ProposedNetworkFunctionGroupChangeTypeDef(TypedDict):
    Tags: NotRequired[list[TagTypeDef]]
    AttachmentPolicyRuleNumber: NotRequired[int]
    NetworkFunctionGroupName: NotRequired[str]


class ProposedSegmentChangeTypeDef(TypedDict):
    Tags: NotRequired[list[TagTypeDef]]
    AttachmentPolicyRuleNumber: NotRequired[int]
    SegmentName: NotRequired[str]


class TagResourceRequestTypeDef(TypedDict):
    ResourceArn: str
    Tags: Sequence[TagTypeDef]


CreateLinkRequestTypeDef = TypedDict(
    "CreateLinkRequestTypeDef",
    {
        "GlobalNetworkId": str,
        "Bandwidth": BandwidthTypeDef,
        "SiteId": str,
        "Description": NotRequired[str],
        "Type": NotRequired[str],
        "Provider": NotRequired[str],
        "Tags": NotRequired[Sequence[TagTypeDef]],
    },
)
LinkTypeDef = TypedDict(
    "LinkTypeDef",
    {
        "LinkId": NotRequired[str],
        "LinkArn": NotRequired[str],
        "GlobalNetworkId": NotRequired[str],
        "SiteId": NotRequired[str],
        "Description": NotRequired[str],
        "Type": NotRequired[str],
        "Bandwidth": NotRequired[BandwidthTypeDef],
        "Provider": NotRequired[str],
        "CreatedAt": NotRequired[datetime],
        "State": NotRequired[LinkStateType],
        "Tags": NotRequired[list[TagTypeDef]],
    },
)
UpdateLinkRequestTypeDef = TypedDict(
    "UpdateLinkRequestTypeDef",
    {
        "GlobalNetworkId": str,
        "LinkId": str,
        "Description": NotRequired[str],
        "Type": NotRequired[str],
        "Bandwidth": NotRequired[BandwidthTypeDef],
        "Provider": NotRequired[str],
    },
)


class CreateConnectPeerRequestTypeDef(TypedDict):
    ConnectAttachmentId: str
    PeerAddress: str
    CoreNetworkAddress: NotRequired[str]
    BgpOptions: NotRequired[BgpOptionsTypeDef]
    InsideCidrBlocks: NotRequired[Sequence[str]]
    Tags: NotRequired[Sequence[TagTypeDef]]
    ClientToken: NotRequired[str]
    SubnetArn: NotRequired[str]


ConnectPeerConfigurationTypeDef = TypedDict(
    "ConnectPeerConfigurationTypeDef",
    {
        "CoreNetworkAddress": NotRequired[str],
        "PeerAddress": NotRequired[str],
        "InsideCidrBlocks": NotRequired[list[str]],
        "Protocol": NotRequired[TunnelProtocolType],
        "BgpConfigurations": NotRequired[list[ConnectPeerBgpConfigurationTypeDef]],
    },
)


class NetworkTelemetryTypeDef(TypedDict):
    RegisteredGatewayArn: NotRequired[str]
    CoreNetworkId: NotRequired[str]
    AwsRegion: NotRequired[str]
    AccountId: NotRequired[str]
    ResourceType: NotRequired[str]
    ResourceId: NotRequired[str]
    ResourceArn: NotRequired[str]
    Address: NotRequired[str]
    Health: NotRequired[ConnectionHealthTypeDef]


class ContextChangeTypeDef(TypedDict):
    ChangeType: NotRequired[ContextChangeTypeType]
    Context: NotRequired[ContextEntryTypeDef]


class ListContextsResponseTypeDef(TypedDict):
    Contexts: list[ContextEntryTypeDef]
    VersionId: str
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class CoreNetworkChangeEventValuesTypeDef(TypedDict):
    EdgeLocation: NotRequired[str]
    PeerEdgeLocation: NotRequired[str]
    RoutingPolicyDirection: NotRequired[RoutingPolicyDirectionType]
    SegmentName: NotRequired[str]
    NetworkFunctionGroupName: NotRequired[str]
    AttachmentId: NotRequired[str]
    Cidr: NotRequired[str]
    RoutingPolicyAssociationDetails: NotRequired[list[RoutingPolicyAssociationDetailTypeDef]]


class CoreNetworkNetworkFunctionGroupTypeDef(TypedDict):
    Name: NotRequired[str]
    EdgeLocations: NotRequired[list[str]]
    Segments: NotRequired[ServiceInsertionSegmentsTypeDef]


class CoreNetworkPolicyTypeDef(TypedDict):
    CoreNetworkId: NotRequired[str]
    PolicyVersionId: NotRequired[int]
    Alias: NotRequired[CoreNetworkPolicyAliasType]
    Description: NotRequired[str]
    CreatedAt: NotRequired[datetime]
    ChangeSetState: NotRequired[ChangeSetStateType]
    PolicyErrors: NotRequired[list[CoreNetworkPolicyErrorTypeDef]]
    PolicyDocument: NotRequired[str]
    DryRunState: NotRequired[DryRunStateType]
    DryRunUpdatedAt: NotRequired[datetime]
    DryRunFailureReason: NotRequired[str]


class ListCoreNetworkPolicyVersionsResponseTypeDef(TypedDict):
    CoreNetworkPolicyVersions: list[CoreNetworkPolicyVersionTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class CoreNetworkRoutingInformationTypeDef(TypedDict):
    Prefix: NotRequired[str]
    NextHop: NotRequired[RoutingInformationNextHopTypeDef]
    LocalPreference: NotRequired[str]
    Med: NotRequired[str]
    AsPath: NotRequired[list[str]]
    Communities: NotRequired[list[str]]


class RouteTableIdentifierTypeDef(TypedDict):
    TransitGatewayRouteTableArn: NotRequired[str]
    CoreNetworkSegmentEdge: NotRequired[CoreNetworkSegmentEdgeIdentifierTypeDef]
    CoreNetworkNetworkFunctionGroup: NotRequired[CoreNetworkNetworkFunctionGroupIdentifierTypeDef]


class CreateConnectAttachmentRequestTypeDef(TypedDict):
    CoreNetworkId: str
    EdgeLocation: str
    TransportAttachmentId: str
    Options: ConnectAttachmentOptionsTypeDef
    RoutingPolicyLabel: NotRequired[str]
    NatGatewaySupport: NotRequired[NatGatewaySupportValueType]
    NatGatewayRules: NotRequired[Sequence[NatRuleRequestTypeDef]]
    Tags: NotRequired[Sequence[TagTypeDef]]
    ClientToken: NotRequired[str]


class CreateDirectConnectGatewayAttachmentRequestTypeDef(TypedDict):
    CoreNetworkId: str
    DirectConnectGatewayArn: str
    EdgeLocations: Sequence[str]
    RoutingPolicyLabel: NotRequired[str]
    NatGatewaySupport: NotRequired[NatGatewaySupportValueType]
    NatSystemRouteSupport: NotRequired[bool]
    NatGatewayRules: NotRequired[Sequence[NatRuleRequestTypeDef]]
    Tags: NotRequired[Sequence[TagTypeDef]]
    ClientToken: NotRequired[str]


class CreateSiteToSiteVpnAttachmentRequestTypeDef(TypedDict):
    CoreNetworkId: str
    VpnConnectionArn: str
    RoutingPolicyLabel: NotRequired[str]
    NatGatewaySupport: NotRequired[NatGatewaySupportValueType]
    NatSystemRouteSupport: NotRequired[bool]
    NatGatewayRules: NotRequired[Sequence[NatRuleRequestTypeDef]]
    Tags: NotRequired[Sequence[TagTypeDef]]
    ClientToken: NotRequired[str]


class UpdateAttachmentNatConfigurationRequestTypeDef(TypedDict):
    AttachmentId: str
    NatGatewaySupport: NotRequired[NatGatewaySupportValueType]
    NatSystemRouteSupport: NotRequired[bool]
    NatGatewayRules: NotRequired[Sequence[NatRuleRequestTypeDef]]
    ClientToken: NotRequired[str]


CreateDeviceRequestTypeDef = TypedDict(
    "CreateDeviceRequestTypeDef",
    {
        "GlobalNetworkId": str,
        "AWSLocation": NotRequired[AWSLocationTypeDef],
        "Description": NotRequired[str],
        "Type": NotRequired[str],
        "Vendor": NotRequired[str],
        "Model": NotRequired[str],
        "SerialNumber": NotRequired[str],
        "Location": NotRequired[LocationTypeDef],
        "SiteId": NotRequired[str],
        "Tags": NotRequired[Sequence[TagTypeDef]],
    },
)


class CreateSiteRequestTypeDef(TypedDict):
    GlobalNetworkId: str
    Description: NotRequired[str]
    Location: NotRequired[LocationTypeDef]
    Tags: NotRequired[Sequence[TagTypeDef]]


DeviceTypeDef = TypedDict(
    "DeviceTypeDef",
    {
        "DeviceId": NotRequired[str],
        "DeviceArn": NotRequired[str],
        "GlobalNetworkId": NotRequired[str],
        "AWSLocation": NotRequired[AWSLocationTypeDef],
        "Description": NotRequired[str],
        "Type": NotRequired[str],
        "Vendor": NotRequired[str],
        "Model": NotRequired[str],
        "SerialNumber": NotRequired[str],
        "Location": NotRequired[LocationTypeDef],
        "SiteId": NotRequired[str],
        "CreatedAt": NotRequired[datetime],
        "State": NotRequired[DeviceStateType],
        "Tags": NotRequired[list[TagTypeDef]],
    },
)


class SiteTypeDef(TypedDict):
    SiteId: NotRequired[str]
    SiteArn: NotRequired[str]
    GlobalNetworkId: NotRequired[str]
    Description: NotRequired[str]
    Location: NotRequired[LocationTypeDef]
    CreatedAt: NotRequired[datetime]
    State: NotRequired[SiteStateType]
    Tags: NotRequired[list[TagTypeDef]]


UpdateDeviceRequestTypeDef = TypedDict(
    "UpdateDeviceRequestTypeDef",
    {
        "GlobalNetworkId": str,
        "DeviceId": str,
        "AWSLocation": NotRequired[AWSLocationTypeDef],
        "Description": NotRequired[str],
        "Type": NotRequired[str],
        "Vendor": NotRequired[str],
        "Model": NotRequired[str],
        "SerialNumber": NotRequired[str],
        "Location": NotRequired[LocationTypeDef],
        "SiteId": NotRequired[str],
    },
)


class UpdateSiteRequestTypeDef(TypedDict):
    GlobalNetworkId: str
    SiteId: str
    Description: NotRequired[str]
    Location: NotRequired[LocationTypeDef]


class CreateVpcAttachmentRequestTypeDef(TypedDict):
    CoreNetworkId: str
    VpcArn: str
    SubnetArns: Sequence[str]
    Options: NotRequired[VpcOptionsTypeDef]
    RoutingPolicyLabel: NotRequired[str]
    NatGatewaySupport: NotRequired[NatGatewaySupportValueType]
    NatGatewayRules: NotRequired[Sequence[NatRuleRequestTypeDef]]
    Tags: NotRequired[Sequence[TagTypeDef]]
    ClientToken: NotRequired[str]


class UpdateVpcAttachmentRequestTypeDef(TypedDict):
    AttachmentId: str
    AddSubnetArns: NotRequired[Sequence[str]]
    RemoveSubnetArns: NotRequired[Sequence[str]]
    Options: NotRequired[VpcOptionsTypeDef]


class DescribeGlobalNetworksRequestPaginateTypeDef(TypedDict):
    GlobalNetworkIds: NotRequired[Sequence[str]]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class GetConnectPeerAssociationsRequestPaginateTypeDef(TypedDict):
    GlobalNetworkId: str
    ConnectPeerIds: NotRequired[Sequence[str]]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class GetConnectionsRequestPaginateTypeDef(TypedDict):
    GlobalNetworkId: str
    ConnectionIds: NotRequired[Sequence[str]]
    DeviceId: NotRequired[str]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class GetCoreNetworkChangeEventsRequestPaginateTypeDef(TypedDict):
    CoreNetworkId: str
    PolicyVersionId: int
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class GetCoreNetworkChangeSetRequestPaginateTypeDef(TypedDict):
    CoreNetworkId: str
    PolicyVersionId: int
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class GetCustomerGatewayAssociationsRequestPaginateTypeDef(TypedDict):
    GlobalNetworkId: str
    CustomerGatewayArns: NotRequired[Sequence[str]]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class GetDevicesRequestPaginateTypeDef(TypedDict):
    GlobalNetworkId: str
    DeviceIds: NotRequired[Sequence[str]]
    SiteId: NotRequired[str]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class GetLinkAssociationsRequestPaginateTypeDef(TypedDict):
    GlobalNetworkId: str
    DeviceId: NotRequired[str]
    LinkId: NotRequired[str]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


GetLinksRequestPaginateTypeDef = TypedDict(
    "GetLinksRequestPaginateTypeDef",
    {
        "GlobalNetworkId": str,
        "LinkIds": NotRequired[Sequence[str]],
        "SiteId": NotRequired[str],
        "Type": NotRequired[str],
        "Provider": NotRequired[str],
        "PaginationConfig": NotRequired[PaginatorConfigTypeDef],
    },
)


class GetNetworkResourceCountsRequestPaginateTypeDef(TypedDict):
    GlobalNetworkId: str
    ResourceType: NotRequired[str]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class GetNetworkResourceRelationshipsRequestPaginateTypeDef(TypedDict):
    GlobalNetworkId: str
    CoreNetworkId: NotRequired[str]
    RegisteredGatewayArn: NotRequired[str]
    AwsRegion: NotRequired[str]
    AccountId: NotRequired[str]
    ResourceType: NotRequired[str]
    ResourceArn: NotRequired[str]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class GetNetworkResourcesRequestPaginateTypeDef(TypedDict):
    GlobalNetworkId: str
    CoreNetworkId: NotRequired[str]
    RegisteredGatewayArn: NotRequired[str]
    AwsRegion: NotRequired[str]
    AccountId: NotRequired[str]
    ResourceType: NotRequired[str]
    ResourceArn: NotRequired[str]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class GetNetworkTelemetryRequestPaginateTypeDef(TypedDict):
    GlobalNetworkId: str
    CoreNetworkId: NotRequired[str]
    RegisteredGatewayArn: NotRequired[str]
    AwsRegion: NotRequired[str]
    AccountId: NotRequired[str]
    ResourceType: NotRequired[str]
    ResourceArn: NotRequired[str]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class GetSitesRequestPaginateTypeDef(TypedDict):
    GlobalNetworkId: str
    SiteIds: NotRequired[Sequence[str]]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class GetSseConnectRoutesRequestPaginateTypeDef(TypedDict):
    SseConnectId: str
    RegionName: str
    DestinationFilters: NotRequired[Mapping[str, Sequence[str]]]
    ExactCidrMatches: NotRequired[Sequence[str]]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class GetTransitGatewayConnectPeerAssociationsRequestPaginateTypeDef(TypedDict):
    GlobalNetworkId: str
    TransitGatewayConnectPeerArns: NotRequired[Sequence[str]]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class GetTransitGatewayRegistrationsRequestPaginateTypeDef(TypedDict):
    GlobalNetworkId: str
    TransitGatewayArns: NotRequired[Sequence[str]]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListAttachmentNatConfigurationsRequestPaginateTypeDef(TypedDict):
    CoreNetworkId: NotRequired[str]
    AttachmentId: NotRequired[str]
    Filters: NotRequired[Mapping[str, Sequence[str]]]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListAttachmentRoutingPolicyAssociationsRequestPaginateTypeDef(TypedDict):
    CoreNetworkId: str
    AttachmentId: NotRequired[str]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListAttachmentsRequestPaginateTypeDef(TypedDict):
    CoreNetworkId: NotRequired[str]
    AttachmentType: NotRequired[AttachmentTypeType]
    EdgeLocation: NotRequired[str]
    State: NotRequired[AttachmentStateType]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListConnectPeersRequestPaginateTypeDef(TypedDict):
    CoreNetworkId: NotRequired[str]
    ConnectAttachmentId: NotRequired[str]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListContextChangesRequestPaginateTypeDef(TypedDict):
    ContextStoreId: str
    FromVersionId: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListContextStoreAssociationsRequestPaginateTypeDef(TypedDict):
    ContextStoreId: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListContextStoresRequestPaginateTypeDef(TypedDict):
    GlobalNetworkId: NotRequired[str]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListContextsRequestPaginateTypeDef(TypedDict):
    ContextStoreId: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListCoreNetworkDryRunRoutesRequestPaginateTypeDef(TypedDict):
    CoreNetworkId: str
    EdgeLocation: str
    PolicyVersionId: int
    SegmentName: NotRequired[str]
    NetworkFunctionGroupName: NotRequired[str]
    ExactCidrMatches: NotRequired[Sequence[str]]
    LongestPrefixMatches: NotRequired[Sequence[str]]
    SubnetOfMatches: NotRequired[Sequence[str]]
    SupernetOfMatches: NotRequired[Sequence[str]]
    PrefixListIds: NotRequired[Sequence[str]]
    States: NotRequired[Sequence[RouteStateType]]
    Types: NotRequired[Sequence[RouteTypeType]]
    DestinationFilters: NotRequired[Mapping[str, Sequence[str]]]
    DryRunChangeStates: NotRequired[Sequence[DryRunChangeStateType]]
    IsOverlappingRoute: NotRequired[bool]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListCoreNetworkPolicyVersionsRequestPaginateTypeDef(TypedDict):
    CoreNetworkId: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListCoreNetworkPrefixListAssociationsRequestPaginateTypeDef(TypedDict):
    CoreNetworkId: str
    PrefixListArn: NotRequired[str]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListCoreNetworkRoutingInformationRequestPaginateTypeDef(TypedDict):
    CoreNetworkId: str
    SegmentName: str
    EdgeLocation: str
    NextHopFilters: NotRequired[Mapping[str, Sequence[str]]]
    ExactPrefixMatches: NotRequired[Sequence[str]]
    LongestPrefixMatches: NotRequired[Sequence[str]]
    SubnetOfMatches: NotRequired[Sequence[str]]
    SupernetOfMatches: NotRequired[Sequence[str]]
    LocalPreferenceMatches: NotRequired[Sequence[str]]
    ExactAsPathMatches: NotRequired[Sequence[str]]
    MedMatches: NotRequired[Sequence[str]]
    CommunityMatches: NotRequired[Sequence[str]]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListCoreNetworksRequestPaginateTypeDef(TypedDict):
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListNetworkScopePrincipalsRequestPaginateTypeDef(TypedDict):
    NetworkScopeId: str
    Principals: NotRequired[Sequence[str]]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListNetworkScopesRequestPaginateTypeDef(TypedDict):
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListPeeringsRequestPaginateTypeDef(TypedDict):
    CoreNetworkId: NotRequired[str]
    PeeringType: NotRequired[Literal["TRANSIT_GATEWAY"]]
    EdgeLocation: NotRequired[str]
    State: NotRequired[PeeringStateType]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListSSERegionsRequestPaginateTypeDef(TypedDict):
    SseVendor: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListSseConnectTransitGatewayAttachmentsRequestPaginateTypeDef(TypedDict):
    SseConnectId: NotRequired[str]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListSseConnectsRequestPaginateTypeDef(TypedDict):
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class GetNetworkResourceCountsResponseTypeDef(TypedDict):
    NetworkResourceCounts: list[NetworkResourceCountTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class GetNetworkResourceRelationshipsResponseTypeDef(TypedDict):
    Relationships: list[RelationshipTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class ListCoreNetworkPrefixListAssociationsResponseTypeDef(TypedDict):
    PrefixListAssociations: list[PrefixListAssociationTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class ViaTypeDef(TypedDict):
    NetworkFunctionGroups: NotRequired[list[NetworkFunctionGroupTypeDef]]
    WithEdgeOverrides: NotRequired[list[EdgeOverrideTypeDef]]


PathComponentTypeDef = TypedDict(
    "PathComponentTypeDef",
    {
        "Sequence": NotRequired[int],
        "Resource": NotRequired[NetworkResourceSummaryTypeDef],
        "DestinationCidrBlock": NotRequired[str],
    },
)
NetworkRouteTypeDef = TypedDict(
    "NetworkRouteTypeDef",
    {
        "DestinationCidrBlock": NotRequired[str],
        "Destinations": NotRequired[list[NetworkRouteDestinationTypeDef]],
        "PrefixListId": NotRequired[str],
        "State": NotRequired[RouteStateType],
        "Type": NotRequired[RouteTypeType],
        "IsOverlappingRoute": NotRequired[bool],
        "DryRunChangeState": NotRequired[DryRunChangeStateType],
    },
)


class NetworkScopeSummaryTypeDef(TypedDict):
    NetworkScopeId: str
    NetworkScopeArn: str
    Name: str
    AccessMode: NetworkScopeAccessModeType
    State: NetworkScopeStateType
    CreatedAt: datetime
    StateReason: NotRequired[NetworkScopeStateReasonTypeDef]


class NetworkScopeTypeDef(TypedDict):
    NetworkScopeId: str
    NetworkScopeArn: str
    Name: str
    AccessMode: NetworkScopeAccessModeType
    NetworkScopeRegions: list[str]
    State: NetworkScopeStateType
    CreatedAt: datetime
    StateReason: NotRequired[NetworkScopeStateReasonTypeDef]


class PeeringErrorTypeDef(TypedDict):
    Code: NotRequired[PeeringErrorCodeType]
    Message: NotRequired[str]
    ResourceArn: NotRequired[str]
    RequestId: NotRequired[str]
    MissingPermissionsContext: NotRequired[PermissionsErrorContextTypeDef]


class StartRouteAnalysisRequestTypeDef(TypedDict):
    GlobalNetworkId: str
    Source: RouteAnalysisEndpointOptionsSpecificationTypeDef
    Destination: RouteAnalysisEndpointOptionsSpecificationTypeDef
    IncludeReturnPath: NotRequired[bool]
    UseMiddleboxes: NotRequired[bool]


class SseConnectRouteDestinationTypeDef(TypedDict):
    SseDestination: NotRequired[SseRouteSseDestinationTypeDef]
    TransitGatewayDestination: NotRequired[SseRouteTransitGatewayDestinationTypeDef]
    CoreNetworkDestination: NotRequired[SseRouteCoreNetworkDestinationTypeDef]


class SseConnectTypeDef(TypedDict):
    SseConnectId: NotRequired[str]
    SseConnectArn: NotRequired[str]
    Description: NotRequired[str]
    SseRegions: NotRequired[list[SseConnectSseRegionTypeDef]]
    AttachmentRegions: NotRequired[list[SseConnectAttachmentRegionTypeDef]]
    SseVendor: NotRequired[str]
    State: NotRequired[SseConnectStateType]
    PartnerLinkStatus: NotRequired[SseConnectPartnerLinkStatusType]
    CreatedAt: NotRequired[datetime]
    UpdatedAt: NotRequired[datetime]
    Tags: NotRequired[list[TagTypeDef]]


class SseConnectTransitGatewayAttachmentTypeDef(TypedDict):
    SseConnectTransitGatewayAttachmentId: NotRequired[str]
    SseConnectTransitGatewayAttachmentArn: NotRequired[str]
    SseConnectId: NotRequired[str]
    OwnerAccountId: NotRequired[str]
    TransitGatewayArn: NotRequired[str]
    TransitGatewayAttachmentId: NotRequired[str]
    State: NotRequired[SseConnectTransitGatewayAttachmentStateType]
    StateReason: NotRequired[SseConnectTransitGatewayAttachmentStateReasonTypeDef]
    CreatedAt: NotRequired[datetime]
    UpdatedAt: NotRequired[datetime]
    Tags: NotRequired[list[TagTypeDef]]


class TransitGatewayRegistrationTypeDef(TypedDict):
    GlobalNetworkId: NotRequired[str]
    TransitGatewayArn: NotRequired[str]
    State: NotRequired[TransitGatewayRegistrationStateReasonTypeDef]


class ListOrganizationServiceAccessStatusResponseTypeDef(TypedDict):
    OrganizationStatus: OrganizationStatusTypeDef
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class StartOrganizationServiceAccessUpdateResponseTypeDef(TypedDict):
    OrganizationStatus: OrganizationStatusTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class ListNetworkScopePrincipalsResponseTypeDef(TypedDict):
    NetworkScopePrincipals: list[NetworkScopePrincipalTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class ListAttachmentNatConfigurationsResponseTypeDef(TypedDict):
    AttachmentNatConfigurations: list[AttachmentNatConfigurationTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class ListConnectPeersResponseTypeDef(TypedDict):
    ConnectPeers: list[ConnectPeerSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class CreateConnectionResponseTypeDef(TypedDict):
    Connection: ConnectionTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class DeleteConnectionResponseTypeDef(TypedDict):
    Connection: ConnectionTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class GetConnectionsResponseTypeDef(TypedDict):
    Connections: list[ConnectionTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class UpdateConnectionResponseTypeDef(TypedDict):
    Connection: ConnectionTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class CreateContextStoreResponseTypeDef(TypedDict):
    ContextStore: ContextStoreTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class DeleteContextStoreResponseTypeDef(TypedDict):
    ContextStore: ContextStoreTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class GetContextStoreResponseTypeDef(TypedDict):
    ContextStore: ContextStoreTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class ListContextStoresResponseTypeDef(TypedDict):
    ContextStores: list[ContextStoreTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class UpdateContextStoreResponseTypeDef(TypedDict):
    ContextStore: ContextStoreTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class ListCoreNetworksResponseTypeDef(TypedDict):
    CoreNetworks: list[CoreNetworkSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class CreateGlobalNetworkResponseTypeDef(TypedDict):
    GlobalNetwork: GlobalNetworkTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class DeleteGlobalNetworkResponseTypeDef(TypedDict):
    GlobalNetwork: GlobalNetworkTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class DescribeGlobalNetworksResponseTypeDef(TypedDict):
    GlobalNetworks: list[GlobalNetworkTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class UpdateGlobalNetworkResponseTypeDef(TypedDict):
    GlobalNetwork: GlobalNetworkTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class GetNetworkResourcesResponseTypeDef(TypedDict):
    NetworkResources: list[NetworkResourceTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class AttachmentTypeDef(TypedDict):
    CoreNetworkId: NotRequired[str]
    CoreNetworkArn: NotRequired[str]
    AttachmentId: NotRequired[str]
    OwnerAccountId: NotRequired[str]
    AttachmentType: NotRequired[AttachmentTypeType]
    State: NotRequired[AttachmentStateType]
    EdgeLocation: NotRequired[str]
    EdgeLocations: NotRequired[list[str]]
    ResourceArn: NotRequired[str]
    AttachmentPolicyRuleNumber: NotRequired[int]
    SegmentName: NotRequired[str]
    NetworkFunctionGroupName: NotRequired[str]
    NatGatewaySupport: NotRequired[NatGatewaySupportStateType]
    NatSystemRouteSupport: NotRequired[bool]
    Tags: NotRequired[list[TagTypeDef]]
    ProposedSegmentChange: NotRequired[ProposedSegmentChangeTypeDef]
    ProposedNetworkFunctionGroupChange: NotRequired[ProposedNetworkFunctionGroupChangeTypeDef]
    CreatedAt: NotRequired[datetime]
    UpdatedAt: NotRequired[datetime]
    LastModificationErrors: NotRequired[list[AttachmentErrorTypeDef]]


class CreateLinkResponseTypeDef(TypedDict):
    Link: LinkTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class DeleteLinkResponseTypeDef(TypedDict):
    Link: LinkTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class GetLinksResponseTypeDef(TypedDict):
    Links: list[LinkTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class UpdateLinkResponseTypeDef(TypedDict):
    Link: LinkTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class ConnectPeerTypeDef(TypedDict):
    CoreNetworkId: NotRequired[str]
    ConnectAttachmentId: NotRequired[str]
    ConnectPeerId: NotRequired[str]
    EdgeLocation: NotRequired[str]
    State: NotRequired[ConnectPeerStateType]
    CreatedAt: NotRequired[datetime]
    Configuration: NotRequired[ConnectPeerConfigurationTypeDef]
    Tags: NotRequired[list[TagTypeDef]]
    SubnetArn: NotRequired[str]
    LastModificationErrors: NotRequired[list[ConnectPeerErrorTypeDef]]


class GetNetworkTelemetryResponseTypeDef(TypedDict):
    NetworkTelemetry: list[NetworkTelemetryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class ListContextChangesResponseTypeDef(TypedDict):
    ContextChanges: list[ContextChangeTypeDef]
    FromVersionId: str
    ToVersionId: str
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


CoreNetworkChangeEventTypeDef = TypedDict(
    "CoreNetworkChangeEventTypeDef",
    {
        "Type": NotRequired[ChangeTypeType],
        "Action": NotRequired[ChangeActionType],
        "IdentifierPath": NotRequired[str],
        "EventTime": NotRequired[datetime],
        "Status": NotRequired[ChangeStatusType],
        "Values": NotRequired[CoreNetworkChangeEventValuesTypeDef],
    },
)


class CoreNetworkTypeDef(TypedDict):
    GlobalNetworkId: NotRequired[str]
    CoreNetworkId: NotRequired[str]
    CoreNetworkArn: NotRequired[str]
    Description: NotRequired[str]
    CreatedAt: NotRequired[datetime]
    State: NotRequired[CoreNetworkStateType]
    Segments: NotRequired[list[CoreNetworkSegmentTypeDef]]
    NetworkFunctionGroups: NotRequired[list[CoreNetworkNetworkFunctionGroupTypeDef]]
    Edges: NotRequired[list[CoreNetworkEdgeTypeDef]]
    Tags: NotRequired[list[TagTypeDef]]


class DeleteCoreNetworkPolicyVersionResponseTypeDef(TypedDict):
    CoreNetworkPolicy: CoreNetworkPolicyTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class GetCoreNetworkPolicyResponseTypeDef(TypedDict):
    CoreNetworkPolicy: CoreNetworkPolicyTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class PutCoreNetworkPolicyResponseTypeDef(TypedDict):
    CoreNetworkPolicy: CoreNetworkPolicyTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class RestoreCoreNetworkPolicyVersionResponseTypeDef(TypedDict):
    CoreNetworkPolicy: CoreNetworkPolicyTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class ListCoreNetworkRoutingInformationResponseTypeDef(TypedDict):
    CoreNetworkRoutingInformation: list[CoreNetworkRoutingInformationTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class GetNetworkRoutesRequestPaginateTypeDef(TypedDict):
    GlobalNetworkId: str
    RouteTableIdentifier: RouteTableIdentifierTypeDef
    ExactCidrMatches: NotRequired[Sequence[str]]
    LongestPrefixMatches: NotRequired[Sequence[str]]
    SubnetOfMatches: NotRequired[Sequence[str]]
    SupernetOfMatches: NotRequired[Sequence[str]]
    PrefixListIds: NotRequired[Sequence[str]]
    States: NotRequired[Sequence[RouteStateType]]
    Types: NotRequired[Sequence[RouteTypeType]]
    DestinationFilters: NotRequired[Mapping[str, Sequence[str]]]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class GetNetworkRoutesRequestTypeDef(TypedDict):
    GlobalNetworkId: str
    RouteTableIdentifier: RouteTableIdentifierTypeDef
    ExactCidrMatches: NotRequired[Sequence[str]]
    LongestPrefixMatches: NotRequired[Sequence[str]]
    SubnetOfMatches: NotRequired[Sequence[str]]
    SupernetOfMatches: NotRequired[Sequence[str]]
    PrefixListIds: NotRequired[Sequence[str]]
    States: NotRequired[Sequence[RouteStateType]]
    Types: NotRequired[Sequence[RouteTypeType]]
    DestinationFilters: NotRequired[Mapping[str, Sequence[str]]]
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class CreateDeviceResponseTypeDef(TypedDict):
    Device: DeviceTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class DeleteDeviceResponseTypeDef(TypedDict):
    Device: DeviceTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class GetDevicesResponseTypeDef(TypedDict):
    Devices: list[DeviceTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class UpdateDeviceResponseTypeDef(TypedDict):
    Device: DeviceTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class CreateSiteResponseTypeDef(TypedDict):
    Site: SiteTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class DeleteSiteResponseTypeDef(TypedDict):
    Site: SiteTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class GetSitesResponseTypeDef(TypedDict):
    Sites: list[SiteTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class UpdateSiteResponseTypeDef(TypedDict):
    Site: SiteTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class ServiceInsertionActionTypeDef(TypedDict):
    Action: NotRequired[SegmentActionServiceInsertionType]
    Mode: NotRequired[SendViaModeType]
    WhenSentTo: NotRequired[WhenSentToTypeDef]
    Via: NotRequired[ViaTypeDef]


class RouteAnalysisPathTypeDef(TypedDict):
    CompletionStatus: NotRequired[RouteAnalysisCompletionTypeDef]
    Path: NotRequired[list[PathComponentTypeDef]]


class GetNetworkRoutesResponseTypeDef(TypedDict):
    RouteTableArn: str
    CoreNetworkSegmentEdge: CoreNetworkSegmentEdgeIdentifierTypeDef
    CoreNetworkNetworkFunctionGroup: CoreNetworkNetworkFunctionGroupIdentifierTypeDef
    RouteTableType: RouteTableTypeType
    RouteTableTimestamp: datetime
    NetworkRoutes: list[NetworkRouteTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class ListCoreNetworkDryRunRoutesResponseTypeDef(TypedDict):
    NetworkRoutes: list[NetworkRouteTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class ListNetworkScopesResponseTypeDef(TypedDict):
    NetworkScopes: list[NetworkScopeSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class CreateNetworkScopeResponseTypeDef(TypedDict):
    NetworkScope: NetworkScopeTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class DeleteNetworkScopeResponseTypeDef(TypedDict):
    NetworkScope: NetworkScopeTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class GetNetworkScopeResponseTypeDef(TypedDict):
    NetworkScope: NetworkScopeTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateNetworkScopeResponseTypeDef(TypedDict):
    NetworkScope: NetworkScopeTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class PeeringTypeDef(TypedDict):
    CoreNetworkId: NotRequired[str]
    CoreNetworkArn: NotRequired[str]
    PeeringId: NotRequired[str]
    OwnerAccountId: NotRequired[str]
    PeeringType: NotRequired[Literal["TRANSIT_GATEWAY"]]
    State: NotRequired[PeeringStateType]
    EdgeLocation: NotRequired[str]
    ResourceArn: NotRequired[str]
    Tags: NotRequired[list[TagTypeDef]]
    CreatedAt: NotRequired[datetime]
    LastModificationErrors: NotRequired[list[PeeringErrorTypeDef]]


class SseConnectRouteTypeDef(TypedDict):
    DestinationCidrBlock: NotRequired[str]
    Destinations: NotRequired[list[SseConnectRouteDestinationTypeDef]]
    Source: NotRequired[SseConnectRouteSourceType]


class CreateSseConnectResponseTypeDef(TypedDict):
    SseConnect: SseConnectTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class DeleteSseConnectResponseTypeDef(TypedDict):
    SseConnect: SseConnectTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class GetSseConnectResponseTypeDef(TypedDict):
    SseConnect: SseConnectTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class ListSseConnectsResponseTypeDef(TypedDict):
    SseConnects: list[SseConnectTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class UpdateSseConnectResponseTypeDef(TypedDict):
    SseConnect: SseConnectTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class CreateSseConnectTransitGatewayAttachmentResponseTypeDef(TypedDict):
    SseConnectTransitGatewayAttachment: SseConnectTransitGatewayAttachmentTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class DeleteSseConnectTransitGatewayAttachmentResponseTypeDef(TypedDict):
    SseConnectTransitGatewayAttachment: SseConnectTransitGatewayAttachmentTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class GetSseConnectTransitGatewayAttachmentResponseTypeDef(TypedDict):
    SseConnectTransitGatewayAttachment: SseConnectTransitGatewayAttachmentTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class ListSseConnectTransitGatewayAttachmentsResponseTypeDef(TypedDict):
    SseConnectTransitGatewayAttachments: list[SseConnectTransitGatewayAttachmentTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class DeregisterTransitGatewayResponseTypeDef(TypedDict):
    TransitGatewayRegistration: TransitGatewayRegistrationTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class GetTransitGatewayRegistrationsResponseTypeDef(TypedDict):
    TransitGatewayRegistrations: list[TransitGatewayRegistrationTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class RegisterTransitGatewayResponseTypeDef(TypedDict):
    TransitGatewayRegistration: TransitGatewayRegistrationTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class AcceptAttachmentResponseTypeDef(TypedDict):
    Attachment: AttachmentTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class ConnectAttachmentTypeDef(TypedDict):
    Attachment: NotRequired[AttachmentTypeDef]
    TransportAttachmentId: NotRequired[str]
    Options: NotRequired[ConnectAttachmentOptionsTypeDef]


class DeleteAttachmentResponseTypeDef(TypedDict):
    Attachment: AttachmentTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class DirectConnectGatewayAttachmentTypeDef(TypedDict):
    Attachment: NotRequired[AttachmentTypeDef]
    DirectConnectGatewayArn: NotRequired[str]


class ListAttachmentsResponseTypeDef(TypedDict):
    Attachments: list[AttachmentTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class RejectAttachmentResponseTypeDef(TypedDict):
    Attachment: AttachmentTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class SiteToSiteVpnAttachmentTypeDef(TypedDict):
    Attachment: NotRequired[AttachmentTypeDef]
    VpnConnectionArn: NotRequired[str]


class SseConnectAttachmentTypeDef(TypedDict):
    Attachment: NotRequired[AttachmentTypeDef]
    SseConnectArn: NotRequired[str]


class TransitGatewayRouteTableAttachmentTypeDef(TypedDict):
    Attachment: NotRequired[AttachmentTypeDef]
    PeeringId: NotRequired[str]
    TransitGatewayRouteTableArn: NotRequired[str]


class VpcAttachmentTypeDef(TypedDict):
    Attachment: NotRequired[AttachmentTypeDef]
    SubnetArns: NotRequired[list[str]]
    Options: NotRequired[VpcOptionsTypeDef]


class CreateConnectPeerResponseTypeDef(TypedDict):
    ConnectPeer: ConnectPeerTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class DeleteConnectPeerResponseTypeDef(TypedDict):
    ConnectPeer: ConnectPeerTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class GetConnectPeerResponseTypeDef(TypedDict):
    ConnectPeer: ConnectPeerTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class GetCoreNetworkChangeEventsResponseTypeDef(TypedDict):
    CoreNetworkChangeEvents: list[CoreNetworkChangeEventTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class CreateCoreNetworkResponseTypeDef(TypedDict):
    CoreNetwork: CoreNetworkTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class DeleteCoreNetworkResponseTypeDef(TypedDict):
    CoreNetwork: CoreNetworkTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class GetCoreNetworkResponseTypeDef(TypedDict):
    CoreNetwork: CoreNetworkTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateCoreNetworkResponseTypeDef(TypedDict):
    CoreNetwork: CoreNetworkTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class CoreNetworkChangeValuesTypeDef(TypedDict):
    SegmentName: NotRequired[str]
    NetworkFunctionGroupName: NotRequired[str]
    EdgeLocations: NotRequired[list[str]]
    Asn: NotRequired[int]
    Cidr: NotRequired[str]
    DestinationIdentifier: NotRequired[str]
    InsideCidrBlocks: NotRequired[list[str]]
    SharedSegments: NotRequired[list[str]]
    ServiceInsertionActions: NotRequired[list[ServiceInsertionActionTypeDef]]
    VpnEcmpSupport: NotRequired[bool]
    DnsSupport: NotRequired[bool]
    SecurityGroupReferencingSupport: NotRequired[bool]
    RoutingPolicyDirection: NotRequired[RoutingPolicyDirectionType]
    RoutingPolicy: NotRequired[str]
    PeerEdgeLocations: NotRequired[list[str]]
    AttachmentId: NotRequired[str]
    RoutingPolicyAssociationDetails: NotRequired[list[RoutingPolicyAssociationDetailTypeDef]]
    MultipathResilience: NotRequired[MultipathResilienceChangeValuesTypeDef]


class RouteAnalysisTypeDef(TypedDict):
    GlobalNetworkId: NotRequired[str]
    OwnerAccountId: NotRequired[str]
    RouteAnalysisId: NotRequired[str]
    StartTimestamp: NotRequired[datetime]
    Status: NotRequired[RouteAnalysisStatusType]
    Source: NotRequired[RouteAnalysisEndpointOptionsTypeDef]
    Destination: NotRequired[RouteAnalysisEndpointOptionsTypeDef]
    IncludeReturnPath: NotRequired[bool]
    UseMiddleboxes: NotRequired[bool]
    ForwardPath: NotRequired[RouteAnalysisPathTypeDef]
    ReturnPath: NotRequired[RouteAnalysisPathTypeDef]


class DeletePeeringResponseTypeDef(TypedDict):
    Peering: PeeringTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class ListPeeringsResponseTypeDef(TypedDict):
    Peerings: list[PeeringTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class TransitGatewayPeeringTypeDef(TypedDict):
    Peering: NotRequired[PeeringTypeDef]
    TransitGatewayArn: NotRequired[str]
    TransitGatewayPeeringAttachmentId: NotRequired[str]


class GetSseConnectRoutesResponseTypeDef(TypedDict):
    Routes: list[SseConnectRouteTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class CreateConnectAttachmentResponseTypeDef(TypedDict):
    ConnectAttachment: ConnectAttachmentTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class GetConnectAttachmentResponseTypeDef(TypedDict):
    ConnectAttachment: ConnectAttachmentTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class CreateDirectConnectGatewayAttachmentResponseTypeDef(TypedDict):
    DirectConnectGatewayAttachment: DirectConnectGatewayAttachmentTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class GetDirectConnectGatewayAttachmentResponseTypeDef(TypedDict):
    DirectConnectGatewayAttachment: DirectConnectGatewayAttachmentTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateDirectConnectGatewayAttachmentResponseTypeDef(TypedDict):
    DirectConnectGatewayAttachment: DirectConnectGatewayAttachmentTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class CreateSiteToSiteVpnAttachmentResponseTypeDef(TypedDict):
    SiteToSiteVpnAttachment: SiteToSiteVpnAttachmentTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class GetSiteToSiteVpnAttachmentResponseTypeDef(TypedDict):
    SiteToSiteVpnAttachment: SiteToSiteVpnAttachmentTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class CreateSseConnectAttachmentResponseTypeDef(TypedDict):
    SseConnectAttachment: SseConnectAttachmentTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class GetSseConnectAttachmentResponseTypeDef(TypedDict):
    SseConnectAttachment: SseConnectAttachmentTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class CreateTransitGatewayRouteTableAttachmentResponseTypeDef(TypedDict):
    TransitGatewayRouteTableAttachment: TransitGatewayRouteTableAttachmentTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class GetTransitGatewayRouteTableAttachmentResponseTypeDef(TypedDict):
    TransitGatewayRouteTableAttachment: TransitGatewayRouteTableAttachmentTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class CreateVpcAttachmentResponseTypeDef(TypedDict):
    VpcAttachment: VpcAttachmentTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class GetVpcAttachmentResponseTypeDef(TypedDict):
    VpcAttachment: VpcAttachmentTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateVpcAttachmentResponseTypeDef(TypedDict):
    VpcAttachment: VpcAttachmentTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


CoreNetworkChangeTypeDef = TypedDict(
    "CoreNetworkChangeTypeDef",
    {
        "Type": NotRequired[ChangeTypeType],
        "Action": NotRequired[ChangeActionType],
        "Identifier": NotRequired[str],
        "PreviousValues": NotRequired[CoreNetworkChangeValuesTypeDef],
        "NewValues": NotRequired[CoreNetworkChangeValuesTypeDef],
        "IdentifierPath": NotRequired[str],
    },
)


class GetRouteAnalysisResponseTypeDef(TypedDict):
    RouteAnalysis: RouteAnalysisTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class StartRouteAnalysisResponseTypeDef(TypedDict):
    RouteAnalysis: RouteAnalysisTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class CreateTransitGatewayPeeringResponseTypeDef(TypedDict):
    TransitGatewayPeering: TransitGatewayPeeringTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class GetTransitGatewayPeeringResponseTypeDef(TypedDict):
    TransitGatewayPeering: TransitGatewayPeeringTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class GetCoreNetworkChangeSetResponseTypeDef(TypedDict):
    CoreNetworkChanges: list[CoreNetworkChangeTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]
