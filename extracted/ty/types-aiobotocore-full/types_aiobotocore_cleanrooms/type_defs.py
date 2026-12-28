"""
Type annotations for cleanrooms service type definitions.

[Documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_cleanrooms/type_defs/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from types_aiobotocore_cleanrooms.type_defs import AccessBudgetDetailsTypeDef

    data: AccessBudgetDetailsTypeDef = ...
    ```
"""

from __future__ import annotations

import sys
from collections.abc import Mapping, Sequence
from datetime import datetime
from typing import Any, Union

from .literals import (
    AccessBudgetTypeType,
    AdditionalAnalysesType,
    AggregateFunctionNameType,
    AllowedAggregateExpressionTypeType,
    AnalysisFormatType,
    AnalysisLogExportStatusType,
    AnalysisMethodType,
    AnalysisRuleTypeType,
    AnalysisTemplateValidationStatusType,
    AnalysisTypeType,
    AnalyticsEngineType,
    ApprovalStatusType,
    AutoApprovedChangeTypeType,
    AutoRefreshModeType,
    BaseTableDependencyTypeType,
    BaseTableParentTypeType,
    ChangeRequestActionType,
    ChangeRequestStatusType,
    ChangeSpecificationTypeType,
    ChangeTypeType,
    CollaborationJobLogStatusType,
    CollaborationQueryLogStatusType,
    CommercialRegionType,
    ConfiguredTableAnalysisRuleTypeType,
    ConfiguredTableAssociationAnalysisRuleTypeType,
    CustomMLMemberAbilityType,
    DifferentialPrivacyAggregationTypeType,
    FilterableMemberStatusType,
    IdNamespaceTypeType,
    IntermediateTableStatusType,
    IntermediateTableVersionStatusType,
    JobTypeType,
    JoinOperatorType,
    MemberAbilityType,
    MembershipJobLogStatusType,
    MembershipQueryLogStatusType,
    MembershipStatusType,
    MemberStatusType,
    ParameterTypeType,
    PopulateIntermediateTableAnalysisTypeType,
    PrivacyBudgetTemplateAutoRefreshType,
    PrivacyBudgetTypeType,
    ProtectedJobStatusType,
    ProtectedJobWorkerComputeTypeType,
    ProtectedQueryStatusType,
    ResourceStatusType,
    ResultFormatType,
    ScalarFunctionsType,
    SchemaStatusReasonCodeType,
    SchemaStatusType,
    SchemaTypeType,
    SelectedAnalysisMethodType,
    SupportedS3RegionType,
    SyntheticDataColumnTypeType,
    TableReferenceTypeType,
    WorkerComputeTypeType,
)

if sys.version_info >= (3, 12):
    from typing import Literal, NotRequired, TypedDict
else:
    from typing_extensions import Literal, NotRequired, TypedDict


__all__ = (
    "AccessBudgetDetailsTypeDef",
    "AccessBudgetTypeDef",
    "AccessBudgetsPrivacyTemplateParametersInputTypeDef",
    "AccessBudgetsPrivacyTemplateParametersOutputTypeDef",
    "AccessBudgetsPrivacyTemplateUpdateParametersTypeDef",
    "AggregateColumnOutputTypeDef",
    "AggregateColumnTypeDef",
    "AggregationConstraintTypeDef",
    "AggregationThresholdOutputTypeDef",
    "AggregationThresholdTypeDef",
    "AnalysisLogExportErrorTypeDef",
    "AnalysisLogExportOutputConfigurationTypeDef",
    "AnalysisLogExportResultConfigurationTypeDef",
    "AnalysisLogExportS3OutputConfigurationTypeDef",
    "AnalysisLogExportSummaryTypeDef",
    "AnalysisLogExportTypeDef",
    "AnalysisParameterTypeDef",
    "AnalysisRuleAggregationOutputTypeDef",
    "AnalysisRuleAggregationTypeDef",
    "AnalysisRuleCustomOutputTypeDef",
    "AnalysisRuleCustomTypeDef",
    "AnalysisRuleIdMappingTableTypeDef",
    "AnalysisRuleListOutputTypeDef",
    "AnalysisRuleListTypeDef",
    "AnalysisRulePolicyTypeDef",
    "AnalysisRulePolicyV1TypeDef",
    "AnalysisRuleTypeDef",
    "AnalysisSchemaOutputTypeDef",
    "AnalysisSchemaTypeDef",
    "AnalysisSchemaUnionTypeDef",
    "AnalysisSourceMetadataTypeDef",
    "AnalysisSourceOutputTypeDef",
    "AnalysisSourceTypeDef",
    "AnalysisSourceUnionTypeDef",
    "AnalysisTemplateArtifactMetadataTypeDef",
    "AnalysisTemplateArtifactTypeDef",
    "AnalysisTemplateArtifactsOutputTypeDef",
    "AnalysisTemplateArtifactsTypeDef",
    "AnalysisTemplateSummaryTypeDef",
    "AnalysisTemplateTypeDef",
    "AnalysisTemplateValidationStatusDetailTypeDef",
    "AnalysisTemplateValidationStatusReasonTypeDef",
    "ApprovalStatusDetailsTypeDef",
    "AthenaTableReferenceTypeDef",
    "BatchGetCollaborationAnalysisTemplateErrorTypeDef",
    "BatchGetCollaborationAnalysisTemplateInputTypeDef",
    "BatchGetCollaborationAnalysisTemplateOutputTypeDef",
    "BatchGetSchemaAnalysisRuleErrorTypeDef",
    "BatchGetSchemaAnalysisRuleInputTypeDef",
    "BatchGetSchemaAnalysisRuleOutputTypeDef",
    "BatchGetSchemaErrorTypeDef",
    "BatchGetSchemaInputTypeDef",
    "BatchGetSchemaOutputTypeDef",
    "BilledJobResourceUtilizationTypeDef",
    "BilledResourceUtilizationTypeDef",
    "BudgetParameterTypeDef",
    "ChangeInputTypeDef",
    "ChangeSpecificationOutputTypeDef",
    "ChangeSpecificationTypeDef",
    "ChangeSpecificationUnionTypeDef",
    "ChangeTypeDef",
    "ChildResourceTypeDef",
    "CollaborationAnalysisTemplateSummaryTypeDef",
    "CollaborationAnalysisTemplateTypeDef",
    "CollaborationChangeRequestSummaryTypeDef",
    "CollaborationChangeRequestTypeDef",
    "CollaborationChangeSpecificationOutputTypeDef",
    "CollaborationChangeSpecificationTypeDef",
    "CollaborationChangeSpecificationUnionTypeDef",
    "CollaborationConfiguredAudienceModelAssociationSummaryTypeDef",
    "CollaborationConfiguredAudienceModelAssociationTypeDef",
    "CollaborationIdNamespaceAssociationSummaryTypeDef",
    "CollaborationIdNamespaceAssociationTypeDef",
    "CollaborationPrivacyBudgetSummaryTypeDef",
    "CollaborationPrivacyBudgetTemplateSummaryTypeDef",
    "CollaborationPrivacyBudgetTemplateTypeDef",
    "CollaborationSummaryTypeDef",
    "CollaborationTypeDef",
    "ColumnClassificationDetailsOutputTypeDef",
    "ColumnClassificationDetailsTypeDef",
    "ColumnLineageEntryTypeDef",
    "ColumnTypeDef",
    "ComparisonControlsOutputTypeDef",
    "ComparisonControlsTypeDef",
    "ComputeConfigurationOutputTypeDef",
    "ComputeConfigurationTypeDef",
    "ComputeConfigurationUnionTypeDef",
    "ConfigurationDetailsTypeDef",
    "ConfiguredAudienceModelAssociationSummaryTypeDef",
    "ConfiguredAudienceModelAssociationTypeDef",
    "ConfiguredTableAnalysisRulePolicyOutputTypeDef",
    "ConfiguredTableAnalysisRulePolicyTypeDef",
    "ConfiguredTableAnalysisRulePolicyUnionTypeDef",
    "ConfiguredTableAnalysisRulePolicyV1OutputTypeDef",
    "ConfiguredTableAnalysisRulePolicyV1TypeDef",
    "ConfiguredTableAnalysisRuleTypeDef",
    "ConfiguredTableAssociationAnalysisRuleAggregationOutputTypeDef",
    "ConfiguredTableAssociationAnalysisRuleAggregationTypeDef",
    "ConfiguredTableAssociationAnalysisRuleCustomOutputTypeDef",
    "ConfiguredTableAssociationAnalysisRuleCustomTypeDef",
    "ConfiguredTableAssociationAnalysisRuleListOutputTypeDef",
    "ConfiguredTableAssociationAnalysisRuleListTypeDef",
    "ConfiguredTableAssociationAnalysisRulePolicyOutputTypeDef",
    "ConfiguredTableAssociationAnalysisRulePolicyTypeDef",
    "ConfiguredTableAssociationAnalysisRulePolicyUnionTypeDef",
    "ConfiguredTableAssociationAnalysisRulePolicyV1OutputTypeDef",
    "ConfiguredTableAssociationAnalysisRulePolicyV1TypeDef",
    "ConfiguredTableAssociationAnalysisRuleTypeDef",
    "ConfiguredTableAssociationSchemaTypePropertiesTypeDef",
    "ConfiguredTableAssociationSummaryTypeDef",
    "ConfiguredTableAssociationTypeDef",
    "ConfiguredTableSummaryTypeDef",
    "ConfiguredTableTypeDef",
    "ConsolidatedPolicyAggregationTypeDef",
    "ConsolidatedPolicyCustomTypeDef",
    "ConsolidatedPolicyListTypeDef",
    "ConsolidatedPolicyTypeDef",
    "ConsolidatedPolicyV1TypeDef",
    "CreateAnalysisTemplateInputTypeDef",
    "CreateAnalysisTemplateOutputTypeDef",
    "CreateCollaborationChangeRequestInputTypeDef",
    "CreateCollaborationChangeRequestOutputTypeDef",
    "CreateCollaborationInputTypeDef",
    "CreateCollaborationOutputTypeDef",
    "CreateConfiguredAudienceModelAssociationInputTypeDef",
    "CreateConfiguredAudienceModelAssociationOutputTypeDef",
    "CreateConfiguredTableAnalysisRuleInputTypeDef",
    "CreateConfiguredTableAnalysisRuleOutputTypeDef",
    "CreateConfiguredTableAssociationAnalysisRuleInputTypeDef",
    "CreateConfiguredTableAssociationAnalysisRuleOutputTypeDef",
    "CreateConfiguredTableAssociationInputTypeDef",
    "CreateConfiguredTableAssociationOutputTypeDef",
    "CreateConfiguredTableInputTypeDef",
    "CreateConfiguredTableOutputTypeDef",
    "CreateIdMappingTableInputTypeDef",
    "CreateIdMappingTableOutputTypeDef",
    "CreateIdNamespaceAssociationInputTypeDef",
    "CreateIdNamespaceAssociationOutputTypeDef",
    "CreateIntermediateTableAnalysisRuleInputTypeDef",
    "CreateIntermediateTableAnalysisRuleOutputTypeDef",
    "CreateIntermediateTableInputTypeDef",
    "CreateIntermediateTableOutputTypeDef",
    "CreateMembershipInputTypeDef",
    "CreateMembershipOutputTypeDef",
    "CreatePrivacyBudgetTemplateInputTypeDef",
    "CreatePrivacyBudgetTemplateOutputTypeDef",
    "DataEncryptionMetadataTypeDef",
    "DatabricksConnectionTypeTypeDef",
    "DatabricksDeltaSharingConnectionTypeDef",
    "DatabricksTableReferenceTypeDef",
    "DeleteAnalysisTemplateInputTypeDef",
    "DeleteCollaborationInputTypeDef",
    "DeleteConfiguredAudienceModelAssociationInputTypeDef",
    "DeleteConfiguredTableAnalysisRuleInputTypeDef",
    "DeleteConfiguredTableAssociationAnalysisRuleInputTypeDef",
    "DeleteConfiguredTableAssociationInputTypeDef",
    "DeleteConfiguredTableInputTypeDef",
    "DeleteIdMappingTableInputTypeDef",
    "DeleteIdNamespaceAssociationInputTypeDef",
    "DeleteIntermediateTableAnalysisRuleInputTypeDef",
    "DeleteIntermediateTableInputTypeDef",
    "DeleteMemberInputTypeDef",
    "DeleteMembershipInputTypeDef",
    "DeletePrivacyBudgetTemplateInputTypeDef",
    "DifferentialPrivacyColumnTypeDef",
    "DifferentialPrivacyConfigurationOutputTypeDef",
    "DifferentialPrivacyConfigurationTypeDef",
    "DifferentialPrivacyParametersTypeDef",
    "DifferentialPrivacyPreviewAggregationTypeDef",
    "DifferentialPrivacyPreviewParametersInputTypeDef",
    "DifferentialPrivacyPrivacyBudgetAggregationTypeDef",
    "DifferentialPrivacyPrivacyBudgetTypeDef",
    "DifferentialPrivacyPrivacyImpactTypeDef",
    "DifferentialPrivacySensitivityParametersTypeDef",
    "DifferentialPrivacyTemplateParametersInputTypeDef",
    "DifferentialPrivacyTemplateParametersOutputTypeDef",
    "DifferentialPrivacyTemplateUpdateParametersTypeDef",
    "DirectAnalysisConfigurationDetailsTypeDef",
    "DisallowIntermediateTableInputTypeDef",
    "ErrorMessageConfigurationTypeDef",
    "GetAnalysisLogExportInputTypeDef",
    "GetAnalysisLogExportOutputTypeDef",
    "GetAnalysisTemplateInputTypeDef",
    "GetAnalysisTemplateOutputTypeDef",
    "GetCollaborationAnalysisTemplateInputTypeDef",
    "GetCollaborationAnalysisTemplateOutputTypeDef",
    "GetCollaborationChangeRequestInputTypeDef",
    "GetCollaborationChangeRequestOutputTypeDef",
    "GetCollaborationConfiguredAudienceModelAssociationInputTypeDef",
    "GetCollaborationConfiguredAudienceModelAssociationOutputTypeDef",
    "GetCollaborationIdNamespaceAssociationInputTypeDef",
    "GetCollaborationIdNamespaceAssociationOutputTypeDef",
    "GetCollaborationInputTypeDef",
    "GetCollaborationOutputTypeDef",
    "GetCollaborationPrivacyBudgetTemplateInputTypeDef",
    "GetCollaborationPrivacyBudgetTemplateOutputTypeDef",
    "GetConfiguredAudienceModelAssociationInputTypeDef",
    "GetConfiguredAudienceModelAssociationOutputTypeDef",
    "GetConfiguredTableAnalysisRuleInputTypeDef",
    "GetConfiguredTableAnalysisRuleOutputTypeDef",
    "GetConfiguredTableAssociationAnalysisRuleInputTypeDef",
    "GetConfiguredTableAssociationAnalysisRuleOutputTypeDef",
    "GetConfiguredTableAssociationInputTypeDef",
    "GetConfiguredTableAssociationOutputTypeDef",
    "GetConfiguredTableInputTypeDef",
    "GetConfiguredTableOutputTypeDef",
    "GetIdMappingTableInputTypeDef",
    "GetIdMappingTableOutputTypeDef",
    "GetIdNamespaceAssociationInputTypeDef",
    "GetIdNamespaceAssociationOutputTypeDef",
    "GetIntermediateTableAnalysisRuleInputTypeDef",
    "GetIntermediateTableAnalysisRuleOutputTypeDef",
    "GetIntermediateTableInputTypeDef",
    "GetIntermediateTableOutputTypeDef",
    "GetMembershipInputTypeDef",
    "GetMembershipOutputTypeDef",
    "GetPrivacyBudgetTemplateInputTypeDef",
    "GetPrivacyBudgetTemplateOutputTypeDef",
    "GetProtectedJobInputTypeDef",
    "GetProtectedJobOutputTypeDef",
    "GetProtectedQueryInputTypeDef",
    "GetProtectedQueryOutputTypeDef",
    "GetSchemaAnalysisRuleInputTypeDef",
    "GetSchemaAnalysisRuleOutputTypeDef",
    "GetSchemaInputTypeDef",
    "GetSchemaOutputTypeDef",
    "GlueTableReferenceTypeDef",
    "HashTypeDef",
    "IdMappingConfigTypeDef",
    "IdMappingTableInputReferenceConfigTypeDef",
    "IdMappingTableInputReferencePropertiesTypeDef",
    "IdMappingTableInputSourceTypeDef",
    "IdMappingTableSchemaTypePropertiesTypeDef",
    "IdMappingTableSummaryTypeDef",
    "IdMappingTableTypeDef",
    "IdNamespaceAssociationInputReferenceConfigTypeDef",
    "IdNamespaceAssociationInputReferencePropertiesSummaryTypeDef",
    "IdNamespaceAssociationInputReferencePropertiesTypeDef",
    "IdNamespaceAssociationSummaryTypeDef",
    "IdNamespaceAssociationTypeDef",
    "InheritedAdditionalAnalysesSourceTypeDef",
    "InheritedAdditionalAnalysesTypeDef",
    "InheritedAllowedAdditionalAnalysesSourceTypeDef",
    "InheritedAllowedAdditionalAnalysesTypeDef",
    "InheritedAllowedResultReceiversSourceTypeDef",
    "InheritedAllowedResultReceiversTypeDef",
    "InheritedDisallowedOutputColumnsTypeDef",
    "IntermediateTableActiveVersionTypeDef",
    "IntermediateTableAnalysisRuleCustomOutputTypeDef",
    "IntermediateTableAnalysisRuleCustomTypeDef",
    "IntermediateTableAnalysisRulePolicyOutputTypeDef",
    "IntermediateTableAnalysisRulePolicyTypeDef",
    "IntermediateTableAnalysisRulePolicyUnionTypeDef",
    "IntermediateTableAnalysisRulePolicyV1OutputTypeDef",
    "IntermediateTableAnalysisRulePolicyV1TypeDef",
    "IntermediateTableAnalysisRuleTypeDef",
    "IntermediateTableColumnTypeDef",
    "IntermediateTableComputeConfigurationTypeDef",
    "IntermediateTableDependencyTypeDef",
    "IntermediateTableInheritedConstraintsTypeDef",
    "IntermediateTableOutputConfigurationTypeDef",
    "IntermediateTableSchemaTypeDef",
    "IntermediateTableSchemaTypePropertiesTypeDef",
    "IntermediateTableSummaryTypeDef",
    "IntermediateTableTypeDef",
    "IntermediateTableVersionSummaryTypeDef",
    "JobComputePaymentConfigTypeDef",
    "ListAnalysisLogExportsInputPaginateTypeDef",
    "ListAnalysisLogExportsInputTypeDef",
    "ListAnalysisLogExportsOutputTypeDef",
    "ListAnalysisTemplatesInputPaginateTypeDef",
    "ListAnalysisTemplatesInputTypeDef",
    "ListAnalysisTemplatesOutputTypeDef",
    "ListCollaborationAnalysisTemplatesInputPaginateTypeDef",
    "ListCollaborationAnalysisTemplatesInputTypeDef",
    "ListCollaborationAnalysisTemplatesOutputTypeDef",
    "ListCollaborationChangeRequestsInputPaginateTypeDef",
    "ListCollaborationChangeRequestsInputTypeDef",
    "ListCollaborationChangeRequestsOutputTypeDef",
    "ListCollaborationConfiguredAudienceModelAssociationsInputPaginateTypeDef",
    "ListCollaborationConfiguredAudienceModelAssociationsInputTypeDef",
    "ListCollaborationConfiguredAudienceModelAssociationsOutputTypeDef",
    "ListCollaborationIdNamespaceAssociationsInputPaginateTypeDef",
    "ListCollaborationIdNamespaceAssociationsInputTypeDef",
    "ListCollaborationIdNamespaceAssociationsOutputTypeDef",
    "ListCollaborationPrivacyBudgetTemplatesInputPaginateTypeDef",
    "ListCollaborationPrivacyBudgetTemplatesInputTypeDef",
    "ListCollaborationPrivacyBudgetTemplatesOutputTypeDef",
    "ListCollaborationPrivacyBudgetsInputPaginateTypeDef",
    "ListCollaborationPrivacyBudgetsInputTypeDef",
    "ListCollaborationPrivacyBudgetsOutputTypeDef",
    "ListCollaborationsInputPaginateTypeDef",
    "ListCollaborationsInputTypeDef",
    "ListCollaborationsOutputTypeDef",
    "ListConfiguredAudienceModelAssociationsInputPaginateTypeDef",
    "ListConfiguredAudienceModelAssociationsInputTypeDef",
    "ListConfiguredAudienceModelAssociationsOutputTypeDef",
    "ListConfiguredTableAssociationsInputPaginateTypeDef",
    "ListConfiguredTableAssociationsInputTypeDef",
    "ListConfiguredTableAssociationsOutputTypeDef",
    "ListConfiguredTablesInputPaginateTypeDef",
    "ListConfiguredTablesInputTypeDef",
    "ListConfiguredTablesOutputTypeDef",
    "ListIdMappingTablesInputPaginateTypeDef",
    "ListIdMappingTablesInputTypeDef",
    "ListIdMappingTablesOutputTypeDef",
    "ListIdNamespaceAssociationsInputPaginateTypeDef",
    "ListIdNamespaceAssociationsInputTypeDef",
    "ListIdNamespaceAssociationsOutputTypeDef",
    "ListIntermediateTableVersionsInputPaginateTypeDef",
    "ListIntermediateTableVersionsInputTypeDef",
    "ListIntermediateTableVersionsOutputTypeDef",
    "ListIntermediateTablesInputPaginateTypeDef",
    "ListIntermediateTablesInputTypeDef",
    "ListIntermediateTablesOutputTypeDef",
    "ListMembersInputPaginateTypeDef",
    "ListMembersInputTypeDef",
    "ListMembersOutputTypeDef",
    "ListMembershipsInputPaginateTypeDef",
    "ListMembershipsInputTypeDef",
    "ListMembershipsOutputTypeDef",
    "ListPrivacyBudgetTemplatesInputPaginateTypeDef",
    "ListPrivacyBudgetTemplatesInputTypeDef",
    "ListPrivacyBudgetTemplatesOutputTypeDef",
    "ListPrivacyBudgetsInputPaginateTypeDef",
    "ListPrivacyBudgetsInputTypeDef",
    "ListPrivacyBudgetsOutputTypeDef",
    "ListProtectedJobsInputPaginateTypeDef",
    "ListProtectedJobsInputTypeDef",
    "ListProtectedJobsOutputTypeDef",
    "ListProtectedQueriesInputPaginateTypeDef",
    "ListProtectedQueriesInputTypeDef",
    "ListProtectedQueriesOutputTypeDef",
    "ListSchemasInputPaginateTypeDef",
    "ListSchemasInputTypeDef",
    "ListSchemasOutputTypeDef",
    "ListTagsForResourceInputTypeDef",
    "ListTagsForResourceOutputTypeDef",
    "MLMemberAbilitiesOutputTypeDef",
    "MLMemberAbilitiesTypeDef",
    "MLMemberAbilitiesUnionTypeDef",
    "MLPaymentConfigTypeDef",
    "MLSyntheticDataParametersOutputTypeDef",
    "MLSyntheticDataParametersTypeDef",
    "MemberChangeSpecificationOutputTypeDef",
    "MemberChangeSpecificationTypeDef",
    "MemberChangeSpecificationUnionTypeDef",
    "MemberSpecificationTypeDef",
    "MemberSummaryTypeDef",
    "MembershipJobComputePaymentConfigTypeDef",
    "MembershipMLPaymentConfigTypeDef",
    "MembershipModelInferencePaymentConfigTypeDef",
    "MembershipModelTrainingPaymentConfigTypeDef",
    "MembershipPaymentConfigurationTypeDef",
    "MembershipProtectedJobOutputConfigurationTypeDef",
    "MembershipProtectedJobResultConfigurationTypeDef",
    "MembershipProtectedQueryOutputConfigurationTypeDef",
    "MembershipProtectedQueryResultConfigurationTypeDef",
    "MembershipQueryComputePaymentConfigTypeDef",
    "MembershipSummaryTypeDef",
    "MembershipSyntheticDataGenerationPaymentConfigTypeDef",
    "MembershipTypeDef",
    "ModelInferencePaymentConfigTypeDef",
    "ModelTrainingPaymentConfigTypeDef",
    "OutputColumnThresholdTypeDef",
    "PaginatorConfigTypeDef",
    "PaymentConfigurationTypeDef",
    "PopulateIdMappingTableInputTypeDef",
    "PopulateIdMappingTableOutputTypeDef",
    "PopulateIntermediateTableInputTypeDef",
    "PopulateIntermediateTableOutputTypeDef",
    "PopulationAnalysisConfigurationTypeDef",
    "PopulationAnalysisJobParametersTypeDef",
    "PopulationAnalysisSqlParametersTypeDef",
    "PreviewPrivacyImpactInputTypeDef",
    "PreviewPrivacyImpactOutputTypeDef",
    "PreviewPrivacyImpactParametersInputTypeDef",
    "PrivacyBudgetSummaryTypeDef",
    "PrivacyBudgetTemplateParametersInputTypeDef",
    "PrivacyBudgetTemplateParametersOutputTypeDef",
    "PrivacyBudgetTemplateSummaryTypeDef",
    "PrivacyBudgetTemplateTypeDef",
    "PrivacyBudgetTemplateUpdateParametersTypeDef",
    "PrivacyBudgetTypeDef",
    "PrivacyImpactTypeDef",
    "ProtectedJobComputeConfigurationOutputTypeDef",
    "ProtectedJobComputeConfigurationTypeDef",
    "ProtectedJobComputeConfigurationUnionTypeDef",
    "ProtectedJobConfigurationDetailsTypeDef",
    "ProtectedJobDirectAnalysisConfigurationDetailsTypeDef",
    "ProtectedJobErrorTypeDef",
    "ProtectedJobMemberOutputConfigurationInputTypeDef",
    "ProtectedJobMemberOutputConfigurationOutputTypeDef",
    "ProtectedJobOutputConfigurationInputTypeDef",
    "ProtectedJobOutputConfigurationOutputTypeDef",
    "ProtectedJobOutputTypeDef",
    "ProtectedJobParametersOutputTypeDef",
    "ProtectedJobParametersTypeDef",
    "ProtectedJobParametersUnionTypeDef",
    "ProtectedJobReceiverConfigurationTypeDef",
    "ProtectedJobResultConfigurationInputTypeDef",
    "ProtectedJobResultConfigurationOutputTypeDef",
    "ProtectedJobResultTypeDef",
    "ProtectedJobS3OutputConfigurationInputTypeDef",
    "ProtectedJobS3OutputConfigurationOutputTypeDef",
    "ProtectedJobS3OutputTypeDef",
    "ProtectedJobSingleMemberOutputTypeDef",
    "ProtectedJobStatisticsTypeDef",
    "ProtectedJobSummaryTypeDef",
    "ProtectedJobTypeDef",
    "ProtectedJobWorkerComputeConfigurationOutputTypeDef",
    "ProtectedJobWorkerComputeConfigurationTypeDef",
    "ProtectedJobWorkerComputeConfigurationUnionTypeDef",
    "ProtectedQueryDistributeOutputConfigurationLocationTypeDef",
    "ProtectedQueryDistributeOutputConfigurationOutputTypeDef",
    "ProtectedQueryDistributeOutputConfigurationTypeDef",
    "ProtectedQueryDistributeOutputTypeDef",
    "ProtectedQueryErrorTypeDef",
    "ProtectedQueryMemberOutputConfigurationTypeDef",
    "ProtectedQueryOutputConfigurationOutputTypeDef",
    "ProtectedQueryOutputConfigurationTypeDef",
    "ProtectedQueryOutputTypeDef",
    "ProtectedQueryResultConfigurationOutputTypeDef",
    "ProtectedQueryResultConfigurationTypeDef",
    "ProtectedQueryResultConfigurationUnionTypeDef",
    "ProtectedQueryResultTypeDef",
    "ProtectedQueryS3OutputConfigurationTypeDef",
    "ProtectedQueryS3OutputTypeDef",
    "ProtectedQuerySQLParametersOutputTypeDef",
    "ProtectedQuerySQLParametersTypeDef",
    "ProtectedQuerySQLParametersUnionTypeDef",
    "ProtectedQuerySingleMemberOutputTypeDef",
    "ProtectedQueryStatisticsTypeDef",
    "ProtectedQuerySummaryTypeDef",
    "ProtectedQueryTypeDef",
    "QueryComputePaymentConfigTypeDef",
    "QueryConstraintRequireOverlapTypeDef",
    "QueryConstraintTypeDef",
    "ReceiverConfigurationTypeDef",
    "ResponseMetadataTypeDef",
    "RetryInfoTypeDef",
    "S3LocationTypeDef",
    "SchemaAnalysisRuleRequestTypeDef",
    "SchemaStatusDetailTypeDef",
    "SchemaStatusReasonTypeDef",
    "SchemaSummaryTypeDef",
    "SchemaTypeDef",
    "SchemaTypePropertiesTypeDef",
    "SnowflakeTableReferenceOutputTypeDef",
    "SnowflakeTableReferenceTypeDef",
    "SnowflakeTableSchemaOutputTypeDef",
    "SnowflakeTableSchemaTypeDef",
    "SnowflakeTableSchemaV1TypeDef",
    "StartAnalysisLogExportInputTypeDef",
    "StartAnalysisLogExportOutputTypeDef",
    "StartProtectedJobInputTypeDef",
    "StartProtectedJobOutputTypeDef",
    "StartProtectedQueryInputTypeDef",
    "StartProtectedQueryOutputTypeDef",
    "SyntheticDataColumnPropertiesTypeDef",
    "SyntheticDataGenerationPaymentConfigTypeDef",
    "SyntheticDataParametersOutputTypeDef",
    "SyntheticDataParametersTypeDef",
    "SyntheticDataParametersUnionTypeDef",
    "TableReferenceOutputTypeDef",
    "TableReferenceTypeDef",
    "TableReferenceUnionTypeDef",
    "TagResourceInputTypeDef",
    "UntagResourceInputTypeDef",
    "UpdateAnalysisTemplateInputTypeDef",
    "UpdateAnalysisTemplateOutputTypeDef",
    "UpdateCollaborationChangeRequestInputTypeDef",
    "UpdateCollaborationChangeRequestOutputTypeDef",
    "UpdateCollaborationInputTypeDef",
    "UpdateCollaborationOutputTypeDef",
    "UpdateConfiguredAudienceModelAssociationInputTypeDef",
    "UpdateConfiguredAudienceModelAssociationOutputTypeDef",
    "UpdateConfiguredTableAnalysisRuleInputTypeDef",
    "UpdateConfiguredTableAnalysisRuleOutputTypeDef",
    "UpdateConfiguredTableAssociationAnalysisRuleInputTypeDef",
    "UpdateConfiguredTableAssociationAnalysisRuleOutputTypeDef",
    "UpdateConfiguredTableAssociationInputTypeDef",
    "UpdateConfiguredTableAssociationOutputTypeDef",
    "UpdateConfiguredTableInputTypeDef",
    "UpdateConfiguredTableOutputTypeDef",
    "UpdateIdMappingTableInputTypeDef",
    "UpdateIdMappingTableOutputTypeDef",
    "UpdateIdNamespaceAssociationInputTypeDef",
    "UpdateIdNamespaceAssociationOutputTypeDef",
    "UpdateIntermediateTableAnalysisRuleInputTypeDef",
    "UpdateIntermediateTableAnalysisRuleOutputTypeDef",
    "UpdateIntermediateTableInputTypeDef",
    "UpdateIntermediateTableOutputTypeDef",
    "UpdateMembershipInputTypeDef",
    "UpdateMembershipOutputTypeDef",
    "UpdateMembershipPaymentConfigurationTypeDef",
    "UpdatePrivacyBudgetTemplateInputTypeDef",
    "UpdatePrivacyBudgetTemplateOutputTypeDef",
    "UpdateProtectedJobInputTypeDef",
    "UpdateProtectedJobOutputTypeDef",
    "UpdateProtectedQueryInputTypeDef",
    "UpdateProtectedQueryOutputTypeDef",
    "WorkerComputeConfigurationOutputTypeDef",
    "WorkerComputeConfigurationPropertiesOutputTypeDef",
    "WorkerComputeConfigurationPropertiesTypeDef",
    "WorkerComputeConfigurationPropertiesUnionTypeDef",
    "WorkerComputeConfigurationTypeDef",
    "WorkerComputeConfigurationUnionTypeDef",
)


