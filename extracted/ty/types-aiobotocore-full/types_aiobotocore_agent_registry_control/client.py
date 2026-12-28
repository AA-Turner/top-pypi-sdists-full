"""
Type annotations for agent-registry-control service Client.

[Documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_agent_registry_control/client/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from aiobotocore.session import get_session
    from types_aiobotocore_agent_registry_control.client import AgentRegistryControlClient

    session = get_session()
    async with session.create_client("agent-registry-control") as client:
        client: AgentRegistryControlClient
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
    ListPublisherAssociationsPaginator,
    ListPublishersPaginator,
    ListRegistriesPaginator,
    ListRegistryRecordsPaginator,
)
from .type_defs import (
    AssociatePublisherRequestTypeDef,
    AssociatePublisherResponseTypeDef,
    CreatePublisherRequestTypeDef,
    CreatePublisherResponseTypeDef,
    CreateRegistryRecordRequestTypeDef,
    CreateRegistryRecordResponseTypeDef,
    CreateRegistryRequestTypeDef,
    CreateRegistryResponseTypeDef,
    DeletePublisherRequestTypeDef,
    DeleteRegistryRecordRequestTypeDef,
    DeleteRegistryRequestTypeDef,
    DeleteRegistryResponseTypeDef,
    DisassociatePublisherRequestTypeDef,
    EmptyResponseMetadataTypeDef,
    GetPublisherRequestTypeDef,
    GetRegistryRecordRequestTypeDef,
    GetRegistryRecordResponseTypeDef,
    GetRegistryRequestTypeDef,
    GetRegistryResponseTypeDef,
    ListPublisherAssociationsRequestTypeDef,
    ListPublisherAssociationsResponseTypeDef,
    ListPublishersRequestTypeDef,
    ListPublishersResponseTypeDef,
    ListRegistriesRequestTypeDef,
    ListRegistriesResponseTypeDef,
    ListRegistryRecordsRequestTypeDef,
    ListRegistryRecordsResponseTypeDef,
    ListTagsForResourceRequestTypeDef,
    ListTagsForResourceResponseTypeDef,
    PublisherTypeDef,
    QuarantineRegisteredWorkloadRequestTypeDef,
    QuarantineRegisteredWorkloadResponseTypeDef,
    SubmitRegistryRecordForApprovalRequestTypeDef,
    SubmitRegistryRecordForApprovalResponseTypeDef,
    TagResourceRequestTypeDef,
    UnquarantineRegisteredWorkloadRequestTypeDef,
    UnquarantineRegisteredWorkloadResponseTypeDef,
    UntagResourceRequestTypeDef,
    UpdatePublisherAssociationApprovalStatusRequestTypeDef,
    UpdateRegistryRecordRequestTypeDef,
    UpdateRegistryRecordResponseTypeDef,
    UpdateRegistryRecordStatusRequestTypeDef,
    UpdateRegistryRecordStatusResponseTypeDef,
    UpdateRegistryRequestTypeDef,
    UpdateRegistryResponseTypeDef,
    ValidatePublisherRequestTypeDef,
    ValidatePublisherResponseTypeDef,
)
from .waiter import RegistryReadyWaiter, RegistryRecordApprovedWaiter

if sys.version_info >= (3, 12):
    from typing import Literal, Self, Unpack
else:
    from typing_extensions import Literal, Self, Unpack


__all__ = ("AgentRegistryControlClient",)


class Exceptions(BaseClientExceptions):
    AccessDeniedException: type[BotocoreClientError]
    ClientError: type[BotocoreClientError]
    ConflictException: type[BotocoreClientError]
    DependencyException: type[BotocoreClientError]
    InternalServerException: type[BotocoreClientError]
    ResourceNotFoundException: type[BotocoreClientError]
    ServiceQuotaExceededException: type[BotocoreClientError]
    ThrottlingException: type[BotocoreClientError]
    ValidationException: type[BotocoreClientError]


class AgentRegistryControlClient(AioBaseClient):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/agent-registry-control.html#AgentRegistryControl.Client)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_agent_registry_control/client/)
    """

    meta: ClientMeta

    @property
    def exceptions(self) -> Exceptions:
        """
        AgentRegistryControlClient exceptions.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/agent-registry-control.html#AgentRegistryControl.Client)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_agent_registry_control/client/#exceptions)
        """

    def can_paginate(self, operation_name: str) -> bool:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/agent-registry-control/client/can_paginate.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_agent_registry_control/client/#can_paginate)
        """

    async def generate_presigned_url(
        self,
        ClientMethod: str,
        Params: Mapping[str, Any] = ...,
        ExpiresIn: int = 3600,
        HttpMethod: str = ...,
    ) -> str:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/agent-registry-control/client/generate_presigned_url.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_agent_registry_control/client/#generate_presigned_url)
        """

    async def associate_publisher(
        self, **kwargs: Unpack[AssociatePublisherRequestTypeDef]
    ) -> AssociatePublisherResponseTypeDef:
        """
        Associates a registry record in Amazon Web Services Agent Registry with a
        publisher and assigns the record a public identifier under the publisher's
        verified domain.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/agent-registry-control/client/associate_publisher.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_agent_registry_control/client/#associate_publisher)
        """

    async def create_publisher(
        self, **kwargs: Unpack[CreatePublisherRequestTypeDef]
    ) -> CreatePublisherResponseTypeDef:
        """
        Creates a publisher for a domain that you control.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/agent-registry-control/client/create_publisher.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_agent_registry_control/client/#create_publisher)
        """

    async def create_registry(
        self, **kwargs: Unpack[CreateRegistryRequestTypeDef]
    ) -> CreateRegistryResponseTypeDef:
        """
        Creates a new registry, a catalog that organizes registry records and defines
        their discovery authorization and record approval behavior.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/agent-registry-control/client/create_registry.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_agent_registry_control/client/#create_registry)
        """

    async def create_registry_record(
        self, **kwargs: Unpack[CreateRegistryRecordRequestTypeDef]
    ) -> CreateRegistryRecordResponseTypeDef:
        """
        Creates a registry record within a registry.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/agent-registry-control/client/create_registry_record.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_agent_registry_control/client/#create_registry_record)
        """

    async def delete_publisher(
        self, **kwargs: Unpack[DeletePublisherRequestTypeDef]
    ) -> EmptyResponseMetadataTypeDef:
        """
        Deletes a publisher.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/agent-registry-control/client/delete_publisher.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_agent_registry_control/client/#delete_publisher)
        """

    async def delete_registry(
        self, **kwargs: Unpack[DeleteRegistryRequestTypeDef]
    ) -> DeleteRegistryResponseTypeDef:
        """
        Deletes a registry.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/agent-registry-control/client/delete_registry.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_agent_registry_control/client/#delete_registry)
        """

    async def delete_registry_record(
        self, **kwargs: Unpack[DeleteRegistryRecordRequestTypeDef]
    ) -> dict[str, Any]:
        """
        Deletes a registry record.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/agent-registry-control/client/delete_registry_record.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_agent_registry_control/client/#delete_registry_record)
        """

    async def disassociate_publisher(
        self, **kwargs: Unpack[DisassociatePublisherRequestTypeDef]
    ) -> EmptyResponseMetadataTypeDef:
        """
        Removes the publisher association from a registry record and releases the
        record's public identifier.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/agent-registry-control/client/disassociate_publisher.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_agent_registry_control/client/#disassociate_publisher)
        """

    async def get_publisher(self, **kwargs: Unpack[GetPublisherRequestTypeDef]) -> PublisherTypeDef:
        """
        Gets a publisher, including its domain verification status and the Domain Name
        System (DNS) challenge for its domain.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/agent-registry-control/client/get_publisher.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_agent_registry_control/client/#get_publisher)
        """

    async def get_registry(
        self, **kwargs: Unpack[GetRegistryRequestTypeDef]
    ) -> GetRegistryResponseTypeDef:
        """
        Gets a registry by identifier (ARN or ID).

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/agent-registry-control/client/get_registry.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_agent_registry_control/client/#get_registry)
        """

    async def get_registry_record(
        self, **kwargs: Unpack[GetRegistryRecordRequestTypeDef]
    ) -> GetRegistryRecordResponseTypeDef:
        """
        Retrieves the details of a registry record.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/agent-registry-control/client/get_registry_record.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_agent_registry_control/client/#get_registry_record)
        """

    async def list_publisher_associations(
        self, **kwargs: Unpack[ListPublisherAssociationsRequestTypeDef]
    ) -> ListPublisherAssociationsResponseTypeDef:
        """
        Lists the registry record associations that your account created.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/agent-registry-control/client/list_publisher_associations.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_agent_registry_control/client/#list_publisher_associations)
        """

    async def list_publishers(
        self, **kwargs: Unpack[ListPublishersRequestTypeDef]
    ) -> ListPublishersResponseTypeDef:
        """
        Lists the publishers that your account owns, followed by the
        <code>ACTIVE</code> publishers that are shared with your account.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/agent-registry-control/client/list_publishers.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_agent_registry_control/client/#list_publishers)
        """

    async def list_registries(
        self, **kwargs: Unpack[ListRegistriesRequestTypeDef]
    ) -> ListRegistriesResponseTypeDef:
        """
        Lists the registries in the caller's account and Region, with optional
        filtering by status and discovery authorizer type.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/agent-registry-control/client/list_registries.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_agent_registry_control/client/#list_registries)
        """

    async def list_registry_records(
        self, **kwargs: Unpack[ListRegistryRecordsRequestTypeDef]
    ) -> ListRegistryRecordsResponseTypeDef:
        """
        Lists the registry records within a registry, with optional filtering by name,
        status, and record type.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/agent-registry-control/client/list_registry_records.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_agent_registry_control/client/#list_registry_records)
        """

    async def list_tags_for_resource(
        self, **kwargs: Unpack[ListTagsForResourceRequestTypeDef]
    ) -> ListTagsForResourceResponseTypeDef:
        """
        Lists the tags associated with the specified Amazon Web Services Agent Registry
        resource.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/agent-registry-control/client/list_tags_for_resource.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_agent_registry_control/client/#list_tags_for_resource)
        """

    async def quarantine_registered_workload(
        self, **kwargs: Unpack[QuarantineRegisteredWorkloadRequestTypeDef]
    ) -> QuarantineRegisteredWorkloadResponseTypeDef:
        """
        Quarantines the workload that a registry record describes.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/agent-registry-control/client/quarantine_registered_workload.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_agent_registry_control/client/#quarantine_registered_workload)
        """

    async def submit_registry_record_for_approval(
        self, **kwargs: Unpack[SubmitRegistryRecordForApprovalRequestTypeDef]
    ) -> SubmitRegistryRecordForApprovalResponseTypeDef:
        """
        Submits a DRAFT registry record for approval, moving it into the registry's
        approval workflow.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/agent-registry-control/client/submit_registry_record_for_approval.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_agent_registry_control/client/#submit_registry_record_for_approval)
        """

    async def tag_resource(self, **kwargs: Unpack[TagResourceRequestTypeDef]) -> dict[str, Any]:
        """
        Adds or overwrites one or more tags for the specified Amazon Web Services Agent
        Registry resource.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/agent-registry-control/client/tag_resource.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_agent_registry_control/client/#tag_resource)
        """

    async def unquarantine_registered_workload(
        self, **kwargs: Unpack[UnquarantineRegisteredWorkloadRequestTypeDef]
    ) -> UnquarantineRegisteredWorkloadResponseTypeDef:
        """
        Lifts the quarantine on the workload that a registry record describes.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/agent-registry-control/client/unquarantine_registered_workload.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_agent_registry_control/client/#unquarantine_registered_workload)
        """

    async def untag_resource(self, **kwargs: Unpack[UntagResourceRequestTypeDef]) -> dict[str, Any]:
        """
        Removes one or more tags from the specified Amazon Web Services Agent Registry
        resource.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/agent-registry-control/client/untag_resource.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_agent_registry_control/client/#untag_resource)
        """

    async def update_publisher_association_approval_status(
        self, **kwargs: Unpack[UpdatePublisherAssociationApprovalStatusRequestTypeDef]
    ) -> dict[str, Any]:
        """
        Records a curator's decision, <code>APPROVED</code> or <code>REJECTED</code>,
        on the publisher association of a registry record.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/agent-registry-control/client/update_publisher_association_approval_status.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_agent_registry_control/client/#update_publisher_association_approval_status)
        """

    async def update_registry(
        self, **kwargs: Unpack[UpdateRegistryRequestTypeDef]
    ) -> UpdateRegistryResponseTypeDef:
        """
        Updates an existing registry.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/agent-registry-control/client/update_registry.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_agent_registry_control/client/#update_registry)
        """

    async def update_registry_record(
        self, **kwargs: Unpack[UpdateRegistryRecordRequestTypeDef]
    ) -> UpdateRegistryRecordResponseTypeDef:
        """
        Updates a registry record.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/agent-registry-control/client/update_registry_record.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_agent_registry_control/client/#update_registry_record)
        """

    async def update_registry_record_status(
        self, **kwargs: Unpack[UpdateRegistryRecordStatusRequestTypeDef]
    ) -> UpdateRegistryRecordStatusResponseTypeDef:
        """
        Updates the status of a registry record as part of the registry's curation
        workflow, for example to approve or reject a record that is pending approval,
        or to deprecate an approved record so that it is no longer discoverable.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/agent-registry-control/client/update_registry_record_status.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_agent_registry_control/client/#update_registry_record_status)
        """

    async def validate_publisher(
        self, **kwargs: Unpack[ValidatePublisherRequestTypeDef]
    ) -> ValidatePublisherResponseTypeDef:
        """
        Restarts domain verification for a publisher that is <code>FAILED</code> or
        <code>SUSPENDED</code>.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/agent-registry-control/client/validate_publisher.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_agent_registry_control/client/#validate_publisher)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_publisher_associations"]
    ) -> ListPublisherAssociationsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/agent-registry-control/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_agent_registry_control/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_publishers"]
    ) -> ListPublishersPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/agent-registry-control/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_agent_registry_control/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_registries"]
    ) -> ListRegistriesPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/agent-registry-control/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_agent_registry_control/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_registry_records"]
    ) -> ListRegistryRecordsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/agent-registry-control/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_agent_registry_control/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_waiter(  # type: ignore[override]
        self, waiter_name: Literal["registry_ready"]
    ) -> RegistryReadyWaiter:
        """
        Returns an object that can wait for some condition.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/agent-registry-control/client/get_waiter.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_agent_registry_control/client/#get_waiter)
        """

    @overload  # type: ignore[override]
    def get_waiter(  # type: ignore[override]
        self, waiter_name: Literal["registry_record_approved"]
    ) -> RegistryRecordApprovedWaiter:
        """
        Returns an object that can wait for some condition.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/agent-registry-control/client/get_waiter.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_agent_registry_control/client/#get_waiter)
        """

    async def __aenter__(self) -> Self:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/agent-registry-control.html#AgentRegistryControl.Client)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_agent_registry_control/client/)
        """

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/agent-registry-control.html#AgentRegistryControl.Client)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_agent_registry_control/client/)
        """
