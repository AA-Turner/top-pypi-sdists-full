"""
Type annotations for bedrock-agentcore-control service type definitions.

[Documentation](https://youtype.github.io/types_boto3_docs/types_boto3_bedrock_agentcore_control/type_defs/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from types_boto3_bedrock_agentcore_control.type_defs import AgentCardDefinitionTypeDef

    data: AgentCardDefinitionTypeDef = ...
    ```
"""

from __future__ import annotations

import sys
from collections.abc import Mapping, Sequence
from datetime import datetime
from typing import Any, Union

from .literals import (
    ActorTokenContentTypeType,
    AgentInsightStoreEnablementStatusType,
    AgentInsightStoreEncryptionModeType,
    AgentInsightStoreStatusType,
    AgentManagedRuntimeTypeType,
    AgentRuntimeArchitectureType,
    AgentRuntimeEndpointStatusType,
    AgentRuntimeQuarantineStatusType,
    AgentRuntimeStatusType,
    AmazonPayEnvironmentTypeType,
    AmazonPayRegionTypeType,
    ApiKeyCredentialLocationType,
    AuthorizerTypeType,
    BrowserEnterprisePolicyTypeType,
    BrowserNetworkModeType,
    BrowserProfileStatusType,
    BrowserStatusType,
    CapacityProviderStatusCodeType,
    CapacityProviderStatusType,
    CapacityReservationPreferenceType,
    CircuitBreakerModeType,
    ClaimMatchOperatorTypeType,
    ClientAuthenticationMethodTypeType,
    ClusteringFrequencyType,
    CodeInterpreterNetworkModeType,
    CodeInterpreterStatusType,
    CoinbaseCdpSecretType,
    ConfigurationBundleStatusType,
    ConsentPortalStatusType,
    ContentLevelType,
    CredentialProviderTypeType,
    CredentialProviderVendorTypeType,
    DatasetSchemaTypeType,
    DatasetStatusType,
    DescriptorTypeType,
    DraftStatusType,
    EbsVolumeTypeType,
    EndpointIpAddressTypeType,
    EnforcementModeType,
    EvaluatorLevelType,
    EvaluatorStatusType,
    EvaluatorTypeType,
    ExampleFieldType,
    ExtractionTypeType,
    FallbackErrorType,
    FilterOperatorType,
    FindingTypeType,
    GatewayInterceptionPointType,
    GatewayPolicyEngineModeType,
    GatewayRateLimitStatusType,
    GatewayRuleStatusType,
    GatewayStatusType,
    HarnessBedrockApiFormatType,
    HarnessEndpointStatusType,
    HarnessHookFailureModeType,
    HarnessManagedMemoryStrategyTypeType,
    HarnessOpenAiApiFormatType,
    HarnessStatusType,
    HarnessToolTypeType,
    HarnessTruncationStrategyType,
    InboundTokenClaimValueTypeType,
    IncludedDataType,
    KeyTypeType,
    ListingFailureModeType,
    ListingModeType,
    MatchOperatorType,
    MemoryStatusType,
    MemoryStrategyStatusType,
    MemoryStrategyTypeType,
    MemoryViewType,
    MetadataValueTypeType,
    MonitoringType,
    NestedVirtualizationType,
    NetworkModeType,
    OAuthGrantTypeType,
    OnBehalfOfTokenExchangeGrantTypeTypeType,
    OnlineEvaluationConfigStatusType,
    OnlineEvaluationExecutionStatusType,
    OperatingSystemType,
    OverrideTypeType,
    PassthroughProtocolTypeType,
    PaymentConnectorProvisionModeType,
    PaymentConnectorStatusType,
    PaymentConnectorTypeType,
    PaymentCredentialProviderVendorTypeType,
    PaymentManagerStatusType,
    PaymentsAuthorizerTypeType,
    PayPalEnvironmentTypeType,
    PeriodType,
    PolicyEngineStatusType,
    PolicyGenerationStatusType,
    PolicyInformationProviderParameterTypeNameType,
    PolicyStatusType,
    PolicyValidationModeType,
    PrincipalMatchOperatorType,
    PrivilegeModeType,
    PromptCachingModeType,
    PropagatedHeadersEncodingType,
    ProviderType,
    RegistryAuthorizerTypeType,
    RegistryRecordCredentialProviderTypeType,
    RegistryRecordStatusType,
    RegistryStatusType,
    ResourceTypeType,
    ResponseInterceptionModeType,
    RestApiMethodType,
    ResultDestinationType,
    SchemaTypeType,
    SecretSourceTypeType,
    ServerProtocolType,
    SigningAlgorithmType,
    StaticQueryParameterConflictResolutionType,
    StatusType,
    SvidSigningAlgorithmType,
    TargetProtocolTypeType,
    TargetStatusType,
    TargetTypeType,
    WafFailureModeType,
)

if sys.version_info >= (3, 12):
    from typing import Literal, NotRequired, TypedDict
else:
    from typing_extensions import Literal, NotRequired, TypedDict


__all__ = (
    "A2aDescriptorTypeDef",
    "ActionOutputTypeDef",
    "ActionTypeDef",
    "ActionUnionTypeDef",
    "AddDatasetExamplesRequestTypeDef",
    "AddDatasetExamplesResponseTypeDef",
    "AgentCardDefinitionTypeDef",
    "AgentInsightStoreEncryptionConfigurationTypeDef",
    "AgentInsightStoreSummaryTypeDef",
    "AgentRuntimeArtifactOutputTypeDef",
    "AgentRuntimeArtifactTypeDef",
    "AgentRuntimeArtifactUnionTypeDef",
    "AgentRuntimeEndpointTypeDef",
    "AgentRuntimeTypeDef",
    "AgentRuntimeVersionSummaryTypeDef",
    "AgentSkillsDescriptorTypeDef",
    "AllowedPortTypeDef",
    "AllowedWorkloadConfigurationOutputTypeDef",
    "AllowedWorkloadConfigurationTypeDef",
    "AllowedWorkloadConfigurationUnionTypeDef",
    "AmazonPayConfigurationInputTypeDef",
    "AmazonPayConfigurationOutputTypeDef",
    "ApiGatewayTargetConfigurationOutputTypeDef",
    "ApiGatewayTargetConfigurationTypeDef",
    "ApiGatewayToolConfigurationOutputTypeDef",
    "ApiGatewayToolConfigurationTypeDef",
    "ApiGatewayToolFilterOutputTypeDef",
    "ApiGatewayToolFilterTypeDef",
    "ApiGatewayToolOverrideTypeDef",
    "ApiKeyCredentialProviderItemTypeDef",
    "ApiKeyCredentialProviderTypeDef",
    "ApiSchemaConfigurationTypeDef",
    "ApprovalConfigurationTypeDef",
    "AtlassianOauth2ProviderConfigInputTypeDef",
    "AtlassianOauth2ProviderConfigOutputTypeDef",
    "AuthorizationDataTypeDef",
    "AuthorizerConfigurationOutputTypeDef",
    "AuthorizerConfigurationTypeDef",
    "AuthorizerConfigurationUnionTypeDef",
    "AuthorizingClaimMatchValueTypeOutputTypeDef",
    "AuthorizingClaimMatchValueTypeTypeDef",
    "AuthorizingClaimMatchValueTypeUnionTypeDef",
    "AwsBillingConnectorConfigurationTypeDef",
    "BatchPutGatewayRateLimitsRequestTypeDef",
    "BatchPutGatewayRateLimitsResponseTypeDef",
    "BatchPutLimitEntryTypeDef",
    "BedrockEvaluatorModelConfigOutputTypeDef",
    "BedrockEvaluatorModelConfigTypeDef",
    "BrowserEnterprisePolicyTypeDef",
    "BrowserNetworkConfigurationOutputTypeDef",
    "BrowserNetworkConfigurationTypeDef",
    "BrowserNetworkConfigurationUnionTypeDef",
    "BrowserProfileSummaryTypeDef",
    "BrowserSigningConfigInputTypeDef",
    "BrowserSigningConfigOutputTypeDef",
    "BrowserSummaryTypeDef",
    "BuildLifecycleHooksTypeDef",
    "CapacityProviderConfigurationTypeDef",
    "CapacityProviderSummaryTypeDef",
    "CapacityProviderVolumeConfigurationTypeDef",
    "CapacityReservationSpecificationTypeDef",
    "CapacityReservationTargetTypeDef",
    "CategoricalScaleDefinitionTypeDef",
    "CedarPolicyTypeDef",
    "CertificateConfigurationTypeDef",
    "CertificateLocationTypeDef",
    "CertificateTypeDef",
    "CircuitBreakerConfigurationTypeDef",
    "ClaimMatchValueTypeOutputTypeDef",
    "ClaimMatchValueTypeTypeDef",
    "ClaimMatchValueTypeUnionTypeDef",
    "CloudWatchLogsInputConfigOutputTypeDef",
    "CloudWatchLogsInputConfigTypeDef",
    "CloudWatchOutputConfigTypeDef",
    "ClusteringConfigOutputTypeDef",
    "ClusteringConfigTypeDef",
    "ClusteringConfigUnionTypeDef",
    "CodeBasedEvaluatorConfigTypeDef",
    "CodeConfigurationOutputTypeDef",
    "CodeConfigurationTypeDef",
    "CodeInterpreterNetworkConfigurationOutputTypeDef",
    "CodeInterpreterNetworkConfigurationTypeDef",
    "CodeInterpreterNetworkConfigurationUnionTypeDef",
    "CodeInterpreterSummaryTypeDef",
    "CodeTypeDef",
    "CoinbaseCdpConfigurationInputTypeDef",
    "CoinbaseCdpConfigurationOutputTypeDef",
    "CoinbaseCdpRotationTargetsTypeDef",
    "ComponentConfigurationOutputTypeDef",
    "ComponentConfigurationTypeDef",
    "ComponentConfigurationUnionTypeDef",
    "ComputeConfigurationOutputTypeDef",
    "ComputeConfigurationTypeDef",
    "ComputeConfigurationUnionTypeDef",
    "ConditionOutputTypeDef",
    "ConditionTypeDef",
    "ConditionUnionTypeDef",
    "ConfigurationBundleActionOutputTypeDef",
    "ConfigurationBundleActionTypeDef",
    "ConfigurationBundleActionUnionTypeDef",
    "ConfigurationBundleReferenceTypeDef",
    "ConfigurationBundleSummaryTypeDef",
    "ConfigurationBundleVersionSummaryTypeDef",
    "ConnectorConfigurationOutputTypeDef",
    "ConnectorConfigurationTypeDef",
    "ConnectorParameterOverrideTypeDef",
    "ConnectorSourceTypeDef",
    "ConnectorTargetConfigurationOutputTypeDef",
    "ConnectorTargetConfigurationTypeDef",
    "ConsentPortalIdpConfigOutputTypeDef",
    "ConsentPortalIdpConfigTypeDef",
    "ConsentPortalIdpConfigUnionTypeDef",
    "ConsentPortalSourceTypeDef",
    "ConsentPortalSummaryTypeDef",
    "ConsolidationConfigurationTypeDef",
    "ContainerConfigurationTypeDef",
    "ContentConfigurationTypeDef",
    "ContentTypeDef",
    "CpuConfigurationTypeDef",
    "CpuOptionsTypeDef",
    "CreateAgentRuntimeEndpointRequestTypeDef",
    "CreateAgentRuntimeEndpointResponseTypeDef",
    "CreateAgentRuntimeRequestTypeDef",
    "CreateAgentRuntimeResponseTypeDef",
    "CreateApiKeyCredentialProviderRequestTypeDef",
    "CreateApiKeyCredentialProviderResponseTypeDef",
    "CreateBrowserProfileRequestTypeDef",
    "CreateBrowserProfileResponseTypeDef",
    "CreateBrowserRequestTypeDef",
    "CreateBrowserResponseTypeDef",
    "CreateCapacityProviderInputTypeDef",
    "CreateCapacityProviderOutputTypeDef",
    "CreateCodeInterpreterRequestTypeDef",
    "CreateCodeInterpreterResponseTypeDef",
    "CreateConfigurationBundleRequestTypeDef",
    "CreateConfigurationBundleResponseTypeDef",
    "CreateConsentPortalRequestTypeDef",
    "CreateConsentPortalResponseTypeDef",
    "CreateDatasetRequestTypeDef",
    "CreateDatasetResponseTypeDef",
    "CreateDatasetVersionRequestTypeDef",
    "CreateDatasetVersionResponseTypeDef",
    "CreateEvaluatorRequestTypeDef",
    "CreateEvaluatorResponseTypeDef",
    "CreateGatewayRateLimitRequestTypeDef",
    "CreateGatewayRateLimitResponseTypeDef",
    "CreateGatewayRequestTypeDef",
    "CreateGatewayResponseTypeDef",
    "CreateGatewayRuleRequestTypeDef",
    "CreateGatewayRuleResponseTypeDef",
    "CreateGatewayTargetRequestTypeDef",
    "CreateGatewayTargetResponseTypeDef",
    "CreateHarnessEndpointRequestTypeDef",
    "CreateHarnessEndpointResponseTypeDef",
    "CreateHarnessRequestTypeDef",
    "CreateHarnessResponseTypeDef",
    "CreateMemoryInputTypeDef",
    "CreateMemoryOutputTypeDef",
    "CreateOauth2CredentialProviderRequestTypeDef",
    "CreateOauth2CredentialProviderResponseTypeDef",
    "CreateOnlineEvaluationConfigRequestTypeDef",
    "CreateOnlineEvaluationConfigResponseTypeDef",
    "CreatePaymentConnectorRequestTypeDef",
    "CreatePaymentConnectorResponseTypeDef",
    "CreatePaymentCredentialProviderRequestTypeDef",
    "CreatePaymentCredentialProviderResponseTypeDef",
    "CreatePaymentManagerRequestTypeDef",
    "CreatePaymentManagerResponseTypeDef",
    "CreatePolicyEngineRequestTypeDef",
    "CreatePolicyEngineResponseTypeDef",
    "CreatePolicyInformationProviderConfigurationTypeDef",
    "CreatePolicyRequestTypeDef",
    "CreatePolicyResponseTypeDef",
    "CreateRegistryRecordRequestTypeDef",
    "CreateRegistryRecordResponseTypeDef",
    "CreateRegistryRequestTypeDef",
    "CreateRegistryResponseTypeDef",
    "CreateWorkloadIdentityRequestTypeDef",
    "CreateWorkloadIdentityResponseTypeDef",
    "CredentialProviderConfigurationOutputTypeDef",
    "CredentialProviderConfigurationTypeDef",
    "CredentialProviderConfigurationUnionTypeDef",
    "CredentialProviderOutputTypeDef",
    "CredentialProviderTypeDef",
    "CredentialProviderUnionTypeDef",
    "CredentialRotationConfigTypeDef",
    "CredentialsProviderConfigurationTypeDef",
    "CustomClaimValidationTypeOutputTypeDef",
    "CustomClaimValidationTypeTypeDef",
    "CustomClaimValidationTypeUnionTypeDef",
    "CustomConfigurationInputTypeDef",
    "CustomConsolidationConfigurationInputTypeDef",
    "CustomConsolidationConfigurationTypeDef",
    "CustomDescriptorTypeDef",
    "CustomExtractionConfigurationInputTypeDef",
    "CustomExtractionConfigurationTypeDef",
    "CustomJWTAuthorizerConfigurationOutputTypeDef",
    "CustomJWTAuthorizerConfigurationTypeDef",
    "CustomJWTAuthorizerConfigurationUnionTypeDef",
    "CustomMemoryStrategyInputTypeDef",
    "CustomOauth2ProviderConfigInputTypeDef",
    "CustomOauth2ProviderConfigOutputTypeDef",
    "CustomReflectionConfigurationInputTypeDef",
    "CustomReflectionConfigurationTypeDef",
    "CustomTransformConfigurationTypeDef",
    "DataSourceConfigOutputTypeDef",
    "DataSourceConfigTypeDef",
    "DataSourceConfigUnionTypeDef",
    "DataSourceTypeTypeDef",
    "DatasetSummaryTypeDef",
    "DatasetVersionSummaryTypeDef",
    "DeleteAgentRuntimeEndpointRequestTypeDef",
    "DeleteAgentRuntimeEndpointResponseTypeDef",
    "DeleteAgentRuntimeRequestTypeDef",
    "DeleteAgentRuntimeResponseTypeDef",
    "DeleteApiKeyCredentialProviderRequestTypeDef",
    "DeleteBrowserProfileRequestTypeDef",
    "DeleteBrowserProfileResponseTypeDef",
    "DeleteBrowserRequestTypeDef",
    "DeleteBrowserResponseTypeDef",
    "DeleteCapacityProviderInputTypeDef",
    "DeleteCapacityProviderOutputTypeDef",
    "DeleteCodeInterpreterRequestTypeDef",
    "DeleteCodeInterpreterResponseTypeDef",
    "DeleteConfigurationBundleRequestTypeDef",
    "DeleteConfigurationBundleResponseTypeDef",
    "DeleteConsentPortalRequestTypeDef",
    "DeleteDatasetExamplesRequestTypeDef",
    "DeleteDatasetExamplesResponseTypeDef",
    "DeleteDatasetRequestTypeDef",
    "DeleteDatasetResponseTypeDef",
    "DeleteEvaluatorRequestTypeDef",
    "DeleteEvaluatorResponseTypeDef",
    "DeleteGatewayRateLimitRequestTypeDef",
    "DeleteGatewayRateLimitResponseTypeDef",
    "DeleteGatewayRequestTypeDef",
    "DeleteGatewayResponseTypeDef",
    "DeleteGatewayRuleRequestTypeDef",
    "DeleteGatewayRuleResponseTypeDef",
    "DeleteGatewayTargetRequestTypeDef",
    "DeleteGatewayTargetResponseTypeDef",
    "DeleteHarnessEndpointRequestTypeDef",
    "DeleteHarnessEndpointResponseTypeDef",
    "DeleteHarnessRequestTypeDef",
    "DeleteHarnessResponseTypeDef",
    "DeleteMemoryInputTypeDef",
    "DeleteMemoryOutputTypeDef",
    "DeleteMemoryStrategyInputTypeDef",
    "DeleteOauth2CredentialProviderRequestTypeDef",
    "DeleteOnlineEvaluationConfigRequestTypeDef",
    "DeleteOnlineEvaluationConfigResponseTypeDef",
    "DeletePaymentConnectorRequestTypeDef",
    "DeletePaymentConnectorResponseTypeDef",
    "DeletePaymentCredentialProviderRequestTypeDef",
    "DeletePaymentManagerRequestTypeDef",
    "DeletePaymentManagerResponseTypeDef",
    "DeletePolicyEngineRequestTypeDef",
    "DeletePolicyEngineResponseTypeDef",
    "DeletePolicyRequestTypeDef",
    "DeletePolicyResponseTypeDef",
    "DeleteRegistryRecordRequestTypeDef",
    "DeleteRegistryRequestTypeDef",
    "DeleteRegistryResponseTypeDef",
    "DeleteResourcePolicyRequestTypeDef",
    "DeleteWorkloadIdentityRequestTypeDef",
    "DerivedEvaluatorConfigOutputTypeDef",
    "DerivedEvaluatorConfigTypeDef",
    "DescriptorsTypeDef",
    "DimensionRatingScaleOutputTypeDef",
    "DimensionRatingScaleTypeDef",
    "DomainOverrideOutputTypeDef",
    "DomainOverrideTypeDef",
    "DomainOverrideUnionTypeDef",
    "EbsVolumeConfigurationTypeDef",
    "Ec2ConfigurationOutputTypeDef",
    "Ec2ConfigurationTypeDef",
    "EfsAccessPointConfigurationTypeDef",
    "EfsConfigurationTypeDef",
    "EphemeralBlockDeviceMappingTypeDef",
    "EphemeralEBSVolumeConfigurationTypeDef",
    "EpisodicConsolidationOverrideTypeDef",
    "EpisodicExtractionOverrideTypeDef",
    "EpisodicMemoryStrategyInputTypeDef",
    "EpisodicOverrideConfigurationInputTypeDef",
    "EpisodicOverrideConsolidationConfigurationInputTypeDef",
    "EpisodicOverrideExtractionConfigurationInputTypeDef",
    "EpisodicOverrideReflectionConfigurationInputTypeDef",
    "EpisodicReflectionConfigurationInputTypeDef",
    "EpisodicReflectionConfigurationTypeDef",
    "EpisodicReflectionOverrideTypeDef",
    "EvaluationDimensionOutputTypeDef",
    "EvaluationDimensionTypeDef",
    "EvaluatorConfigOutputTypeDef",
    "EvaluatorConfigTypeDef",
    "EvaluatorConfigUnionTypeDef",
    "EvaluatorModelConfigOutputTypeDef",
    "EvaluatorModelConfigTypeDef",
    "EvaluatorReferenceTypeDef",
    "EvaluatorSummaryTypeDef",
    "ExampleCountByFieldConditionTypeDef",
    "ExampleCountByFieldTypeDef",
    "ExampleFieldConditionTypeDef",
    "ExtractionConfigOutputTypeDef",
    "ExtractionConfigTypeDef",
    "ExtractionConfigUnionTypeDef",
    "ExtractionConfigurationTypeDef",
    "FallbackOutputTypeDef",
    "FallbackTargetOutputTypeDef",
    "FallbackTargetTypeDef",
    "FallbackTargetUnionTypeDef",
    "FallbackTriggersOutputTypeDef",
    "FallbackTriggersTypeDef",
    "FallbackTriggersUnionTypeDef",
    "FallbackTypeDef",
    "FallbackUnionTypeDef",
    "FilesystemConfigurationTypeDef",
    "FilterTypeDef",
    "FilterValueTypeDef",
    "FindingTypeDef",
    "FromUrlSynchronizationConfigurationOutputTypeDef",
    "FromUrlSynchronizationConfigurationTypeDef",
    "FromUrlSynchronizationConfigurationUnionTypeDef",
    "GatewayInterceptorConfigurationOutputTypeDef",
    "GatewayInterceptorConfigurationTypeDef",
    "GatewayInterceptorConfigurationUnionTypeDef",
    "GatewayPolicyEngineConfigurationTypeDef",
    "GatewayProtocolConfigurationOutputTypeDef",
    "GatewayProtocolConfigurationTypeDef",
    "GatewayProtocolConfigurationUnionTypeDef",
    "GatewayRateLimitDetailTypeDef",
    "GatewayRuleDetailTypeDef",
    "GatewaySummaryTypeDef",
    "GatewayTargetTypeDef",
    "GetAgentInsightStoreRequestTypeDef",
    "GetAgentInsightStoreResponseTypeDef",
    "GetAgentRuntimeEndpointRequestTypeDef",
    "GetAgentRuntimeEndpointResponseTypeDef",
    "GetAgentRuntimeRequestTypeDef",
    "GetAgentRuntimeResponseTypeDef",
    "GetApiKeyCredentialProviderRequestTypeDef",
    "GetApiKeyCredentialProviderResponseTypeDef",
    "GetBrowserProfileRequestTypeDef",
    "GetBrowserProfileResponseTypeDef",
    "GetBrowserRequestTypeDef",
    "GetBrowserResponseTypeDef",
    "GetCapacityProviderInputTypeDef",
    "GetCapacityProviderOutputTypeDef",
    "GetCodeInterpreterRequestTypeDef",
    "GetCodeInterpreterResponseTypeDef",
    "GetConfigurationBundleRequestTypeDef",
    "GetConfigurationBundleResponseTypeDef",
    "GetConfigurationBundleVersionRequestTypeDef",
    "GetConfigurationBundleVersionResponseTypeDef",
    "GetConsentPortalRequestTypeDef",
    "GetConsentPortalResponseTypeDef",
    "GetDatasetRequestTypeDef",
    "GetDatasetResponseTypeDef",
    "GetEvaluatorRequestTypeDef",
    "GetEvaluatorResponseTypeDef",
    "GetGatewayRateLimitRequestTypeDef",
    "GetGatewayRateLimitResponseTypeDef",
    "GetGatewayRequestTypeDef",
    "GetGatewayResponseTypeDef",
    "GetGatewayRuleRequestTypeDef",
    "GetGatewayRuleResponseTypeDef",
    "GetGatewayTargetRequestTypeDef",
    "GetGatewayTargetResponseTypeDef",
    "GetHarnessEndpointRequestTypeDef",
    "GetHarnessEndpointResponseTypeDef",
    "GetHarnessRequestTypeDef",
    "GetHarnessResponseTypeDef",
    "GetMemoryInputTypeDef",
    "GetMemoryInputWaitTypeDef",
    "GetMemoryOutputTypeDef",
    "GetOauth2CredentialProviderRequestTypeDef",
    "GetOauth2CredentialProviderResponseTypeDef",
    "GetOnlineEvaluationConfigRequestTypeDef",
    "GetOnlineEvaluationConfigResponseTypeDef",
    "GetPaymentConnectorRequestTypeDef",
    "GetPaymentConnectorResponseTypeDef",
    "GetPaymentCredentialProviderRequestTypeDef",
    "GetPaymentCredentialProviderResponseTypeDef",
    "GetPaymentManagerRequestTypeDef",
    "GetPaymentManagerResponseTypeDef",
    "GetPolicyEngineRequestTypeDef",
    "GetPolicyEngineRequestWaitExtraTypeDef",
    "GetPolicyEngineRequestWaitTypeDef",
    "GetPolicyEngineResponseTypeDef",
    "GetPolicyEngineSummaryRequestTypeDef",
    "GetPolicyEngineSummaryResponseTypeDef",
    "GetPolicyGenerationRequestTypeDef",
    "GetPolicyGenerationRequestWaitTypeDef",
    "GetPolicyGenerationResponseTypeDef",
    "GetPolicyGenerationSummaryRequestTypeDef",
    "GetPolicyGenerationSummaryResponseTypeDef",
    "GetPolicyRequestTypeDef",
    "GetPolicyRequestWaitExtraTypeDef",
    "GetPolicyRequestWaitTypeDef",
    "GetPolicyResponseTypeDef",
    "GetPolicySummaryRequestTypeDef",
    "GetPolicySummaryResponseTypeDef",
    "GetRegistryRecordRequestTypeDef",
    "GetRegistryRecordResponseTypeDef",
    "GetRegistryRequestTypeDef",
    "GetRegistryResponseTypeDef",
    "GetResourcePolicyRequestTypeDef",
    "GetResourcePolicyResponseTypeDef",
    "GetTokenVaultRequestTypeDef",
    "GetTokenVaultResponseTypeDef",
    "GetWorkloadIdentityRequestTypeDef",
    "GetWorkloadIdentityResponseTypeDef",
    "GithubOauth2ProviderConfigInputTypeDef",
    "GithubOauth2ProviderConfigOutputTypeDef",
    "GoogleOauth2ProviderConfigInputTypeDef",
    "GoogleOauth2ProviderConfigOutputTypeDef",
    "HarnessAfterInvocationHookTypeDef",
    "HarnessAfterToolCallHookTypeDef",
    "HarnessAgentCoreBrowserConfigTypeDef",
    "HarnessAgentCoreCodeInterpreterConfigTypeDef",
    "HarnessAgentCoreGatewayConfigOutputTypeDef",
    "HarnessAgentCoreGatewayConfigTypeDef",
    "HarnessAgentCoreGatewayConfigUnionTypeDef",
    "HarnessAgentCoreMemoryConfigurationOutputTypeDef",
    "HarnessAgentCoreMemoryConfigurationTypeDef",
    "HarnessAgentCoreMemoryConfigurationUnionTypeDef",
    "HarnessAgentCoreMemoryRetrievalConfigTypeDef",
    "HarnessAgentCoreRuntimeEnvironmentRequestTypeDef",
    "HarnessAgentCoreRuntimeEnvironmentTypeDef",
    "HarnessBedrockModelConfigOutputTypeDef",
    "HarnessBedrockModelConfigTypeDef",
    "HarnessBeforeInvocationHookTypeDef",
    "HarnessBeforeToolCallHookTypeDef",
    "HarnessEndpointTypeDef",
    "HarnessEnvironmentArtifactTypeDef",
    "HarnessEnvironmentProviderRequestTypeDef",
    "HarnessEnvironmentProviderTypeDef",
    "HarnessGatewayOutboundAuthOutputTypeDef",
    "HarnessGatewayOutboundAuthTypeDef",
    "HarnessGatewayOutboundAuthUnionTypeDef",
    "HarnessGeminiModelConfigOutputTypeDef",
    "HarnessGeminiModelConfigTypeDef",
    "HarnessHookEventBridgeTargetTypeDef",
    "HarnessHookLambdaTargetTypeDef",
    "HarnessHookSnsTargetTypeDef",
    "HarnessHookTargetTypeDef",
    "HarnessHookTypeDef",
    "HarnessInlineFunctionConfigOutputTypeDef",
    "HarnessInlineFunctionConfigTypeDef",
    "HarnessInlineFunctionConfigUnionTypeDef",
    "HarnessLiteLlmModelConfigOutputTypeDef",
    "HarnessLiteLlmModelConfigTypeDef",
    "HarnessManagedMemoryConfigurationOutputTypeDef",
    "HarnessManagedMemoryConfigurationTypeDef",
    "HarnessManagedMemoryConfigurationUnionTypeDef",
    "HarnessMemoryConfigurationOutputTypeDef",
    "HarnessMemoryConfigurationTypeDef",
    "HarnessMemoryConfigurationUnionTypeDef",
    "HarnessModelConfigurationOutputTypeDef",
    "HarnessModelConfigurationTypeDef",
    "HarnessModelConfigurationUnionTypeDef",
    "HarnessOpenAiModelConfigOutputTypeDef",
    "HarnessOpenAiModelConfigTypeDef",
    "HarnessRemoteMcpConfigOutputTypeDef",
    "HarnessRemoteMcpConfigTypeDef",
    "HarnessRemoteMcpConfigUnionTypeDef",
    "HarnessRemoteMcpOutboundAuthOutputTypeDef",
    "HarnessRemoteMcpOutboundAuthTypeDef",
    "HarnessRemoteMcpOutboundAuthUnionTypeDef",
    "HarnessSkillAwsSkillsSourceOutputTypeDef",
    "HarnessSkillAwsSkillsSourceTypeDef",
    "HarnessSkillAwsSkillsSourceUnionTypeDef",
    "HarnessSkillGitAuthTypeDef",
    "HarnessSkillGitSourceTypeDef",
    "HarnessSkillOutputTypeDef",
    "HarnessSkillS3SourceTypeDef",
    "HarnessSkillTypeDef",
    "HarnessSkillUnionTypeDef",
    "HarnessSlidingWindowConfigurationTypeDef",
    "HarnessSummarizationConfigurationTypeDef",
    "HarnessSummaryTypeDef",
    "HarnessSystemContentBlockTypeDef",
    "HarnessToolConfigurationOutputTypeDef",
    "HarnessToolConfigurationTypeDef",
    "HarnessToolConfigurationUnionTypeDef",
    "HarnessToolOutputTypeDef",
    "HarnessToolTypeDef",
    "HarnessToolUnionTypeDef",
    "HarnessTruncationConfigurationTypeDef",
    "HarnessTruncationStrategyConfigurationTypeDef",
    "HarnessTypeDef",
    "HarnessVersionSummaryTypeDef",
    "HostingEnvironmentTypeDef",
    "HttpApiSchemaConfigurationTypeDef",
    "HttpConnectorSourceTypeDef",
    "HttpConnectorTargetConfigurationOutputTypeDef",
    "HttpConnectorTargetConfigurationTypeDef",
    "HttpPostLifecycleHookActionTypeDef",
    "HttpTargetConfigurationOutputTypeDef",
    "HttpTargetConfigurationTypeDef",
    "IamCredentialProviderTypeDef",
    "IamPrincipalTypeDef",
    "IncludedOauth2ProviderConfigInputTypeDef",
    "IncludedOauth2ProviderConfigOutputTypeDef",
    "IndexedKeyTypeDef",
    "InferenceConfigurationOutputTypeDef",
    "InferenceConfigurationTypeDef",
    "InferenceConnectorSourceTypeDef",
    "InferenceConnectorTargetConfigurationTypeDef",
    "InferenceOperationConfigurationOutputTypeDef",
    "InferenceOperationConfigurationTypeDef",
    "InferenceProviderTargetConfigurationOutputTypeDef",
    "InferenceProviderTargetConfigurationTypeDef",
    "InferenceTargetConfigurationOutputTypeDef",
    "InferenceTargetConfigurationTypeDef",
    "InlineExamplesSourceTypeDef",
    "InsightTypeDef",
    "InstanceLifecycleConfigurationTypeDef",
    "InstanceRequirementsOutputTypeDef",
    "InstanceRequirementsTypeDef",
    "InterceptorConfigurationTypeDef",
    "InterceptorInputConfigurationOutputTypeDef",
    "InterceptorInputConfigurationTypeDef",
    "InterceptorInputConfigurationUnionTypeDef",
    "InterceptorPayloadExclusionSelectorTypeDef",
    "InterceptorPayloadFilterOutputTypeDef",
    "InterceptorPayloadFilterTypeDef",
    "InterceptorPayloadFilterUnionTypeDef",
    "InvocationConfigurationInputTypeDef",
    "InvocationConfigurationTypeDef",
    "KinesisResourceOutputTypeDef",
    "KinesisResourceTypeDef",
    "KmsConfigurationTypeDef",
    "KmsKeySourceTypeTypeDef",
    "LambdaEvaluatorConfigTypeDef",
    "LambdaInterceptorConfigurationTypeDef",
    "LambdaTransformConfigurationTypeDef",
    "LaunchParametersOutputTypeDef",
    "LaunchParametersTypeDef",
    "LaunchTemplateSourceOutputTypeDef",
    "LaunchTemplateSourceTypeDef",
    "LicenseSpecificationTypeDef",
    "LifecycleConfigurationTypeDef",
    "LifecycleHookActionTypeDef",
    "LifecycleHookTypeDef",
    "LimitEntryOutputTypeDef",
    "LimitEntryTypeDef",
    "LimitEntryUnionTypeDef",
    "LinkedinOauth2ProviderConfigInputTypeDef",
    "LinkedinOauth2ProviderConfigOutputTypeDef",
    "LinuxOperatingSystemConfigurationTypeDef",
    "ListAgentInsightStoresRequestPaginateTypeDef",
    "ListAgentInsightStoresRequestTypeDef",
    "ListAgentInsightStoresResponseTypeDef",
    "ListAgentRuntimeEndpointsRequestPaginateTypeDef",
    "ListAgentRuntimeEndpointsRequestTypeDef",
    "ListAgentRuntimeEndpointsResponseTypeDef",
    "ListAgentRuntimeVersionsByCapacityProviderInputPaginateTypeDef",
    "ListAgentRuntimeVersionsByCapacityProviderInputTypeDef",
    "ListAgentRuntimeVersionsByCapacityProviderOutputTypeDef",
    "ListAgentRuntimeVersionsRequestPaginateTypeDef",
    "ListAgentRuntimeVersionsRequestTypeDef",
    "ListAgentRuntimeVersionsResponseTypeDef",
    "ListAgentRuntimesRequestPaginateTypeDef",
    "ListAgentRuntimesRequestTypeDef",
    "ListAgentRuntimesResponseTypeDef",
    "ListApiKeyCredentialProvidersRequestPaginateTypeDef",
    "ListApiKeyCredentialProvidersRequestTypeDef",
    "ListApiKeyCredentialProvidersResponseTypeDef",
    "ListBrowserProfilesRequestPaginateTypeDef",
    "ListBrowserProfilesRequestTypeDef",
    "ListBrowserProfilesResponseTypeDef",
    "ListBrowsersRequestPaginateTypeDef",
    "ListBrowsersRequestTypeDef",
    "ListBrowsersResponseTypeDef",
    "ListCapacityProvidersInputPaginateTypeDef",
    "ListCapacityProvidersInputTypeDef",
    "ListCapacityProvidersOutputTypeDef",
    "ListCodeInterpretersRequestPaginateTypeDef",
    "ListCodeInterpretersRequestTypeDef",
    "ListCodeInterpretersResponseTypeDef",
    "ListConfigurationBundleVersionsRequestPaginateTypeDef",
    "ListConfigurationBundleVersionsRequestTypeDef",
    "ListConfigurationBundleVersionsResponseTypeDef",
    "ListConfigurationBundlesRequestPaginateTypeDef",
    "ListConfigurationBundlesRequestTypeDef",
    "ListConfigurationBundlesResponseTypeDef",
    "ListConsentPortalsRequestPaginateTypeDef",
    "ListConsentPortalsRequestTypeDef",
    "ListConsentPortalsResponseTypeDef",
    "ListDatasetExamplesFilterTypeDef",
    "ListDatasetExamplesRequestPaginateTypeDef",
    "ListDatasetExamplesRequestTypeDef",
    "ListDatasetExamplesResponseTypeDef",
    "ListDatasetVersionsFilterTypeDef",
    "ListDatasetVersionsRequestPaginateTypeDef",
    "ListDatasetVersionsRequestTypeDef",
    "ListDatasetVersionsResponseTypeDef",
    "ListDatasetsFilterTypeDef",
    "ListDatasetsRequestPaginateTypeDef",
    "ListDatasetsRequestTypeDef",
    "ListDatasetsResponseTypeDef",
    "ListEvaluatorsRequestPaginateTypeDef",
    "ListEvaluatorsRequestTypeDef",
    "ListEvaluatorsResponseTypeDef",
    "ListGatewayRateLimitsRequestPaginateTypeDef",
    "ListGatewayRateLimitsRequestTypeDef",
    "ListGatewayRateLimitsResponseTypeDef",
    "ListGatewayRulesRequestPaginateTypeDef",
    "ListGatewayRulesRequestTypeDef",
    "ListGatewayRulesResponseTypeDef",
    "ListGatewayTargetsRequestPaginateTypeDef",
    "ListGatewayTargetsRequestTypeDef",
    "ListGatewayTargetsResponseTypeDef",
    "ListGatewaysRequestPaginateTypeDef",
    "ListGatewaysRequestTypeDef",
    "ListGatewaysResponseTypeDef",
    "ListHarnessEndpointsRequestPaginateTypeDef",
    "ListHarnessEndpointsRequestTypeDef",
    "ListHarnessEndpointsResponseTypeDef",
    "ListHarnessVersionsRequestPaginateTypeDef",
    "ListHarnessVersionsRequestTypeDef",
    "ListHarnessVersionsResponseTypeDef",
    "ListHarnessesRequestPaginateTypeDef",
    "ListHarnessesRequestTypeDef",
    "ListHarnessesResponseTypeDef",
    "ListMemoriesInputPaginateTypeDef",
    "ListMemoriesInputTypeDef",
    "ListMemoriesOutputTypeDef",
    "ListOauth2CredentialProvidersRequestPaginateTypeDef",
    "ListOauth2CredentialProvidersRequestTypeDef",
    "ListOauth2CredentialProvidersResponseTypeDef",
    "ListOnlineEvaluationConfigsRequestPaginateTypeDef",
    "ListOnlineEvaluationConfigsRequestTypeDef",
    "ListOnlineEvaluationConfigsResponseTypeDef",
    "ListPaymentConnectorsRequestPaginateTypeDef",
    "ListPaymentConnectorsRequestTypeDef",
    "ListPaymentConnectorsResponseTypeDef",
    "ListPaymentCredentialProvidersRequestPaginateTypeDef",
    "ListPaymentCredentialProvidersRequestTypeDef",
    "ListPaymentCredentialProvidersResponseTypeDef",
    "ListPaymentManagersRequestPaginateTypeDef",
    "ListPaymentManagersRequestTypeDef",
    "ListPaymentManagersResponseTypeDef",
    "ListPoliciesRequestPaginateTypeDef",
    "ListPoliciesRequestTypeDef",
    "ListPoliciesResponseTypeDef",
    "ListPolicyEngineSummariesRequestPaginateTypeDef",
    "ListPolicyEngineSummariesRequestTypeDef",
    "ListPolicyEngineSummariesResponseTypeDef",
    "ListPolicyEnginesRequestPaginateTypeDef",
    "ListPolicyEnginesRequestTypeDef",
    "ListPolicyEnginesResponsePaginatorTypeDef",
    "ListPolicyEnginesResponseTypeDef",
    "ListPolicyGenerationAssetsRequestPaginateTypeDef",
    "ListPolicyGenerationAssetsRequestTypeDef",
    "ListPolicyGenerationAssetsResponseTypeDef",
    "ListPolicyGenerationSummariesRequestPaginateTypeDef",
    "ListPolicyGenerationSummariesRequestTypeDef",
    "ListPolicyGenerationSummariesResponseTypeDef",
    "ListPolicyGenerationsRequestPaginateTypeDef",
    "ListPolicyGenerationsRequestTypeDef",
    "ListPolicyGenerationsResponseTypeDef",
    "ListPolicySummariesRequestPaginateTypeDef",
    "ListPolicySummariesRequestTypeDef",
    "ListPolicySummariesResponseTypeDef",
    "ListRegistriesRequestPaginateTypeDef",
    "ListRegistriesRequestTypeDef",
    "ListRegistriesResponseTypeDef",
    "ListRegistryRecordsRequestPaginateTypeDef",
    "ListRegistryRecordsRequestTypeDef",
    "ListRegistryRecordsResponseTypeDef",
    "ListTagsForResourceRequestTypeDef",
    "ListTagsForResourceResponseTypeDef",
    "ListWorkloadIdentitiesRequestPaginateTypeDef",
    "ListWorkloadIdentitiesRequestTypeDef",
    "ListWorkloadIdentitiesResponseTypeDef",
    "LlmAsAJudgeEvaluatorConfigOutputTypeDef",
    "LlmAsAJudgeEvaluatorConfigTypeDef",
    "LlmExtractionConfigOutputTypeDef",
    "LlmExtractionConfigTypeDef",
    "LlmExtractionConfigUnionTypeDef",
    "MCPGatewayConfigurationOutputTypeDef",
    "MCPGatewayConfigurationTypeDef",
    "ManagedResourceDetailsTypeDef",
    "ManagedVpcResourceOutputTypeDef",
    "ManagedVpcResourceTypeDef",
    "ManagedVpcResourceUnionTypeDef",
    "MatchModelEntryTypeDef",
    "MatchModelsOutputTypeDef",
    "MatchModelsTypeDef",
    "MatchModelsUnionTypeDef",
    "MatchPathsOutputTypeDef",
    "MatchPathsTypeDef",
    "MatchPathsUnionTypeDef",
    "MatchPrincipalEntryTypeDef",
    "MatchPrincipalsOutputTypeDef",
    "MatchPrincipalsTypeDef",
    "MatchPrincipalsUnionTypeDef",
    "McpDescriptorTypeDef",
    "McpLambdaTargetConfigurationOutputTypeDef",
    "McpLambdaTargetConfigurationTypeDef",
    "McpServerTargetConfigurationTypeDef",
    "McpTargetConfigurationOutputTypeDef",
    "McpTargetConfigurationTypeDef",
    "McpToolSchemaConfigurationTypeDef",
    "MemoryRecordSchemaOutputTypeDef",
    "MemoryRecordSchemaTypeDef",
    "MemoryRecordSchemaUnionTypeDef",
    "MemoryStrategyInputTypeDef",
    "MemoryStrategyTypeDef",
    "MemorySummaryTypeDef",
    "MemoryTypeDef",
    "MessageBasedTriggerInputTypeDef",
    "MessageBasedTriggerTypeDef",
    "MetadataConfigurationOutputTypeDef",
    "MetadataConfigurationTypeDef",
    "MetadataConfigurationUnionTypeDef",
    "MetadataSchemaEntryOutputTypeDef",
    "MetadataSchemaEntryTypeDef",
    "MetadataSchemaEntryUnionTypeDef",
    "MicrosoftOauth2ProviderConfigInputTypeDef",
    "MicrosoftOauth2ProviderConfigOutputTypeDef",
    "ModelEntryTypeDef",
    "ModelMappingTypeDef",
    "ModifyConsolidationConfigurationTypeDef",
    "ModifyExtractionConfigurationTypeDef",
    "ModifyInvocationConfigurationInputTypeDef",
    "ModifyMemoryStrategiesTypeDef",
    "ModifyMemoryStrategyInputTypeDef",
    "ModifyReflectionConfigurationTypeDef",
    "ModifySelfManagedConfigurationTypeDef",
    "ModifyStrategyConfigurationTypeDef",
    "NamespaceKeyEntryOutputTypeDef",
    "NamespaceKeyEntryTypeDef",
    "NamespaceKeyEntryUnionTypeDef",
    "NamespaceKeyValidationOutputTypeDef",
    "NamespaceKeyValidationTypeDef",
    "NamespaceKeyValidationUnionTypeDef",
    "NetworkConfigurationOutputTypeDef",
    "NetworkConfigurationTypeDef",
    "NetworkConfigurationUnionTypeDef",
    "NumberValidationTypeDef",
    "NumericalScaleDefinitionTypeDef",
    "OAuth2AuthorizationDataTypeDef",
    "OAuthCredentialProviderOutputTypeDef",
    "OAuthCredentialProviderTypeDef",
    "OAuthCredentialProviderUnionTypeDef",
    "Oauth2AuthorizationServerMetadataOutputTypeDef",
    "Oauth2AuthorizationServerMetadataTypeDef",
    "Oauth2AuthorizationServerMetadataUnionTypeDef",
    "Oauth2CredentialProviderItemTypeDef",
    "Oauth2DiscoveryOutputTypeDef",
    "Oauth2DiscoveryTypeDef",
    "Oauth2DiscoveryUnionTypeDef",
    "Oauth2ProviderConfigInputTypeDef",
    "Oauth2ProviderConfigOutputTypeDef",
    "OnBehalfOfAuthenticationConfigTypeDef",
    "OnBehalfOfTokenExchangeConfigTypeOutputTypeDef",
    "OnBehalfOfTokenExchangeConfigTypeTypeDef",
    "OnBehalfOfTokenExchangeConfigTypeUnionTypeDef",
    "OnlineEvaluationConfigSummaryTypeDef",
    "OpenResponsesEvaluatorModelConfigTypeDef",
    "OperatingSystemConfigurationTypeDef",
    "OutputConfigTypeDef",
    "PaginatorConfigTypeDef",
    "PassthroughTargetConfigurationOutputTypeDef",
    "PassthroughTargetConfigurationTypeDef",
    "PayPalConfigurationInputTypeDef",
    "PayPalConfigurationOutputTypeDef",
    "PaymentConnectorSummaryTypeDef",
    "PaymentCredentialProviderConfigurationTypeDef",
    "PaymentCredentialProviderItemTypeDef",
    "PaymentManagerSummaryTypeDef",
    "PaymentProviderConfigurationInputTypeDef",
    "PaymentProviderConfigurationOutputTypeDef",
    "PermissionsConfigurationTypeDef",
    "PolicyDefinitionTypeDef",
    "PolicyEnginePaginatorTypeDef",
    "PolicyEngineSummaryTypeDef",
    "PolicyEngineTypeDef",
    "PolicyGenerationAssetTypeDef",
    "PolicyGenerationDetailsTypeDef",
    "PolicyGenerationSummaryTypeDef",
    "PolicyGenerationTypeDef",
    "PolicyInformationProviderApiKeyCredentialProviderTypeDef",
    "PolicyInformationProviderCapabilityPaginatorTypeDef",
    "PolicyInformationProviderCapabilityTypeDef",
    "PolicyInformationProviderConfigurationPaginatorTypeDef",
    "PolicyInformationProviderConfigurationTypeDef",
    "PolicyInformationProviderCredentialProviderOutputTypeDef",
    "PolicyInformationProviderCredentialProviderTypeDef",
    "PolicyInformationProviderCredentialProviderUnionTypeDef",
    "PolicyInformationProviderMethodPaginatorTypeDef",
    "PolicyInformationProviderMethodTypeDef",
    "PolicyInformationProviderParameterTypePaginatorTypeDef",
    "PolicyInformationProviderParameterTypeTypeDef",
    "PolicyStatementTypeDef",
    "PolicySummaryTypeDef",
    "PolicyTypeDef",
    "PortRangeTypeDef",
    "PrivateEndpointOutputTypeDef",
    "PrivateEndpointOverrideOutputTypeDef",
    "PrivateEndpointOverrideTypeDef",
    "PrivateEndpointOverrideUnionTypeDef",
    "PrivateEndpointTypeDef",
    "PrivateEndpointUnionTypeDef",
    "PrivateKeyJwtConfigOutputTypeDef",
    "PrivateKeyJwtConfigTypeDef",
    "PrivateKeyJwtConfigUnionTypeDef",
    "PrivateKeySourceTypeDef",
    "PromptCachingConfigurationTypeDef",
    "ProtocolConfigurationTypeDef",
    "ProviderPrefixTypeDef",
    "PutResourcePolicyRequestTypeDef",
    "PutResourcePolicyResponseTypeDef",
    "RateConfigTypeDef",
    "RatingScaleOutputTypeDef",
    "RatingScaleTypeDef",
    "ReasoningConfigurationTypeDef",
    "RecordExpirySpecificationTypeDef",
    "RecordingConfigTypeDef",
    "ReflectionConfigurationTypeDef",
    "RegistryRecordCredentialProviderConfigurationOutputTypeDef",
    "RegistryRecordCredentialProviderConfigurationTypeDef",
    "RegistryRecordCredentialProviderConfigurationUnionTypeDef",
    "RegistryRecordCredentialProviderUnionOutputTypeDef",
    "RegistryRecordCredentialProviderUnionTypeDef",
    "RegistryRecordCredentialProviderUnionUnionTypeDef",
    "RegistryRecordIamCredentialProviderTypeDef",
    "RegistryRecordOAuthCredentialProviderOutputTypeDef",
    "RegistryRecordOAuthCredentialProviderTypeDef",
    "RegistryRecordOAuthCredentialProviderUnionTypeDef",
    "RegistryRecordSummaryTypeDef",
    "RegistrySummaryTypeDef",
    "RequestHeaderConfigurationOutputTypeDef",
    "RequestHeaderConfigurationTypeDef",
    "RequestHeaderConfigurationUnionTypeDef",
    "ResetTokenVaultKeyMaterialRequestTypeDef",
    "ResetTokenVaultKeyMaterialResponseTypeDef",
    "ResourceConfigurationTypeDef",
    "ResourceLocationTypeDef",
    "ResourceTypeDef",
    "ResponseMetadataTypeDef",
    "ResponseStreamingConfigurationTypeDef",
    "RootVolumeConfigurationTypeDef",
    "RotatePaymentConnectorCredentialsRequestTypeDef",
    "RotatePaymentConnectorCredentialsResponseTypeDef",
    "RouteToTargetActionOutputTypeDef",
    "RouteToTargetActionTypeDef",
    "RouteToTargetActionUnionTypeDef",
    "RuleOutputTypeDef",
    "RuleTypeDef",
    "RuleUnionTypeDef",
    "RuntimeHooksConfigurationTypeDef",
    "RuntimeMetadataConfigurationTypeDef",
    "RuntimeTargetConfigurationTypeDef",
    "S3BucketMountConfigurationTypeDef",
    "S3CertificateConfigurationTypeDef",
    "S3ConfigurationTypeDef",
    "S3FilesAccessPointConfigurationTypeDef",
    "S3FilesConfigurationTypeDef",
    "S3LocationTypeDef",
    "S3SourceTypeDef",
    "SalesforceOauth2ProviderConfigInputTypeDef",
    "SalesforceOauth2ProviderConfigOutputTypeDef",
    "SamplingConfigTypeDef",
    "SchemaDefinitionOutputTypeDef",
    "SchemaDefinitionTypeDef",
    "SecretReferenceTypeDef",
    "SecretTypeDef",
    "SecretsManagerCertificateConfigurationTypeDef",
    "SecretsManagerLocationTypeDef",
    "SelfManagedConfigurationInputTypeDef",
    "SelfManagedConfigurationTypeDef",
    "SelfManagedLatticeResourceTypeDef",
    "SemanticConsolidationOverrideTypeDef",
    "SemanticExtractionOverrideTypeDef",
    "SemanticMemoryStrategyInputTypeDef",
    "SemanticOverrideConfigurationInputTypeDef",
    "SemanticOverrideConsolidationConfigurationInputTypeDef",
    "SemanticOverrideExtractionConfigurationInputTypeDef",
    "ServerDefinitionTypeDef",
    "SessionConfigTypeDef",
    "SessionConfigurationTypeDef",
    "SessionStorageConfigurationTypeDef",
    "SetTokenVaultCMKRequestTypeDef",
    "SetTokenVaultCMKResponseTypeDef",
    "SkillDefinitionTypeDef",
    "SkillMdDefinitionTypeDef",
    "SlackOauth2ProviderConfigInputTypeDef",
    "SlackOauth2ProviderConfigOutputTypeDef",
    "StartPolicyGenerationRequestTypeDef",
    "StartPolicyGenerationResponseTypeDef",
    "StaticOverrideTypeDef",
    "StaticRouteOutputTypeDef",
    "StaticRouteTypeDef",
    "StaticRouteUnionTypeDef",
    "StickinessConfigurationOutputTypeDef",
    "StickinessConfigurationTypeDef",
    "StrategyConfigurationTypeDef",
    "StreamDeliveryResourceOutputTypeDef",
    "StreamDeliveryResourceTypeDef",
    "StreamDeliveryResourcesOutputTypeDef",
    "StreamDeliveryResourcesTypeDef",
    "StreamDeliveryResourcesUnionTypeDef",
    "StreamingConfigurationTypeDef",
    "StringListValidationOutputTypeDef",
    "StringListValidationTypeDef",
    "StringListValidationUnionTypeDef",
    "StringValidationOutputTypeDef",
    "StringValidationTypeDef",
    "StringValidationUnionTypeDef",
    "StripeConfigurationInputTypeDef",
    "StripeConfigurationOutputTypeDef",
    "StripePrivyConfigurationInputTypeDef",
    "StripePrivyConfigurationOutputTypeDef",
    "SubmitRegistryRecordForApprovalRequestTypeDef",
    "SubmitRegistryRecordForApprovalResponseTypeDef",
    "SummaryConsolidationOverrideTypeDef",
    "SummaryMemoryStrategyInputTypeDef",
    "SummaryOverrideConfigurationInputTypeDef",
    "SummaryOverrideConsolidationConfigurationInputTypeDef",
    "SvidCredentialProviderOutputTypeDef",
    "SvidCredentialProviderTypeDef",
    "SvidCredentialProviderUnionTypeDef",
    "SynchronizationConfigurationOutputTypeDef",
    "SynchronizationConfigurationTypeDef",
    "SynchronizationConfigurationUnionTypeDef",
    "SynchronizeGatewayTargetsRequestTypeDef",
    "SynchronizeGatewayTargetsResponseTypeDef",
    "SystemManagedBlockTypeDef",
    "TagResourceRequestTypeDef",
    "TargetConfigurationOutputTypeDef",
    "TargetConfigurationTypeDef",
    "TargetConfigurationUnionTypeDef",
    "TargetSummaryTypeDef",
    "TargetTrafficSplitEntryOutputTypeDef",
    "TargetTrafficSplitEntryTypeDef",
    "TargetTrafficSplitEntryUnionTypeDef",
    "TimeBasedTriggerInputTypeDef",
    "TimeBasedTriggerTypeDef",
    "TokenBasedTriggerInputTypeDef",
    "TokenBasedTriggerTypeDef",
    "TokenExchangeGrantTypeConfigTypeOutputTypeDef",
    "TokenExchangeGrantTypeConfigTypeTypeDef",
    "TokenExchangeGrantTypeConfigTypeUnionTypeDef",
    "TokenRefreshConfigTypeTypeDef",
    "ToolDefinitionOutputTypeDef",
    "ToolDefinitionTypeDef",
    "ToolSchemaOutputTypeDef",
    "ToolSchemaTypeDef",
    "ToolsDefinitionTypeDef",
    "ToolsFileSystemConfigurationTypeDef",
    "TrafficSplitEntryOutputTypeDef",
    "TrafficSplitEntryTypeDef",
    "TrafficSplitEntryUnionTypeDef",
    "TriggerConditionInputTypeDef",
    "TriggerConditionTypeDef",
    "UntagResourceRequestTypeDef",
    "UpdateAgentInsightStoreRequestTypeDef",
    "UpdateAgentInsightStoreResponseTypeDef",
    "UpdateAgentRuntimeEndpointRequestTypeDef",
    "UpdateAgentRuntimeEndpointResponseTypeDef",
    "UpdateAgentRuntimeRequestTypeDef",
    "UpdateAgentRuntimeResponseTypeDef",
    "UpdateApiKeyCredentialProviderRequestTypeDef",
    "UpdateApiKeyCredentialProviderResponseTypeDef",
    "UpdateCapacityProviderInputTypeDef",
    "UpdateCapacityProviderOutputTypeDef",
    "UpdateConfigurationBundleRequestTypeDef",
    "UpdateConfigurationBundleResponseTypeDef",
    "UpdateConsentPortalRequestTypeDef",
    "UpdateConsentPortalResponseTypeDef",
    "UpdateDatasetExamplesRequestTypeDef",
    "UpdateDatasetExamplesResponseTypeDef",
    "UpdateDatasetRequestTypeDef",
    "UpdateDatasetResponseTypeDef",
    "UpdateEvaluatorRequestTypeDef",
    "UpdateEvaluatorResponseTypeDef",
    "UpdateGatewayRateLimitRequestTypeDef",
    "UpdateGatewayRateLimitResponseTypeDef",
    "UpdateGatewayRequestTypeDef",
    "UpdateGatewayResponseTypeDef",
    "UpdateGatewayRuleRequestTypeDef",
    "UpdateGatewayRuleResponseTypeDef",
    "UpdateGatewayTargetRequestTypeDef",
    "UpdateGatewayTargetResponseTypeDef",
    "UpdateHarnessEndpointRequestTypeDef",
    "UpdateHarnessEndpointResponseTypeDef",
    "UpdateHarnessRequestTypeDef",
    "UpdateHarnessResponseTypeDef",
    "UpdateMemoryInputTypeDef",
    "UpdateMemoryOutputTypeDef",
    "UpdateOauth2CredentialProviderRequestTypeDef",
    "UpdateOauth2CredentialProviderResponseTypeDef",
    "UpdateOnlineEvaluationConfigRequestTypeDef",
    "UpdateOnlineEvaluationConfigResponseTypeDef",
    "UpdatePaymentConnectorRequestTypeDef",
    "UpdatePaymentConnectorResponseTypeDef",
    "UpdatePaymentCredentialProviderRequestTypeDef",
    "UpdatePaymentCredentialProviderResponseTypeDef",
    "UpdatePaymentManagerRequestTypeDef",
    "UpdatePaymentManagerResponseTypeDef",
    "UpdatePolicyEngineRequestTypeDef",
    "UpdatePolicyEngineResponseTypeDef",
    "UpdatePolicyInformationProviderConfigurationTypeDef",
    "UpdatePolicyRequestTypeDef",
    "UpdatePolicyResponseTypeDef",
    "UpdateRegistryRecordRequestTypeDef",
    "UpdateRegistryRecordResponseTypeDef",
    "UpdateRegistryRecordStatusRequestTypeDef",
    "UpdateRegistryRecordStatusResponseTypeDef",
    "UpdateRegistryRequestTypeDef",
    "UpdateRegistryResponseTypeDef",
    "UpdateWorkloadIdentityRequestTypeDef",
    "UpdateWorkloadIdentityResponseTypeDef",
    "UpdatedA2aDescriptorTypeDef",
    "UpdatedAgentSkillsDescriptorFieldsTypeDef",
    "UpdatedAgentSkillsDescriptorTypeDef",
    "UpdatedApprovalConfigurationTypeDef",
    "UpdatedAuthorizerConfigurationTypeDef",
    "UpdatedCustomDescriptorTypeDef",
    "UpdatedDescriptionTypeDef",
    "UpdatedDescriptorsTypeDef",
    "UpdatedDescriptorsUnionTypeDef",
    "UpdatedHarnessEnvironmentArtifactTypeDef",
    "UpdatedHarnessMemoryConfigurationTypeDef",
    "UpdatedMcpDescriptorFieldsTypeDef",
    "UpdatedMcpDescriptorTypeDef",
    "UpdatedPolicyInformationProviderConfigurationTypeDef",
    "UpdatedPolicyInformationProviderUrlTypeDef",
    "UpdatedServerDefinitionTypeDef",
    "UpdatedSkillDefinitionTypeDef",
    "UpdatedSkillMdDefinitionTypeDef",
    "UpdatedSynchronizationConfigurationTypeDef",
    "UpdatedSynchronizationTypeTypeDef",
    "UpdatedToolsDefinitionTypeDef",
    "UserPreferenceConsolidationOverrideTypeDef",
    "UserPreferenceExtractionOverrideTypeDef",
    "UserPreferenceMemoryStrategyInputTypeDef",
    "UserPreferenceOverrideConfigurationInputTypeDef",
    "UserPreferenceOverrideConsolidationConfigurationInputTypeDef",
    "UserPreferenceOverrideExtractionConfigurationInputTypeDef",
    "ValidationOutputTypeDef",
    "ValidationTypeDef",
    "ValidationUnionTypeDef",
    "VersionCreatedBySourceTypeDef",
    "VersionFilterTypeDef",
    "VersionLineageMetadataTypeDef",
    "VolumeConfigurationTypeDef",
    "VpcConfigOutputTypeDef",
    "VpcConfigTypeDef",
    "VpcConfigUnionTypeDef",
    "VpcConfigurationOutputTypeDef",
    "VpcConfigurationTypeDef",
    "WafConfigurationTypeDef",
    "WaiterConfigTypeDef",
    "WeightedOverrideOutputTypeDef",
    "WeightedOverrideTypeDef",
    "WeightedOverrideUnionTypeDef",
    "WeightedRouteOutputTypeDef",
    "WeightedRouteTypeDef",
    "WeightedRouteUnionTypeDef",
    "WorkloadIdentityDetailsTypeDef",
    "WorkloadIdentityTypeTypeDef",
)


