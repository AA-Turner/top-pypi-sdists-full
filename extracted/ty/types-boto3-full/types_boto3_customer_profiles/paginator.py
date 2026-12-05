"""
Type annotations for customer-profiles service client paginators.

[Documentation](https://youtype.github.io/types_boto3_docs/types_boto3_customer_profiles/paginators/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from boto3.session import Session

    from types_boto3_customer_profiles.client import CustomerProfilesClient
    from types_boto3_customer_profiles.paginator import (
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

    session = Session()
    client: CustomerProfilesClient = session.client("customer-profiles")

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

from botocore.paginate import PageIterator, Paginator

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
    _GetSimilarProfilesPaginatorBase = Paginator[GetSimilarProfilesResponseTypeDef]
else:
    _GetSimilarProfilesPaginatorBase = Paginator  # type: ignore[assignment]


class GetSimilarProfilesPaginator(_GetSimilarProfilesPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/customer-profiles/paginator/GetSimilarProfiles.html#CustomerProfiles.Paginator.GetSimilarProfiles)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_customer_profiles/paginators/#getsimilarprofilespaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[GetSimilarProfilesRequestPaginateTypeDef]
    ) -> PageIterator[GetSimilarProfilesResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/customer-profiles/paginator/GetSimilarProfiles.html#CustomerProfiles.Paginator.GetSimilarProfiles.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_customer_profiles/paginators/#getsimilarprofilespaginator)
        """


if TYPE_CHECKING:
    _ListDomainLayoutsPaginatorBase = Paginator[ListDomainLayoutsResponseTypeDef]
else:
    _ListDomainLayoutsPaginatorBase = Paginator  # type: ignore[assignment]