class AccessBudgetDetailsTypeDef(TypedDict):
    startTime: datetime
    remainingBudget: int
    budget: int
    budgetType: AccessBudgetTypeType
    endTime: NotRequired[datetime]
    autoRefresh: NotRequired[AutoRefreshModeType]


BudgetParameterTypeDef = TypedDict(
    "BudgetParameterTypeDef",
    {
        "type": AccessBudgetTypeType,
        "budget": int,
        "autoRefresh": NotRequired[AutoRefreshModeType],
    },
)


class AggregateColumnOutputTypeDef(TypedDict):
    columnNames: list[str]
    function: AggregateFunctionNameType


class AggregateColumnTypeDef(TypedDict):
    columnNames: Sequence[str]
    function: AggregateFunctionNameType


AggregationConstraintTypeDef = TypedDict(
    "AggregationConstraintTypeDef",
    {
        "columnName": str,
        "minimum": int,
        "type": Literal["COUNT_DISTINCT"],
    },
)


class OutputColumnThresholdTypeDef(TypedDict):
    outputColumnName: str
    minimumIdentityCount: int


class AnalysisLogExportErrorTypeDef(TypedDict):
    code: str
    message: str


class AnalysisLogExportS3OutputConfigurationTypeDef(TypedDict):
    bucket: str
    keyPrefix: NotRequired[str]


class AnalysisLogExportSummaryTypeDef(TypedDict):
    analysisLogExportId: str
    analysisId: str
    analysisType: Literal["PROTECTED_QUERY"]
    status: AnalysisLogExportStatusType
    createTime: datetime


AnalysisParameterTypeDef = TypedDict(
    "AnalysisParameterTypeDef",
    {
        "name": str,
        "type": ParameterTypeType,
        "defaultValue": NotRequired[str],
    },
)


class ComparisonControlsOutputTypeDef(TypedDict):
    allowedLiteralComparisonColumns: list[str]
    allowedColumnComparisonColumns: list[str]


class ComparisonControlsTypeDef(TypedDict):
    allowedLiteralComparisonColumns: Sequence[str]
    allowedColumnComparisonColumns: Sequence[str]


class AnalysisRuleListOutputTypeDef(TypedDict):
    joinColumns: list[str]
    listColumns: list[str]
    allowedJoinOperators: NotRequired[list[JoinOperatorType]]
    additionalAnalyses: NotRequired[AdditionalAnalysesType]


class AnalysisRuleListTypeDef(TypedDict):
    joinColumns: Sequence[str]
    listColumns: Sequence[str]
    allowedJoinOperators: NotRequired[Sequence[JoinOperatorType]]
    additionalAnalyses: NotRequired[AdditionalAnalysesType]


class AnalysisSchemaOutputTypeDef(TypedDict):
    referencedTables: NotRequired[list[str]]


class AnalysisSchemaTypeDef(TypedDict):
    referencedTables: NotRequired[Sequence[str]]


class HashTypeDef(TypedDict):
    sha256: NotRequired[str]


class S3LocationTypeDef(TypedDict):
    bucket: str
    key: str


AnalysisTemplateSummaryTypeDef = TypedDict(
    "AnalysisTemplateSummaryTypeDef",
    {
        "arn": str,
        "createTime": datetime,
        "id": str,
        "name": str,
        "updateTime": datetime,
        "membershipArn": str,
        "membershipId": str,
        "collaborationArn": str,
        "collaborationId": str,
        "description": NotRequired[str],
        "isSyntheticData": NotRequired[bool],
    },
)
ErrorMessageConfigurationTypeDef = TypedDict(
    "ErrorMessageConfigurationTypeDef",
    {
        "type": Literal["DETAILED"],
    },
)


class AnalysisTemplateValidationStatusReasonTypeDef(TypedDict):
    message: str


class ApprovalStatusDetailsTypeDef(TypedDict):
    status: ApprovalStatusType


class AthenaTableReferenceTypeDef(TypedDict):
    workGroup: str
    databaseName: str
    tableName: str
    region: NotRequired[CommercialRegionType]
    outputLocation: NotRequired[str]
    catalogName: NotRequired[str]


class BatchGetCollaborationAnalysisTemplateErrorTypeDef(TypedDict):
    arn: str
    code: str
    message: str


class BatchGetCollaborationAnalysisTemplateInputTypeDef(TypedDict):
    collaborationIdentifier: str
    analysisTemplateArns: Sequence[str]


class ResponseMetadataTypeDef(TypedDict):
    RequestId: str
    HTTPStatusCode: int
    HTTPHeaders: dict[str, str]
    RetryAttempts: int
    HostId: NotRequired[str]