class AgentCardDefinitionTypeDef(TypedDict):
    schemaVersion: NotRequired[str]
    inlineContent: NotRequired[str]


class ResponseMetadataTypeDef(TypedDict):
    RequestId: str
    HTTPStatusCode: int
    HTTPHeaders: dict[str, str]
    RetryAttempts: int
    HostId: NotRequired[str]


class AgentInsightStoreEncryptionConfigurationTypeDef(TypedDict):
    mode: AgentInsightStoreEncryptionModeType
    kmsKeyArn: NotRequired[str]


class ContainerConfigurationTypeDef(TypedDict):
    containerUri: str


AgentRuntimeEndpointTypeDef = TypedDict(
    "AgentRuntimeEndpointTypeDef",
    {
        "name": str,
        "agentRuntimeEndpointArn": str,
        "agentRuntimeArn": str,
        "status": AgentRuntimeEndpointStatusType,
        "id": str,
        "createdAt": datetime,
        "lastUpdatedAt": datetime,
        "liveVersion": NotRequired[str],
        "targetVersion": NotRequired[str],
        "description": NotRequired[str],
    },
)


class AgentRuntimeTypeDef(TypedDict):
    agentRuntimeArn: str
    agentRuntimeId: str
    agentRuntimeVersion: str
    agentRuntimeName: str
    description: str
    lastUpdatedAt: datetime
    status: AgentRuntimeStatusType


class AgentRuntimeVersionSummaryTypeDef(TypedDict):
    agentRuntimeArn: str
    agentRuntimeVersion: str
    status: AgentRuntimeStatusType


class SkillDefinitionTypeDef(TypedDict):
    schemaVersion: NotRequired[str]
    inlineContent: NotRequired[str]


class SkillMdDefinitionTypeDef(TypedDict):
    inlineContent: NotRequired[str]


PortRangeTypeDef = TypedDict(
    "PortRangeTypeDef",
    {
        "from": int,
        "to": int,
    },
)


class HostingEnvironmentTypeDef(TypedDict):
    arn: str


class SecretReferenceTypeDef(TypedDict):
    secretId: str
    jsonKey: str


class SecretTypeDef(TypedDict):
    secretArn: str


class ApiGatewayToolFilterOutputTypeDef(TypedDict):
    filterPath: str
    methods: list[RestApiMethodType]


class ApiGatewayToolOverrideTypeDef(TypedDict):
    name: str
    path: str
    method: RestApiMethodType
    description: NotRequired[str]


class ApiGatewayToolFilterTypeDef(TypedDict):
    filterPath: str
    methods: Sequence[RestApiMethodType]


class ApiKeyCredentialProviderItemTypeDef(TypedDict):
    name: str
    credentialProviderArn: str
    createdTime: datetime
    lastUpdatedTime: datetime


class ApiKeyCredentialProviderTypeDef(TypedDict):
    providerArn: str
    credentialParameterName: NotRequired[str]
    credentialPrefix: NotRequired[str]
    credentialLocation: NotRequired[ApiKeyCredentialLocationType]


class S3ConfigurationTypeDef(TypedDict):
    uri: NotRequired[str]
    bucketOwnerAccountId: NotRequired[str]


class ApprovalConfigurationTypeDef(TypedDict):
    autoApproval: NotRequired[bool]


class OAuth2AuthorizationDataTypeDef(TypedDict):
    authorizationUrl: str
    userId: NotRequired[str]


class ClaimMatchValueTypeOutputTypeDef(TypedDict):
    matchValueString: NotRequired[str]
    matchValueStringList: NotRequired[list[str]]


class AwsBillingConnectorConfigurationTypeDef(TypedDict):
    iamRoleArn: str


class InferenceConfigurationOutputTypeDef(TypedDict):
    maxTokens: NotRequired[int]
    temperature: NotRequired[float]
    topP: NotRequired[float]
    stopSequences: NotRequired[list[str]]


class PromptCachingConfigurationTypeDef(TypedDict):
    mode: PromptCachingModeType


class InferenceConfigurationTypeDef(TypedDict):
    maxTokens: NotRequired[int]
    temperature: NotRequired[float]
    topP: NotRequired[float]
    stopSequences: NotRequired[Sequence[str]]


class VpcConfigOutputTypeDef(TypedDict):
    securityGroups: list[str]
    subnets: list[str]
    requireServiceS3Endpoint: NotRequired[bool]


class VpcConfigTypeDef(TypedDict):
    securityGroups: Sequence[str]
    subnets: Sequence[str]
    requireServiceS3Endpoint: NotRequired[bool]


class BrowserProfileSummaryTypeDef(TypedDict):
    profileId: str
    profileArn: str
    name: str
    status: BrowserProfileStatusType
    createdAt: datetime
    lastUpdatedAt: datetime
    description: NotRequired[str]
    lastSavedAt: NotRequired[datetime]
    lastSavedBrowserSessionId: NotRequired[str]
    lastSavedBrowserId: NotRequired[str]


class BrowserSigningConfigInputTypeDef(TypedDict):
    enabled: bool


class BrowserSigningConfigOutputTypeDef(TypedDict):
    enabled: bool


class BrowserSummaryTypeDef(TypedDict):
    browserId: str
    browserArn: str
    status: BrowserStatusType
    createdAt: datetime
    name: NotRequired[str]
    description: NotRequired[str]
    lastUpdatedAt: NotRequired[datetime]


class CapacityProviderSummaryTypeDef(TypedDict):
    capacityProviderId: str
    capacityProviderArn: str
    name: str
    status: CapacityProviderStatusType
    lastUpdatedAt: datetime


class CapacityProviderVolumeConfigurationTypeDef(TypedDict):
    volumeName: str
    mountPath: str


class CapacityReservationTargetTypeDef(TypedDict):
    capacityReservationId: NotRequired[str]
    capacityReservationResourceGroupArn: NotRequired[str]


class CategoricalScaleDefinitionTypeDef(TypedDict):
    definition: str
    label: str


class CedarPolicyTypeDef(TypedDict):
    statement: str


class S3CertificateConfigurationTypeDef(TypedDict):
    uri: str
    bucketOwnerAccountId: NotRequired[str]


class SecretsManagerCertificateConfigurationTypeDef(TypedDict):
    secretArn: str


class SecretsManagerLocationTypeDef(TypedDict):
    secretArn: str


class CircuitBreakerConfigurationTypeDef(TypedDict):
    mode: NotRequired[CircuitBreakerModeType]


class ClaimMatchValueTypeTypeDef(TypedDict):
    matchValueString: NotRequired[str]
    matchValueStringList: NotRequired[Sequence[str]]


class CloudWatchLogsInputConfigOutputTypeDef(TypedDict):
    serviceNames: list[str]
    logGroupNames: NotRequired[list[str]]
    logGroupNamePrefixes: NotRequired[list[str]]


class CloudWatchLogsInputConfigTypeDef(TypedDict):
    serviceNames: Sequence[str]
    logGroupNames: NotRequired[Sequence[str]]
    logGroupNamePrefixes: NotRequired[Sequence[str]]


class CloudWatchOutputConfigTypeDef(TypedDict):
    logGroupName: NotRequired[str]
    metricsNamespace: NotRequired[str]
    resultDestination: NotRequired[ResultDestinationType]


class ClusteringConfigOutputTypeDef(TypedDict):
    frequencies: list[ClusteringFrequencyType]


class ClusteringConfigTypeDef(TypedDict):
    frequencies: Sequence[ClusteringFrequencyType]


class LambdaEvaluatorConfigTypeDef(TypedDict):
    lambdaArn: str
    lambdaTimeoutInSeconds: NotRequired[int]


class CodeInterpreterSummaryTypeDef(TypedDict):
    codeInterpreterId: str
    codeInterpreterArn: str
    status: CodeInterpreterStatusType
    createdAt: datetime
    name: NotRequired[str]
    description: NotRequired[str]
    lastUpdatedAt: NotRequired[datetime]


class S3LocationTypeDef(TypedDict):
    bucket: str
    prefix: str
    versionId: NotRequired[str]


class CoinbaseCdpRotationTargetsTypeDef(TypedDict):
    secrets: Sequence[CoinbaseCdpSecretType]


class ComponentConfigurationOutputTypeDef(TypedDict):
    configuration: dict[str, Any]


class ComponentConfigurationTypeDef(TypedDict):
    configuration: Mapping[str, Any]


class MatchPathsOutputTypeDef(TypedDict):
    anyOf: list[str]


class StaticOverrideTypeDef(TypedDict):
    bundleArn: str
    bundleVersion: str


class ConfigurationBundleReferenceTypeDef(TypedDict):
    bundleArn: str
    bundleVersion: str


class ConfigurationBundleSummaryTypeDef(TypedDict):
    bundleArn: str
    bundleId: str
    bundleName: str
    description: NotRequired[str]
    createdAt: NotRequired[datetime]


class ConnectorParameterOverrideTypeDef(TypedDict):
    path: str
    description: NotRequired[str]
    visible: NotRequired[bool]


class ConnectorSourceTypeDef(TypedDict):
    connectorId: str
    version: NotRequired[str]


class ConsentPortalIdpConfigOutputTypeDef(TypedDict):
    credentialProviderArn: str
    scopes: list[str]
    audience: NotRequired[str]


class ConsentPortalIdpConfigTypeDef(TypedDict):
    credentialProviderArn: str
    scopes: Sequence[str]
    audience: NotRequired[str]


ConsentPortalSourceTypeDef = TypedDict(
    "ConsentPortalSourceTypeDef",
    {
        "identifier": str,
        "type": Literal["agentcore-gateway"],
    },
)
ContentConfigurationTypeDef = TypedDict(
    "ContentConfigurationTypeDef",
    {
        "type": Literal["MEMORY_RECORDS"],
        "level": NotRequired[ContentLevelType],
    },
)


class ContentTypeDef(TypedDict):
    rawText: NotRequired[str]


class CpuConfigurationTypeDef(TypedDict):
    architecture: AgentRuntimeArchitectureType


class CpuOptionsTypeDef(TypedDict):
    nestedVirtualization: NotRequired[NestedVirtualizationType]


class CreateAgentRuntimeEndpointRequestTypeDef(TypedDict):
    agentRuntimeId: str
    name: str
    agentRuntimeVersion: NotRequired[str]
    description: NotRequired[str]
    clientToken: NotRequired[str]
    tags: NotRequired[Mapping[str, str]]


class LifecycleConfigurationTypeDef(TypedDict):
    idleRuntimeSessionTimeout: NotRequired[int]
    maxLifetime: NotRequired[int]


class ProtocolConfigurationTypeDef(TypedDict):
    serverProtocol: ServerProtocolType
    port: NotRequired[int]
    path: NotRequired[str]


class ResourceConfigurationTypeDef(TypedDict):
    minimumMemoryInMiB: int


class WorkloadIdentityDetailsTypeDef(TypedDict):
    workloadIdentityArn: str


class CreateBrowserProfileRequestTypeDef(TypedDict):
    name: str
    description: NotRequired[str]
    clientToken: NotRequired[str]
    tags: NotRequired[Mapping[str, str]]


class PermissionsConfigurationTypeDef(TypedDict):
    capacityProviderOperatorRoleArn: str


class VersionCreatedBySourceTypeDef(TypedDict):
    name: str
    arn: NotRequired[str]


class CreateDatasetVersionRequestTypeDef(TypedDict):
    datasetId: str
    clientToken: NotRequired[str]


class GatewayPolicyEngineConfigurationTypeDef(TypedDict):
    arn: str
    mode: GatewayPolicyEngineModeType


class DomainOverrideOutputTypeDef(TypedDict):
    defaultDomain: str
    alternateDomains: NotRequired[list[str]]


class WafConfigurationTypeDef(TypedDict):
    failureMode: NotRequired[WafFailureModeType]


class SystemManagedBlockTypeDef(TypedDict):
    managedBy: str


class ManagedResourceDetailsTypeDef(TypedDict):
    domain: NotRequired[str]
    resourceGatewayArn: NotRequired[str]
    resourceAssociationArn: NotRequired[str]


class MetadataConfigurationOutputTypeDef(TypedDict):
    allowedRequestHeaders: NotRequired[list[str]]
    allowedQueryParameters: NotRequired[list[str]]
    allowedResponseHeaders: NotRequired[list[str]]


class CreateHarnessEndpointRequestTypeDef(TypedDict):
    harnessId: str
    endpointName: str
    targetVersion: NotRequired[str]
    description: NotRequired[str]
    clientToken: NotRequired[str]
    tags: NotRequired[Mapping[str, str]]


class HarnessEndpointTypeDef(TypedDict):
    harnessId: str
    harnessName: str
    endpointName: str
    arn: str
    status: HarnessEndpointStatusType
    createdAt: datetime
    updatedAt: datetime
    liveVersion: NotRequired[str]
    targetVersion: NotRequired[str]
    description: NotRequired[str]
    failureReason: NotRequired[str]


class HarnessSystemContentBlockTypeDef(TypedDict):
    text: NotRequired[str]


IndexedKeyTypeDef = TypedDict(
    "IndexedKeyTypeDef",
    {
        "key": str,
        "type": MetadataValueTypeType,
    },
)


class EvaluatorReferenceTypeDef(TypedDict):
    evaluatorId: NotRequired[str]


class InsightTypeDef(TypedDict):
    insightId: str


class CreateWorkloadIdentityRequestTypeDef(TypedDict):
    name: str
    allowedResourceOauth2ReturnUrls: NotRequired[Sequence[str]]
    tags: NotRequired[Mapping[str, str]]


class IamCredentialProviderTypeDef(TypedDict):
    service: str
    region: NotRequired[str]


class OAuthCredentialProviderOutputTypeDef(TypedDict):
    providerArn: str
    scopes: list[str]
    customParameters: NotRequired[dict[str, str]]
    grantType: NotRequired[OAuthGrantTypeType]
    defaultReturnUrl: NotRequired[str]
    enableScopeDiscovery: NotRequired[bool]


class SvidCredentialProviderOutputTypeDef(TypedDict):
    audiences: NotRequired[list[str]]
    signingAlgorithm: NotRequired[SvidSigningAlgorithmType]


class PaymentCredentialProviderConfigurationTypeDef(TypedDict):
    credentialProviderArn: str


class EpisodicOverrideConsolidationConfigurationInputTypeDef(TypedDict):
    appendToPrompt: str
    modelId: str


class SemanticOverrideConsolidationConfigurationInputTypeDef(TypedDict):
    appendToPrompt: str
    modelId: str


class SummaryOverrideConsolidationConfigurationInputTypeDef(TypedDict):
    appendToPrompt: str
    modelId: str


class UserPreferenceOverrideConsolidationConfigurationInputTypeDef(TypedDict):
    appendToPrompt: str
    modelId: str


class EpisodicConsolidationOverrideTypeDef(TypedDict):
    appendToPrompt: str
    modelId: str


