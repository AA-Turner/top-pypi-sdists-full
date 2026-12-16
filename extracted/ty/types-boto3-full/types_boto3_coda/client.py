"""
Type annotations for coda service Client.

[Documentation](https://youtype.github.io/types_boto3_docs/types_boto3_coda/client/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from boto3.session import Session
    from types_boto3_coda.client import CODAClient

    session = Session()
    client: CODAClient = session.client("coda")
    ```
"""

from __future__ import annotations

import sys
from collections.abc import Mapping
from typing import Any, overload

from botocore.client import BaseClient, ClientMeta
from botocore.errorfactory import BaseClientExceptions
from botocore.exceptions import ClientError as BotocoreClientError

from .paginator import (
    ListAccessGroupsPaginator,
    ListCapabilitiesPaginator,
    ListCapabilityGrantsPaginator,
    ListDelegationsPaginator,
    ListLinkedAccountsPaginator,
    ListPackagesPaginator,
)
from .type_defs import (
    AcceptDelegationInputTypeDef,
    AcceptDelegationOutputTypeDef,
    AcceptDelegationRenewalInputTypeDef,
    AcceptDelegationRenewalOutputTypeDef,
    AssociateCapabilityGrantInputTypeDef,
    CancelDelegationInputTypeDef,
    CancelDelegationOutputTypeDef,
    CreateAccessGroupInputTypeDef,
    CreateAccessGroupOutputTypeDef,
    CreateCapabilityInputTypeDef,
    CreateCapabilityOutputTypeDef,
    CreateDelegationInputTypeDef,
    CreateDelegationOutputTypeDef,
    CreateDelegationRenewalInputTypeDef,
    CreateDelegationRenewalOutputTypeDef,
    CreatePackageInputTypeDef,
    CreatePackageOutputTypeDef,
    DeleteAccessGroupInputTypeDef,
    DeleteCapabilityInputTypeDef,
    DeletePackageInputTypeDef,
    DisassociateCapabilityGrantInputTypeDef,
    GetAccessGroupInputTypeDef,
    GetAccessGroupOutputTypeDef,
    GetAccessGroupPolicyInputTypeDef,
    GetAccessGroupPolicyOutputTypeDef,
    GetCapabilityGrantInputTypeDef,
    GetCapabilityGrantOutputTypeDef,
    GetCapabilityInputTypeDef,
    GetCapabilityOutputTypeDef,
    GetDelegationInputTypeDef,
    GetDelegationOutputTypeDef,
    GetLinkedAccountInputTypeDef,
    GetLinkedAccountOutputTypeDef,
    GetPackageInputTypeDef,
    GetPackageOutputTypeDef,
    GetSettingsOutputTypeDef,
    ListAccessGroupsInputTypeDef,
    ListAccessGroupsOutputTypeDef,
    ListCapabilitiesInputTypeDef,
    ListCapabilitiesOutputTypeDef,
    ListCapabilityGrantsInputTypeDef,
    ListCapabilityGrantsOutputTypeDef,
    ListDelegationsInputTypeDef,
    ListDelegationsOutputTypeDef,
    ListLinkedAccountsInputTypeDef,
    ListLinkedAccountsOutputTypeDef,
    ListPackagesInputTypeDef,
    ListPackagesOutputTypeDef,
    ListTagsForResourceInputTypeDef,
    ListTagsForResourceOutputTypeDef,
    PutAccessGroupPolicyInputTypeDef,
    RejectDelegationInputTypeDef,
    RejectDelegationOutputTypeDef,
    RejectDelegationRenewalInputTypeDef,
    RejectDelegationRenewalOutputTypeDef,
    RevokeDelegationInputTypeDef,
    RevokeDelegationOutputTypeDef,
    TagResourceInputTypeDef,
    UntagResourceInputTypeDef,
    UpdateAccessGroupInputTypeDef,
    UpdateAccessGroupOutputTypeDef,
    UpdateLinkedAccountInputTypeDef,
    UpdateLinkedAccountOutputTypeDef,
    UpdateSettingsInputTypeDef,
    UpdateSettingsOutputTypeDef,
)

if sys.version_info >= (3, 12):
    from typing import Literal, Unpack
