"""
Type annotations for customer-profiles service client paginators.

[Documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_customer_profiles/paginators/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from aiobotocore.session import get_session

    from types_aiobotocore_customer_profiles.client import CustomerProfilesClient
    from types_aiobotocore_customer_profiles.paginator import (
        GetSimilarProfilesPaginator,
        ListDomainLayoutsPaginator,
        ListDomainObjectTypesPaginator,
        ListDomainReplicaDefinitionsPaginator,
        ListEventStreamsPaginator,
        ListEventTriggersPaginator,
        ListIntentTypesPaginator,
        ListObjectTypeAttributesPaginator,
        ListRecommenderFiltersPaginator,
        ListRecommenderRecipesPaginator,
        ListRecommenderSchemasPaginator,
        ListRecommendersPaginator,
        ListRuleBasedMatchesPaginator,
        ListSegmentDefinitionsPaginator,
        ListSegmentSubscriptionEventsPaginator,
        ListUploadJobsPaginator,
    )

    session = get_session()
    with session.create_client("customer-profiles") as client:
        client: CustomerProfilesClient

        get_similar_profiles_paginator: GetSimilarProfilesPaginator = client.get_paginator("get_similar_profiles")
        list_domain_layouts_paginator: ListDomainLayoutsPaginator = client.get_paginator("list_domain_layouts")
        list_domain_object_types_paginator: ListDomainObjectTypesPaginator = client.get_paginator("list_domain_object_types")
        list_domain_replica_definitions_paginator: ListDomainReplicaDefinitionsPaginator = client.get_paginator("list_domain_replica_definitions")
        list_event_streams_paginator: ListEventStreamsPaginator = client.get_paginator("list_event_streams")
        list_event_triggers_paginator: ListEventTriggersPaginator = client.get_paginator("list_event_triggers")
        list_intent_types_paginator: ListIntentTypesPaginator = client.get_paginator("list_intent_types")
        list_object_type_attributes_paginator: ListObjectTypeAttributesPaginator = client.get_paginator("list_object_type_attributes")
        list_recommender_filters_paginator: ListRecommenderFiltersPaginator = client.get_paginator("list_recommender_filters")
        list_recommender_recipes_paginator: ListRecommenderRecipesPaginator = client.get_paginator("list_recommender_recipes")
        list_recommender_schemas_paginator: ListRecommenderSchemasPaginator = client.get_paginator("list_recommender_schemas")
        list_recommenders_paginator: ListRecommendersPaginator = client.get_paginator("list_recommenders")
        list_rule_based_matches_paginator: ListRuleBasedMatchesPaginator = client.get_paginator("list_rule_based_matches")
        list_segment_definitions_paginator: ListSegmentDefinitionsPaginator = client.get_paginator("list_segment_definitions")
        list_segment_subscription_events_paginator: ListSegmentSubscriptionEventsPaginator = client.get_paginator("list_segment_subscription_events")
        list_upload_jobs_paginator: ListUploadJobsPaginator = client.get_paginator("list_upload_jobs")
    ```
"""

from __future__ import annotations

import sys
from typing import TYPE_CHECKING

from aiobotocore.paginate import AioPageIterator, AioPaginator

from .type_defs import (
    GetSimilarProfilesRequestPaginateTypeDef,
    GetSimilarProfilesResponseTypeDef,
    ListDomainLayoutsRequestPaginateTypeDef,
    ListDomainLayoutsResponseTypeDef,
    ListDomainObjectTypesRequestPaginateTypeDef,
    ListDomainObjectTypesResponseTypeDef,
    ListDomainReplicaDefinitionsRequestPaginateTypeDef,
    ListDomainReplicaDefinitionsResponseTypeDef,
    ListEventStreamsRequestPaginateTypeDef,
    ListEventStreamsResponseTypeDef,
    ListEventTriggersRequestPaginateTypeDef,
    ListEventTriggersResponseTypeDef,
    ListIntentTypesRequestPaginateTypeDef,
    ListIntentTypesResponseTypeDef,
    ListObjectTypeAttributesRequestPaginateTypeDef,
    ListObjectTypeAttributesResponseTypeDef,
    ListRecommenderFiltersRequestPaginateTypeDef,
    ListRecommenderFiltersResponseTypeDef,
    ListRecommenderRecipesRequestPaginateTypeDef,
    ListRecommenderRecipesResponseTypeDef,
    ListRecommenderSchemasRequestPaginateTypeDef,
    ListRecommenderSchemasResponseTypeDef,
    ListRecommendersRequestPaginateTypeDef,
    ListRecommendersResponseTypeDef,
    ListRuleBasedMatchesRequestPaginateTypeDef,
    ListRuleBasedMatchesResponseTypeDef,
    ListSegmentDefinitionsRequestPaginateTypeDef,
    ListSegmentDefinitionsResponseTypeDef,
    ListSegmentSubscriptionEventsRequestPaginateTypeDef,
    ListSegmentSubscriptionEventsResponseTypeDef,
    ListUploadJobsRequestPaginateTypeDef,
    ListUploadJobsResponseTypeDef,
)