class SemanticConsolidationOverrideTypeDef(TypedDict):
    appendToPrompt: str
    modelId: str


class SummaryConsolidationOverrideTypeDef(TypedDict):
    appendToPrompt: str
    modelId: str


class UserPreferenceConsolidationOverrideTypeDef(TypedDict):
    appendToPrompt: str
    modelId: str


class CustomDescriptorTypeDef(TypedDict):
    inlineContent: NotRequired[str]


class EpisodicOverrideExtractionConfigurationInputTypeDef(TypedDict):
    appendToPrompt: str
    modelId: str


class SemanticOverrideExtractionConfigurationInputTypeDef(TypedDict):
    appendToPrompt: str
    modelId: str


class UserPreferenceOverrideExtractionConfigurationInputTypeDef(TypedDict):
    appendToPrompt: str
    modelId: str


class EpisodicExtractionOverrideTypeDef(TypedDict):
    appendToPrompt: str
    modelId: str


class SemanticExtractionOverrideTypeDef(TypedDict):
    appendToPrompt: str
    modelId: str


class UserPreferenceExtractionOverrideTypeDef(TypedDict):
    appendToPrompt: str
    modelId: str


class RecordExpirySpecificationTypeDef(TypedDict):
    recordExpiryDurationDays: NotRequired[int]
    action: NotRequired[Literal["REMOVE"]]


class TokenRefreshConfigTypeTypeDef(TypedDict):
    refreshBeforeExpirySeconds: int


class LambdaTransformConfigurationTypeDef(TypedDict):
    arn: NotRequired[str]


class InlineExamplesSourceTypeDef(TypedDict):
    examples: Sequence[Mapping[str, Any]]


class S3SourceTypeDef(TypedDict):
    s3Uri: str


ExampleCountByFieldTypeDef = TypedDict(
    "ExampleCountByFieldTypeDef",
    {
        "turns": int,
        "input": int,
        "actorProfile": int,
    },
)


class DeleteAgentRuntimeEndpointRequestTypeDef(TypedDict):
    agentRuntimeId: str
    endpointName: str
    clientToken: NotRequired[str]


class DeleteAgentRuntimeRequestTypeDef(TypedDict):
    agentRuntimeId: str
    agentRuntimeVersion: NotRequired[str]
    clientToken: NotRequired[str]


class DeleteApiKeyCredentialProviderRequestTypeDef(TypedDict):
    name: str


class DeleteBrowserProfileRequestTypeDef(TypedDict):
    profileId: str
    clientToken: NotRequired[str]


class DeleteBrowserRequestTypeDef(TypedDict):
    browserId: str
    clientToken: NotRequired[str]


class DeleteCapacityProviderInputTypeDef(TypedDict):
    capacityProviderId: str
    clientToken: NotRequired[str]


class DeleteCodeInterpreterRequestTypeDef(TypedDict):
    codeInterpreterId: str
    clientToken: NotRequired[str]


class DeleteConfigurationBundleRequestTypeDef(TypedDict):
    bundleId: str


class DeleteConsentPortalRequestTypeDef(TypedDict):
    consentPortalIdentifier: str


class DeleteDatasetExamplesRequestTypeDef(TypedDict):
    datasetId: str
    exampleIds: Sequence[str]
    clientToken: NotRequired[str]


class DeleteDatasetRequestTypeDef(TypedDict):
    datasetId: str
    datasetVersion: NotRequired[str]


class DeleteEvaluatorRequestTypeDef(TypedDict):
    evaluatorId: str


class DeleteGatewayRateLimitRequestTypeDef(TypedDict):
    gatewayIdentifier: str
    rateLimitId: str


class DeleteGatewayRequestTypeDef(TypedDict):
    gatewayIdentifier: str


class DeleteGatewayRuleRequestTypeDef(TypedDict):
    gatewayIdentifier: str
    ruleId: str


class DeleteGatewayTargetRequestTypeDef(TypedDict):
    gatewayIdentifier: str
    targetId: str


class DeleteHarnessEndpointRequestTypeDef(TypedDict):
    harnessId: str
    endpointName: str
    clientToken: NotRequired[str]


class DeleteHarnessRequestTypeDef(TypedDict):
    harnessId: str
    clientToken: NotRequired[str]
    deleteManagedMemory: NotRequired[bool]


class DeleteMemoryInputTypeDef(TypedDict):
    memoryId: str
    clientToken: NotRequired[str]


class DeleteMemoryStrategyInputTypeDef(TypedDict):
    memoryStrategyId: str


class DeleteOauth2CredentialProviderRequestTypeDef(TypedDict):
    name: str


class DeleteOnlineEvaluationConfigRequestTypeDef(TypedDict):
    onlineEvaluationConfigId: str


class DeletePaymentConnectorRequestTypeDef(TypedDict):
    paymentManagerId: str
    paymentConnectorId: str
    clientToken: NotRequired[str]


class DeletePaymentCredentialProviderRequestTypeDef(TypedDict):
    name: str


class DeletePaymentManagerRequestTypeDef(TypedDict):
    paymentManagerId: str
    clientToken: NotRequired[str]


class DeletePolicyEngineRequestTypeDef(TypedDict):
    policyEngineId: str


class DeletePolicyRequestTypeDef(TypedDict):
    policyEngineId: str
    policyId: str


class DeleteRegistryRecordRequestTypeDef(TypedDict):
    registryId: str
    recordId: str


class DeleteRegistryRequestTypeDef(TypedDict):
    registryId: str


class DeleteResourcePolicyRequestTypeDef(TypedDict):
    resourceArn: str


class DeleteWorkloadIdentityRequestTypeDef(TypedDict):
    name: str


class NumericalScaleDefinitionTypeDef(TypedDict):
    definition: str
    value: float
    label: str


class DomainOverrideTypeDef(TypedDict):
    defaultDomain: str
    alternateDomains: NotRequired[Sequence[str]]


class EbsVolumeConfigurationTypeDef(TypedDict):
    name: str
    sizeGiB: int
    volumeType: NotRequired[EbsVolumeTypeType]
    iops: NotRequired[int]
    throughput: NotRequired[int]
    encrypted: NotRequired[bool]
    kmsKeyId: NotRequired[str]
    snapshotId: NotRequired[str]


class InstanceLifecycleConfigurationTypeDef(TypedDict):
    idleInstanceTimeout: NotRequired[int]
    maxLifetime: NotRequired[int]


class RootVolumeConfigurationTypeDef(TypedDict):
    volumeType: NotRequired[EbsVolumeTypeType]
    iops: NotRequired[int]
    throughput: NotRequired[int]
    encrypted: NotRequired[bool]
    kmsKeyId: NotRequired[str]
    freeSpaceGiB: NotRequired[int]


class VpcConfigurationOutputTypeDef(TypedDict):
    subnets: list[str]
    securityGroups: list[str]


class VpcConfigurationTypeDef(TypedDict):
    subnets: Sequence[str]
    securityGroups: Sequence[str]


class EfsAccessPointConfigurationTypeDef(TypedDict):
    accessPointArn: str
    mountPath: str


class EfsConfigurationTypeDef(TypedDict):
    accessPointArn: str
    mountPath: str
    fileSystemArn: str


class EphemeralEBSVolumeConfigurationTypeDef(TypedDict):
    volumeType: NotRequired[EbsVolumeTypeType]
    iops: NotRequired[int]
    throughput: NotRequired[int]
    encrypted: NotRequired[bool]
    kmsKeyId: NotRequired[str]
    snapshotId: NotRequired[str]
    volumeSize: NotRequired[int]
    volumeInitializationRate: NotRequired[int]
    ebsCardIndex: NotRequired[int]


class EvaluatorSummaryTypeDef(TypedDict):
    evaluatorArn: str
    evaluatorId: str
    evaluatorName: str
    evaluatorType: EvaluatorTypeType
    status: EvaluatorStatusType
    createdAt: datetime
    updatedAt: datetime
    description: NotRequired[str]
    provider: NotRequired[ProviderType]
    level: NotRequired[EvaluatorLevelType]
    lockedForModification: NotRequired[bool]
    kmsKeyArn: NotRequired[str]


ExampleCountByFieldConditionTypeDef = TypedDict(
    "ExampleCountByFieldConditionTypeDef",
    {
        "anyOf": NotRequired[Sequence[ExampleFieldType]],
        "min": NotRequired[int],
        "max": NotRequired[int],
    },
)


class ExampleFieldConditionTypeDef(TypedDict):
    anyOf: NotRequired[Sequence[ExampleFieldType]]


class FallbackTriggersOutputTypeDef(TypedDict):
    statusCodes: NotRequired[list[str]]
    errors: NotRequired[list[FallbackErrorType]]


class FallbackTriggersTypeDef(TypedDict):
    statusCodes: NotRequired[Sequence[str]]
    errors: NotRequired[Sequence[FallbackErrorType]]


class S3BucketMountConfigurationTypeDef(TypedDict):
    bucket: str
    mountPath: str
    prefix: NotRequired[str]
    s3BucketOwner: NotRequired[str]
    s3BucketRegion: NotRequired[str]


class S3FilesAccessPointConfigurationTypeDef(TypedDict):
    accessPointArn: str
    mountPath: str


class SessionStorageConfigurationTypeDef(TypedDict):
    mountPath: str


class FilterValueTypeDef(TypedDict):
    stringValue: NotRequired[str]
    doubleValue: NotRequired[float]
    booleanValue: NotRequired[bool]


FindingTypeDef = TypedDict(
    "FindingTypeDef",
    {
        "type": NotRequired[FindingTypeType],
        "description": NotRequired[str],
    },
)


class ResponseStreamingConfigurationTypeDef(TypedDict):
    maxEventsPerInvocation: NotRequired[int]


class GatewaySummaryTypeDef(TypedDict):
    gatewayId: str
    name: str
    status: GatewayStatusType
    createdAt: datetime
    updatedAt: datetime
    authorizerType: AuthorizerTypeType
    description: NotRequired[str]
    protocolType: NotRequired[Literal["MCP"]]
    workloadIdentityTemplateArn: NotRequired[str]


class GetAgentInsightStoreRequestTypeDef(TypedDict):
    agentInsightStoreId: str


class GetAgentRuntimeEndpointRequestTypeDef(TypedDict):
    agentRuntimeId: str
    endpointName: str


class GetAgentRuntimeRequestTypeDef(TypedDict):
    agentRuntimeId: str
    agentRuntimeVersion: NotRequired[str]


class RequestHeaderConfigurationOutputTypeDef(TypedDict):
    requestHeaderAllowlist: NotRequired[list[str]]


class RuntimeMetadataConfigurationTypeDef(TypedDict):
    requireMMDSV2: bool


class GetApiKeyCredentialProviderRequestTypeDef(TypedDict):
    name: str


class GetBrowserProfileRequestTypeDef(TypedDict):
    profileId: str


class GetBrowserRequestTypeDef(TypedDict):
    browserId: str


class GetCapacityProviderInputTypeDef(TypedDict):
    capacityProviderId: str


class GetCodeInterpreterRequestTypeDef(TypedDict):
    codeInterpreterId: str


class GetConfigurationBundleRequestTypeDef(TypedDict):
    bundleId: str
    branchName: NotRequired[str]


class GetConfigurationBundleVersionRequestTypeDef(TypedDict):
    bundleId: str
    versionId: str


class GetConsentPortalRequestTypeDef(TypedDict):
    consentPortalIdentifier: str


class GetDatasetRequestTypeDef(TypedDict):
    datasetId: str
    datasetVersion: NotRequired[str]


class GetEvaluatorRequestTypeDef(TypedDict):
    evaluatorId: str
    includedData: NotRequired[IncludedDataType]


class GetGatewayRateLimitRequestTypeDef(TypedDict):
    gatewayIdentifier: str
    rateLimitId: str


class GetGatewayRequestTypeDef(TypedDict):
    gatewayIdentifier: str


class GetGatewayRuleRequestTypeDef(TypedDict):
    gatewayIdentifier: str
    ruleId: str


class GetGatewayTargetRequestTypeDef(TypedDict):
    gatewayIdentifier: str
    targetId: str


class GetHarnessEndpointRequestTypeDef(TypedDict):
    harnessId: str
    endpointName: str


class GetHarnessRequestTypeDef(TypedDict):
    harnessId: str
    harnessVersion: NotRequired[str]


class GetMemoryInputTypeDef(TypedDict):
    memoryId: str
    view: NotRequired[MemoryViewType]


class WaiterConfigTypeDef(TypedDict):
    Delay: NotRequired[int]
    MaxAttempts: NotRequired[int]


class GetOauth2CredentialProviderRequestTypeDef(TypedDict):
    name: str


class GetOnlineEvaluationConfigRequestTypeDef(TypedDict):
    onlineEvaluationConfigId: str


class GetPaymentConnectorRequestTypeDef(TypedDict):
    paymentManagerId: str
    paymentConnectorId: str


class GetPaymentCredentialProviderRequestTypeDef(TypedDict):
    name: str


class GetPaymentManagerRequestTypeDef(TypedDict):
    paymentManagerId: str


class GetPolicyEngineRequestTypeDef(TypedDict):
    policyEngineId: str


class GetPolicyEngineSummaryRequestTypeDef(TypedDict):
    policyEngineId: str


class GetPolicyGenerationRequestTypeDef(TypedDict):
    policyGenerationId: str
    policyEngineId: str


class ResourceTypeDef(TypedDict):
    arn: NotRequired[str]


class GetPolicyGenerationSummaryRequestTypeDef(TypedDict):
    policyGenerationId: str
    policyEngineId: str


class GetPolicyRequestTypeDef(TypedDict):
    policyEngineId: str
    policyId: str


class GetPolicySummaryRequestTypeDef(TypedDict):
    policyEngineId: str
    policyId: str


class GetRegistryRecordRequestTypeDef(TypedDict):
    registryId: str
    recordId: str


class GetRegistryRequestTypeDef(TypedDict):
    registryId: str


class GetResourcePolicyRequestTypeDef(TypedDict):
    resourceArn: str


class GetTokenVaultRequestTypeDef(TypedDict):
    tokenVaultId: NotRequired[str]


class KmsConfigurationTypeDef(TypedDict):
    keyType: KeyTypeType
    kmsKeyArn: NotRequired[str]


class GetWorkloadIdentityRequestTypeDef(TypedDict):
    name: str


class HarnessAgentCoreBrowserConfigTypeDef(TypedDict):
    browserArn: NotRequired[str]


class HarnessAgentCoreCodeInterpreterConfigTypeDef(TypedDict):
    codeInterpreterArn: NotRequired[str]


class HarnessAgentCoreMemoryRetrievalConfigTypeDef(TypedDict):
    topK: NotRequired[int]
    relevanceScore: NotRequired[float]
    strategyId: NotRequired[str]


class HarnessBedrockModelConfigOutputTypeDef(TypedDict):
    modelId: str
    maxTokens: NotRequired[int]
    temperature: NotRequired[float]
    topP: NotRequired[float]
    apiFormat: NotRequired[HarnessBedrockApiFormatType]
    additionalParams: NotRequired[dict[str, Any]]


class HarnessBedrockModelConfigTypeDef(TypedDict):
    modelId: str
    maxTokens: NotRequired[int]
    temperature: NotRequired[float]
    topP: NotRequired[float]
    apiFormat: NotRequired[HarnessBedrockApiFormatType]
    additionalParams: NotRequired[Mapping[str, Any]]


class HarnessGeminiModelConfigOutputTypeDef(TypedDict):
    modelId: str
    apiKeyArn: str
    maxTokens: NotRequired[int]
    temperature: NotRequired[float]
    topP: NotRequired[float]
    topK: NotRequired[int]
    additionalParams: NotRequired[dict[str, Any]]


class HarnessGeminiModelConfigTypeDef(TypedDict):
    modelId: str
    apiKeyArn: str
    maxTokens: NotRequired[int]
    temperature: NotRequired[float]
    topP: NotRequired[float]
    topK: NotRequired[int]
    additionalParams: NotRequired[Mapping[str, Any]]


class HarnessHookEventBridgeTargetTypeDef(TypedDict):
    arn: str


class HarnessHookLambdaTargetTypeDef(TypedDict):
    arn: str
    timeoutSeconds: NotRequired[int]
    failureMode: NotRequired[HarnessHookFailureModeType]


class HarnessHookSnsTargetTypeDef(TypedDict):
    arn: str


class HarnessInlineFunctionConfigOutputTypeDef(TypedDict):
    description: str
    inputSchema: dict[str, Any]


class HarnessInlineFunctionConfigTypeDef(TypedDict):
    description: str
    inputSchema: Mapping[str, Any]


class HarnessLiteLlmModelConfigOutputTypeDef(TypedDict):
    modelId: str
    apiKeyArn: NotRequired[str]
    apiBase: NotRequired[str]
    maxTokens: NotRequired[int]
    temperature: NotRequired[float]
    topP: NotRequired[float]
    additionalParams: NotRequired[dict[str, Any]]


class HarnessLiteLlmModelConfigTypeDef(TypedDict):
    modelId: str
    apiKeyArn: NotRequired[str]
    apiBase: NotRequired[str]
    maxTokens: NotRequired[int]
    temperature: NotRequired[float]
    topP: NotRequired[float]
    additionalParams: NotRequired[Mapping[str, Any]]


class HarnessManagedMemoryConfigurationOutputTypeDef(TypedDict):
    arn: NotRequired[str]
    strategies: NotRequired[list[HarnessManagedMemoryStrategyTypeType]]
    eventExpiryDuration: NotRequired[int]
    encryptionKeyArn: NotRequired[str]


class HarnessManagedMemoryConfigurationTypeDef(TypedDict):
    arn: NotRequired[str]
    strategies: NotRequired[Sequence[HarnessManagedMemoryStrategyTypeType]]
    eventExpiryDuration: NotRequired[int]
    encryptionKeyArn: NotRequired[str]


class HarnessOpenAiModelConfigOutputTypeDef(TypedDict):
    modelId: str
    apiKeyArn: str
    apiBase: NotRequired[str]
    maxTokens: NotRequired[int]
    temperature: NotRequired[float]
    topP: NotRequired[float]
    apiFormat: NotRequired[HarnessOpenAiApiFormatType]
    additionalParams: NotRequired[dict[str, Any]]


class HarnessOpenAiModelConfigTypeDef(TypedDict):
    modelId: str
    apiKeyArn: str
    apiBase: NotRequired[str]
    maxTokens: NotRequired[int]
    temperature: NotRequired[float]
    topP: NotRequired[float]
    apiFormat: NotRequired[HarnessOpenAiApiFormatType]
    additionalParams: NotRequired[Mapping[str, Any]]


class HarnessSkillAwsSkillsSourceOutputTypeDef(TypedDict):
    paths: NotRequired[list[str]]


class HarnessSkillAwsSkillsSourceTypeDef(TypedDict):
    paths: NotRequired[Sequence[str]]


class HarnessSkillGitAuthTypeDef(TypedDict):
    credentialArn: str
    username: NotRequired[str]


class HarnessSkillS3SourceTypeDef(TypedDict):
    uri: str


class HarnessSlidingWindowConfigurationTypeDef(TypedDict):
    messagesCount: NotRequired[int]


class HarnessSummarizationConfigurationTypeDef(TypedDict):
    summaryRatio: NotRequired[float]
    preserveRecentMessages: NotRequired[int]
    summarizationSystemPrompt: NotRequired[str]


class HarnessSummaryTypeDef(TypedDict):
    harnessId: str
    harnessName: str
    arn: str
    status: HarnessStatusType
    createdAt: datetime
    updatedAt: datetime
    harnessVersion: NotRequired[str]


class HarnessVersionSummaryTypeDef(TypedDict):
    harnessId: str
    harnessName: str
    arn: str
    harnessVersion: str
    status: HarnessStatusType
    createdAt: datetime
    updatedAt: datetime
    failureReason: NotRequired[str]


class HttpConnectorSourceTypeDef(TypedDict):
    connectorId: str


class HttpPostLifecycleHookActionTypeDef(TypedDict):
    path: str
    port: NotRequired[int]


IamPrincipalTypeDef = TypedDict(
    "IamPrincipalTypeDef",
    {
        "arn": str,
        "operator": NotRequired[PrincipalMatchOperatorType],
    },
)


class InferenceConnectorSourceTypeDef(TypedDict):
    connectorId: str


class ModelEntryTypeDef(TypedDict):
    model: str


class InstanceRequirementsOutputTypeDef(TypedDict):
    allowedInstanceTypes: list[str]


class InstanceRequirementsTypeDef(TypedDict):
    allowedInstanceTypes: Sequence[str]


class LambdaInterceptorConfigurationTypeDef(TypedDict):
    arn: str


class InterceptorPayloadExclusionSelectorTypeDef(TypedDict):
    field: NotRequired[Literal["RESPONSE_BODY"]]


class InvocationConfigurationInputTypeDef(TypedDict):
    topicArn: str
    payloadDeliveryBucketName: str


class InvocationConfigurationTypeDef(TypedDict):
    topicArn: str
    payloadDeliveryBucketName: str


class KmsKeySourceTypeTypeDef(TypedDict):
    kmsKeyArn: str


class LicenseSpecificationTypeDef(TypedDict):
    licenseConfigurationArn: str


class RateConfigTypeDef(TypedDict):
    rate: float
    period: PeriodType


class LinuxOperatingSystemConfigurationTypeDef(TypedDict):
    privilegeMode: NotRequired[PrivilegeModeType]


class PaginatorConfigTypeDef(TypedDict):
    MaxItems: NotRequired[int]
    PageSize: NotRequired[int]
    StartingToken: NotRequired[str]


class ListAgentInsightStoresRequestTypeDef(TypedDict):
    nextToken: NotRequired[str]
    maxResults: NotRequired[int]


class ListAgentRuntimeEndpointsRequestTypeDef(TypedDict):
    agentRuntimeId: str
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class ListAgentRuntimeVersionsByCapacityProviderInputTypeDef(TypedDict):
    capacityProviderId: str
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class ListAgentRuntimeVersionsRequestTypeDef(TypedDict):
    agentRuntimeId: str
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class ListAgentRuntimesRequestTypeDef(TypedDict):
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class ListApiKeyCredentialProvidersRequestTypeDef(TypedDict):
    nextToken: NotRequired[str]
    maxResults: NotRequired[int]


class ListBrowserProfilesRequestTypeDef(TypedDict):
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]
    name: NotRequired[str]


ListBrowsersRequestTypeDef = TypedDict(
    "ListBrowsersRequestTypeDef",
    {
        "maxResults": NotRequired[int],
        "nextToken": NotRequired[str],
        "type": NotRequired[ResourceTypeType],
    },
)


class ListCapacityProvidersInputTypeDef(TypedDict):
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


ListCodeInterpretersRequestTypeDef = TypedDict(
    "ListCodeInterpretersRequestTypeDef",
    {
        "maxResults": NotRequired[int],
        "nextToken": NotRequired[str],
        "type": NotRequired[ResourceTypeType],
    },
)


class VersionFilterTypeDef(TypedDict):
    branchName: NotRequired[str]
    createdByName: NotRequired[str]
    latestPerBranch: NotRequired[bool]


class ListConfigurationBundlesRequestTypeDef(TypedDict):
    nextToken: NotRequired[str]
    maxResults: NotRequired[int]


class ListConsentPortalsRequestTypeDef(TypedDict):
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class ListEvaluatorsRequestTypeDef(TypedDict):
    nextToken: NotRequired[str]
    maxResults: NotRequired[int]


class ListGatewayRateLimitsRequestTypeDef(TypedDict):
    gatewayIdentifier: str
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class ListGatewayRulesRequestTypeDef(TypedDict):
    gatewayIdentifier: str
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class ListGatewayTargetsRequestTypeDef(TypedDict):
    gatewayIdentifier: str
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class ListGatewaysRequestTypeDef(TypedDict):
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class ListHarnessEndpointsRequestTypeDef(TypedDict):
    harnessId: str
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class ListHarnessVersionsRequestTypeDef(TypedDict):
    harnessId: str
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class ListHarnessesRequestTypeDef(TypedDict):
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class ListMemoriesInputTypeDef(TypedDict):
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


MemorySummaryTypeDef = TypedDict(
    "MemorySummaryTypeDef",
    {
        "createdAt": datetime,
        "updatedAt": datetime,
        "arn": NotRequired[str],
        "id": NotRequired[str],
        "status": NotRequired[MemoryStatusType],
        "managedByResourceArn": NotRequired[str],
    },
)


class ListOauth2CredentialProvidersRequestTypeDef(TypedDict):
    nextToken: NotRequired[str]
    maxResults: NotRequired[int]


class Oauth2CredentialProviderItemTypeDef(TypedDict):
    name: str
    credentialProviderVendor: CredentialProviderVendorTypeType
    credentialProviderArn: str
    createdTime: datetime
    lastUpdatedTime: datetime


class ListOnlineEvaluationConfigsRequestTypeDef(TypedDict):
    nextToken: NotRequired[str]
    maxResults: NotRequired[int]


class ListPaymentConnectorsRequestTypeDef(TypedDict):
    paymentManagerId: str
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


PaymentConnectorSummaryTypeDef = TypedDict(
    "PaymentConnectorSummaryTypeDef",
    {
        "paymentConnectorId": str,
        "name": str,
        "type": PaymentConnectorTypeType,
        "status": PaymentConnectorStatusType,
        "lastUpdatedAt": datetime,
        "provisionMode": NotRequired[PaymentConnectorProvisionModeType],
    },
)


class ListPaymentCredentialProvidersRequestTypeDef(TypedDict):
    nextToken: NotRequired[str]
    maxResults: NotRequired[int]


class PaymentCredentialProviderItemTypeDef(TypedDict):
    name: str
    credentialProviderVendor: PaymentCredentialProviderVendorTypeType
    credentialProviderArn: str
    createdTime: datetime
    lastUpdatedTime: datetime


class ListPaymentManagersRequestTypeDef(TypedDict):
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class PaymentManagerSummaryTypeDef(TypedDict):
    paymentManagerArn: str
    paymentManagerId: str
    name: str
    authorizerType: PaymentsAuthorizerTypeType
    roleArn: str
    status: PaymentManagerStatusType
    lastUpdatedAt: datetime
    description: NotRequired[str]
    createdAt: NotRequired[datetime]
    kmsKeyArn: NotRequired[str]


class ListPoliciesRequestTypeDef(TypedDict):
    policyEngineId: str
    nextToken: NotRequired[str]
    maxResults: NotRequired[int]
    targetResourceScope: NotRequired[str]


class ListPolicyEngineSummariesRequestTypeDef(TypedDict):
    nextToken: NotRequired[str]
    maxResults: NotRequired[int]


class PolicyEngineSummaryTypeDef(TypedDict):
    policyEngineId: str
    name: str
    createdAt: datetime
    updatedAt: datetime
    policyEngineArn: str
    status: PolicyEngineStatusType
    encryptionKeyArn: NotRequired[str]


class ListPolicyEnginesRequestTypeDef(TypedDict):
    nextToken: NotRequired[str]
    maxResults: NotRequired[int]


class ListPolicyGenerationAssetsRequestTypeDef(TypedDict):
    policyGenerationId: str
    policyEngineId: str
    nextToken: NotRequired[str]
    maxResults: NotRequired[int]


class ListPolicyGenerationSummariesRequestTypeDef(TypedDict):
    policyEngineId: str
    nextToken: NotRequired[str]
    maxResults: NotRequired[int]


class ListPolicyGenerationsRequestTypeDef(TypedDict):
    policyEngineId: str
    nextToken: NotRequired[str]
    maxResults: NotRequired[int]


class ListPolicySummariesRequestTypeDef(TypedDict):
    policyEngineId: str
    nextToken: NotRequired[str]
    maxResults: NotRequired[int]
    targetResourceScope: NotRequired[str]


class PolicySummaryTypeDef(TypedDict):
    policyId: str
    name: str
    policyEngineId: str
    createdAt: datetime
    updatedAt: datetime
    policyArn: str
    status: PolicyStatusType
    enforcementMode: NotRequired[EnforcementModeType]


class ListRegistriesRequestTypeDef(TypedDict):
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]
    status: NotRequired[RegistryStatusType]
    authorizerType: NotRequired[RegistryAuthorizerTypeType]


class RegistrySummaryTypeDef(TypedDict):
    name: str
    registryId: str
    registryArn: str
    status: RegistryStatusType
    createdAt: datetime
    updatedAt: datetime
    description: NotRequired[str]
    authorizerType: NotRequired[RegistryAuthorizerTypeType]
    statusReason: NotRequired[str]


class ListRegistryRecordsRequestTypeDef(TypedDict):
    registryId: str
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]
    name: NotRequired[str]
    status: NotRequired[RegistryRecordStatusType]
    descriptorType: NotRequired[DescriptorTypeType]


class RegistryRecordSummaryTypeDef(TypedDict):
    registryArn: str
    recordArn: str
    recordId: str
    name: str
    descriptorType: DescriptorTypeType
    recordVersion: str
    status: RegistryRecordStatusType
    createdAt: datetime
    updatedAt: datetime
    description: NotRequired[str]


class ListTagsForResourceRequestTypeDef(TypedDict):
    resourceArn: str


class ListWorkloadIdentitiesRequestTypeDef(TypedDict):
    nextToken: NotRequired[str]
    maxResults: NotRequired[int]


class WorkloadIdentityTypeTypeDef(TypedDict):
    name: str
    workloadIdentityArn: str


class SessionConfigurationTypeDef(TypedDict):
    sessionTimeoutInSeconds: NotRequired[int]


class StreamingConfigurationTypeDef(TypedDict):
    enableResponseStreaming: NotRequired[bool]


class ManagedVpcResourceOutputTypeDef(TypedDict):
    vpcIdentifier: str
    subnetIds: list[str]
    endpointIpAddressType: EndpointIpAddressTypeType
    securityGroupIds: NotRequired[list[str]]
    tags: NotRequired[dict[str, str]]
    routingDomain: NotRequired[str]


class ManagedVpcResourceTypeDef(TypedDict):
    vpcIdentifier: str
    subnetIds: Sequence[str]
    endpointIpAddressType: EndpointIpAddressTypeType
    securityGroupIds: NotRequired[Sequence[str]]
    tags: NotRequired[Mapping[str, str]]
    routingDomain: NotRequired[str]


MatchModelEntryTypeDef = TypedDict(
    "MatchModelEntryTypeDef",
    {
        "value": str,
        "operator": NotRequired[MatchOperatorType],
    },
)


class MatchPathsTypeDef(TypedDict):
    anyOf: Sequence[str]


class ServerDefinitionTypeDef(TypedDict):
    schemaVersion: NotRequired[str]
    inlineContent: NotRequired[str]


class ToolsDefinitionTypeDef(TypedDict):
    protocolVersion: NotRequired[str]
    inlineContent: NotRequired[str]


class MessageBasedTriggerInputTypeDef(TypedDict):
    messageCount: NotRequired[int]


class MessageBasedTriggerTypeDef(TypedDict):
    messageCount: NotRequired[int]


class MetadataConfigurationTypeDef(TypedDict):
    allowedRequestHeaders: NotRequired[Sequence[str]]
    allowedQueryParameters: NotRequired[Sequence[str]]
    allowedResponseHeaders: NotRequired[Sequence[str]]


class ProviderPrefixTypeDef(TypedDict):
    strip: NotRequired[bool]
    separator: NotRequired[str]


class ModifyInvocationConfigurationInputTypeDef(TypedDict):
    topicArn: NotRequired[str]
    payloadDeliveryBucketName: NotRequired[str]


class NamespaceKeyValidationOutputTypeDef(TypedDict):
    allowedValues: NotRequired[list[str]]
    regexPattern: NotRequired[str]


class NamespaceKeyValidationTypeDef(TypedDict):
    allowedValues: NotRequired[Sequence[str]]
    regexPattern: NotRequired[str]


class NumberValidationTypeDef(TypedDict):
    minValue: NotRequired[float]
    maxValue: NotRequired[float]


class OAuthCredentialProviderTypeDef(TypedDict):
    providerArn: str
    scopes: Sequence[str]
    customParameters: NotRequired[Mapping[str, str]]
    grantType: NotRequired[OAuthGrantTypeType]
    defaultReturnUrl: NotRequired[str]
    enableScopeDiscovery: NotRequired[bool]


class Oauth2AuthorizationServerMetadataOutputTypeDef(TypedDict):
    issuer: str
    authorizationEndpoint: str
    tokenEndpoint: str
    responseTypes: NotRequired[list[str]]
    tokenEndpointAuthMethods: NotRequired[list[str]]


class Oauth2AuthorizationServerMetadataTypeDef(TypedDict):
    issuer: str
    authorizationEndpoint: str
    tokenEndpoint: str
    responseTypes: NotRequired[Sequence[str]]
    tokenEndpointAuthMethods: NotRequired[Sequence[str]]


class OnBehalfOfAuthenticationConfigTypeDef(TypedDict):
    clientAuthenticationMethod: Literal["NO_CLIENT"]


class TokenExchangeGrantTypeConfigTypeOutputTypeDef(TypedDict):
    actorTokenContent: ActorTokenContentTypeType
    actorTokenScopes: NotRequired[list[str]]


class ReasoningConfigurationTypeDef(TypedDict):
    effort: NotRequired[str]


class StickinessConfigurationOutputTypeDef(TypedDict):
    identifier: str
    timeout: NotRequired[int]
    compositeIdentifier: NotRequired[list[str]]


class StickinessConfigurationTypeDef(TypedDict):
    identifier: str
    timeout: NotRequired[int]
    compositeIdentifier: NotRequired[Sequence[str]]


class PolicyGenerationDetailsTypeDef(TypedDict):
    policyGenerationId: str
    policyGenerationAssetId: str


class PolicyStatementTypeDef(TypedDict):
    statement: str


class PolicyInformationProviderApiKeyCredentialProviderTypeDef(TypedDict):
    arn: str


class PolicyInformationProviderParameterTypePaginatorTypeDef(TypedDict):
    parameterType: PolicyInformationProviderParameterTypeNameType
    items: NotRequired[dict[str, Any]]
    fields: NotRequired[dict[str, dict[str, Any]]]
    required: NotRequired[list[str]]


class PolicyInformationProviderParameterTypeTypeDef(TypedDict):
    parameterType: PolicyInformationProviderParameterTypeNameType
    items: NotRequired[dict[str, Any]]
    fields: NotRequired[dict[str, dict[str, Any]]]
    required: NotRequired[list[str]]


class SelfManagedLatticeResourceTypeDef(TypedDict):
    resourceConfigurationIdentifier: NotRequired[str]


class PutResourcePolicyRequestTypeDef(TypedDict):
    resourceArn: str
    policy: str


class RegistryRecordIamCredentialProviderTypeDef(TypedDict):
    roleArn: NotRequired[str]
    service: NotRequired[str]
    region: NotRequired[str]


class RegistryRecordOAuthCredentialProviderOutputTypeDef(TypedDict):
    providerArn: str
    grantType: NotRequired[Literal["CLIENT_CREDENTIALS"]]
    scopes: NotRequired[list[str]]
    customParameters: NotRequired[dict[str, str]]


class RegistryRecordOAuthCredentialProviderTypeDef(TypedDict):
    providerArn: str
    grantType: NotRequired[Literal["CLIENT_CREDENTIALS"]]
    scopes: NotRequired[Sequence[str]]
    customParameters: NotRequired[Mapping[str, str]]


class RequestHeaderConfigurationTypeDef(TypedDict):
    requestHeaderAllowlist: NotRequired[Sequence[str]]


class ResetTokenVaultKeyMaterialRequestTypeDef(TypedDict):
    tokenVaultId: str


class SamplingConfigTypeDef(TypedDict):
    samplingPercentage: float


class SessionConfigTypeDef(TypedDict):
    sessionTimeoutMinutes: int


class S3FilesConfigurationTypeDef(TypedDict):
    accessPointArn: str
    mountPath: str
    fileSystemArn: str


SchemaDefinitionOutputTypeDef = TypedDict(
    "SchemaDefinitionOutputTypeDef",
    {
        "type": SchemaTypeType,
        "properties": NotRequired[dict[str, dict[str, Any]]],
        "required": NotRequired[list[str]],
        "items": NotRequired[dict[str, Any]],
        "description": NotRequired[str],
    },
)
SchemaDefinitionTypeDef = TypedDict(
    "SchemaDefinitionTypeDef",
    {
        "type": SchemaTypeType,
        "properties": NotRequired[Mapping[str, Mapping[str, Any]]],
        "required": NotRequired[Sequence[str]],
        "items": NotRequired[Mapping[str, Any]],
        "description": NotRequired[str],
    },
)


class StringListValidationOutputTypeDef(TypedDict):
    allowedValues: NotRequired[list[str]]
    maxItems: NotRequired[int]


class StringListValidationTypeDef(TypedDict):
    allowedValues: NotRequired[Sequence[str]]
    maxItems: NotRequired[int]


class StringValidationOutputTypeDef(TypedDict):
    allowedValues: list[str]


class StringValidationTypeDef(TypedDict):
    allowedValues: Sequence[str]


class SubmitRegistryRecordForApprovalRequestTypeDef(TypedDict):
    registryId: str
    recordId: str


class SvidCredentialProviderTypeDef(TypedDict):
    audiences: NotRequired[Sequence[str]]
    signingAlgorithm: NotRequired[SvidSigningAlgorithmType]


class SynchronizeGatewayTargetsRequestTypeDef(TypedDict):
    gatewayIdentifier: str
    targetIdList: Sequence[str]


class TagResourceRequestTypeDef(TypedDict):
    resourceArn: str
    tags: Mapping[str, str]


class TimeBasedTriggerInputTypeDef(TypedDict):
    idleSessionTimeout: NotRequired[int]


class TimeBasedTriggerTypeDef(TypedDict):
    idleSessionTimeout: NotRequired[int]


class TokenBasedTriggerInputTypeDef(TypedDict):
    tokenCount: NotRequired[int]


class TokenBasedTriggerTypeDef(TypedDict):
    tokenCount: NotRequired[int]


class TokenExchangeGrantTypeConfigTypeTypeDef(TypedDict):
    actorTokenContent: ActorTokenContentTypeType
    actorTokenScopes: NotRequired[Sequence[str]]


class UntagResourceRequestTypeDef(TypedDict):
    resourceArn: str
    tagKeys: Sequence[str]


class UpdateAgentRuntimeEndpointRequestTypeDef(TypedDict):
    agentRuntimeId: str
    endpointName: str
    agentRuntimeVersion: NotRequired[str]
    description: NotRequired[str]
    clientToken: NotRequired[str]


