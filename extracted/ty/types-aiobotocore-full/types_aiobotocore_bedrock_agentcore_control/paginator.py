"""
Type annotations for bedrock-agentcore-control service client paginators.

[Documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_bedrock_agentcore_control/paginators/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from aiobotocore.session import get_session

    from types_aiobotocore_bedrock_agentcore_control.client import BedrockAgentCoreControlClient
    from types_aiobotocore_bedrock_agentcore_control.paginator import (
        ListAgentInsightStoresPaginator,
        ListAgentRuntimeEndpointsPaginator,
        ListAgentRuntimeVersionsByCapacityProviderPaginator,
        ListAgentRuntimeVersionsPaginator,
        ListAgentRuntimesPaginator,
        ListApiKeyCredentialProvidersPaginator,
        ListBrowserProfilesPaginator,
        ListBrowsersPaginator,
        ListCapacityProvidersPaginator,
        ListCodeInterpretersPaginator,
        ListConfigurationBundleVersionsPaginator,
        ListConfigurationBundlesPaginator,
        ListConsentPortalsPaginator,
        ListDatasetExamplesPaginator,
        ListDatasetVersionsPaginator,
        ListDatasetsPaginator,
        ListEvaluatorsPaginator,
        ListGatewayRateLimitsPaginator,
        ListGatewayRulesPaginator,
        ListGatewayTargetsPaginator,
        ListGatewaysPaginator,
        ListHarnessEndpointsPaginator,
        ListHarnessVersionsPaginator,
        ListHarnessesPaginator,
        ListMemoriesPaginator,
        ListOauth2CredentialProvidersPaginator,
        ListOnlineEvaluationConfigsPaginator,
        ListPaymentConnectorsPaginator,
        ListPaymentCredentialProvidersPaginator,
        ListPaymentManagersPaginator,
        ListPoliciesPaginator,
        ListPolicyEngineSummariesPaginator,
        ListPolicyEnginesPaginator,
        ListPolicyGenerationAssetsPaginator,
        ListPolicyGenerationSummariesPaginator,
        ListPolicyGenerationsPaginator,
        ListPolicySummariesPaginator,
        ListRegistriesPaginator,
        ListRegistryRecordsPaginator,
        ListWorkloadIdentitiesPaginator,
    )

    session = get_session()
    with session.create_client("bedrock-agentcore-control") as client:
        client: BedrockAgentCoreControlClient

        list_agent_insight_stores_paginator: ListAgentInsightStoresPaginator = client.get_paginator("list_agent_insight_stores")
        list_agent_runtime_endpoints_paginator: ListAgentRuntimeEndpointsPaginator = client.get_paginator("list_agent_runtime_endpoints")
        list_agent_runtime_versions_by_capacity_provider_paginator: ListAgentRuntimeVersionsByCapacityProviderPaginator = client.get_paginator("list_agent_runtime_versions_by_capacity_provider")
        list_agent_runtime_versions_paginator: ListAgentRuntimeVersionsPaginator = client.get_paginator("list_agent_runtime_versions")
        list_agent_runtimes_paginator: ListAgentRuntimesPaginator = client.get_paginator("list_agent_runtimes")
        list_api_key_credential_providers_paginator: ListApiKeyCredentialProvidersPaginator = client.get_paginator("list_api_key_credential_providers")
        list_browser_profiles_paginator: ListBrowserProfilesPaginator = client.get_paginator("list_browser_profiles")
        list_browsers_paginator: ListBrowsersPaginator = client.get_paginator("list_browsers")
        list_capacity_providers_paginator: ListCapacityProvidersPaginator = client.get_paginator("list_capacity_providers")
        list_code_interpreters_paginator: ListCodeInterpretersPaginator = client.get_paginator("list_code_interpreters")
        list_configuration_bundle_versions_paginator: ListConfigurationBundleVersionsPaginator = client.get_paginator("list_configuration_bundle_versions")
        list_configuration_bundles_paginator: ListConfigurationBundlesPaginator = client.get_paginator("list_configuration_bundles")
        list_consent_portals_paginator: ListConsentPortalsPaginator = client.get_paginator("list_consent_portals")
        list_dataset_examples_paginator: ListDatasetExamplesPaginator = client.get_paginator("list_dataset_examples")
        list_dataset_versions_paginator: ListDatasetVersionsPaginator = client.get_paginator("list_dataset_versions")
        list_datasets_paginator: ListDatasetsPaginator = client.get_paginator("list_datasets")
        list_evaluators_paginator: ListEvaluatorsPaginator = client.get_paginator("list_evaluators")
        list_gateway_rate_limits_paginator: ListGatewayRateLimitsPaginator = client.get_paginator("list_gateway_rate_limits")
        list_gateway_rules_paginator: ListGatewayRulesPaginator = client.get_paginator("list_gateway_rules")
        list_gateway_targets_paginator: ListGatewayTargetsPaginator = client.get_paginator("list_gateway_targets")
        list_gateways_paginator: ListGatewaysPaginator = client.get_paginator("list_gateways")
        list_harness_endpoints_paginator: ListHarnessEndpointsPaginator = client.get_paginator("list_harness_endpoints")
        list_harness_versions_paginator: ListHarnessVersionsPaginator = client.get_paginator("list_harness_versions")
        list_harnesses_paginator: ListHarnessesPaginator = client.get_paginator("list_harnesses")
        list_memories_paginator: ListMemoriesPaginator = client.get_paginator("list_memories")
        list_oauth2_credential_providers_paginator: ListOauth2CredentialProvidersPaginator = client.get_paginator("list_oauth2_credential_providers")
        list_online_evaluation_configs_paginator: ListOnlineEvaluationConfigsPaginator = client.get_paginator("list_online_evaluation_configs")
        list_payment_connectors_paginator: ListPaymentConnectorsPaginator = client.get_paginator("list_payment_connectors")
        list_payment_credential_providers_paginator: ListPaymentCredentialProvidersPaginator = client.get_paginator("list_payment_credential_providers")
        list_payment_managers_paginator: ListPaymentManagersPaginator = client.get_paginator("list_payment_managers")
        list_policies_paginator: ListPoliciesPaginator = client.get_paginator("list_policies")
        list_policy_engine_summaries_paginator: ListPolicyEngineSummariesPaginator = client.get_paginator("list_policy_engine_summaries")
        list_policy_engines_paginator: ListPolicyEnginesPaginator = client.get_paginator("list_policy_engines")
        list_policy_generation_assets_paginator: ListPolicyGenerationAssetsPaginator = client.get_paginator("list_policy_generation_assets")
        list_policy_generation_summaries_paginator: ListPolicyGenerationSummariesPaginator = client.get_paginator("list_policy_generation_summaries")
        list_policy_generations_paginator: ListPolicyGenerationsPaginator = client.get_paginator("list_policy_generations")
        list_policy_summaries_paginator: ListPolicySummariesPaginator = client.get_paginator("list_policy_summaries")
        list_registries_paginator: ListRegistriesPaginator = client.get_paginator("list_registries")
        list_registry_records_paginator: ListRegistryRecordsPaginator = client.get_paginator("list_registry_records")
        list_workload_identities_paginator: ListWorkloadIdentitiesPaginator = client.get_paginator("list_workload_identities")
    ```
"""

