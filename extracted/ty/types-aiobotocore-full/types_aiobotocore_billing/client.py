"""
Type annotations for billing service Client.

[Documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_billing/client/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from aiobotocore.session import get_session
    from types_aiobotocore_billing.client import BillingClient

    session = get_session()
    async with session.create_client("billing") as client:
        client: BillingClient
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
    GetCreditAllocationHistoryPaginator,
    ListBillingViewSegmentsPaginator,
    ListBillingViewsPaginator,
    ListBusinessSupportAccountChargesPaginator,
    ListBusinessSupportSubscriptionHistoryPaginator,
    ListContractsPaginator,
    ListContractualInvestmentAttestationsPaginator,
    ListContractualInvestmentsPaginator,
    ListContractualInvestmentSummariesPaginator,
    ListEnterpriseSupportLinkedAccountChargesPaginator,
    ListSourceViewsForBillingViewPaginator,
)
from .type_defs import (
    AssociateContractRequestTypeDef,
    AssociateSourceViewsRequestTypeDef,
    AssociateSourceViewsResponseTypeDef,
    CancelContractualInvestmentAttestationRequestTypeDef,
    CreateBillingViewRequestTypeDef,
    CreateBillingViewResponseTypeDef,
    CreateContractualInvestmentAttestationRequestTypeDef,
    CreateContractualInvestmentAttestationResponseTypeDef,
    DeleteBillingViewRequestTypeDef,
    DeleteBillingViewResponseTypeDef,
    DisassociateContractRequestTypeDef,
    DisassociateSourceViewsRequestTypeDef,
    DisassociateSourceViewsResponseTypeDef,
    GetBillingPreferencesRequestTypeDef,
    GetBillingPreferencesResponseTypeDef,
    GetBillingViewRequestTypeDef,
    GetBillingViewResponseTypeDef,
    GetContractInformationRequestTypeDef,
    GetContractInformationResponseTypeDef,
    GetCreditAllocationHistoryRequestTypeDef,
    GetCreditAllocationHistoryResponseTypeDef,
    GetCreditsRequestTypeDef,
    GetCreditsResponseTypeDef,
    GetEnterpriseSupportChargeSummaryRequestTypeDef,
    GetEnterpriseSupportChargeSummaryResponseTypeDef,
    GetEnterpriseSupportContractDetailsRequestTypeDef,
    GetEnterpriseSupportContractDetailsResponseTypeDef,
    GetResourcePolicyRequestTypeDef,
    GetResourcePolicyResponseTypeDef,
    ListBillingViewSegmentsRequestTypeDef,
    ListBillingViewSegmentsResponseTypeDef,
    ListBillingViewsRequestTypeDef,
    ListBillingViewsResponseTypeDef,
    ListBusinessSupportAccountChargesRequestTypeDef,
    ListBusinessSupportAccountChargesResponseTypeDef,
    ListBusinessSupportSubscriptionHistoryRequestTypeDef,
    ListBusinessSupportSubscriptionHistoryResponseTypeDef,
    ListContractsRequestTypeDef,
    ListContractsResponseTypeDef,
    ListContractualInvestmentAttestationsRequestTypeDef,
    ListContractualInvestmentAttestationsResponseTypeDef,
    ListContractualInvestmentsRequestTypeDef,
    ListContractualInvestmentsResponseTypeDef,
    ListContractualInvestmentSummariesRequestTypeDef,
    ListContractualInvestmentSummariesResponseTypeDef,
    ListEnterpriseSupportLinkedAccountChargesRequestTypeDef,
    ListEnterpriseSupportLinkedAccountChargesResponseTypeDef,
    ListSourceViewsForBillingViewRequestTypeDef,
    ListSourceViewsForBillingViewResponseTypeDef,
    ListTagsForResourceRequestTypeDef,
    ListTagsForResourceResponseTypeDef,
    RedeemCreditsRequestTypeDef,
    SplitCreditRequestTypeDef,
    SplitCreditResponseTypeDef,
    TagResourceRequestTypeDef,
    TransferCreditRequestTypeDef,
    TransferCreditResponseTypeDef,
    UntagResourceRequestTypeDef,
    UpdateBillingPreferencesRequestTypeDef,
    UpdateBillingViewRequestTypeDef,
    UpdateBillingViewResponseTypeDef,
)

if sys.version_info >= (3, 12):
    from typing import Literal, Self, Unpack
else:
    from typing_extensions import Literal, Self, Unpack


__all__ = ("BillingClient",)


class Exceptions(BaseClientExceptions):
    AccessDeniedException: type[BotocoreClientError]
    BillingViewHealthStatusException: type[BotocoreClientError]
    ClientError: type[BotocoreClientError]
    ConflictException: type[BotocoreClientError]
    InternalServerException: type[BotocoreClientError]
    ResourceNotFoundException: type[BotocoreClientError]
    ServiceQuotaExceededException: type[BotocoreClientError]
    ThrottlingException: type[BotocoreClientError]
    ValidationException: type[BotocoreClientError]


class BillingClient(AioBaseClient):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/billing.html#Billing.Client)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_billing/client/)
    """

    meta: ClientMeta

    @property
    def exceptions(self) -> Exceptions:
        """
        BillingClient exceptions.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/billing.html#Billing.Client)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_billing/client/#exceptions)
        """

    def can_paginate(self, operation_name: str) -> bool:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/billing/client/can_paginate.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_billing/client/#can_paginate)
        """

    async def generate_presigned_url(
        self,
        ClientMethod: str,
        Params: Mapping[str, Any] = ...,
        ExpiresIn: int = 3600,
        HttpMethod: str = ...,
    ) -> str:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/billing/client/generate_presigned_url.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_billing/client/#generate_presigned_url)
        """

    async def associate_contract(
        self, **kwargs: Unpack[AssociateContractRequestTypeDef]
    ) -> dict[str, Any]:
        """
        Private Pricing contracts let eligible payer accounts manage private pricing
        agreements with Amazon Web Services.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/billing/client/associate_contract.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_billing/client/#associate_contract)
        """

    async def associate_source_views(
        self, **kwargs: Unpack[AssociateSourceViewsRequestTypeDef]
    ) -> AssociateSourceViewsResponseTypeDef:
        """
        Associates one or more source billing views with an existing billing view.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/billing/client/associate_source_views.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_billing/client/#associate_source_views)
        """

    async def cancel_contractual_investment_attestation(
        self, **kwargs: Unpack[CancelContractualInvestmentAttestationRequestTypeDef]
    ) -> dict[str, Any]:
        """
        Cancels a contractual investment attestation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/billing/client/cancel_contractual_investment_attestation.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_billing/client/#cancel_contractual_investment_attestation)
        """

    async def create_billing_view(
        self, **kwargs: Unpack[CreateBillingViewRequestTypeDef]
    ) -> CreateBillingViewResponseTypeDef:
        """
        Creates a billing view with the specified billing view attributes.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/billing/client/create_billing_view.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_billing/client/#create_billing_view)
        """

    async def create_contractual_investment_attestation(
        self, **kwargs: Unpack[CreateContractualInvestmentAttestationRequestTypeDef]
    ) -> CreateContractualInvestmentAttestationResponseTypeDef:
        """
        Creates an attestation that claims an investment award for a completed
        milestone or outcome within a private pricing contract.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/billing/client/create_contractual_investment_attestation.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_billing/client/#create_contractual_investment_attestation)
        """

    async def delete_billing_view(
        self, **kwargs: Unpack[DeleteBillingViewRequestTypeDef]
    ) -> DeleteBillingViewResponseTypeDef:
        """
        Deletes the specified billing view.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/billing/client/delete_billing_view.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_billing/client/#delete_billing_view)
        """

    async def disassociate_contract(
        self, **kwargs: Unpack[DisassociateContractRequestTypeDef]
    ) -> dict[str, Any]:
        """
        Removes the association between a private pricing contract and your Amazon Web
        Services account.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/billing/client/disassociate_contract.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_billing/client/#disassociate_contract)
        """

    async def disassociate_source_views(
        self, **kwargs: Unpack[DisassociateSourceViewsRequestTypeDef]
    ) -> DisassociateSourceViewsResponseTypeDef:
        """
        Removes the association between one or more source billing views and an
        existing billing view.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/billing/client/disassociate_source_views.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_billing/client/#disassociate_source_views)
        """

    async def get_billing_preferences(
        self, **kwargs: Unpack[GetBillingPreferencesRequestTypeDef]
    ) -> GetBillingPreferencesResponseTypeDef:
        """
        Retrieves billing preferences for the specified feature.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/billing/client/get_billing_preferences.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_billing/client/#get_billing_preferences)
        """

    async def get_billing_view(
        self, **kwargs: Unpack[GetBillingViewRequestTypeDef]
    ) -> GetBillingViewResponseTypeDef:
        """
        Returns the metadata associated to the specified billing view ARN.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/billing/client/get_billing_view.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_billing/client/#get_billing_view)
        """

    async def get_contract_information(
        self, **kwargs: Unpack[GetContractInformationRequestTypeDef]
    ) -> GetContractInformationResponseTypeDef:
        """
        Returns information about a specific private pricing contract, including its
        term (duration), eligible payer accounts, investment accounts, and legal
        entities.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/billing/client/get_contract_information.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_billing/client/#get_contract_information)
        """

    async def get_credit_allocation_history(
        self, **kwargs: Unpack[GetCreditAllocationHistoryRequestTypeDef]
    ) -> GetCreditAllocationHistoryResponseTypeDef:
        """
        Returns the per-billing-month allocation history for credits applied to an
        Amazon Web Services account's bills.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/billing/client/get_credit_allocation_history.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_billing/client/#get_credit_allocation_history)
        """

    async def get_credits(
        self, **kwargs: Unpack[GetCreditsRequestTypeDef]
    ) -> GetCreditsResponseTypeDef:
        """
        Returns the list of Amazon Web Services account credits for the specified
        account.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/billing/client/get_credits.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_billing/client/#get_credits)
        """

    async def get_enterprise_support_charge_summary(
        self, **kwargs: Unpack[GetEnterpriseSupportChargeSummaryRequestTypeDef]
    ) -> GetEnterpriseSupportChargeSummaryResponseTypeDef:
        """
        Returns a summary of Enterprise Support data aggregated across all accounts in
        the Enterprise Support profile.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/billing/client/get_enterprise_support_charge_summary.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_billing/client/#get_enterprise_support_charge_summary)
        """

    async def get_enterprise_support_contract_details(
        self, **kwargs: Unpack[GetEnterpriseSupportContractDetailsRequestTypeDef]
    ) -> GetEnterpriseSupportContractDetailsResponseTypeDef:
        """
        Returns Enterprise Support contract details.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/billing/client/get_enterprise_support_contract_details.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_billing/client/#get_enterprise_support_contract_details)
        """

    async def get_resource_policy(
        self, **kwargs: Unpack[GetResourcePolicyRequestTypeDef]
    ) -> GetResourcePolicyResponseTypeDef:
        """
        Returns the resource-based policy document attached to the resource in
        <code>JSON</code> format.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/billing/client/get_resource_policy.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_billing/client/#get_resource_policy)
        """

    async def list_billing_view_segments(
        self, **kwargs: Unpack[ListBillingViewSegmentsRequestTypeDef]
    ) -> ListBillingViewSegmentsResponseTypeDef:
        """
        Lists the segments of a billing view over a given time period.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/billing/client/list_billing_view_segments.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_billing/client/#list_billing_view_segments)
        """

    async def list_billing_views(
        self, **kwargs: Unpack[ListBillingViewsRequestTypeDef]
    ) -> ListBillingViewsResponseTypeDef:
        """
        Lists the billing views available for a given time period.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/billing/client/list_billing_views.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_billing/client/#list_billing_views)
        """

    async def list_business_support_account_charges(
        self, **kwargs: Unpack[ListBusinessSupportAccountChargesRequestTypeDef]
    ) -> ListBusinessSupportAccountChargesResponseTypeDef:
        """
        Returns Business Support charges broken down at the linked account level for a
        given billing month.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/billing/client/list_business_support_account_charges.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_billing/client/#list_business_support_account_charges)
        """

    async def list_business_support_subscription_history(
        self, **kwargs: Unpack[ListBusinessSupportSubscriptionHistoryRequestTypeDef]
    ) -> ListBusinessSupportSubscriptionHistoryResponseTypeDef:
        """
        Returns the history of Business Support subscription contracts across accounts.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/billing/client/list_business_support_subscription_history.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_billing/client/#list_business_support_subscription_history)
        """

    async def list_contracts(
        self, **kwargs: Unpack[ListContractsRequestTypeDef]
    ) -> ListContractsResponseTypeDef:
        """
        Lists the private pricing contracts that your Amazon Web Services account is an
        eligible payer account of.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/billing/client/list_contracts.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_billing/client/#list_contracts)
        """

    async def list_contractual_investment_attestations(
        self, **kwargs: Unpack[ListContractualInvestmentAttestationsRequestTypeDef]
    ) -> ListContractualInvestmentAttestationsResponseTypeDef:
        """
        Lists the investment attestations submitted under a specific private pricing
        contract.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/billing/client/list_contractual_investment_attestations.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_billing/client/#list_contractual_investment_attestations)
        """

    async def list_contractual_investment_summaries(
        self, **kwargs: Unpack[ListContractualInvestmentSummariesRequestTypeDef]
    ) -> ListContractualInvestmentSummariesResponseTypeDef:
        """
        Lists the investment summaries within a specific private pricing contract.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/billing/client/list_contractual_investment_summaries.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_billing/client/#list_contractual_investment_summaries)
        """

    async def list_contractual_investments(
        self, **kwargs: Unpack[ListContractualInvestmentsRequestTypeDef]
    ) -> ListContractualInvestmentsResponseTypeDef:
        """
        Lists the investments within a specific investment summary.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/billing/client/list_contractual_investments.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_billing/client/#list_contractual_investments)
        """

    async def list_enterprise_support_linked_account_charges(
        self, **kwargs: Unpack[ListEnterpriseSupportLinkedAccountChargesRequestTypeDef]
    ) -> ListEnterpriseSupportLinkedAccountChargesResponseTypeDef:
        """
        Returns Support-eligible spend broken down at linked account level.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/billing/client/list_enterprise_support_linked_account_charges.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_billing/client/#list_enterprise_support_linked_account_charges)
        """

    async def list_source_views_for_billing_view(
        self, **kwargs: Unpack[ListSourceViewsForBillingViewRequestTypeDef]
    ) -> ListSourceViewsForBillingViewResponseTypeDef:
        """
        Lists the source views (managed Amazon Web Services billing views) associated
        with the billing view.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/billing/client/list_source_views_for_billing_view.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_billing/client/#list_source_views_for_billing_view)
        """

    async def list_tags_for_resource(
        self, **kwargs: Unpack[ListTagsForResourceRequestTypeDef]
    ) -> ListTagsForResourceResponseTypeDef:
        """
        Lists tags associated with the billing view resource.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/billing/client/list_tags_for_resource.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_billing/client/#list_tags_for_resource)
        """

    async def redeem_credits(self, **kwargs: Unpack[RedeemCreditsRequestTypeDef]) -> dict[str, Any]:
        """
        Redeems an Amazon Web Services promotional credit code on behalf of the calling
        account.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/billing/client/redeem_credits.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_billing/client/#redeem_credits)
        """

    async def split_credit(
        self, **kwargs: Unpack[SplitCreditRequestTypeDef]
    ) -> SplitCreditResponseTypeDef:
        """
        Splits the available balance of a credit into 2 to 99 new credits in the same
        account, and cancels the original credit.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/billing/client/split_credit.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_billing/client/#split_credit)
        """

    async def tag_resource(self, **kwargs: Unpack[TagResourceRequestTypeDef]) -> dict[str, Any]:
        """
        An API operation for adding one or more tags (key-value pairs) to a resource.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/billing/client/tag_resource.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_billing/client/#tag_resource)
        """

    async def transfer_credit(
        self, **kwargs: Unpack[TransferCreditRequestTypeDef]
    ) -> TransferCreditResponseTypeDef:
        """
        Moves a credit to another account in the same consolidated billing family.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/billing/client/transfer_credit.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_billing/client/#transfer_credit)
        """

    async def untag_resource(self, **kwargs: Unpack[UntagResourceRequestTypeDef]) -> dict[str, Any]:
        """
        Removes one or more tags from a resource.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/billing/client/untag_resource.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_billing/client/#untag_resource)
        """

    async def update_billing_preferences(
        self, **kwargs: Unpack[UpdateBillingPreferencesRequestTypeDef]
    ) -> dict[str, Any]:
        """
        Updates billing preferences for the specified feature.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/billing/client/update_billing_preferences.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_billing/client/#update_billing_preferences)
        """

    async def update_billing_view(
        self, **kwargs: Unpack[UpdateBillingViewRequestTypeDef]
    ) -> UpdateBillingViewResponseTypeDef:
        """
        An API to update the attributes of the billing view.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/billing/client/update_billing_view.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_billing/client/#update_billing_view)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["get_credit_allocation_history"]
    ) -> GetCreditAllocationHistoryPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/billing/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_billing/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_billing_view_segments"]
    ) -> ListBillingViewSegmentsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/billing/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_billing/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_billing_views"]
    ) -> ListBillingViewsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/billing/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_billing/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_business_support_account_charges"]
    ) -> ListBusinessSupportAccountChargesPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/billing/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_billing/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_business_support_subscription_history"]
    ) -> ListBusinessSupportSubscriptionHistoryPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/billing/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_billing/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_contracts"]
    ) -> ListContractsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/billing/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_billing/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_contractual_investment_attestations"]
    ) -> ListContractualInvestmentAttestationsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/billing/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_billing/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_contractual_investment_summaries"]
    ) -> ListContractualInvestmentSummariesPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/billing/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_billing/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_contractual_investments"]
    ) -> ListContractualInvestmentsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/billing/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_billing/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_enterprise_support_linked_account_charges"]
    ) -> ListEnterpriseSupportLinkedAccountChargesPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/billing/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_billing/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_source_views_for_billing_view"]
    ) -> ListSourceViewsForBillingViewPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/billing/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_billing/client/#get_paginator)
        """

    async def __aenter__(self) -> Self:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/billing.html#Billing.Client)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_billing/client/)
        """

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/billing.html#Billing.Client)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_billing/client/)
        """