class UpdatedDescriptionTypeDef(TypedDict):
    optionalValue: NotRequired[str]


class UpdateDatasetExamplesRequestTypeDef(TypedDict):
    datasetId: str
    examples: Sequence[Mapping[str, Any]]
    clientToken: NotRequired[str]


class UpdateDatasetRequestTypeDef(TypedDict):
    datasetId: str
    clientToken: NotRequired[str]
    description: NotRequired[str]


class UpdateHarnessEndpointRequestTypeDef(TypedDict):
    harnessId: str
    endpointName: str
    targetVersion: NotRequired[str]
    description: NotRequired[str]
    clientToken: NotRequired[str]


class UpdatedPolicyInformationProviderUrlTypeDef(TypedDict):
    optionalValue: NotRequired[str]


class UpdatedSynchronizationTypeTypeDef(TypedDict):
    optionalValue: NotRequired[Literal["URL"]]


class UpdateRegistryRecordStatusRequestTypeDef(TypedDict):
    registryId: str
    recordId: str
    status: RegistryRecordStatusType
    statusReason: str


class UpdateWorkloadIdentityRequestTypeDef(TypedDict):
    name: str
    allowedResourceOauth2ReturnUrls: NotRequired[Sequence[str]]


class A2aDescriptorTypeDef(TypedDict):
    agentCard: NotRequired[AgentCardDefinitionTypeDef]


class AddDatasetExamplesResponseTypeDef(TypedDict):
    datasetArn: str
    datasetId: str
    status: DatasetStatusType
    addedCount: int
    updatedAt: datetime
    exampleIds: list[str]
    ResponseMetadata: ResponseMetadataTypeDef


class CreateAgentRuntimeEndpointResponseTypeDef(TypedDict):
    targetVersion: str
    agentRuntimeEndpointArn: str
    agentRuntimeArn: str
    agentRuntimeId: str
    endpointName: str
    status: AgentRuntimeEndpointStatusType
    createdAt: datetime
    ResponseMetadata: ResponseMetadataTypeDef


class CreateBrowserProfileResponseTypeDef(TypedDict):
    profileId: str
    profileArn: str
    createdAt: datetime
    status: BrowserProfileStatusType
    ResponseMetadata: ResponseMetadataTypeDef


class CreateBrowserResponseTypeDef(TypedDict):
    browserId: str
    browserArn: str
    createdAt: datetime
    status: BrowserStatusType
    ResponseMetadata: ResponseMetadataTypeDef


class CreateCapacityProviderOutputTypeDef(TypedDict):
    capacityProviderId: str
    capacityProviderArn: str
    name: str
    status: CapacityProviderStatusType
    ResponseMetadata: ResponseMetadataTypeDef


class CreateCodeInterpreterResponseTypeDef(TypedDict):
    codeInterpreterId: str
    codeInterpreterArn: str
    createdAt: datetime
    status: CodeInterpreterStatusType
    ResponseMetadata: ResponseMetadataTypeDef


class CreateConfigurationBundleResponseTypeDef(TypedDict):
    bundleArn: str
    bundleId: str
    versionId: str
    createdAt: datetime
    ResponseMetadata: ResponseMetadataTypeDef


class CreateDatasetResponseTypeDef(TypedDict):
    datasetArn: str
    datasetId: str
    status: DatasetStatusType
    createdAt: datetime
    ResponseMetadata: ResponseMetadataTypeDef


class CreateDatasetVersionResponseTypeDef(TypedDict):
    datasetArn: str
    datasetId: str
    status: DatasetStatusType
    datasetVersion: str
    createdAt: datetime
    ResponseMetadata: ResponseMetadataTypeDef


class CreateEvaluatorResponseTypeDef(TypedDict):
    evaluatorArn: str
    evaluatorId: str
    createdAt: datetime
    status: EvaluatorStatusType
    ResponseMetadata: ResponseMetadataTypeDef


class CreateRegistryRecordResponseTypeDef(TypedDict):
    recordArn: str
    status: RegistryRecordStatusType
    ResponseMetadata: ResponseMetadataTypeDef


class CreateRegistryResponseTypeDef(TypedDict):
    registryArn: str
    ResponseMetadata: ResponseMetadataTypeDef


class CreateWorkloadIdentityResponseTypeDef(TypedDict):
    name: str
    workloadIdentityArn: str
    allowedResourceOauth2ReturnUrls: list[str]
    ResponseMetadata: ResponseMetadataTypeDef


class DeleteAgentRuntimeEndpointResponseTypeDef(TypedDict):
    status: AgentRuntimeEndpointStatusType
    agentRuntimeId: str
    endpointName: str
    ResponseMetadata: ResponseMetadataTypeDef


class DeleteAgentRuntimeResponseTypeDef(TypedDict):
    status: AgentRuntimeStatusType
    agentRuntimeId: str
    agentRuntimeVersion: str
    ResponseMetadata: ResponseMetadataTypeDef


class DeleteBrowserProfileResponseTypeDef(TypedDict):
    profileId: str
    profileArn: str
    status: BrowserProfileStatusType
    lastUpdatedAt: datetime
    lastSavedAt: datetime
    ResponseMetadata: ResponseMetadataTypeDef


class DeleteBrowserResponseTypeDef(TypedDict):
    browserId: str
    status: BrowserStatusType
    lastUpdatedAt: datetime
    ResponseMetadata: ResponseMetadataTypeDef


class DeleteCapacityProviderOutputTypeDef(TypedDict):
    capacityProviderId: str
    status: CapacityProviderStatusType
    ResponseMetadata: ResponseMetadataTypeDef


class DeleteCodeInterpreterResponseTypeDef(TypedDict):
    codeInterpreterId: str
    status: CodeInterpreterStatusType
    lastUpdatedAt: datetime
    ResponseMetadata: ResponseMetadataTypeDef


class DeleteConfigurationBundleResponseTypeDef(TypedDict):
    bundleArn: str
    bundleId: str
    status: ConfigurationBundleStatusType
    ResponseMetadata: ResponseMetadataTypeDef


class DeleteDatasetExamplesResponseTypeDef(TypedDict):
    datasetArn: str
    datasetId: str
    status: DatasetStatusType
    deletedCount: int
    updatedAt: datetime
    ResponseMetadata: ResponseMetadataTypeDef


class DeleteDatasetResponseTypeDef(TypedDict):
    datasetArn: str
    datasetId: str
    status: DatasetStatusType
    datasetVersion: str
    updatedAt: datetime
    ResponseMetadata: ResponseMetadataTypeDef


class DeleteEvaluatorResponseTypeDef(TypedDict):
    evaluatorArn: str
    evaluatorId: str
    status: EvaluatorStatusType
    ResponseMetadata: ResponseMetadataTypeDef


class DeleteGatewayRateLimitResponseTypeDef(TypedDict):
    rateLimitId: str
    status: GatewayRateLimitStatusType
    ResponseMetadata: ResponseMetadataTypeDef


class DeleteGatewayResponseTypeDef(TypedDict):
    gatewayId: str
    status: GatewayStatusType
    statusReasons: list[str]
    ResponseMetadata: ResponseMetadataTypeDef


class DeleteGatewayRuleResponseTypeDef(TypedDict):
    ruleId: str
    status: GatewayRuleStatusType
    ResponseMetadata: ResponseMetadataTypeDef


class DeleteGatewayTargetResponseTypeDef(TypedDict):
    gatewayArn: str
    targetId: str
    status: TargetStatusType
    statusReasons: list[str]
    ResponseMetadata: ResponseMetadataTypeDef


class DeleteMemoryOutputTypeDef(TypedDict):
    memoryId: str
    status: MemoryStatusType
    ResponseMetadata: ResponseMetadataTypeDef


class DeleteOnlineEvaluationConfigResponseTypeDef(TypedDict):
    onlineEvaluationConfigArn: str
    onlineEvaluationConfigId: str
    status: OnlineEvaluationConfigStatusType
    ResponseMetadata: ResponseMetadataTypeDef


class DeletePaymentConnectorResponseTypeDef(TypedDict):
    status: PaymentConnectorStatusType
    paymentConnectorId: str
    ResponseMetadata: ResponseMetadataTypeDef


class DeletePaymentManagerResponseTypeDef(TypedDict):
    status: PaymentManagerStatusType
    paymentManagerId: str
    ResponseMetadata: ResponseMetadataTypeDef


class DeleteRegistryResponseTypeDef(TypedDict):
    status: RegistryStatusType
    ResponseMetadata: ResponseMetadataTypeDef


GetAgentRuntimeEndpointResponseTypeDef = TypedDict(
    "GetAgentRuntimeEndpointResponseTypeDef",
    {
        "liveVersion": str,
        "targetVersion": str,
        "agentRuntimeEndpointArn": str,
        "agentRuntimeArn": str,
        "description": str,
        "status": AgentRuntimeEndpointStatusType,
        "createdAt": datetime,
        "lastUpdatedAt": datetime,
        "failureReason": str,
        "name": str,
        "id": str,
        "quarantineStatus": AgentRuntimeQuarantineStatusType,
        "ResponseMetadata": ResponseMetadataTypeDef,
    },
)


class GetBrowserProfileResponseTypeDef(TypedDict):
    profileId: str
    profileArn: str
    name: str
    description: str
    status: BrowserProfileStatusType
    createdAt: datetime
    lastUpdatedAt: datetime
    lastSavedAt: datetime
    lastSavedBrowserSessionId: str
    lastSavedBrowserId: str
    ResponseMetadata: ResponseMetadataTypeDef


class GetPolicyEngineSummaryResponseTypeDef(TypedDict):
    policyEngineId: str
    name: str
    createdAt: datetime
    updatedAt: datetime
    policyEngineArn: str
    status: PolicyEngineStatusType
    encryptionKeyArn: str
    ResponseMetadata: ResponseMetadataTypeDef


class GetPolicySummaryResponseTypeDef(TypedDict):
    policyId: str
    name: str
    policyEngineId: str
    createdAt: datetime
    updatedAt: datetime
    policyArn: str
    status: PolicyStatusType
    enforcementMode: EnforcementModeType
    ResponseMetadata: ResponseMetadataTypeDef


class GetResourcePolicyResponseTypeDef(TypedDict):
    policy: str
    ResponseMetadata: ResponseMetadataTypeDef


class GetWorkloadIdentityResponseTypeDef(TypedDict):
    name: str
    workloadIdentityArn: str
    allowedResourceOauth2ReturnUrls: list[str]
    createdTime: datetime
    lastUpdatedTime: datetime
    ResponseMetadata: ResponseMetadataTypeDef


class ListDatasetExamplesResponseTypeDef(TypedDict):
    datasetArn: str
    datasetId: str
    datasetVersion: str
    examples: list[dict[str, Any]]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class ListTagsForResourceResponseTypeDef(TypedDict):
    tags: dict[str, str]
    ResponseMetadata: ResponseMetadataTypeDef


class PutResourcePolicyResponseTypeDef(TypedDict):
    policy: str
    ResponseMetadata: ResponseMetadataTypeDef


class RotatePaymentConnectorCredentialsResponseTypeDef(TypedDict):
    paymentConnectorId: str
    paymentManagerId: str
    lastUpdatedAt: datetime
    status: PaymentConnectorStatusType
    ResponseMetadata: ResponseMetadataTypeDef


class SubmitRegistryRecordForApprovalResponseTypeDef(TypedDict):
    registryArn: str
    recordArn: str
    recordId: str
    status: RegistryRecordStatusType
    updatedAt: datetime
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateAgentInsightStoreResponseTypeDef(TypedDict):
    agentInsightStoreArn: str
    agentInsightStoreId: str
    status: AgentInsightStoreStatusType
    enablementStatus: AgentInsightStoreEnablementStatusType
    updatedAt: datetime
    failureReason: str
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateAgentRuntimeEndpointResponseTypeDef(TypedDict):
    liveVersion: str
    targetVersion: str
    agentRuntimeEndpointArn: str
    agentRuntimeArn: str
    status: AgentRuntimeEndpointStatusType
    createdAt: datetime
    lastUpdatedAt: datetime
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateCapacityProviderOutputTypeDef(TypedDict):
    capacityProviderId: str
    capacityProviderArn: str
    name: str
    status: CapacityProviderStatusType
    createdAt: datetime
    lastUpdatedAt: datetime
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateConfigurationBundleResponseTypeDef(TypedDict):
    bundleArn: str
    bundleId: str
    versionId: str
    updatedAt: datetime
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateDatasetExamplesResponseTypeDef(TypedDict):
    datasetArn: str
    datasetId: str
    status: DatasetStatusType
    updatedCount: int
    updatedAt: datetime
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateDatasetResponseTypeDef(TypedDict):
    datasetArn: str
    datasetId: str
    updatedAt: datetime
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateEvaluatorResponseTypeDef(TypedDict):
    evaluatorArn: str
    evaluatorId: str
    updatedAt: datetime
    status: EvaluatorStatusType
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateOnlineEvaluationConfigResponseTypeDef(TypedDict):
    onlineEvaluationConfigArn: str
    onlineEvaluationConfigId: str
    updatedAt: datetime
    status: OnlineEvaluationConfigStatusType
    executionStatus: OnlineEvaluationExecutionStatusType
    failureReason: str
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateRegistryRecordStatusResponseTypeDef(TypedDict):
    registryArn: str
    recordArn: str
    recordId: str
    status: RegistryRecordStatusType
    statusReason: str
    updatedAt: datetime
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateWorkloadIdentityResponseTypeDef(TypedDict):
    name: str
    workloadIdentityArn: str
    allowedResourceOauth2ReturnUrls: list[str]
    createdTime: datetime
    lastUpdatedTime: datetime
    ResponseMetadata: ResponseMetadataTypeDef


class AgentInsightStoreSummaryTypeDef(TypedDict):
    agentInsightStoreArn: str
    agentInsightStoreId: str
    status: AgentInsightStoreStatusType
    enablementStatus: AgentInsightStoreEnablementStatusType
    encryptionConfiguration: AgentInsightStoreEncryptionConfigurationTypeDef
    createdAt: datetime
    updatedAt: datetime


class GetAgentInsightStoreResponseTypeDef(TypedDict):
    agentInsightStoreArn: str
    agentInsightStoreId: str
    status: AgentInsightStoreStatusType
    enablementStatus: AgentInsightStoreEnablementStatusType
    encryptionConfiguration: AgentInsightStoreEncryptionConfigurationTypeDef
    createdAt: datetime
    updatedAt: datetime
    failureReason: str
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateAgentInsightStoreRequestTypeDef(TypedDict):
    agentInsightStoreId: str
    clientToken: NotRequired[str]
    enablementStatus: NotRequired[AgentInsightStoreEnablementStatusType]
    encryptionConfiguration: NotRequired[AgentInsightStoreEncryptionConfigurationTypeDef]


class HarnessEnvironmentArtifactTypeDef(TypedDict):
    containerConfiguration: NotRequired[ContainerConfigurationTypeDef]


