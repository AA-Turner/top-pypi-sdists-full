"""
Type annotations for bedrock-agentcore service client paginators.

[Documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_bedrock_agentcore/paginators/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from aiobotocore.session import get_session

    from types_aiobotocore_bedrock_agentcore.client import BedrockAgentCoreClient
    from types_aiobotocore_bedrock_agentcore.paginator import (
        ListABTestsPaginator,
        ListActorsPaginator,
        ListAgentInsightsPaginator,
        ListBatchEvaluationsPaginator,
        ListDatasetGenerationsPaginator,
        ListEventsPaginator,
        ListMemoryExtractionJobsPaginator,
        ListMemoryRecordsPaginator,
        ListPaymentInstrumentsPaginator,
        ListPaymentSessionsPaginator,
        ListRecommendationsPaginator,
        ListSessionsPaginator,
        RetrieveMemoryRecordsPaginator,
    )

    session = get_session()
    with session.create_client("bedrock-agentcore") as client:
        client: BedrockAgentCoreClient

        list_ab_tests_paginator: ListABTestsPaginator = client.get_paginator("list_ab_tests")
        list_actors_paginator: ListActorsPaginator = client.get_paginator("list_actors")
        list_agent_insights_paginator: ListAgentInsightsPaginator = client.get_paginator("list_agent_insights")
        list_batch_evaluations_paginator: ListBatchEvaluationsPaginator = client.get_paginator("list_batch_evaluations")
        list_dataset_generations_paginator: ListDatasetGenerationsPaginator = client.get_paginator("list_dataset_generations")
        list_events_paginator: ListEventsPaginator = client.get_paginator("list_events")
        list_memory_extraction_jobs_paginator: ListMemoryExtractionJobsPaginator = client.get_paginator("list_memory_extraction_jobs")
        list_memory_records_paginator: ListMemoryRecordsPaginator = client.get_paginator("list_memory_records")
        list_payment_instruments_paginator: ListPaymentInstrumentsPaginator = client.get_paginator("list_payment_instruments")
        list_payment_sessions_paginator: ListPaymentSessionsPaginator = client.get_paginator("list_payment_sessions")
        list_recommendations_paginator: ListRecommendationsPaginator = client.get_paginator("list_recommendations")
        list_sessions_paginator: ListSessionsPaginator = client.get_paginator("list_sessions")
        retrieve_memory_records_paginator: RetrieveMemoryRecordsPaginator = client.get_paginator("retrieve_memory_records")
    ```
"""

from __future__ import annotations

import sys
from typing import TYPE_CHECKING

from aiobotocore.paginate import AioPageIterator, AioPaginator

from .type_defs import (
    ListABTestsRequestPaginateTypeDef,
    ListABTestsResponseTypeDef,
    ListActorsInputPaginateTypeDef,
    ListActorsOutputTypeDef,
    ListAgentInsightsRequestPaginateTypeDef,
    ListAgentInsightsResponseTypeDef,
    ListBatchEvaluationsRequestPaginateTypeDef,
    ListBatchEvaluationsResponseTypeDef,
    ListDatasetGenerationsRequestPaginateTypeDef,
    ListDatasetGenerationsResponseTypeDef,
    ListEventsInputPaginateTypeDef,
    ListEventsOutputTypeDef,
    ListMemoryExtractionJobsInputPaginateTypeDef,
    ListMemoryExtractionJobsOutputTypeDef,
    ListMemoryRecordsInputPaginateTypeDef,
    ListMemoryRecordsOutputTypeDef,
    ListPaymentInstrumentsRequestPaginateTypeDef,
    ListPaymentInstrumentsResponseTypeDef,
    ListPaymentSessionsRequestPaginateTypeDef,
    ListPaymentSessionsResponseTypeDef,
    ListRecommendationsRequestPaginateTypeDef,
    ListRecommendationsResponseTypeDef,
    ListSessionsInputPaginateTypeDef,
    ListSessionsOutputTypeDef,
    RetrieveMemoryRecordsInputPaginateTypeDef,
    RetrieveMemoryRecordsOutputTypeDef,
)

if sys.version_info >= (3, 12):
    from typing import Unpack
else:
    from typing_extensions import Unpack


__all__ = (
    "ListABTestsPaginator",
    "ListActorsPaginator",
    "ListAgentInsightsPaginator",
    "ListBatchEvaluationsPaginator",
    "ListDatasetGenerationsPaginator",
    "ListEventsPaginator",
    "ListMemoryExtractionJobsPaginator",
    "ListMemoryRecordsPaginator",
    "ListPaymentInstrumentsPaginator",
    "ListPaymentSessionsPaginator",
    "ListRecommendationsPaginator",
    "ListSessionsPaginator",
    "RetrieveMemoryRecordsPaginator",
)


if TYPE_CHECKING:
    _ListABTestsPaginatorBase = AioPaginator[ListABTestsResponseTypeDef]