else:
    from typing_extensions import Literal, Unpack


__all__ = ("CODAClient",)


class Exceptions(BaseClientExceptions):
    AccessDeniedException: type[BotocoreClientError]
    ClientError: type[BotocoreClientError]
    ConflictException: type[BotocoreClientError]
    InternalServerException: type[BotocoreClientError]
    ResourceNotFoundException: type[BotocoreClientError]
    ServiceQuotaExceededException: type[BotocoreClientError]
    ThrottlingException: type[BotocoreClientError]
    ValidationException: type[BotocoreClientError]


class CODAClient(BaseClient):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/coda.html#CODA.Client)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_coda/client/)
    """

    meta: ClientMeta

    @property
    def exceptions(self) -> Exceptions:
        """
        CODAClient exceptions.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/coda.html#CODA.Client)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_coda/client/#exceptions)
        """

    def can_paginate(self, operation_name: str) -> bool:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/coda/client/can_paginate.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_coda/client/#can_paginate)
        """

    def generate_presigned_url(
        self,
        ClientMethod: str,
        Params: Mapping[str, Any] = ...,
        ExpiresIn: int = 3600,
        HttpMethod: str = ...,
    ) -> str:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/coda/client/generate_presigned_url.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_coda/client/#generate_presigned_url)
        """

    def accept_delegation(
        self, **kwargs: Unpack[AcceptDelegationInputTypeDef]
    ) -> AcceptDelegationOutputTypeDef:
        """
        Accepts a delegation that was offered to your account or organization.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/coda/client/accept_delegation.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_coda/client/#accept_delegation)
        """

    def accept_delegation_renewal(
        self, **kwargs: Unpack[AcceptDelegationRenewalInputTypeDef]
    ) -> AcceptDelegationRenewalOutputTypeDef:
        """
        Accepts a pending renewal and changes the delegation's expiration to its
        <code>ProposedExpiresAt</code> value.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/coda/client/accept_delegation_renewal.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_coda/client/#accept_delegation_renewal)
        """

    def associate_capability_grant(
        self, **kwargs: Unpack[AssociateCapabilityGrantInputTypeDef]
    ) -> dict[str, Any]:
        """
        Associates a capability grant with an access group.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/coda/client/associate_capability_grant.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_coda/client/#associate_capability_grant)
        """

    def cancel_delegation(
        self, **kwargs: Unpack[CancelDelegationInputTypeDef]
    ) -> CancelDelegationOutputTypeDef:
        """
        Cancels a delegation that you offered.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/coda/client/cancel_delegation.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_coda/client/#cancel_delegation)
        """

    def create_access_group(
        self, **kwargs: Unpack[CreateAccessGroupInputTypeDef]
    ) -> CreateAccessGroupOutputTypeDef:
        """
        Creates an access group.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/coda/client/create_access_group.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_coda/client/#create_access_group)
        """

    def create_capability(
        self, **kwargs: Unpack[CreateCapabilityInputTypeDef]
    ) -> CreateCapabilityOutputTypeDef:
        """
        Creates a capability: a permission template that you can bundle in a package
        and delegate.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/coda/client/create_capability.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_coda/client/#create_capability)
        """

    def create_delegation(
        self, **kwargs: Unpack[CreateDelegationInputTypeDef]
    ) -> CreateDelegationOutputTypeDef:
        """
        Offers a package of capabilities to a customer account, or to an organization
        or organizational units (OUs) in Organizations.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/coda/client/create_delegation.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_coda/client/#create_delegation)
        """

    def create_delegation_renewal(
        self, **kwargs: Unpack[CreateDelegationRenewalInputTypeDef]
    ) -> CreateDelegationRenewalOutputTypeDef:
        """
        Proposes a new expiration date for a delegation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/coda/client/create_delegation_renewal.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_coda/client/#create_delegation_renewal)
        """

    def create_package(
        self, **kwargs: Unpack[CreatePackageInputTypeDef]
    ) -> CreatePackageOutputTypeDef:
        """
        Creates a package bundling one or more capabilities.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/coda/client/create_package.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_coda/client/#create_package)
        """

    def delete_access_group(
        self, **kwargs: Unpack[DeleteAccessGroupInputTypeDef]
    ) -> dict[str, Any]:
        """
        Deletes the specified access group.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/coda/client/delete_access_group.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_coda/client/#delete_access_group)
        """

    def delete_capability(self, **kwargs: Unpack[DeleteCapabilityInputTypeDef]) -> dict[str, Any]:
        """
        Deletes the specified capability.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/coda/client/delete_capability.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_coda/client/#delete_capability)
        """

    def delete_package(self, **kwargs: Unpack[DeletePackageInputTypeDef]) -> dict[str, Any]:
        """
        Deletes the specified package.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/coda/client/delete_package.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_coda/client/#delete_package)
        """

    def disassociate_capability_grant(
        self, **kwargs: Unpack[DisassociateCapabilityGrantInputTypeDef]
    ) -> dict[str, Any]:
        """
        Disassociates a capability grant from an access group.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/coda/client/disassociate_capability_grant.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_coda/client/#disassociate_capability_grant)
        """

    def get_access_group(
        self, **kwargs: Unpack[GetAccessGroupInputTypeDef]
    ) -> GetAccessGroupOutputTypeDef:
        """
        Returns the specified access group.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/coda/client/get_access_group.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_coda/client/#get_access_group)
        """

    def get_access_group_policy(
        self, **kwargs: Unpack[GetAccessGroupPolicyInputTypeDef]
    ) -> GetAccessGroupPolicyOutputTypeDef:
        """
        Returns the resource policy of the specified access group.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/coda/client/get_access_group_policy.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_coda/client/#get_access_group_policy)
        """

    def get_capability(
        self, **kwargs: Unpack[GetCapabilityInputTypeDef]
    ) -> GetCapabilityOutputTypeDef:
        """
        Returns the specified capability.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/coda/client/get_capability.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_coda/client/#get_capability)
        """

    def get_capability_grant(
        self, **kwargs: Unpack[GetCapabilityGrantInputTypeDef]
    ) -> GetCapabilityGrantOutputTypeDef:
        """
        Returns the specified capability grant.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/coda/client/get_capability_grant.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_coda/client/#get_capability_grant)
        """

    def get_delegation(
        self, **kwargs: Unpack[GetDelegationInputTypeDef]
    ) -> GetDelegationOutputTypeDef:
        """
        Returns the specified delegation, including the permissions that each
        capability provisions.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/coda/client/get_delegation.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_coda/client/#get_delegation)
        """

    def get_linked_account(
        self, **kwargs: Unpack[GetLinkedAccountInputTypeDef]
    ) -> GetLinkedAccountOutputTypeDef:
        """
        Returns the specified linked account.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/coda/client/get_linked_account.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_coda/client/#get_linked_account)
        """

    def get_package(self, **kwargs: Unpack[GetPackageInputTypeDef]) -> GetPackageOutputTypeDef:
        """
        Returns the specified package.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/coda/client/get_package.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_coda/client/#get_package)
        """

    def get_settings(self) -> GetSettingsOutputTypeDef:
        """
        Returns the settings of your service provider account, including the session
        context mapping.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/coda/client/get_settings.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_coda/client/#get_settings)
        """

    def list_access_groups(
        self, **kwargs: Unpack[ListAccessGroupsInputTypeDef]
    ) -> ListAccessGroupsOutputTypeDef:
        """
        Lists your access groups.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/coda/client/list_access_groups.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_coda/client/#list_access_groups)
        """

    def list_capabilities(
        self, **kwargs: Unpack[ListCapabilitiesInputTypeDef]
    ) -> ListCapabilitiesOutputTypeDef:
        """
        Lists your capabilities or Amazon Web Services managed capabilities.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/coda/client/list_capabilities.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_coda/client/#list_capabilities)
        """

    def list_capability_grants(
        self, **kwargs: Unpack[ListCapabilityGrantsInputTypeDef]
    ) -> ListCapabilityGrantsOutputTypeDef:
        """
        Lists your capability grants.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/coda/client/list_capability_grants.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_coda/client/#list_capability_grants)
        """

    def list_delegations(
        self, **kwargs: Unpack[ListDelegationsInputTypeDef]
    ) -> ListDelegationsOutputTypeDef:
        """
        Lists the delegations that you offered (<code>OUTGOING</code>) or that target
        your account (<code>INCOMING</code>).

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/coda/client/list_delegations.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_coda/client/#list_delegations)
        """

    def list_linked_accounts(
        self, **kwargs: Unpack[ListLinkedAccountsInputTypeDef]
    ) -> ListLinkedAccountsOutputTypeDef:
        """
        Lists your linked accounts, which are the accounts that you have capability
        grants for.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/coda/client/list_linked_accounts.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_coda/client/#list_linked_accounts)
        """

    def list_packages(
        self, **kwargs: Unpack[ListPackagesInputTypeDef]
    ) -> ListPackagesOutputTypeDef:
        """
        Lists your packages.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/coda/client/list_packages.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_coda/client/#list_packages)
        """

    def list_tags_for_resource(
        self, **kwargs: Unpack[ListTagsForResourceInputTypeDef]
    ) -> ListTagsForResourceOutputTypeDef:
        """
        Lists the tags attached to the specified resource.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/coda/client/list_tags_for_resource.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_coda/client/#list_tags_for_resource)
        """

    def put_access_group_policy(
        self, **kwargs: Unpack[PutAccessGroupPolicyInputTypeDef]
    ) -> dict[str, Any]:
        """
        Sets the resource policy of the specified access group.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/coda/client/put_access_group_policy.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_coda/client/#put_access_group_policy)
        """

    def reject_delegation(
        self, **kwargs: Unpack[RejectDelegationInputTypeDef]
    ) -> RejectDelegationOutputTypeDef:
        """
        Rejects a delegation that was offered to your account or organization.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/coda/client/reject_delegation.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_coda/client/#reject_delegation)
        """

    def reject_delegation_renewal(
        self, **kwargs: Unpack[RejectDelegationRenewalInputTypeDef]
    ) -> RejectDelegationRenewalOutputTypeDef:
        """
        Rejects a pending renewal.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/coda/client/reject_delegation_renewal.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_coda/client/#reject_delegation_renewal)
        """

    def revoke_delegation(
        self, **kwargs: Unpack[RevokeDelegationInputTypeDef]
    ) -> RevokeDelegationOutputTypeDef:
        """
        Revokes a delegation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/coda/client/revoke_delegation.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_coda/client/#revoke_delegation)
        """

    def tag_resource(self, **kwargs: Unpack[TagResourceInputTypeDef]) -> dict[str, Any]:
        """
        Adds or overwrites tags on the specified resource.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/coda/client/tag_resource.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_coda/client/#tag_resource)
        """

    def untag_resource(self, **kwargs: Unpack[UntagResourceInputTypeDef]) -> dict[str, Any]:
        """
        Removes the specified tags from the specified resource.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/coda/client/untag_resource.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_coda/client/#untag_resource)
        """

    def update_access_group(
        self, **kwargs: Unpack[UpdateAccessGroupInputTypeDef]
    ) -> UpdateAccessGroupOutputTypeDef:
        """
        Updates the name or description of the specified access group.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/coda/client/update_access_group.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_coda/client/#update_access_group)
        """

    def update_linked_account(
        self, **kwargs: Unpack[UpdateLinkedAccountInputTypeDef]
    ) -> UpdateLinkedAccountOutputTypeDef:
        """
        Updates the display name of the specified linked account.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/coda/client/update_linked_account.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_coda/client/#update_linked_account)
        """

    def update_settings(
        self, **kwargs: Unpack[UpdateSettingsInputTypeDef]
    ) -> UpdateSettingsOutputTypeDef:
        """
        Replaces the session context mapping of your service provider account.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/coda/client/update_settings.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_coda/client/#update_settings)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_access_groups"]
    ) -> ListAccessGroupsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/coda/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_coda/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_capabilities"]
    ) -> ListCapabilitiesPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/coda/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_coda/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_capability_grants"]
    ) -> ListCapabilityGrantsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/coda/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_coda/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_delegations"]
    ) -> ListDelegationsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/coda/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_coda/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_linked_accounts"]
    ) -> ListLinkedAccountsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/coda/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_coda/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_packages"]
    ) -> ListPackagesPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/coda/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_coda/client/#get_paginator)
        """