class ListAgentRuntimeEndpointsResponseTypeDef(TypedDict):
    runtimeEndpoints: list[AgentRuntimeEndpointTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class ListAgentRuntimeVersionsResponseTypeDef(TypedDict):
    agentRuntimes: list[AgentRuntimeTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class ListAgentRuntimesResponseTypeDef(TypedDict):
    agentRuntimes: list[AgentRuntimeTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class ListAgentRuntimeVersionsByCapacityProviderOutputTypeDef(TypedDict):
    agentRuntimes: list[AgentRuntimeVersionSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class UpdatedSkillDefinitionTypeDef(TypedDict):
    optionalValue: NotRequired[SkillDefinitionTypeDef]


class AgentSkillsDescriptorTypeDef(TypedDict):
    skillMd: NotRequired[SkillMdDefinitionTypeDef]
    skillDefinition: NotRequired[SkillDefinitionTypeDef]


class UpdatedSkillMdDefinitionTypeDef(TypedDict):
    optionalValue: NotRequired[SkillMdDefinitionTypeDef]


class AllowedPortTypeDef(TypedDict):
    port: NotRequired[int]
    portRange: NotRequired[PortRangeTypeDef]


class AllowedWorkloadConfigurationOutputTypeDef(TypedDict):
    hostingEnvironments: NotRequired[list[HostingEnvironmentTypeDef]]
    workloadIdentities: NotRequired[list[str]]


class AllowedWorkloadConfigurationTypeDef(TypedDict):
    hostingEnvironments: NotRequired[Sequence[HostingEnvironmentTypeDef]]
    workloadIdentities: NotRequired[Sequence[str]]


class AmazonPayConfigurationInputTypeDef(TypedDict):
    merchantId: str
    storeId: str
    environment: AmazonPayEnvironmentTypeType
    amazonPayRegion: AmazonPayRegionTypeType
    authorizationToken: NotRequired[str]
    authorizationTokenSource: NotRequired[SecretSourceTypeType]
    authorizationTokenConfig: NotRequired[SecretReferenceTypeDef]


class AtlassianOauth2ProviderConfigInputTypeDef(TypedDict):
    clientId: str
    clientSecret: NotRequired[str]
    clientSecretConfig: NotRequired[SecretReferenceTypeDef]
    clientSecretSource: NotRequired[SecretSourceTypeType]


class CoinbaseCdpConfigurationInputTypeDef(TypedDict):
    apiKeyId: str
    apiKeySecret: NotRequired[str]
    apiKeySecretSource: NotRequired[SecretSourceTypeType]
    apiKeySecretConfig: NotRequired[SecretReferenceTypeDef]
    walletSecret: NotRequired[str]
    walletSecretSource: NotRequired[SecretSourceTypeType]
    walletSecretConfig: NotRequired[SecretReferenceTypeDef]


class CreateApiKeyCredentialProviderRequestTypeDef(TypedDict):
    name: str
    apiKey: NotRequired[str]
    apiKeySecretConfig: NotRequired[SecretReferenceTypeDef]
    apiKeySecretSource: NotRequired[SecretSourceTypeType]
    tags: NotRequired[Mapping[str, str]]


class GithubOauth2ProviderConfigInputTypeDef(TypedDict):
    clientId: str
    clientSecret: NotRequired[str]
    clientSecretConfig: NotRequired[SecretReferenceTypeDef]
    clientSecretSource: NotRequired[SecretSourceTypeType]


class GoogleOauth2ProviderConfigInputTypeDef(TypedDict):
    clientId: str
    clientSecret: NotRequired[str]
    clientSecretConfig: NotRequired[SecretReferenceTypeDef]
    clientSecretSource: NotRequired[SecretSourceTypeType]


class IncludedOauth2ProviderConfigInputTypeDef(TypedDict):
    clientId: str
    clientSecret: NotRequired[str]
    clientSecretConfig: NotRequired[SecretReferenceTypeDef]
    clientSecretSource: NotRequired[SecretSourceTypeType]
    issuer: NotRequired[str]
    authorizationEndpoint: NotRequired[str]
    tokenEndpoint: NotRequired[str]


class LinkedinOauth2ProviderConfigInputTypeDef(TypedDict):
    clientId: str
    clientSecret: NotRequired[str]
    clientSecretConfig: NotRequired[SecretReferenceTypeDef]
    clientSecretSource: NotRequired[SecretSourceTypeType]


class MicrosoftOauth2ProviderConfigInputTypeDef(TypedDict):
    clientId: str
    clientSecret: NotRequired[str]
    clientSecretConfig: NotRequired[SecretReferenceTypeDef]
    clientSecretSource: NotRequired[SecretSourceTypeType]
    tenantId: NotRequired[str]


class PayPalConfigurationInputTypeDef(TypedDict):
    clientId: str
    environment: PayPalEnvironmentTypeType
    clientSecret: NotRequired[str]
    clientSecretSource: NotRequired[SecretSourceTypeType]
    clientSecretConfig: NotRequired[SecretReferenceTypeDef]


class SalesforceOauth2ProviderConfigInputTypeDef(TypedDict):
    clientId: str
    clientSecret: NotRequired[str]
    clientSecretConfig: NotRequired[SecretReferenceTypeDef]
    clientSecretSource: NotRequired[SecretSourceTypeType]


class SlackOauth2ProviderConfigInputTypeDef(TypedDict):
    clientId: str
    clientSecret: NotRequired[str]
    clientSecretConfig: NotRequired[SecretReferenceTypeDef]
    clientSecretSource: NotRequired[SecretSourceTypeType]


class StripeConfigurationInputTypeDef(TypedDict):
    restrictedKey: NotRequired[str]
    restrictedKeySource: NotRequired[SecretSourceTypeType]
    restrictedKeyConfig: NotRequired[SecretReferenceTypeDef]
    publishableKey: NotRequired[str]


class StripePrivyConfigurationInputTypeDef(TypedDict):
    appId: str
    authorizationId: str
    appSecret: NotRequired[str]
    appSecretSource: NotRequired[SecretSourceTypeType]
    appSecretConfig: NotRequired[SecretReferenceTypeDef]
    authorizationPrivateKey: NotRequired[str]
    authorizationPrivateKeySource: NotRequired[SecretSourceTypeType]
    authorizationPrivateKeyConfig: NotRequired[SecretReferenceTypeDef]


class UpdateApiKeyCredentialProviderRequestTypeDef(TypedDict):
    name: str
    apiKey: NotRequired[str]
    apiKeySecretConfig: NotRequired[SecretReferenceTypeDef]
    apiKeySecretSource: NotRequired[SecretSourceTypeType]


class AmazonPayConfigurationOutputTypeDef(TypedDict):
    merchantId: str
    storeId: str
    authorizationTokenArn: SecretTypeDef
    environment: AmazonPayEnvironmentTypeType
    authorizationTokenJsonKey: NotRequired[str]
    authorizationTokenSource: NotRequired[SecretSourceTypeType]
    amazonPayRegion: NotRequired[AmazonPayRegionTypeType]


class CoinbaseCdpConfigurationOutputTypeDef(TypedDict):
    apiKeyId: str
    apiKeySecretArn: SecretTypeDef
    walletSecretArn: SecretTypeDef
    apiKeySecretJsonKey: NotRequired[str]
    apiKeySecretSource: NotRequired[SecretSourceTypeType]
    walletSecretJsonKey: NotRequired[str]
    walletSecretSource: NotRequired[SecretSourceTypeType]


class CreateApiKeyCredentialProviderResponseTypeDef(TypedDict):
    apiKeySecretArn: SecretTypeDef
    apiKeySecretJsonKey: str
    apiKeySecretSource: SecretSourceTypeType
    name: str
    credentialProviderArn: str
    ResponseMetadata: ResponseMetadataTypeDef


class GetApiKeyCredentialProviderResponseTypeDef(TypedDict):
    apiKeySecretArn: SecretTypeDef
    apiKeySecretJsonKey: str
    apiKeySecretSource: SecretSourceTypeType
    name: str
    credentialProviderArn: str
    createdTime: datetime
    lastUpdatedTime: datetime
    ResponseMetadata: ResponseMetadataTypeDef


class PayPalConfigurationOutputTypeDef(TypedDict):
    clientId: str
    clientSecretArn: SecretTypeDef
    environment: PayPalEnvironmentTypeType
    clientSecretJsonKey: NotRequired[str]
    clientSecretSource: NotRequired[SecretSourceTypeType]


class StripeConfigurationOutputTypeDef(TypedDict):
    restrictedKeyArn: SecretTypeDef
    restrictedKeyJsonKey: NotRequired[str]
    restrictedKeySource: NotRequired[SecretSourceTypeType]
    connectedAccountId: NotRequired[str]
    publishableKey: NotRequired[str]


class StripePrivyConfigurationOutputTypeDef(TypedDict):
    appId: str
    appSecretArn: SecretTypeDef
    authorizationPrivateKeyArn: SecretTypeDef
    authorizationId: str
    appSecretJsonKey: NotRequired[str]
    appSecretSource: NotRequired[SecretSourceTypeType]
    authorizationPrivateKeyJsonKey: NotRequired[str]
    authorizationPrivateKeySource: NotRequired[SecretSourceTypeType]


class UpdateApiKeyCredentialProviderResponseTypeDef(TypedDict):
    apiKeySecretArn: SecretTypeDef
    apiKeySecretJsonKey: str
    apiKeySecretSource: SecretSourceTypeType
    name: str
    credentialProviderArn: str
    createdTime: datetime
    lastUpdatedTime: datetime
    ResponseMetadata: ResponseMetadataTypeDef


class ApiGatewayToolConfigurationOutputTypeDef(TypedDict):
    toolFilters: list[ApiGatewayToolFilterOutputTypeDef]
    toolOverrides: NotRequired[list[ApiGatewayToolOverrideTypeDef]]


class ApiGatewayToolConfigurationTypeDef(TypedDict):
    toolFilters: Sequence[ApiGatewayToolFilterTypeDef]
    toolOverrides: NotRequired[Sequence[ApiGatewayToolOverrideTypeDef]]


class ListApiKeyCredentialProvidersResponseTypeDef(TypedDict):
    credentialProviders: list[ApiKeyCredentialProviderItemTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class ApiSchemaConfigurationTypeDef(TypedDict):
    s3: NotRequired[S3ConfigurationTypeDef]
    inlinePayload: NotRequired[str]


class McpToolSchemaConfigurationTypeDef(TypedDict):
    s3: NotRequired[S3ConfigurationTypeDef]
    inlinePayload: NotRequired[str]


class UpdatedApprovalConfigurationTypeDef(TypedDict):
    optionalValue: NotRequired[ApprovalConfigurationTypeDef]


class AuthorizationDataTypeDef(TypedDict):
    oauth2: NotRequired[OAuth2AuthorizationDataTypeDef]


class AuthorizingClaimMatchValueTypeOutputTypeDef(TypedDict):
    claimMatchValue: ClaimMatchValueTypeOutputTypeDef
    claimMatchOperator: ClaimMatchOperatorTypeType


class BedrockEvaluatorModelConfigOutputTypeDef(TypedDict):
    modelId: str
    inferenceConfig: NotRequired[InferenceConfigurationOutputTypeDef]
    additionalModelRequestFields: NotRequired[dict[str, Any]]
    promptCachingConfig: NotRequired[PromptCachingConfigurationTypeDef]


class BedrockEvaluatorModelConfigTypeDef(TypedDict):
    modelId: str
    inferenceConfig: NotRequired[InferenceConfigurationTypeDef]
    additionalModelRequestFields: NotRequired[Mapping[str, Any]]
    promptCachingConfig: NotRequired[PromptCachingConfigurationTypeDef]


class BrowserNetworkConfigurationOutputTypeDef(TypedDict):
    networkMode: BrowserNetworkModeType
    vpcConfig: NotRequired[VpcConfigOutputTypeDef]


class CodeInterpreterNetworkConfigurationOutputTypeDef(TypedDict):
    networkMode: CodeInterpreterNetworkModeType
    vpcConfig: NotRequired[VpcConfigOutputTypeDef]


class NetworkConfigurationOutputTypeDef(TypedDict):
    networkMode: NetworkModeType
    networkModeConfig: NotRequired[VpcConfigOutputTypeDef]


class BrowserNetworkConfigurationTypeDef(TypedDict):
    networkMode: BrowserNetworkModeType
    vpcConfig: NotRequired[VpcConfigTypeDef]


class CodeInterpreterNetworkConfigurationTypeDef(TypedDict):
    networkMode: CodeInterpreterNetworkModeType
    vpcConfig: NotRequired[VpcConfigTypeDef]


VpcConfigUnionTypeDef = Union[VpcConfigTypeDef, VpcConfigOutputTypeDef]


class ListBrowserProfilesResponseTypeDef(TypedDict):
    profileSummaries: list[BrowserProfileSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class ListBrowsersResponseTypeDef(TypedDict):
    browserSummaries: list[BrowserSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class ListCapacityProvidersOutputTypeDef(TypedDict):
    capacityProviders: list[CapacityProviderSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class CapacityReservationSpecificationTypeDef(TypedDict):
    capacityReservationPreference: NotRequired[CapacityReservationPreferenceType]
    capacityReservationTarget: NotRequired[CapacityReservationTargetTypeDef]


class CertificateConfigurationTypeDef(TypedDict):
    s3: NotRequired[S3CertificateConfigurationTypeDef]
    secretsManager: NotRequired[SecretsManagerCertificateConfigurationTypeDef]


class CertificateLocationTypeDef(TypedDict):
    secretsManager: NotRequired[SecretsManagerLocationTypeDef]


ClaimMatchValueTypeUnionTypeDef = Union[
    ClaimMatchValueTypeTypeDef, ClaimMatchValueTypeOutputTypeDef
]


class DataSourceConfigOutputTypeDef(TypedDict):
    cloudWatchLogs: NotRequired[CloudWatchLogsInputConfigOutputTypeDef]


class DataSourceConfigTypeDef(TypedDict):
    cloudWatchLogs: NotRequired[CloudWatchLogsInputConfigTypeDef]


class OutputConfigTypeDef(TypedDict):
    cloudWatchConfig: CloudWatchOutputConfigTypeDef


ClusteringConfigUnionTypeDef = Union[ClusteringConfigTypeDef, ClusteringConfigOutputTypeDef]


class CodeBasedEvaluatorConfigTypeDef(TypedDict):
    lambdaConfig: NotRequired[LambdaEvaluatorConfigTypeDef]


class ListCodeInterpretersResponseTypeDef(TypedDict):
    codeInterpreterSummaries: list[CodeInterpreterSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class CodeTypeDef(TypedDict):
    s3: NotRequired[S3LocationTypeDef]


class RecordingConfigTypeDef(TypedDict):
    enabled: NotRequired[bool]
    s3Location: NotRequired[S3LocationTypeDef]


class ResourceLocationTypeDef(TypedDict):
    s3: NotRequired[S3LocationTypeDef]


class CredentialRotationConfigTypeDef(TypedDict):
    coinbaseCDP: NotRequired[CoinbaseCdpRotationTargetsTypeDef]


ComponentConfigurationUnionTypeDef = Union[
    ComponentConfigurationTypeDef, ComponentConfigurationOutputTypeDef
]


class TrafficSplitEntryOutputTypeDef(TypedDict):
    name: str
    weight: int
    configurationBundle: ConfigurationBundleReferenceTypeDef
    description: NotRequired[str]
    metadata: NotRequired[dict[str, str]]


class TrafficSplitEntryTypeDef(TypedDict):
    name: str
    weight: int
    configurationBundle: ConfigurationBundleReferenceTypeDef
    description: NotRequired[str]
    metadata: NotRequired[Mapping[str, str]]


class ListConfigurationBundlesResponseTypeDef(TypedDict):
    bundles: list[ConfigurationBundleSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class ConnectorConfigurationOutputTypeDef(TypedDict):
    name: str
    description: NotRequired[str]
    parameterValues: NotRequired[dict[str, Any]]
    parameterOverrides: NotRequired[list[ConnectorParameterOverrideTypeDef]]


class ConnectorConfigurationTypeDef(TypedDict):
    name: str
    description: NotRequired[str]
    parameterValues: NotRequired[Mapping[str, Any]]
    parameterOverrides: NotRequired[Sequence[ConnectorParameterOverrideTypeDef]]


ConsentPortalIdpConfigUnionTypeDef = Union[
    ConsentPortalIdpConfigTypeDef, ConsentPortalIdpConfigOutputTypeDef
]


class ConsentPortalSummaryTypeDef(TypedDict):
    sources: list[ConsentPortalSourceTypeDef]
    consentPortalArn: str
    consentPortalId: str
    createdAt: datetime
    name: str
    status: ConsentPortalStatusType
    updatedAt: datetime
    description: NotRequired[str]
    portalUrl: NotRequired[str]


class CreateConsentPortalResponseTypeDef(TypedDict):
    sources: list[ConsentPortalSourceTypeDef]
    consentPortalArn: str
    consentPortalId: str
    createdAt: datetime
    description: str
    executionRoleArn: str
    idpConfig: ConsentPortalIdpConfigOutputTypeDef
    name: str
    portalUrl: str
    status: ConsentPortalStatusType
    statusReason: str
    updatedAt: datetime
    ResponseMetadata: ResponseMetadataTypeDef


class GetConsentPortalResponseTypeDef(TypedDict):
    sources: list[ConsentPortalSourceTypeDef]
    consentPortalArn: str
    consentPortalId: str
    createdAt: datetime
    description: str
    executionRoleArn: str
    idpConfig: ConsentPortalIdpConfigOutputTypeDef
    name: str
    portalUrl: str
    status: ConsentPortalStatusType
    statusReason: str
    updatedAt: datetime
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateConsentPortalResponseTypeDef(TypedDict):
    sources: list[ConsentPortalSourceTypeDef]
    consentPortalArn: str
    consentPortalId: str
    createdAt: datetime
    description: str
    executionRoleArn: str
    idpConfig: ConsentPortalIdpConfigOutputTypeDef
    name: str
    portalUrl: str
    status: ConsentPortalStatusType
    statusReason: str
    updatedAt: datetime
    ResponseMetadata: ResponseMetadataTypeDef


class KinesisResourceOutputTypeDef(TypedDict):
    dataStreamArn: str
    contentConfigurations: list[ContentConfigurationTypeDef]


class KinesisResourceTypeDef(TypedDict):
    dataStreamArn: str
    contentConfigurations: Sequence[ContentConfigurationTypeDef]


class CreateAgentRuntimeResponseTypeDef(TypedDict):
    agentRuntimeArn: str
    workloadIdentityDetails: WorkloadIdentityDetailsTypeDef
    workloadIdentityTemplateArn: str
    agentRuntimeId: str
    agentRuntimeVersion: str
    createdAt: datetime
    status: AgentRuntimeStatusType
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateAgentRuntimeResponseTypeDef(TypedDict):
    agentRuntimeArn: str
    agentRuntimeId: str
    workloadIdentityDetails: WorkloadIdentityDetailsTypeDef
    workloadIdentityTemplateArn: str
    agentRuntimeVersion: str
    createdAt: datetime
    lastUpdatedAt: datetime
    status: AgentRuntimeStatusType
    ResponseMetadata: ResponseMetadataTypeDef


class UpdatePaymentManagerResponseTypeDef(TypedDict):
    paymentManagerArn: str
    paymentManagerId: str
    name: str
    authorizerType: PaymentsAuthorizerTypeType
    roleArn: str
    workloadIdentityDetails: WorkloadIdentityDetailsTypeDef
    lastUpdatedAt: datetime
    status: PaymentManagerStatusType
    kmsKeyArn: str
    ResponseMetadata: ResponseMetadataTypeDef


class VersionLineageMetadataTypeDef(TypedDict):
    parentVersionIds: NotRequired[list[str]]
    branchName: NotRequired[str]
    createdBy: NotRequired[VersionCreatedBySourceTypeDef]
    commitMessage: NotRequired[str]


class CreateHarnessEndpointResponseTypeDef(TypedDict):
    endpoint: HarnessEndpointTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class DeleteHarnessEndpointResponseTypeDef(TypedDict):
    endpoint: HarnessEndpointTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class GetHarnessEndpointResponseTypeDef(TypedDict):
    endpoint: HarnessEndpointTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class ListHarnessEndpointsResponseTypeDef(TypedDict):
    endpoints: list[HarnessEndpointTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class UpdateHarnessEndpointResponseTypeDef(TypedDict):
    endpoint: HarnessEndpointTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class OnlineEvaluationConfigSummaryTypeDef(TypedDict):
    onlineEvaluationConfigArn: str
    onlineEvaluationConfigId: str
    onlineEvaluationConfigName: str
    status: OnlineEvaluationConfigStatusType
    executionStatus: OnlineEvaluationExecutionStatusType
    createdAt: datetime
    updatedAt: datetime
    description: NotRequired[str]
    failureReason: NotRequired[str]
    insights: NotRequired[list[InsightTypeDef]]
    clusteringConfig: NotRequired[ClusteringConfigOutputTypeDef]


class HarnessRemoteMcpOutboundAuthOutputTypeDef(TypedDict):
    awsIam: NotRequired[IamCredentialProviderTypeDef]
    none: NotRequired[dict[str, Any]]


class HarnessRemoteMcpOutboundAuthTypeDef(TypedDict):
    awsIam: NotRequired[IamCredentialProviderTypeDef]
    none: NotRequired[Mapping[str, Any]]


class HarnessGatewayOutboundAuthOutputTypeDef(TypedDict):
    awsIam: NotRequired[dict[str, Any]]
    none: NotRequired[dict[str, Any]]
    oauth: NotRequired[OAuthCredentialProviderOutputTypeDef]


class CredentialProviderOutputTypeDef(TypedDict):
    oauthCredentialProvider: NotRequired[OAuthCredentialProviderOutputTypeDef]
    apiKeyCredentialProvider: NotRequired[ApiKeyCredentialProviderTypeDef]
    iamCredentialProvider: NotRequired[IamCredentialProviderTypeDef]
    svidCredentialProvider: NotRequired[SvidCredentialProviderOutputTypeDef]


class CredentialsProviderConfigurationTypeDef(TypedDict):
    coinbaseCDP: NotRequired[PaymentCredentialProviderConfigurationTypeDef]
    stripePrivy: NotRequired[PaymentCredentialProviderConfigurationTypeDef]
    stripe: NotRequired[PaymentCredentialProviderConfigurationTypeDef]
    payPal: NotRequired[PaymentCredentialProviderConfigurationTypeDef]
    amazonPay: NotRequired[PaymentCredentialProviderConfigurationTypeDef]
    awsBilling: NotRequired[AwsBillingConnectorConfigurationTypeDef]


class SummaryOverrideConfigurationInputTypeDef(TypedDict):
    consolidation: NotRequired[SummaryOverrideConsolidationConfigurationInputTypeDef]


class CustomConsolidationConfigurationInputTypeDef(TypedDict):
    semanticConsolidationOverride: NotRequired[
        SemanticOverrideConsolidationConfigurationInputTypeDef
    ]
    summaryConsolidationOverride: NotRequired[SummaryOverrideConsolidationConfigurationInputTypeDef]
    userPreferenceConsolidationOverride: NotRequired[
        UserPreferenceOverrideConsolidationConfigurationInputTypeDef
    ]
    episodicConsolidationOverride: NotRequired[
        EpisodicOverrideConsolidationConfigurationInputTypeDef
    ]


class CustomConsolidationConfigurationTypeDef(TypedDict):
    semanticConsolidationOverride: NotRequired[SemanticConsolidationOverrideTypeDef]
    summaryConsolidationOverride: NotRequired[SummaryConsolidationOverrideTypeDef]
    userPreferenceConsolidationOverride: NotRequired[UserPreferenceConsolidationOverrideTypeDef]
    episodicConsolidationOverride: NotRequired[EpisodicConsolidationOverrideTypeDef]


class UpdatedCustomDescriptorTypeDef(TypedDict):
    optionalValue: NotRequired[CustomDescriptorTypeDef]


class SemanticOverrideConfigurationInputTypeDef(TypedDict):
    extraction: NotRequired[SemanticOverrideExtractionConfigurationInputTypeDef]
    consolidation: NotRequired[SemanticOverrideConsolidationConfigurationInputTypeDef]


class CustomExtractionConfigurationInputTypeDef(TypedDict):
    semanticExtractionOverride: NotRequired[SemanticOverrideExtractionConfigurationInputTypeDef]
    userPreferenceExtractionOverride: NotRequired[
        UserPreferenceOverrideExtractionConfigurationInputTypeDef
    ]
    episodicExtractionOverride: NotRequired[EpisodicOverrideExtractionConfigurationInputTypeDef]


class UserPreferenceOverrideConfigurationInputTypeDef(TypedDict):
    extraction: NotRequired[UserPreferenceOverrideExtractionConfigurationInputTypeDef]
    consolidation: NotRequired[UserPreferenceOverrideConsolidationConfigurationInputTypeDef]


class CustomExtractionConfigurationTypeDef(TypedDict):
    semanticExtractionOverride: NotRequired[SemanticExtractionOverrideTypeDef]
    userPreferenceExtractionOverride: NotRequired[UserPreferenceExtractionOverrideTypeDef]
    episodicExtractionOverride: NotRequired[EpisodicExtractionOverrideTypeDef]


CustomTransformConfigurationTypeDef = TypedDict(
    "CustomTransformConfigurationTypeDef",
    {
        "lambda": NotRequired[LambdaTransformConfigurationTypeDef],
    },
)


class DataSourceTypeTypeDef(TypedDict):
    inlineExamples: NotRequired[InlineExamplesSourceTypeDef]
    s3Source: NotRequired[S3SourceTypeDef]


class DatasetSummaryTypeDef(TypedDict):
    datasetArn: str
    datasetId: str
    datasetName: str
    status: DatasetStatusType
    exampleCount: int
    createdAt: datetime
    updatedAt: datetime
    description: NotRequired[str]
    draftStatus: NotRequired[DraftStatusType]
    schemaType: NotRequired[DatasetSchemaTypeType]
    exampleCountByField: NotRequired[ExampleCountByFieldTypeDef]


class DatasetVersionSummaryTypeDef(TypedDict):
    datasetVersion: str
    exampleCount: int
    createdAt: datetime
    exampleCountByField: NotRequired[ExampleCountByFieldTypeDef]


class GetDatasetResponseTypeDef(TypedDict):
    datasetArn: str
    datasetId: str
    datasetVersion: str
    datasetName: str
    description: str
    status: DatasetStatusType
    draftStatus: DraftStatusType
    failureReason: str
    schemaType: DatasetSchemaTypeType
    kmsKeyArn: str
    exampleCount: int
    exampleCountByField: ExampleCountByFieldTypeDef
    downloadUrl: str
    downloadUrlExpiresAt: datetime
    createdAt: datetime
    updatedAt: datetime
    tags: dict[str, str]
    ResponseMetadata: ResponseMetadataTypeDef


class DimensionRatingScaleOutputTypeDef(TypedDict):
    numerical: NotRequired[list[NumericalScaleDefinitionTypeDef]]
    categorical: NotRequired[list[CategoricalScaleDefinitionTypeDef]]


class DimensionRatingScaleTypeDef(TypedDict):
    numerical: NotRequired[Sequence[NumericalScaleDefinitionTypeDef]]
    categorical: NotRequired[Sequence[CategoricalScaleDefinitionTypeDef]]


DomainOverrideUnionTypeDef = Union[DomainOverrideTypeDef, DomainOverrideOutputTypeDef]


class VolumeConfigurationTypeDef(TypedDict):
    ebsConfiguration: NotRequired[EbsVolumeConfigurationTypeDef]


class EphemeralBlockDeviceMappingTypeDef(TypedDict):
    deviceName: NotRequired[str]
    virtualName: NotRequired[str]
    ebs: NotRequired[EphemeralEBSVolumeConfigurationTypeDef]


class ListEvaluatorsResponseTypeDef(TypedDict):
    evaluators: list[EvaluatorSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class ListDatasetVersionsFilterTypeDef(TypedDict):
    exampleCountByField: NotRequired[Sequence[ExampleCountByFieldConditionTypeDef]]


class ListDatasetsFilterTypeDef(TypedDict):
    exampleCountByField: NotRequired[Sequence[ExampleCountByFieldConditionTypeDef]]


class ListDatasetExamplesFilterTypeDef(TypedDict):
    generationIds: NotRequired[Sequence[str]]
    exampleFields: NotRequired[Sequence[ExampleFieldConditionTypeDef]]


class FallbackTargetOutputTypeDef(TypedDict):
    targetName: str
    model: NotRequired[str]
    triggerOn: NotRequired[FallbackTriggersOutputTypeDef]
    firstByteTimeoutMilliseconds: NotRequired[int]


FallbackTriggersUnionTypeDef = Union[FallbackTriggersTypeDef, FallbackTriggersOutputTypeDef]


class FilesystemConfigurationTypeDef(TypedDict):
    sessionStorage: NotRequired[SessionStorageConfigurationTypeDef]
    s3FilesAccessPoint: NotRequired[S3FilesAccessPointConfigurationTypeDef]
    efsAccessPoint: NotRequired[EfsAccessPointConfigurationTypeDef]
    capacityProviderVolume: NotRequired[CapacityProviderVolumeConfigurationTypeDef]
    s3BucketMount: NotRequired[S3BucketMountConfigurationTypeDef]


FilterTypeDef = TypedDict(
    "FilterTypeDef",
    {
        "key": str,
        "operator": FilterOperatorType,
        "value": FilterValueTypeDef,
    },
)


class ListGatewaysResponseTypeDef(TypedDict):
    items: list[GatewaySummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class GetMemoryInputWaitTypeDef(TypedDict):
    memoryId: str
    view: NotRequired[MemoryViewType]
    WaiterConfig: NotRequired[WaiterConfigTypeDef]


class GetPolicyEngineRequestWaitExtraTypeDef(TypedDict):
    policyEngineId: str
    WaiterConfig: NotRequired[WaiterConfigTypeDef]


class GetPolicyEngineRequestWaitTypeDef(TypedDict):
    policyEngineId: str
    WaiterConfig: NotRequired[WaiterConfigTypeDef]


class GetPolicyGenerationRequestWaitTypeDef(TypedDict):
    policyGenerationId: str
    policyEngineId: str
    WaiterConfig: NotRequired[WaiterConfigTypeDef]


class GetPolicyRequestWaitExtraTypeDef(TypedDict):
    policyEngineId: str
    policyId: str
    WaiterConfig: NotRequired[WaiterConfigTypeDef]


class GetPolicyRequestWaitTypeDef(TypedDict):
    policyEngineId: str
    policyId: str
    WaiterConfig: NotRequired[WaiterConfigTypeDef]


class GetPolicyGenerationResponseTypeDef(TypedDict):
    policyEngineId: str
    policyGenerationId: str
    name: str
    policyGenerationArn: str
    resource: ResourceTypeDef
    createdAt: datetime
    updatedAt: datetime
    status: PolicyGenerationStatusType
    findings: str
    statusReasons: list[str]
    ResponseMetadata: ResponseMetadataTypeDef


class GetPolicyGenerationSummaryResponseTypeDef(TypedDict):
    policyEngineId: str
    policyGenerationId: str
    name: str
    policyGenerationArn: str
    resource: ResourceTypeDef
    createdAt: datetime
    updatedAt: datetime
    status: PolicyGenerationStatusType
    findings: str
    ResponseMetadata: ResponseMetadataTypeDef


class PolicyGenerationSummaryTypeDef(TypedDict):
    policyEngineId: str
    policyGenerationId: str
    name: str
    policyGenerationArn: str
    resource: ResourceTypeDef
    createdAt: datetime
    updatedAt: datetime
    status: PolicyGenerationStatusType
    findings: NotRequired[str]


class PolicyGenerationTypeDef(TypedDict):
    policyEngineId: str
    policyGenerationId: str
    name: str
    policyGenerationArn: str
    resource: ResourceTypeDef
    createdAt: datetime
    updatedAt: datetime
    status: PolicyGenerationStatusType
    statusReasons: list[str]
    findings: NotRequired[str]


class StartPolicyGenerationRequestTypeDef(TypedDict):
    policyEngineId: str
    resource: ResourceTypeDef
    content: ContentTypeDef
    name: str
    clientToken: NotRequired[str]


class StartPolicyGenerationResponseTypeDef(TypedDict):
    policyEngineId: str
    policyGenerationId: str
    name: str
    policyGenerationArn: str
    resource: ResourceTypeDef
    createdAt: datetime
    updatedAt: datetime
    status: PolicyGenerationStatusType
    findings: str
    statusReasons: list[str]
    ResponseMetadata: ResponseMetadataTypeDef


class GetTokenVaultResponseTypeDef(TypedDict):
    tokenVaultId: str
    kmsConfiguration: KmsConfigurationTypeDef
    lastModifiedDate: datetime
    ResponseMetadata: ResponseMetadataTypeDef


class ResetTokenVaultKeyMaterialResponseTypeDef(TypedDict):
    tokenVaultId: str
    kmsConfiguration: KmsConfigurationTypeDef
    lastModifiedDate: datetime
    ResponseMetadata: ResponseMetadataTypeDef


class SetTokenVaultCMKRequestTypeDef(TypedDict):
    kmsConfiguration: KmsConfigurationTypeDef
    tokenVaultId: NotRequired[str]


class SetTokenVaultCMKResponseTypeDef(TypedDict):
    tokenVaultId: str
    kmsConfiguration: KmsConfigurationTypeDef
    lastModifiedDate: datetime
    ResponseMetadata: ResponseMetadataTypeDef


class HarnessAgentCoreMemoryConfigurationOutputTypeDef(TypedDict):
    arn: str
    actorId: NotRequired[str]
    messagesCount: NotRequired[int]
    retrievalConfig: NotRequired[dict[str, HarnessAgentCoreMemoryRetrievalConfigTypeDef]]


class HarnessAgentCoreMemoryConfigurationTypeDef(TypedDict):
    arn: str
    actorId: NotRequired[str]
    messagesCount: NotRequired[int]
    retrievalConfig: NotRequired[Mapping[str, HarnessAgentCoreMemoryRetrievalConfigTypeDef]]


HarnessHookTargetTypeDef = TypedDict(
    "HarnessHookTargetTypeDef",
    {
        "lambda": NotRequired[HarnessHookLambdaTargetTypeDef],
        "sns": NotRequired[HarnessHookSnsTargetTypeDef],
        "eventBridge": NotRequired[HarnessHookEventBridgeTargetTypeDef],
    },
)
HarnessInlineFunctionConfigUnionTypeDef = Union[
    HarnessInlineFunctionConfigTypeDef, HarnessInlineFunctionConfigOutputTypeDef
]
HarnessManagedMemoryConfigurationUnionTypeDef = Union[
    HarnessManagedMemoryConfigurationTypeDef, HarnessManagedMemoryConfigurationOutputTypeDef
]


class HarnessModelConfigurationOutputTypeDef(TypedDict):
    bedrockModelConfig: NotRequired[HarnessBedrockModelConfigOutputTypeDef]
    openAiModelConfig: NotRequired[HarnessOpenAiModelConfigOutputTypeDef]
    geminiModelConfig: NotRequired[HarnessGeminiModelConfigOutputTypeDef]
    liteLlmModelConfig: NotRequired[HarnessLiteLlmModelConfigOutputTypeDef]


class HarnessModelConfigurationTypeDef(TypedDict):
    bedrockModelConfig: NotRequired[HarnessBedrockModelConfigTypeDef]
    openAiModelConfig: NotRequired[HarnessOpenAiModelConfigTypeDef]
    geminiModelConfig: NotRequired[HarnessGeminiModelConfigTypeDef]
    liteLlmModelConfig: NotRequired[HarnessLiteLlmModelConfigTypeDef]


HarnessSkillAwsSkillsSourceUnionTypeDef = Union[
    HarnessSkillAwsSkillsSourceTypeDef, HarnessSkillAwsSkillsSourceOutputTypeDef
]


class HarnessSkillGitSourceTypeDef(TypedDict):
    url: str
    path: NotRequired[str]
    auth: NotRequired[HarnessSkillGitAuthTypeDef]


class HarnessTruncationStrategyConfigurationTypeDef(TypedDict):
    slidingWindow: NotRequired[HarnessSlidingWindowConfigurationTypeDef]
    summarization: NotRequired[HarnessSummarizationConfigurationTypeDef]


class ListHarnessesResponseTypeDef(TypedDict):
    harnesses: list[HarnessSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class ListHarnessVersionsResponseTypeDef(TypedDict):
    harnessVersions: list[HarnessVersionSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class HttpConnectorTargetConfigurationOutputTypeDef(TypedDict):
    source: HttpConnectorSourceTypeDef
    parameters: NotRequired[dict[str, str]]


class HttpConnectorTargetConfigurationTypeDef(TypedDict):
    source: HttpConnectorSourceTypeDef
    parameters: NotRequired[Mapping[str, str]]


class LifecycleHookActionTypeDef(TypedDict):
    httpPost: NotRequired[HttpPostLifecycleHookActionTypeDef]


class MatchPrincipalEntryTypeDef(TypedDict):
    iamPrincipal: NotRequired[IamPrincipalTypeDef]


class InferenceConnectorTargetConfigurationTypeDef(TypedDict):
    source: InferenceConnectorSourceTypeDef


class InferenceOperationConfigurationOutputTypeDef(TypedDict):
    path: str
    providerPath: NotRequired[str]
    models: NotRequired[list[ModelEntryTypeDef]]


class InferenceOperationConfigurationTypeDef(TypedDict):
    path: str
    providerPath: NotRequired[str]
    models: NotRequired[Sequence[ModelEntryTypeDef]]


InterceptorConfigurationTypeDef = TypedDict(
    "InterceptorConfigurationTypeDef",
    {
        "lambda": NotRequired[LambdaInterceptorConfigurationTypeDef],
    },
)


class InterceptorPayloadFilterOutputTypeDef(TypedDict):
    exclude: list[InterceptorPayloadExclusionSelectorTypeDef]


class InterceptorPayloadFilterTypeDef(TypedDict):
    exclude: Sequence[InterceptorPayloadExclusionSelectorTypeDef]


class PrivateKeySourceTypeDef(TypedDict):
    kmsKeySource: NotRequired[KmsKeySourceTypeTypeDef]


class LimitEntryOutputTypeDef(TypedDict):
    dimensions: dict[str, str]
    requests: NotRequired[list[RateConfigTypeDef]]
    tokens: NotRequired[list[RateConfigTypeDef]]
    connections: NotRequired[list[RateConfigTypeDef]]


class LimitEntryTypeDef(TypedDict):
    dimensions: Mapping[str, str]
    requests: NotRequired[Sequence[RateConfigTypeDef]]
    tokens: NotRequired[Sequence[RateConfigTypeDef]]
    connections: NotRequired[Sequence[RateConfigTypeDef]]


class OperatingSystemConfigurationTypeDef(TypedDict):
    linux: NotRequired[LinuxOperatingSystemConfigurationTypeDef]


class ListAgentInsightStoresRequestPaginateTypeDef(TypedDict):
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListAgentRuntimeEndpointsRequestPaginateTypeDef(TypedDict):
    agentRuntimeId: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListAgentRuntimeVersionsByCapacityProviderInputPaginateTypeDef(TypedDict):
    capacityProviderId: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListAgentRuntimeVersionsRequestPaginateTypeDef(TypedDict):
    agentRuntimeId: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListAgentRuntimesRequestPaginateTypeDef(TypedDict):
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListApiKeyCredentialProvidersRequestPaginateTypeDef(TypedDict):
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListBrowserProfilesRequestPaginateTypeDef(TypedDict):
    name: NotRequired[str]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


ListBrowsersRequestPaginateTypeDef = TypedDict(
    "ListBrowsersRequestPaginateTypeDef",
    {
        "type": NotRequired[ResourceTypeType],
        "PaginationConfig": NotRequired[PaginatorConfigTypeDef],
    },
)


class ListCapacityProvidersInputPaginateTypeDef(TypedDict):
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


ListCodeInterpretersRequestPaginateTypeDef = TypedDict(
    "ListCodeInterpretersRequestPaginateTypeDef",
    {
        "type": NotRequired[ResourceTypeType],
        "PaginationConfig": NotRequired[PaginatorConfigTypeDef],
    },
)


class ListConfigurationBundlesRequestPaginateTypeDef(TypedDict):
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListConsentPortalsRequestPaginateTypeDef(TypedDict):
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListEvaluatorsRequestPaginateTypeDef(TypedDict):
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListGatewayRateLimitsRequestPaginateTypeDef(TypedDict):
    gatewayIdentifier: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListGatewayRulesRequestPaginateTypeDef(TypedDict):
    gatewayIdentifier: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListGatewayTargetsRequestPaginateTypeDef(TypedDict):
    gatewayIdentifier: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListGatewaysRequestPaginateTypeDef(TypedDict):
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListHarnessEndpointsRequestPaginateTypeDef(TypedDict):
    harnessId: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListHarnessVersionsRequestPaginateTypeDef(TypedDict):
    harnessId: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListHarnessesRequestPaginateTypeDef(TypedDict):
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListMemoriesInputPaginateTypeDef(TypedDict):
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListOauth2CredentialProvidersRequestPaginateTypeDef(TypedDict):
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListOnlineEvaluationConfigsRequestPaginateTypeDef(TypedDict):
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListPaymentConnectorsRequestPaginateTypeDef(TypedDict):
    paymentManagerId: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListPaymentCredentialProvidersRequestPaginateTypeDef(TypedDict):
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListPaymentManagersRequestPaginateTypeDef(TypedDict):
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListPoliciesRequestPaginateTypeDef(TypedDict):
    policyEngineId: str
    targetResourceScope: NotRequired[str]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListPolicyEngineSummariesRequestPaginateTypeDef(TypedDict):
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListPolicyEnginesRequestPaginateTypeDef(TypedDict):
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListPolicyGenerationAssetsRequestPaginateTypeDef(TypedDict):
    policyGenerationId: str
    policyEngineId: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListPolicyGenerationSummariesRequestPaginateTypeDef(TypedDict):
    policyEngineId: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListPolicyGenerationsRequestPaginateTypeDef(TypedDict):
    policyEngineId: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListPolicySummariesRequestPaginateTypeDef(TypedDict):
    policyEngineId: str
    targetResourceScope: NotRequired[str]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListRegistriesRequestPaginateTypeDef(TypedDict):
    status: NotRequired[RegistryStatusType]
    authorizerType: NotRequired[RegistryAuthorizerTypeType]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListRegistryRecordsRequestPaginateTypeDef(TypedDict):
    registryId: str
    name: NotRequired[str]
    status: NotRequired[RegistryRecordStatusType]
    descriptorType: NotRequired[DescriptorTypeType]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListWorkloadIdentitiesRequestPaginateTypeDef(TypedDict):
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


ListConfigurationBundleVersionsRequestPaginateTypeDef = TypedDict(
    "ListConfigurationBundleVersionsRequestPaginateTypeDef",
    {
        "bundleId": str,
        "filter": NotRequired[VersionFilterTypeDef],
        "PaginationConfig": NotRequired[PaginatorConfigTypeDef],
    },
)
ListConfigurationBundleVersionsRequestTypeDef = TypedDict(
    "ListConfigurationBundleVersionsRequestTypeDef",
    {
        "bundleId": str,
        "nextToken": NotRequired[str],
        "maxResults": NotRequired[int],
        "filter": NotRequired[VersionFilterTypeDef],
    },
)


class ListMemoriesOutputTypeDef(TypedDict):
    memories: list[MemorySummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class ListOauth2CredentialProvidersResponseTypeDef(TypedDict):
    credentialProviders: list[Oauth2CredentialProviderItemTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class ListPaymentConnectorsResponseTypeDef(TypedDict):
    paymentConnectors: list[PaymentConnectorSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class ListPaymentCredentialProvidersResponseTypeDef(TypedDict):
    credentialProviders: list[PaymentCredentialProviderItemTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class ListPaymentManagersResponseTypeDef(TypedDict):
    paymentManagers: list[PaymentManagerSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class ListPolicyEngineSummariesResponseTypeDef(TypedDict):
    policyEngines: list[PolicyEngineSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class ListPolicySummariesResponseTypeDef(TypedDict):
    policies: list[PolicySummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class ListRegistriesResponseTypeDef(TypedDict):
    registries: list[RegistrySummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class ListRegistryRecordsResponseTypeDef(TypedDict):
    registryRecords: list[RegistryRecordSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class ListWorkloadIdentitiesResponseTypeDef(TypedDict):
    workloadIdentities: list[WorkloadIdentityTypeTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class MCPGatewayConfigurationOutputTypeDef(TypedDict):
    supportedVersions: NotRequired[list[str]]
    instructions: NotRequired[str]
    searchType: NotRequired[Literal["SEMANTIC"]]
    sessionConfiguration: NotRequired[SessionConfigurationTypeDef]
    streamingConfiguration: NotRequired[StreamingConfigurationTypeDef]
    disableMcpListToolsPagination: NotRequired[bool]
    listingFailureMode: NotRequired[ListingFailureModeType]


class MCPGatewayConfigurationTypeDef(TypedDict):
    supportedVersions: NotRequired[Sequence[str]]
    instructions: NotRequired[str]
    searchType: NotRequired[Literal["SEMANTIC"]]
    sessionConfiguration: NotRequired[SessionConfigurationTypeDef]
    streamingConfiguration: NotRequired[StreamingConfigurationTypeDef]
    disableMcpListToolsPagination: NotRequired[bool]
    listingFailureMode: NotRequired[ListingFailureModeType]


ManagedVpcResourceUnionTypeDef = Union[ManagedVpcResourceTypeDef, ManagedVpcResourceOutputTypeDef]


class MatchModelsOutputTypeDef(TypedDict):
    anyOf: list[MatchModelEntryTypeDef]


class MatchModelsTypeDef(TypedDict):
    anyOf: Sequence[MatchModelEntryTypeDef]


MatchPathsUnionTypeDef = Union[MatchPathsTypeDef, MatchPathsOutputTypeDef]


class UpdatedServerDefinitionTypeDef(TypedDict):
    optionalValue: NotRequired[ServerDefinitionTypeDef]


class McpDescriptorTypeDef(TypedDict):
    server: NotRequired[ServerDefinitionTypeDef]
    tools: NotRequired[ToolsDefinitionTypeDef]


class UpdatedToolsDefinitionTypeDef(TypedDict):
    optionalValue: NotRequired[ToolsDefinitionTypeDef]


MetadataConfigurationUnionTypeDef = Union[
    MetadataConfigurationTypeDef, MetadataConfigurationOutputTypeDef
]


class ModelMappingTypeDef(TypedDict):
    providerPrefix: NotRequired[ProviderPrefixTypeDef]


class NamespaceKeyEntryOutputTypeDef(TypedDict):
    key: str
    validation: NotRequired[NamespaceKeyValidationOutputTypeDef]


NamespaceKeyValidationUnionTypeDef = Union[
    NamespaceKeyValidationTypeDef, NamespaceKeyValidationOutputTypeDef
]
OAuthCredentialProviderUnionTypeDef = Union[
    OAuthCredentialProviderTypeDef, OAuthCredentialProviderOutputTypeDef
]


class Oauth2DiscoveryOutputTypeDef(TypedDict):
    discoveryUrl: NotRequired[str]
    authorizationServerMetadata: NotRequired[Oauth2AuthorizationServerMetadataOutputTypeDef]


Oauth2AuthorizationServerMetadataUnionTypeDef = Union[
    Oauth2AuthorizationServerMetadataTypeDef, Oauth2AuthorizationServerMetadataOutputTypeDef
]


class OnBehalfOfTokenExchangeConfigTypeOutputTypeDef(TypedDict):
    grantType: OnBehalfOfTokenExchangeGrantTypeTypeType
    tokenExchangeGrantTypeConfig: NotRequired[TokenExchangeGrantTypeConfigTypeOutputTypeDef]
    onBehalfOfAuthenticationConfig: NotRequired[OnBehalfOfAuthenticationConfigTypeDef]


class OpenResponsesEvaluatorModelConfigTypeDef(TypedDict):
    modelId: str
    maxOutputTokens: NotRequired[int]
    temperature: NotRequired[float]
    topP: NotRequired[float]
    reasoning: NotRequired[ReasoningConfigurationTypeDef]
    promptCachingConfig: NotRequired[PromptCachingConfigurationTypeDef]


class PolicyDefinitionTypeDef(TypedDict):
    cedar: NotRequired[CedarPolicyTypeDef]
    policyGeneration: NotRequired[PolicyGenerationDetailsTypeDef]
    policy: NotRequired[PolicyStatementTypeDef]


class PolicyInformationProviderCredentialProviderOutputTypeDef(TypedDict):
    apiKey: NotRequired[PolicyInformationProviderApiKeyCredentialProviderTypeDef]
    iam: NotRequired[dict[str, Any]]


class PolicyInformationProviderCredentialProviderTypeDef(TypedDict):
    apiKey: NotRequired[PolicyInformationProviderApiKeyCredentialProviderTypeDef]
    iam: NotRequired[Mapping[str, Any]]


class PolicyInformationProviderMethodPaginatorTypeDef(TypedDict):
    inputType: PolicyInformationProviderParameterTypePaginatorTypeDef
    argumentTypes: list[PolicyInformationProviderParameterTypePaginatorTypeDef]
    outputType: PolicyInformationProviderParameterTypePaginatorTypeDef


class PolicyInformationProviderMethodTypeDef(TypedDict):
    inputType: PolicyInformationProviderParameterTypeTypeDef
    argumentTypes: list[PolicyInformationProviderParameterTypeTypeDef]
    outputType: PolicyInformationProviderParameterTypeTypeDef


class PrivateEndpointOutputTypeDef(TypedDict):
    selfManagedLatticeResource: NotRequired[SelfManagedLatticeResourceTypeDef]
    managedVpcResource: NotRequired[ManagedVpcResourceOutputTypeDef]


class RegistryRecordCredentialProviderUnionOutputTypeDef(TypedDict):
    oauthCredentialProvider: NotRequired[RegistryRecordOAuthCredentialProviderOutputTypeDef]
    iamCredentialProvider: NotRequired[RegistryRecordIamCredentialProviderTypeDef]


RegistryRecordOAuthCredentialProviderUnionTypeDef = Union[
    RegistryRecordOAuthCredentialProviderTypeDef, RegistryRecordOAuthCredentialProviderOutputTypeDef
]
RequestHeaderConfigurationUnionTypeDef = Union[
    RequestHeaderConfigurationTypeDef, RequestHeaderConfigurationOutputTypeDef
]


class ToolsFileSystemConfigurationTypeDef(TypedDict):
    s3FilesConfiguration: NotRequired[S3FilesConfigurationTypeDef]
    efsConfiguration: NotRequired[EfsConfigurationTypeDef]


class ToolDefinitionOutputTypeDef(TypedDict):
    name: str
    description: str
    inputSchema: SchemaDefinitionOutputTypeDef
    outputSchema: NotRequired[SchemaDefinitionOutputTypeDef]


class ToolDefinitionTypeDef(TypedDict):
    name: str
    description: str
    inputSchema: SchemaDefinitionTypeDef
    outputSchema: NotRequired[SchemaDefinitionTypeDef]


StringListValidationUnionTypeDef = Union[
    StringListValidationTypeDef, StringListValidationOutputTypeDef
]


class ValidationOutputTypeDef(TypedDict):
    stringValidation: NotRequired[StringValidationOutputTypeDef]
    stringListValidation: NotRequired[StringListValidationOutputTypeDef]
    numberValidation: NotRequired[NumberValidationTypeDef]


StringValidationUnionTypeDef = Union[StringValidationTypeDef, StringValidationOutputTypeDef]
SvidCredentialProviderUnionTypeDef = Union[
    SvidCredentialProviderTypeDef, SvidCredentialProviderOutputTypeDef
]


class TriggerConditionInputTypeDef(TypedDict):
    messageBasedTrigger: NotRequired[MessageBasedTriggerInputTypeDef]
    tokenBasedTrigger: NotRequired[TokenBasedTriggerInputTypeDef]
    timeBasedTrigger: NotRequired[TimeBasedTriggerInputTypeDef]


class TriggerConditionTypeDef(TypedDict):
    messageBasedTrigger: NotRequired[MessageBasedTriggerTypeDef]
    tokenBasedTrigger: NotRequired[TokenBasedTriggerTypeDef]
    timeBasedTrigger: NotRequired[TimeBasedTriggerTypeDef]


TokenExchangeGrantTypeConfigTypeUnionTypeDef = Union[
    TokenExchangeGrantTypeConfigTypeTypeDef, TokenExchangeGrantTypeConfigTypeOutputTypeDef
]


class UpdateCapacityProviderInputTypeDef(TypedDict):
    capacityProviderId: str
    description: NotRequired[UpdatedDescriptionTypeDef]
    clientToken: NotRequired[str]


class UpdatedA2aDescriptorTypeDef(TypedDict):
    optionalValue: NotRequired[A2aDescriptorTypeDef]


class ListAgentInsightStoresResponseTypeDef(TypedDict):
    agentInsightStores: list[AgentInsightStoreSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class UpdatedHarnessEnvironmentArtifactTypeDef(TypedDict):
    optionalValue: NotRequired[HarnessEnvironmentArtifactTypeDef]


class UpdatedAgentSkillsDescriptorFieldsTypeDef(TypedDict):
    skillMd: NotRequired[UpdatedSkillMdDefinitionTypeDef]
    skillDefinition: NotRequired[UpdatedSkillDefinitionTypeDef]


AllowedWorkloadConfigurationUnionTypeDef = Union[
    AllowedWorkloadConfigurationTypeDef, AllowedWorkloadConfigurationOutputTypeDef
]


class PaymentProviderConfigurationInputTypeDef(TypedDict):
    coinbaseCdpConfiguration: NotRequired[CoinbaseCdpConfigurationInputTypeDef]
    stripePrivyConfiguration: NotRequired[StripePrivyConfigurationInputTypeDef]
    stripeConfiguration: NotRequired[StripeConfigurationInputTypeDef]
    payPalConfiguration: NotRequired[PayPalConfigurationInputTypeDef]
    amazonPayConfiguration: NotRequired[AmazonPayConfigurationInputTypeDef]


class PaymentProviderConfigurationOutputTypeDef(TypedDict):
    coinbaseCdpConfiguration: NotRequired[CoinbaseCdpConfigurationOutputTypeDef]
    stripePrivyConfiguration: NotRequired[StripePrivyConfigurationOutputTypeDef]
    stripeConfiguration: NotRequired[StripeConfigurationOutputTypeDef]
    payPalConfiguration: NotRequired[PayPalConfigurationOutputTypeDef]
    amazonPayConfiguration: NotRequired[AmazonPayConfigurationOutputTypeDef]


class ApiGatewayTargetConfigurationOutputTypeDef(TypedDict):
    restApiId: str
    stage: str
    apiGatewayToolConfiguration: ApiGatewayToolConfigurationOutputTypeDef


class ApiGatewayTargetConfigurationTypeDef(TypedDict):
    restApiId: str
    stage: str
    apiGatewayToolConfiguration: ApiGatewayToolConfigurationTypeDef


class HttpApiSchemaConfigurationTypeDef(TypedDict):
    source: ApiSchemaConfigurationTypeDef


class McpServerTargetConfigurationTypeDef(TypedDict):
    endpoint: str
    mcpToolSchema: NotRequired[McpToolSchemaConfigurationTypeDef]
    listingMode: NotRequired[ListingModeType]
    resourcePriority: NotRequired[int]


class TargetSummaryTypeDef(TypedDict):
    targetId: str
    name: str
    status: TargetStatusType
    createdAt: datetime
    updatedAt: datetime
    description: NotRequired[str]
    resourcePriority: NotRequired[int]
    lastSynchronizedAt: NotRequired[datetime]
    authorizationData: NotRequired[AuthorizationDataTypeDef]
    targetType: NotRequired[TargetTypeType]
    listingMode: NotRequired[ListingModeType]


class CustomClaimValidationTypeOutputTypeDef(TypedDict):
    inboundTokenClaimName: str
    inboundTokenClaimValueType: InboundTokenClaimValueTypeType
    authorizingClaimMatchValue: AuthorizingClaimMatchValueTypeOutputTypeDef


BrowserNetworkConfigurationUnionTypeDef = Union[
    BrowserNetworkConfigurationTypeDef, BrowserNetworkConfigurationOutputTypeDef
]
CodeInterpreterNetworkConfigurationUnionTypeDef = Union[
    CodeInterpreterNetworkConfigurationTypeDef, CodeInterpreterNetworkConfigurationOutputTypeDef
]


class NetworkConfigurationTypeDef(TypedDict):
    networkMode: NetworkModeType
    networkModeConfig: NotRequired[VpcConfigUnionTypeDef]


class CertificateTypeDef(TypedDict):
    location: CertificateLocationTypeDef


class AuthorizingClaimMatchValueTypeTypeDef(TypedDict):
    claimMatchValue: ClaimMatchValueTypeUnionTypeDef
    claimMatchOperator: ClaimMatchOperatorTypeType


DataSourceConfigUnionTypeDef = Union[DataSourceConfigTypeDef, DataSourceConfigOutputTypeDef]


class CreateOnlineEvaluationConfigResponseTypeDef(TypedDict):
    onlineEvaluationConfigArn: str
    onlineEvaluationConfigId: str
    createdAt: datetime
    outputConfig: OutputConfigTypeDef
    status: OnlineEvaluationConfigStatusType
    executionStatus: OnlineEvaluationExecutionStatusType
    failureReason: str
    ResponseMetadata: ResponseMetadataTypeDef


class CodeConfigurationOutputTypeDef(TypedDict):
    code: CodeTypeDef
    runtime: AgentManagedRuntimeTypeType
    entryPoint: list[str]


class CodeConfigurationTypeDef(TypedDict):
    code: CodeTypeDef
    runtime: AgentManagedRuntimeTypeType
    entryPoint: Sequence[str]


BrowserEnterprisePolicyTypeDef = TypedDict(
    "BrowserEnterprisePolicyTypeDef",
    {
        "location": ResourceLocationTypeDef,
        "type": NotRequired[BrowserEnterprisePolicyTypeType],
    },
)


class RotatePaymentConnectorCredentialsRequestTypeDef(TypedDict):
    paymentManagerId: str
    paymentConnectorId: str
    credentialsToRotate: CredentialRotationConfigTypeDef
    clientToken: NotRequired[str]


class CreateConfigurationBundleRequestTypeDef(TypedDict):
    bundleName: str
    components: Mapping[str, ComponentConfigurationUnionTypeDef]
    clientToken: NotRequired[str]
    description: NotRequired[str]
    branchName: NotRequired[str]
    commitMessage: NotRequired[str]
    createdBy: NotRequired[VersionCreatedBySourceTypeDef]
    kmsKeyArn: NotRequired[str]
    tags: NotRequired[Mapping[str, str]]


class UpdateConfigurationBundleRequestTypeDef(TypedDict):
    bundleId: str
    parentVersionIds: Sequence[str]
    commitMessage: str
    clientToken: NotRequired[str]
    bundleName: NotRequired[str]
    description: NotRequired[str]
    components: NotRequired[Mapping[str, ComponentConfigurationUnionTypeDef]]
    branchName: NotRequired[str]
    createdBy: NotRequired[VersionCreatedBySourceTypeDef]
    kmsKeyArn: NotRequired[str]


class WeightedOverrideOutputTypeDef(TypedDict):
    trafficSplit: list[TrafficSplitEntryOutputTypeDef]


TrafficSplitEntryUnionTypeDef = Union[TrafficSplitEntryTypeDef, TrafficSplitEntryOutputTypeDef]


class ConnectorTargetConfigurationOutputTypeDef(TypedDict):
    source: ConnectorSourceTypeDef
    enabled: NotRequired[list[str]]
    configurations: NotRequired[list[ConnectorConfigurationOutputTypeDef]]


class ConnectorTargetConfigurationTypeDef(TypedDict):
    source: ConnectorSourceTypeDef
    enabled: NotRequired[Sequence[str]]
    configurations: NotRequired[Sequence[ConnectorConfigurationTypeDef]]


class CreateConsentPortalRequestTypeDef(TypedDict):
    executionRoleArn: str
    idpConfig: ConsentPortalIdpConfigUnionTypeDef
    name: str
    sources: Sequence[ConsentPortalSourceTypeDef]
    description: NotRequired[str]
    tags: NotRequired[Mapping[str, str]]


class UpdateConsentPortalRequestTypeDef(TypedDict):
    consentPortalIdentifier: str
    executionRoleArn: NotRequired[str]
    idpConfig: NotRequired[ConsentPortalIdpConfigUnionTypeDef]
    description: NotRequired[str]


class ListConsentPortalsResponseTypeDef(TypedDict):
    consentPortals: list[ConsentPortalSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class StreamDeliveryResourceOutputTypeDef(TypedDict):
    kinesis: NotRequired[KinesisResourceOutputTypeDef]


class StreamDeliveryResourceTypeDef(TypedDict):
    kinesis: NotRequired[KinesisResourceTypeDef]


class ConfigurationBundleVersionSummaryTypeDef(TypedDict):
    bundleArn: str
    bundleId: str
    versionId: str
    versionCreatedAt: datetime
    lineageMetadata: NotRequired[VersionLineageMetadataTypeDef]


class GetConfigurationBundleResponseTypeDef(TypedDict):
    bundleArn: str
    bundleId: str
    bundleName: str
    description: str
    versionId: str
    components: dict[str, ComponentConfigurationOutputTypeDef]
    lineageMetadata: VersionLineageMetadataTypeDef
    createdAt: datetime
    updatedAt: datetime
    kmsKeyArn: str
    ResponseMetadata: ResponseMetadataTypeDef


class GetConfigurationBundleVersionResponseTypeDef(TypedDict):
    bundleArn: str
    bundleId: str
    bundleName: str
    description: str
    versionId: str
    components: dict[str, ComponentConfigurationOutputTypeDef]
    lineageMetadata: VersionLineageMetadataTypeDef
    createdAt: datetime
    versionCreatedAt: datetime
    kmsKeyArn: str
    ResponseMetadata: ResponseMetadataTypeDef


class ListOnlineEvaluationConfigsResponseTypeDef(TypedDict):
    onlineEvaluationConfigs: list[OnlineEvaluationConfigSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class HarnessRemoteMcpConfigOutputTypeDef(TypedDict):
    url: str
    headers: NotRequired[dict[str, str]]
    outboundAuth: NotRequired[HarnessRemoteMcpOutboundAuthOutputTypeDef]


HarnessRemoteMcpOutboundAuthUnionTypeDef = Union[
    HarnessRemoteMcpOutboundAuthTypeDef, HarnessRemoteMcpOutboundAuthOutputTypeDef
]


class HarnessAgentCoreGatewayConfigOutputTypeDef(TypedDict):
    gatewayArn: str
    outboundAuth: NotRequired[HarnessGatewayOutboundAuthOutputTypeDef]


class CredentialProviderConfigurationOutputTypeDef(TypedDict):
    credentialProviderType: CredentialProviderTypeType
    credentialProvider: NotRequired[CredentialProviderOutputTypeDef]


CreatePaymentConnectorRequestTypeDef = TypedDict(
    "CreatePaymentConnectorRequestTypeDef",
    {
        "paymentManagerId": str,
        "name": str,
        "type": PaymentConnectorTypeType,
        "description": NotRequired[str],
        "credentialProviderConfigurations": NotRequired[
            Sequence[CredentialsProviderConfigurationTypeDef]
        ],
        "provisionMode": NotRequired[PaymentConnectorProvisionModeType],
        "clientToken": NotRequired[str],
    },
)
CreatePaymentConnectorResponseTypeDef = TypedDict(
    "CreatePaymentConnectorResponseTypeDef",
    {
        "paymentConnectorId": str,
        "paymentManagerId": str,
        "name": str,
        "type": PaymentConnectorTypeType,
        "credentialProviderConfigurations": list[CredentialsProviderConfigurationTypeDef],
        "createdAt": datetime,
        "status": PaymentConnectorStatusType,
        "authorizationUrl": str,
        "ResponseMetadata": ResponseMetadataTypeDef,
    },
)
GetPaymentConnectorResponseTypeDef = TypedDict(
    "GetPaymentConnectorResponseTypeDef",
    {
        "paymentConnectorId": str,
        "name": str,
        "description": str,
        "type": PaymentConnectorTypeType,
        "provisionMode": PaymentConnectorProvisionModeType,
        "credentialProviderConfigurations": list[CredentialsProviderConfigurationTypeDef],
        "createdAt": datetime,
        "lastUpdatedAt": datetime,
        "status": PaymentConnectorStatusType,
        "authorizationUrl": str,
        "credentialsUpdatedAt": datetime,
        "ResponseMetadata": ResponseMetadataTypeDef,
    },
)
UpdatePaymentConnectorRequestTypeDef = TypedDict(
    "UpdatePaymentConnectorRequestTypeDef",
    {
        "paymentManagerId": str,
        "paymentConnectorId": str,
        "description": NotRequired[str],
        "type": NotRequired[PaymentConnectorTypeType],
        "credentialProviderConfigurations": NotRequired[
            Sequence[CredentialsProviderConfigurationTypeDef]
        ],
        "clientToken": NotRequired[str],
    },
)
UpdatePaymentConnectorResponseTypeDef = TypedDict(
    "UpdatePaymentConnectorResponseTypeDef",
    {
        "paymentConnectorId": str,
        "paymentManagerId": str,
        "name": str,
        "type": PaymentConnectorTypeType,
        "credentialProviderConfigurations": list[CredentialsProviderConfigurationTypeDef],
        "lastUpdatedAt": datetime,
        "status": PaymentConnectorStatusType,
        "authorizationUrl": str,
        "ResponseMetadata": ResponseMetadataTypeDef,
    },
)


class ModifyConsolidationConfigurationTypeDef(TypedDict):
    customConsolidationConfiguration: NotRequired[CustomConsolidationConfigurationInputTypeDef]


class ConsolidationConfigurationTypeDef(TypedDict):
    customConsolidationConfiguration: NotRequired[CustomConsolidationConfigurationTypeDef]


class ModifyExtractionConfigurationTypeDef(TypedDict):
    customExtractionConfiguration: NotRequired[CustomExtractionConfigurationInputTypeDef]


class ExtractionConfigurationTypeDef(TypedDict):
    customExtractionConfiguration: NotRequired[CustomExtractionConfigurationTypeDef]


class AddDatasetExamplesRequestTypeDef(TypedDict):
    datasetId: str
    source: DataSourceTypeTypeDef
    clientToken: NotRequired[str]


class CreateDatasetRequestTypeDef(TypedDict):
    datasetName: str
    clientToken: NotRequired[str]
    description: NotRequired[str]
    source: NotRequired[DataSourceTypeTypeDef]
    schemaType: NotRequired[DatasetSchemaTypeType]
    kmsKeyArn: NotRequired[str]
    tags: NotRequired[Mapping[str, str]]


class ListDatasetsResponseTypeDef(TypedDict):
    datasets: list[DatasetSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class ListDatasetVersionsResponseTypeDef(TypedDict):
    versions: list[DatasetVersionSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class EvaluationDimensionOutputTypeDef(TypedDict):
    dimensionName: str
    dimensionInstruction: str
    dimensionRatingScale: DimensionRatingScaleOutputTypeDef


class EvaluationDimensionTypeDef(TypedDict):
    dimensionName: str
    dimensionInstruction: str
    dimensionRatingScale: DimensionRatingScaleTypeDef


class LaunchParametersOutputTypeDef(TypedDict):
    operatingSystem: OperatingSystemType
    instanceRequirements: InstanceRequirementsOutputTypeDef
    ephemeralVolumes: NotRequired[list[EphemeralBlockDeviceMappingTypeDef]]
    monitoring: NotRequired[MonitoringType]
    licenseSpecifications: NotRequired[list[LicenseSpecificationTypeDef]]
    capacityReservationSpecification: NotRequired[CapacityReservationSpecificationTypeDef]
    sshKeyName: NotRequired[str]
    instanceProfileArn: NotRequired[str]
    propagatedTags: NotRequired[dict[str, str]]
    cpuOptions: NotRequired[CpuOptionsTypeDef]


class LaunchParametersTypeDef(TypedDict):
    operatingSystem: OperatingSystemType
    instanceRequirements: InstanceRequirementsTypeDef
    ephemeralVolumes: NotRequired[Sequence[EphemeralBlockDeviceMappingTypeDef]]
    monitoring: NotRequired[MonitoringType]
    licenseSpecifications: NotRequired[Sequence[LicenseSpecificationTypeDef]]
    capacityReservationSpecification: NotRequired[CapacityReservationSpecificationTypeDef]
    sshKeyName: NotRequired[str]
    instanceProfileArn: NotRequired[str]
    propagatedTags: NotRequired[Mapping[str, str]]
    cpuOptions: NotRequired[CpuOptionsTypeDef]


ListDatasetVersionsRequestPaginateTypeDef = TypedDict(
    "ListDatasetVersionsRequestPaginateTypeDef",
    {
        "datasetId": str,
        "filter": NotRequired[ListDatasetVersionsFilterTypeDef],
        "PaginationConfig": NotRequired[PaginatorConfigTypeDef],
    },
)
ListDatasetVersionsRequestTypeDef = TypedDict(
    "ListDatasetVersionsRequestTypeDef",
    {
        "datasetId": str,
        "filter": NotRequired[ListDatasetVersionsFilterTypeDef],
        "nextToken": NotRequired[str],
        "maxResults": NotRequired[int],
    },
)
ListDatasetsRequestPaginateTypeDef = TypedDict(
    "ListDatasetsRequestPaginateTypeDef",
    {
        "filter": NotRequired[ListDatasetsFilterTypeDef],
        "PaginationConfig": NotRequired[PaginatorConfigTypeDef],
    },
)
ListDatasetsRequestTypeDef = TypedDict(
    "ListDatasetsRequestTypeDef",
    {
        "filter": NotRequired[ListDatasetsFilterTypeDef],
        "nextToken": NotRequired[str],
        "maxResults": NotRequired[int],
    },
)
ListDatasetExamplesRequestPaginateTypeDef = TypedDict(
    "ListDatasetExamplesRequestPaginateTypeDef",
    {
        "datasetId": str,
        "datasetVersion": NotRequired[str],
        "filter": NotRequired[ListDatasetExamplesFilterTypeDef],
        "PaginationConfig": NotRequired[PaginatorConfigTypeDef],
    },
)
ListDatasetExamplesRequestTypeDef = TypedDict(
    "ListDatasetExamplesRequestTypeDef",
    {
        "datasetId": str,
        "datasetVersion": NotRequired[str],
        "filter": NotRequired[ListDatasetExamplesFilterTypeDef],
        "maxResults": NotRequired[int],
        "nextToken": NotRequired[str],
    },
)


class FallbackOutputTypeDef(TypedDict):
    targetFallback: list[FallbackTargetOutputTypeDef]
    triggerOn: NotRequired[FallbackTriggersOutputTypeDef]
    firstByteTimeoutMilliseconds: NotRequired[int]
    circuitBreaker: NotRequired[CircuitBreakerConfigurationTypeDef]


class FallbackTargetTypeDef(TypedDict):
    targetName: str
    model: NotRequired[str]
    triggerOn: NotRequired[FallbackTriggersUnionTypeDef]
    firstByteTimeoutMilliseconds: NotRequired[int]


class HarnessAgentCoreRuntimeEnvironmentTypeDef(TypedDict):
    agentRuntimeArn: str
    agentRuntimeName: str
    agentRuntimeId: str
    lifecycleConfiguration: LifecycleConfigurationTypeDef
    networkConfiguration: NetworkConfigurationOutputTypeDef
    filesystemConfigurations: NotRequired[list[FilesystemConfigurationTypeDef]]


class RuleOutputTypeDef(TypedDict):
    samplingConfig: SamplingConfigTypeDef
    filters: NotRequired[list[FilterTypeDef]]
    sessionConfig: NotRequired[SessionConfigTypeDef]


class RuleTypeDef(TypedDict):
    samplingConfig: SamplingConfigTypeDef
    filters: NotRequired[Sequence[FilterTypeDef]]
    sessionConfig: NotRequired[SessionConfigTypeDef]


class ListPolicyGenerationSummariesResponseTypeDef(TypedDict):
    policyGenerations: list[PolicyGenerationSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class ListPolicyGenerationsResponseTypeDef(TypedDict):
    policyGenerations: list[PolicyGenerationTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class HarnessMemoryConfigurationOutputTypeDef(TypedDict):
    agentCoreMemoryConfiguration: NotRequired[HarnessAgentCoreMemoryConfigurationOutputTypeDef]
    managedMemoryConfiguration: NotRequired[HarnessManagedMemoryConfigurationOutputTypeDef]
    disabled: NotRequired[dict[str, Any]]


HarnessAgentCoreMemoryConfigurationUnionTypeDef = Union[
    HarnessAgentCoreMemoryConfigurationTypeDef, HarnessAgentCoreMemoryConfigurationOutputTypeDef
]


class HarnessAfterInvocationHookTypeDef(TypedDict):
    name: str
    target: HarnessHookTargetTypeDef


class HarnessAfterToolCallHookTypeDef(TypedDict):
    name: str
    target: HarnessHookTargetTypeDef


class HarnessBeforeInvocationHookTypeDef(TypedDict):
    name: str
    target: HarnessHookTargetTypeDef


class HarnessBeforeToolCallHookTypeDef(TypedDict):
    name: str
    target: HarnessHookTargetTypeDef


HarnessModelConfigurationUnionTypeDef = Union[
    HarnessModelConfigurationTypeDef, HarnessModelConfigurationOutputTypeDef
]


class HarnessSkillOutputTypeDef(TypedDict):
    path: NotRequired[str]
    s3: NotRequired[HarnessSkillS3SourceTypeDef]
    git: NotRequired[HarnessSkillGitSourceTypeDef]
    awsSkills: NotRequired[HarnessSkillAwsSkillsSourceOutputTypeDef]


class HarnessSkillTypeDef(TypedDict):
    path: NotRequired[str]
    s3: NotRequired[HarnessSkillS3SourceTypeDef]
    git: NotRequired[HarnessSkillGitSourceTypeDef]
    awsSkills: NotRequired[HarnessSkillAwsSkillsSourceUnionTypeDef]


class HarnessTruncationConfigurationTypeDef(TypedDict):
    strategy: HarnessTruncationStrategyType
    config: NotRequired[HarnessTruncationStrategyConfigurationTypeDef]


class LifecycleHookTypeDef(TypedDict):
    action: LifecycleHookActionTypeDef


class MatchPrincipalsOutputTypeDef(TypedDict):
    anyOf: list[MatchPrincipalEntryTypeDef]


class MatchPrincipalsTypeDef(TypedDict):
    anyOf: Sequence[MatchPrincipalEntryTypeDef]


class InterceptorInputConfigurationOutputTypeDef(TypedDict):
    passRequestHeaders: bool
    payloadFilter: NotRequired[InterceptorPayloadFilterOutputTypeDef]


InterceptorPayloadFilterUnionTypeDef = Union[
    InterceptorPayloadFilterTypeDef, InterceptorPayloadFilterOutputTypeDef
]


class PrivateKeyJwtConfigOutputTypeDef(TypedDict):
    privateKeySource: NotRequired[PrivateKeySourceTypeDef]
    signingAlgorithm: NotRequired[SigningAlgorithmType]
    additionalHeaderClaims: NotRequired[dict[str, str]]
    additionalPayloadClaims: NotRequired[dict[str, str]]


class PrivateKeyJwtConfigTypeDef(TypedDict):
    privateKeySource: NotRequired[PrivateKeySourceTypeDef]
    signingAlgorithm: NotRequired[SigningAlgorithmType]
    additionalHeaderClaims: NotRequired[Mapping[str, str]]
    additionalPayloadClaims: NotRequired[Mapping[str, str]]


class CreateGatewayRateLimitResponseTypeDef(TypedDict):
    rateLimitId: str
    gatewayIdentifier: str
    description: str
    dimensionKeys: list[str]
    entries: list[LimitEntryOutputTypeDef]
    status: GatewayRateLimitStatusType
    createdAt: datetime
    updatedAt: datetime
    ResponseMetadata: ResponseMetadataTypeDef


class GatewayRateLimitDetailTypeDef(TypedDict):
    rateLimitId: str
    gatewayIdentifier: str
    dimensionKeys: list[str]
    entries: list[LimitEntryOutputTypeDef]
    status: GatewayRateLimitStatusType
    createdAt: datetime
    updatedAt: datetime
    description: NotRequired[str]


class GetGatewayRateLimitResponseTypeDef(TypedDict):
    rateLimitId: str
    gatewayIdentifier: str
    description: str
    dimensionKeys: list[str]
    entries: list[LimitEntryOutputTypeDef]
    status: GatewayRateLimitStatusType
    createdAt: datetime
    updatedAt: datetime
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateGatewayRateLimitResponseTypeDef(TypedDict):
    rateLimitId: str
    gatewayIdentifier: str
    description: str
    dimensionKeys: list[str]
    entries: list[LimitEntryOutputTypeDef]
    status: GatewayRateLimitStatusType
    createdAt: datetime
    updatedAt: datetime
    ResponseMetadata: ResponseMetadataTypeDef


LimitEntryUnionTypeDef = Union[LimitEntryTypeDef, LimitEntryOutputTypeDef]


class CapacityProviderConfigurationTypeDef(TypedDict):
    capacityProviderArn: str
    operatingSystemConfiguration: NotRequired[OperatingSystemConfigurationTypeDef]


class GatewayProtocolConfigurationOutputTypeDef(TypedDict):
    mcp: NotRequired[MCPGatewayConfigurationOutputTypeDef]


class GatewayProtocolConfigurationTypeDef(TypedDict):
    mcp: NotRequired[MCPGatewayConfigurationTypeDef]


class PrivateEndpointTypeDef(TypedDict):
    selfManagedLatticeResource: NotRequired[SelfManagedLatticeResourceTypeDef]
    managedVpcResource: NotRequired[ManagedVpcResourceUnionTypeDef]


MatchModelsUnionTypeDef = Union[MatchModelsTypeDef, MatchModelsOutputTypeDef]


class DescriptorsTypeDef(TypedDict):
    mcp: NotRequired[McpDescriptorTypeDef]
    a2a: NotRequired[A2aDescriptorTypeDef]
    custom: NotRequired[CustomDescriptorTypeDef]
    agentSkills: NotRequired[AgentSkillsDescriptorTypeDef]


class UpdatedMcpDescriptorFieldsTypeDef(TypedDict):
    server: NotRequired[UpdatedServerDefinitionTypeDef]
    tools: NotRequired[UpdatedToolsDefinitionTypeDef]


class InferenceProviderTargetConfigurationOutputTypeDef(TypedDict):
    endpoint: str
    modelMapping: NotRequired[ModelMappingTypeDef]
    operations: NotRequired[list[InferenceOperationConfigurationOutputTypeDef]]


class InferenceProviderTargetConfigurationTypeDef(TypedDict):
    endpoint: str
    modelMapping: NotRequired[ModelMappingTypeDef]
    operations: NotRequired[Sequence[InferenceOperationConfigurationTypeDef]]


class NamespaceKeyEntryTypeDef(TypedDict):
    key: str
    validation: NotRequired[NamespaceKeyValidationUnionTypeDef]


class HarnessGatewayOutboundAuthTypeDef(TypedDict):
    awsIam: NotRequired[Mapping[str, Any]]
    none: NotRequired[Mapping[str, Any]]
    oauth: NotRequired[OAuthCredentialProviderUnionTypeDef]


class AtlassianOauth2ProviderConfigOutputTypeDef(TypedDict):
    oauthDiscovery: Oauth2DiscoveryOutputTypeDef
    clientId: NotRequired[str]


class GithubOauth2ProviderConfigOutputTypeDef(TypedDict):
    oauthDiscovery: Oauth2DiscoveryOutputTypeDef
    clientId: NotRequired[str]


class GoogleOauth2ProviderConfigOutputTypeDef(TypedDict):
    oauthDiscovery: Oauth2DiscoveryOutputTypeDef
    clientId: NotRequired[str]


class IncludedOauth2ProviderConfigOutputTypeDef(TypedDict):
    oauthDiscovery: Oauth2DiscoveryOutputTypeDef
    clientId: NotRequired[str]


class LinkedinOauth2ProviderConfigOutputTypeDef(TypedDict):
    oauthDiscovery: Oauth2DiscoveryOutputTypeDef
    clientId: NotRequired[str]


class MicrosoftOauth2ProviderConfigOutputTypeDef(TypedDict):
    oauthDiscovery: Oauth2DiscoveryOutputTypeDef
    clientId: NotRequired[str]


class SalesforceOauth2ProviderConfigOutputTypeDef(TypedDict):
    oauthDiscovery: Oauth2DiscoveryOutputTypeDef
    clientId: NotRequired[str]


class SlackOauth2ProviderConfigOutputTypeDef(TypedDict):
    oauthDiscovery: Oauth2DiscoveryOutputTypeDef
    clientId: NotRequired[str]


class Oauth2DiscoveryTypeDef(TypedDict):
    discoveryUrl: NotRequired[str]
    authorizationServerMetadata: NotRequired[Oauth2AuthorizationServerMetadataUnionTypeDef]


class EvaluatorModelConfigOutputTypeDef(TypedDict):
    bedrockEvaluatorModelConfig: NotRequired[BedrockEvaluatorModelConfigOutputTypeDef]
    responsesEvaluatorModelConfig: NotRequired[OpenResponsesEvaluatorModelConfigTypeDef]


class EvaluatorModelConfigTypeDef(TypedDict):
    bedrockEvaluatorModelConfig: NotRequired[BedrockEvaluatorModelConfigTypeDef]
    responsesEvaluatorModelConfig: NotRequired[OpenResponsesEvaluatorModelConfigTypeDef]


class CreatePolicyRequestTypeDef(TypedDict):
    name: str
    definition: PolicyDefinitionTypeDef
    policyEngineId: str
    description: NotRequired[str]
    validationMode: NotRequired[PolicyValidationModeType]
    enforcementMode: NotRequired[EnforcementModeType]
    clientToken: NotRequired[str]


class CreatePolicyResponseTypeDef(TypedDict):
    policyId: str
    name: str
    policyEngineId: str
    createdAt: datetime
    updatedAt: datetime
    policyArn: str
    status: PolicyStatusType
    enforcementMode: EnforcementModeType
    definition: PolicyDefinitionTypeDef
    description: str
    statusReasons: list[str]
    ResponseMetadata: ResponseMetadataTypeDef


class DeletePolicyResponseTypeDef(TypedDict):
    policyId: str
    name: str
    policyEngineId: str
    createdAt: datetime
    updatedAt: datetime
    policyArn: str
    status: PolicyStatusType
    enforcementMode: EnforcementModeType
    definition: PolicyDefinitionTypeDef
    description: str
    statusReasons: list[str]
    ResponseMetadata: ResponseMetadataTypeDef


class GetPolicyResponseTypeDef(TypedDict):
    policyId: str
    name: str
    policyEngineId: str
    createdAt: datetime
    updatedAt: datetime
    policyArn: str
    status: PolicyStatusType
    enforcementMode: EnforcementModeType
    definition: PolicyDefinitionTypeDef
    description: str
    statusReasons: list[str]
    ResponseMetadata: ResponseMetadataTypeDef


class PolicyGenerationAssetTypeDef(TypedDict):
    policyGenerationAssetId: str
    rawTextFragment: str
    findings: list[FindingTypeDef]
    definition: NotRequired[PolicyDefinitionTypeDef]


class PolicyTypeDef(TypedDict):
    policyId: str
    name: str
    policyEngineId: str
    createdAt: datetime
    updatedAt: datetime
    policyArn: str
    status: PolicyStatusType
    definition: PolicyDefinitionTypeDef
    statusReasons: list[str]
    enforcementMode: NotRequired[EnforcementModeType]
    description: NotRequired[str]


class UpdatePolicyRequestTypeDef(TypedDict):
    policyEngineId: str
    policyId: str
    description: NotRequired[UpdatedDescriptionTypeDef]
    definition: NotRequired[PolicyDefinitionTypeDef]
    validationMode: NotRequired[PolicyValidationModeType]
    enforcementMode: NotRequired[EnforcementModeType]


class UpdatePolicyResponseTypeDef(TypedDict):
    policyId: str
    name: str
    policyEngineId: str
    createdAt: datetime
    updatedAt: datetime
    policyArn: str
    status: PolicyStatusType
    enforcementMode: EnforcementModeType
    definition: PolicyDefinitionTypeDef
    description: str
    statusReasons: list[str]
    ResponseMetadata: ResponseMetadataTypeDef


PolicyInformationProviderCredentialProviderUnionTypeDef = Union[
    PolicyInformationProviderCredentialProviderTypeDef,
    PolicyInformationProviderCredentialProviderOutputTypeDef,
]


class PolicyInformationProviderCapabilityPaginatorTypeDef(TypedDict):
    argumentTypes: list[PolicyInformationProviderParameterTypePaginatorTypeDef]
    outputType: PolicyInformationProviderParameterTypePaginatorTypeDef
    availableMethods: NotRequired[dict[str, PolicyInformationProviderMethodPaginatorTypeDef]]


class PolicyInformationProviderCapabilityTypeDef(TypedDict):
    argumentTypes: list[PolicyInformationProviderParameterTypeTypeDef]
    outputType: PolicyInformationProviderParameterTypeTypeDef
    availableMethods: NotRequired[dict[str, PolicyInformationProviderMethodTypeDef]]


class PrivateEndpointOverrideOutputTypeDef(TypedDict):
    domain: str
    privateEndpoint: PrivateEndpointOutputTypeDef


class RegistryRecordCredentialProviderConfigurationOutputTypeDef(TypedDict):
    credentialProviderType: RegistryRecordCredentialProviderTypeType
    credentialProvider: RegistryRecordCredentialProviderUnionOutputTypeDef


class RegistryRecordCredentialProviderUnionTypeDef(TypedDict):
    oauthCredentialProvider: NotRequired[RegistryRecordOAuthCredentialProviderUnionTypeDef]
    iamCredentialProvider: NotRequired[RegistryRecordIamCredentialProviderTypeDef]


class ToolSchemaOutputTypeDef(TypedDict):
    s3: NotRequired[S3ConfigurationTypeDef]
    inlinePayload: NotRequired[list[ToolDefinitionOutputTypeDef]]


class ToolSchemaTypeDef(TypedDict):
    s3: NotRequired[S3ConfigurationTypeDef]
    inlinePayload: NotRequired[Sequence[ToolDefinitionTypeDef]]


class LlmExtractionConfigOutputTypeDef(TypedDict):
    definition: str
    llmExtractionInstruction: NotRequired[str]
    validation: NotRequired[ValidationOutputTypeDef]


class ValidationTypeDef(TypedDict):
    stringValidation: NotRequired[StringValidationUnionTypeDef]
    stringListValidation: NotRequired[StringListValidationUnionTypeDef]
    numberValidation: NotRequired[NumberValidationTypeDef]


class CredentialProviderTypeDef(TypedDict):
    oauthCredentialProvider: NotRequired[OAuthCredentialProviderUnionTypeDef]
    apiKeyCredentialProvider: NotRequired[ApiKeyCredentialProviderTypeDef]
    iamCredentialProvider: NotRequired[IamCredentialProviderTypeDef]
    svidCredentialProvider: NotRequired[SvidCredentialProviderUnionTypeDef]


class ModifySelfManagedConfigurationTypeDef(TypedDict):
    triggerConditions: NotRequired[Sequence[TriggerConditionInputTypeDef]]
    invocationConfiguration: NotRequired[ModifyInvocationConfigurationInputTypeDef]
    historicalContextWindowSize: NotRequired[int]


class SelfManagedConfigurationInputTypeDef(TypedDict):
    invocationConfiguration: InvocationConfigurationInputTypeDef
    triggerConditions: NotRequired[Sequence[TriggerConditionInputTypeDef]]
    historicalContextWindowSize: NotRequired[int]


class SelfManagedConfigurationTypeDef(TypedDict):
    triggerConditions: list[TriggerConditionTypeDef]
    invocationConfiguration: InvocationConfigurationTypeDef
    historicalContextWindowSize: int


class OnBehalfOfTokenExchangeConfigTypeTypeDef(TypedDict):
    grantType: OnBehalfOfTokenExchangeGrantTypeTypeType
    tokenExchangeGrantTypeConfig: NotRequired[TokenExchangeGrantTypeConfigTypeUnionTypeDef]
    onBehalfOfAuthenticationConfig: NotRequired[OnBehalfOfAuthenticationConfigTypeDef]


class UpdatedAgentSkillsDescriptorTypeDef(TypedDict):
    optionalValue: NotRequired[UpdatedAgentSkillsDescriptorFieldsTypeDef]


class CreatePaymentCredentialProviderRequestTypeDef(TypedDict):
    name: str
    credentialProviderVendor: PaymentCredentialProviderVendorTypeType
    providerConfigurationInput: PaymentProviderConfigurationInputTypeDef
    tags: NotRequired[Mapping[str, str]]


class UpdatePaymentCredentialProviderRequestTypeDef(TypedDict):
    name: str
    credentialProviderVendor: PaymentCredentialProviderVendorTypeType
    providerConfigurationInput: PaymentProviderConfigurationInputTypeDef


class CreatePaymentCredentialProviderResponseTypeDef(TypedDict):
    name: str
    credentialProviderVendor: PaymentCredentialProviderVendorTypeType
    credentialProviderArn: str
    providerConfigurationOutput: PaymentProviderConfigurationOutputTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class GetPaymentCredentialProviderResponseTypeDef(TypedDict):
    name: str
    credentialProviderArn: str
    credentialProviderVendor: PaymentCredentialProviderVendorTypeType
    providerConfigurationOutput: PaymentProviderConfigurationOutputTypeDef
    createdTime: datetime
    lastUpdatedTime: datetime
    tags: dict[str, str]
    ResponseMetadata: ResponseMetadataTypeDef


class UpdatePaymentCredentialProviderResponseTypeDef(TypedDict):
    name: str
    credentialProviderVendor: PaymentCredentialProviderVendorTypeType
    credentialProviderArn: str
    providerConfigurationOutput: PaymentProviderConfigurationOutputTypeDef
    createdTime: datetime
    lastUpdatedTime: datetime
    ResponseMetadata: ResponseMetadataTypeDef


class PassthroughTargetConfigurationOutputTypeDef(TypedDict):
    endpoint: str
    protocolType: PassthroughProtocolTypeType
    schema: NotRequired[HttpApiSchemaConfigurationTypeDef]
    stickinessConfiguration: NotRequired[StickinessConfigurationOutputTypeDef]
    staticQueryParameters: NotRequired[dict[str, str]]
    staticQueryParameterConflictResolution: NotRequired[StaticQueryParameterConflictResolutionType]


class PassthroughTargetConfigurationTypeDef(TypedDict):
    endpoint: str
    protocolType: PassthroughProtocolTypeType
    schema: NotRequired[HttpApiSchemaConfigurationTypeDef]
    stickinessConfiguration: NotRequired[StickinessConfigurationTypeDef]
    staticQueryParameters: NotRequired[Mapping[str, str]]
    staticQueryParameterConflictResolution: NotRequired[StaticQueryParameterConflictResolutionType]


class RuntimeTargetConfigurationTypeDef(TypedDict):
    arn: str
    qualifier: NotRequired[str]
    schema: NotRequired[HttpApiSchemaConfigurationTypeDef]


class ListGatewayTargetsResponseTypeDef(TypedDict):
    items: list[TargetSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


NetworkConfigurationUnionTypeDef = Union[
    NetworkConfigurationTypeDef, NetworkConfigurationOutputTypeDef
]


class CreateCodeInterpreterRequestTypeDef(TypedDict):
    name: str
    networkConfiguration: CodeInterpreterNetworkConfigurationUnionTypeDef
    description: NotRequired[str]
    executionRoleArn: NotRequired[str]
    certificates: NotRequired[Sequence[CertificateTypeDef]]
    filesystemConfigurations: NotRequired[Sequence[ToolsFileSystemConfigurationTypeDef]]
    clientToken: NotRequired[str]
    tags: NotRequired[Mapping[str, str]]


class GetCodeInterpreterResponseTypeDef(TypedDict):
    codeInterpreterId: str
    codeInterpreterArn: str
    name: str
    description: str
    executionRoleArn: str
    networkConfiguration: CodeInterpreterNetworkConfigurationOutputTypeDef
    status: CodeInterpreterStatusType
    certificates: list[CertificateTypeDef]
    filesystemConfigurations: list[ToolsFileSystemConfigurationTypeDef]
    failureReason: str
    createdAt: datetime
    lastUpdatedAt: datetime
    ResponseMetadata: ResponseMetadataTypeDef


AuthorizingClaimMatchValueTypeUnionTypeDef = Union[
    AuthorizingClaimMatchValueTypeTypeDef, AuthorizingClaimMatchValueTypeOutputTypeDef
]


class AgentRuntimeArtifactOutputTypeDef(TypedDict):
    containerConfiguration: NotRequired[ContainerConfigurationTypeDef]
    codeConfiguration: NotRequired[CodeConfigurationOutputTypeDef]


class AgentRuntimeArtifactTypeDef(TypedDict):
    containerConfiguration: NotRequired[ContainerConfigurationTypeDef]
    codeConfiguration: NotRequired[CodeConfigurationTypeDef]


class CreateBrowserRequestTypeDef(TypedDict):
    name: str
    networkConfiguration: BrowserNetworkConfigurationUnionTypeDef
    description: NotRequired[str]
    executionRoleArn: NotRequired[str]
    recording: NotRequired[RecordingConfigTypeDef]
    browserSigning: NotRequired[BrowserSigningConfigInputTypeDef]
    enterprisePolicies: NotRequired[Sequence[BrowserEnterprisePolicyTypeDef]]
    certificates: NotRequired[Sequence[CertificateTypeDef]]
    filesystemConfigurations: NotRequired[Sequence[ToolsFileSystemConfigurationTypeDef]]
    clientToken: NotRequired[str]
    tags: NotRequired[Mapping[str, str]]


class GetBrowserResponseTypeDef(TypedDict):
    browserId: str
    browserArn: str
    name: str
    description: str
    executionRoleArn: str
    networkConfiguration: BrowserNetworkConfigurationOutputTypeDef
    recording: RecordingConfigTypeDef
    browserSigning: BrowserSigningConfigOutputTypeDef
    enterprisePolicies: list[BrowserEnterprisePolicyTypeDef]
    certificates: list[CertificateTypeDef]
    filesystemConfigurations: list[ToolsFileSystemConfigurationTypeDef]
    status: BrowserStatusType
    failureReason: str
    createdAt: datetime
    lastUpdatedAt: datetime
    ResponseMetadata: ResponseMetadataTypeDef


class ConfigurationBundleActionOutputTypeDef(TypedDict):
    staticOverride: NotRequired[StaticOverrideTypeDef]
    weightedOverride: NotRequired[WeightedOverrideOutputTypeDef]


class WeightedOverrideTypeDef(TypedDict):
    trafficSplit: Sequence[TrafficSplitEntryUnionTypeDef]


class StreamDeliveryResourcesOutputTypeDef(TypedDict):
    resources: list[StreamDeliveryResourceOutputTypeDef]


class StreamDeliveryResourcesTypeDef(TypedDict):
    resources: Sequence[StreamDeliveryResourceTypeDef]


class ListConfigurationBundleVersionsResponseTypeDef(TypedDict):
    versions: list[ConfigurationBundleVersionSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class HarnessRemoteMcpConfigTypeDef(TypedDict):
    url: str
    headers: NotRequired[Mapping[str, str]]
    outboundAuth: NotRequired[HarnessRemoteMcpOutboundAuthUnionTypeDef]


class HarnessToolConfigurationOutputTypeDef(TypedDict):
    remoteMcp: NotRequired[HarnessRemoteMcpConfigOutputTypeDef]
    agentCoreBrowser: NotRequired[HarnessAgentCoreBrowserConfigTypeDef]
    agentCoreGateway: NotRequired[HarnessAgentCoreGatewayConfigOutputTypeDef]
    inlineFunction: NotRequired[HarnessInlineFunctionConfigOutputTypeDef]
    agentCoreCodeInterpreter: NotRequired[HarnessAgentCoreCodeInterpreterConfigTypeDef]


class RatingScaleOutputTypeDef(TypedDict):
    numerical: NotRequired[list[NumericalScaleDefinitionTypeDef]]
    categorical: NotRequired[list[CategoricalScaleDefinitionTypeDef]]
    multiDimensional: NotRequired[list[EvaluationDimensionOutputTypeDef]]


class RatingScaleTypeDef(TypedDict):
    numerical: NotRequired[Sequence[NumericalScaleDefinitionTypeDef]]
    categorical: NotRequired[Sequence[CategoricalScaleDefinitionTypeDef]]
    multiDimensional: NotRequired[Sequence[EvaluationDimensionTypeDef]]


class LaunchTemplateSourceOutputTypeDef(TypedDict):
    launchParameters: NotRequired[LaunchParametersOutputTypeDef]


class LaunchTemplateSourceTypeDef(TypedDict):
    launchParameters: NotRequired[LaunchParametersTypeDef]


class StaticRouteOutputTypeDef(TypedDict):
    targetName: str
    model: NotRequired[str]
    fallback: NotRequired[FallbackOutputTypeDef]


class TargetTrafficSplitEntryOutputTypeDef(TypedDict):
    targetName: str
    name: str
    weight: int
    model: NotRequired[str]
    fallback: NotRequired[FallbackOutputTypeDef]
    description: NotRequired[str]
    metadata: NotRequired[dict[str, str]]


FallbackTargetUnionTypeDef = Union[FallbackTargetTypeDef, FallbackTargetOutputTypeDef]


class HarnessEnvironmentProviderTypeDef(TypedDict):
    agentCoreRuntimeEnvironment: NotRequired[HarnessAgentCoreRuntimeEnvironmentTypeDef]


class GetOnlineEvaluationConfigResponseTypeDef(TypedDict):
    onlineEvaluationConfigArn: str
    onlineEvaluationConfigId: str
    onlineEvaluationConfigName: str
    description: str
    rule: RuleOutputTypeDef
    dataSourceConfig: DataSourceConfigOutputTypeDef
    evaluators: list[EvaluatorReferenceTypeDef]
    insights: list[InsightTypeDef]
    clusteringConfig: ClusteringConfigOutputTypeDef
    outputConfig: OutputConfigTypeDef
    evaluationExecutionRoleArn: str
    status: OnlineEvaluationConfigStatusType
    executionStatus: OnlineEvaluationExecutionStatusType
    createdAt: datetime
    updatedAt: datetime
    failureReason: str
    ResponseMetadata: ResponseMetadataTypeDef


RuleUnionTypeDef = Union[RuleTypeDef, RuleOutputTypeDef]


class HarnessMemoryConfigurationTypeDef(TypedDict):
    agentCoreMemoryConfiguration: NotRequired[HarnessAgentCoreMemoryConfigurationUnionTypeDef]
    managedMemoryConfiguration: NotRequired[HarnessManagedMemoryConfigurationUnionTypeDef]
    disabled: NotRequired[Mapping[str, Any]]


class HarnessHookTypeDef(TypedDict):
    beforeInvocation: NotRequired[HarnessBeforeInvocationHookTypeDef]
    afterInvocation: NotRequired[HarnessAfterInvocationHookTypeDef]
    beforeToolCall: NotRequired[HarnessBeforeToolCallHookTypeDef]
    afterToolCall: NotRequired[HarnessAfterToolCallHookTypeDef]


HarnessSkillUnionTypeDef = Union[HarnessSkillTypeDef, HarnessSkillOutputTypeDef]


class BuildLifecycleHooksTypeDef(TypedDict):
    warmup: NotRequired[LifecycleHookTypeDef]


class ConditionOutputTypeDef(TypedDict):
    matchPrincipals: NotRequired[MatchPrincipalsOutputTypeDef]
    matchPaths: NotRequired[MatchPathsOutputTypeDef]
    matchModels: NotRequired[MatchModelsOutputTypeDef]


MatchPrincipalsUnionTypeDef = Union[MatchPrincipalsTypeDef, MatchPrincipalsOutputTypeDef]


class GatewayInterceptorConfigurationOutputTypeDef(TypedDict):
    interceptor: InterceptorConfigurationTypeDef
    interceptionPoints: list[GatewayInterceptionPointType]
    inputConfiguration: NotRequired[InterceptorInputConfigurationOutputTypeDef]
    responseInterceptionMode: NotRequired[ResponseInterceptionModeType]
    responseStreamingConfiguration: NotRequired[ResponseStreamingConfigurationTypeDef]


class InterceptorInputConfigurationTypeDef(TypedDict):
    passRequestHeaders: bool
    payloadFilter: NotRequired[InterceptorPayloadFilterUnionTypeDef]


PrivateKeyJwtConfigUnionTypeDef = Union[
    PrivateKeyJwtConfigTypeDef, PrivateKeyJwtConfigOutputTypeDef
]


class BatchPutGatewayRateLimitsResponseTypeDef(TypedDict):
    rateLimits: list[GatewayRateLimitDetailTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class ListGatewayRateLimitsResponseTypeDef(TypedDict):
    rateLimits: list[GatewayRateLimitDetailTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class BatchPutLimitEntryTypeDef(TypedDict):
    dimensionKeys: Sequence[str]
    entries: Sequence[LimitEntryUnionTypeDef]
    rateLimitId: NotRequired[str]
    description: NotRequired[str]


class CreateGatewayRateLimitRequestTypeDef(TypedDict):
    gatewayIdentifier: str
    dimensionKeys: Sequence[str]
    entries: Sequence[LimitEntryUnionTypeDef]
    clientToken: NotRequired[str]
    rateLimitId: NotRequired[str]
    description: NotRequired[str]


class UpdateGatewayRateLimitRequestTypeDef(TypedDict):
    gatewayIdentifier: str
    rateLimitId: str
    entries: Sequence[LimitEntryUnionTypeDef]
    description: NotRequired[str]


GatewayProtocolConfigurationUnionTypeDef = Union[
    GatewayProtocolConfigurationTypeDef, GatewayProtocolConfigurationOutputTypeDef
]
PrivateEndpointUnionTypeDef = Union[PrivateEndpointTypeDef, PrivateEndpointOutputTypeDef]


class UpdatedMcpDescriptorTypeDef(TypedDict):
    optionalValue: NotRequired[UpdatedMcpDescriptorFieldsTypeDef]


class InferenceTargetConfigurationOutputTypeDef(TypedDict):
    connector: NotRequired[InferenceConnectorTargetConfigurationTypeDef]
    provider: NotRequired[InferenceProviderTargetConfigurationOutputTypeDef]


class InferenceTargetConfigurationTypeDef(TypedDict):
    connector: NotRequired[InferenceConnectorTargetConfigurationTypeDef]
    provider: NotRequired[InferenceProviderTargetConfigurationTypeDef]


NamespaceKeyEntryUnionTypeDef = Union[NamespaceKeyEntryTypeDef, NamespaceKeyEntryOutputTypeDef]
HarnessGatewayOutboundAuthUnionTypeDef = Union[
    HarnessGatewayOutboundAuthTypeDef, HarnessGatewayOutboundAuthOutputTypeDef
]
Oauth2DiscoveryUnionTypeDef = Union[Oauth2DiscoveryTypeDef, Oauth2DiscoveryOutputTypeDef]


class DerivedEvaluatorConfigOutputTypeDef(TypedDict):
    baseEvaluatorId: str
    modelConfig: EvaluatorModelConfigOutputTypeDef


class DerivedEvaluatorConfigTypeDef(TypedDict):
    baseEvaluatorId: str
    modelConfig: EvaluatorModelConfigTypeDef


class ListPolicyGenerationAssetsResponseTypeDef(TypedDict):
    policyGenerationAssets: list[PolicyGenerationAssetTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class ListPoliciesResponseTypeDef(TypedDict):
    policies: list[PolicyTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class CreatePolicyInformationProviderConfigurationTypeDef(TypedDict):
    credentialProvider: PolicyInformationProviderCredentialProviderUnionTypeDef
    url: NotRequired[str]


class UpdatePolicyInformationProviderConfigurationTypeDef(TypedDict):
    credentialProvider: NotRequired[PolicyInformationProviderCredentialProviderUnionTypeDef]
    url: NotRequired[UpdatedPolicyInformationProviderUrlTypeDef]


class PolicyInformationProviderConfigurationPaginatorTypeDef(TypedDict):
    credentialProvider: PolicyInformationProviderCredentialProviderOutputTypeDef
    url: str
    settings: dict[str, dict[str, Any]]
    providerCapabilities: dict[str, PolicyInformationProviderCapabilityPaginatorTypeDef]


class PolicyInformationProviderConfigurationTypeDef(TypedDict):
    credentialProvider: PolicyInformationProviderCredentialProviderOutputTypeDef
    url: str
    settings: dict[str, dict[str, Any]]
    providerCapabilities: dict[str, PolicyInformationProviderCapabilityTypeDef]


class CustomJWTAuthorizerConfigurationOutputTypeDef(TypedDict):
    discoveryUrl: str
    allowedAudience: NotRequired[list[str]]
    allowedClients: NotRequired[list[str]]
    allowedScopes: NotRequired[list[str]]
    advertisedScopeMapping: NotRequired[dict[str, str]]
    customClaims: NotRequired[list[CustomClaimValidationTypeOutputTypeDef]]
    privateEndpoint: NotRequired[PrivateEndpointOutputTypeDef]
    privateEndpointOverrides: NotRequired[list[PrivateEndpointOverrideOutputTypeDef]]
    certificateConfigurations: NotRequired[list[CertificateConfigurationTypeDef]]
    allowedWorkloadConfiguration: NotRequired[AllowedWorkloadConfigurationOutputTypeDef]


class CustomOauth2ProviderConfigOutputTypeDef(TypedDict):
    oauthDiscovery: Oauth2DiscoveryOutputTypeDef
    clientId: NotRequired[str]
    onBehalfOfTokenExchangeConfig: NotRequired[OnBehalfOfTokenExchangeConfigTypeOutputTypeDef]
    tokenRefreshConfig: NotRequired[TokenRefreshConfigTypeTypeDef]
    clientAuthenticationMethod: NotRequired[ClientAuthenticationMethodTypeType]
    privateEndpoint: NotRequired[PrivateEndpointOutputTypeDef]
    privateEndpointOverrides: NotRequired[list[PrivateEndpointOverrideOutputTypeDef]]
    certificateConfigurations: NotRequired[list[CertificateConfigurationTypeDef]]
    privateKeyJwtConfig: NotRequired[PrivateKeyJwtConfigOutputTypeDef]


class FromUrlSynchronizationConfigurationOutputTypeDef(TypedDict):
    url: str
    credentialProviderConfigurations: NotRequired[
        list[RegistryRecordCredentialProviderConfigurationOutputTypeDef]
    ]


RegistryRecordCredentialProviderUnionUnionTypeDef = Union[
    RegistryRecordCredentialProviderUnionTypeDef, RegistryRecordCredentialProviderUnionOutputTypeDef
]


class McpLambdaTargetConfigurationOutputTypeDef(TypedDict):
    lambdaArn: str
    toolSchema: ToolSchemaOutputTypeDef
    propagatedHeadersEncoding: NotRequired[PropagatedHeadersEncodingType]


class McpLambdaTargetConfigurationTypeDef(TypedDict):
    lambdaArn: str
    toolSchema: ToolSchemaTypeDef
    propagatedHeadersEncoding: NotRequired[PropagatedHeadersEncodingType]


class ExtractionConfigOutputTypeDef(TypedDict):
    llmExtractionConfig: NotRequired[LlmExtractionConfigOutputTypeDef]


ValidationUnionTypeDef = Union[ValidationTypeDef, ValidationOutputTypeDef]
CredentialProviderUnionTypeDef = Union[CredentialProviderTypeDef, CredentialProviderOutputTypeDef]
OnBehalfOfTokenExchangeConfigTypeUnionTypeDef = Union[
    OnBehalfOfTokenExchangeConfigTypeTypeDef, OnBehalfOfTokenExchangeConfigTypeOutputTypeDef
]


class HttpTargetConfigurationOutputTypeDef(TypedDict):
    agentcoreRuntime: NotRequired[RuntimeTargetConfigurationTypeDef]
    passthrough: NotRequired[PassthroughTargetConfigurationOutputTypeDef]
    connector: NotRequired[HttpConnectorTargetConfigurationOutputTypeDef]


class HttpTargetConfigurationTypeDef(TypedDict):
    agentcoreRuntime: NotRequired[RuntimeTargetConfigurationTypeDef]
    passthrough: NotRequired[PassthroughTargetConfigurationTypeDef]
    connector: NotRequired[HttpConnectorTargetConfigurationTypeDef]


class HarnessAgentCoreRuntimeEnvironmentRequestTypeDef(TypedDict):
    lifecycleConfiguration: NotRequired[LifecycleConfigurationTypeDef]
    networkConfiguration: NotRequired[NetworkConfigurationUnionTypeDef]
    filesystemConfigurations: NotRequired[Sequence[FilesystemConfigurationTypeDef]]


class CustomClaimValidationTypeTypeDef(TypedDict):
    inboundTokenClaimName: str
    inboundTokenClaimValueType: InboundTokenClaimValueTypeType
    authorizingClaimMatchValue: AuthorizingClaimMatchValueTypeUnionTypeDef


AgentRuntimeArtifactUnionTypeDef = Union[
    AgentRuntimeArtifactTypeDef, AgentRuntimeArtifactOutputTypeDef
]
WeightedOverrideUnionTypeDef = Union[WeightedOverrideTypeDef, WeightedOverrideOutputTypeDef]
StreamDeliveryResourcesUnionTypeDef = Union[
    StreamDeliveryResourcesTypeDef, StreamDeliveryResourcesOutputTypeDef
]
HarnessRemoteMcpConfigUnionTypeDef = Union[
    HarnessRemoteMcpConfigTypeDef, HarnessRemoteMcpConfigOutputTypeDef
]
HarnessToolOutputTypeDef = TypedDict(
    "HarnessToolOutputTypeDef",
    {
        "type": HarnessToolTypeType,
        "name": NotRequired[str],
        "config": NotRequired[HarnessToolConfigurationOutputTypeDef],
    },
)


class LlmAsAJudgeEvaluatorConfigOutputTypeDef(TypedDict):
    instructions: str
    ratingScale: RatingScaleOutputTypeDef
    modelConfig: EvaluatorModelConfigOutputTypeDef


class LlmAsAJudgeEvaluatorConfigTypeDef(TypedDict):
    instructions: str
    ratingScale: RatingScaleTypeDef
    modelConfig: EvaluatorModelConfigTypeDef


class Ec2ConfigurationOutputTypeDef(TypedDict):
    launchTemplateSource: LaunchTemplateSourceOutputTypeDef
    vpcConfiguration: VpcConfigurationOutputTypeDef
    volumes: NotRequired[list[VolumeConfigurationTypeDef]]
    lifecycleConfiguration: NotRequired[InstanceLifecycleConfigurationTypeDef]
    rootVolume: NotRequired[RootVolumeConfigurationTypeDef]


class Ec2ConfigurationTypeDef(TypedDict):
    launchTemplateSource: LaunchTemplateSourceTypeDef
    vpcConfiguration: VpcConfigurationTypeDef
    volumes: NotRequired[Sequence[VolumeConfigurationTypeDef]]
    lifecycleConfiguration: NotRequired[InstanceLifecycleConfigurationTypeDef]
    rootVolume: NotRequired[RootVolumeConfigurationTypeDef]


class WeightedRouteOutputTypeDef(TypedDict):
    trafficSplit: list[TargetTrafficSplitEntryOutputTypeDef]


class FallbackTypeDef(TypedDict):
    targetFallback: Sequence[FallbackTargetUnionTypeDef]
    triggerOn: NotRequired[FallbackTriggersUnionTypeDef]
    firstByteTimeoutMilliseconds: NotRequired[int]
    circuitBreaker: NotRequired[CircuitBreakerConfigurationTypeDef]


class CreateOnlineEvaluationConfigRequestTypeDef(TypedDict):
    onlineEvaluationConfigName: str
    rule: RuleUnionTypeDef
    dataSourceConfig: DataSourceConfigUnionTypeDef
    evaluationExecutionRoleArn: str
    enableOnCreate: bool
    clientToken: NotRequired[str]
    description: NotRequired[str]
    evaluators: NotRequired[Sequence[EvaluatorReferenceTypeDef]]
    insights: NotRequired[Sequence[InsightTypeDef]]
    clusteringConfig: NotRequired[ClusteringConfigUnionTypeDef]
    outputConfig: NotRequired[OutputConfigTypeDef]
    tags: NotRequired[Mapping[str, str]]


class UpdateOnlineEvaluationConfigRequestTypeDef(TypedDict):
    onlineEvaluationConfigId: str
    clientToken: NotRequired[str]
    description: NotRequired[str]
    rule: NotRequired[RuleUnionTypeDef]
    dataSourceConfig: NotRequired[DataSourceConfigUnionTypeDef]
    evaluators: NotRequired[Sequence[EvaluatorReferenceTypeDef]]
    insights: NotRequired[Sequence[InsightTypeDef]]
    clusteringConfig: NotRequired[ClusteringConfigUnionTypeDef]
    outputConfig: NotRequired[OutputConfigTypeDef]
    evaluationExecutionRoleArn: NotRequired[str]
    executionStatus: NotRequired[OnlineEvaluationExecutionStatusType]


HarnessMemoryConfigurationUnionTypeDef = Union[
    HarnessMemoryConfigurationTypeDef, HarnessMemoryConfigurationOutputTypeDef
]


class RuntimeHooksConfigurationTypeDef(TypedDict):
    build: NotRequired[BuildLifecycleHooksTypeDef]


class ConditionTypeDef(TypedDict):
    matchPrincipals: NotRequired[MatchPrincipalsUnionTypeDef]
    matchPaths: NotRequired[MatchPathsUnionTypeDef]
    matchModels: NotRequired[MatchModelsUnionTypeDef]


InterceptorInputConfigurationUnionTypeDef = Union[
    InterceptorInputConfigurationTypeDef, InterceptorInputConfigurationOutputTypeDef
]


class BatchPutGatewayRateLimitsRequestTypeDef(TypedDict):
    gatewayIdentifier: str
    rateLimits: Sequence[BatchPutLimitEntryTypeDef]
    clientToken: NotRequired[str]


class PrivateEndpointOverrideTypeDef(TypedDict):
    domain: str
    privateEndpoint: PrivateEndpointUnionTypeDef


class UpdatedDescriptorsUnionTypeDef(TypedDict):
    mcp: NotRequired[UpdatedMcpDescriptorTypeDef]
    a2a: NotRequired[UpdatedA2aDescriptorTypeDef]
    custom: NotRequired[UpdatedCustomDescriptorTypeDef]
    agentSkills: NotRequired[UpdatedAgentSkillsDescriptorTypeDef]


class HarnessAgentCoreGatewayConfigTypeDef(TypedDict):
    gatewayArn: str
    outboundAuth: NotRequired[HarnessGatewayOutboundAuthUnionTypeDef]


class CreatePolicyEngineRequestTypeDef(TypedDict):
    name: str
    description: NotRequired[str]
    clientToken: NotRequired[str]
    encryptionKeyArn: NotRequired[str]
    tags: NotRequired[Mapping[str, str]]
    policyInformationProviderConfiguration: NotRequired[
        Mapping[str, CreatePolicyInformationProviderConfigurationTypeDef]
    ]


class UpdatedPolicyInformationProviderConfigurationTypeDef(TypedDict):
    providerConfiguration: NotRequired[UpdatePolicyInformationProviderConfigurationTypeDef]


class PolicyEnginePaginatorTypeDef(TypedDict):
    policyEngineId: str
    name: str
    createdAt: datetime
    updatedAt: datetime
    policyEngineArn: str
    status: PolicyEngineStatusType
    statusReasons: list[str]
    encryptionKeyArn: NotRequired[str]
    description: NotRequired[str]
    policyInformationProviderConfiguration: NotRequired[
        dict[str, PolicyInformationProviderConfigurationPaginatorTypeDef]
    ]


class CreatePolicyEngineResponseTypeDef(TypedDict):
    policyEngineId: str
    name: str
    createdAt: datetime
    updatedAt: datetime
    policyEngineArn: str
    status: PolicyEngineStatusType
    encryptionKeyArn: str
    description: str
    statusReasons: list[str]
    policyInformationProviderConfiguration: dict[str, PolicyInformationProviderConfigurationTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class DeletePolicyEngineResponseTypeDef(TypedDict):
    policyEngineId: str
    name: str
    createdAt: datetime
    updatedAt: datetime
    policyEngineArn: str
    status: PolicyEngineStatusType
    encryptionKeyArn: str
    description: str
    statusReasons: list[str]
    policyInformationProviderConfiguration: dict[str, PolicyInformationProviderConfigurationTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class GetPolicyEngineResponseTypeDef(TypedDict):
    policyEngineId: str
    name: str
    createdAt: datetime
    updatedAt: datetime
    policyEngineArn: str
    status: PolicyEngineStatusType
    encryptionKeyArn: str
    description: str
    statusReasons: list[str]
    policyInformationProviderConfiguration: dict[str, PolicyInformationProviderConfigurationTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class PolicyEngineTypeDef(TypedDict):
    policyEngineId: str
    name: str
    createdAt: datetime
    updatedAt: datetime
    policyEngineArn: str
    status: PolicyEngineStatusType
    statusReasons: list[str]
    encryptionKeyArn: NotRequired[str]
    description: NotRequired[str]
    policyInformationProviderConfiguration: NotRequired[
        dict[str, PolicyInformationProviderConfigurationTypeDef]
    ]


class UpdatePolicyEngineResponseTypeDef(TypedDict):
    policyEngineId: str
    name: str
    createdAt: datetime
    updatedAt: datetime
    policyEngineArn: str
    status: PolicyEngineStatusType
    encryptionKeyArn: str
    description: str
    statusReasons: list[str]
    policyInformationProviderConfiguration: dict[str, PolicyInformationProviderConfigurationTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class AuthorizerConfigurationOutputTypeDef(TypedDict):
    customJWTAuthorizer: NotRequired[CustomJWTAuthorizerConfigurationOutputTypeDef]


class Oauth2ProviderConfigOutputTypeDef(TypedDict):
    customOauth2ProviderConfig: NotRequired[CustomOauth2ProviderConfigOutputTypeDef]
    googleOauth2ProviderConfig: NotRequired[GoogleOauth2ProviderConfigOutputTypeDef]
    githubOauth2ProviderConfig: NotRequired[GithubOauth2ProviderConfigOutputTypeDef]
    slackOauth2ProviderConfig: NotRequired[SlackOauth2ProviderConfigOutputTypeDef]
    salesforceOauth2ProviderConfig: NotRequired[SalesforceOauth2ProviderConfigOutputTypeDef]
    microsoftOauth2ProviderConfig: NotRequired[MicrosoftOauth2ProviderConfigOutputTypeDef]
    atlassianOauth2ProviderConfig: NotRequired[AtlassianOauth2ProviderConfigOutputTypeDef]
    linkedinOauth2ProviderConfig: NotRequired[LinkedinOauth2ProviderConfigOutputTypeDef]
    includedOauth2ProviderConfig: NotRequired[IncludedOauth2ProviderConfigOutputTypeDef]


class SynchronizationConfigurationOutputTypeDef(TypedDict):
    fromUrl: NotRequired[FromUrlSynchronizationConfigurationOutputTypeDef]


class RegistryRecordCredentialProviderConfigurationTypeDef(TypedDict):
    credentialProviderType: RegistryRecordCredentialProviderTypeType
    credentialProvider: RegistryRecordCredentialProviderUnionUnionTypeDef


McpTargetConfigurationOutputTypeDef = TypedDict(
    "McpTargetConfigurationOutputTypeDef",
    {
        "openApiSchema": NotRequired[ApiSchemaConfigurationTypeDef],
        "smithyModel": NotRequired[ApiSchemaConfigurationTypeDef],
        "lambda": NotRequired[McpLambdaTargetConfigurationOutputTypeDef],
        "mcpServer": NotRequired[McpServerTargetConfigurationTypeDef],
        "apiGateway": NotRequired[ApiGatewayTargetConfigurationOutputTypeDef],
        "connector": NotRequired[ConnectorTargetConfigurationOutputTypeDef],
    },
)
McpTargetConfigurationTypeDef = TypedDict(
    "McpTargetConfigurationTypeDef",
    {
        "openApiSchema": NotRequired[ApiSchemaConfigurationTypeDef],
        "smithyModel": NotRequired[ApiSchemaConfigurationTypeDef],
        "lambda": NotRequired[McpLambdaTargetConfigurationTypeDef],
        "mcpServer": NotRequired[McpServerTargetConfigurationTypeDef],
        "apiGateway": NotRequired[ApiGatewayTargetConfigurationTypeDef],
        "connector": NotRequired[ConnectorTargetConfigurationTypeDef],
    },
)
MetadataSchemaEntryOutputTypeDef = TypedDict(
    "MetadataSchemaEntryOutputTypeDef",
    {
        "key": str,
        "type": NotRequired[MetadataValueTypeType],
        "extractionType": NotRequired[ExtractionTypeType],
        "extractionConfig": NotRequired[ExtractionConfigOutputTypeDef],
    },
)


class LlmExtractionConfigTypeDef(TypedDict):
    definition: str
    llmExtractionInstruction: NotRequired[str]
    validation: NotRequired[ValidationUnionTypeDef]


class CredentialProviderConfigurationTypeDef(TypedDict):
    credentialProviderType: CredentialProviderTypeType
    credentialProvider: NotRequired[CredentialProviderUnionTypeDef]


class HarnessEnvironmentProviderRequestTypeDef(TypedDict):
    agentCoreRuntimeEnvironment: NotRequired[HarnessAgentCoreRuntimeEnvironmentRequestTypeDef]


CustomClaimValidationTypeUnionTypeDef = Union[
    CustomClaimValidationTypeTypeDef, CustomClaimValidationTypeOutputTypeDef
]


class ConfigurationBundleActionTypeDef(TypedDict):
    staticOverride: NotRequired[StaticOverrideTypeDef]
    weightedOverride: NotRequired[WeightedOverrideUnionTypeDef]


class EvaluatorConfigOutputTypeDef(TypedDict):
    llmAsAJudge: NotRequired[LlmAsAJudgeEvaluatorConfigOutputTypeDef]
    codeBased: NotRequired[CodeBasedEvaluatorConfigTypeDef]
    derived: NotRequired[DerivedEvaluatorConfigOutputTypeDef]


class EvaluatorConfigTypeDef(TypedDict):
    llmAsAJudge: NotRequired[LlmAsAJudgeEvaluatorConfigTypeDef]
    codeBased: NotRequired[CodeBasedEvaluatorConfigTypeDef]
    derived: NotRequired[DerivedEvaluatorConfigTypeDef]


class ComputeConfigurationOutputTypeDef(TypedDict):
    ec2Configuration: NotRequired[Ec2ConfigurationOutputTypeDef]


class ComputeConfigurationTypeDef(TypedDict):
    ec2Configuration: NotRequired[Ec2ConfigurationTypeDef]


class RouteToTargetActionOutputTypeDef(TypedDict):
    staticRoute: NotRequired[StaticRouteOutputTypeDef]
    weightedRoute: NotRequired[WeightedRouteOutputTypeDef]


FallbackUnionTypeDef = Union[FallbackTypeDef, FallbackOutputTypeDef]


class UpdatedHarnessMemoryConfigurationTypeDef(TypedDict):
    optionalValue: NotRequired[HarnessMemoryConfigurationUnionTypeDef]


ConditionUnionTypeDef = Union[ConditionTypeDef, ConditionOutputTypeDef]


class GatewayInterceptorConfigurationTypeDef(TypedDict):
    interceptor: InterceptorConfigurationTypeDef
    interceptionPoints: Sequence[GatewayInterceptionPointType]
    inputConfiguration: NotRequired[InterceptorInputConfigurationUnionTypeDef]
    responseInterceptionMode: NotRequired[ResponseInterceptionModeType]
    responseStreamingConfiguration: NotRequired[ResponseStreamingConfigurationTypeDef]


PrivateEndpointOverrideUnionTypeDef = Union[
    PrivateEndpointOverrideTypeDef, PrivateEndpointOverrideOutputTypeDef
]


class UpdatedDescriptorsTypeDef(TypedDict):
    optionalValue: NotRequired[UpdatedDescriptorsUnionTypeDef]


HarnessAgentCoreGatewayConfigUnionTypeDef = Union[
    HarnessAgentCoreGatewayConfigTypeDef, HarnessAgentCoreGatewayConfigOutputTypeDef
]


class UpdatePolicyEngineRequestTypeDef(TypedDict):
    policyEngineId: str
    description: NotRequired[UpdatedDescriptionTypeDef]
    policyInformationProviderConfiguration: NotRequired[
        Mapping[str, UpdatedPolicyInformationProviderConfigurationTypeDef]
    ]


class ListPolicyEnginesResponsePaginatorTypeDef(TypedDict):
    policyEngines: list[PolicyEnginePaginatorTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class ListPolicyEnginesResponseTypeDef(TypedDict):
    policyEngines: list[PolicyEngineTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class CreateGatewayResponseTypeDef(TypedDict):
    gatewayArn: str
    gatewayId: str
    gatewayUrl: str
    createdAt: datetime
    updatedAt: datetime
    status: GatewayStatusType
    statusReasons: list[str]
    name: str
    description: str
    roleArn: str
    protocolType: Literal["MCP"]
    protocolConfiguration: GatewayProtocolConfigurationOutputTypeDef
    authorizerType: AuthorizerTypeType
    authorizerConfiguration: AuthorizerConfigurationOutputTypeDef
    kmsKeyArn: str
    customTransformConfiguration: CustomTransformConfigurationTypeDef
    interceptorConfigurations: list[GatewayInterceptorConfigurationOutputTypeDef]
    policyEngineConfiguration: GatewayPolicyEngineConfigurationTypeDef
    workloadIdentityDetails: WorkloadIdentityDetailsTypeDef
    exceptionLevel: Literal["DEBUG"]
    webAclArn: str
    wafConfiguration: WafConfigurationTypeDef
    domainOverride: DomainOverrideOutputTypeDef
    workloadIdentityTemplateArn: str
    ResponseMetadata: ResponseMetadataTypeDef


class CreatePaymentManagerResponseTypeDef(TypedDict):
    paymentManagerArn: str
    paymentManagerId: str
    name: str
    authorizerType: PaymentsAuthorizerTypeType
    authorizerConfiguration: AuthorizerConfigurationOutputTypeDef
    roleArn: str
    workloadIdentityDetails: WorkloadIdentityDetailsTypeDef
    createdAt: datetime
    status: PaymentManagerStatusType
    tags: dict[str, str]
    kmsKeyArn: str
    ResponseMetadata: ResponseMetadataTypeDef


class GetAgentRuntimeResponseTypeDef(TypedDict):
    agentRuntimeArn: str
    agentRuntimeName: str
    agentRuntimeId: str
    agentRuntimeVersion: str
    createdAt: datetime
    lastUpdatedAt: datetime
    roleArn: str
    networkConfiguration: NetworkConfigurationOutputTypeDef
    status: AgentRuntimeStatusType
    lifecycleConfiguration: LifecycleConfigurationTypeDef
    hooksConfiguration: RuntimeHooksConfigurationTypeDef
    failureReason: str
    description: str
    workloadIdentityDetails: WorkloadIdentityDetailsTypeDef
    workloadIdentityTemplateArn: str
    agentRuntimeArtifact: AgentRuntimeArtifactOutputTypeDef
    protocolConfiguration: ProtocolConfigurationTypeDef
    environmentVariables: dict[str, str]
    authorizerConfiguration: AuthorizerConfigurationOutputTypeDef
    requestHeaderConfiguration: RequestHeaderConfigurationOutputTypeDef
    metadataConfiguration: RuntimeMetadataConfigurationTypeDef
    filesystemConfigurations: list[FilesystemConfigurationTypeDef]
    capacityProviderConfiguration: CapacityProviderConfigurationTypeDef
    platformVersion: str
    allowedPorts: list[AllowedPortTypeDef]
    resourceConfigurations: list[ResourceConfigurationTypeDef]
    cpuConfigurations: list[CpuConfigurationTypeDef]
    quarantineStatus: AgentRuntimeQuarantineStatusType
    ResponseMetadata: ResponseMetadataTypeDef


class GetGatewayResponseTypeDef(TypedDict):
    gatewayArn: str
    gatewayId: str
    gatewayUrl: str
    createdAt: datetime
    updatedAt: datetime
    status: GatewayStatusType
    statusReasons: list[str]
    name: str
    description: str
    roleArn: str
    protocolType: Literal["MCP"]
    protocolConfiguration: GatewayProtocolConfigurationOutputTypeDef
    authorizerType: AuthorizerTypeType
    authorizerConfiguration: AuthorizerConfigurationOutputTypeDef
    kmsKeyArn: str
    customTransformConfiguration: CustomTransformConfigurationTypeDef
    interceptorConfigurations: list[GatewayInterceptorConfigurationOutputTypeDef]
    policyEngineConfiguration: GatewayPolicyEngineConfigurationTypeDef
    workloadIdentityDetails: WorkloadIdentityDetailsTypeDef
    exceptionLevel: Literal["DEBUG"]
    webAclArn: str
    wafConfiguration: WafConfigurationTypeDef
    domainOverride: DomainOverrideOutputTypeDef
    workloadIdentityTemplateArn: str
    ResponseMetadata: ResponseMetadataTypeDef


class GetPaymentManagerResponseTypeDef(TypedDict):
    paymentManagerArn: str
    paymentManagerId: str
    name: str
    description: str
    authorizerType: PaymentsAuthorizerTypeType
    authorizerConfiguration: AuthorizerConfigurationOutputTypeDef
    roleArn: str
    workloadIdentityDetails: WorkloadIdentityDetailsTypeDef
    createdAt: datetime
    lastUpdatedAt: datetime
    status: PaymentManagerStatusType
    tags: dict[str, str]
    kmsKeyArn: str
    ResponseMetadata: ResponseMetadataTypeDef


class GetRegistryResponseTypeDef(TypedDict):
    name: str
    description: str
    registryId: str
    registryArn: str
    authorizerType: RegistryAuthorizerTypeType
    authorizerConfiguration: AuthorizerConfigurationOutputTypeDef
    approvalConfiguration: ApprovalConfigurationTypeDef
    status: RegistryStatusType
    statusReason: str
    createdAt: datetime
    updatedAt: datetime
    ResponseMetadata: ResponseMetadataTypeDef


class HarnessTypeDef(TypedDict):
    harnessId: str
    harnessName: str
    arn: str
    status: HarnessStatusType
    executionRoleArn: str
    createdAt: datetime
    updatedAt: datetime
    model: HarnessModelConfigurationOutputTypeDef
    systemPrompt: list[HarnessSystemContentBlockTypeDef]
    tools: list[HarnessToolOutputTypeDef]
    skills: list[HarnessSkillOutputTypeDef]
    allowedTools: list[str]
    truncation: HarnessTruncationConfigurationTypeDef
    environment: HarnessEnvironmentProviderTypeDef
    harnessVersion: NotRequired[str]
    environmentArtifact: NotRequired[HarnessEnvironmentArtifactTypeDef]
    environmentVariables: NotRequired[dict[str, str]]
    authorizerConfiguration: NotRequired[AuthorizerConfigurationOutputTypeDef]
    memory: NotRequired[HarnessMemoryConfigurationOutputTypeDef]
    hooks: NotRequired[list[HarnessHookTypeDef]]
    maxIterations: NotRequired[int]
    maxTokens: NotRequired[int]
    timeoutSeconds: NotRequired[int]
    failureReason: NotRequired[str]


class UpdateGatewayResponseTypeDef(TypedDict):
    gatewayArn: str
    gatewayId: str
    gatewayUrl: str
    createdAt: datetime
    updatedAt: datetime
    status: GatewayStatusType
    statusReasons: list[str]
    name: str
    description: str
    roleArn: str
    protocolType: Literal["MCP"]
    protocolConfiguration: GatewayProtocolConfigurationOutputTypeDef
    authorizerType: AuthorizerTypeType
    authorizerConfiguration: AuthorizerConfigurationOutputTypeDef
    kmsKeyArn: str
    customTransformConfiguration: CustomTransformConfigurationTypeDef
    interceptorConfigurations: list[GatewayInterceptorConfigurationOutputTypeDef]
    policyEngineConfiguration: GatewayPolicyEngineConfigurationTypeDef
    workloadIdentityDetails: WorkloadIdentityDetailsTypeDef
    exceptionLevel: Literal["DEBUG"]
    webAclArn: str
    wafConfiguration: WafConfigurationTypeDef
    domainOverride: DomainOverrideOutputTypeDef
    workloadIdentityTemplateArn: str
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateRegistryResponseTypeDef(TypedDict):
    name: str
    description: str
    registryId: str
    registryArn: str
    authorizerType: RegistryAuthorizerTypeType
    authorizerConfiguration: AuthorizerConfigurationOutputTypeDef
    approvalConfiguration: ApprovalConfigurationTypeDef
    status: RegistryStatusType
    statusReason: str
    createdAt: datetime
    updatedAt: datetime
    ResponseMetadata: ResponseMetadataTypeDef


class CreateOauth2CredentialProviderResponseTypeDef(TypedDict):
    clientSecretArn: SecretTypeDef
    clientSecretJsonKey: str
    clientSecretSource: SecretSourceTypeType
    name: str
    credentialProviderArn: str
    callbackUrl: str
    oauth2ProviderConfigOutput: Oauth2ProviderConfigOutputTypeDef
    status: StatusType
    ResponseMetadata: ResponseMetadataTypeDef


class GetOauth2CredentialProviderResponseTypeDef(TypedDict):
    clientSecretArn: SecretTypeDef
    clientSecretJsonKey: str
    clientSecretSource: SecretSourceTypeType
    name: str
    credentialProviderArn: str
    credentialProviderVendor: CredentialProviderVendorTypeType
    callbackUrl: str
    oauth2ProviderConfigOutput: Oauth2ProviderConfigOutputTypeDef
    createdTime: datetime
    lastUpdatedTime: datetime
    status: StatusType
    failureReason: str
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateOauth2CredentialProviderResponseTypeDef(TypedDict):
    clientSecretArn: SecretTypeDef
    clientSecretJsonKey: str
    clientSecretSource: SecretSourceTypeType
    name: str
    credentialProviderVendor: CredentialProviderVendorTypeType
    credentialProviderArn: str
    callbackUrl: str
    oauth2ProviderConfigOutput: Oauth2ProviderConfigOutputTypeDef
    createdTime: datetime
    lastUpdatedTime: datetime
    status: StatusType
    ResponseMetadata: ResponseMetadataTypeDef


class GetRegistryRecordResponseTypeDef(TypedDict):
    registryArn: str
    recordArn: str
    recordId: str
    name: str
    description: str
    descriptorType: DescriptorTypeType
    descriptors: DescriptorsTypeDef
    recordVersion: str
    status: RegistryRecordStatusType
    createdAt: datetime
    updatedAt: datetime
    statusReason: str
    synchronizationType: Literal["URL"]
    synchronizationConfiguration: SynchronizationConfigurationOutputTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateRegistryRecordResponseTypeDef(TypedDict):
    registryArn: str
    recordArn: str
    recordId: str
    name: str
    description: str
    descriptorType: DescriptorTypeType
    descriptors: DescriptorsTypeDef
    recordVersion: str
    status: RegistryRecordStatusType
    createdAt: datetime
    updatedAt: datetime
    statusReason: str
    synchronizationType: Literal["URL"]
    synchronizationConfiguration: SynchronizationConfigurationOutputTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


RegistryRecordCredentialProviderConfigurationUnionTypeDef = Union[
    RegistryRecordCredentialProviderConfigurationTypeDef,
    RegistryRecordCredentialProviderConfigurationOutputTypeDef,
]


class TargetConfigurationOutputTypeDef(TypedDict):
    mcp: NotRequired[McpTargetConfigurationOutputTypeDef]
    http: NotRequired[HttpTargetConfigurationOutputTypeDef]
    inference: NotRequired[InferenceTargetConfigurationOutputTypeDef]


class TargetConfigurationTypeDef(TypedDict):
    mcp: NotRequired[McpTargetConfigurationTypeDef]
    http: NotRequired[HttpTargetConfigurationTypeDef]
    inference: NotRequired[InferenceTargetConfigurationTypeDef]


class MemoryRecordSchemaOutputTypeDef(TypedDict):
    metadataSchema: NotRequired[list[MetadataSchemaEntryOutputTypeDef]]


LlmExtractionConfigUnionTypeDef = Union[
    LlmExtractionConfigTypeDef, LlmExtractionConfigOutputTypeDef
]
CredentialProviderConfigurationUnionTypeDef = Union[
    CredentialProviderConfigurationTypeDef, CredentialProviderConfigurationOutputTypeDef
]
ConfigurationBundleActionUnionTypeDef = Union[
    ConfigurationBundleActionTypeDef, ConfigurationBundleActionOutputTypeDef
]


class GetEvaluatorResponseTypeDef(TypedDict):
    evaluatorArn: str
    evaluatorId: str
    evaluatorName: str
    description: str
    evaluatorConfig: EvaluatorConfigOutputTypeDef
    evaluatorType: EvaluatorTypeType
    provider: ProviderType
    level: EvaluatorLevelType
    status: EvaluatorStatusType
    createdAt: datetime
    updatedAt: datetime
    lockedForModification: bool
    kmsKeyArn: str
    ResponseMetadata: ResponseMetadataTypeDef


EvaluatorConfigUnionTypeDef = Union[EvaluatorConfigTypeDef, EvaluatorConfigOutputTypeDef]


class GetCapacityProviderOutputTypeDef(TypedDict):
    capacityProviderId: str
    capacityProviderArn: str
    name: str
    status: CapacityProviderStatusType
    description: str
    statusCode: CapacityProviderStatusCodeType
    statusReason: str
    permissionsConfiguration: PermissionsConfigurationTypeDef
    computeConfiguration: ComputeConfigurationOutputTypeDef
    createdAt: datetime
    lastUpdatedAt: datetime
    ResponseMetadata: ResponseMetadataTypeDef


ComputeConfigurationUnionTypeDef = Union[
    ComputeConfigurationTypeDef, ComputeConfigurationOutputTypeDef
]


class ActionOutputTypeDef(TypedDict):
    configurationBundle: NotRequired[ConfigurationBundleActionOutputTypeDef]
    routeToTarget: NotRequired[RouteToTargetActionOutputTypeDef]


class StaticRouteTypeDef(TypedDict):
    targetName: str
    model: NotRequired[str]
    fallback: NotRequired[FallbackUnionTypeDef]


class TargetTrafficSplitEntryTypeDef(TypedDict):
    targetName: str
    name: str
    weight: int
    model: NotRequired[str]
    fallback: NotRequired[FallbackUnionTypeDef]
    description: NotRequired[str]
    metadata: NotRequired[Mapping[str, str]]


GatewayInterceptorConfigurationUnionTypeDef = Union[
    GatewayInterceptorConfigurationTypeDef, GatewayInterceptorConfigurationOutputTypeDef
]


class CustomJWTAuthorizerConfigurationTypeDef(TypedDict):
    discoveryUrl: str
    allowedAudience: NotRequired[Sequence[str]]
    allowedClients: NotRequired[Sequence[str]]
    allowedScopes: NotRequired[Sequence[str]]
    advertisedScopeMapping: NotRequired[Mapping[str, str]]
    customClaims: NotRequired[Sequence[CustomClaimValidationTypeUnionTypeDef]]
    privateEndpoint: NotRequired[PrivateEndpointUnionTypeDef]
    privateEndpointOverrides: NotRequired[Sequence[PrivateEndpointOverrideUnionTypeDef]]
    certificateConfigurations: NotRequired[Sequence[CertificateConfigurationTypeDef]]
    allowedWorkloadConfiguration: NotRequired[AllowedWorkloadConfigurationUnionTypeDef]


class CustomOauth2ProviderConfigInputTypeDef(TypedDict):
    oauthDiscovery: Oauth2DiscoveryUnionTypeDef
    clientId: NotRequired[str]
    clientSecret: NotRequired[str]
    clientSecretConfig: NotRequired[SecretReferenceTypeDef]
    clientSecretSource: NotRequired[SecretSourceTypeType]
    onBehalfOfTokenExchangeConfig: NotRequired[OnBehalfOfTokenExchangeConfigTypeUnionTypeDef]
    tokenRefreshConfig: NotRequired[TokenRefreshConfigTypeTypeDef]
    clientAuthenticationMethod: NotRequired[ClientAuthenticationMethodTypeType]
    privateKeyJwtConfig: NotRequired[PrivateKeyJwtConfigUnionTypeDef]
    privateEndpoint: NotRequired[PrivateEndpointUnionTypeDef]
    privateEndpointOverrides: NotRequired[Sequence[PrivateEndpointOverrideUnionTypeDef]]
    certificateConfigurations: NotRequired[Sequence[CertificateConfigurationTypeDef]]


class HarnessToolConfigurationTypeDef(TypedDict):
    remoteMcp: NotRequired[HarnessRemoteMcpConfigUnionTypeDef]
    agentCoreBrowser: NotRequired[HarnessAgentCoreBrowserConfigTypeDef]
    agentCoreGateway: NotRequired[HarnessAgentCoreGatewayConfigUnionTypeDef]
    inlineFunction: NotRequired[HarnessInlineFunctionConfigUnionTypeDef]
    agentCoreCodeInterpreter: NotRequired[HarnessAgentCoreCodeInterpreterConfigTypeDef]


class CreateHarnessResponseTypeDef(TypedDict):
    harness: HarnessTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class DeleteHarnessResponseTypeDef(TypedDict):
    harness: HarnessTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class GetHarnessResponseTypeDef(TypedDict):
    harness: HarnessTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateHarnessResponseTypeDef(TypedDict):
    harness: HarnessTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class FromUrlSynchronizationConfigurationTypeDef(TypedDict):
    url: str
    credentialProviderConfigurations: NotRequired[
        Sequence[RegistryRecordCredentialProviderConfigurationUnionTypeDef]
    ]


class CreateGatewayTargetResponseTypeDef(TypedDict):
    gatewayArn: str
    targetId: str
    createdAt: datetime
    updatedAt: datetime
    status: TargetStatusType
    statusReasons: list[str]
    name: str
    description: str
    targetConfiguration: TargetConfigurationOutputTypeDef
    credentialProviderConfigurations: list[CredentialProviderConfigurationOutputTypeDef]
    lastSynchronizedAt: datetime
    metadataConfiguration: MetadataConfigurationOutputTypeDef
    privateEndpoint: PrivateEndpointOutputTypeDef
    privateEndpointManagedResources: list[ManagedResourceDetailsTypeDef]
    authorizationData: AuthorizationDataTypeDef
    protocolType: TargetProtocolTypeType
    certificateConfigurations: list[CertificateConfigurationTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class GatewayTargetTypeDef(TypedDict):
    gatewayArn: str
    targetId: str
    createdAt: datetime
    updatedAt: datetime
    status: TargetStatusType
    name: str
    targetConfiguration: TargetConfigurationOutputTypeDef
    credentialProviderConfigurations: list[CredentialProviderConfigurationOutputTypeDef]
    statusReasons: NotRequired[list[str]]
    description: NotRequired[str]
    lastSynchronizedAt: NotRequired[datetime]
    metadataConfiguration: NotRequired[MetadataConfigurationOutputTypeDef]
    privateEndpoint: NotRequired[PrivateEndpointOutputTypeDef]
    privateEndpointManagedResources: NotRequired[list[ManagedResourceDetailsTypeDef]]
    authorizationData: NotRequired[AuthorizationDataTypeDef]
    protocolType: NotRequired[TargetProtocolTypeType]
    certificateConfigurations: NotRequired[list[CertificateConfigurationTypeDef]]


class GetGatewayTargetResponseTypeDef(TypedDict):
    gatewayArn: str
    targetId: str
    createdAt: datetime
    updatedAt: datetime
    status: TargetStatusType
    statusReasons: list[str]
    name: str
    description: str
    targetConfiguration: TargetConfigurationOutputTypeDef
    credentialProviderConfigurations: list[CredentialProviderConfigurationOutputTypeDef]
    lastSynchronizedAt: datetime
    metadataConfiguration: MetadataConfigurationOutputTypeDef
    privateEndpoint: PrivateEndpointOutputTypeDef
    privateEndpointManagedResources: list[ManagedResourceDetailsTypeDef]
    authorizationData: AuthorizationDataTypeDef
    protocolType: TargetProtocolTypeType
    certificateConfigurations: list[CertificateConfigurationTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateGatewayTargetResponseTypeDef(TypedDict):
    gatewayArn: str
    targetId: str
    createdAt: datetime
    updatedAt: datetime
    status: TargetStatusType
    statusReasons: list[str]
    name: str
    description: str
    targetConfiguration: TargetConfigurationOutputTypeDef
    credentialProviderConfigurations: list[CredentialProviderConfigurationOutputTypeDef]
    lastSynchronizedAt: datetime
    metadataConfiguration: MetadataConfigurationOutputTypeDef
    privateEndpoint: PrivateEndpointOutputTypeDef
    privateEndpointManagedResources: list[ManagedResourceDetailsTypeDef]
    authorizationData: AuthorizationDataTypeDef
    protocolType: TargetProtocolTypeType
    certificateConfigurations: list[CertificateConfigurationTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


TargetConfigurationUnionTypeDef = Union[
    TargetConfigurationTypeDef, TargetConfigurationOutputTypeDef
]


class EpisodicReflectionConfigurationTypeDef(TypedDict):
    namespaces: NotRequired[list[str]]
    namespaceTemplates: NotRequired[list[str]]
    memoryRecordSchema: NotRequired[MemoryRecordSchemaOutputTypeDef]


class EpisodicReflectionOverrideTypeDef(TypedDict):
    appendToPrompt: str
    modelId: str
    namespaces: NotRequired[list[str]]
    namespaceTemplates: NotRequired[list[str]]
    memoryRecordSchema: NotRequired[MemoryRecordSchemaOutputTypeDef]


class ExtractionConfigTypeDef(TypedDict):
    llmExtractionConfig: NotRequired[LlmExtractionConfigUnionTypeDef]


class CreateEvaluatorRequestTypeDef(TypedDict):
    evaluatorName: str
    evaluatorConfig: EvaluatorConfigUnionTypeDef
    level: EvaluatorLevelType
    clientToken: NotRequired[str]
    description: NotRequired[str]
    kmsKeyArn: NotRequired[str]
    tags: NotRequired[Mapping[str, str]]


class UpdateEvaluatorRequestTypeDef(TypedDict):
    evaluatorId: str
    clientToken: NotRequired[str]
    description: NotRequired[str]
    evaluatorConfig: NotRequired[EvaluatorConfigUnionTypeDef]
    level: NotRequired[EvaluatorLevelType]
    kmsKeyArn: NotRequired[str]


class CreateCapacityProviderInputTypeDef(TypedDict):
    name: str
    permissionsConfiguration: PermissionsConfigurationTypeDef
    computeConfiguration: ComputeConfigurationUnionTypeDef
    description: NotRequired[str]
    clientToken: NotRequired[str]
    tags: NotRequired[Mapping[str, str]]


class CreateGatewayRuleResponseTypeDef(TypedDict):
    ruleId: str
    gatewayArn: str
    priority: int
    conditions: list[ConditionOutputTypeDef]
    actions: list[ActionOutputTypeDef]
    description: str
    createdAt: datetime
    status: GatewayRuleStatusType
    system: SystemManagedBlockTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class GatewayRuleDetailTypeDef(TypedDict):
    ruleId: str
    gatewayArn: str
    priority: int
    actions: list[ActionOutputTypeDef]
    createdAt: datetime
    status: GatewayRuleStatusType
    conditions: NotRequired[list[ConditionOutputTypeDef]]
    description: NotRequired[str]
    system: NotRequired[SystemManagedBlockTypeDef]
    updatedAt: NotRequired[datetime]


class GetGatewayRuleResponseTypeDef(TypedDict):
    ruleId: str
    gatewayArn: str
    priority: int
    conditions: list[ConditionOutputTypeDef]
    actions: list[ActionOutputTypeDef]
    description: str
    createdAt: datetime
    status: GatewayRuleStatusType
    system: SystemManagedBlockTypeDef
    updatedAt: datetime
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateGatewayRuleResponseTypeDef(TypedDict):
    ruleId: str
    gatewayArn: str
    priority: int
    conditions: list[ConditionOutputTypeDef]
    actions: list[ActionOutputTypeDef]
    description: str
    createdAt: datetime
    status: GatewayRuleStatusType
    system: SystemManagedBlockTypeDef
    updatedAt: datetime
    ResponseMetadata: ResponseMetadataTypeDef


StaticRouteUnionTypeDef = Union[StaticRouteTypeDef, StaticRouteOutputTypeDef]
TargetTrafficSplitEntryUnionTypeDef = Union[
    TargetTrafficSplitEntryTypeDef, TargetTrafficSplitEntryOutputTypeDef
]
CustomJWTAuthorizerConfigurationUnionTypeDef = Union[
    CustomJWTAuthorizerConfigurationTypeDef, CustomJWTAuthorizerConfigurationOutputTypeDef
]


class Oauth2ProviderConfigInputTypeDef(TypedDict):
    customOauth2ProviderConfig: NotRequired[CustomOauth2ProviderConfigInputTypeDef]
    googleOauth2ProviderConfig: NotRequired[GoogleOauth2ProviderConfigInputTypeDef]
    githubOauth2ProviderConfig: NotRequired[GithubOauth2ProviderConfigInputTypeDef]
    slackOauth2ProviderConfig: NotRequired[SlackOauth2ProviderConfigInputTypeDef]
    salesforceOauth2ProviderConfig: NotRequired[SalesforceOauth2ProviderConfigInputTypeDef]
    microsoftOauth2ProviderConfig: NotRequired[MicrosoftOauth2ProviderConfigInputTypeDef]
    atlassianOauth2ProviderConfig: NotRequired[AtlassianOauth2ProviderConfigInputTypeDef]
    linkedinOauth2ProviderConfig: NotRequired[LinkedinOauth2ProviderConfigInputTypeDef]
    includedOauth2ProviderConfig: NotRequired[IncludedOauth2ProviderConfigInputTypeDef]


HarnessToolConfigurationUnionTypeDef = Union[
    HarnessToolConfigurationTypeDef, HarnessToolConfigurationOutputTypeDef
]
FromUrlSynchronizationConfigurationUnionTypeDef = Union[
    FromUrlSynchronizationConfigurationTypeDef, FromUrlSynchronizationConfigurationOutputTypeDef
]


class SynchronizeGatewayTargetsResponseTypeDef(TypedDict):
    targets: list[GatewayTargetTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class CreateGatewayTargetRequestTypeDef(TypedDict):
    gatewayIdentifier: str
    targetConfiguration: TargetConfigurationUnionTypeDef
    name: NotRequired[str]
    description: NotRequired[str]
    clientToken: NotRequired[str]
    credentialProviderConfigurations: NotRequired[
        Sequence[CredentialProviderConfigurationUnionTypeDef]
    ]
    metadataConfiguration: NotRequired[MetadataConfigurationUnionTypeDef]
    privateEndpoint: NotRequired[PrivateEndpointUnionTypeDef]
    certificateConfigurations: NotRequired[Sequence[CertificateConfigurationTypeDef]]


class UpdateGatewayTargetRequestTypeDef(TypedDict):
    gatewayIdentifier: str
    targetId: str
    targetConfiguration: TargetConfigurationUnionTypeDef
    name: NotRequired[str]
    description: NotRequired[str]
    credentialProviderConfigurations: NotRequired[
        Sequence[CredentialProviderConfigurationUnionTypeDef]
    ]
    metadataConfiguration: NotRequired[MetadataConfigurationUnionTypeDef]
    privateEndpoint: NotRequired[PrivateEndpointUnionTypeDef]
    certificateConfigurations: NotRequired[Sequence[CertificateConfigurationTypeDef]]


class CustomReflectionConfigurationTypeDef(TypedDict):
    episodicReflectionOverride: NotRequired[EpisodicReflectionOverrideTypeDef]


ExtractionConfigUnionTypeDef = Union[ExtractionConfigTypeDef, ExtractionConfigOutputTypeDef]


class ListGatewayRulesResponseTypeDef(TypedDict):
    gatewayRules: list[GatewayRuleDetailTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class WeightedRouteTypeDef(TypedDict):
    trafficSplit: Sequence[TargetTrafficSplitEntryUnionTypeDef]


class AuthorizerConfigurationTypeDef(TypedDict):
    customJWTAuthorizer: NotRequired[CustomJWTAuthorizerConfigurationUnionTypeDef]


class CreateOauth2CredentialProviderRequestTypeDef(TypedDict):
    name: str
    credentialProviderVendor: CredentialProviderVendorTypeType
    oauth2ProviderConfigInput: Oauth2ProviderConfigInputTypeDef
    tags: NotRequired[Mapping[str, str]]


class UpdateOauth2CredentialProviderRequestTypeDef(TypedDict):
    name: str
    credentialProviderVendor: CredentialProviderVendorTypeType
    oauth2ProviderConfigInput: Oauth2ProviderConfigInputTypeDef


HarnessToolTypeDef = TypedDict(
    "HarnessToolTypeDef",
    {
        "type": HarnessToolTypeType,
        "name": NotRequired[str],
        "config": NotRequired[HarnessToolConfigurationUnionTypeDef],
    },
)


class SynchronizationConfigurationTypeDef(TypedDict):
    fromUrl: NotRequired[FromUrlSynchronizationConfigurationUnionTypeDef]


class ReflectionConfigurationTypeDef(TypedDict):
    customReflectionConfiguration: NotRequired[CustomReflectionConfigurationTypeDef]
    episodicReflectionConfiguration: NotRequired[EpisodicReflectionConfigurationTypeDef]


MetadataSchemaEntryTypeDef = TypedDict(
    "MetadataSchemaEntryTypeDef",
    {
        "key": str,
        "type": NotRequired[MetadataValueTypeType],
        "extractionType": NotRequired[ExtractionTypeType],
        "extractionConfig": NotRequired[ExtractionConfigUnionTypeDef],
    },
)
WeightedRouteUnionTypeDef = Union[WeightedRouteTypeDef, WeightedRouteOutputTypeDef]
AuthorizerConfigurationUnionTypeDef = Union[
    AuthorizerConfigurationTypeDef, AuthorizerConfigurationOutputTypeDef
]
HarnessToolUnionTypeDef = Union[HarnessToolTypeDef, HarnessToolOutputTypeDef]
SynchronizationConfigurationUnionTypeDef = Union[
    SynchronizationConfigurationTypeDef, SynchronizationConfigurationOutputTypeDef
]
StrategyConfigurationTypeDef = TypedDict(
    "StrategyConfigurationTypeDef",
    {
        "type": NotRequired[OverrideTypeType],
        "extraction": NotRequired[ExtractionConfigurationTypeDef],
        "consolidation": NotRequired[ConsolidationConfigurationTypeDef],
        "reflection": NotRequired[ReflectionConfigurationTypeDef],
        "selfManagedConfiguration": NotRequired[SelfManagedConfigurationTypeDef],
    },
)
MetadataSchemaEntryUnionTypeDef = Union[
    MetadataSchemaEntryTypeDef, MetadataSchemaEntryOutputTypeDef
]


class RouteToTargetActionTypeDef(TypedDict):
    staticRoute: NotRequired[StaticRouteUnionTypeDef]
    weightedRoute: NotRequired[WeightedRouteUnionTypeDef]


class CreateAgentRuntimeRequestTypeDef(TypedDict):
    agentRuntimeName: str
    agentRuntimeArtifact: AgentRuntimeArtifactUnionTypeDef
    roleArn: str
    networkConfiguration: NotRequired[NetworkConfigurationUnionTypeDef]
    clientToken: NotRequired[str]
    description: NotRequired[str]
    authorizerConfiguration: NotRequired[AuthorizerConfigurationUnionTypeDef]
    requestHeaderConfiguration: NotRequired[RequestHeaderConfigurationUnionTypeDef]
    protocolConfiguration: NotRequired[ProtocolConfigurationTypeDef]
    lifecycleConfiguration: NotRequired[LifecycleConfigurationTypeDef]
    hooksConfiguration: NotRequired[RuntimeHooksConfigurationTypeDef]
    environmentVariables: NotRequired[Mapping[str, str]]
    filesystemConfigurations: NotRequired[Sequence[FilesystemConfigurationTypeDef]]
    capacityProviderConfiguration: NotRequired[CapacityProviderConfigurationTypeDef]
    cpuConfigurations: NotRequired[Sequence[CpuConfigurationTypeDef]]
    tags: NotRequired[Mapping[str, str]]
    platformVersion: NotRequired[str]
    allowedPorts: NotRequired[Sequence[AllowedPortTypeDef]]
    resourceConfigurations: NotRequired[Sequence[ResourceConfigurationTypeDef]]
    workloadIdentityTemplateArn: NotRequired[str]


class CreateGatewayRequestTypeDef(TypedDict):
    name: str
    roleArn: str
    authorizerType: AuthorizerTypeType
    description: NotRequired[str]
    clientToken: NotRequired[str]
    protocolType: NotRequired[Literal["MCP"]]
    protocolConfiguration: NotRequired[GatewayProtocolConfigurationUnionTypeDef]
    authorizerConfiguration: NotRequired[AuthorizerConfigurationUnionTypeDef]
    kmsKeyArn: NotRequired[str]
    interceptorConfigurations: NotRequired[Sequence[GatewayInterceptorConfigurationUnionTypeDef]]
    policyEngineConfiguration: NotRequired[GatewayPolicyEngineConfigurationTypeDef]
    exceptionLevel: NotRequired[Literal["DEBUG"]]
    tags: NotRequired[Mapping[str, str]]
    domainOverride: NotRequired[DomainOverrideUnionTypeDef]
    workloadIdentityTemplateArn: NotRequired[str]


class CreatePaymentManagerRequestTypeDef(TypedDict):
    name: str
    authorizerType: PaymentsAuthorizerTypeType
    roleArn: str
    description: NotRequired[str]
    authorizerConfiguration: NotRequired[AuthorizerConfigurationUnionTypeDef]
    clientToken: NotRequired[str]
    tags: NotRequired[Mapping[str, str]]
    kmsKeyArn: NotRequired[str]


class CreateRegistryRequestTypeDef(TypedDict):
    name: str
    description: NotRequired[str]
    authorizerType: NotRequired[RegistryAuthorizerTypeType]
    authorizerConfiguration: NotRequired[AuthorizerConfigurationUnionTypeDef]
    clientToken: NotRequired[str]
    approvalConfiguration: NotRequired[ApprovalConfigurationTypeDef]


class UpdateAgentRuntimeRequestTypeDef(TypedDict):
    agentRuntimeId: str
    agentRuntimeArtifact: AgentRuntimeArtifactUnionTypeDef
    roleArn: str
    networkConfiguration: NotRequired[NetworkConfigurationUnionTypeDef]
    description: NotRequired[str]
    authorizerConfiguration: NotRequired[AuthorizerConfigurationUnionTypeDef]
    requestHeaderConfiguration: NotRequired[RequestHeaderConfigurationUnionTypeDef]
    protocolConfiguration: NotRequired[ProtocolConfigurationTypeDef]
    lifecycleConfiguration: NotRequired[LifecycleConfigurationTypeDef]
    hooksConfiguration: NotRequired[RuntimeHooksConfigurationTypeDef]
    metadataConfiguration: NotRequired[RuntimeMetadataConfigurationTypeDef]
    environmentVariables: NotRequired[Mapping[str, str]]
    filesystemConfigurations: NotRequired[Sequence[FilesystemConfigurationTypeDef]]
    capacityProviderConfiguration: NotRequired[CapacityProviderConfigurationTypeDef]
    platformVersion: NotRequired[str]
    allowedPorts: NotRequired[Sequence[AllowedPortTypeDef]]
    resourceConfigurations: NotRequired[Sequence[ResourceConfigurationTypeDef]]
    clientToken: NotRequired[str]
    cpuConfigurations: NotRequired[Sequence[CpuConfigurationTypeDef]]
    workloadIdentityTemplateArn: NotRequired[str]


class UpdateGatewayRequestTypeDef(TypedDict):
    gatewayIdentifier: str
    name: str
    roleArn: str
    authorizerType: AuthorizerTypeType
    description: NotRequired[str]
    protocolType: NotRequired[Literal["MCP"]]
    protocolConfiguration: NotRequired[GatewayProtocolConfigurationUnionTypeDef]
    authorizerConfiguration: NotRequired[AuthorizerConfigurationUnionTypeDef]
    kmsKeyArn: NotRequired[str]
    customTransformConfiguration: NotRequired[CustomTransformConfigurationTypeDef]
    interceptorConfigurations: NotRequired[Sequence[GatewayInterceptorConfigurationUnionTypeDef]]
    policyEngineConfiguration: NotRequired[GatewayPolicyEngineConfigurationTypeDef]
    exceptionLevel: NotRequired[Literal["DEBUG"]]
    wafConfiguration: NotRequired[WafConfigurationTypeDef]
    domainOverride: NotRequired[DomainOverrideUnionTypeDef]
    workloadIdentityTemplateArn: NotRequired[str]


class UpdatePaymentManagerRequestTypeDef(TypedDict):
    paymentManagerId: str
    description: NotRequired[str]
    authorizerType: NotRequired[PaymentsAuthorizerTypeType]
    authorizerConfiguration: NotRequired[AuthorizerConfigurationUnionTypeDef]
    roleArn: NotRequired[str]
    clientToken: NotRequired[str]
    kmsKeyArn: NotRequired[str]


class UpdatedAuthorizerConfigurationTypeDef(TypedDict):
    optionalValue: NotRequired[AuthorizerConfigurationUnionTypeDef]


class CreateHarnessRequestTypeDef(TypedDict):
    harnessName: str
    executionRoleArn: str
    clientToken: NotRequired[str]
    environment: NotRequired[HarnessEnvironmentProviderRequestTypeDef]
    environmentArtifact: NotRequired[HarnessEnvironmentArtifactTypeDef]
    environmentVariables: NotRequired[Mapping[str, str]]
    authorizerConfiguration: NotRequired[AuthorizerConfigurationUnionTypeDef]
    model: NotRequired[HarnessModelConfigurationUnionTypeDef]
    systemPrompt: NotRequired[Sequence[HarnessSystemContentBlockTypeDef]]
    tools: NotRequired[Sequence[HarnessToolUnionTypeDef]]
    skills: NotRequired[Sequence[HarnessSkillUnionTypeDef]]
    allowedTools: NotRequired[Sequence[str]]
    memory: NotRequired[HarnessMemoryConfigurationUnionTypeDef]
    truncation: NotRequired[HarnessTruncationConfigurationTypeDef]
    hooks: NotRequired[Sequence[HarnessHookTypeDef]]
    maxIterations: NotRequired[int]
    maxTokens: NotRequired[int]
    timeoutSeconds: NotRequired[int]
    tags: NotRequired[Mapping[str, str]]


class CreateRegistryRecordRequestTypeDef(TypedDict):
    registryId: str
    name: str
    descriptorType: DescriptorTypeType
    description: NotRequired[str]
    descriptors: NotRequired[DescriptorsTypeDef]
    recordVersion: NotRequired[str]
    synchronizationType: NotRequired[Literal["URL"]]
    synchronizationConfiguration: NotRequired[SynchronizationConfigurationUnionTypeDef]
    clientToken: NotRequired[str]


class UpdatedSynchronizationConfigurationTypeDef(TypedDict):
    optionalValue: NotRequired[SynchronizationConfigurationUnionTypeDef]


MemoryStrategyTypeDef = TypedDict(
    "MemoryStrategyTypeDef",
    {
        "strategyId": str,
        "name": str,
        "type": MemoryStrategyTypeType,
        "namespaces": list[str],
        "namespaceTemplates": list[str],
        "description": NotRequired[str],
        "configuration": NotRequired[StrategyConfigurationTypeDef],
        "createdAt": NotRequired[datetime],
        "updatedAt": NotRequired[datetime],
        "status": NotRequired[MemoryStrategyStatusType],
        "memoryRecordSchema": NotRequired[MemoryRecordSchemaOutputTypeDef],
        "recordExpiryDurationDays": NotRequired[int],
    },
)


class MemoryRecordSchemaTypeDef(TypedDict):
    metadataSchema: NotRequired[Sequence[MetadataSchemaEntryUnionTypeDef]]


RouteToTargetActionUnionTypeDef = Union[
    RouteToTargetActionTypeDef, RouteToTargetActionOutputTypeDef
]


class UpdateHarnessRequestTypeDef(TypedDict):
    harnessId: str
    clientToken: NotRequired[str]
    executionRoleArn: NotRequired[str]
    environment: NotRequired[HarnessEnvironmentProviderRequestTypeDef]
    environmentArtifact: NotRequired[UpdatedHarnessEnvironmentArtifactTypeDef]
    environmentVariables: NotRequired[Mapping[str, str]]
    authorizerConfiguration: NotRequired[UpdatedAuthorizerConfigurationTypeDef]
    model: NotRequired[HarnessModelConfigurationUnionTypeDef]
    systemPrompt: NotRequired[Sequence[HarnessSystemContentBlockTypeDef]]
    tools: NotRequired[Sequence[HarnessToolUnionTypeDef]]
    skills: NotRequired[Sequence[HarnessSkillUnionTypeDef]]
    allowedTools: NotRequired[Sequence[str]]
    memory: NotRequired[UpdatedHarnessMemoryConfigurationTypeDef]
    truncation: NotRequired[HarnessTruncationConfigurationTypeDef]
    hooks: NotRequired[Sequence[HarnessHookTypeDef]]
    maxIterations: NotRequired[int]
    maxTokens: NotRequired[int]
    timeoutSeconds: NotRequired[int]


class UpdateRegistryRequestTypeDef(TypedDict):
    registryId: str
    name: NotRequired[str]
    description: NotRequired[UpdatedDescriptionTypeDef]
    authorizerConfiguration: NotRequired[UpdatedAuthorizerConfigurationTypeDef]
    approvalConfiguration: NotRequired[UpdatedApprovalConfigurationTypeDef]


class UpdateRegistryRecordRequestTypeDef(TypedDict):
    registryId: str
    recordId: str
    name: NotRequired[str]
    description: NotRequired[UpdatedDescriptionTypeDef]
    descriptorType: NotRequired[DescriptorTypeType]
    descriptors: NotRequired[UpdatedDescriptorsTypeDef]
    recordVersion: NotRequired[str]
    synchronizationType: NotRequired[UpdatedSynchronizationTypeTypeDef]
    synchronizationConfiguration: NotRequired[UpdatedSynchronizationConfigurationTypeDef]
    triggerSynchronization: NotRequired[bool]


MemoryTypeDef = TypedDict(
    "MemoryTypeDef",
    {
        "arn": str,
        "id": str,
        "name": str,
        "eventExpiryDuration": int,
        "status": MemoryStatusType,
        "createdAt": datetime,
        "updatedAt": datetime,
        "description": NotRequired[str],
        "encryptionKeyArn": NotRequired[str],
        "memoryExecutionRoleArn": NotRequired[str],
        "failureReason": NotRequired[str],
        "strategies": NotRequired[list[MemoryStrategyTypeDef]],
        "indexedKeys": NotRequired[list[IndexedKeyTypeDef]],
        "namespaceKeys": NotRequired[list[NamespaceKeyEntryOutputTypeDef]],
        "streamDeliveryResources": NotRequired[StreamDeliveryResourcesOutputTypeDef],
        "managedByResourceArn": NotRequired[str],
    },
)
MemoryRecordSchemaUnionTypeDef = Union[MemoryRecordSchemaTypeDef, MemoryRecordSchemaOutputTypeDef]


class ActionTypeDef(TypedDict):
    configurationBundle: NotRequired[ConfigurationBundleActionUnionTypeDef]
    routeToTarget: NotRequired[RouteToTargetActionUnionTypeDef]


class CreateMemoryOutputTypeDef(TypedDict):
    memory: MemoryTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class GetMemoryOutputTypeDef(TypedDict):
    memory: MemoryTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateMemoryOutputTypeDef(TypedDict):
    memory: MemoryTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class EpisodicOverrideReflectionConfigurationInputTypeDef(TypedDict):
    appendToPrompt: str
    modelId: str
    namespaces: NotRequired[Sequence[str]]
    namespaceTemplates: NotRequired[Sequence[str]]
    memoryRecordSchema: NotRequired[MemoryRecordSchemaUnionTypeDef]


class EpisodicReflectionConfigurationInputTypeDef(TypedDict):
    namespaces: NotRequired[Sequence[str]]
    namespaceTemplates: NotRequired[Sequence[str]]
    memoryRecordSchema: NotRequired[MemoryRecordSchemaUnionTypeDef]


class SemanticMemoryStrategyInputTypeDef(TypedDict):
    name: str
    description: NotRequired[str]
    namespaces: NotRequired[Sequence[str]]
    namespaceTemplates: NotRequired[Sequence[str]]
    memoryRecordSchema: NotRequired[MemoryRecordSchemaUnionTypeDef]
    recordExpirySpecification: NotRequired[RecordExpirySpecificationTypeDef]


class SummaryMemoryStrategyInputTypeDef(TypedDict):
    name: str
    description: NotRequired[str]
    namespaces: NotRequired[Sequence[str]]
    namespaceTemplates: NotRequired[Sequence[str]]
    memoryRecordSchema: NotRequired[MemoryRecordSchemaUnionTypeDef]
    recordExpirySpecification: NotRequired[RecordExpirySpecificationTypeDef]


class UserPreferenceMemoryStrategyInputTypeDef(TypedDict):
    name: str
    description: NotRequired[str]
    namespaces: NotRequired[Sequence[str]]
    namespaceTemplates: NotRequired[Sequence[str]]
    memoryRecordSchema: NotRequired[MemoryRecordSchemaUnionTypeDef]
    recordExpirySpecification: NotRequired[RecordExpirySpecificationTypeDef]


ActionUnionTypeDef = Union[ActionTypeDef, ActionOutputTypeDef]


class CustomReflectionConfigurationInputTypeDef(TypedDict):
    episodicReflectionOverride: NotRequired[EpisodicOverrideReflectionConfigurationInputTypeDef]


class EpisodicOverrideConfigurationInputTypeDef(TypedDict):
    extraction: NotRequired[EpisodicOverrideExtractionConfigurationInputTypeDef]
    consolidation: NotRequired[EpisodicOverrideConsolidationConfigurationInputTypeDef]
    reflection: NotRequired[EpisodicOverrideReflectionConfigurationInputTypeDef]


class EpisodicMemoryStrategyInputTypeDef(TypedDict):
    name: str
    description: NotRequired[str]
    namespaces: NotRequired[Sequence[str]]
    namespaceTemplates: NotRequired[Sequence[str]]
    reflectionConfiguration: NotRequired[EpisodicReflectionConfigurationInputTypeDef]
    memoryRecordSchema: NotRequired[MemoryRecordSchemaUnionTypeDef]
    recordExpirySpecification: NotRequired[RecordExpirySpecificationTypeDef]


class CreateGatewayRuleRequestTypeDef(TypedDict):
    gatewayIdentifier: str
    priority: int
    actions: Sequence[ActionUnionTypeDef]
    clientToken: NotRequired[str]
    conditions: NotRequired[Sequence[ConditionUnionTypeDef]]
    description: NotRequired[str]


class UpdateGatewayRuleRequestTypeDef(TypedDict):
    gatewayIdentifier: str
    ruleId: str
    priority: NotRequired[int]
    conditions: NotRequired[Sequence[ConditionUnionTypeDef]]
    actions: NotRequired[Sequence[ActionUnionTypeDef]]
    description: NotRequired[str]


class ModifyReflectionConfigurationTypeDef(TypedDict):
    episodicReflectionConfiguration: NotRequired[EpisodicReflectionConfigurationInputTypeDef]
    customReflectionConfiguration: NotRequired[CustomReflectionConfigurationInputTypeDef]


class CustomConfigurationInputTypeDef(TypedDict):
    semanticOverride: NotRequired[SemanticOverrideConfigurationInputTypeDef]
    summaryOverride: NotRequired[SummaryOverrideConfigurationInputTypeDef]
    userPreferenceOverride: NotRequired[UserPreferenceOverrideConfigurationInputTypeDef]
    episodicOverride: NotRequired[EpisodicOverrideConfigurationInputTypeDef]
    selfManagedConfiguration: NotRequired[SelfManagedConfigurationInputTypeDef]


class ModifyStrategyConfigurationTypeDef(TypedDict):
    extraction: NotRequired[ModifyExtractionConfigurationTypeDef]
    consolidation: NotRequired[ModifyConsolidationConfigurationTypeDef]
    reflection: NotRequired[ModifyReflectionConfigurationTypeDef]
    selfManagedConfiguration: NotRequired[ModifySelfManagedConfigurationTypeDef]


class CustomMemoryStrategyInputTypeDef(TypedDict):
    name: str
    description: NotRequired[str]
    namespaces: NotRequired[Sequence[str]]
    namespaceTemplates: NotRequired[Sequence[str]]
    configuration: NotRequired[CustomConfigurationInputTypeDef]
    memoryRecordSchema: NotRequired[MemoryRecordSchemaUnionTypeDef]
    recordExpirySpecification: NotRequired[RecordExpirySpecificationTypeDef]


class ModifyMemoryStrategyInputTypeDef(TypedDict):
    memoryStrategyId: str
    description: NotRequired[str]
    namespaces: NotRequired[Sequence[str]]
    namespaceTemplates: NotRequired[Sequence[str]]
    configuration: NotRequired[ModifyStrategyConfigurationTypeDef]
    memoryRecordSchema: NotRequired[MemoryRecordSchemaUnionTypeDef]
    recordExpirySpecification: NotRequired[RecordExpirySpecificationTypeDef]


class MemoryStrategyInputTypeDef(TypedDict):
    semanticMemoryStrategy: NotRequired[SemanticMemoryStrategyInputTypeDef]
    summaryMemoryStrategy: NotRequired[SummaryMemoryStrategyInputTypeDef]
    userPreferenceMemoryStrategy: NotRequired[UserPreferenceMemoryStrategyInputTypeDef]
    customMemoryStrategy: NotRequired[CustomMemoryStrategyInputTypeDef]
    episodicMemoryStrategy: NotRequired[EpisodicMemoryStrategyInputTypeDef]


class CreateMemoryInputTypeDef(TypedDict):
    name: str
    eventExpiryDuration: int
    clientToken: NotRequired[str]
    description: NotRequired[str]
    encryptionKeyArn: NotRequired[str]
    memoryExecutionRoleArn: NotRequired[str]
    memoryStrategies: NotRequired[Sequence[MemoryStrategyInputTypeDef]]
    indexedKeys: NotRequired[Sequence[IndexedKeyTypeDef]]
    namespaceKeys: NotRequired[Sequence[NamespaceKeyEntryUnionTypeDef]]
    streamDeliveryResources: NotRequired[StreamDeliveryResourcesUnionTypeDef]
    tags: NotRequired[Mapping[str, str]]


class ModifyMemoryStrategiesTypeDef(TypedDict):
    addMemoryStrategies: NotRequired[Sequence[MemoryStrategyInputTypeDef]]
    modifyMemoryStrategies: NotRequired[Sequence[ModifyMemoryStrategyInputTypeDef]]
    deleteMemoryStrategies: NotRequired[Sequence[DeleteMemoryStrategyInputTypeDef]]


class UpdateMemoryInputTypeDef(TypedDict):
    memoryId: str
    clientToken: NotRequired[str]
    description: NotRequired[str]
    eventExpiryDuration: NotRequired[int]
    memoryExecutionRoleArn: NotRequired[str]
    memoryStrategies: NotRequired[ModifyMemoryStrategiesTypeDef]
    addIndexedKeys: NotRequired[Sequence[IndexedKeyTypeDef]]
    namespaceKeys: NotRequired[Sequence[NamespaceKeyEntryUnionTypeDef]]
    streamDeliveryResources: NotRequired[StreamDeliveryResourcesUnionTypeDef]