from __future__ import annotations

import sys
from typing import TYPE_CHECKING

from aiobotocore.paginate import AioPageIterator, AioPaginator

from .type_defs import (
    ListAgentInsightStoresRequestPaginateTypeDef,
    ListAgentInsightStoresResponseTypeDef,
    ListAgentRuntimeEndpointsRequestPaginateTypeDef,
    ListAgentRuntimeEndpointsResponseTypeDef,
    ListAgentRuntimesRequestPaginateTypeDef,
    ListAgentRuntimesResponseTypeDef,
    ListAgentRuntimeVersionsByCapacityProviderInputPaginateTypeDef,
    ListAgentRuntimeVersionsByCapacityProviderOutputTypeDef,
    ListAgentRuntimeVersionsRequestPaginateTypeDef,
    ListAgentRuntimeVersionsResponseTypeDef,
    ListApiKeyCredentialProvidersRequestPaginateTypeDef,
    ListApiKeyCredentialProvidersResponseTypeDef,
    ListBrowserProfilesRequestPaginateTypeDef,
    ListBrowserProfilesResponseTypeDef,
    ListBrowsersRequestPaginateTypeDef,
    ListBrowsersResponseTypeDef,
    ListCapacityProvidersInputPaginateTypeDef,
    ListCapacityProvidersOutputTypeDef,
    ListCodeInterpretersRequestPaginateTypeDef,
    ListCodeInterpretersResponseTypeDef,
    ListConfigurationBundlesRequestPaginateTypeDef,
    ListConfigurationBundlesResponseTypeDef,
    ListConfigurationBundleVersionsRequestPaginateTypeDef,
    ListConfigurationBundleVersionsResponseTypeDef,
    ListConsentPortalsRequestPaginateTypeDef,
    ListConsentPortalsResponseTypeDef,
    ListDatasetExamplesRequestPaginateTypeDef,
    ListDatasetExamplesResponseTypeDef,
    ListDatasetsRequestPaginateTypeDef,
    ListDatasetsResponseTypeDef,
    ListDatasetVersionsRequestPaginateTypeDef,
    ListDatasetVersionsResponseTypeDef,
    ListEvaluatorsRequestPaginateTypeDef,
    ListEvaluatorsResponseTypeDef,
    ListGatewayRateLimitsRequestPaginateTypeDef,
    ListGatewayRateLimitsResponseTypeDef,
    ListGatewayRulesRequestPaginateTypeDef,
    ListGatewayRulesResponseTypeDef,
    ListGatewaysRequestPaginateTypeDef,
    ListGatewaysResponseTypeDef,
    ListGatewayTargetsRequestPaginateTypeDef,
    ListGatewayTargetsResponseTypeDef,
    ListHarnessEndpointsRequestPaginateTypeDef,
    ListHarnessEndpointsResponseTypeDef,
    ListHarnessesRequestPaginateTypeDef,
    ListHarnessesResponseTypeDef,
    ListHarnessVersionsRequestPaginateTypeDef,
    ListHarnessVersionsResponseTypeDef,
    ListMemoriesInputPaginateTypeDef,
    ListMemoriesOutputTypeDef,
    ListOauth2CredentialProvidersRequestPaginateTypeDef,
    ListOauth2CredentialProvidersResponseTypeDef,
    ListOnlineEvaluationConfigsRequestPaginateTypeDef,
    ListOnlineEvaluationConfigsResponseTypeDef,
    ListPaymentConnectorsRequestPaginateTypeDef,
    ListPaymentConnectorsResponseTypeDef,
    ListPaymentCredentialProvidersRequestPaginateTypeDef,
    ListPaymentCredentialProvidersResponseTypeDef,
    ListPaymentManagersRequestPaginateTypeDef,
    ListPaymentManagersResponseTypeDef,
    ListPoliciesRequestPaginateTypeDef,
    ListPoliciesResponseTypeDef,
    ListPolicyEnginesRequestPaginateTypeDef,
    ListPolicyEnginesResponsePaginatorTypeDef,
    ListPolicyEngineSummariesRequestPaginateTypeDef,
    ListPolicyEngineSummariesResponseTypeDef,
    ListPolicyGenerationAssetsRequestPaginateTypeDef,
    ListPolicyGenerationAssetsResponseTypeDef,
    ListPolicyGenerationsRequestPaginateTypeDef,
    ListPolicyGenerationsResponseTypeDef,
    ListPolicyGenerationSummariesRequestPaginateTypeDef,
    ListPolicyGenerationSummariesResponseTypeDef,
    ListPolicySummariesRequestPaginateTypeDef,
    ListPolicySummariesResponseTypeDef,
    ListRegistriesRequestPaginateTypeDef,
    ListRegistriesResponseTypeDef,
    ListRegistryRecordsRequestPaginateTypeDef,
    ListRegistryRecordsResponseTypeDef,
    ListWorkloadIdentitiesRequestPaginateTypeDef,
    ListWorkloadIdentitiesResponseTypeDef,
)

