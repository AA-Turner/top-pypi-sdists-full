"""
Type annotations for billing service client paginators.

[Documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_billing/paginators/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from aiobotocore.session import get_session

    from types_aiobotocore_billing.client import BillingClient
    from types_aiobotocore_billing.paginator import (
        GetCreditAllocationHistoryPaginator,
        ListBillingViewSegmentsPaginator,
        ListBillingViewsPaginator,
        ListBusinessSupportAccountChargesPaginator,
        ListBusinessSupportSubscriptionHistoryPaginator,
        ListContractsPaginator,
        ListContractualInvestmentAttestationsPaginator,
        ListContractualInvestmentSummariesPaginator,
        ListContractualInvestmentsPaginator,
        ListEnterpriseSupportLinkedAccountChargesPaginator,
        ListSourceViewsForBillingViewPaginator,
    )

    session = get_session()
    with session.create_client("billing") as client:
        client: BillingClient

        get_credit_allocation_history_paginator: GetCreditAllocationHistoryPaginator = client.get_paginator("get_credit_allocation_history")
        list_billing_view_segments_paginator: ListBillingViewSegmentsPaginator = client.get_paginator("list_billing_view_segments")
        list_billing_views_paginator: ListBillingViewsPaginator = client.get_paginator("list_billing_views")
        list_business_support_account_charges_paginator: ListBusinessSupportAccountChargesPaginator = client.get_paginator("list_business_support_account_charges")
        list_business_support_subscription_history_paginator: ListBusinessSupportSubscriptionHistoryPaginator = client.get_paginator("list_business_support_subscription_history")
        list_contracts_paginator: ListContractsPaginator = client.get_paginator("list_contracts")
        list_contractual_investment_attestations_paginator: ListContractualInvestmentAttestationsPaginator = client.get_paginator("list_contractual_investment_attestations")
        list_contractual_investment_summaries_paginator: ListContractualInvestmentSummariesPaginator = client.get_paginator("list_contractual_investment_summaries")
        list_contractual_investments_paginator: ListContractualInvestmentsPaginator = client.get_paginator("list_contractual_investments")
        list_enterprise_support_linked_account_charges_paginator: ListEnterpriseSupportLinkedAccountChargesPaginator = client.get_paginator("list_enterprise_support_linked_account_charges")
        list_source_views_for_billing_view_paginator: ListSourceViewsForBillingViewPaginator = client.get_paginator("list_source_views_for_billing_view")
    ```
"""

from __future__ import annotations

import sys
from typing import TYPE_CHECKING

from aiobotocore.paginate import AioPageIterator, AioPaginator

from .type_defs import (
    GetCreditAllocationHistoryRequestPaginateTypeDef,
    GetCreditAllocationHistoryResponseTypeDef,
    ListBillingViewSegmentsRequestPaginateTypeDef,
    ListBillingViewSegmentsResponseTypeDef,
    ListBillingViewsRequestPaginateTypeDef,
    ListBillingViewsResponseTypeDef,
    ListBusinessSupportAccountChargesRequestPaginateTypeDef,
    ListBusinessSupportAccountChargesResponseTypeDef,
    ListBusinessSupportSubscriptionHistoryRequestPaginateTypeDef,
    ListBusinessSupportSubscriptionHistoryResponseTypeDef,
    ListContractsRequestPaginateTypeDef,
    ListContractsResponseTypeDef,
    ListContractualInvestmentAttestationsRequestPaginateTypeDef,
    ListContractualInvestmentAttestationsResponseTypeDef,
    ListContractualInvestmentsRequestPaginateTypeDef,
    ListContractualInvestmentsResponseTypeDef,
    ListContractualInvestmentSummariesRequestPaginateTypeDef,
    ListContractualInvestmentSummariesResponseTypeDef,
    ListEnterpriseSupportLinkedAccountChargesRequestPaginateTypeDef,
    ListEnterpriseSupportLinkedAccountChargesResponseTypeDef,
    ListSourceViewsForBillingViewRequestPaginateTypeDef,
    ListSourceViewsForBillingViewResponseTypeDef,
)

if sys.version_info >= (3, 12):
    from typing import Unpack
else:
    from typing_extensions import Unpack


__all__ = (
    "GetCreditAllocationHistoryPaginator",
    "ListBillingViewSegmentsPaginator",
    "ListBillingViewsPaginator",
    "ListBusinessSupportAccountChargesPaginator",
    "ListBusinessSupportSubscriptionHistoryPaginator",
    "ListContractsPaginator",
    "ListContractualInvestmentAttestationsPaginator",
    "ListContractualInvestmentSummariesPaginator",
    "ListContractualInvestmentsPaginator",
    "ListEnterpriseSupportLinkedAccountChargesPaginator",
    "ListSourceViewsForBillingViewPaginator",
)


