"""
Type annotations for rtbfabric service Client.

[Documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_rtbfabric/client/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from aiobotocore.session import get_session
    from types_aiobotocore_rtbfabric.client import RTBFabricClient

    session = get_session()
    async with session.create_client("rtbfabric") as client:
        client: RTBFabricClient
    ```
"""

from __future__ import annotations

import sys
from collections.abc import Mapping
from types import TracebackType
from typing import Any, overload

from aiobotocore.client import AioBaseClient
from botocore.client import ClientMeta
from botocore.errorfactory import BaseClientExceptions
from botocore.exceptions import ClientError as BotocoreClientError

from .paginator import (
    ListAvailableModulesPaginator,
    ListAvailableModuleVersionsPaginator,
    ListCertificateAssociationsPaginator,
    ListLinkRoutingRulesPaginator,
    ListLinksPaginator,
    ListRequesterGatewaysPaginator,
    ListResponderGatewaysPaginator,
    ListUpdatesPaginator,
)
from .type_defs import (
    AcceptLinkRequestTypeDef,
    AcceptLinkResponseTypeDef,
    AssociateCertificateRequestTypeDef,
    AssociateCertificateResponseTypeDef,
    CreateInboundExternalLinkRequestTypeDef,
    CreateInboundExternalLinkResponseTypeDef,
    CreateLinkRequestTypeDef,
    CreateLinkResponseTypeDef,
    CreateLinkRoutingRuleRequestTypeDef,
    CreateLinkRoutingRuleResponseTypeDef,
    CreateOutboundExternalLinkRequestTypeDef,
    CreateOutboundExternalLinkResponseTypeDef,
    CreateRequesterGatewayRequestTypeDef,
    CreateRequesterGatewayResponseTypeDef,
    CreateResponderGatewayRequestTypeDef,
    CreateResponderGatewayResponseTypeDef,
    DeleteInboundExternalLinkRequestTypeDef,
    DeleteInboundExternalLinkResponseTypeDef,
    DeleteLinkRequestTypeDef,
    DeleteLinkResponseTypeDef,
    DeleteLinkRoutingRuleRequestTypeDef,
    DeleteLinkRoutingRuleResponseTypeDef,
    DeleteOutboundExternalLinkRequestTypeDef,
    DeleteOutboundExternalLinkResponseTypeDef,
    DeleteRequesterGatewayRequestTypeDef,
    DeleteRequesterGatewayResponseTypeDef,
    DeleteResponderGatewayRequestTypeDef,
    DeleteResponderGatewayResponseTypeDef,
    DisassociateCertificateRequestTypeDef,
    DisassociateCertificateResponseTypeDef,
    GetAvailableModuleRequestTypeDef,
    GetAvailableModuleResponseTypeDef,
    GetAvailableModuleVersionRequestTypeDef,
    GetAvailableModuleVersionResponseTypeDef,
    GetCertificateAssociationRequestTypeDef,
    GetCertificateAssociationResponseTypeDef,
    GetInboundExternalLinkRequestTypeDef,
    GetInboundExternalLinkResponseTypeDef,
    GetLinkRequestTypeDef,
    GetLinkResponseTypeDef,
    GetLinkRoutingRuleRequestTypeDef,
    GetLinkRoutingRuleResponseTypeDef,
    GetOutboundExternalLinkRequestTypeDef,
    GetOutboundExternalLinkResponseTypeDef,
    GetRequesterGatewayRequestTypeDef,
    GetRequesterGatewayResponseTypeDef,
    GetResponderGatewayRequestTypeDef,
    GetResponderGatewayResponseTypeDef,
    GetUpdateRequestTypeDef,
    GetUpdateResponseTypeDef,
    ListAvailableModulesRequestTypeDef,
    ListAvailableModulesResponseTypeDef,
    ListAvailableModuleVersionsRequestTypeDef,
    ListAvailableModuleVersionsResponseTypeDef,
    ListCertificateAssociationsRequestTypeDef,
    ListCertificateAssociationsResponseTypeDef,
    ListLinkRoutingRulesRequestTypeDef,
    ListLinkRoutingRulesResponseTypeDef,
    ListLinksRequestTypeDef,
    ListLinksResponseTypeDef,
    ListRequesterGatewaysRequestTypeDef,
    ListRequesterGatewaysResponseTypeDef,
    ListResponderGatewaysRequestTypeDef,
    ListResponderGatewaysResponseTypeDef,
    ListTagsForResourceRequestTypeDef,
    ListTagsForResourceResponseTypeDef,
    ListUpdatesRequestTypeDef,
    ListUpdatesResponseTypeDef,
    PutLinkFlowsRequestTypeDef,
    PutLinkFlowsResponseTypeDef,
    RejectLinkRequestTypeDef,
    RejectLinkResponseTypeDef,
    TagResourceRequestTypeDef,
    UntagResourceRequestTypeDef,
    UpdateLinkModuleFlowRequestTypeDef,
    UpdateLinkModuleFlowResponseTypeDef,
    UpdateLinkRequestTypeDef,
    UpdateLinkResponseTypeDef,
    UpdateLinkRoutingRuleRequestTypeDef,
    UpdateLinkRoutingRuleResponseTypeDef,
    UpdateRequesterGatewayRequestTypeDef,
    UpdateRequesterGatewayResponseTypeDef,
    UpdateResponderGatewayRequestTypeDef,
    UpdateResponderGatewayResponseTypeDef,
)
from .waiter import (
    CertificateAssociatedWaiter,
    CertificateDisassociatedWaiter,
    InboundExternalLinkActiveWaiter,
    InboundExternalLinkDeletedWaiter,
    LinkAcceptedWaiter,
    LinkActiveWaiter,
    LinkDeletedWaiter,
    LinkRoutingRuleActiveWaiter,
    LinkRoutingRuleDeletedWaiter,
    OutboundExternalLinkActiveWaiter,
    OutboundExternalLinkDeletedWaiter,
    RequesterGatewayActiveWaiter,
    RequesterGatewayDeletedWaiter,
    ResponderGatewayActiveWaiter,
    ResponderGatewayDeletedWaiter,
)

