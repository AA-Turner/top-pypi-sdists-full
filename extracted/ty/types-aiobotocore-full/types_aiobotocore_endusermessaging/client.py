"""
Type annotations for endusermessaging service Client.

[Documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_endusermessaging/client/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from aiobotocore.session import get_session
    from types_aiobotocore_endusermessaging.client import EndUserMessagingClient

    session = get_session()
    async with session.create_client("endusermessaging") as client:
        client: EndUserMessagingClient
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
    ListAgreementAcceptancesPaginator,
    ListAgreementsPaginator,
    ListBrandProfileAttributesPaginator,
    ListBrandProfilesPaginator,
    ListJobsPaginator,
    ListNotifyCodeConfigurationsPaginator,
    ListRegistrationsFromBrandProfilePaginator,
)
from .type_defs import (
    CreateAgreementAcceptanceInputTypeDef,
    CreateAgreementAcceptanceOutputTypeDef,
    CreateBrandProfileAttributesInputTypeDef,
    CreateBrandProfileAttributesOutputTypeDef,
    CreateBrandProfileFromRegistrationInputTypeDef,
    CreateBrandProfileFromRegistrationOutputTypeDef,
    CreateBrandProfileInputTypeDef,
    CreateBrandProfileOutputTypeDef,
    CreateNotifyCodeConfigurationInputTypeDef,
    CreateNotifyCodeConfigurationOutputTypeDef,
    CreateRegistrationsFromBrandProfileInputTypeDef,
    CreateRegistrationsFromBrandProfileOutputTypeDef,
    DeleteAgreementAcceptanceInputTypeDef,
    DeleteBrandProfileAttributeInputTypeDef,
    DeleteBrandProfileAttributeOutputTypeDef,
    DeleteBrandProfileInputTypeDef,
    DeleteBrandProfileOutputTypeDef,
    DeleteNotifyCodeConfigurationInputTypeDef,
    GetAgreementAcceptanceInputTypeDef,
    GetAgreementAcceptanceOutputTypeDef,
    GetAgreementInputTypeDef,
    GetAgreementOutputTypeDef,
    GetBrandProfileAttributeInputTypeDef,
    GetBrandProfileAttributeOutputTypeDef,
    GetBrandProfileInputTypeDef,
    GetBrandProfileOutputTypeDef,
    GetJobInputTypeDef,
    GetNotifyCodeConfigurationInputTypeDef,
    GetNotifyCodeConfigurationOutputTypeDef,
    JobTypeDef,
    ListAgreementAcceptancesInputTypeDef,
    ListAgreementAcceptancesOutputTypeDef,
    ListAgreementsInputTypeDef,
    ListAgreementsOutputTypeDef,
    ListBrandProfileAttributesInputTypeDef,
    ListBrandProfileAttributesOutputTypeDef,
    ListBrandProfilesInputTypeDef,
    ListBrandProfilesOutputTypeDef,
    ListJobsInputTypeDef,
    ListJobsOutputTypeDef,
    ListNotifyCodeConfigurationsInputTypeDef,
    ListNotifyCodeConfigurationsOutputTypeDef,
    ListRegistrationsFromBrandProfileInputTypeDef,
    ListRegistrationsFromBrandProfileOutputTypeDef,
    ListTagsForResourceInputTypeDef,
    ListTagsForResourceOutputTypeDef,
    SendNotifyCodeVerificationInputTypeDef,
    SendNotifyCodeVerificationOutputTypeDef,
    TagResourceInputTypeDef,
    UntagResourceInputTypeDef,
    UpdateAgreementAcceptanceInputTypeDef,
    UpdateAgreementAcceptanceOutputTypeDef,
    UpdateBrandProfileAttributeInputTypeDef,
    UpdateBrandProfileAttributeOutputTypeDef,
    UpdateBrandProfileFromRegistrationInputTypeDef,
    UpdateBrandProfileFromRegistrationOutputTypeDef,
    UpdateBrandProfileInputTypeDef,
    UpdateBrandProfileOutputTypeDef,
    UpdateNotifyCodeConfigurationInputTypeDef,
    UpdateNotifyCodeConfigurationOutputTypeDef,
    UpdateRegistrationsFromBrandProfileInputTypeDef,
    UpdateRegistrationsFromBrandProfileOutputTypeDef,
    ValidateNotifyCodeVerificationInputTypeDef,
    ValidateNotifyCodeVerificationOutputTypeDef,
)
from .waiter import BrandProfileActiveWaiter, JobSuccessWaiter

if sys.version_info >= (3, 12):
    from typing import Literal, Self, Unpack
else:
    from typing_extensions import Literal, Self, Unpack


__all__ = ("EndUserMessagingClient",)


class Exceptions(BaseClientExceptions):
    AccessDeniedException: type[BotocoreClientError]
    ClientError: type[BotocoreClientError]
    ConflictException: type[BotocoreClientError]
    InternalServerException: type[BotocoreClientError]
    ResourceNotFoundException: type[BotocoreClientError]
    ServiceQuotaExceededException: type[BotocoreClientError]
    ThrottlingException: type[BotocoreClientError]
    ValidationException: type[BotocoreClientError]


class EndUserMessagingClient(AioBaseClient):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/endusermessaging.html#EndUserMessaging.Client)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_endusermessaging/client/)
    """

    meta: ClientMeta

    @property
    def exceptions(self) -> Exceptions:
        """
        EndUserMessagingClient exceptions.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/endusermessaging.html#EndUserMessaging.Client)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_endusermessaging/client/#exceptions)
        """

    def can_paginate(self, operation_name: str) -> bool:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/endusermessaging/client/can_paginate.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_endusermessaging/client/#can_paginate)
        """

    async def generate_presigned_url(
        self,
        ClientMethod: str,
        Params: Mapping[str, Any] = ...,
        ExpiresIn: int = 3600,
        HttpMethod: str = ...,
    ) -> str:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/endusermessaging/client/generate_presigned_url.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_endusermessaging/client/#generate_presigned_url)
        """

    async def create_agreement_acceptance(
        self, **kwargs: Unpack[CreateAgreementAcceptanceInputTypeDef]
    ) -> CreateAgreementAcceptanceOutputTypeDef:
        """
        Accepts an agreement for your account.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/endusermessaging/client/create_agreement_acceptance.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_endusermessaging/client/#create_agreement_acceptance)
        """

    async def create_brand_profile(
        self, **kwargs: Unpack[CreateBrandProfileInputTypeDef]
    ) -> CreateBrandProfileOutputTypeDef:
        """
        Creates a brand profile.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/endusermessaging/client/create_brand_profile.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_endusermessaging/client/#create_brand_profile)
        """

    async def create_brand_profile_attributes(
        self, **kwargs: Unpack[CreateBrandProfileAttributesInputTypeDef]
    ) -> CreateBrandProfileAttributesOutputTypeDef:
        """
        Creates up to 10 attributes for a brand profile in a single request.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/endusermessaging/client/create_brand_profile_attributes.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_endusermessaging/client/#create_brand_profile_attributes)
        """

    async def create_brand_profile_from_registration(
        self, **kwargs: Unpack[CreateBrandProfileFromRegistrationInputTypeDef]
    ) -> CreateBrandProfileFromRegistrationOutputTypeDef:
        """
        Creates a brand profile and populates its attributes from an existing
        registration.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/endusermessaging/client/create_brand_profile_from_registration.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_endusermessaging/client/#create_brand_profile_from_registration)
        """

    async def create_notify_code_configuration(
        self, **kwargs: Unpack[CreateNotifyCodeConfigurationInputTypeDef]
    ) -> CreateNotifyCodeConfigurationOutputTypeDef:
        """
        Creates a notify code configuration.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/endusermessaging/client/create_notify_code_configuration.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_endusermessaging/client/#create_notify_code_configuration)
        """

    async def create_registrations_from_brand_profile(
        self, **kwargs: Unpack[CreateRegistrationsFromBrandProfileInputTypeDef]
    ) -> CreateRegistrationsFromBrandProfileOutputTypeDef:
        """
        Creates one or more registrations in the DRAFT state and prefills their fields
        from the attributes of a brand profile.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/endusermessaging/client/create_registrations_from_brand_profile.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_endusermessaging/client/#create_registrations_from_brand_profile)
        """

    async def delete_agreement_acceptance(
        self, **kwargs: Unpack[DeleteAgreementAcceptanceInputTypeDef]
    ) -> dict[str, Any]:
        """
        Deletes an agreement acceptance.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/endusermessaging/client/delete_agreement_acceptance.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_endusermessaging/client/#delete_agreement_acceptance)
        """

    async def delete_brand_profile(
        self, **kwargs: Unpack[DeleteBrandProfileInputTypeDef]
    ) -> DeleteBrandProfileOutputTypeDef:
        """
        Deletes a brand profile.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/endusermessaging/client/delete_brand_profile.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_endusermessaging/client/#delete_brand_profile)
        """

    async def delete_brand_profile_attribute(
        self, **kwargs: Unpack[DeleteBrandProfileAttributeInputTypeDef]
    ) -> DeleteBrandProfileAttributeOutputTypeDef:
        """
        Deletes a brand profile attribute.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/endusermessaging/client/delete_brand_profile_attribute.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_endusermessaging/client/#delete_brand_profile_attribute)
        """

    async def delete_notify_code_configuration(
        self, **kwargs: Unpack[DeleteNotifyCodeConfigurationInputTypeDef]
    ) -> dict[str, Any]:
        """
        Deletes a notify code configuration.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/endusermessaging/client/delete_notify_code_configuration.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_endusermessaging/client/#delete_notify_code_configuration)
        """

    async def get_agreement(
        self, **kwargs: Unpack[GetAgreementInputTypeDef]
    ) -> GetAgreementOutputTypeDef:
        """
        Retrieves an agreement, including a presigned URL for its document.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/endusermessaging/client/get_agreement.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_endusermessaging/client/#get_agreement)
        """

    async def get_agreement_acceptance(
        self, **kwargs: Unpack[GetAgreementAcceptanceInputTypeDef]
    ) -> GetAgreementAcceptanceOutputTypeDef:
        """
        Retrieves an agreement acceptance.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/endusermessaging/client/get_agreement_acceptance.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_endusermessaging/client/#get_agreement_acceptance)
        """

    async def get_brand_profile(
        self, **kwargs: Unpack[GetBrandProfileInputTypeDef]
    ) -> GetBrandProfileOutputTypeDef:
        """
        Retrieves the metadata for a brand profile, including its name, status,
        deletion protection setting, and timestamps.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/endusermessaging/client/get_brand_profile.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_endusermessaging/client/#get_brand_profile)
        """

    async def get_brand_profile_attribute(
        self, **kwargs: Unpack[GetBrandProfileAttributeInputTypeDef]
    ) -> GetBrandProfileAttributeOutputTypeDef:
        """
        Retrieves a single brand profile attribute.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/endusermessaging/client/get_brand_profile_attribute.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_endusermessaging/client/#get_brand_profile_attribute)
        """

    async def get_job(self, **kwargs: Unpack[GetJobInputTypeDef]) -> JobTypeDef:
        """
        Retrieves the current state of an asynchronous job, including its status and
        any resources that it created or updated.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/endusermessaging/client/get_job.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_endusermessaging/client/#get_job)
        """

    async def get_notify_code_configuration(
        self, **kwargs: Unpack[GetNotifyCodeConfigurationInputTypeDef]
    ) -> GetNotifyCodeConfigurationOutputTypeDef:
        """
        Retrieves a notify code configuration.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/endusermessaging/client/get_notify_code_configuration.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_endusermessaging/client/#get_notify_code_configuration)
        """

    async def list_agreement_acceptances(
        self, **kwargs: Unpack[ListAgreementAcceptancesInputTypeDef]
    ) -> ListAgreementAcceptancesOutputTypeDef:
        """
        Retrieves a paginated list of the agreement acceptances in your account.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/endusermessaging/client/list_agreement_acceptances.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_endusermessaging/client/#list_agreement_acceptances)
        """

    async def list_agreements(
        self, **kwargs: Unpack[ListAgreementsInputTypeDef]
    ) -> ListAgreementsOutputTypeDef:
        """
        Retrieves a paginated list of agreements.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/endusermessaging/client/list_agreements.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_endusermessaging/client/#list_agreements)
        """

    async def list_brand_profile_attributes(
        self, **kwargs: Unpack[ListBrandProfileAttributesInputTypeDef]
    ) -> ListBrandProfileAttributesOutputTypeDef:
        """
        Retrieves a paginated list of the attributes for a brand profile.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/endusermessaging/client/list_brand_profile_attributes.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_endusermessaging/client/#list_brand_profile_attributes)
        """

    async def list_brand_profiles(
        self, **kwargs: Unpack[ListBrandProfilesInputTypeDef]
    ) -> ListBrandProfilesOutputTypeDef:
        """
        Retrieves a paginated list of the brand profiles in your account.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/endusermessaging/client/list_brand_profiles.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_endusermessaging/client/#list_brand_profiles)
        """

    async def list_jobs(self, **kwargs: Unpack[ListJobsInputTypeDef]) -> ListJobsOutputTypeDef:
        """
        Retrieves a paginated list of the asynchronous jobs in your account.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/endusermessaging/client/list_jobs.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_endusermessaging/client/#list_jobs)
        """

    async def list_notify_code_configurations(
        self, **kwargs: Unpack[ListNotifyCodeConfigurationsInputTypeDef]
    ) -> ListNotifyCodeConfigurationsOutputTypeDef:
        """
        Retrieves a paginated list of the notify code configurations in your account.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/endusermessaging/client/list_notify_code_configurations.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_endusermessaging/client/#list_notify_code_configurations)
        """

    async def list_registrations_from_brand_profile(
        self, **kwargs: Unpack[ListRegistrationsFromBrandProfileInputTypeDef]
    ) -> ListRegistrationsFromBrandProfileOutputTypeDef:
        """
        Retrieves a paginated list of the registrations that were created from a brand
        profile through the synchronization operations.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/endusermessaging/client/list_registrations_from_brand_profile.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_endusermessaging/client/#list_registrations_from_brand_profile)
        """

    async def list_tags_for_resource(
        self, **kwargs: Unpack[ListTagsForResourceInputTypeDef]
    ) -> ListTagsForResourceOutputTypeDef:
        """
        Retrieves the tags that are associated with a resource.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/endusermessaging/client/list_tags_for_resource.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_endusermessaging/client/#list_tags_for_resource)
        """

    async def send_notify_code_verification(
        self, **kwargs: Unpack[SendNotifyCodeVerificationInputTypeDef]
    ) -> SendNotifyCodeVerificationOutputTypeDef:
        """
        Generates a one-time passcode and delivers it to a recipient over the requested
        channel.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/endusermessaging/client/send_notify_code_verification.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_endusermessaging/client/#send_notify_code_verification)
        """

    async def tag_resource(self, **kwargs: Unpack[TagResourceInputTypeDef]) -> dict[str, Any]:
        """
        Adds or overwrites the tags on a resource.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/endusermessaging/client/tag_resource.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_endusermessaging/client/#tag_resource)
        """

    async def untag_resource(self, **kwargs: Unpack[UntagResourceInputTypeDef]) -> dict[str, Any]:
        """
        Removes the specified tags from a resource.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/endusermessaging/client/untag_resource.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_endusermessaging/client/#untag_resource)
        """

    async def update_agreement_acceptance(
        self, **kwargs: Unpack[UpdateAgreementAcceptanceInputTypeDef]
    ) -> UpdateAgreementAcceptanceOutputTypeDef:
        """
        Withdraws an agreement acceptance, accepts again after a withdrawal, or accepts
        the latest version of the agreement.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/endusermessaging/client/update_agreement_acceptance.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_endusermessaging/client/#update_agreement_acceptance)
        """

    async def update_brand_profile(
        self, **kwargs: Unpack[UpdateBrandProfileInputTypeDef]
    ) -> UpdateBrandProfileOutputTypeDef:
        """
        Updates the name or the deletion protection setting of a brand profile.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/endusermessaging/client/update_brand_profile.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_endusermessaging/client/#update_brand_profile)
        """

    async def update_brand_profile_attribute(
        self, **kwargs: Unpack[UpdateBrandProfileAttributeInputTypeDef]
    ) -> UpdateBrandProfileAttributeOutputTypeDef:
        """
        Updates the value, description, or category of an existing brand profile
        attribute.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/endusermessaging/client/update_brand_profile_attribute.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_endusermessaging/client/#update_brand_profile_attribute)
        """

    async def update_brand_profile_from_registration(
        self, **kwargs: Unpack[UpdateBrandProfileFromRegistrationInputTypeDef]
    ) -> UpdateBrandProfileFromRegistrationOutputTypeDef:
        """
        Imports or refreshes the attributes of an existing brand profile from an
        existing registration.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/endusermessaging/client/update_brand_profile_from_registration.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_endusermessaging/client/#update_brand_profile_from_registration)
        """

    async def update_notify_code_configuration(
        self, **kwargs: Unpack[UpdateNotifyCodeConfigurationInputTypeDef]
    ) -> UpdateNotifyCodeConfigurationOutputTypeDef:
        """
        Updates the mutable fields of a notify code configuration.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/endusermessaging/client/update_notify_code_configuration.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_endusermessaging/client/#update_notify_code_configuration)
        """

    async def update_registrations_from_brand_profile(
        self, **kwargs: Unpack[UpdateRegistrationsFromBrandProfileInputTypeDef]
    ) -> UpdateRegistrationsFromBrandProfileOutputTypeDef:
        """
        Repushes the attributes of a brand profile into existing DRAFT registrations.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/endusermessaging/client/update_registrations_from_brand_profile.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_endusermessaging/client/#update_registrations_from_brand_profile)
        """

    async def validate_notify_code_verification(
        self, **kwargs: Unpack[ValidateNotifyCodeVerificationInputTypeDef]
    ) -> ValidateNotifyCodeVerificationOutputTypeDef:
        """
        Validates a one-time passcode that a recipient submitted.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/endusermessaging/client/validate_notify_code_verification.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_endusermessaging/client/#validate_notify_code_verification)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_agreement_acceptances"]
    ) -> ListAgreementAcceptancesPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/endusermessaging/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_endusermessaging/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_agreements"]
    ) -> ListAgreementsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/endusermessaging/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_endusermessaging/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_brand_profile_attributes"]
    ) -> ListBrandProfileAttributesPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/endusermessaging/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_endusermessaging/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_brand_profiles"]
    ) -> ListBrandProfilesPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/endusermessaging/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_endusermessaging/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_jobs"]
    ) -> ListJobsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/endusermessaging/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_endusermessaging/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_notify_code_configurations"]
    ) -> ListNotifyCodeConfigurationsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/endusermessaging/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_endusermessaging/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_registrations_from_brand_profile"]
    ) -> ListRegistrationsFromBrandProfilePaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/endusermessaging/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_endusermessaging/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_waiter(  # type: ignore[override]
        self, waiter_name: Literal["brand_profile_active"]
    ) -> BrandProfileActiveWaiter:
        """
        Returns an object that can wait for some condition.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/endusermessaging/client/get_waiter.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_endusermessaging/client/#get_waiter)
        """

    @overload  # type: ignore[override]
    def get_waiter(  # type: ignore[override]
        self, waiter_name: Literal["job_success"]
    ) -> JobSuccessWaiter:
        """
        Returns an object that can wait for some condition.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/endusermessaging/client/get_waiter.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_endusermessaging/client/#get_waiter)
        """

    async def __aenter__(self) -> Self:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/endusermessaging.html#EndUserMessaging.Client)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_endusermessaging/client/)
        """

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/endusermessaging.html#EndUserMessaging.Client)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_endusermessaging/client/)
        """