else:
    _ListABTestsPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListABTestsPaginator(_ListABTestsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/bedrock-agentcore/paginator/ListABTests.html#BedrockAgentCore.Paginator.ListABTests)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_bedrock_agentcore/paginators/#listabtestspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListABTestsRequestPaginateTypeDef]
    ) -> AioPageIterator[ListABTestsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/bedrock-agentcore/paginator/ListABTests.html#BedrockAgentCore.Paginator.ListABTests.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_bedrock_agentcore/paginators/#listabtestspaginator)
        """


if TYPE_CHECKING:
    _ListActorsPaginatorBase = AioPaginator[ListActorsOutputTypeDef]
else:
    _ListActorsPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListActorsPaginator(_ListActorsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/bedrock-agentcore/paginator/ListActors.html#BedrockAgentCore.Paginator.ListActors)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_bedrock_agentcore/paginators/#listactorspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListActorsInputPaginateTypeDef]
    ) -> AioPageIterator[ListActorsOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/bedrock-agentcore/paginator/ListActors.html#BedrockAgentCore.Paginator.ListActors.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_bedrock_agentcore/paginators/#listactorspaginator)
        """


if TYPE_CHECKING:
    _ListAgentInsightsPaginatorBase = AioPaginator[ListAgentInsightsResponseTypeDef]
else:
    _ListAgentInsightsPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListAgentInsightsPaginator(_ListAgentInsightsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/bedrock-agentcore/paginator/ListAgentInsights.html#BedrockAgentCore.Paginator.ListAgentInsights)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_bedrock_agentcore/paginators/#listagentinsightspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListAgentInsightsRequestPaginateTypeDef]
    ) -> AioPageIterator[ListAgentInsightsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/bedrock-agentcore/paginator/ListAgentInsights.html#BedrockAgentCore.Paginator.ListAgentInsights.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_bedrock_agentcore/paginators/#listagentinsightspaginator)
        """


if TYPE_CHECKING:
    _ListBatchEvaluationsPaginatorBase = AioPaginator[ListBatchEvaluationsResponseTypeDef]
else:
    _ListBatchEvaluationsPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListBatchEvaluationsPaginator(_ListBatchEvaluationsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/bedrock-agentcore/paginator/ListBatchEvaluations.html#BedrockAgentCore.Paginator.ListBatchEvaluations)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_bedrock_agentcore/paginators/#listbatchevaluationspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListBatchEvaluationsRequestPaginateTypeDef]
    ) -> AioPageIterator[ListBatchEvaluationsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/bedrock-agentcore/paginator/ListBatchEvaluations.html#BedrockAgentCore.Paginator.ListBatchEvaluations.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_bedrock_agentcore/paginators/#listbatchevaluationspaginator)
        """


if TYPE_CHECKING:
    _ListDatasetGenerationsPaginatorBase = AioPaginator[ListDatasetGenerationsResponseTypeDef]
else:
    _ListDatasetGenerationsPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListDatasetGenerationsPaginator(_ListDatasetGenerationsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/bedrock-agentcore/paginator/ListDatasetGenerations.html#BedrockAgentCore.Paginator.ListDatasetGenerations)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_bedrock_agentcore/paginators/#listdatasetgenerationspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListDatasetGenerationsRequestPaginateTypeDef]
    ) -> AioPageIterator[ListDatasetGenerationsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/bedrock-agentcore/paginator/ListDatasetGenerations.html#BedrockAgentCore.Paginator.ListDatasetGenerations.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_bedrock_agentcore/paginators/#listdatasetgenerationspaginator)
        """


if TYPE_CHECKING:
    _ListEventsPaginatorBase = AioPaginator[ListEventsOutputTypeDef]
else:
    _ListEventsPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListEventsPaginator(_ListEventsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/bedrock-agentcore/paginator/ListEvents.html#BedrockAgentCore.Paginator.ListEvents)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_bedrock_agentcore/paginators/#listeventspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListEventsInputPaginateTypeDef]
    ) -> AioPageIterator[ListEventsOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/bedrock-agentcore/paginator/ListEvents.html#BedrockAgentCore.Paginator.ListEvents.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_bedrock_agentcore/paginators/#listeventspaginator)
        """


if TYPE_CHECKING:
    _ListMemoryExtractionJobsPaginatorBase = AioPaginator[ListMemoryExtractionJobsOutputTypeDef]
else:
    _ListMemoryExtractionJobsPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListMemoryExtractionJobsPaginator(_ListMemoryExtractionJobsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/bedrock-agentcore/paginator/ListMemoryExtractionJobs.html#BedrockAgentCore.Paginator.ListMemoryExtractionJobs)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_bedrock_agentcore/paginators/#listmemoryextractionjobspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListMemoryExtractionJobsInputPaginateTypeDef]
    ) -> AioPageIterator[ListMemoryExtractionJobsOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/bedrock-agentcore/paginator/ListMemoryExtractionJobs.html#BedrockAgentCore.Paginator.ListMemoryExtractionJobs.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_bedrock_agentcore/paginators/#listmemoryextractionjobspaginator)
        """


if TYPE_CHECKING:
    _ListMemoryRecordsPaginatorBase = AioPaginator[ListMemoryRecordsOutputTypeDef]
else:
    _ListMemoryRecordsPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListMemoryRecordsPaginator(_ListMemoryRecordsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/bedrock-agentcore/paginator/ListMemoryRecords.html#BedrockAgentCore.Paginator.ListMemoryRecords)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_bedrock_agentcore/paginators/#listmemoryrecordspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListMemoryRecordsInputPaginateTypeDef]
    ) -> AioPageIterator[ListMemoryRecordsOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/bedrock-agentcore/paginator/ListMemoryRecords.html#BedrockAgentCore.Paginator.ListMemoryRecords.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_bedrock_agentcore/paginators/#listmemoryrecordspaginator)
        """


if TYPE_CHECKING:
    _ListPaymentInstrumentsPaginatorBase = AioPaginator[ListPaymentInstrumentsResponseTypeDef]
else:
    _ListPaymentInstrumentsPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListPaymentInstrumentsPaginator(_ListPaymentInstrumentsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/bedrock-agentcore/paginator/ListPaymentInstruments.html#BedrockAgentCore.Paginator.ListPaymentInstruments)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_bedrock_agentcore/paginators/#listpaymentinstrumentspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListPaymentInstrumentsRequestPaginateTypeDef]
    ) -> AioPageIterator[ListPaymentInstrumentsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/bedrock-agentcore/paginator/ListPaymentInstruments.html#BedrockAgentCore.Paginator.ListPaymentInstruments.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_bedrock_agentcore/paginators/#listpaymentinstrumentspaginator)
        """


if TYPE_CHECKING:
    _ListPaymentSessionsPaginatorBase = AioPaginator[ListPaymentSessionsResponseTypeDef]
else:
    _ListPaymentSessionsPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListPaymentSessionsPaginator(_ListPaymentSessionsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/bedrock-agentcore/paginator/ListPaymentSessions.html#BedrockAgentCore.Paginator.ListPaymentSessions)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_bedrock_agentcore/paginators/#listpaymentsessionspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListPaymentSessionsRequestPaginateTypeDef]
    ) -> AioPageIterator[ListPaymentSessionsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/bedrock-agentcore/paginator/ListPaymentSessions.html#BedrockAgentCore.Paginator.ListPaymentSessions.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_bedrock_agentcore/paginators/#listpaymentsessionspaginator)
        """


if TYPE_CHECKING:
    _ListRecommendationsPaginatorBase = AioPaginator[ListRecommendationsResponseTypeDef]
else:
    _ListRecommendationsPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListRecommendationsPaginator(_ListRecommendationsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/bedrock-agentcore/paginator/ListRecommendations.html#BedrockAgentCore.Paginator.ListRecommendations)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_bedrock_agentcore/paginators/#listrecommendationspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListRecommendationsRequestPaginateTypeDef]
    ) -> AioPageIterator[ListRecommendationsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/bedrock-agentcore/paginator/ListRecommendations.html#BedrockAgentCore.Paginator.ListRecommendations.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_bedrock_agentcore/paginators/#listrecommendationspaginator)
        """


if TYPE_CHECKING:
    _ListSessionsPaginatorBase = AioPaginator[ListSessionsOutputTypeDef]
else:
    _ListSessionsPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListSessionsPaginator(_ListSessionsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/bedrock-agentcore/paginator/ListSessions.html#BedrockAgentCore.Paginator.ListSessions)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_bedrock_agentcore/paginators/#listsessionspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListSessionsInputPaginateTypeDef]
    ) -> AioPageIterator[ListSessionsOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/bedrock-agentcore/paginator/ListSessions.html#BedrockAgentCore.Paginator.ListSessions.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_bedrock_agentcore/paginators/#listsessionspaginator)
        """


if TYPE_CHECKING:
    _RetrieveMemoryRecordsPaginatorBase = AioPaginator[RetrieveMemoryRecordsOutputTypeDef]
else:
    _RetrieveMemoryRecordsPaginatorBase = AioPaginator  # type: ignore[assignment]


class RetrieveMemoryRecordsPaginator(_RetrieveMemoryRecordsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/bedrock-agentcore/paginator/RetrieveMemoryRecords.html#BedrockAgentCore.Paginator.RetrieveMemoryRecords)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_bedrock_agentcore/paginators/#retrievememoryrecordspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[RetrieveMemoryRecordsInputPaginateTypeDef]
    ) -> AioPageIterator[RetrieveMemoryRecordsOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/bedrock-agentcore/paginator/RetrieveMemoryRecords.html#BedrockAgentCore.Paginator.RetrieveMemoryRecords.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_bedrock_agentcore/paginators/#retrievememoryrecordspaginator)
        """