BatchGetSchemaAnalysisRuleErrorTypeDef = TypedDict(
    "BatchGetSchemaAnalysisRuleErrorTypeDef",
    {
        "name": str,
        "type": AnalysisRuleTypeType,
        "code": str,
        "message": str,
    },
)
SchemaAnalysisRuleRequestTypeDef = TypedDict(
    "SchemaAnalysisRuleRequestTypeDef",
    {
        "name": str,
        "type": AnalysisRuleTypeType,
    },
)


class BatchGetSchemaErrorTypeDef(TypedDict):
    name: str
    code: str
    message: str


class BatchGetSchemaInputTypeDef(TypedDict):
    collaborationIdentifier: str
    names: Sequence[str]


class BilledJobResourceUtilizationTypeDef(TypedDict):
    units: float


class BilledResourceUtilizationTypeDef(TypedDict):
    units: float


class CollaborationChangeSpecificationOutputTypeDef(TypedDict):
    autoApprovedChangeTypes: NotRequired[list[AutoApprovedChangeTypeType]]


class ChildResourceTypeDef(TypedDict):
    resourceType: Literal["INTERMEDIATE_TABLE"]
    resourceName: str
    ownerAccountId: str
    resourceId: NotRequired[str]
    resourceStatus: NotRequired[ResourceStatusType]


CollaborationAnalysisTemplateSummaryTypeDef = TypedDict(
    "CollaborationAnalysisTemplateSummaryTypeDef",
    {
        "arn": str,
        "createTime": datetime,
        "id": str,
        "name": str,
        "updateTime": datetime,
        "collaborationArn": str,
        "collaborationId": str,
        "creatorAccountId": str,
        "description": NotRequired[str],
        "isSyntheticData": NotRequired[bool],
    },
)


class CollaborationChangeSpecificationTypeDef(TypedDict):
    autoApprovedChangeTypes: NotRequired[Sequence[AutoApprovedChangeTypeType]]


CollaborationConfiguredAudienceModelAssociationSummaryTypeDef = TypedDict(
    "CollaborationConfiguredAudienceModelAssociationSummaryTypeDef",
    {
        "arn": str,
        "createTime": datetime,
        "id": str,
        "name": str,
        "updateTime": datetime,
        "collaborationArn": str,
        "collaborationId": str,
        "creatorAccountId": str,
        "description": NotRequired[str],
    },
)
CollaborationConfiguredAudienceModelAssociationTypeDef = TypedDict(
    "CollaborationConfiguredAudienceModelAssociationTypeDef",
    {
        "id": str,
        "arn": str,
        "collaborationId": str,
        "collaborationArn": str,
        "configuredAudienceModelArn": str,
        "name": str,
        "creatorAccountId": str,
        "createTime": datetime,
        "updateTime": datetime,
        "description": NotRequired[str],
    },
)


class IdNamespaceAssociationInputReferenceConfigTypeDef(TypedDict):
    inputReferenceArn: str
    manageResourcePolicies: bool


class IdNamespaceAssociationInputReferencePropertiesSummaryTypeDef(TypedDict):
    idNamespaceType: IdNamespaceTypeType


class IdMappingConfigTypeDef(TypedDict):
    allowUseAsDimensionColumn: bool


class IdNamespaceAssociationInputReferencePropertiesTypeDef(TypedDict):
    idNamespaceType: IdNamespaceTypeType
    idMappingWorkflowsSupported: list[dict[str, Any]]


CollaborationPrivacyBudgetTemplateSummaryTypeDef = TypedDict(
    "CollaborationPrivacyBudgetTemplateSummaryTypeDef",
    {
        "id": str,
        "arn": str,
        "collaborationId": str,
        "collaborationArn": str,
        "creatorAccountId": str,
        "privacyBudgetType": PrivacyBudgetTypeType,
        "createTime": datetime,
        "updateTime": datetime,
    },
)
CollaborationSummaryTypeDef = TypedDict(
    "CollaborationSummaryTypeDef",
    {
        "id": str,
        "arn": str,
        "name": str,
        "creatorAccountId": str,
        "creatorDisplayName": str,
        "createTime": datetime,
        "updateTime": datetime,
        "memberStatus": MemberStatusType,
        "membershipId": NotRequired[str],
        "membershipArn": NotRequired[str],
        "analyticsEngine": NotRequired[AnalyticsEngineType],
    },
)


class DataEncryptionMetadataTypeDef(TypedDict):
    allowCleartext: bool
    allowDuplicates: bool
    allowJoinsOnColumnsWithDifferentNames: bool
    preserveNulls: bool


class SyntheticDataColumnPropertiesTypeDef(TypedDict):
    columnName: str
    columnType: SyntheticDataColumnTypeType
    isPredictiveValue: bool


class ColumnLineageEntryTypeDef(TypedDict):
    column: str
    sourceColumn: str
    sourceName: str
    sourceId: str
    sourceType: BaseTableDependencyTypeType
    sourceAccountId: str


ColumnTypeDef = TypedDict(
    "ColumnTypeDef",
    {
        "name": str,
        "type": str,
    },
)


class DirectAnalysisConfigurationDetailsTypeDef(TypedDict):
    receiverAccountIds: NotRequired[list[str]]


ConfiguredAudienceModelAssociationSummaryTypeDef = TypedDict(
    "ConfiguredAudienceModelAssociationSummaryTypeDef",
    {
        "membershipId": str,
        "membershipArn": str,
        "collaborationArn": str,
        "collaborationId": str,
        "createTime": datetime,
        "updateTime": datetime,
        "id": str,
        "arn": str,
        "name": str,
        "configuredAudienceModelArn": str,
        "description": NotRequired[str],
    },
)
ConfiguredAudienceModelAssociationTypeDef = TypedDict(
    "ConfiguredAudienceModelAssociationTypeDef",
    {
        "id": str,
        "arn": str,
        "configuredAudienceModelArn": str,
        "membershipId": str,
        "membershipArn": str,
        "collaborationId": str,
        "collaborationArn": str,
        "name": str,
        "manageResourcePolicies": bool,
        "createTime": datetime,
        "updateTime": datetime,
        "description": NotRequired[str],
    },
)


class ConfiguredTableAssociationAnalysisRuleAggregationOutputTypeDef(TypedDict):
    allowedResultReceivers: NotRequired[list[str]]
    allowedAdditionalAnalyses: NotRequired[list[str]]


class ConfiguredTableAssociationAnalysisRuleAggregationTypeDef(TypedDict):
    allowedResultReceivers: NotRequired[Sequence[str]]
    allowedAdditionalAnalyses: NotRequired[Sequence[str]]


class ConfiguredTableAssociationAnalysisRuleCustomOutputTypeDef(TypedDict):
    allowedResultReceivers: NotRequired[list[str]]
    allowedAdditionalAnalyses: NotRequired[list[str]]


class ConfiguredTableAssociationAnalysisRuleCustomTypeDef(TypedDict):
    allowedResultReceivers: NotRequired[Sequence[str]]
    allowedAdditionalAnalyses: NotRequired[Sequence[str]]


class ConfiguredTableAssociationAnalysisRuleListOutputTypeDef(TypedDict):
    allowedResultReceivers: NotRequired[list[str]]
    allowedAdditionalAnalyses: NotRequired[list[str]]


class ConfiguredTableAssociationAnalysisRuleListTypeDef(TypedDict):
    allowedResultReceivers: NotRequired[Sequence[str]]
    allowedAdditionalAnalyses: NotRequired[Sequence[str]]


class ConfiguredTableAssociationSchemaTypePropertiesTypeDef(TypedDict):
    configuredTableAssociationId: str


ConfiguredTableAssociationSummaryTypeDef = TypedDict(
    "ConfiguredTableAssociationSummaryTypeDef",
    {
        "configuredTableId": str,
        "membershipId": str,
        "membershipArn": str,
        "name": str,
        "createTime": datetime,
        "updateTime": datetime,
        "id": str,
        "arn": str,
        "analysisRuleTypes": NotRequired[list[ConfiguredTableAssociationAnalysisRuleTypeType]],
    },
)
ConfiguredTableSummaryTypeDef = TypedDict(
    "ConfiguredTableSummaryTypeDef",
    {
        "id": str,
        "arn": str,
        "name": str,
        "createTime": datetime,
        "updateTime": datetime,
        "analysisRuleTypes": list[ConfiguredTableAnalysisRuleTypeType],
        "analysisMethod": AnalysisMethodType,
        "tableType": NotRequired[TableReferenceTypeType],
        "selectedAnalysisMethods": NotRequired[list[SelectedAnalysisMethodType]],
    },
)


class ConsolidatedPolicyListTypeDef(TypedDict):
    joinColumns: list[str]
    listColumns: list[str]
    allowedJoinOperators: NotRequired[list[JoinOperatorType]]
    additionalAnalyses: NotRequired[AdditionalAnalysesType]
    allowedResultReceivers: NotRequired[list[str]]
    allowedAdditionalAnalyses: NotRequired[list[str]]


class CreateConfiguredAudienceModelAssociationInputTypeDef(TypedDict):
    membershipIdentifier: str
    configuredAudienceModelArn: str
    configuredAudienceModelAssociationName: str
    manageResourcePolicies: bool
    tags: NotRequired[Mapping[str, str]]
    description: NotRequired[str]


class CreateConfiguredTableAssociationInputTypeDef(TypedDict):
    name: str
    membershipIdentifier: str
    configuredTableIdentifier: str
    roleArn: str
    description: NotRequired[str]
    tags: NotRequired[Mapping[str, str]]


class IdMappingTableInputReferenceConfigTypeDef(TypedDict):
    inputReferenceArn: str
    manageResourcePolicies: bool


class DatabricksDeltaSharingConnectionTypeDef(TypedDict):
    deltaShareEndpoint: str
    shareName: str


class DeleteAnalysisTemplateInputTypeDef(TypedDict):
    membershipIdentifier: str
    analysisTemplateIdentifier: str


class DeleteCollaborationInputTypeDef(TypedDict):
    collaborationIdentifier: str


class DeleteConfiguredAudienceModelAssociationInputTypeDef(TypedDict):
    configuredAudienceModelAssociationIdentifier: str
    membershipIdentifier: str


class DeleteConfiguredTableAnalysisRuleInputTypeDef(TypedDict):
    configuredTableIdentifier: str
    analysisRuleType: ConfiguredTableAnalysisRuleTypeType


class DeleteConfiguredTableAssociationAnalysisRuleInputTypeDef(TypedDict):
    membershipIdentifier: str
    configuredTableAssociationIdentifier: str
    analysisRuleType: ConfiguredTableAssociationAnalysisRuleTypeType


class DeleteConfiguredTableAssociationInputTypeDef(TypedDict):
    configuredTableAssociationIdentifier: str
    membershipIdentifier: str


class DeleteConfiguredTableInputTypeDef(TypedDict):
    configuredTableIdentifier: str


class DeleteIdMappingTableInputTypeDef(TypedDict):
    idMappingTableIdentifier: str
    membershipIdentifier: str


class DeleteIdNamespaceAssociationInputTypeDef(TypedDict):
    idNamespaceAssociationIdentifier: str
    membershipIdentifier: str


class DeleteIntermediateTableAnalysisRuleInputTypeDef(TypedDict):
    membershipIdentifier: str
    intermediateTableIdentifier: str
    analysisRuleType: Literal["CUSTOM"]


class DeleteIntermediateTableInputTypeDef(TypedDict):
    membershipIdentifier: str
    intermediateTableIdentifier: str


class DeleteMemberInputTypeDef(TypedDict):
    collaborationIdentifier: str
    accountId: str


class DeleteMembershipInputTypeDef(TypedDict):
    membershipIdentifier: str


class DeletePrivacyBudgetTemplateInputTypeDef(TypedDict):
    membershipIdentifier: str
    privacyBudgetTemplateIdentifier: str


class DifferentialPrivacyColumnTypeDef(TypedDict):
    name: str


class DifferentialPrivacySensitivityParametersTypeDef(TypedDict):
    aggregationType: DifferentialPrivacyAggregationTypeType
    aggregationExpression: str
    userContributionLimit: int
    minColumnValue: NotRequired[float]
    maxColumnValue: NotRequired[float]


DifferentialPrivacyPreviewAggregationTypeDef = TypedDict(
    "DifferentialPrivacyPreviewAggregationTypeDef",
    {
        "type": DifferentialPrivacyAggregationTypeType,
        "maxCount": int,
    },
)


class DifferentialPrivacyPreviewParametersInputTypeDef(TypedDict):
    epsilon: int
    usersNoisePerQuery: int


DifferentialPrivacyPrivacyBudgetAggregationTypeDef = TypedDict(
    "DifferentialPrivacyPrivacyBudgetAggregationTypeDef",
    {
        "type": DifferentialPrivacyAggregationTypeType,
        "maxCount": int,
        "remainingCount": int,
    },
)


class DifferentialPrivacyTemplateParametersInputTypeDef(TypedDict):
    epsilon: int
    usersNoisePerQuery: int


class DifferentialPrivacyTemplateParametersOutputTypeDef(TypedDict):
    epsilon: int
    usersNoisePerQuery: int


class DifferentialPrivacyTemplateUpdateParametersTypeDef(TypedDict):
    epsilon: NotRequired[int]
    usersNoisePerQuery: NotRequired[int]


class DisallowIntermediateTableInputTypeDef(TypedDict):
    membershipIdentifier: str
    intermediateTableName: str
    includeDescendants: NotRequired[bool]


class GetAnalysisLogExportInputTypeDef(TypedDict):
    membershipIdentifier: str
    analysisLogExportIdentifier: str


class GetAnalysisTemplateInputTypeDef(TypedDict):
    membershipIdentifier: str
    analysisTemplateIdentifier: str


class GetCollaborationAnalysisTemplateInputTypeDef(TypedDict):
    collaborationIdentifier: str
    analysisTemplateArn: str


class GetCollaborationChangeRequestInputTypeDef(TypedDict):
    collaborationIdentifier: str
    changeRequestIdentifier: str


class GetCollaborationConfiguredAudienceModelAssociationInputTypeDef(TypedDict):
    collaborationIdentifier: str
    configuredAudienceModelAssociationIdentifier: str


class GetCollaborationIdNamespaceAssociationInputTypeDef(TypedDict):
    collaborationIdentifier: str
    idNamespaceAssociationIdentifier: str


class GetCollaborationInputTypeDef(TypedDict):
    collaborationIdentifier: str


class GetCollaborationPrivacyBudgetTemplateInputTypeDef(TypedDict):
    collaborationIdentifier: str
    privacyBudgetTemplateIdentifier: str


class GetConfiguredAudienceModelAssociationInputTypeDef(TypedDict):
    configuredAudienceModelAssociationIdentifier: str
    membershipIdentifier: str


class GetConfiguredTableAnalysisRuleInputTypeDef(TypedDict):
    configuredTableIdentifier: str
    analysisRuleType: ConfiguredTableAnalysisRuleTypeType


class GetConfiguredTableAssociationAnalysisRuleInputTypeDef(TypedDict):
    membershipIdentifier: str
    configuredTableAssociationIdentifier: str
    analysisRuleType: ConfiguredTableAssociationAnalysisRuleTypeType


class GetConfiguredTableAssociationInputTypeDef(TypedDict):
    configuredTableAssociationIdentifier: str
    membershipIdentifier: str


class GetConfiguredTableInputTypeDef(TypedDict):
    configuredTableIdentifier: str


class GetIdMappingTableInputTypeDef(TypedDict):
    idMappingTableIdentifier: str
    membershipIdentifier: str


class GetIdNamespaceAssociationInputTypeDef(TypedDict):
    idNamespaceAssociationIdentifier: str
    membershipIdentifier: str


class GetIntermediateTableAnalysisRuleInputTypeDef(TypedDict):
    membershipIdentifier: str
    intermediateTableIdentifier: str
    analysisRuleType: Literal["CUSTOM"]


class GetIntermediateTableInputTypeDef(TypedDict):
    intermediateTableIdentifier: str
    membershipIdentifier: str


class GetMembershipInputTypeDef(TypedDict):
    membershipIdentifier: str


class GetPrivacyBudgetTemplateInputTypeDef(TypedDict):
    membershipIdentifier: str
    privacyBudgetTemplateIdentifier: str


class GetProtectedJobInputTypeDef(TypedDict):
    membershipIdentifier: str
    protectedJobIdentifier: str


class GetProtectedQueryInputTypeDef(TypedDict):
    membershipIdentifier: str
    protectedQueryIdentifier: str


GetSchemaAnalysisRuleInputTypeDef = TypedDict(
    "GetSchemaAnalysisRuleInputTypeDef",
    {
        "collaborationIdentifier": str,
        "name": str,
        "type": AnalysisRuleTypeType,
    },
)


class GetSchemaInputTypeDef(TypedDict):
    collaborationIdentifier: str
    name: str


class GlueTableReferenceTypeDef(TypedDict):
    tableName: str
    databaseName: str
    region: NotRequired[CommercialRegionType]


IdMappingTableInputSourceTypeDef = TypedDict(
    "IdMappingTableInputSourceTypeDef",
    {
        "idNamespaceAssociationId": str,
        "type": IdNamespaceTypeType,
    },
)
InheritedAdditionalAnalysesSourceTypeDef = TypedDict(
    "InheritedAdditionalAnalysesSourceTypeDef",
    {
        "name": str,
        "id": str,
        "type": BaseTableDependencyTypeType,
        "value": AdditionalAnalysesType,
        "sourceAccountId": str,
    },
)
InheritedAllowedAdditionalAnalysesSourceTypeDef = TypedDict(
    "InheritedAllowedAdditionalAnalysesSourceTypeDef",
    {
        "name": str,
        "id": str,
        "type": BaseTableDependencyTypeType,
        "value": list[str],
        "sourceAccountId": str,
    },
)
InheritedAllowedResultReceiversSourceTypeDef = TypedDict(
    "InheritedAllowedResultReceiversSourceTypeDef",
    {
        "name": str,
        "id": str,
        "type": BaseTableDependencyTypeType,
        "value": list[str],
        "sourceAccountId": str,
    },
)
IntermediateTableColumnTypeDef = TypedDict(
    "IntermediateTableColumnTypeDef",
    {
        "name": str,
        "type": str,
    },
)
IntermediateTableDependencyTypeDef = TypedDict(
    "IntermediateTableDependencyTypeDef",
    {
        "id": str,
        "name": str,
        "type": BaseTableDependencyTypeType,
        "parentType": BaseTableParentTypeType,
        "creatorAccountId": str,
    },
)
IntermediateTableOutputConfigurationTypeDef = TypedDict(
    "IntermediateTableOutputConfigurationTypeDef",
    {
        "id": str,
        "arn": str,
        "name": str,
    },
)


class IntermediateTableSchemaTypePropertiesTypeDef(TypedDict):
    intermediateTableId: str