if sys.version_info >= (3, 12):
    from typing import Literal, Self, Unpack
else:
    from typing_extensions import Literal, Self, Unpack


__all__ = ("RTBFabricClient",)


class Exceptions(BaseClientExceptions):
    AccessDeniedException: type[BotocoreClientError]
    ClientError: type[BotocoreClientError]
    ConflictException: type[BotocoreClientError]
    InternalServerException: type[BotocoreClientError]
    ResourceNotFoundException: type[BotocoreClientError]
    ServiceQuotaExceededException: type[BotocoreClientError]
    ThrottlingException: type[BotocoreClientError]
    ValidationException: type[BotocoreClientError]


class RTBFabricClient(AioBaseClient):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/rtbfabric.html#RTBFabric.Client)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_rtbfabric/client/)
    """

    meta: ClientMeta

    @property
    def exceptions(self) -> Exceptions:
        """
        RTBFabricClient exceptions.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/rtbfabric.html#RTBFabric.Client)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_rtbfabric/client/#exceptions)
        """

    def can_paginate(self, operation_name: str) -> bool:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/rtbfabric/client/can_paginate.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_rtbfabric/client/#can_paginate)
        """

    async def generate_presigned_url(
        self,
        ClientMethod: str,
        Params: Mapping[str, Any] = ...,
        ExpiresIn: int = 3600,
        HttpMethod: str = ...,
    ) -> str:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/rtbfabric/client/generate_presigned_url.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_rtbfabric/client/#generate_presigned_url)
        """

    async def accept_link(
        self, **kwargs: Unpack[AcceptLinkRequestTypeDef]
    ) -> AcceptLinkResponseTypeDef:
        """
        Accepts a link request between gateways.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/rtbfabric/client/accept_link.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_rtbfabric/client/#accept_link)
        """

    async def associate_certificate(
        self, **kwargs: Unpack[AssociateCertificateRequestTypeDef]
    ) -> AssociateCertificateResponseTypeDef:
        """
        Associates an ACM certificate with a responder gateway.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/rtbfabric/client/associate_certificate.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_rtbfabric/client/#associate_certificate)
        """

    async def create_inbound_external_link(
        self, **kwargs: Unpack[CreateInboundExternalLinkRequestTypeDef]
    ) -> CreateInboundExternalLinkResponseTypeDef:
        """
        Creates an inbound external link.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/rtbfabric/client/create_inbound_external_link.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_rtbfabric/client/#create_inbound_external_link)
        """

    async def create_link(
        self, **kwargs: Unpack[CreateLinkRequestTypeDef]
    ) -> CreateLinkResponseTypeDef:
        """
        Creates a new link between gateways.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/rtbfabric/client/create_link.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_rtbfabric/client/#create_link)
        """

    async def create_link_routing_rule(
        self, **kwargs: Unpack[CreateLinkRoutingRuleRequestTypeDef]
    ) -> CreateLinkRoutingRuleResponseTypeDef:
        """
        Creates a routing rule for a link.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/rtbfabric/client/create_link_routing_rule.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_rtbfabric/client/#create_link_routing_rule)
        """

    async def create_outbound_external_link(
        self, **kwargs: Unpack[CreateOutboundExternalLinkRequestTypeDef]
    ) -> CreateOutboundExternalLinkResponseTypeDef:
        """
        Creates an outbound external link.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/rtbfabric/client/create_outbound_external_link.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_rtbfabric/client/#create_outbound_external_link)
        """

    async def create_requester_gateway(
        self, **kwargs: Unpack[CreateRequesterGatewayRequestTypeDef]
    ) -> CreateRequesterGatewayResponseTypeDef:
        """
        Creates a requester gateway.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/rtbfabric/client/create_requester_gateway.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_rtbfabric/client/#create_requester_gateway)
        """

    async def create_responder_gateway(
        self, **kwargs: Unpack[CreateResponderGatewayRequestTypeDef]
    ) -> CreateResponderGatewayResponseTypeDef:
        """
        Creates a responder gateway.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/rtbfabric/client/create_responder_gateway.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_rtbfabric/client/#create_responder_gateway)
        """

    async def delete_inbound_external_link(
        self, **kwargs: Unpack[DeleteInboundExternalLinkRequestTypeDef]
    ) -> DeleteInboundExternalLinkResponseTypeDef:
        """
        Deletes an inbound external link.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/rtbfabric/client/delete_inbound_external_link.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_rtbfabric/client/#delete_inbound_external_link)
        """

    async def delete_link(
        self, **kwargs: Unpack[DeleteLinkRequestTypeDef]
    ) -> DeleteLinkResponseTypeDef:
        """
        Deletes a link between gateways.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/rtbfabric/client/delete_link.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_rtbfabric/client/#delete_link)
        """

    async def delete_link_routing_rule(
        self, **kwargs: Unpack[DeleteLinkRoutingRuleRequestTypeDef]
    ) -> DeleteLinkRoutingRuleResponseTypeDef:
        """
        Deletes a routing rule from a link.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/rtbfabric/client/delete_link_routing_rule.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_rtbfabric/client/#delete_link_routing_rule)
        """

    async def delete_outbound_external_link(
        self, **kwargs: Unpack[DeleteOutboundExternalLinkRequestTypeDef]
    ) -> DeleteOutboundExternalLinkResponseTypeDef:
        """
        Deletes an outbound external link.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/rtbfabric/client/delete_outbound_external_link.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_rtbfabric/client/#delete_outbound_external_link)
        """

    async def delete_requester_gateway(
        self, **kwargs: Unpack[DeleteRequesterGatewayRequestTypeDef]
    ) -> DeleteRequesterGatewayResponseTypeDef:
        """
        Deletes a requester gateway.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/rtbfabric/client/delete_requester_gateway.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_rtbfabric/client/#delete_requester_gateway)
        """

    async def delete_responder_gateway(
        self, **kwargs: Unpack[DeleteResponderGatewayRequestTypeDef]
    ) -> DeleteResponderGatewayResponseTypeDef:
        """
        Deletes a responder gateway.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/rtbfabric/client/delete_responder_gateway.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_rtbfabric/client/#delete_responder_gateway)
        """

    async def disassociate_certificate(
        self, **kwargs: Unpack[DisassociateCertificateRequestTypeDef]
    ) -> DisassociateCertificateResponseTypeDef:
        """
        Removes a certificate association from a responder gateway.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/rtbfabric/client/disassociate_certificate.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_rtbfabric/client/#disassociate_certificate)
        """

    async def get_available_module(
        self, **kwargs: Unpack[GetAvailableModuleRequestTypeDef]
    ) -> GetAvailableModuleResponseTypeDef:
        """
        Returns a module that you can attach.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/rtbfabric/client/get_available_module.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_rtbfabric/client/#get_available_module)
        """

    async def get_available_module_version(
        self, **kwargs: Unpack[GetAvailableModuleVersionRequestTypeDef]
    ) -> GetAvailableModuleVersionResponseTypeDef:
        """
        Returns an ACTIVE or DEPRECATED version of a module that you can attach.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/rtbfabric/client/get_available_module_version.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_rtbfabric/client/#get_available_module_version)
        """

    async def get_certificate_association(
        self, **kwargs: Unpack[GetCertificateAssociationRequestTypeDef]
    ) -> GetCertificateAssociationResponseTypeDef:
        """
        Retrieves the details of a certificate association with a responder gateway.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/rtbfabric/client/get_certificate_association.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_rtbfabric/client/#get_certificate_association)
        """

    async def get_inbound_external_link(
        self, **kwargs: Unpack[GetInboundExternalLinkRequestTypeDef]
    ) -> GetInboundExternalLinkResponseTypeDef:
        """
        Retrieves information about an inbound external link.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/rtbfabric/client/get_inbound_external_link.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_rtbfabric/client/#get_inbound_external_link)
        """

    async def get_link(self, **kwargs: Unpack[GetLinkRequestTypeDef]) -> GetLinkResponseTypeDef:
        """
        Retrieves information about a link between gateways.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/rtbfabric/client/get_link.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_rtbfabric/client/#get_link)
        """

    async def get_link_routing_rule(
        self, **kwargs: Unpack[GetLinkRoutingRuleRequestTypeDef]
    ) -> GetLinkRoutingRuleResponseTypeDef:
        """
        Retrieves the details of a routing rule for a link.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/rtbfabric/client/get_link_routing_rule.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_rtbfabric/client/#get_link_routing_rule)
        """

    async def get_outbound_external_link(
        self, **kwargs: Unpack[GetOutboundExternalLinkRequestTypeDef]
    ) -> GetOutboundExternalLinkResponseTypeDef:
        """
        Retrieves information about an outbound external link.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/rtbfabric/client/get_outbound_external_link.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_rtbfabric/client/#get_outbound_external_link)
        """

    async def get_requester_gateway(
        self, **kwargs: Unpack[GetRequesterGatewayRequestTypeDef]
    ) -> GetRequesterGatewayResponseTypeDef:
        """
        Retrieves information about a requester gateway.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/rtbfabric/client/get_requester_gateway.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_rtbfabric/client/#get_requester_gateway)
        """

    async def get_responder_gateway(
        self, **kwargs: Unpack[GetResponderGatewayRequestTypeDef]
    ) -> GetResponderGatewayResponseTypeDef:
        """
        Retrieves information about a responder gateway.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/rtbfabric/client/get_responder_gateway.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_rtbfabric/client/#get_responder_gateway)
        """

    async def get_update(
        self, **kwargs: Unpack[GetUpdateRequestTypeDef]
    ) -> GetUpdateResponseTypeDef:
        """
        Returns ResourceNotFoundException for an updateId past the 90-day retention
        window, indistinguishable in the response from an id that never existed.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/rtbfabric/client/get_update.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_rtbfabric/client/#get_update)
        """

    async def list_available_module_versions(
        self, **kwargs: Unpack[ListAvailableModuleVersionsRequestTypeDef]
    ) -> ListAvailableModuleVersionsResponseTypeDef:
        """
        Lists the ACTIVE and DEPRECATED versions of a module that you can attach,
        highest version first (numerically by MAJOR, then MINOR, then PATCH).

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/rtbfabric/client/list_available_module_versions.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_rtbfabric/client/#list_available_module_versions)
        """

    async def list_available_modules(
        self, **kwargs: Unpack[ListAvailableModulesRequestTypeDef]
    ) -> ListAvailableModulesResponseTypeDef:
        """
        Lists the modules that you can attach, newest first by <code>createdAt</code>.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/rtbfabric/client/list_available_modules.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_rtbfabric/client/#list_available_modules)
        """

    async def list_certificate_associations(
        self, **kwargs: Unpack[ListCertificateAssociationsRequestTypeDef]
    ) -> ListCertificateAssociationsResponseTypeDef:
        """
        Lists the certificate associations for a responder gateway.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/rtbfabric/client/list_certificate_associations.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_rtbfabric/client/#list_certificate_associations)
        """

    async def list_link_routing_rules(
        self, **kwargs: Unpack[ListLinkRoutingRulesRequestTypeDef]
    ) -> ListLinkRoutingRulesResponseTypeDef:
        """
        Lists the routing rules for a link.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/rtbfabric/client/list_link_routing_rules.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_rtbfabric/client/#list_link_routing_rules)
        """

    async def list_links(
        self, **kwargs: Unpack[ListLinksRequestTypeDef]
    ) -> ListLinksResponseTypeDef:
        """
        Lists links associated with gateways.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/rtbfabric/client/list_links.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_rtbfabric/client/#list_links)
        """

    async def list_requester_gateways(
        self, **kwargs: Unpack[ListRequesterGatewaysRequestTypeDef]
    ) -> ListRequesterGatewaysResponseTypeDef:
        """
        Lists requester gateways.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/rtbfabric/client/list_requester_gateways.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_rtbfabric/client/#list_requester_gateways)
        """

    async def list_responder_gateways(
        self, **kwargs: Unpack[ListResponderGatewaysRequestTypeDef]
    ) -> ListResponderGatewaysResponseTypeDef:
        """
        Lists reponder gateways.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/rtbfabric/client/list_responder_gateways.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_rtbfabric/client/#list_responder_gateways)
        """

    async def list_tags_for_resource(
        self, **kwargs: Unpack[ListTagsForResourceRequestTypeDef]
    ) -> ListTagsForResourceResponseTypeDef:
        """
        Lists tags for a resource.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/rtbfabric/client/list_tags_for_resource.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_rtbfabric/client/#list_tags_for_resource)
        """

    async def list_updates(
        self, **kwargs: Unpack[ListUpdatesRequestTypeDef]
    ) -> ListUpdatesResponseTypeDef:
        """
        Lists the updates on a gateway.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/rtbfabric/client/list_updates.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_rtbfabric/client/#list_updates)
        """

    async def put_link_flows(
        self, **kwargs: Unpack[PutLinkFlowsRequestTypeDef]
    ) -> PutLinkFlowsResponseTypeDef:
        """
        Replaces a link's flow configuration.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/rtbfabric/client/put_link_flows.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_rtbfabric/client/#put_link_flows)
        """

    async def reject_link(
        self, **kwargs: Unpack[RejectLinkRequestTypeDef]
    ) -> RejectLinkResponseTypeDef:
        """
        Rejects a link request between gateways.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/rtbfabric/client/reject_link.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_rtbfabric/client/#reject_link)
        """

    async def tag_resource(self, **kwargs: Unpack[TagResourceRequestTypeDef]) -> dict[str, Any]:
        """
        Assigns one or more tags (key-value pairs) to the specified resource.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/rtbfabric/client/tag_resource.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_rtbfabric/client/#tag_resource)
        """

    async def untag_resource(self, **kwargs: Unpack[UntagResourceRequestTypeDef]) -> dict[str, Any]:
        """
        Removes a tag or tags from a resource.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/rtbfabric/client/untag_resource.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_rtbfabric/client/#untag_resource)
        """

    async def update_link(
        self, **kwargs: Unpack[UpdateLinkRequestTypeDef]
    ) -> UpdateLinkResponseTypeDef:
        """
        Updates the configuration of a link between gateways.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/rtbfabric/client/update_link.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_rtbfabric/client/#update_link)
        """

    async def update_link_module_flow(
        self, **kwargs: Unpack[UpdateLinkModuleFlowRequestTypeDef]
    ) -> UpdateLinkModuleFlowResponseTypeDef:
        """
        Updates a link module flow.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/rtbfabric/client/update_link_module_flow.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_rtbfabric/client/#update_link_module_flow)
        """

    async def update_link_routing_rule(
        self, **kwargs: Unpack[UpdateLinkRoutingRuleRequestTypeDef]
    ) -> UpdateLinkRoutingRuleResponseTypeDef:
        """
        Updates a routing rule for a link.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/rtbfabric/client/update_link_routing_rule.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_rtbfabric/client/#update_link_routing_rule)
        """

    async def update_requester_gateway(
        self, **kwargs: Unpack[UpdateRequesterGatewayRequestTypeDef]
    ) -> UpdateRequesterGatewayResponseTypeDef:
        """
        Updates a requester gateway.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/rtbfabric/client/update_requester_gateway.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_rtbfabric/client/#update_requester_gateway)
        """

    async def update_responder_gateway(
        self, **kwargs: Unpack[UpdateResponderGatewayRequestTypeDef]
    ) -> UpdateResponderGatewayResponseTypeDef:
        """
        Updates the description, Auto Scaling group managed endpoint configuration,
        trust store configuration, and client routing policy of a responder gateway.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/rtbfabric/client/update_responder_gateway.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_rtbfabric/client/#update_responder_gateway)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_available_module_versions"]
    ) -> ListAvailableModuleVersionsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/rtbfabric/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_rtbfabric/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_available_modules"]
    ) -> ListAvailableModulesPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/rtbfabric/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_rtbfabric/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_certificate_associations"]
    ) -> ListCertificateAssociationsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/rtbfabric/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_rtbfabric/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_link_routing_rules"]
    ) -> ListLinkRoutingRulesPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/rtbfabric/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_rtbfabric/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_links"]
    ) -> ListLinksPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/rtbfabric/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_rtbfabric/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_requester_gateways"]
    ) -> ListRequesterGatewaysPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/rtbfabric/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_rtbfabric/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_responder_gateways"]
    ) -> ListResponderGatewaysPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/rtbfabric/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_rtbfabric/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_updates"]
    ) -> ListUpdatesPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/rtbfabric/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_rtbfabric/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_waiter(  # type: ignore[override]
        self, waiter_name: Literal["certificate_associated"]
    ) -> CertificateAssociatedWaiter:
        """
        Returns an object that can wait for some condition.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/rtbfabric/client/get_waiter.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_rtbfabric/client/#get_waiter)
        """

    @overload  # type: ignore[override]
    def get_waiter(  # type: ignore[override]
        self, waiter_name: Literal["certificate_disassociated"]
    ) -> CertificateDisassociatedWaiter:
        """
        Returns an object that can wait for some condition.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/rtbfabric/client/get_waiter.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_rtbfabric/client/#get_waiter)
        """

    @overload  # type: ignore[override]
    def get_waiter(  # type: ignore[override]
        self, waiter_name: Literal["inbound_external_link_active"]
    ) -> InboundExternalLinkActiveWaiter:
        """
        Returns an object that can wait for some condition.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/rtbfabric/client/get_waiter.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_rtbfabric/client/#get_waiter)
        """

    @overload  # type: ignore[override]
    def get_waiter(  # type: ignore[override]
        self, waiter_name: Literal["inbound_external_link_deleted"]
    ) -> InboundExternalLinkDeletedWaiter:
        """
        Returns an object that can wait for some condition.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/rtbfabric/client/get_waiter.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_rtbfabric/client/#get_waiter)
        """

    @overload  # type: ignore[override]
    def get_waiter(  # type: ignore[override]
        self, waiter_name: Literal["link_accepted"]
    ) -> LinkAcceptedWaiter:
        """
        Returns an object that can wait for some condition.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/rtbfabric/client/get_waiter.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_rtbfabric/client/#get_waiter)
        """

    @overload  # type: ignore[override]
    def get_waiter(  # type: ignore[override]
        self, waiter_name: Literal["link_active"]
    ) -> LinkActiveWaiter:
        """
        Returns an object that can wait for some condition.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/rtbfabric/client/get_waiter.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_rtbfabric/client/#get_waiter)
        """

    @overload  # type: ignore[override]
    def get_waiter(  # type: ignore[override]
        self, waiter_name: Literal["link_deleted"]
    ) -> LinkDeletedWaiter:
        """
        Returns an object that can wait for some condition.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/rtbfabric/client/get_waiter.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_rtbfabric/client/#get_waiter)
        """

    @overload  # type: ignore[override]
    def get_waiter(  # type: ignore[override]
        self, waiter_name: Literal["link_routing_rule_active"]
    ) -> LinkRoutingRuleActiveWaiter:
        """
        Returns an object that can wait for some condition.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/rtbfabric/client/get_waiter.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_rtbfabric/client/#get_waiter)
        """

    @overload  # type: ignore[override]
    def get_waiter(  # type: ignore[override]
        self, waiter_name: Literal["link_routing_rule_deleted"]
    ) -> LinkRoutingRuleDeletedWaiter:
        """
        Returns an object that can wait for some condition.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/rtbfabric/client/get_waiter.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_rtbfabric/client/#get_waiter)
        """

    @overload  # type: ignore[override]
    def get_waiter(  # type: ignore[override]
        self, waiter_name: Literal["outbound_external_link_active"]
    ) -> OutboundExternalLinkActiveWaiter:
        """
        Returns an object that can wait for some condition.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/rtbfabric/client/get_waiter.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_rtbfabric/client/#get_waiter)
        """

    @overload  # type: ignore[override]
    def get_waiter(  # type: ignore[override]
        self, waiter_name: Literal["outbound_external_link_deleted"]
    ) -> OutboundExternalLinkDeletedWaiter:
        """
        Returns an object that can wait for some condition.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/rtbfabric/client/get_waiter.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_rtbfabric/client/#get_waiter)
        """

    @overload  # type: ignore[override]
    def get_waiter(  # type: ignore[override]
        self, waiter_name: Literal["requester_gateway_active"]
    ) -> RequesterGatewayActiveWaiter:
        """
        Returns an object that can wait for some condition.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/rtbfabric/client/get_waiter.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_rtbfabric/client/#get_waiter)
        """

    @overload  # type: ignore[override]
    def get_waiter(  # type: ignore[override]
        self, waiter_name: Literal["requester_gateway_deleted"]
    ) -> RequesterGatewayDeletedWaiter:
        """
        Returns an object that can wait for some condition.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/rtbfabric/client/get_waiter.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_rtbfabric/client/#get_waiter)
        """

    @overload  # type: ignore[override]
    def get_waiter(  # type: ignore[override]
        self, waiter_name: Literal["responder_gateway_active"]
    ) -> ResponderGatewayActiveWaiter:
        """
        Returns an object that can wait for some condition.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/rtbfabric/client/get_waiter.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_rtbfabric/client/#get_waiter)
        """

    @overload  # type: ignore[override]
    def get_waiter(  # type: ignore[override]
        self, waiter_name: Literal["responder_gateway_deleted"]
    ) -> ResponderGatewayDeletedWaiter:
        """
        Returns an object that can wait for some condition.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/rtbfabric/client/get_waiter.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_rtbfabric/client/#get_waiter)
        """

    async def __aenter__(self) -> Self:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/rtbfabric.html#RTBFabric.Client)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_rtbfabric/client/)
        """

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/rtbfabric.html#RTBFabric.Client)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_rtbfabric/client/)
        """