if sys.version_info >= (3, 12):
    from typing import Unpack
else:
    from typing_extensions import Unpack


__all__ = (
    "GetSimilarProfilesPaginator",
    "ListDomainLayoutsPaginator",
    "ListDomainObjectTypesPaginator",
    "ListDomainReplicaDefinitionsPaginator",
    "ListEventStreamsPaginator",
    "ListEventTriggersPaginator",
    "ListIntentTypesPaginator",
    "ListObjectTypeAttributesPaginator",
    "ListRecommenderFiltersPaginator",
    "ListRecommenderRecipesPaginator",
    "ListRecommenderSchemasPaginator",
    "ListRecommendersPaginator",
    "ListRuleBasedMatchesPaginator",
    "ListSegmentDefinitionsPaginator",
    "ListSegmentSubscriptionEventsPaginator",
    "ListUploadJobsPaginator",
)


if TYPE_CHECKING:
    _GetSimilarProfilesPaginatorBase = AioPaginator[GetSimilarProfilesResponseTypeDef]
else:
    _GetSimilarProfilesPaginatorBase = AioPaginator  # type: ignore[assignment]


class GetSimilarProfilesPaginator(_GetSimilarProfilesPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/customer-profiles/paginator/GetSimilarProfiles.html#CustomerProfiles.Paginator.GetSimilarProfiles)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_customer_profiles/paginators/#getsimilarprofilespaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[GetSimilarProfilesRequestPaginateTypeDef]
    ) -> AioPageIterator[GetSimilarProfilesResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/customer-profiles/paginator/GetSimilarProfiles.html#CustomerProfiles.Paginator.GetSimilarProfiles.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_customer_profiles/paginators/#getsimilarprofilespaginator)
        """


if TYPE_CHECKING:
    _ListDomainLayoutsPaginatorBase = AioPaginator[ListDomainLayoutsResponseTypeDef]
else:
    _ListDomainLayoutsPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListDomainLayoutsPaginator(_ListDomainLayoutsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/customer-profiles/paginator/ListDomainLayouts.html#CustomerProfiles.Paginator.ListDomainLayouts)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_customer_profiles/paginators/#listdomainlayoutspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListDomainLayoutsRequestPaginateTypeDef]
    ) -> AioPageIterator[ListDomainLayoutsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/customer-profiles/paginator/ListDomainLayouts.html#CustomerProfiles.Paginator.ListDomainLayouts.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_customer_profiles/paginators/#listdomainlayoutspaginator)
        """


if TYPE_CHECKING:
    _ListDomainObjectTypesPaginatorBase = AioPaginator[ListDomainObjectTypesResponseTypeDef]
else:
    _ListDomainObjectTypesPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListDomainObjectTypesPaginator(_ListDomainObjectTypesPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/customer-profiles/paginator/ListDomainObjectTypes.html#CustomerProfiles.Paginator.ListDomainObjectTypes)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_customer_profiles/paginators/#listdomainobjecttypespaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListDomainObjectTypesRequestPaginateTypeDef]
    ) -> AioPageIterator[ListDomainObjectTypesResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/customer-profiles/paginator/ListDomainObjectTypes.html#CustomerProfiles.Paginator.ListDomainObjectTypes.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_customer_profiles/paginators/#listdomainobjecttypespaginator)
        """


if TYPE_CHECKING:
    _ListDomainReplicaDefinitionsPaginatorBase = AioPaginator[
        ListDomainReplicaDefinitionsResponseTypeDef
    ]
else:
    _ListDomainReplicaDefinitionsPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListDomainReplicaDefinitionsPaginator(_ListDomainReplicaDefinitionsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/customer-profiles/paginator/ListDomainReplicaDefinitions.html#CustomerProfiles.Paginator.ListDomainReplicaDefinitions)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_customer_profiles/paginators/#listdomainreplicadefinitionspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListDomainReplicaDefinitionsRequestPaginateTypeDef]
    ) -> AioPageIterator[ListDomainReplicaDefinitionsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/customer-profiles/paginator/ListDomainReplicaDefinitions.html#CustomerProfiles.Paginator.ListDomainReplicaDefinitions.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_customer_profiles/paginators/#listdomainreplicadefinitionspaginator)
        """


if TYPE_CHECKING:
    _ListEventStreamsPaginatorBase = AioPaginator[ListEventStreamsResponseTypeDef]
else:
    _ListEventStreamsPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListEventStreamsPaginator(_ListEventStreamsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/customer-profiles/paginator/ListEventStreams.html#CustomerProfiles.Paginator.ListEventStreams)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_customer_profiles/paginators/#listeventstreamspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListEventStreamsRequestPaginateTypeDef]
    ) -> AioPageIterator[ListEventStreamsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/customer-profiles/paginator/ListEventStreams.html#CustomerProfiles.Paginator.ListEventStreams.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_customer_profiles/paginators/#listeventstreamspaginator)
        """


if TYPE_CHECKING:
    _ListEventTriggersPaginatorBase = AioPaginator[ListEventTriggersResponseTypeDef]
else:
    _ListEventTriggersPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListEventTriggersPaginator(_ListEventTriggersPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/customer-profiles/paginator/ListEventTriggers.html#CustomerProfiles.Paginator.ListEventTriggers)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_customer_profiles/paginators/#listeventtriggerspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListEventTriggersRequestPaginateTypeDef]
    ) -> AioPageIterator[ListEventTriggersResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/customer-profiles/paginator/ListEventTriggers.html#CustomerProfiles.Paginator.ListEventTriggers.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_customer_profiles/paginators/#listeventtriggerspaginator)
        """


if TYPE_CHECKING:
    _ListIntentTypesPaginatorBase = AioPaginator[ListIntentTypesResponseTypeDef]
else:
    _ListIntentTypesPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListIntentTypesPaginator(_ListIntentTypesPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/customer-profiles/paginator/ListIntentTypes.html#CustomerProfiles.Paginator.ListIntentTypes)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_customer_profiles/paginators/#listintenttypespaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListIntentTypesRequestPaginateTypeDef]
    ) -> AioPageIterator[ListIntentTypesResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/customer-profiles/paginator/ListIntentTypes.html#CustomerProfiles.Paginator.ListIntentTypes.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_customer_profiles/paginators/#listintenttypespaginator)
        """


if TYPE_CHECKING:
    _ListObjectTypeAttributesPaginatorBase = AioPaginator[ListObjectTypeAttributesResponseTypeDef]
else:
    _ListObjectTypeAttributesPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListObjectTypeAttributesPaginator(_ListObjectTypeAttributesPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/customer-profiles/paginator/ListObjectTypeAttributes.html#CustomerProfiles.Paginator.ListObjectTypeAttributes)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_customer_profiles/paginators/#listobjecttypeattributespaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListObjectTypeAttributesRequestPaginateTypeDef]
    ) -> AioPageIterator[ListObjectTypeAttributesResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/customer-profiles/paginator/ListObjectTypeAttributes.html#CustomerProfiles.Paginator.ListObjectTypeAttributes.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_customer_profiles/paginators/#listobjecttypeattributespaginator)
        """


if TYPE_CHECKING:
    _ListRecommenderFiltersPaginatorBase = AioPaginator[ListRecommenderFiltersResponseTypeDef]
else:
    _ListRecommenderFiltersPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListRecommenderFiltersPaginator(_ListRecommenderFiltersPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/customer-profiles/paginator/ListRecommenderFilters.html#CustomerProfiles.Paginator.ListRecommenderFilters)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_customer_profiles/paginators/#listrecommenderfilterspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListRecommenderFiltersRequestPaginateTypeDef]
    ) -> AioPageIterator[ListRecommenderFiltersResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/customer-profiles/paginator/ListRecommenderFilters.html#CustomerProfiles.Paginator.ListRecommenderFilters.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_customer_profiles/paginators/#listrecommenderfilterspaginator)
        """


if TYPE_CHECKING:
    _ListRecommenderRecipesPaginatorBase = AioPaginator[ListRecommenderRecipesResponseTypeDef]
else:
    _ListRecommenderRecipesPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListRecommenderRecipesPaginator(_ListRecommenderRecipesPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/customer-profiles/paginator/ListRecommenderRecipes.html#CustomerProfiles.Paginator.ListRecommenderRecipes)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_customer_profiles/paginators/#listrecommenderrecipespaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListRecommenderRecipesRequestPaginateTypeDef]
    ) -> AioPageIterator[ListRecommenderRecipesResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/customer-profiles/paginator/ListRecommenderRecipes.html#CustomerProfiles.Paginator.ListRecommenderRecipes.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_customer_profiles/paginators/#listrecommenderrecipespaginator)
        """


if TYPE_CHECKING:
    _ListRecommenderSchemasPaginatorBase = AioPaginator[ListRecommenderSchemasResponseTypeDef]
else:
    _ListRecommenderSchemasPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListRecommenderSchemasPaginator(_ListRecommenderSchemasPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/customer-profiles/paginator/ListRecommenderSchemas.html#CustomerProfiles.Paginator.ListRecommenderSchemas)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_customer_profiles/paginators/#listrecommenderschemaspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListRecommenderSchemasRequestPaginateTypeDef]
    ) -> AioPageIterator[ListRecommenderSchemasResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/customer-profiles/paginator/ListRecommenderSchemas.html#CustomerProfiles.Paginator.ListRecommenderSchemas.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_customer_profiles/paginators/#listrecommenderschemaspaginator)
        """


if TYPE_CHECKING:
    _ListRecommendersPaginatorBase = AioPaginator[ListRecommendersResponseTypeDef]
else:
    _ListRecommendersPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListRecommendersPaginator(_ListRecommendersPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/customer-profiles/paginator/ListRecommenders.html#CustomerProfiles.Paginator.ListRecommenders)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_customer_profiles/paginators/#listrecommenderspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListRecommendersRequestPaginateTypeDef]
    ) -> AioPageIterator[ListRecommendersResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/customer-profiles/paginator/ListRecommenders.html#CustomerProfiles.Paginator.ListRecommenders.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_customer_profiles/paginators/#listrecommenderspaginator)
        """


if TYPE_CHECKING:
    _ListRuleBasedMatchesPaginatorBase = AioPaginator[ListRuleBasedMatchesResponseTypeDef]
else:
    _ListRuleBasedMatchesPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListRuleBasedMatchesPaginator(_ListRuleBasedMatchesPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/customer-profiles/paginator/ListRuleBasedMatches.html#CustomerProfiles.Paginator.ListRuleBasedMatches)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_customer_profiles/paginators/#listrulebasedmatchespaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListRuleBasedMatchesRequestPaginateTypeDef]
    ) -> AioPageIterator[ListRuleBasedMatchesResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/customer-profiles/paginator/ListRuleBasedMatches.html#CustomerProfiles.Paginator.ListRuleBasedMatches.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_customer_profiles/paginators/#listrulebasedmatchespaginator)
        """


if TYPE_CHECKING:
    _ListSegmentDefinitionsPaginatorBase = AioPaginator[ListSegmentDefinitionsResponseTypeDef]
else:
    _ListSegmentDefinitionsPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListSegmentDefinitionsPaginator(_ListSegmentDefinitionsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/customer-profiles/paginator/ListSegmentDefinitions.html#CustomerProfiles.Paginator.ListSegmentDefinitions)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_customer_profiles/paginators/#listsegmentdefinitionspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListSegmentDefinitionsRequestPaginateTypeDef]
    ) -> AioPageIterator[ListSegmentDefinitionsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/customer-profiles/paginator/ListSegmentDefinitions.html#CustomerProfiles.Paginator.ListSegmentDefinitions.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_customer_profiles/paginators/#listsegmentdefinitionspaginator)
        """


if TYPE_CHECKING:
    _ListSegmentSubscriptionEventsPaginatorBase = AioPaginator[
        ListSegmentSubscriptionEventsResponseTypeDef
    ]
else:
    _ListSegmentSubscriptionEventsPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListSegmentSubscriptionEventsPaginator(_ListSegmentSubscriptionEventsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/customer-profiles/paginator/ListSegmentSubscriptionEvents.html#CustomerProfiles.Paginator.ListSegmentSubscriptionEvents)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_customer_profiles/paginators/#listsegmentsubscriptioneventspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListSegmentSubscriptionEventsRequestPaginateTypeDef]
    ) -> AioPageIterator[ListSegmentSubscriptionEventsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/customer-profiles/paginator/ListSegmentSubscriptionEvents.html#CustomerProfiles.Paginator.ListSegmentSubscriptionEvents.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_customer_profiles/paginators/#listsegmentsubscriptioneventspaginator)
        """


if TYPE_CHECKING:
    _ListUploadJobsPaginatorBase = AioPaginator[ListUploadJobsResponseTypeDef]
else:
    _ListUploadJobsPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListUploadJobsPaginator(_ListUploadJobsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/customer-profiles/paginator/ListUploadJobs.html#CustomerProfiles.Paginator.ListUploadJobs)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_customer_profiles/paginators/#listuploadjobspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListUploadJobsRequestPaginateTypeDef]
    ) -> AioPageIterator[ListUploadJobsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/customer-profiles/paginator/ListUploadJobs.html#CustomerProfiles.Paginator.ListUploadJobs.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_customer_profiles/paginators/#listuploadjobspaginator)
        """