if TYPE_CHECKING:
    _GetCreditAllocationHistoryPaginatorBase = AioPaginator[
        GetCreditAllocationHistoryResponseTypeDef
    ]
else:
    _GetCreditAllocationHistoryPaginatorBase = AioPaginator  # type: ignore[assignment]


class GetCreditAllocationHistoryPaginator(_GetCreditAllocationHistoryPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/billing/paginator/GetCreditAllocationHistory.html#Billing.Paginator.GetCreditAllocationHistory)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_billing/paginators/#getcreditallocationhistorypaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[GetCreditAllocationHistoryRequestPaginateTypeDef]
    ) -> AioPageIterator[GetCreditAllocationHistoryResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/billing/paginator/GetCreditAllocationHistory.html#Billing.Paginator.GetCreditAllocationHistory.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_billing/paginators/#getcreditallocationhistorypaginator)
        """


if TYPE_CHECKING:
    _ListBillingViewSegmentsPaginatorBase = AioPaginator[ListBillingViewSegmentsResponseTypeDef]
else:
    _ListBillingViewSegmentsPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListBillingViewSegmentsPaginator(_ListBillingViewSegmentsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/billing/paginator/ListBillingViewSegments.html#Billing.Paginator.ListBillingViewSegments)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_billing/paginators/#listbillingviewsegmentspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListBillingViewSegmentsRequestPaginateTypeDef]
    ) -> AioPageIterator[ListBillingViewSegmentsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/billing/paginator/ListBillingViewSegments.html#Billing.Paginator.ListBillingViewSegments.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_billing/paginators/#listbillingviewsegmentspaginator)
        """


if TYPE_CHECKING:
    _ListBillingViewsPaginatorBase = AioPaginator[ListBillingViewsResponseTypeDef]
else:
    _ListBillingViewsPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListBillingViewsPaginator(_ListBillingViewsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/billing/paginator/ListBillingViews.html#Billing.Paginator.ListBillingViews)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_billing/paginators/#listbillingviewspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListBillingViewsRequestPaginateTypeDef]
    ) -> AioPageIterator[ListBillingViewsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/billing/paginator/ListBillingViews.html#Billing.Paginator.ListBillingViews.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_billing/paginators/#listbillingviewspaginator)
        """


if TYPE_CHECKING:
    _ListBusinessSupportAccountChargesPaginatorBase = AioPaginator[
        ListBusinessSupportAccountChargesResponseTypeDef
    ]
else:
    _ListBusinessSupportAccountChargesPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListBusinessSupportAccountChargesPaginator(_ListBusinessSupportAccountChargesPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/billing/paginator/ListBusinessSupportAccountCharges.html#Billing.Paginator.ListBusinessSupportAccountCharges)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_billing/paginators/#listbusinesssupportaccountchargespaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListBusinessSupportAccountChargesRequestPaginateTypeDef]
    ) -> AioPageIterator[ListBusinessSupportAccountChargesResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/billing/paginator/ListBusinessSupportAccountCharges.html#Billing.Paginator.ListBusinessSupportAccountCharges.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_billing/paginators/#listbusinesssupportaccountchargespaginator)
        """


if TYPE_CHECKING:
    _ListBusinessSupportSubscriptionHistoryPaginatorBase = AioPaginator[
        ListBusinessSupportSubscriptionHistoryResponseTypeDef
    ]
else:
    _ListBusinessSupportSubscriptionHistoryPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListBusinessSupportSubscriptionHistoryPaginator(
    _ListBusinessSupportSubscriptionHistoryPaginatorBase
):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/billing/paginator/ListBusinessSupportSubscriptionHistory.html#Billing.Paginator.ListBusinessSupportSubscriptionHistory)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_billing/paginators/#listbusinesssupportsubscriptionhistorypaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListBusinessSupportSubscriptionHistoryRequestPaginateTypeDef]
    ) -> AioPageIterator[ListBusinessSupportSubscriptionHistoryResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/billing/paginator/ListBusinessSupportSubscriptionHistory.html#Billing.Paginator.ListBusinessSupportSubscriptionHistory.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_billing/paginators/#listbusinesssupportsubscriptionhistorypaginator)
        """


if TYPE_CHECKING:
    _ListContractsPaginatorBase = AioPaginator[ListContractsResponseTypeDef]
else:
    _ListContractsPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListContractsPaginator(_ListContractsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/billing/paginator/ListContracts.html#Billing.Paginator.ListContracts)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_billing/paginators/#listcontractspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListContractsRequestPaginateTypeDef]
    ) -> AioPageIterator[ListContractsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/billing/paginator/ListContracts.html#Billing.Paginator.ListContracts.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_billing/paginators/#listcontractspaginator)
        """


if TYPE_CHECKING:
    _ListContractualInvestmentAttestationsPaginatorBase = AioPaginator[
        ListContractualInvestmentAttestationsResponseTypeDef
    ]
else:
    _ListContractualInvestmentAttestationsPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListContractualInvestmentAttestationsPaginator(
    _ListContractualInvestmentAttestationsPaginatorBase
):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/billing/paginator/ListContractualInvestmentAttestations.html#Billing.Paginator.ListContractualInvestmentAttestations)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_billing/paginators/#listcontractualinvestmentattestationspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListContractualInvestmentAttestationsRequestPaginateTypeDef]
    ) -> AioPageIterator[ListContractualInvestmentAttestationsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/billing/paginator/ListContractualInvestmentAttestations.html#Billing.Paginator.ListContractualInvestmentAttestations.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_billing/paginators/#listcontractualinvestmentattestationspaginator)
        """


if TYPE_CHECKING:
    _ListContractualInvestmentSummariesPaginatorBase = AioPaginator[
        ListContractualInvestmentSummariesResponseTypeDef
    ]
else:
    _ListContractualInvestmentSummariesPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListContractualInvestmentSummariesPaginator(_ListContractualInvestmentSummariesPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/billing/paginator/ListContractualInvestmentSummaries.html#Billing.Paginator.ListContractualInvestmentSummaries)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_billing/paginators/#listcontractualinvestmentsummariespaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListContractualInvestmentSummariesRequestPaginateTypeDef]
    ) -> AioPageIterator[ListContractualInvestmentSummariesResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/billing/paginator/ListContractualInvestmentSummaries.html#Billing.Paginator.ListContractualInvestmentSummaries.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_billing/paginators/#listcontractualinvestmentsummariespaginator)
        """


if TYPE_CHECKING:
    _ListContractualInvestmentsPaginatorBase = AioPaginator[
        ListContractualInvestmentsResponseTypeDef
    ]
else:
    _ListContractualInvestmentsPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListContractualInvestmentsPaginator(_ListContractualInvestmentsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/billing/paginator/ListContractualInvestments.html#Billing.Paginator.ListContractualInvestments)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_billing/paginators/#listcontractualinvestmentspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListContractualInvestmentsRequestPaginateTypeDef]
    ) -> AioPageIterator[ListContractualInvestmentsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/billing/paginator/ListContractualInvestments.html#Billing.Paginator.ListContractualInvestments.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_billing/paginators/#listcontractualinvestmentspaginator)
        """


if TYPE_CHECKING:
    _ListEnterpriseSupportLinkedAccountChargesPaginatorBase = AioPaginator[
        ListEnterpriseSupportLinkedAccountChargesResponseTypeDef
    ]
else:
    _ListEnterpriseSupportLinkedAccountChargesPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListEnterpriseSupportLinkedAccountChargesPaginator(
    _ListEnterpriseSupportLinkedAccountChargesPaginatorBase
):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/billing/paginator/ListEnterpriseSupportLinkedAccountCharges.html#Billing.Paginator.ListEnterpriseSupportLinkedAccountCharges)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_billing/paginators/#listenterprisesupportlinkedaccountchargespaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListEnterpriseSupportLinkedAccountChargesRequestPaginateTypeDef]
    ) -> AioPageIterator[ListEnterpriseSupportLinkedAccountChargesResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/billing/paginator/ListEnterpriseSupportLinkedAccountCharges.html#Billing.Paginator.ListEnterpriseSupportLinkedAccountCharges.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_billing/paginators/#listenterprisesupportlinkedaccountchargespaginator)
        """


if TYPE_CHECKING:
    _ListSourceViewsForBillingViewPaginatorBase = AioPaginator[
        ListSourceViewsForBillingViewResponseTypeDef
    ]
else:
    _ListSourceViewsForBillingViewPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListSourceViewsForBillingViewPaginator(_ListSourceViewsForBillingViewPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/billing/paginator/ListSourceViewsForBillingView.html#Billing.Paginator.ListSourceViewsForBillingView)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_billing/paginators/#listsourceviewsforbillingviewpaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListSourceViewsForBillingViewRequestPaginateTypeDef]
    ) -> AioPageIterator[ListSourceViewsForBillingViewResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/billing/paginator/ListSourceViewsForBillingView.html#Billing.Paginator.ListSourceViewsForBillingView.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_billing/paginators/#listsourceviewsforbillingviewpaginator)
        """
