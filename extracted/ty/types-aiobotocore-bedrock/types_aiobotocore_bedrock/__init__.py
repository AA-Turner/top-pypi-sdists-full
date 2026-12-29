"""
Main interface for bedrock service.

[Documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_bedrock/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from aiobotocore.session import get_session
    from types_aiobotocore_bedrock import (
        BedrockClient,
        Client,
        ListAdvancedPromptOptimizationJobsPaginator,
        ListAutomatedReasoningPoliciesPaginator,
        ListAutomatedReasoningPolicyBuildWorkflowsPaginator,
        ListAutomatedReasoningPolicyTestCasesPaginator,
        ListAutomatedReasoningPolicyTestResultsPaginator,
        ListCustomModelDeploymentsPaginator,
        ListCustomModelsPaginator,
        ListEnforcedGuardrailsConfigurationPaginator,
        ListEvaluationJobsPaginator,
        ListGuardrailsPaginator,
        ListImportedModelsPaginator,
        ListInferenceProfilesPaginator,
        ListMarketplaceModelEndpointsPaginator,
        ListModelCopyJobsPaginator,
        ListModelCustomizationJobsPaginator,
        ListModelImportJobsPaginator,
        ListModelInvocationJobsPaginator,
        ListProjectsPaginator,
        ListPromptRoutersPaginator,
        ListProvisionedModelThroughputsPaginator,
        ListTrustedAccessProgramsPaginator,
    )

    session = get_session()
    async with session.create_client("bedrock") as client:
        client: BedrockClient
        ...


    list_advanced_prompt_optimization_jobs_paginator: ListAdvancedPromptOptimizationJobsPaginator = client.get_paginator("list_advanced_prompt_optimization_jobs")
    list_automated_reasoning_policies_paginator: ListAutomatedReasoningPoliciesPaginator = client.get_paginator("list_automated_reasoning_policies")
    list_automated_reasoning_policy_build_workflows_paginator: ListAutomatedReasoningPolicyBuildWorkflowsPaginator = client.get_paginator("list_automated_reasoning_policy_build_workflows")
    list_automated_reasoning_policy_test_cases_paginator: ListAutomatedReasoningPolicyTestCasesPaginator = client.get_paginator("list_automated_reasoning_policy_test_cases")
    list_automated_reasoning_policy_test_results_paginator: ListAutomatedReasoningPolicyTestResultsPaginator = client.get_paginator("list_automated_reasoning_policy_test_results")
    list_custom_model_deployments_paginator: ListCustomModelDeploymentsPaginator = client.get_paginator("list_custom_model_deployments")
    list_custom_models_paginator: ListCustomModelsPaginator = client.get_paginator("list_custom_models")
    list_enforced_guardrails_configuration_paginator: ListEnforcedGuardrailsConfigurationPaginator = client.get_paginator("list_enforced_guardrails_configuration")
    list_evaluation_jobs_paginator: ListEvaluationJobsPaginator = client.get_paginator("list_evaluation_jobs")
    list_guardrails_paginator: ListGuardrailsPaginator = client.get_paginator("list_guardrails")
    list_imported_models_paginator: ListImportedModelsPaginator = client.get_paginator("list_imported_models")
    list_inference_profiles_paginator: ListInferenceProfilesPaginator = client.get_paginator("list_inference_profiles")
    list_marketplace_model_endpoints_paginator: ListMarketplaceModelEndpointsPaginator = client.get_paginator("list_marketplace_model_endpoints")
    list_model_copy_jobs_paginator: ListModelCopyJobsPaginator = client.get_paginator("list_model_copy_jobs")
    list_model_customization_jobs_paginator: ListModelCustomizationJobsPaginator = client.get_paginator("list_model_customization_jobs")
    list_model_import_jobs_paginator: ListModelImportJobsPaginator = client.get_paginator("list_model_import_jobs")
    list_model_invocation_jobs_paginator: ListModelInvocationJobsPaginator = client.get_paginator("list_model_invocation_jobs")
    list_projects_paginator: ListProjectsPaginator = client.get_paginator("list_projects")
    list_prompt_routers_paginator: ListPromptRoutersPaginator = client.get_paginator("list_prompt_routers")
    list_provisioned_model_throughputs_paginator: ListProvisionedModelThroughputsPaginator = client.get_paginator("list_provisioned_model_throughputs")
    list_trusted_access_programs_paginator: ListTrustedAccessProgramsPaginator = client.get_paginator("list_trusted_access_programs")
    ```
"""

from .client import BedrockClient
from .paginator import (
    ListAdvancedPromptOptimizationJobsPaginator,
    ListAutomatedReasoningPoliciesPaginator,
    ListAutomatedReasoningPolicyBuildWorkflowsPaginator,
    ListAutomatedReasoningPolicyTestCasesPaginator,
    ListAutomatedReasoningPolicyTestResultsPaginator,
    ListCustomModelDeploymentsPaginator,
    ListCustomModelsPaginator,
    ListEnforcedGuardrailsConfigurationPaginator,
    ListEvaluationJobsPaginator,
    ListGuardrailsPaginator,
    ListImportedModelsPaginator,
    ListInferenceProfilesPaginator,
    ListMarketplaceModelEndpointsPaginator,
    ListModelCopyJobsPaginator,
    ListModelCustomizationJobsPaginator,
    ListModelImportJobsPaginator,
    ListModelInvocationJobsPaginator,
    ListProjectsPaginator,
    ListPromptRoutersPaginator,
    ListProvisionedModelThroughputsPaginator,
    ListTrustedAccessProgramsPaginator,
)

Client = BedrockClient


__all__ = (
    "BedrockClient",
    "Client",
    "ListAdvancedPromptOptimizationJobsPaginator",
    "ListAutomatedReasoningPoliciesPaginator",
    "ListAutomatedReasoningPolicyBuildWorkflowsPaginator",
    "ListAutomatedReasoningPolicyTestCasesPaginator",
    "ListAutomatedReasoningPolicyTestResultsPaginator",
    "ListCustomModelDeploymentsPaginator",
    "ListCustomModelsPaginator",
    "ListEnforcedGuardrailsConfigurationPaginator",
    "ListEvaluationJobsPaginator",
    "ListGuardrailsPaginator",
    "ListImportedModelsPaginator",
    "ListInferenceProfilesPaginator",
    "ListMarketplaceModelEndpointsPaginator",
    "ListModelCopyJobsPaginator",
    "ListModelCustomizationJobsPaginator",
    "ListModelImportJobsPaginator",
    "ListModelInvocationJobsPaginator",
    "ListProjectsPaginator",
    "ListPromptRoutersPaginator",
    "ListProvisionedModelThroughputsPaginator",
    "ListTrustedAccessProgramsPaginator",
)