IntermediateTableSummaryTypeDef = TypedDict(
    "IntermediateTableSummaryTypeDef",
    {
        "id": str,
        "arn": str,
        "name": str,
        "membershipArn": str,
        "membershipId": str,
        "collaborationArn": str,
        "collaborationId": str,
        "createTime": datetime,
        "updateTime": datetime,
        "status": IntermediateTableStatusType,
        "description": NotRequired[str],
        "retentionInDays": NotRequired[int],
        "analysisRuleTypes": NotRequired[list[Literal["CUSTOM"]]],
    },
)


class IntermediateTableVersionSummaryTypeDef(TypedDict):
    versionId: str
    tableId: str
    createTime: datetime
    analysisId: str
    status: IntermediateTableVersionStatusType
    analysisType: PopulateIntermediateTableAnalysisTypeType
    kmsKeyArn: NotRequired[str]
    expirationTime: NotRequired[datetime]


class JobComputePaymentConfigTypeDef(TypedDict):
    isResponsible: bool


class PaginatorConfigTypeDef(TypedDict):
    MaxItems: NotRequired[int]
    PageSize: NotRequired[int]
    StartingToken: NotRequired[str]


class ListAnalysisLogExportsInputTypeDef(TypedDict):
    membershipIdentifier: str
    analysisIdentifier: NotRequired[str]
    status: NotRequired[AnalysisLogExportStatusType]
    nextToken: NotRequired[str]
    maxResults: NotRequired[int]


class ListAnalysisTemplatesInputTypeDef(TypedDict):
    membershipIdentifier: str
    nextToken: NotRequired[str]
    maxResults: NotRequired[int]


class ListCollaborationAnalysisTemplatesInputTypeDef(TypedDict):
    collaborationIdentifier: str
    nextToken: NotRequired[str]
    maxResults: NotRequired[int]


class ListCollaborationChangeRequestsInputTypeDef(TypedDict):
    collaborationIdentifier: str
    status: NotRequired[ChangeRequestStatusType]
    nextToken: NotRequired[str]
    maxResults: NotRequired[int]


class ListCollaborationConfiguredAudienceModelAssociationsInputTypeDef(TypedDict):
    collaborationIdentifier: str
    nextToken: NotRequired[str]
    maxResults: NotRequired[int]


class ListCollaborationIdNamespaceAssociationsInputTypeDef(TypedDict):
    collaborationIdentifier: str
    nextToken: NotRequired[str]
    maxResults: NotRequired[int]


class ListCollaborationPrivacyBudgetTemplatesInputTypeDef(TypedDict):
    collaborationIdentifier: str
    nextToken: NotRequired[str]
    maxResults: NotRequired[int]


class ListCollaborationPrivacyBudgetsInputTypeDef(TypedDict):
    collaborationIdentifier: str
    privacyBudgetType: PrivacyBudgetTypeType
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]
    accessBudgetResourceArn: NotRequired[str]


class ListCollaborationsInputTypeDef(TypedDict):
    nextToken: NotRequired[str]
    maxResults: NotRequired[int]
    memberStatus: NotRequired[FilterableMemberStatusType]


class ListConfiguredAudienceModelAssociationsInputTypeDef(TypedDict):
    membershipIdentifier: str
    nextToken: NotRequired[str]
    maxResults: NotRequired[int]


class ListConfiguredTableAssociationsInputTypeDef(TypedDict):
    membershipIdentifier: str
    nextToken: NotRequired[str]
    maxResults: NotRequired[int]


class ListConfiguredTablesInputTypeDef(TypedDict):
    nextToken: NotRequired[str]
    maxResults: NotRequired[int]


class ListIdMappingTablesInputTypeDef(TypedDict):
    membershipIdentifier: str
    nextToken: NotRequired[str]
    maxResults: NotRequired[int]


class ListIdNamespaceAssociationsInputTypeDef(TypedDict):
    membershipIdentifier: str
    nextToken: NotRequired[str]
    maxResults: NotRequired[int]


class ListIntermediateTableVersionsInputTypeDef(TypedDict):
    membershipIdentifier: str
    intermediateTableIdentifier: str
    nextToken: NotRequired[str]
    maxResults: NotRequired[int]


class ListIntermediateTablesInputTypeDef(TypedDict):
    membershipIdentifier: str
    nextToken: NotRequired[str]
    maxResults: NotRequired[int]


class ListMembersInputTypeDef(TypedDict):
    collaborationIdentifier: str
    nextToken: NotRequired[str]
    maxResults: NotRequired[int]


class ListMembershipsInputTypeDef(TypedDict):
    nextToken: NotRequired[str]
    maxResults: NotRequired[int]
    status: NotRequired[MembershipStatusType]


class ListPrivacyBudgetTemplatesInputTypeDef(TypedDict):
    membershipIdentifier: str
    nextToken: NotRequired[str]
    maxResults: NotRequired[int]


PrivacyBudgetTemplateSummaryTypeDef = TypedDict(
    "PrivacyBudgetTemplateSummaryTypeDef",
    {
        "id": str,
        "arn": str,
        "membershipId": str,
        "membershipArn": str,
        "collaborationId": str,
        "collaborationArn": str,
        "privacyBudgetType": PrivacyBudgetTypeType,
        "createTime": datetime,
        "updateTime": datetime,
    },
)


class ListPrivacyBudgetsInputTypeDef(TypedDict):
    membershipIdentifier: str
    privacyBudgetType: PrivacyBudgetTypeType
    nextToken: NotRequired[str]
    maxResults: NotRequired[int]
    accessBudgetResourceArn: NotRequired[str]


class ListProtectedJobsInputTypeDef(TypedDict):
    membershipIdentifier: str
    status: NotRequired[ProtectedJobStatusType]
    nextToken: NotRequired[str]
    maxResults: NotRequired[int]


class ListProtectedQueriesInputTypeDef(TypedDict):
    membershipIdentifier: str
    status: NotRequired[ProtectedQueryStatusType]
    nextToken: NotRequired[str]
    maxResults: NotRequired[int]


class ListSchemasInputTypeDef(TypedDict):
    collaborationIdentifier: str
    schemaType: NotRequired[SchemaTypeType]
    nextToken: NotRequired[str]
    maxResults: NotRequired[int]


SchemaSummaryTypeDef = TypedDict(
    "SchemaSummaryTypeDef",
    {
        "name": str,
        "type": SchemaTypeType,
        "creatorAccountId": str,
        "createTime": datetime,
        "updateTime": datetime,
        "collaborationId": str,
        "collaborationArn": str,
        "analysisRuleTypes": list[AnalysisRuleTypeType],
        "analysisMethod": NotRequired[AnalysisMethodType],
        "resourceArn": NotRequired[str],
        "selectedAnalysisMethods": NotRequired[list[SelectedAnalysisMethodType]],
    },
)


class ListTagsForResourceInputTypeDef(TypedDict):
    resourceArn: str


class MLMemberAbilitiesOutputTypeDef(TypedDict):
    customMLMemberAbilities: list[CustomMLMemberAbilityType]


class MLMemberAbilitiesTypeDef(TypedDict):
    customMLMemberAbilities: Sequence[CustomMLMemberAbilityType]


class ModelInferencePaymentConfigTypeDef(TypedDict):
    isResponsible: bool


class ModelTrainingPaymentConfigTypeDef(TypedDict):
    isResponsible: bool


class SyntheticDataGenerationPaymentConfigTypeDef(TypedDict):
    isResponsible: bool


class MembershipJobComputePaymentConfigTypeDef(TypedDict):
    isResponsible: bool


class MembershipModelInferencePaymentConfigTypeDef(TypedDict):
    isResponsible: bool


class MembershipModelTrainingPaymentConfigTypeDef(TypedDict):
    isResponsible: bool


class MembershipSyntheticDataGenerationPaymentConfigTypeDef(TypedDict):
    isResponsible: bool


class MembershipQueryComputePaymentConfigTypeDef(TypedDict):
    isResponsible: bool


class ProtectedJobS3OutputConfigurationInputTypeDef(TypedDict):
    bucket: str
    resultFormat: NotRequired[ResultFormatType]
    keyPrefix: NotRequired[str]


class ProtectedQueryS3OutputConfigurationTypeDef(TypedDict):
    resultFormat: ResultFormatType
    bucket: str
    keyPrefix: NotRequired[str]
    singleFileOutput: NotRequired[bool]


class QueryComputePaymentConfigTypeDef(TypedDict):
    isResponsible: bool


class PopulateIdMappingTableInputTypeDef(TypedDict):
    idMappingTableIdentifier: str
    membershipIdentifier: str
    jobType: NotRequired[JobTypeType]


class PopulationAnalysisJobParametersTypeDef(TypedDict):
    analysisTemplateArn: str


class PopulationAnalysisSqlParametersTypeDef(TypedDict):
    queryString: NotRequired[str]
    analysisTemplateArn: NotRequired[str]


class ProtectedJobDirectAnalysisConfigurationDetailsTypeDef(TypedDict):
    receiverAccountIds: NotRequired[list[str]]


class RetryInfoTypeDef(TypedDict):
    retryable: NotRequired[bool]


class ProtectedJobMemberOutputConfigurationInputTypeDef(TypedDict):
    accountId: str


class ProtectedJobMemberOutputConfigurationOutputTypeDef(TypedDict):
    accountId: str


class ProtectedJobS3OutputConfigurationOutputTypeDef(TypedDict):
    bucket: str
    keyPrefix: NotRequired[str]


class ProtectedJobS3OutputTypeDef(TypedDict):
    location: str


class ProtectedJobSingleMemberOutputTypeDef(TypedDict):
    accountId: str


class ProtectedJobParametersOutputTypeDef(TypedDict):
    analysisTemplateArn: str
    parameters: NotRequired[dict[str, str]]


class ProtectedJobParametersTypeDef(TypedDict):
    analysisTemplateArn: str
    parameters: NotRequired[Mapping[str, str]]


class WorkerComputeConfigurationPropertiesOutputTypeDef(TypedDict):
    spark: NotRequired[dict[str, str]]


class ProtectedQueryMemberOutputConfigurationTypeDef(TypedDict):
    accountId: str


class ProtectedQueryS3OutputTypeDef(TypedDict):
    location: str


class ProtectedQuerySingleMemberOutputTypeDef(TypedDict):
    accountId: str


class ProtectedQuerySQLParametersOutputTypeDef(TypedDict):
    queryString: NotRequired[str]
    analysisTemplateArn: NotRequired[str]
    parameters: NotRequired[dict[str, str]]


class ProtectedQuerySQLParametersTypeDef(TypedDict):
    queryString: NotRequired[str]
    analysisTemplateArn: NotRequired[str]
    parameters: NotRequired[Mapping[str, str]]


class QueryConstraintRequireOverlapTypeDef(TypedDict):
    columns: NotRequired[list[str]]


class SchemaStatusReasonTypeDef(TypedDict):
    code: SchemaStatusReasonCodeType
    message: str


class SnowflakeTableSchemaV1TypeDef(TypedDict):
    columnName: str
    columnType: str


class TagResourceInputTypeDef(TypedDict):
    resourceArn: str
    tags: Mapping[str, str]


class UntagResourceInputTypeDef(TypedDict):
    resourceArn: str
    tagKeys: Sequence[str]


class UpdateAnalysisTemplateInputTypeDef(TypedDict):
    membershipIdentifier: str
    analysisTemplateIdentifier: str
    description: NotRequired[str]


class UpdateCollaborationChangeRequestInputTypeDef(TypedDict):
    collaborationIdentifier: str
    changeRequestIdentifier: str
    action: ChangeRequestActionType


class UpdateCollaborationInputTypeDef(TypedDict):
    collaborationIdentifier: str
    name: NotRequired[str]
    description: NotRequired[str]
    analyticsEngine: NotRequired[AnalyticsEngineType]


class UpdateConfiguredAudienceModelAssociationInputTypeDef(TypedDict):
    configuredAudienceModelAssociationIdentifier: str
    membershipIdentifier: str
    description: NotRequired[str]
    name: NotRequired[str]


class UpdateConfiguredTableAssociationInputTypeDef(TypedDict):
    configuredTableAssociationIdentifier: str
    membershipIdentifier: str
    description: NotRequired[str]
    roleArn: NotRequired[str]


class UpdateIdMappingTableInputTypeDef(TypedDict):
    idMappingTableIdentifier: str
    membershipIdentifier: str
    description: NotRequired[str]
    kmsKeyArn: NotRequired[str]


class UpdateProtectedJobInputTypeDef(TypedDict):
    membershipIdentifier: str
    protectedJobIdentifier: str
    targetStatus: Literal["CANCELLED"]


class UpdateProtectedQueryInputTypeDef(TypedDict):
    membershipIdentifier: str
    protectedQueryIdentifier: str
    targetStatus: Literal["CANCELLED"]


class WorkerComputeConfigurationPropertiesTypeDef(TypedDict):
    spark: NotRequired[Mapping[str, str]]


class AccessBudgetTypeDef(TypedDict):
    resourceArn: str
    details: list[AccessBudgetDetailsTypeDef]
    aggregateRemainingBudget: int


class AccessBudgetsPrivacyTemplateParametersInputTypeDef(TypedDict):
    budgetParameters: Sequence[BudgetParameterTypeDef]
    resourceArn: str


class AccessBudgetsPrivacyTemplateParametersOutputTypeDef(TypedDict):
    budgetParameters: list[BudgetParameterTypeDef]
    resourceArn: str


class AccessBudgetsPrivacyTemplateUpdateParametersTypeDef(TypedDict):
    budgetParameters: Sequence[BudgetParameterTypeDef]


class AnalysisRuleAggregationOutputTypeDef(TypedDict):
    aggregateColumns: list[AggregateColumnOutputTypeDef]
    joinColumns: list[str]
    dimensionColumns: list[str]
    scalarFunctions: list[ScalarFunctionsType]
    outputConstraints: list[AggregationConstraintTypeDef]
    joinRequired: NotRequired[Literal["QUERY_RUNNER"]]
    allowedJoinOperators: NotRequired[list[JoinOperatorType]]
    additionalAnalyses: NotRequired[AdditionalAnalysesType]


class AnalysisRuleAggregationTypeDef(TypedDict):
    aggregateColumns: Sequence[AggregateColumnTypeDef]
    joinColumns: Sequence[str]
    dimensionColumns: Sequence[str]
    scalarFunctions: Sequence[ScalarFunctionsType]
    outputConstraints: Sequence[AggregationConstraintTypeDef]
    joinRequired: NotRequired[Literal["QUERY_RUNNER"]]
    allowedJoinOperators: NotRequired[Sequence[JoinOperatorType]]
    additionalAnalyses: NotRequired[AdditionalAnalysesType]


class ConsolidatedPolicyAggregationTypeDef(TypedDict):
    aggregateColumns: list[AggregateColumnOutputTypeDef]
    joinColumns: list[str]
    dimensionColumns: list[str]
    scalarFunctions: list[ScalarFunctionsType]
    outputConstraints: list[AggregationConstraintTypeDef]
    joinRequired: NotRequired[Literal["QUERY_RUNNER"]]
    allowedJoinOperators: NotRequired[list[JoinOperatorType]]
    additionalAnalyses: NotRequired[AdditionalAnalysesType]
    allowedResultReceivers: NotRequired[list[str]]
    allowedAdditionalAnalyses: NotRequired[list[str]]


AggregationThresholdOutputTypeDef = TypedDict(
    "AggregationThresholdOutputTypeDef",
    {
        "identityColumns": list[str],
        "minimumIdentityCount": int,
        "type": Literal["COUNT_DISTINCT"],
        "allowedAggregateExpressionType": AllowedAggregateExpressionTypeType,
        "outputColumnThresholds": NotRequired[list[OutputColumnThresholdTypeDef]],
    },
)
AggregationThresholdTypeDef = TypedDict(
    "AggregationThresholdTypeDef",
    {
        "identityColumns": Sequence[str],
        "minimumIdentityCount": int,
        "type": Literal["COUNT_DISTINCT"],
        "allowedAggregateExpressionType": AllowedAggregateExpressionTypeType,
        "outputColumnThresholds": NotRequired[Sequence[OutputColumnThresholdTypeDef]],
    },
)


class AnalysisLogExportOutputConfigurationTypeDef(TypedDict):
    s3: AnalysisLogExportS3OutputConfigurationTypeDef


AnalysisSchemaUnionTypeDef = Union[AnalysisSchemaTypeDef, AnalysisSchemaOutputTypeDef]


class AnalysisTemplateArtifactMetadataTypeDef(TypedDict):
    entryPointHash: HashTypeDef
    additionalArtifactHashes: NotRequired[list[HashTypeDef]]


class AnalysisTemplateArtifactTypeDef(TypedDict):
    location: S3LocationTypeDef


AnalysisTemplateValidationStatusDetailTypeDef = TypedDict(
    "AnalysisTemplateValidationStatusDetailTypeDef",
    {
        "type": Literal["DIFFERENTIAL_PRIVACY"],
        "status": AnalysisTemplateValidationStatusType,
        "reasons": NotRequired[list[AnalysisTemplateValidationStatusReasonTypeDef]],
    },
)