class ListDomainLayoutsPaginator(_ListDomainLayoutsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/customer-profiles/paginator/ListDomainLayouts.html#CustomerProfiles.Paginator.ListDomainLayouts)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_customer_profiles/paginators/#listdomainlayoutspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListDomainLayoutsRequestPaginateTypeDef]
    ) -> PageIterator[ListDomainLayoutsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/customer-profiles/paginator/ListDomainLayouts.html#CustomerProfiles.Paginator.ListDomainLayouts.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_customer_profiles/paginators/#listdomainlayoutspaginator)
        """


if TYPE_CHECKING:
    _ListDomainObjectTypesPaginatorBase = Paginator[ListDomainObjectTypesResponseTypeDef]
else:
    _ListDomainObjectTypesPaginatorBase = Paginator  # type: ignore[assignment]


class ListDomainObjectTypesPaginator(_ListDomainObjectTypesPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/customer-profiles/paginator/ListDomainObjectTypes.html#CustomerProfiles.Paginator.ListDomainObjectTypes)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_customer_profiles/paginators/#listdomainobjecttypespaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListDomainObjectTypesRequestPaginateTypeDef]
    ) -> PageIterator[ListDomainObjectTypesResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/customer-profiles/paginator/ListDomainObjectTypes.html#CustomerProfiles.Paginator.ListDomainObjectTypes.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_customer_profiles/paginators/#listdomainobjecttypespaginator)
        """


if TYPE_CHECKING:
    _ListDomainReplicaDefinitionsPaginatorBase = Paginator[
        ListDomainReplicaDefinitionsResponseTypeDef
    ]
else:
    _ListDomainReplicaDefinitionsPaginatorBase = Paginator  # type: ignore[assignment]


class ListDomainReplicaDefinitionsPaginator(_ListDomainReplicaDefinitionsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/customer-profiles/paginator/ListDomainReplicaDefinitions.html#CustomerProfiles.Paginator.ListDomainReplicaDefinitions)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_customer_profiles/paginators/#listdomainreplicadefinitionspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListDomainReplicaDefinitionsRequestPaginateTypeDef]
    ) -> PageIterator[ListDomainReplicaDefinitionsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/customer-profiles/paginator/ListDomainReplicaDefinitions.html#CustomerProfiles.Paginator.ListDomainReplicaDefinitions.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_customer_profiles/paginators/#listdomainreplicadefinitionspaginator)
        """


if TYPE_CHECKING:
    _ListEventStreamsPaginatorBase = Paginator[ListEventStreamsResponseTypeDef]
else:
    _ListEventStreamsPaginatorBase = Paginator  # type: ignore[assignment]


class ListEventStreamsPaginator(_ListEventStreamsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/customer-profiles/paginator/ListEventStreams.html#CustomerProfiles.Paginator.ListEventStreams)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_customer_profiles/paginators/#listeventstreamspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListEventStreamsRequestPaginateTypeDef]
    ) -> PageIterator[ListEventStreamsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/customer-profiles/paginator/ListEventStreams.html#CustomerProfiles.Paginator.ListEventStreams.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_customer_profiles/paginators/#listeventstreamspaginator)
        """


if TYPE_CHECKING:
    _ListEventTriggersPaginatorBase = Paginator[ListEventTriggersResponseTypeDef]
else:
    _ListEventTriggersPaginatorBase = Paginator  # type: ignore[assignment]


class ListEventTriggersPaginator(_ListEventTriggersPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/customer-profiles/paginator/ListEventTriggers.html#CustomerProfiles.Paginator.ListEventTriggers)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_customer_profiles/paginators/#listeventtriggerspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListEventTriggersRequestPaginateTypeDef]
    ) -> PageIterator[ListEventTriggersResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/customer-profiles/paginator/ListEventTriggers.html#CustomerProfiles.Paginator.ListEventTriggers.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_customer_profiles/paginators/#listeventtriggerspaginator)
        """


if TYPE_CHECKING:
    _ListIntentTypesPaginatorBase = Paginator[ListIntentTypesResponseTypeDef]
else:
    _ListIntentTypesPaginatorBase = Paginator  # type: ignore[assignment]


class ListIntentTypesPaginator(_ListIntentTypesPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/customer-profiles/paginator/ListIntentTypes.html#CustomerProfiles.Paginator.ListIntentTypes)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_customer_profiles/paginators/#listintenttypespaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListIntentTypesRequestPaginateTypeDef]
    ) -> PageIterator[ListIntentTypesResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/customer-profiles/paginator/ListIntentTypes.html#CustomerProfiles.Paginator.ListIntentTypes.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_customer_profiles/paginators/#listintenttypespaginator)
        """


if TYPE_CHECKING:
    _ListObjectTypeAttributesPaginatorBase = Paginator[ListObjectTypeAttributesResponseTypeDef]
else:
    _ListObjectTypeAttributesPaginatorBase = Paginator  # type: ignore[assignment]


class ListObjectTypeAttributesPaginator(_ListObjectTypeAttributesPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/customer-profiles/paginator/ListObjectTypeAttributes.html#CustomerProfiles.Paginator.ListObjectTypeAttributes)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_customer_profiles/paginators/#listobjecttypeattributespaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListObjectTypeAttributesRequestPaginateTypeDef]
    ) -> PageIterator[ListObjectTypeAttributesResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/customer-profiles/paginator/ListObjectTypeAttributes.html#CustomerProfiles.Paginator.ListObjectTypeAttributes.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_customer_profiles/paginators/#listobjecttypeattributespaginator)
        """


if TYPE_CHECKING:
    _ListRecommenderFiltersPaginatorBase = Paginator[ListRecommenderFiltersResponseTypeDef]
else:
    _ListRecommenderFiltersPaginatorBase = Paginator  # type: ignore[assignment]


class ListRecommenderFiltersPaginator(_ListRecommenderFiltersPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/customer-profiles/paginator/ListRecommenderFilters.html#CustomerProfiles.Paginator.ListRecommenderFilters)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_customer_profiles/paginators/#listrecommenderfilterspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListRecommenderFiltersRequestPaginateTypeDef]
    ) -> PageIterator[ListRecommenderFiltersResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/customer-profiles/paginator/ListRecommenderFilters.html#CustomerProfiles.Paginator.ListRecommenderFilters.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_customer_profiles/paginators/#listrecommenderfilterspaginator)
        """


if TYPE_CHECKING:
    _ListRecommenderRecipesPaginatorBase = Paginator[ListRecommenderRecipesResponseTypeDef]
else:
    _ListRecommenderRecipesPaginatorBase = Paginator  # type: ignore[assignment]


class ListRecommenderRecipesPaginator(_ListRecommenderRecipesPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/customer-profiles/paginator/ListRecommenderRecipes.html#CustomerProfiles.Paginator.ListRecommenderRecipes)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_customer_profiles/paginators/#listrecommenderrecipespaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListRecommenderRecipesRequestPaginateTypeDef]
    ) -> PageIterator[ListRecommenderRecipesResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/customer-profiles/paginator/ListRecommenderRecipes.html#CustomerProfiles.Paginator.ListRecommenderRecipes.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_customer_profiles/paginators/#listrecommenderrecipespaginator)
        """


if TYPE_CHECKING:
    _ListRecommenderSchemasPaginatorBase = Paginator[ListRecommenderSchemasResponseTypeDef]
else:
    _ListRecommenderSchemasPaginatorBase = Paginator  # type: ignore[assignment]


class ListRecommenderSchemasPaginator(_ListRecommenderSchemasPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/customer-profiles/paginator/ListRecommenderSchemas.html#CustomerProfiles.Paginator.ListRecommenderSchemas)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_customer_profiles/paginators/#listrecommenderschemaspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListRecommenderSchemasRequestPaginateTypeDef]
    ) -> PageIterator[ListRecommenderSchemasResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/customer-profiles/paginator/ListRecommenderSchemas.html#CustomerProfiles.Paginator.ListRecommenderSchemas.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_customer_profiles/paginators/#listrecommenderschemaspaginator)
        """


if TYPE_CHECKING:
    _ListRecommendersPaginatorBase = Paginator[ListRecommendersResponseTypeDef]
else:
    _ListRecommendersPaginatorBase = Paginator  # type: ignore[assignment]


class ListRecommendersPaginator(_ListRecommendersPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/customer-profiles/paginator/ListRecommenders.html#CustomerProfiles.Paginator.ListRecommenders)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_customer_profiles/paginators/#listrecommenderspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListRecommendersRequestPaginateTypeDef]
    ) -> PageIterator[ListRecommendersResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/customer-profiles/paginator/ListRecommenders.html#CustomerProfiles.Paginator.ListRecommenders.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_customer_profiles/paginators/#listrecommenderspaginator)
        """


if TYPE_CHECKING:
    _ListRuleBasedMatchesPaginatorBase = Paginator[ListRuleBasedMatchesResponseTypeDef]
else:
    _ListRuleBasedMatchesPaginatorBase = Paginator  # type: ignore[assignment]


class ListRuleBasedMatchesPaginator(_ListRuleBasedMatchesPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/customer-profiles/paginator/ListRuleBasedMatches.html#CustomerProfiles.Paginator.ListRuleBasedMatches)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_customer_profiles/paginators/#listrulebasedmatchespaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListRuleBasedMatchesRequestPaginateTypeDef]
    ) -> PageIterator[ListRuleBasedMatchesResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/customer-profiles/paginator/ListRuleBasedMatches.html#CustomerProfiles.Paginator.ListRuleBasedMatches.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_customer_profiles/paginators/#listrulebasedmatchespaginator)
        """


if TYPE_CHECKING:
    _ListSegmentDefinitionsPaginatorBase = Paginator[ListSegmentDefinitionsResponseTypeDef]
else:
    _ListSegmentDefinitionsPaginatorBase = Paginator  # type: ignore[assignment]


class ListSegmentDefinitionsPaginator(_ListSegmentDefinitionsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/customer-profiles/paginator/ListSegmentDefinitions.html#CustomerProfiles.Paginator.ListSegmentDefinitions)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_customer_profiles/paginators/#listsegmentdefinitionspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListSegmentDefinitionsRequestPaginateTypeDef]
    ) -> PageIterator[ListSegmentDefinitionsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/customer-profiles/paginator/ListSegmentDefinitions.html#CustomerProfiles.Paginator.ListSegmentDefinitions.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_customer_profiles/paginators/#listsegmentdefinitionspaginator)
        """


if TYPE_CHECKING:
    _ListSegmentSubscriptionEventsPaginatorBase = Paginator[
        ListSegmentSubscriptionEventsResponseTypeDef
    ]
else:
    _ListSegmentSubscriptionEventsPaginatorBase = Paginator  # type: ignore[assignment]


class ListSegmentSubscriptionEventsPaginator(_ListSegmentSubscriptionEventsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/customer-profiles/paginator/ListSegmentSubscriptionEvents.html#CustomerProfiles.Paginator.ListSegmentSubscriptionEvents)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_customer_profiles/paginators/#listsegmentsubscriptioneventspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListSegmentSubscriptionEventsRequestPaginateTypeDef]
    ) -> PageIterator[ListSegmentSubscriptionEventsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/customer-profiles/paginator/ListSegmentSubscriptionEvents.html#CustomerProfiles.Paginator.ListSegmentSubscriptionEvents.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_customer_profiles/paginators/#listsegmentsubscriptioneventspaginator)
        """


if TYPE_CHECKING:
    _ListUploadJobsPaginatorBase = Paginator[ListUploadJobsResponseTypeDef]
else:
    _ListUploadJobsPaginatorBase = Paginator  # type: ignore[assignment]


class ListUploadJobsPaginator(_ListUploadJobsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/customer-profiles/paginator/ListUploadJobs.html#CustomerProfiles.Paginator.ListUploadJobs)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_customer_profiles/paginators/#listuploadjobspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListUploadJobsRequestPaginateTypeDef]
    ) -> PageIterator[ListUploadJobsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/customer-profiles/paginator/ListUploadJobs.html#CustomerProfiles.Paginator.ListUploadJobs.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_customer_profiles/paginators/#listuploadjobspaginator)
        """