if sys.version_info >= (3, 12):
    from typing import Unpack
else:
    from typing_extensions import Unpack


__all__ = (
    "ListAgentInsightStoresPaginator",
    "ListAgentRuntimeEndpointsPaginator",
    "ListAgentRuntimeVersionsByCapacityProviderPaginator",
    "ListAgentRuntimeVersionsPaginator",
    "ListAgentRuntimesPaginator",
    "ListApiKeyCredentialProvidersPaginator",
    "ListBrowserProfilesPaginator",
    "ListBrowsersPaginator",
    "ListCapacityProvidersPaginator",
    "ListCodeInterpretersPaginator",
    "ListConfigurationBundleVersionsPaginator",
    "ListConfigurationBundlesPaginator",
    "ListConsentPortalsPaginator",
    "ListDatasetExamplesPaginator",
    "ListDatasetVersionsPaginator",
    "ListDatasetsPaginator",
    "ListEvaluatorsPaginator",
    "ListGatewayRateLimitsPaginator",
    "ListGatewayRulesPaginator",
    "ListGatewayTargetsPaginator",
    "ListGatewaysPaginator",
    "ListHarnessEndpointsPaginator",
    "ListHarnessVersionsPaginator",
    "ListHarnessesPaginator",
    "ListMemoriesPaginator",
    "ListOauth2CredentialProvidersPaginator",
    "ListOnlineEvaluationConfigsPaginator",
    "ListPaymentConnectorsPaginator",
    "ListPaymentCredentialProvidersPaginator",
    "ListPaymentManagersPaginator",
    "ListPoliciesPaginator",
    "ListPolicyEngineSummariesPaginator",
    "ListPolicyEnginesPaginator",
    "ListPolicyGenerationAssetsPaginator",
    "ListPolicyGenerationSummariesPaginator",
    "ListPolicyGenerationsPaginator",
    "ListPolicySummariesPaginator",
    "ListRegistriesPaginator",
    "ListRegistryRecordsPaginator",
    "ListWorkloadIdentitiesPaginator",
)


if TYPE_CHECKING:
    _ListAgentInsightStoresPaginatorBase = AioPaginator[ListAgentInsightStoresResponseTypeDef]