class ListAnalysisLogExportsOutputTypeDef(TypedDict):
    analysisLogExports: list[AnalysisLogExportSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class ListAnalysisTemplatesOutputTypeDef(TypedDict):
    analysisTemplateSummaries: list[AnalysisTemplateSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class ListTagsForResourceOutputTypeDef(TypedDict):
    tags: dict[str, str]
    ResponseMetadata: ResponseMetadataTypeDef


class PopulateIdMappingTableOutputTypeDef(TypedDict):
    idMappingJobId: str
    ResponseMetadata: ResponseMetadataTypeDef


class PopulateIntermediateTableOutputTypeDef(TypedDict):
    analysisId: str
    analysisType: PopulateIntermediateTableAnalysisTypeType
    versionId: str
    ResponseMetadata: ResponseMetadataTypeDef


class BatchGetSchemaAnalysisRuleInputTypeDef(TypedDict):
    collaborationIdentifier: str
    schemaAnalysisRuleRequests: Sequence[SchemaAnalysisRuleRequestTypeDef]


class ProtectedJobStatisticsTypeDef(TypedDict):
    totalDurationInMillis: NotRequired[int]
    billedResourceUtilization: NotRequired[BilledJobResourceUtilizationTypeDef]


class ProtectedQueryStatisticsTypeDef(TypedDict):
    totalDurationInMillis: NotRequired[int]
    billedResourceUtilization: NotRequired[BilledResourceUtilizationTypeDef]


ConfiguredTableAssociationTypeDef = TypedDict(
    "ConfiguredTableAssociationTypeDef",
    {
        "arn": str,
        "id": str,
        "configuredTableId": str,
        "configuredTableArn": str,
        "membershipId": str,
        "membershipArn": str,
        "roleArn": str,
        "name": str,
        "createTime": datetime,
        "updateTime": datetime,
        "description": NotRequired[str],
        "analysisRuleTypes": NotRequired[list[ConfiguredTableAssociationAnalysisRuleTypeType]],
        "childResources": NotRequired[list[ChildResourceTypeDef]],
    },
)


class ListCollaborationAnalysisTemplatesOutputTypeDef(TypedDict):
    collaborationAnalysisTemplateSummaries: list[CollaborationAnalysisTemplateSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


CollaborationChangeSpecificationUnionTypeDef = Union[
    CollaborationChangeSpecificationTypeDef, CollaborationChangeSpecificationOutputTypeDef
]


class ListCollaborationConfiguredAudienceModelAssociationsOutputTypeDef(TypedDict):
    collaborationConfiguredAudienceModelAssociationSummaries: list[
        CollaborationConfiguredAudienceModelAssociationSummaryTypeDef
    ]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class GetCollaborationConfiguredAudienceModelAssociationOutputTypeDef(TypedDict):
    collaborationConfiguredAudienceModelAssociation: (
        CollaborationConfiguredAudienceModelAssociationTypeDef
    )
    ResponseMetadata: ResponseMetadataTypeDef


CollaborationIdNamespaceAssociationSummaryTypeDef = TypedDict(
    "CollaborationIdNamespaceAssociationSummaryTypeDef",
    {
        "arn": str,
        "createTime": datetime,
        "id": str,
        "updateTime": datetime,
        "collaborationArn": str,
        "collaborationId": str,
        "creatorAccountId": str,
        "inputReferenceConfig": IdNamespaceAssociationInputReferenceConfigTypeDef,
        "name": str,
        "inputReferenceProperties": IdNamespaceAssociationInputReferencePropertiesSummaryTypeDef,
        "description": NotRequired[str],
    },
)
IdNamespaceAssociationSummaryTypeDef = TypedDict(
    "IdNamespaceAssociationSummaryTypeDef",
    {
        "membershipId": str,
        "membershipArn": str,
        "collaborationArn": str,
        "collaborationId": str,
        "createTime": datetime,
        "updateTime": datetime,
        "id": str,
        "arn": str,
        "inputReferenceConfig": IdNamespaceAssociationInputReferenceConfigTypeDef,
        "name": str,
        "inputReferenceProperties": IdNamespaceAssociationInputReferencePropertiesSummaryTypeDef,
        "description": NotRequired[str],
    },
)


class CreateIdNamespaceAssociationInputTypeDef(TypedDict):
    membershipIdentifier: str
    inputReferenceConfig: IdNamespaceAssociationInputReferenceConfigTypeDef
    name: str
    tags: NotRequired[Mapping[str, str]]
    description: NotRequired[str]
    idMappingConfig: NotRequired[IdMappingConfigTypeDef]


class UpdateIdNamespaceAssociationInputTypeDef(TypedDict):
    idNamespaceAssociationIdentifier: str
    membershipIdentifier: str
    name: NotRequired[str]
    description: NotRequired[str]
    idMappingConfig: NotRequired[IdMappingConfigTypeDef]


CollaborationIdNamespaceAssociationTypeDef = TypedDict(
    "CollaborationIdNamespaceAssociationTypeDef",
    {
        "id": str,
        "arn": str,
        "collaborationId": str,
        "collaborationArn": str,
        "name": str,
        "creatorAccountId": str,
        "createTime": datetime,
        "updateTime": datetime,
        "inputReferenceConfig": IdNamespaceAssociationInputReferenceConfigTypeDef,
        "inputReferenceProperties": IdNamespaceAssociationInputReferencePropertiesTypeDef,
        "description": NotRequired[str],
        "idMappingConfig": NotRequired[IdMappingConfigTypeDef],
    },
)
IdNamespaceAssociationTypeDef = TypedDict(
    "IdNamespaceAssociationTypeDef",
    {
        "id": str,
        "arn": str,
        "membershipId": str,
        "membershipArn": str,
        "collaborationId": str,
        "collaborationArn": str,
        "name": str,
        "createTime": datetime,
        "updateTime": datetime,
        "inputReferenceConfig": IdNamespaceAssociationInputReferenceConfigTypeDef,
        "inputReferenceProperties": IdNamespaceAssociationInputReferencePropertiesTypeDef,
        "description": NotRequired[str],
        "idMappingConfig": NotRequired[IdMappingConfigTypeDef],
    },
)


class ListCollaborationPrivacyBudgetTemplatesOutputTypeDef(TypedDict):
    collaborationPrivacyBudgetTemplateSummaries: list[
        CollaborationPrivacyBudgetTemplateSummaryTypeDef
    ]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class ListCollaborationsOutputTypeDef(TypedDict):
    collaborationList: list[CollaborationSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


CollaborationTypeDef = TypedDict(
    "CollaborationTypeDef",
    {
        "id": str,
        "arn": str,
        "name": str,
        "creatorAccountId": str,
        "creatorDisplayName": str,
        "createTime": datetime,
        "updateTime": datetime,
        "memberStatus": MemberStatusType,
        "queryLogStatus": CollaborationQueryLogStatusType,
        "description": NotRequired[str],
        "membershipId": NotRequired[str],
        "membershipArn": NotRequired[str],
        "dataEncryptionMetadata": NotRequired[DataEncryptionMetadataTypeDef],
        "jobLogStatus": NotRequired[CollaborationJobLogStatusType],
        "analyticsEngine": NotRequired[AnalyticsEngineType],
        "autoApprovedChangeTypes": NotRequired[list[AutoApprovedChangeTypeType]],
        "allowedResultRegions": NotRequired[list[SupportedS3RegionType]],
        "isMetricsEnabled": NotRequired[bool],
    },
)


class ColumnClassificationDetailsOutputTypeDef(TypedDict):
    columnMapping: list[SyntheticDataColumnPropertiesTypeDef]


class ColumnClassificationDetailsTypeDef(TypedDict):
    columnMapping: Sequence[SyntheticDataColumnPropertiesTypeDef]


class InheritedDisallowedOutputColumnsTypeDef(TypedDict):
    value: list[str]
    columnLineage: list[ColumnLineageEntryTypeDef]


class IntermediateTableSchemaTypeDef(TypedDict):
    columns: list[ColumnTypeDef]


class ConfigurationDetailsTypeDef(TypedDict):
    directAnalysisConfigurationDetails: NotRequired[DirectAnalysisConfigurationDetailsTypeDef]


class ListConfiguredAudienceModelAssociationsOutputTypeDef(TypedDict):
    configuredAudienceModelAssociationSummaries: list[
        ConfiguredAudienceModelAssociationSummaryTypeDef
    ]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class CreateConfiguredAudienceModelAssociationOutputTypeDef(TypedDict):
    configuredAudienceModelAssociation: ConfiguredAudienceModelAssociationTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class GetConfiguredAudienceModelAssociationOutputTypeDef(TypedDict):
    configuredAudienceModelAssociation: ConfiguredAudienceModelAssociationTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateConfiguredAudienceModelAssociationOutputTypeDef(TypedDict):
    configuredAudienceModelAssociation: ConfiguredAudienceModelAssociationTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


ConfiguredTableAssociationAnalysisRulePolicyV1OutputTypeDef = TypedDict(
    "ConfiguredTableAssociationAnalysisRulePolicyV1OutputTypeDef",
    {
        "list": NotRequired[ConfiguredTableAssociationAnalysisRuleListOutputTypeDef],
        "aggregation": NotRequired[ConfiguredTableAssociationAnalysisRuleAggregationOutputTypeDef],
        "custom": NotRequired[ConfiguredTableAssociationAnalysisRuleCustomOutputTypeDef],
    },
)
ConfiguredTableAssociationAnalysisRulePolicyV1TypeDef = TypedDict(
    "ConfiguredTableAssociationAnalysisRulePolicyV1TypeDef",
    {
        "list": NotRequired[ConfiguredTableAssociationAnalysisRuleListTypeDef],
        "aggregation": NotRequired[ConfiguredTableAssociationAnalysisRuleAggregationTypeDef],
        "custom": NotRequired[ConfiguredTableAssociationAnalysisRuleCustomTypeDef],
    },
)


class ListConfiguredTableAssociationsOutputTypeDef(TypedDict):
    configuredTableAssociationSummaries: list[ConfiguredTableAssociationSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class ListConfiguredTablesOutputTypeDef(TypedDict):
    configuredTableSummaries: list[ConfiguredTableSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class CreateIdMappingTableInputTypeDef(TypedDict):
    membershipIdentifier: str
    name: str
    inputReferenceConfig: IdMappingTableInputReferenceConfigTypeDef
    description: NotRequired[str]
    tags: NotRequired[Mapping[str, str]]
    kmsKeyArn: NotRequired[str]


IdMappingTableSummaryTypeDef = TypedDict(
    "IdMappingTableSummaryTypeDef",
    {
        "collaborationArn": str,
        "collaborationId": str,
        "membershipId": str,
        "membershipArn": str,
        "createTime": datetime,
        "updateTime": datetime,
        "id": str,
        "arn": str,
        "inputReferenceConfig": IdMappingTableInputReferenceConfigTypeDef,
        "name": str,
        "description": NotRequired[str],
    },
)


class DatabricksConnectionTypeTypeDef(TypedDict):
    deltaSharing: NotRequired[DatabricksDeltaSharingConnectionTypeDef]


class DifferentialPrivacyConfigurationOutputTypeDef(TypedDict):
    columns: list[DifferentialPrivacyColumnTypeDef]


class DifferentialPrivacyConfigurationTypeDef(TypedDict):
    columns: Sequence[DifferentialPrivacyColumnTypeDef]


class DifferentialPrivacyParametersTypeDef(TypedDict):
    sensitivityParameters: list[DifferentialPrivacySensitivityParametersTypeDef]


class DifferentialPrivacyPrivacyImpactTypeDef(TypedDict):
    aggregations: list[DifferentialPrivacyPreviewAggregationTypeDef]


class PreviewPrivacyImpactParametersInputTypeDef(TypedDict):
    differentialPrivacy: NotRequired[DifferentialPrivacyPreviewParametersInputTypeDef]


class DifferentialPrivacyPrivacyBudgetTypeDef(TypedDict):
    aggregations: list[DifferentialPrivacyPrivacyBudgetAggregationTypeDef]
    epsilon: int


class IdMappingTableInputReferencePropertiesTypeDef(TypedDict):
    idMappingTableInputSource: list[IdMappingTableInputSourceTypeDef]


class IdMappingTableSchemaTypePropertiesTypeDef(TypedDict):
    idMappingTableInputSource: list[IdMappingTableInputSourceTypeDef]
    idMappingTableId: NotRequired[str]


class InheritedAdditionalAnalysesTypeDef(TypedDict):
    value: AdditionalAnalysesType
    sources: list[InheritedAdditionalAnalysesSourceTypeDef]


class InheritedAllowedAdditionalAnalysesTypeDef(TypedDict):
    value: list[str]
    sources: list[InheritedAllowedAdditionalAnalysesSourceTypeDef]


class InheritedAllowedResultReceiversTypeDef(TypedDict):
    value: list[str]
    sources: list[InheritedAllowedResultReceiversSourceTypeDef]


class UpdateIntermediateTableInputTypeDef(TypedDict):
    intermediateTableIdentifier: str
    membershipIdentifier: str
    description: NotRequired[str]
    kmsKeyArn: NotRequired[str]
    columns: NotRequired[Sequence[IntermediateTableColumnTypeDef]]


class ListIntermediateTablesOutputTypeDef(TypedDict):
    intermediateTableSummaries: list[IntermediateTableSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class ListIntermediateTableVersionsOutputTypeDef(TypedDict):
    intermediateTableVersionSummaries: list[IntermediateTableVersionSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class ListAnalysisLogExportsInputPaginateTypeDef(TypedDict):
    membershipIdentifier: str
    analysisIdentifier: NotRequired[str]
    status: NotRequired[AnalysisLogExportStatusType]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListAnalysisTemplatesInputPaginateTypeDef(TypedDict):
    membershipIdentifier: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListCollaborationAnalysisTemplatesInputPaginateTypeDef(TypedDict):
    collaborationIdentifier: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListCollaborationChangeRequestsInputPaginateTypeDef(TypedDict):
    collaborationIdentifier: str
    status: NotRequired[ChangeRequestStatusType]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListCollaborationConfiguredAudienceModelAssociationsInputPaginateTypeDef(TypedDict):
    collaborationIdentifier: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListCollaborationIdNamespaceAssociationsInputPaginateTypeDef(TypedDict):
    collaborationIdentifier: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListCollaborationPrivacyBudgetTemplatesInputPaginateTypeDef(TypedDict):
    collaborationIdentifier: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListCollaborationPrivacyBudgetsInputPaginateTypeDef(TypedDict):
    collaborationIdentifier: str
    privacyBudgetType: PrivacyBudgetTypeType
    accessBudgetResourceArn: NotRequired[str]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListCollaborationsInputPaginateTypeDef(TypedDict):
    memberStatus: NotRequired[FilterableMemberStatusType]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListConfiguredAudienceModelAssociationsInputPaginateTypeDef(TypedDict):
    membershipIdentifier: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListConfiguredTableAssociationsInputPaginateTypeDef(TypedDict):
    membershipIdentifier: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListConfiguredTablesInputPaginateTypeDef(TypedDict):
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListIdMappingTablesInputPaginateTypeDef(TypedDict):
    membershipIdentifier: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListIdNamespaceAssociationsInputPaginateTypeDef(TypedDict):
    membershipIdentifier: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListIntermediateTableVersionsInputPaginateTypeDef(TypedDict):
    membershipIdentifier: str
    intermediateTableIdentifier: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListIntermediateTablesInputPaginateTypeDef(TypedDict):
    membershipIdentifier: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListMembersInputPaginateTypeDef(TypedDict):
    collaborationIdentifier: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListMembershipsInputPaginateTypeDef(TypedDict):
    status: NotRequired[MembershipStatusType]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListPrivacyBudgetTemplatesInputPaginateTypeDef(TypedDict):
    membershipIdentifier: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListPrivacyBudgetsInputPaginateTypeDef(TypedDict):
    membershipIdentifier: str
    privacyBudgetType: PrivacyBudgetTypeType
    accessBudgetResourceArn: NotRequired[str]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListProtectedJobsInputPaginateTypeDef(TypedDict):
    membershipIdentifier: str
    status: NotRequired[ProtectedJobStatusType]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListProtectedQueriesInputPaginateTypeDef(TypedDict):
    membershipIdentifier: str
    status: NotRequired[ProtectedQueryStatusType]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListSchemasInputPaginateTypeDef(TypedDict):
    collaborationIdentifier: str
    schemaType: NotRequired[SchemaTypeType]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListPrivacyBudgetTemplatesOutputTypeDef(TypedDict):
    privacyBudgetTemplateSummaries: list[PrivacyBudgetTemplateSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class ListSchemasOutputTypeDef(TypedDict):
    schemaSummaries: list[SchemaSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


MLMemberAbilitiesUnionTypeDef = Union[MLMemberAbilitiesTypeDef, MLMemberAbilitiesOutputTypeDef]


class MLPaymentConfigTypeDef(TypedDict):
    modelTraining: NotRequired[ModelTrainingPaymentConfigTypeDef]
    modelInference: NotRequired[ModelInferencePaymentConfigTypeDef]
    syntheticDataGeneration: NotRequired[SyntheticDataGenerationPaymentConfigTypeDef]


class MembershipMLPaymentConfigTypeDef(TypedDict):
    modelTraining: NotRequired[MembershipModelTrainingPaymentConfigTypeDef]
    modelInference: NotRequired[MembershipModelInferencePaymentConfigTypeDef]
    syntheticDataGeneration: NotRequired[MembershipSyntheticDataGenerationPaymentConfigTypeDef]


class MembershipProtectedJobOutputConfigurationTypeDef(TypedDict):
    s3: NotRequired[ProtectedJobS3OutputConfigurationInputTypeDef]


class MembershipProtectedQueryOutputConfigurationTypeDef(TypedDict):
    s3: NotRequired[ProtectedQueryS3OutputConfigurationTypeDef]


class PopulationAnalysisConfigurationTypeDef(TypedDict):
    sqlParameters: NotRequired[PopulationAnalysisSqlParametersTypeDef]
    jobParameters: NotRequired[PopulationAnalysisJobParametersTypeDef]


class ProtectedJobConfigurationDetailsTypeDef(TypedDict):
    directAnalysisConfigurationDetails: NotRequired[
        ProtectedJobDirectAnalysisConfigurationDetailsTypeDef
    ]


class ProtectedJobErrorTypeDef(TypedDict):
    message: str
    code: str
    retry: NotRequired[RetryInfoTypeDef]


class ProtectedQueryErrorTypeDef(TypedDict):
    message: str
    code: str
    retry: NotRequired[RetryInfoTypeDef]


class ProtectedJobOutputConfigurationInputTypeDef(TypedDict):
    member: NotRequired[ProtectedJobMemberOutputConfigurationInputTypeDef]


class ProtectedJobOutputConfigurationOutputTypeDef(TypedDict):
    s3: NotRequired[ProtectedJobS3OutputConfigurationOutputTypeDef]
    member: NotRequired[ProtectedJobMemberOutputConfigurationOutputTypeDef]
    intermediateTable: NotRequired[IntermediateTableOutputConfigurationTypeDef]


class ProtectedJobOutputTypeDef(TypedDict):
    s3: NotRequired[ProtectedJobS3OutputTypeDef]
    memberList: NotRequired[list[ProtectedJobSingleMemberOutputTypeDef]]


ProtectedJobParametersUnionTypeDef = Union[
    ProtectedJobParametersTypeDef, ProtectedJobParametersOutputTypeDef
]
ProtectedJobWorkerComputeConfigurationOutputTypeDef = TypedDict(
    "ProtectedJobWorkerComputeConfigurationOutputTypeDef",
    {
        "type": ProtectedJobWorkerComputeTypeType,
        "number": int,
        "properties": NotRequired[WorkerComputeConfigurationPropertiesOutputTypeDef],
    },
)
WorkerComputeConfigurationOutputTypeDef = TypedDict(
    "WorkerComputeConfigurationOutputTypeDef",
    {
        "type": NotRequired[WorkerComputeTypeType],
        "number": NotRequired[int],
        "properties": NotRequired[WorkerComputeConfigurationPropertiesOutputTypeDef],
    },
)


class ProtectedQueryDistributeOutputConfigurationLocationTypeDef(TypedDict):
    s3: NotRequired[ProtectedQueryS3OutputConfigurationTypeDef]
    member: NotRequired[ProtectedQueryMemberOutputConfigurationTypeDef]


class ProtectedQueryDistributeOutputTypeDef(TypedDict):
    s3: NotRequired[ProtectedQueryS3OutputTypeDef]
    memberList: NotRequired[list[ProtectedQuerySingleMemberOutputTypeDef]]


ProtectedQuerySQLParametersUnionTypeDef = Union[
    ProtectedQuerySQLParametersTypeDef, ProtectedQuerySQLParametersOutputTypeDef
]


class QueryConstraintTypeDef(TypedDict):
    requireOverlap: NotRequired[QueryConstraintRequireOverlapTypeDef]


class SchemaStatusDetailTypeDef(TypedDict):
    status: SchemaStatusType
    analysisType: AnalysisTypeType
    reasons: NotRequired[list[SchemaStatusReasonTypeDef]]
    analysisRuleType: NotRequired[AnalysisRuleTypeType]
    configurations: NotRequired[list[Literal["DIFFERENTIAL_PRIVACY"]]]


class SnowflakeTableSchemaOutputTypeDef(TypedDict):
    v1: NotRequired[list[SnowflakeTableSchemaV1TypeDef]]


class SnowflakeTableSchemaTypeDef(TypedDict):
    v1: NotRequired[Sequence[SnowflakeTableSchemaV1TypeDef]]


WorkerComputeConfigurationPropertiesUnionTypeDef = Union[
    WorkerComputeConfigurationPropertiesTypeDef, WorkerComputeConfigurationPropertiesOutputTypeDef
]


class PrivacyBudgetTemplateParametersInputTypeDef(TypedDict):
    differentialPrivacy: NotRequired[DifferentialPrivacyTemplateParametersInputTypeDef]
    accessBudget: NotRequired[AccessBudgetsPrivacyTemplateParametersInputTypeDef]


class PrivacyBudgetTemplateParametersOutputTypeDef(TypedDict):
    differentialPrivacy: NotRequired[DifferentialPrivacyTemplateParametersOutputTypeDef]
    accessBudget: NotRequired[AccessBudgetsPrivacyTemplateParametersOutputTypeDef]


class PrivacyBudgetTemplateUpdateParametersTypeDef(TypedDict):
    differentialPrivacy: NotRequired[DifferentialPrivacyTemplateUpdateParametersTypeDef]
    accessBudget: NotRequired[AccessBudgetsPrivacyTemplateUpdateParametersTypeDef]


class AnalysisLogExportResultConfigurationTypeDef(TypedDict):
    outputConfiguration: AnalysisLogExportOutputConfigurationTypeDef


class AnalysisSourceMetadataTypeDef(TypedDict):
    artifacts: NotRequired[AnalysisTemplateArtifactMetadataTypeDef]


class AnalysisTemplateArtifactsOutputTypeDef(TypedDict):
    entryPoint: AnalysisTemplateArtifactTypeDef
    roleArn: str
    additionalArtifacts: NotRequired[list[AnalysisTemplateArtifactTypeDef]]


class AnalysisTemplateArtifactsTypeDef(TypedDict):
    entryPoint: AnalysisTemplateArtifactTypeDef
    roleArn: str
    additionalArtifacts: NotRequired[Sequence[AnalysisTemplateArtifactTypeDef]]


class CreateConfiguredTableAssociationOutputTypeDef(TypedDict):
    configuredTableAssociation: ConfiguredTableAssociationTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class GetConfiguredTableAssociationOutputTypeDef(TypedDict):
    configuredTableAssociation: ConfiguredTableAssociationTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateConfiguredTableAssociationOutputTypeDef(TypedDict):
    configuredTableAssociation: ConfiguredTableAssociationTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class ListCollaborationIdNamespaceAssociationsOutputTypeDef(TypedDict):
    collaborationIdNamespaceAssociationSummaries: list[
        CollaborationIdNamespaceAssociationSummaryTypeDef
    ]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class ListIdNamespaceAssociationsOutputTypeDef(TypedDict):
    idNamespaceAssociationSummaries: list[IdNamespaceAssociationSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class GetCollaborationIdNamespaceAssociationOutputTypeDef(TypedDict):
    collaborationIdNamespaceAssociation: CollaborationIdNamespaceAssociationTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class CreateIdNamespaceAssociationOutputTypeDef(TypedDict):
    idNamespaceAssociation: IdNamespaceAssociationTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class GetIdNamespaceAssociationOutputTypeDef(TypedDict):
    idNamespaceAssociation: IdNamespaceAssociationTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateIdNamespaceAssociationOutputTypeDef(TypedDict):
    idNamespaceAssociation: IdNamespaceAssociationTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class CreateCollaborationOutputTypeDef(TypedDict):
    collaboration: CollaborationTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class GetCollaborationOutputTypeDef(TypedDict):
    collaboration: CollaborationTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateCollaborationOutputTypeDef(TypedDict):
    collaboration: CollaborationTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class MLSyntheticDataParametersOutputTypeDef(TypedDict):
    epsilon: float
    maxMembershipInferenceAttackScore: float
    columnClassification: ColumnClassificationDetailsOutputTypeDef


class MLSyntheticDataParametersTypeDef(TypedDict):
    epsilon: float
    maxMembershipInferenceAttackScore: float
    columnClassification: ColumnClassificationDetailsTypeDef


class ReceiverConfigurationTypeDef(TypedDict):
    analysisType: AnalysisTypeType
    configurationDetails: NotRequired[ConfigurationDetailsTypeDef]


class ConfiguredTableAssociationAnalysisRulePolicyOutputTypeDef(TypedDict):
    v1: NotRequired[ConfiguredTableAssociationAnalysisRulePolicyV1OutputTypeDef]


class ConfiguredTableAssociationAnalysisRulePolicyTypeDef(TypedDict):
    v1: NotRequired[ConfiguredTableAssociationAnalysisRulePolicyV1TypeDef]


class ListIdMappingTablesOutputTypeDef(TypedDict):
    idMappingTableSummaries: list[IdMappingTableSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class DatabricksTableReferenceTypeDef(TypedDict):
    schemaName: str
    tableName: str
    workspaceUrl: str
    connectionType: DatabricksConnectionTypeTypeDef


class AnalysisRuleCustomOutputTypeDef(TypedDict):
    allowedAnalyses: list[str]
    allowedAnalysisProviders: NotRequired[list[str]]
    additionalAnalyses: NotRequired[AdditionalAnalysesType]
    disallowedOutputColumns: NotRequired[list[str]]
    differentialPrivacy: NotRequired[DifferentialPrivacyConfigurationOutputTypeDef]
    aggregationThresholds: NotRequired[list[AggregationThresholdOutputTypeDef]]
    comparisonControls: NotRequired[ComparisonControlsOutputTypeDef]
    allowedResultReceivers: NotRequired[list[str]]
    allowedAdditionalAnalyses: NotRequired[list[str]]


class ConsolidatedPolicyCustomTypeDef(TypedDict):
    allowedAnalyses: list[str]
    allowedAnalysisProviders: NotRequired[list[str]]
    additionalAnalyses: NotRequired[AdditionalAnalysesType]
    disallowedOutputColumns: NotRequired[list[str]]
    differentialPrivacy: NotRequired[DifferentialPrivacyConfigurationOutputTypeDef]
    aggregationThresholds: NotRequired[list[AggregationThresholdOutputTypeDef]]
    comparisonControls: NotRequired[ComparisonControlsOutputTypeDef]
    allowedResultReceivers: NotRequired[list[str]]
    allowedAdditionalAnalyses: NotRequired[list[str]]


class IntermediateTableAnalysisRuleCustomOutputTypeDef(TypedDict):
    allowedAnalyses: NotRequired[list[str]]
    additionalAnalyses: NotRequired[AdditionalAnalysesType]
    allowedAdditionalAnalyses: NotRequired[list[str]]
    allowedAnalysisProviders: NotRequired[list[str]]
    allowedResultReceivers: NotRequired[list[str]]
    differentialPrivacy: NotRequired[DifferentialPrivacyConfigurationOutputTypeDef]
    disallowedOutputColumns: NotRequired[list[str]]
    aggregationThresholds: NotRequired[list[AggregationThresholdOutputTypeDef]]
    comparisonControls: NotRequired[ComparisonControlsOutputTypeDef]


class AnalysisRuleCustomTypeDef(TypedDict):
    allowedAnalyses: Sequence[str]
    allowedAnalysisProviders: NotRequired[Sequence[str]]
    additionalAnalyses: NotRequired[AdditionalAnalysesType]
    disallowedOutputColumns: NotRequired[Sequence[str]]
    differentialPrivacy: NotRequired[DifferentialPrivacyConfigurationTypeDef]
    aggregationThresholds: NotRequired[Sequence[AggregationThresholdTypeDef]]
    comparisonControls: NotRequired[ComparisonControlsTypeDef]
    allowedResultReceivers: NotRequired[Sequence[str]]
    allowedAdditionalAnalyses: NotRequired[Sequence[str]]


class IntermediateTableAnalysisRuleCustomTypeDef(TypedDict):
    allowedAnalyses: NotRequired[Sequence[str]]
    additionalAnalyses: NotRequired[AdditionalAnalysesType]
    allowedAdditionalAnalyses: NotRequired[Sequence[str]]
    allowedAnalysisProviders: NotRequired[Sequence[str]]
    allowedResultReceivers: NotRequired[Sequence[str]]
    differentialPrivacy: NotRequired[DifferentialPrivacyConfigurationTypeDef]
    disallowedOutputColumns: NotRequired[Sequence[str]]
    aggregationThresholds: NotRequired[Sequence[AggregationThresholdTypeDef]]
    comparisonControls: NotRequired[ComparisonControlsTypeDef]


class PrivacyImpactTypeDef(TypedDict):
    differentialPrivacy: NotRequired[DifferentialPrivacyPrivacyImpactTypeDef]


class PreviewPrivacyImpactInputTypeDef(TypedDict):
    membershipIdentifier: str
    parameters: PreviewPrivacyImpactParametersInputTypeDef


class PrivacyBudgetTypeDef(TypedDict):
    differentialPrivacy: NotRequired[DifferentialPrivacyPrivacyBudgetTypeDef]
    accessBudget: NotRequired[AccessBudgetTypeDef]


IdMappingTableTypeDef = TypedDict(
    "IdMappingTableTypeDef",
    {
        "id": str,
        "arn": str,
        "inputReferenceConfig": IdMappingTableInputReferenceConfigTypeDef,
        "membershipId": str,
        "membershipArn": str,
        "collaborationId": str,
        "collaborationArn": str,
        "name": str,
        "createTime": datetime,
        "updateTime": datetime,
        "inputReferenceProperties": IdMappingTableInputReferencePropertiesTypeDef,
        "description": NotRequired[str],
        "kmsKeyArn": NotRequired[str],
        "childResources": NotRequired[list[ChildResourceTypeDef]],
    },
)


class SchemaTypePropertiesTypeDef(TypedDict):
    idMappingTable: NotRequired[IdMappingTableSchemaTypePropertiesTypeDef]
    intermediateTable: NotRequired[IntermediateTableSchemaTypePropertiesTypeDef]
    configuredTableAssociation: NotRequired[ConfiguredTableAssociationSchemaTypePropertiesTypeDef]


class IntermediateTableInheritedConstraintsTypeDef(TypedDict):
    additionalAnalyses: NotRequired[InheritedAdditionalAnalysesTypeDef]
    allowedAdditionalAnalyses: NotRequired[InheritedAllowedAdditionalAnalysesTypeDef]
    allowedResultReceivers: NotRequired[InheritedAllowedResultReceiversTypeDef]
    disallowedOutputColumns: NotRequired[InheritedDisallowedOutputColumnsTypeDef]


class PaymentConfigurationTypeDef(TypedDict):
    queryCompute: QueryComputePaymentConfigTypeDef
    machineLearning: NotRequired[MLPaymentConfigTypeDef]
    jobCompute: NotRequired[JobComputePaymentConfigTypeDef]


class MembershipPaymentConfigurationTypeDef(TypedDict):
    queryCompute: MembershipQueryComputePaymentConfigTypeDef
    machineLearning: NotRequired[MembershipMLPaymentConfigTypeDef]
    jobCompute: NotRequired[MembershipJobComputePaymentConfigTypeDef]


class UpdateMembershipPaymentConfigurationTypeDef(TypedDict):
    queryCompute: NotRequired[MembershipQueryComputePaymentConfigTypeDef]
    machineLearning: NotRequired[MembershipMLPaymentConfigTypeDef]
    jobCompute: NotRequired[MembershipJobComputePaymentConfigTypeDef]


class MembershipProtectedJobResultConfigurationTypeDef(TypedDict):
    outputConfiguration: MembershipProtectedJobOutputConfigurationTypeDef
    roleArn: str


class MembershipProtectedQueryResultConfigurationTypeDef(TypedDict):
    outputConfiguration: MembershipProtectedQueryOutputConfigurationTypeDef
    roleArn: NotRequired[str]


class CreateIntermediateTableInputTypeDef(TypedDict):
    membershipIdentifier: str
    name: str
    populationAnalysisConfiguration: PopulationAnalysisConfigurationTypeDef
    description: NotRequired[str]
    kmsKeyArn: NotRequired[str]
    retentionInDays: NotRequired[int]
    tags: NotRequired[Mapping[str, str]]


class ProtectedJobReceiverConfigurationTypeDef(TypedDict):
    analysisType: Literal["DIRECT_ANALYSIS"]
    configurationDetails: NotRequired[ProtectedJobConfigurationDetailsTypeDef]


class ProtectedJobResultConfigurationInputTypeDef(TypedDict):
    outputConfiguration: ProtectedJobOutputConfigurationInputTypeDef


class ProtectedJobResultConfigurationOutputTypeDef(TypedDict):
    outputConfiguration: ProtectedJobOutputConfigurationOutputTypeDef


class ProtectedJobResultTypeDef(TypedDict):
    output: ProtectedJobOutputTypeDef


class ProtectedJobComputeConfigurationOutputTypeDef(TypedDict):
    worker: NotRequired[ProtectedJobWorkerComputeConfigurationOutputTypeDef]


class ComputeConfigurationOutputTypeDef(TypedDict):
    worker: NotRequired[WorkerComputeConfigurationOutputTypeDef]


class ProtectedQueryDistributeOutputConfigurationOutputTypeDef(TypedDict):
    locations: list[ProtectedQueryDistributeOutputConfigurationLocationTypeDef]


class ProtectedQueryDistributeOutputConfigurationTypeDef(TypedDict):
    locations: Sequence[ProtectedQueryDistributeOutputConfigurationLocationTypeDef]


class ProtectedQueryOutputTypeDef(TypedDict):
    s3: NotRequired[ProtectedQueryS3OutputTypeDef]
    memberList: NotRequired[list[ProtectedQuerySingleMemberOutputTypeDef]]
    distribute: NotRequired[ProtectedQueryDistributeOutputTypeDef]


class AnalysisRuleIdMappingTableTypeDef(TypedDict):
    joinColumns: list[str]
    queryConstraints: list[QueryConstraintTypeDef]
    dimensionColumns: NotRequired[list[str]]


class SnowflakeTableReferenceOutputTypeDef(TypedDict):
    secretArn: str
    accountIdentifier: str
    databaseName: str
    tableName: str
    schemaName: str
    tableSchema: SnowflakeTableSchemaOutputTypeDef


class SnowflakeTableReferenceTypeDef(TypedDict):
    secretArn: str
    accountIdentifier: str
    databaseName: str
    tableName: str
    schemaName: str
    tableSchema: SnowflakeTableSchemaTypeDef


ProtectedJobWorkerComputeConfigurationTypeDef = TypedDict(
    "ProtectedJobWorkerComputeConfigurationTypeDef",
    {
        "type": ProtectedJobWorkerComputeTypeType,
        "number": int,
        "properties": NotRequired[WorkerComputeConfigurationPropertiesUnionTypeDef],
    },
)
WorkerComputeConfigurationTypeDef = TypedDict(
    "WorkerComputeConfigurationTypeDef",
    {
        "type": NotRequired[WorkerComputeTypeType],
        "number": NotRequired[int],
        "properties": NotRequired[WorkerComputeConfigurationPropertiesUnionTypeDef],
    },
)


class CreatePrivacyBudgetTemplateInputTypeDef(TypedDict):
    membershipIdentifier: str
    privacyBudgetType: PrivacyBudgetTypeType
    parameters: PrivacyBudgetTemplateParametersInputTypeDef
    autoRefresh: NotRequired[PrivacyBudgetTemplateAutoRefreshType]
    tags: NotRequired[Mapping[str, str]]


CollaborationPrivacyBudgetTemplateTypeDef = TypedDict(
    "CollaborationPrivacyBudgetTemplateTypeDef",
    {
        "id": str,
        "arn": str,
        "collaborationId": str,
        "collaborationArn": str,
        "creatorAccountId": str,
        "createTime": datetime,
        "updateTime": datetime,
        "privacyBudgetType": PrivacyBudgetTypeType,
        "autoRefresh": PrivacyBudgetTemplateAutoRefreshType,
        "parameters": PrivacyBudgetTemplateParametersOutputTypeDef,
    },
)
PrivacyBudgetTemplateTypeDef = TypedDict(
    "PrivacyBudgetTemplateTypeDef",
    {
        "id": str,
        "arn": str,
        "membershipId": str,
        "membershipArn": str,
        "collaborationId": str,
        "collaborationArn": str,
        "createTime": datetime,
        "updateTime": datetime,
        "privacyBudgetType": PrivacyBudgetTypeType,
        "autoRefresh": PrivacyBudgetTemplateAutoRefreshType,
        "parameters": PrivacyBudgetTemplateParametersOutputTypeDef,
    },
)


class UpdatePrivacyBudgetTemplateInputTypeDef(TypedDict):
    membershipIdentifier: str
    privacyBudgetTemplateIdentifier: str
    privacyBudgetType: PrivacyBudgetTypeType
    parameters: NotRequired[PrivacyBudgetTemplateUpdateParametersTypeDef]


class AnalysisLogExportTypeDef(TypedDict):
    analysisLogExportId: str
    analysisId: str
    analysisType: Literal["PROTECTED_QUERY"]
    membershipId: str
    status: AnalysisLogExportStatusType
    resultConfiguration: AnalysisLogExportResultConfigurationTypeDef
    createTime: datetime
    updateTime: datetime
    error: NotRequired[AnalysisLogExportErrorTypeDef]


class StartAnalysisLogExportInputTypeDef(TypedDict):
    membershipIdentifier: str
    analysisId: str
    analysisType: Literal["PROTECTED_QUERY"]
    resultConfiguration: AnalysisLogExportResultConfigurationTypeDef


class AnalysisSourceOutputTypeDef(TypedDict):
    text: NotRequired[str]
    artifacts: NotRequired[AnalysisTemplateArtifactsOutputTypeDef]


class AnalysisSourceTypeDef(TypedDict):
    text: NotRequired[str]
    artifacts: NotRequired[AnalysisTemplateArtifactsTypeDef]


class SyntheticDataParametersOutputTypeDef(TypedDict):
    mlSyntheticDataParameters: NotRequired[MLSyntheticDataParametersOutputTypeDef]


class SyntheticDataParametersTypeDef(TypedDict):
    mlSyntheticDataParameters: NotRequired[MLSyntheticDataParametersTypeDef]


ProtectedQuerySummaryTypeDef = TypedDict(
    "ProtectedQuerySummaryTypeDef",
    {
        "id": str,
        "membershipId": str,
        "membershipArn": str,
        "createTime": datetime,
        "status": ProtectedQueryStatusType,
        "receiverConfigurations": list[ReceiverConfigurationTypeDef],
        "queryComputePayerAccountId": NotRequired[str],
        "intermediateTableConfiguration": NotRequired[IntermediateTableOutputConfigurationTypeDef],
    },
)
ConfiguredTableAssociationAnalysisRuleTypeDef = TypedDict(
    "ConfiguredTableAssociationAnalysisRuleTypeDef",
    {
        "membershipIdentifier": str,
        "configuredTableAssociationId": str,
        "configuredTableAssociationArn": str,
        "policy": ConfiguredTableAssociationAnalysisRulePolicyOutputTypeDef,
        "type": ConfiguredTableAssociationAnalysisRuleTypeType,
        "createTime": datetime,
        "updateTime": datetime,
    },
)
ConfiguredTableAssociationAnalysisRulePolicyUnionTypeDef = Union[
    ConfiguredTableAssociationAnalysisRulePolicyTypeDef,
    ConfiguredTableAssociationAnalysisRulePolicyOutputTypeDef,
]
ConfiguredTableAnalysisRulePolicyV1OutputTypeDef = TypedDict(
    "ConfiguredTableAnalysisRulePolicyV1OutputTypeDef",
    {
        "list": NotRequired[AnalysisRuleListOutputTypeDef],
        "aggregation": NotRequired[AnalysisRuleAggregationOutputTypeDef],
        "custom": NotRequired[AnalysisRuleCustomOutputTypeDef],
    },
)
ConsolidatedPolicyV1TypeDef = TypedDict(
    "ConsolidatedPolicyV1TypeDef",
    {
        "list": NotRequired[ConsolidatedPolicyListTypeDef],
        "aggregation": NotRequired[ConsolidatedPolicyAggregationTypeDef],
        "custom": NotRequired[ConsolidatedPolicyCustomTypeDef],
    },
)


class IntermediateTableAnalysisRulePolicyV1OutputTypeDef(TypedDict):
    custom: NotRequired[IntermediateTableAnalysisRuleCustomOutputTypeDef]


ConfiguredTableAnalysisRulePolicyV1TypeDef = TypedDict(
    "ConfiguredTableAnalysisRulePolicyV1TypeDef",
    {
        "list": NotRequired[AnalysisRuleListTypeDef],
        "aggregation": NotRequired[AnalysisRuleAggregationTypeDef],
        "custom": NotRequired[AnalysisRuleCustomTypeDef],
    },
)


class IntermediateTableAnalysisRulePolicyV1TypeDef(TypedDict):
    custom: NotRequired[IntermediateTableAnalysisRuleCustomTypeDef]


class PreviewPrivacyImpactOutputTypeDef(TypedDict):
    privacyImpact: PrivacyImpactTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


CollaborationPrivacyBudgetSummaryTypeDef = TypedDict(
    "CollaborationPrivacyBudgetSummaryTypeDef",
    {
        "id": str,
        "privacyBudgetTemplateId": str,
        "privacyBudgetTemplateArn": str,
        "collaborationId": str,
        "collaborationArn": str,
        "creatorAccountId": str,
        "type": PrivacyBudgetTypeType,
        "createTime": datetime,
        "updateTime": datetime,
        "budget": PrivacyBudgetTypeDef,
    },
)
PrivacyBudgetSummaryTypeDef = TypedDict(
    "PrivacyBudgetSummaryTypeDef",
    {
        "id": str,
        "privacyBudgetTemplateId": str,
        "privacyBudgetTemplateArn": str,
        "membershipId": str,
        "membershipArn": str,
        "collaborationId": str,
        "collaborationArn": str,
        "type": PrivacyBudgetTypeType,
        "createTime": datetime,
        "updateTime": datetime,
        "budget": PrivacyBudgetTypeDef,
    },
)


class CreateIdMappingTableOutputTypeDef(TypedDict):
    idMappingTable: IdMappingTableTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class GetIdMappingTableOutputTypeDef(TypedDict):
    idMappingTable: IdMappingTableTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateIdMappingTableOutputTypeDef(TypedDict):
    idMappingTable: IdMappingTableTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


SchemaTypeDef = TypedDict(
    "SchemaTypeDef",
    {
        "columns": list[ColumnTypeDef],
        "partitionKeys": list[ColumnTypeDef],
        "analysisRuleTypes": list[AnalysisRuleTypeType],
        "creatorAccountId": str,
        "name": str,
        "collaborationId": str,
        "collaborationArn": str,
        "description": str,
        "createTime": datetime,
        "updateTime": datetime,
        "type": SchemaTypeType,
        "schemaStatusDetails": list[SchemaStatusDetailTypeDef],
        "analysisMethod": NotRequired[AnalysisMethodType],
        "selectedAnalysisMethods": NotRequired[list[SelectedAnalysisMethodType]],
        "resourceArn": NotRequired[str],
        "schemaTypeProperties": NotRequired[SchemaTypePropertiesTypeDef],
    },
)


class IntermediateTableActiveVersionTypeDef(TypedDict):
    versionId: str
    analysisId: str
    analysisType: PopulateIntermediateTableAnalysisTypeType
    inheritedConstraints: IntermediateTableInheritedConstraintsTypeDef
    kmsKeyArn: NotRequired[str]
    parameters: NotRequired[dict[str, str]]
    expirationTime: NotRequired[datetime]


class MemberChangeSpecificationOutputTypeDef(TypedDict):
    accountId: str
    memberAbilities: list[MemberAbilityType]
    mlMemberAbilities: NotRequired[MLMemberAbilitiesOutputTypeDef]
    paymentConfiguration: NotRequired[PaymentConfigurationTypeDef]
    displayName: NotRequired[str]


class MemberChangeSpecificationTypeDef(TypedDict):
    accountId: str
    memberAbilities: Sequence[MemberAbilityType]
    mlMemberAbilities: NotRequired[MLMemberAbilitiesUnionTypeDef]
    paymentConfiguration: NotRequired[PaymentConfigurationTypeDef]
    displayName: NotRequired[str]


class MemberSpecificationTypeDef(TypedDict):
    accountId: str
    memberAbilities: Sequence[MemberAbilityType]
    displayName: str
    mlMemberAbilities: NotRequired[MLMemberAbilitiesUnionTypeDef]
    paymentConfiguration: NotRequired[PaymentConfigurationTypeDef]


class MemberSummaryTypeDef(TypedDict):
    accountId: str
    status: MemberStatusType
    displayName: str
    abilities: list[MemberAbilityType]
    createTime: datetime
    updateTime: datetime
    paymentConfiguration: PaymentConfigurationTypeDef
    mlAbilities: NotRequired[MLMemberAbilitiesOutputTypeDef]
    membershipId: NotRequired[str]
    membershipArn: NotRequired[str]


MembershipSummaryTypeDef = TypedDict(
    "MembershipSummaryTypeDef",
    {
        "id": str,
        "arn": str,
        "collaborationArn": str,
        "collaborationId": str,
        "collaborationCreatorAccountId": str,
        "collaborationCreatorDisplayName": str,
        "collaborationName": str,
        "createTime": datetime,
        "updateTime": datetime,
        "status": MembershipStatusType,
        "memberAbilities": list[MemberAbilityType],
        "paymentConfiguration": MembershipPaymentConfigurationTypeDef,
        "mlMemberAbilities": NotRequired[MLMemberAbilitiesOutputTypeDef],
    },
)


class CreateMembershipInputTypeDef(TypedDict):
    collaborationIdentifier: str
    queryLogStatus: MembershipQueryLogStatusType
    jobLogStatus: NotRequired[MembershipJobLogStatusType]
    tags: NotRequired[Mapping[str, str]]
    defaultResultConfiguration: NotRequired[MembershipProtectedQueryResultConfigurationTypeDef]
    defaultJobResultConfiguration: NotRequired[MembershipProtectedJobResultConfigurationTypeDef]
    paymentConfiguration: NotRequired[MembershipPaymentConfigurationTypeDef]
    isMetricsEnabled: NotRequired[bool]


MembershipTypeDef = TypedDict(
    "MembershipTypeDef",
    {
        "id": str,
        "arn": str,
        "collaborationArn": str,
        "collaborationId": str,
        "collaborationCreatorAccountId": str,
        "collaborationCreatorDisplayName": str,
        "collaborationName": str,
        "createTime": datetime,
        "updateTime": datetime,
        "status": MembershipStatusType,
        "memberAbilities": list[MemberAbilityType],
        "queryLogStatus": MembershipQueryLogStatusType,
        "paymentConfiguration": MembershipPaymentConfigurationTypeDef,
        "mlMemberAbilities": NotRequired[MLMemberAbilitiesOutputTypeDef],
        "jobLogStatus": NotRequired[MembershipJobLogStatusType],
        "defaultResultConfiguration": NotRequired[
            MembershipProtectedQueryResultConfigurationTypeDef
        ],
        "defaultJobResultConfiguration": NotRequired[
            MembershipProtectedJobResultConfigurationTypeDef
        ],
        "isMetricsEnabled": NotRequired[bool],
    },
)


class UpdateMembershipInputTypeDef(TypedDict):
    membershipIdentifier: str
    queryLogStatus: NotRequired[MembershipQueryLogStatusType]
    jobLogStatus: NotRequired[MembershipJobLogStatusType]
    defaultResultConfiguration: NotRequired[MembershipProtectedQueryResultConfigurationTypeDef]
    defaultJobResultConfiguration: NotRequired[MembershipProtectedJobResultConfigurationTypeDef]
    membershipPaymentConfiguration: NotRequired[UpdateMembershipPaymentConfigurationTypeDef]


ProtectedJobSummaryTypeDef = TypedDict(
    "ProtectedJobSummaryTypeDef",
    {
        "id": str,
        "membershipId": str,
        "membershipArn": str,
        "createTime": datetime,
        "status": ProtectedJobStatusType,
        "receiverConfigurations": list[ProtectedJobReceiverConfigurationTypeDef],
        "jobComputePayerAccountId": NotRequired[str],
        "intermediateTableConfiguration": NotRequired[IntermediateTableOutputConfigurationTypeDef],
    },
)
ProtectedJobTypeDef = TypedDict(
    "ProtectedJobTypeDef",
    {
        "id": str,
        "membershipId": str,
        "membershipArn": str,
        "createTime": datetime,
        "status": ProtectedJobStatusType,
        "jobParameters": NotRequired[ProtectedJobParametersOutputTypeDef],
        "resultConfiguration": NotRequired[ProtectedJobResultConfigurationOutputTypeDef],
        "statistics": NotRequired[ProtectedJobStatisticsTypeDef],
        "result": NotRequired[ProtectedJobResultTypeDef],
        "error": NotRequired[ProtectedJobErrorTypeDef],
        "computeConfiguration": NotRequired[ProtectedJobComputeConfigurationOutputTypeDef],
        "jobComputePayerAccountId": NotRequired[str],
    },
)


class ProtectedQueryOutputConfigurationOutputTypeDef(TypedDict):
    s3: NotRequired[ProtectedQueryS3OutputConfigurationTypeDef]
    member: NotRequired[ProtectedQueryMemberOutputConfigurationTypeDef]
    distribute: NotRequired[ProtectedQueryDistributeOutputConfigurationOutputTypeDef]
    intermediateTable: NotRequired[IntermediateTableOutputConfigurationTypeDef]


class ProtectedQueryOutputConfigurationTypeDef(TypedDict):
    s3: NotRequired[ProtectedQueryS3OutputConfigurationTypeDef]
    member: NotRequired[ProtectedQueryMemberOutputConfigurationTypeDef]
    distribute: NotRequired[ProtectedQueryDistributeOutputConfigurationTypeDef]
    intermediateTable: NotRequired[IntermediateTableOutputConfigurationTypeDef]


class ProtectedQueryResultTypeDef(TypedDict):
    output: ProtectedQueryOutputTypeDef


AnalysisRulePolicyV1TypeDef = TypedDict(
    "AnalysisRulePolicyV1TypeDef",
    {
        "list": NotRequired[AnalysisRuleListOutputTypeDef],
        "aggregation": NotRequired[AnalysisRuleAggregationOutputTypeDef],
        "custom": NotRequired[AnalysisRuleCustomOutputTypeDef],
        "idMappingTable": NotRequired[AnalysisRuleIdMappingTableTypeDef],
    },
)


class TableReferenceOutputTypeDef(TypedDict):
    glue: NotRequired[GlueTableReferenceTypeDef]
    snowflake: NotRequired[SnowflakeTableReferenceOutputTypeDef]
    athena: NotRequired[AthenaTableReferenceTypeDef]
    databricks: NotRequired[DatabricksTableReferenceTypeDef]


class TableReferenceTypeDef(TypedDict):
    glue: NotRequired[GlueTableReferenceTypeDef]
    snowflake: NotRequired[SnowflakeTableReferenceTypeDef]
    athena: NotRequired[AthenaTableReferenceTypeDef]
    databricks: NotRequired[DatabricksTableReferenceTypeDef]


ProtectedJobWorkerComputeConfigurationUnionTypeDef = Union[
    ProtectedJobWorkerComputeConfigurationTypeDef,
    ProtectedJobWorkerComputeConfigurationOutputTypeDef,
]


class ComputeConfigurationTypeDef(TypedDict):
    worker: NotRequired[WorkerComputeConfigurationTypeDef]


WorkerComputeConfigurationUnionTypeDef = Union[
    WorkerComputeConfigurationTypeDef, WorkerComputeConfigurationOutputTypeDef
]


class GetCollaborationPrivacyBudgetTemplateOutputTypeDef(TypedDict):
    collaborationPrivacyBudgetTemplate: CollaborationPrivacyBudgetTemplateTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class CreatePrivacyBudgetTemplateOutputTypeDef(TypedDict):
    privacyBudgetTemplate: PrivacyBudgetTemplateTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class GetPrivacyBudgetTemplateOutputTypeDef(TypedDict):
    privacyBudgetTemplate: PrivacyBudgetTemplateTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class UpdatePrivacyBudgetTemplateOutputTypeDef(TypedDict):
    privacyBudgetTemplate: PrivacyBudgetTemplateTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class GetAnalysisLogExportOutputTypeDef(TypedDict):
    analysisLogExport: AnalysisLogExportTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class StartAnalysisLogExportOutputTypeDef(TypedDict):
    analysisLogExport: AnalysisLogExportTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


AnalysisSourceUnionTypeDef = Union[AnalysisSourceTypeDef, AnalysisSourceOutputTypeDef]
AnalysisTemplateTypeDef = TypedDict(
    "AnalysisTemplateTypeDef",
    {
        "id": str,
        "arn": str,
        "collaborationId": str,
        "collaborationArn": str,
        "membershipId": str,
        "membershipArn": str,
        "name": str,
        "createTime": datetime,
        "updateTime": datetime,
        "schema": AnalysisSchemaOutputTypeDef,
        "format": AnalysisFormatType,
        "source": AnalysisSourceOutputTypeDef,
        "description": NotRequired[str],
        "sourceMetadata": NotRequired[AnalysisSourceMetadataTypeDef],
        "analysisParameters": NotRequired[list[AnalysisParameterTypeDef]],
        "validations": NotRequired[list[AnalysisTemplateValidationStatusDetailTypeDef]],
        "errorMessageConfiguration": NotRequired[ErrorMessageConfigurationTypeDef],
        "syntheticDataParameters": NotRequired[SyntheticDataParametersOutputTypeDef],
    },
)
CollaborationAnalysisTemplateTypeDef = TypedDict(
    "CollaborationAnalysisTemplateTypeDef",
    {
        "id": str,
        "arn": str,
        "collaborationId": str,
        "collaborationArn": str,
        "creatorAccountId": str,
        "name": str,
        "createTime": datetime,
        "updateTime": datetime,
        "schema": AnalysisSchemaOutputTypeDef,
        "format": AnalysisFormatType,
        "description": NotRequired[str],
        "source": NotRequired[AnalysisSourceOutputTypeDef],
        "sourceMetadata": NotRequired[AnalysisSourceMetadataTypeDef],
        "analysisParameters": NotRequired[list[AnalysisParameterTypeDef]],
        "validations": NotRequired[list[AnalysisTemplateValidationStatusDetailTypeDef]],
        "errorMessageConfiguration": NotRequired[ErrorMessageConfigurationTypeDef],
        "syntheticDataParameters": NotRequired[SyntheticDataParametersOutputTypeDef],
    },
)
SyntheticDataParametersUnionTypeDef = Union[
    SyntheticDataParametersTypeDef, SyntheticDataParametersOutputTypeDef
]


class ListProtectedQueriesOutputTypeDef(TypedDict):
    protectedQueries: list[ProtectedQuerySummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class CreateConfiguredTableAssociationAnalysisRuleOutputTypeDef(TypedDict):
    analysisRule: ConfiguredTableAssociationAnalysisRuleTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class GetConfiguredTableAssociationAnalysisRuleOutputTypeDef(TypedDict):
    analysisRule: ConfiguredTableAssociationAnalysisRuleTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateConfiguredTableAssociationAnalysisRuleOutputTypeDef(TypedDict):
    analysisRule: ConfiguredTableAssociationAnalysisRuleTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class CreateConfiguredTableAssociationAnalysisRuleInputTypeDef(TypedDict):
    membershipIdentifier: str
    configuredTableAssociationIdentifier: str
    analysisRuleType: ConfiguredTableAssociationAnalysisRuleTypeType
    analysisRulePolicy: ConfiguredTableAssociationAnalysisRulePolicyUnionTypeDef


class UpdateConfiguredTableAssociationAnalysisRuleInputTypeDef(TypedDict):
    membershipIdentifier: str
    configuredTableAssociationIdentifier: str
    analysisRuleType: ConfiguredTableAssociationAnalysisRuleTypeType
    analysisRulePolicy: ConfiguredTableAssociationAnalysisRulePolicyUnionTypeDef


class ConfiguredTableAnalysisRulePolicyOutputTypeDef(TypedDict):
    v1: NotRequired[ConfiguredTableAnalysisRulePolicyV1OutputTypeDef]


class ConsolidatedPolicyTypeDef(TypedDict):
    v1: NotRequired[ConsolidatedPolicyV1TypeDef]


class IntermediateTableAnalysisRulePolicyOutputTypeDef(TypedDict):
    v1: NotRequired[IntermediateTableAnalysisRulePolicyV1OutputTypeDef]


class ConfiguredTableAnalysisRulePolicyTypeDef(TypedDict):
    v1: NotRequired[ConfiguredTableAnalysisRulePolicyV1TypeDef]


class IntermediateTableAnalysisRulePolicyTypeDef(TypedDict):
    v1: NotRequired[IntermediateTableAnalysisRulePolicyV1TypeDef]


class ListCollaborationPrivacyBudgetsOutputTypeDef(TypedDict):
    collaborationPrivacyBudgetSummaries: list[CollaborationPrivacyBudgetSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class ListPrivacyBudgetsOutputTypeDef(TypedDict):
    privacyBudgetSummaries: list[PrivacyBudgetSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class BatchGetSchemaOutputTypeDef(TypedDict):
    schemas: list[SchemaTypeDef]
    errors: list[BatchGetSchemaErrorTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class GetSchemaOutputTypeDef(TypedDict):
    schema: SchemaTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


IntermediateTableTypeDef = TypedDict(
    "IntermediateTableTypeDef",
    {
        "id": str,
        "arn": str,
        "name": str,
        "membershipArn": str,
        "membershipId": str,
        "collaborationArn": str,
        "collaborationId": str,
        "createTime": datetime,
        "updateTime": datetime,
        "status": IntermediateTableStatusType,
        "populationAnalysisConfiguration": PopulationAnalysisConfigurationTypeDef,
        "description": NotRequired[str],
        "childResources": NotRequired[list[ChildResourceTypeDef]],
        "statusReason": NotRequired[str],
        "kmsKeyArn": NotRequired[str],
        "retentionInDays": NotRequired[int],
        "tableDependencies": NotRequired[list[IntermediateTableDependencyTypeDef]],
        "intermediateTableVersion": NotRequired[IntermediateTableActiveVersionTypeDef],
        "analysisRuleTypes": NotRequired[list[Literal["CUSTOM"]]],
        "schema": NotRequired[IntermediateTableSchemaTypeDef],
    },
)


class ChangeSpecificationOutputTypeDef(TypedDict):
    member: NotRequired[MemberChangeSpecificationOutputTypeDef]
    collaboration: NotRequired[CollaborationChangeSpecificationOutputTypeDef]


MemberChangeSpecificationUnionTypeDef = Union[
    MemberChangeSpecificationTypeDef, MemberChangeSpecificationOutputTypeDef
]


class CreateCollaborationInputTypeDef(TypedDict):
    members: Sequence[MemberSpecificationTypeDef]
    name: str
    creatorMemberAbilities: Sequence[MemberAbilityType]
    creatorDisplayName: str
    queryLogStatus: CollaborationQueryLogStatusType
    description: NotRequired[str]
    creatorMLMemberAbilities: NotRequired[MLMemberAbilitiesUnionTypeDef]
    dataEncryptionMetadata: NotRequired[DataEncryptionMetadataTypeDef]
    jobLogStatus: NotRequired[CollaborationJobLogStatusType]
    tags: NotRequired[Mapping[str, str]]
    creatorPaymentConfiguration: NotRequired[PaymentConfigurationTypeDef]
    analyticsEngine: NotRequired[AnalyticsEngineType]
    autoApprovedChangeRequestTypes: NotRequired[Sequence[AutoApprovedChangeTypeType]]
    allowedResultRegions: NotRequired[Sequence[SupportedS3RegionType]]
    isMetricsEnabled: NotRequired[bool]


class ListMembersOutputTypeDef(TypedDict):
    memberSummaries: list[MemberSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class ListMembershipsOutputTypeDef(TypedDict):
    membershipSummaries: list[MembershipSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class CreateMembershipOutputTypeDef(TypedDict):
    membership: MembershipTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class GetMembershipOutputTypeDef(TypedDict):
    membership: MembershipTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateMembershipOutputTypeDef(TypedDict):
    membership: MembershipTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class ListProtectedJobsOutputTypeDef(TypedDict):
    protectedJobs: list[ProtectedJobSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class GetProtectedJobOutputTypeDef(TypedDict):
    protectedJob: ProtectedJobTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class StartProtectedJobOutputTypeDef(TypedDict):
    protectedJob: ProtectedJobTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateProtectedJobOutputTypeDef(TypedDict):
    protectedJob: ProtectedJobTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class ProtectedQueryResultConfigurationOutputTypeDef(TypedDict):
    outputConfiguration: ProtectedQueryOutputConfigurationOutputTypeDef


class ProtectedQueryResultConfigurationTypeDef(TypedDict):
    outputConfiguration: ProtectedQueryOutputConfigurationTypeDef


class AnalysisRulePolicyTypeDef(TypedDict):
    v1: NotRequired[AnalysisRulePolicyV1TypeDef]


ConfiguredTableTypeDef = TypedDict(
    "ConfiguredTableTypeDef",
    {
        "id": str,
        "arn": str,
        "name": str,
        "tableReference": TableReferenceOutputTypeDef,
        "createTime": datetime,
        "updateTime": datetime,
        "analysisRuleTypes": list[ConfiguredTableAnalysisRuleTypeType],
        "analysisMethod": AnalysisMethodType,
        "allowedColumns": list[str],
        "description": NotRequired[str],
        "tableType": NotRequired[TableReferenceTypeType],
        "selectedAnalysisMethods": NotRequired[list[SelectedAnalysisMethodType]],
    },
)
TableReferenceUnionTypeDef = Union[TableReferenceTypeDef, TableReferenceOutputTypeDef]


class ProtectedJobComputeConfigurationTypeDef(TypedDict):
    worker: NotRequired[ProtectedJobWorkerComputeConfigurationUnionTypeDef]


ComputeConfigurationUnionTypeDef = Union[
    ComputeConfigurationTypeDef, ComputeConfigurationOutputTypeDef
]


class CreateAnalysisTemplateOutputTypeDef(TypedDict):
    analysisTemplate: AnalysisTemplateTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class GetAnalysisTemplateOutputTypeDef(TypedDict):
    analysisTemplate: AnalysisTemplateTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateAnalysisTemplateOutputTypeDef(TypedDict):
    analysisTemplate: AnalysisTemplateTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class BatchGetCollaborationAnalysisTemplateOutputTypeDef(TypedDict):
    collaborationAnalysisTemplates: list[CollaborationAnalysisTemplateTypeDef]
    errors: list[BatchGetCollaborationAnalysisTemplateErrorTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class GetCollaborationAnalysisTemplateOutputTypeDef(TypedDict):
    collaborationAnalysisTemplate: CollaborationAnalysisTemplateTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


CreateAnalysisTemplateInputTypeDef = TypedDict(
    "CreateAnalysisTemplateInputTypeDef",
    {
        "membershipIdentifier": str,
        "name": str,
        "format": AnalysisFormatType,
        "source": AnalysisSourceUnionTypeDef,
        "description": NotRequired[str],
        "tags": NotRequired[Mapping[str, str]],
        "analysisParameters": NotRequired[Sequence[AnalysisParameterTypeDef]],
        "schema": NotRequired[AnalysisSchemaUnionTypeDef],
        "errorMessageConfiguration": NotRequired[ErrorMessageConfigurationTypeDef],
        "syntheticDataParameters": NotRequired[SyntheticDataParametersUnionTypeDef],
    },
)
ConfiguredTableAnalysisRuleTypeDef = TypedDict(
    "ConfiguredTableAnalysisRuleTypeDef",
    {
        "configuredTableId": str,
        "configuredTableArn": str,
        "policy": ConfiguredTableAnalysisRulePolicyOutputTypeDef,
        "type": ConfiguredTableAnalysisRuleTypeType,
        "createTime": datetime,
        "updateTime": datetime,
    },
)


class IntermediateTableAnalysisRuleTypeDef(TypedDict):
    intermediateTableIdentifier: str
    intermediateTableArn: str
    analysisRulePolicy: IntermediateTableAnalysisRulePolicyOutputTypeDef
    analysisRuleType: Literal["CUSTOM"]
    createTime: datetime
    updateTime: datetime


ConfiguredTableAnalysisRulePolicyUnionTypeDef = Union[
    ConfiguredTableAnalysisRulePolicyTypeDef, ConfiguredTableAnalysisRulePolicyOutputTypeDef
]
IntermediateTableAnalysisRulePolicyUnionTypeDef = Union[
    IntermediateTableAnalysisRulePolicyTypeDef, IntermediateTableAnalysisRulePolicyOutputTypeDef
]


class CreateIntermediateTableOutputTypeDef(TypedDict):
    intermediateTable: IntermediateTableTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class GetIntermediateTableOutputTypeDef(TypedDict):
    intermediateTable: IntermediateTableTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateIntermediateTableOutputTypeDef(TypedDict):
    intermediateTable: IntermediateTableTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


ChangeTypeDef = TypedDict(
    "ChangeTypeDef",
    {
        "specificationType": ChangeSpecificationTypeType,
        "specification": ChangeSpecificationOutputTypeDef,
        "types": list[ChangeTypeType],
    },
)


class ChangeSpecificationTypeDef(TypedDict):
    member: NotRequired[MemberChangeSpecificationUnionTypeDef]
    collaboration: NotRequired[CollaborationChangeSpecificationUnionTypeDef]


ProtectedQueryTypeDef = TypedDict(
    "ProtectedQueryTypeDef",
    {
        "id": str,
        "membershipId": str,
        "membershipArn": str,
        "createTime": datetime,
        "status": ProtectedQueryStatusType,
        "sqlParameters": NotRequired[ProtectedQuerySQLParametersOutputTypeDef],
        "resultConfiguration": NotRequired[ProtectedQueryResultConfigurationOutputTypeDef],
        "statistics": NotRequired[ProtectedQueryStatisticsTypeDef],
        "result": NotRequired[ProtectedQueryResultTypeDef],
        "error": NotRequired[ProtectedQueryErrorTypeDef],
        "differentialPrivacy": NotRequired[DifferentialPrivacyParametersTypeDef],
        "computeConfiguration": NotRequired[ComputeConfigurationOutputTypeDef],
        "queryComputePayerAccountId": NotRequired[str],
    },
)
ProtectedQueryResultConfigurationUnionTypeDef = Union[
    ProtectedQueryResultConfigurationTypeDef, ProtectedQueryResultConfigurationOutputTypeDef
]
AnalysisRuleTypeDef = TypedDict(
    "AnalysisRuleTypeDef",
    {
        "collaborationId": str,
        "type": AnalysisRuleTypeType,
        "name": str,
        "createTime": datetime,
        "updateTime": datetime,
        "policy": AnalysisRulePolicyTypeDef,
        "collaborationPolicy": NotRequired[
            ConfiguredTableAssociationAnalysisRulePolicyOutputTypeDef
        ],
        "consolidatedPolicy": NotRequired[ConsolidatedPolicyTypeDef],
    },
)


class CreateConfiguredTableOutputTypeDef(TypedDict):
    configuredTable: ConfiguredTableTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class GetConfiguredTableOutputTypeDef(TypedDict):
    configuredTable: ConfiguredTableTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateConfiguredTableOutputTypeDef(TypedDict):
    configuredTable: ConfiguredTableTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class CreateConfiguredTableInputTypeDef(TypedDict):
    name: str
    tableReference: TableReferenceUnionTypeDef
    allowedColumns: Sequence[str]
    analysisMethod: AnalysisMethodType
    description: NotRequired[str]
    selectedAnalysisMethods: NotRequired[Sequence[SelectedAnalysisMethodType]]
    tags: NotRequired[Mapping[str, str]]


class UpdateConfiguredTableInputTypeDef(TypedDict):
    configuredTableIdentifier: str
    name: NotRequired[str]
    description: NotRequired[str]
    tableReference: NotRequired[TableReferenceUnionTypeDef]
    allowedColumns: NotRequired[Sequence[str]]
    analysisMethod: NotRequired[AnalysisMethodType]
    selectedAnalysisMethods: NotRequired[Sequence[SelectedAnalysisMethodType]]


ProtectedJobComputeConfigurationUnionTypeDef = Union[
    ProtectedJobComputeConfigurationTypeDef, ProtectedJobComputeConfigurationOutputTypeDef
]


class CreateConfiguredTableAnalysisRuleOutputTypeDef(TypedDict):
    analysisRule: ConfiguredTableAnalysisRuleTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class GetConfiguredTableAnalysisRuleOutputTypeDef(TypedDict):
    analysisRule: ConfiguredTableAnalysisRuleTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateConfiguredTableAnalysisRuleOutputTypeDef(TypedDict):
    analysisRule: ConfiguredTableAnalysisRuleTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class CreateIntermediateTableAnalysisRuleOutputTypeDef(TypedDict):
    analysisRule: IntermediateTableAnalysisRuleTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class GetIntermediateTableAnalysisRuleOutputTypeDef(TypedDict):
    analysisRule: IntermediateTableAnalysisRuleTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateIntermediateTableAnalysisRuleOutputTypeDef(TypedDict):
    analysisRule: IntermediateTableAnalysisRuleTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class CreateConfiguredTableAnalysisRuleInputTypeDef(TypedDict):
    configuredTableIdentifier: str
    analysisRuleType: ConfiguredTableAnalysisRuleTypeType
    analysisRulePolicy: ConfiguredTableAnalysisRulePolicyUnionTypeDef


class UpdateConfiguredTableAnalysisRuleInputTypeDef(TypedDict):
    configuredTableIdentifier: str
    analysisRuleType: ConfiguredTableAnalysisRuleTypeType
    analysisRulePolicy: ConfiguredTableAnalysisRulePolicyUnionTypeDef


class CreateIntermediateTableAnalysisRuleInputTypeDef(TypedDict):
    membershipIdentifier: str
    intermediateTableIdentifier: str
    analysisRuleType: Literal["CUSTOM"]
    analysisRulePolicy: IntermediateTableAnalysisRulePolicyUnionTypeDef


class UpdateIntermediateTableAnalysisRuleInputTypeDef(TypedDict):
    membershipIdentifier: str
    intermediateTableIdentifier: str
    analysisRuleType: Literal["CUSTOM"]
    analysisRulePolicy: IntermediateTableAnalysisRulePolicyUnionTypeDef


CollaborationChangeRequestSummaryTypeDef = TypedDict(
    "CollaborationChangeRequestSummaryTypeDef",
    {
        "id": str,
        "collaborationId": str,
        "createTime": datetime,
        "updateTime": datetime,
        "status": ChangeRequestStatusType,
        "isAutoApproved": bool,
        "changes": list[ChangeTypeDef],
        "approvals": NotRequired[dict[str, ApprovalStatusDetailsTypeDef]],
    },
)
CollaborationChangeRequestTypeDef = TypedDict(
    "CollaborationChangeRequestTypeDef",
    {
        "id": str,
        "collaborationId": str,
        "createTime": datetime,
        "updateTime": datetime,
        "status": ChangeRequestStatusType,
        "isAutoApproved": bool,
        "changes": list[ChangeTypeDef],
        "approvals": NotRequired[dict[str, ApprovalStatusDetailsTypeDef]],
    },
)
ChangeSpecificationUnionTypeDef = Union[
    ChangeSpecificationTypeDef, ChangeSpecificationOutputTypeDef
]


class GetProtectedQueryOutputTypeDef(TypedDict):
    protectedQuery: ProtectedQueryTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class StartProtectedQueryOutputTypeDef(TypedDict):
    protectedQuery: ProtectedQueryTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateProtectedQueryOutputTypeDef(TypedDict):
    protectedQuery: ProtectedQueryTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


StartProtectedQueryInputTypeDef = TypedDict(
    "StartProtectedQueryInputTypeDef",
    {
        "type": Literal["SQL"],
        "membershipIdentifier": str,
        "sqlParameters": ProtectedQuerySQLParametersUnionTypeDef,
        "resultConfiguration": NotRequired[ProtectedQueryResultConfigurationUnionTypeDef],
        "computeConfiguration": NotRequired[ComputeConfigurationUnionTypeDef],
        "queryComputePayerAccountId": NotRequired[str],
    },
)


class BatchGetSchemaAnalysisRuleOutputTypeDef(TypedDict):
    analysisRules: list[AnalysisRuleTypeDef]
    errors: list[BatchGetSchemaAnalysisRuleErrorTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class GetSchemaAnalysisRuleOutputTypeDef(TypedDict):
    analysisRule: AnalysisRuleTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class IntermediateTableComputeConfigurationTypeDef(TypedDict):
    queryComputeConfiguration: NotRequired[WorkerComputeConfigurationUnionTypeDef]
    jobComputeConfiguration: NotRequired[ProtectedJobComputeConfigurationUnionTypeDef]


StartProtectedJobInputTypeDef = TypedDict(
    "StartProtectedJobInputTypeDef",
    {
        "type": Literal["PYSPARK"],
        "membershipIdentifier": str,
        "jobParameters": ProtectedJobParametersUnionTypeDef,
        "resultConfiguration": NotRequired[ProtectedJobResultConfigurationInputTypeDef],
        "computeConfiguration": NotRequired[ProtectedJobComputeConfigurationUnionTypeDef],
        "jobComputePayerAccountId": NotRequired[str],
    },
)


class ListCollaborationChangeRequestsOutputTypeDef(TypedDict):
    collaborationChangeRequestSummaries: list[CollaborationChangeRequestSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class CreateCollaborationChangeRequestOutputTypeDef(TypedDict):
    collaborationChangeRequest: CollaborationChangeRequestTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class GetCollaborationChangeRequestOutputTypeDef(TypedDict):
    collaborationChangeRequest: CollaborationChangeRequestTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateCollaborationChangeRequestOutputTypeDef(TypedDict):
    collaborationChangeRequest: CollaborationChangeRequestTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class ChangeInputTypeDef(TypedDict):
    specificationType: ChangeSpecificationTypeType
    specification: ChangeSpecificationUnionTypeDef


class PopulateIntermediateTableInputTypeDef(TypedDict):
    intermediateTableIdentifier: str
    membershipIdentifier: str
    parameters: NotRequired[Mapping[str, str]]
    computeConfiguration: NotRequired[IntermediateTableComputeConfigurationTypeDef]
    analysisPayerAccountId: NotRequired[str]


class CreateCollaborationChangeRequestInputTypeDef(TypedDict):
    collaborationIdentifier: str
    changes: Sequence[ChangeInputTypeDef]