else:
    _ListAgentInsightStoresPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListAgentInsightStoresPaginator(_ListAgentInsightStoresPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/bedrock-agentcore-control/paginator/ListAgentInsightStores.html#BedrockAgentCoreControl.Paginator.ListAgentInsightStores)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_bedrock_agentcore_control/paginators/#listagentinsightstorespaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListAgentInsightStoresRequestPaginateTypeDef]
    ) -> AioPageIterator[ListAgentInsightStoresResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/bedrock-agentcore-control/paginator/ListAgentInsightStores.html#BedrockAgentCoreControl.Paginator.ListAgentInsightStores.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_bedrock_agentcore_control/paginators/#listagentinsightstorespaginator)
        """


if TYPE_CHECKING:
    _ListAgentRuntimeEndpointsPaginatorBase = AioPaginator[ListAgentRuntimeEndpointsResponseTypeDef]
else:
    _ListAgentRuntimeEndpointsPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListAgentRuntimeEndpointsPaginator(_ListAgentRuntimeEndpointsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/bedrock-agentcore-control/paginator/ListAgentRuntimeEndpoints.html#BedrockAgentCoreControl.Paginator.ListAgentRuntimeEndpoints)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_bedrock_agentcore_control/paginators/#listagentruntimeendpointspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListAgentRuntimeEndpointsRequestPaginateTypeDef]
    ) -> AioPageIterator[ListAgentRuntimeEndpointsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/bedrock-agentcore-control/paginator/ListAgentRuntimeEndpoints.html#BedrockAgentCoreControl.Paginator.ListAgentRuntimeEndpoints.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_bedrock_agentcore_control/paginators/#listagentruntimeendpointspaginator)
        """


if TYPE_CHECKING:
    _ListAgentRuntimeVersionsByCapacityProviderPaginatorBase = AioPaginator[
        ListAgentRuntimeVersionsByCapacityProviderOutputTypeDef
    ]
else:
    _ListAgentRuntimeVersionsByCapacityProviderPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListAgentRuntimeVersionsByCapacityProviderPaginator(
    _ListAgentRuntimeVersionsByCapacityProviderPaginatorBase
):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/bedrock-agentcore-control/paginator/ListAgentRuntimeVersionsByCapacityProvider.html#BedrockAgentCoreControl.Paginator.ListAgentRuntimeVersionsByCapacityProvider)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_bedrock_agentcore_control/paginators/#listagentruntimeversionsbycapacityproviderpaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListAgentRuntimeVersionsByCapacityProviderInputPaginateTypeDef]
    ) -> AioPageIterator[ListAgentRuntimeVersionsByCapacityProviderOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/bedrock-agentcore-control/paginator/ListAgentRuntimeVersionsByCapacityProvider.html#BedrockAgentCoreControl.Paginator.ListAgentRuntimeVersionsByCapacityProvider.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_bedrock_agentcore_control/paginators/#listagentruntimeversionsbycapacityproviderpaginator)
        """


if TYPE_CHECKING:
    _ListAgentRuntimeVersionsPaginatorBase = AioPaginator[ListAgentRuntimeVersionsResponseTypeDef]
else:
    _ListAgentRuntimeVersionsPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListAgentRuntimeVersionsPaginator(_ListAgentRuntimeVersionsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/bedrock-agentcore-control/paginator/ListAgentRuntimeVersions.html#BedrockAgentCoreControl.Paginator.ListAgentRuntimeVersions)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_bedrock_agentcore_control/paginators/#listagentruntimeversionspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListAgentRuntimeVersionsRequestPaginateTypeDef]
    ) -> AioPageIterator[ListAgentRuntimeVersionsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/bedrock-agentcore-control/paginator/ListAgentRuntimeVersions.html#BedrockAgentCoreControl.Paginator.ListAgentRuntimeVersions.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_bedrock_agentcore_control/paginators/#listagentruntimeversionspaginator)
        """


if TYPE_CHECKING:
    _ListAgentRuntimesPaginatorBase = AioPaginator[ListAgentRuntimesResponseTypeDef]
else:
    _ListAgentRuntimesPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListAgentRuntimesPaginator(_ListAgentRuntimesPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/bedrock-agentcore-control/paginator/ListAgentRuntimes.html#BedrockAgentCoreControl.Paginator.ListAgentRuntimes)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_bedrock_agentcore_control/paginators/#listagentruntimespaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListAgentRuntimesRequestPaginateTypeDef]
    ) -> AioPageIterator[ListAgentRuntimesResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/bedrock-agentcore-control/paginator/ListAgentRuntimes.html#BedrockAgentCoreControl.Paginator.ListAgentRuntimes.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_bedrock_agentcore_control/paginators/#listagentruntimespaginator)
        """


if TYPE_CHECKING:
    _ListApiKeyCredentialProvidersPaginatorBase = AioPaginator[
        ListApiKeyCredentialProvidersResponseTypeDef
    ]
else:
    _ListApiKeyCredentialProvidersPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListApiKeyCredentialProvidersPaginator(_ListApiKeyCredentialProvidersPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/bedrock-agentcore-control/paginator/ListApiKeyCredentialProviders.html#BedrockAgentCoreControl.Paginator.ListApiKeyCredentialProviders)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_bedrock_agentcore_control/paginators/#listapikeycredentialproviderspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListApiKeyCredentialProvidersRequestPaginateTypeDef]
    ) -> AioPageIterator[ListApiKeyCredentialProvidersResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/bedrock-agentcore-control/paginator/ListApiKeyCredentialProviders.html#BedrockAgentCoreControl.Paginator.ListApiKeyCredentialProviders.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_bedrock_agentcore_control/paginators/#listapikeycredentialproviderspaginator)
        """


if TYPE_CHECKING:
    _ListBrowserProfilesPaginatorBase = AioPaginator[ListBrowserProfilesResponseTypeDef]
else:
    _ListBrowserProfilesPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListBrowserProfilesPaginator(_ListBrowserProfilesPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/bedrock-agentcore-control/paginator/ListBrowserProfiles.html#BedrockAgentCoreControl.Paginator.ListBrowserProfiles)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_bedrock_agentcore_control/paginators/#listbrowserprofilespaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListBrowserProfilesRequestPaginateTypeDef]
    ) -> AioPageIterator[ListBrowserProfilesResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/bedrock-agentcore-control/paginator/ListBrowserProfiles.html#BedrockAgentCoreControl.Paginator.ListBrowserProfiles.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_bedrock_agentcore_control/paginators/#listbrowserprofilespaginator)
        """


if TYPE_CHECKING:
    _ListBrowsersPaginatorBase = AioPaginator[ListBrowsersResponseTypeDef]
else:
    _ListBrowsersPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListBrowsersPaginator(_ListBrowsersPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/bedrock-agentcore-control/paginator/ListBrowsers.html#BedrockAgentCoreControl.Paginator.ListBrowsers)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_bedrock_agentcore_control/paginators/#listbrowserspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListBrowsersRequestPaginateTypeDef]
    ) -> AioPageIterator[ListBrowsersResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/bedrock-agentcore-control/paginator/ListBrowsers.html#BedrockAgentCoreControl.Paginator.ListBrowsers.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_bedrock_agentcore_control/paginators/#listbrowserspaginator)
        """


if TYPE_CHECKING:
    _ListCapacityProvidersPaginatorBase = AioPaginator[ListCapacityProvidersOutputTypeDef]
else:
    _ListCapacityProvidersPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListCapacityProvidersPaginator(_ListCapacityProvidersPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/bedrock-agentcore-control/paginator/ListCapacityProviders.html#BedrockAgentCoreControl.Paginator.ListCapacityProviders)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_bedrock_agentcore_control/paginators/#listcapacityproviderspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListCapacityProvidersInputPaginateTypeDef]
    ) -> AioPageIterator[ListCapacityProvidersOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/bedrock-agentcore-control/paginator/ListCapacityProviders.html#BedrockAgentCoreControl.Paginator.ListCapacityProviders.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_bedrock_agentcore_control/paginators/#listcapacityproviderspaginator)
        """


if TYPE_CHECKING:
    _ListCodeInterpretersPaginatorBase = AioPaginator[ListCodeInterpretersResponseTypeDef]
else:
    _ListCodeInterpretersPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListCodeInterpretersPaginator(_ListCodeInterpretersPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/bedrock-agentcore-control/paginator/ListCodeInterpreters.html#BedrockAgentCoreControl.Paginator.ListCodeInterpreters)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_bedrock_agentcore_control/paginators/#listcodeinterpreterspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListCodeInterpretersRequestPaginateTypeDef]
    ) -> AioPageIterator[ListCodeInterpretersResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/bedrock-agentcore-control/paginator/ListCodeInterpreters.html#BedrockAgentCoreControl.Paginator.ListCodeInterpreters.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_bedrock_agentcore_control/paginators/#listcodeinterpreterspaginator)
        """


if TYPE_CHECKING:
    _ListConfigurationBundleVersionsPaginatorBase = AioPaginator[
        ListConfigurationBundleVersionsResponseTypeDef
    ]
else:
    _ListConfigurationBundleVersionsPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListConfigurationBundleVersionsPaginator(_ListConfigurationBundleVersionsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/bedrock-agentcore-control/paginator/ListConfigurationBundleVersions.html#BedrockAgentCoreControl.Paginator.ListConfigurationBundleVersions)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_bedrock_agentcore_control/paginators/#listconfigurationbundleversionspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListConfigurationBundleVersionsRequestPaginateTypeDef]
    ) -> AioPageIterator[ListConfigurationBundleVersionsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/bedrock-agentcore-control/paginator/ListConfigurationBundleVersions.html#BedrockAgentCoreControl.Paginator.ListConfigurationBundleVersions.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_bedrock_agentcore_control/paginators/#listconfigurationbundleversionspaginator)
        """


if TYPE_CHECKING:
    _ListConfigurationBundlesPaginatorBase = AioPaginator[ListConfigurationBundlesResponseTypeDef]
else:
    _ListConfigurationBundlesPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListConfigurationBundlesPaginator(_ListConfigurationBundlesPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/bedrock-agentcore-control/paginator/ListConfigurationBundles.html#BedrockAgentCoreControl.Paginator.ListConfigurationBundles)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_bedrock_agentcore_control/paginators/#listconfigurationbundlespaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListConfigurationBundlesRequestPaginateTypeDef]
    ) -> AioPageIterator[ListConfigurationBundlesResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/bedrock-agentcore-control/paginator/ListConfigurationBundles.html#BedrockAgentCoreControl.Paginator.ListConfigurationBundles.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_bedrock_agentcore_control/paginators/#listconfigurationbundlespaginator)
        """


if TYPE_CHECKING:
    _ListConsentPortalsPaginatorBase = AioPaginator[ListConsentPortalsResponseTypeDef]
else:
    _ListConsentPortalsPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListConsentPortalsPaginator(_ListConsentPortalsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/bedrock-agentcore-control/paginator/ListConsentPortals.html#BedrockAgentCoreControl.Paginator.ListConsentPortals)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_bedrock_agentcore_control/paginators/#listconsentportalspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListConsentPortalsRequestPaginateTypeDef]
    ) -> AioPageIterator[ListConsentPortalsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/bedrock-agentcore-control/paginator/ListConsentPortals.html#BedrockAgentCoreControl.Paginator.ListConsentPortals.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_bedrock_agentcore_control/paginators/#listconsentportalspaginator)
        """


if TYPE_CHECKING:
    _ListDatasetExamplesPaginatorBase = AioPaginator[ListDatasetExamplesResponseTypeDef]
else:
    _ListDatasetExamplesPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListDatasetExamplesPaginator(_ListDatasetExamplesPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/bedrock-agentcore-control/paginator/ListDatasetExamples.html#BedrockAgentCoreControl.Paginator.ListDatasetExamples)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_bedrock_agentcore_control/paginators/#listdatasetexamplespaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListDatasetExamplesRequestPaginateTypeDef]
    ) -> AioPageIterator[ListDatasetExamplesResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/bedrock-agentcore-control/paginator/ListDatasetExamples.html#BedrockAgentCoreControl.Paginator.ListDatasetExamples.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_bedrock_agentcore_control/paginators/#listdatasetexamplespaginator)
        """


if TYPE_CHECKING:
    _ListDatasetVersionsPaginatorBase = AioPaginator[ListDatasetVersionsResponseTypeDef]
else:
    _ListDatasetVersionsPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListDatasetVersionsPaginator(_ListDatasetVersionsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/bedrock-agentcore-control/paginator/ListDatasetVersions.html#BedrockAgentCoreControl.Paginator.ListDatasetVersions)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_bedrock_agentcore_control/paginators/#listdatasetversionspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListDatasetVersionsRequestPaginateTypeDef]
    ) -> AioPageIterator[ListDatasetVersionsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/bedrock-agentcore-control/paginator/ListDatasetVersions.html#BedrockAgentCoreControl.Paginator.ListDatasetVersions.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_bedrock_agentcore_control/paginators/#listdatasetversionspaginator)
        """


if TYPE_CHECKING:
    _ListDatasetsPaginatorBase = AioPaginator[ListDatasetsResponseTypeDef]
else:
    _ListDatasetsPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListDatasetsPaginator(_ListDatasetsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/bedrock-agentcore-control/paginator/ListDatasets.html#BedrockAgentCoreControl.Paginator.ListDatasets)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_bedrock_agentcore_control/paginators/#listdatasetspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListDatasetsRequestPaginateTypeDef]
    ) -> AioPageIterator[ListDatasetsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/bedrock-agentcore-control/paginator/ListDatasets.html#BedrockAgentCoreControl.Paginator.ListDatasets.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_bedrock_agentcore_control/paginators/#listdatasetspaginator)
        """


if TYPE_CHECKING:
    _ListEvaluatorsPaginatorBase = AioPaginator[ListEvaluatorsResponseTypeDef]
else:
    _ListEvaluatorsPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListEvaluatorsPaginator(_ListEvaluatorsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/bedrock-agentcore-control/paginator/ListEvaluators.html#BedrockAgentCoreControl.Paginator.ListEvaluators)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_bedrock_agentcore_control/paginators/#listevaluatorspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListEvaluatorsRequestPaginateTypeDef]
    ) -> AioPageIterator[ListEvaluatorsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/bedrock-agentcore-control/paginator/ListEvaluators.html#BedrockAgentCoreControl.Paginator.ListEvaluators.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_bedrock_agentcore_control/paginators/#listevaluatorspaginator)
        """


if TYPE_CHECKING:
    _ListGatewayRateLimitsPaginatorBase = AioPaginator[ListGatewayRateLimitsResponseTypeDef]
else:
    _ListGatewayRateLimitsPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListGatewayRateLimitsPaginator(_ListGatewayRateLimitsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/bedrock-agentcore-control/paginator/ListGatewayRateLimits.html#BedrockAgentCoreControl.Paginator.ListGatewayRateLimits)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_bedrock_agentcore_control/paginators/#listgatewayratelimitspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListGatewayRateLimitsRequestPaginateTypeDef]
    ) -> AioPageIterator[ListGatewayRateLimitsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/bedrock-agentcore-control/paginator/ListGatewayRateLimits.html#BedrockAgentCoreControl.Paginator.ListGatewayRateLimits.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_bedrock_agentcore_control/paginators/#listgatewayratelimitspaginator)
        """


if TYPE_CHECKING:
    _ListGatewayRulesPaginatorBase = AioPaginator[ListGatewayRulesResponseTypeDef]
else:
    _ListGatewayRulesPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListGatewayRulesPaginator(_ListGatewayRulesPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/bedrock-agentcore-control/paginator/ListGatewayRules.html#BedrockAgentCoreControl.Paginator.ListGatewayRules)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_bedrock_agentcore_control/paginators/#listgatewayrulespaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListGatewayRulesRequestPaginateTypeDef]
    ) -> AioPageIterator[ListGatewayRulesResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/bedrock-agentcore-control/paginator/ListGatewayRules.html#BedrockAgentCoreControl.Paginator.ListGatewayRules.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_bedrock_agentcore_control/paginators/#listgatewayrulespaginator)
        """


if TYPE_CHECKING:
    _ListGatewayTargetsPaginatorBase = AioPaginator[ListGatewayTargetsResponseTypeDef]
else:
    _ListGatewayTargetsPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListGatewayTargetsPaginator(_ListGatewayTargetsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/bedrock-agentcore-control/paginator/ListGatewayTargets.html#BedrockAgentCoreControl.Paginator.ListGatewayTargets)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_bedrock_agentcore_control/paginators/#listgatewaytargetspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListGatewayTargetsRequestPaginateTypeDef]
    ) -> AioPageIterator[ListGatewayTargetsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/bedrock-agentcore-control/paginator/ListGatewayTargets.html#BedrockAgentCoreControl.Paginator.ListGatewayTargets.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_bedrock_agentcore_control/paginators/#listgatewaytargetspaginator)
        """


if TYPE_CHECKING:
    _ListGatewaysPaginatorBase = AioPaginator[ListGatewaysResponseTypeDef]
else:
    _ListGatewaysPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListGatewaysPaginator(_ListGatewaysPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/bedrock-agentcore-control/paginator/ListGateways.html#BedrockAgentCoreControl.Paginator.ListGateways)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_bedrock_agentcore_control/paginators/#listgatewayspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListGatewaysRequestPaginateTypeDef]
    ) -> AioPageIterator[ListGatewaysResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/bedrock-agentcore-control/paginator/ListGateways.html#BedrockAgentCoreControl.Paginator.ListGateways.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_bedrock_agentcore_control/paginators/#listgatewayspaginator)
        """


if TYPE_CHECKING:
    _ListHarnessEndpointsPaginatorBase = AioPaginator[ListHarnessEndpointsResponseTypeDef]
else:
    _ListHarnessEndpointsPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListHarnessEndpointsPaginator(_ListHarnessEndpointsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/bedrock-agentcore-control/paginator/ListHarnessEndpoints.html#BedrockAgentCoreControl.Paginator.ListHarnessEndpoints)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_bedrock_agentcore_control/paginators/#listharnessendpointspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListHarnessEndpointsRequestPaginateTypeDef]
    ) -> AioPageIterator[ListHarnessEndpointsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/bedrock-agentcore-control/paginator/ListHarnessEndpoints.html#BedrockAgentCoreControl.Paginator.ListHarnessEndpoints.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_bedrock_agentcore_control/paginators/#listharnessendpointspaginator)
        """


if TYPE_CHECKING:
    _ListHarnessVersionsPaginatorBase = AioPaginator[ListHarnessVersionsResponseTypeDef]
else:
    _ListHarnessVersionsPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListHarnessVersionsPaginator(_ListHarnessVersionsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/bedrock-agentcore-control/paginator/ListHarnessVersions.html#BedrockAgentCoreControl.Paginator.ListHarnessVersions)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_bedrock_agentcore_control/paginators/#listharnessversionspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListHarnessVersionsRequestPaginateTypeDef]
    ) -> AioPageIterator[ListHarnessVersionsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/bedrock-agentcore-control/paginator/ListHarnessVersions.html#BedrockAgentCoreControl.Paginator.ListHarnessVersions.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_bedrock_agentcore_control/paginators/#listharnessversionspaginator)
        """


if TYPE_CHECKING:
    _ListHarnessesPaginatorBase = AioPaginator[ListHarnessesResponseTypeDef]
else:
    _ListHarnessesPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListHarnessesPaginator(_ListHarnessesPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/bedrock-agentcore-control/paginator/ListHarnesses.html#BedrockAgentCoreControl.Paginator.ListHarnesses)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_bedrock_agentcore_control/paginators/#listharnessespaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListHarnessesRequestPaginateTypeDef]
    ) -> AioPageIterator[ListHarnessesResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/bedrock-agentcore-control/paginator/ListHarnesses.html#BedrockAgentCoreControl.Paginator.ListHarnesses.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_bedrock_agentcore_control/paginators/#listharnessespaginator)
        """


if TYPE_CHECKING:
    _ListMemoriesPaginatorBase = AioPaginator[ListMemoriesOutputTypeDef]
else:
    _ListMemoriesPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListMemoriesPaginator(_ListMemoriesPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/bedrock-agentcore-control/paginator/ListMemories.html#BedrockAgentCoreControl.Paginator.ListMemories)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_bedrock_agentcore_control/paginators/#listmemoriespaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListMemoriesInputPaginateTypeDef]
    ) -> AioPageIterator[ListMemoriesOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/bedrock-agentcore-control/paginator/ListMemories.html#BedrockAgentCoreControl.Paginator.ListMemories.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_bedrock_agentcore_control/paginators/#listmemoriespaginator)
        """


if TYPE_CHECKING:
    _ListOauth2CredentialProvidersPaginatorBase = AioPaginator[
        ListOauth2CredentialProvidersResponseTypeDef
    ]
else:
    _ListOauth2CredentialProvidersPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListOauth2CredentialProvidersPaginator(_ListOauth2CredentialProvidersPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/bedrock-agentcore-control/paginator/ListOauth2CredentialProviders.html#BedrockAgentCoreControl.Paginator.ListOauth2CredentialProviders)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_bedrock_agentcore_control/paginators/#listoauth2credentialproviderspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListOauth2CredentialProvidersRequestPaginateTypeDef]
    ) -> AioPageIterator[ListOauth2CredentialProvidersResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/bedrock-agentcore-control/paginator/ListOauth2CredentialProviders.html#BedrockAgentCoreControl.Paginator.ListOauth2CredentialProviders.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_bedrock_agentcore_control/paginators/#listoauth2credentialproviderspaginator)
        """


if TYPE_CHECKING:
    _ListOnlineEvaluationConfigsPaginatorBase = AioPaginator[
        ListOnlineEvaluationConfigsResponseTypeDef
    ]
else:
    _ListOnlineEvaluationConfigsPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListOnlineEvaluationConfigsPaginator(_ListOnlineEvaluationConfigsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/bedrock-agentcore-control/paginator/ListOnlineEvaluationConfigs.html#BedrockAgentCoreControl.Paginator.ListOnlineEvaluationConfigs)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_bedrock_agentcore_control/paginators/#listonlineevaluationconfigspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListOnlineEvaluationConfigsRequestPaginateTypeDef]
    ) -> AioPageIterator[ListOnlineEvaluationConfigsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/bedrock-agentcore-control/paginator/ListOnlineEvaluationConfigs.html#BedrockAgentCoreControl.Paginator.ListOnlineEvaluationConfigs.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_bedrock_agentcore_control/paginators/#listonlineevaluationconfigspaginator)
        """


if TYPE_CHECKING:
    _ListPaymentConnectorsPaginatorBase = AioPaginator[ListPaymentConnectorsResponseTypeDef]
else:
    _ListPaymentConnectorsPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListPaymentConnectorsPaginator(_ListPaymentConnectorsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/bedrock-agentcore-control/paginator/ListPaymentConnectors.html#BedrockAgentCoreControl.Paginator.ListPaymentConnectors)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_bedrock_agentcore_control/paginators/#listpaymentconnectorspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListPaymentConnectorsRequestPaginateTypeDef]
    ) -> AioPageIterator[ListPaymentConnectorsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/bedrock-agentcore-control/paginator/ListPaymentConnectors.html#BedrockAgentCoreControl.Paginator.ListPaymentConnectors.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_bedrock_agentcore_control/paginators/#listpaymentconnectorspaginator)
        """


if TYPE_CHECKING:
    _ListPaymentCredentialProvidersPaginatorBase = AioPaginator[
        ListPaymentCredentialProvidersResponseTypeDef
    ]
else:
    _ListPaymentCredentialProvidersPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListPaymentCredentialProvidersPaginator(_ListPaymentCredentialProvidersPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/bedrock-agentcore-control/paginator/ListPaymentCredentialProviders.html#BedrockAgentCoreControl.Paginator.ListPaymentCredentialProviders)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_bedrock_agentcore_control/paginators/#listpaymentcredentialproviderspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListPaymentCredentialProvidersRequestPaginateTypeDef]
    ) -> AioPageIterator[ListPaymentCredentialProvidersResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/bedrock-agentcore-control/paginator/ListPaymentCredentialProviders.html#BedrockAgentCoreControl.Paginator.ListPaymentCredentialProviders.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_bedrock_agentcore_control/paginators/#listpaymentcredentialproviderspaginator)
        """


if TYPE_CHECKING:
    _ListPaymentManagersPaginatorBase = AioPaginator[ListPaymentManagersResponseTypeDef]
else:
    _ListPaymentManagersPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListPaymentManagersPaginator(_ListPaymentManagersPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/bedrock-agentcore-control/paginator/ListPaymentManagers.html#BedrockAgentCoreControl.Paginator.ListPaymentManagers)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_bedrock_agentcore_control/paginators/#listpaymentmanagerspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListPaymentManagersRequestPaginateTypeDef]
    ) -> AioPageIterator[ListPaymentManagersResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/bedrock-agentcore-control/paginator/ListPaymentManagers.html#BedrockAgentCoreControl.Paginator.ListPaymentManagers.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_bedrock_agentcore_control/paginators/#listpaymentmanagerspaginator)
        """


if TYPE_CHECKING:
    _ListPoliciesPaginatorBase = AioPaginator[ListPoliciesResponseTypeDef]
else:
    _ListPoliciesPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListPoliciesPaginator(_ListPoliciesPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/bedrock-agentcore-control/paginator/ListPolicies.html#BedrockAgentCoreControl.Paginator.ListPolicies)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_bedrock_agentcore_control/paginators/#listpoliciespaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListPoliciesRequestPaginateTypeDef]
    ) -> AioPageIterator[ListPoliciesResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/bedrock-agentcore-control/paginator/ListPolicies.html#BedrockAgentCoreControl.Paginator.ListPolicies.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_bedrock_agentcore_control/paginators/#listpoliciespaginator)
        """


if TYPE_CHECKING:
    _ListPolicyEngineSummariesPaginatorBase = AioPaginator[ListPolicyEngineSummariesResponseTypeDef]
else:
    _ListPolicyEngineSummariesPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListPolicyEngineSummariesPaginator(_ListPolicyEngineSummariesPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/bedrock-agentcore-control/paginator/ListPolicyEngineSummaries.html#BedrockAgentCoreControl.Paginator.ListPolicyEngineSummaries)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_bedrock_agentcore_control/paginators/#listpolicyenginesummariespaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListPolicyEngineSummariesRequestPaginateTypeDef]
    ) -> AioPageIterator[ListPolicyEngineSummariesResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/bedrock-agentcore-control/paginator/ListPolicyEngineSummaries.html#BedrockAgentCoreControl.Paginator.ListPolicyEngineSummaries.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_bedrock_agentcore_control/paginators/#listpolicyenginesummariespaginator)
        """


if TYPE_CHECKING:
    _ListPolicyEnginesPaginatorBase = AioPaginator[ListPolicyEnginesResponsePaginatorTypeDef]
else:
    _ListPolicyEnginesPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListPolicyEnginesPaginator(_ListPolicyEnginesPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/bedrock-agentcore-control/paginator/ListPolicyEngines.html#BedrockAgentCoreControl.Paginator.ListPolicyEngines)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_bedrock_agentcore_control/paginators/#listpolicyenginespaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListPolicyEnginesRequestPaginateTypeDef]
    ) -> AioPageIterator[ListPolicyEnginesResponsePaginatorTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/bedrock-agentcore-control/paginator/ListPolicyEngines.html#BedrockAgentCoreControl.Paginator.ListPolicyEngines.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_bedrock_agentcore_control/paginators/#listpolicyenginespaginator)
        """


if TYPE_CHECKING:
    _ListPolicyGenerationAssetsPaginatorBase = AioPaginator[
        ListPolicyGenerationAssetsResponseTypeDef
    ]
else:
    _ListPolicyGenerationAssetsPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListPolicyGenerationAssetsPaginator(_ListPolicyGenerationAssetsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/bedrock-agentcore-control/paginator/ListPolicyGenerationAssets.html#BedrockAgentCoreControl.Paginator.ListPolicyGenerationAssets)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_bedrock_agentcore_control/paginators/#listpolicygenerationassetspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListPolicyGenerationAssetsRequestPaginateTypeDef]
    ) -> AioPageIterator[ListPolicyGenerationAssetsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/bedrock-agentcore-control/paginator/ListPolicyGenerationAssets.html#BedrockAgentCoreControl.Paginator.ListPolicyGenerationAssets.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_bedrock_agentcore_control/paginators/#listpolicygenerationassetspaginator)
        """


if TYPE_CHECKING:
    _ListPolicyGenerationSummariesPaginatorBase = AioPaginator[
        ListPolicyGenerationSummariesResponseTypeDef
    ]
else:
    _ListPolicyGenerationSummariesPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListPolicyGenerationSummariesPaginator(_ListPolicyGenerationSummariesPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/bedrock-agentcore-control/paginator/ListPolicyGenerationSummaries.html#BedrockAgentCoreControl.Paginator.ListPolicyGenerationSummaries)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_bedrock_agentcore_control/paginators/#listpolicygenerationsummariespaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListPolicyGenerationSummariesRequestPaginateTypeDef]
    ) -> AioPageIterator[ListPolicyGenerationSummariesResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/bedrock-agentcore-control/paginator/ListPolicyGenerationSummaries.html#BedrockAgentCoreControl.Paginator.ListPolicyGenerationSummaries.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_bedrock_agentcore_control/paginators/#listpolicygenerationsummariespaginator)
        """


if TYPE_CHECKING:
    _ListPolicyGenerationsPaginatorBase = AioPaginator[ListPolicyGenerationsResponseTypeDef]
else:
    _ListPolicyGenerationsPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListPolicyGenerationsPaginator(_ListPolicyGenerationsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/bedrock-agentcore-control/paginator/ListPolicyGenerations.html#BedrockAgentCoreControl.Paginator.ListPolicyGenerations)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_bedrock_agentcore_control/paginators/#listpolicygenerationspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListPolicyGenerationsRequestPaginateTypeDef]
    ) -> AioPageIterator[ListPolicyGenerationsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/bedrock-agentcore-control/paginator/ListPolicyGenerations.html#BedrockAgentCoreControl.Paginator.ListPolicyGenerations.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_bedrock_agentcore_control/paginators/#listpolicygenerationspaginator)
        """


if TYPE_CHECKING:
    _ListPolicySummariesPaginatorBase = AioPaginator[ListPolicySummariesResponseTypeDef]
else:
    _ListPolicySummariesPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListPolicySummariesPaginator(_ListPolicySummariesPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/bedrock-agentcore-control/paginator/ListPolicySummaries.html#BedrockAgentCoreControl.Paginator.ListPolicySummaries)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_bedrock_agentcore_control/paginators/#listpolicysummariespaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListPolicySummariesRequestPaginateTypeDef]
    ) -> AioPageIterator[ListPolicySummariesResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/bedrock-agentcore-control/paginator/ListPolicySummaries.html#BedrockAgentCoreControl.Paginator.ListPolicySummaries.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_bedrock_agentcore_control/paginators/#listpolicysummariespaginator)
        """


if TYPE_CHECKING:
    _ListRegistriesPaginatorBase = AioPaginator[ListRegistriesResponseTypeDef]
else:
    _ListRegistriesPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListRegistriesPaginator(_ListRegistriesPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/bedrock-agentcore-control/paginator/ListRegistries.html#BedrockAgentCoreControl.Paginator.ListRegistries)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_bedrock_agentcore_control/paginators/#listregistriespaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListRegistriesRequestPaginateTypeDef]
    ) -> AioPageIterator[ListRegistriesResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/bedrock-agentcore-control/paginator/ListRegistries.html#BedrockAgentCoreControl.Paginator.ListRegistries.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_bedrock_agentcore_control/paginators/#listregistriespaginator)
        """


if TYPE_CHECKING:
    _ListRegistryRecordsPaginatorBase = AioPaginator[ListRegistryRecordsResponseTypeDef]
else:
    _ListRegistryRecordsPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListRegistryRecordsPaginator(_ListRegistryRecordsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/bedrock-agentcore-control/paginator/ListRegistryRecords.html#BedrockAgentCoreControl.Paginator.ListRegistryRecords)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_bedrock_agentcore_control/paginators/#listregistryrecordspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListRegistryRecordsRequestPaginateTypeDef]
    ) -> AioPageIterator[ListRegistryRecordsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/bedrock-agentcore-control/paginator/ListRegistryRecords.html#BedrockAgentCoreControl.Paginator.ListRegistryRecords.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_bedrock_agentcore_control/paginators/#listregistryrecordspaginator)
        """


if TYPE_CHECKING:
    _ListWorkloadIdentitiesPaginatorBase = AioPaginator[ListWorkloadIdentitiesResponseTypeDef]
else:
    _ListWorkloadIdentitiesPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListWorkloadIdentitiesPaginator(_ListWorkloadIdentitiesPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/bedrock-agentcore-control/paginator/ListWorkloadIdentities.html#BedrockAgentCoreControl.Paginator.ListWorkloadIdentities)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_bedrock_agentcore_control/paginators/#listworkloadidentitiespaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListWorkloadIdentitiesRequestPaginateTypeDef]
    ) -> AioPageIterator[ListWorkloadIdentitiesResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/bedrock-agentcore-control/paginator/ListWorkloadIdentities.html#BedrockAgentCoreControl.Paginator.ListWorkloadIdentities.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_bedrock_agentcore_control/paginators/#listworkloadidentitiespaginator)
        """
