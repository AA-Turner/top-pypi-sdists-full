"""
Type annotations for connect service type definitions.

[Documentation](https://youtype.github.io/types_boto3_docs/types_boto3_connect/type_defs/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from types_boto3_connect.type_defs import AIAgentTypeDef

    data: AIAgentTypeDef = ...
    ```
"""

from __future__ import annotations

import sys
from collections.abc import Mapping, Sequence
from datetime import datetime
from typing import Any, Union

from .literals import (
    ActionTypeType,
    AfterContactWorkHandlingType,
    AfterContactWorkModeType,
    AgentAvailabilityTimerType,
    AgentStatusStateType,
    AgentStatusTypeType,
    AiUseCaseType,
    AllowedUserActionType,
    AnalyticsBooleanConditionComparisonType,
    AnalyticsDashboardStatusType,
    AnalyticsDashboardTypeType,
    AnalyticsMetricConditionComparisonType,
    AnalyticsModeType,
    AnalyticsNumberConditionComparisonType,
    AnalyticsStringConditionComparisonType,
    AnalyticsWidgetSortDirectionType,
    AnalyticsWidgetStatusType,
    AnalyticsWidgetTypeType,
    AnalyticsWidgetUnitType,
    AnsweringMachineDetectionStatusType,
    ApplicationTypeType,
    ArtifactStatusType,
    AttachmentScopeType,
    AutoEvaluationParticipantSelectionModeType,
    AutoEvaluationParticipantTypeType,
    AutoEvaluationStatusType,
    AvailableFilterTypeType,
    BehaviorType,
    BehaviorTypeType,
    BooleanComparisonTypeType,
    ChannelType,
    ChannelWorkloadBehaviorTypeType,
    ChatEventTypeType,
    ConfigurableNotificationPriorityType,
    ConnectionTypeType,
    ContactFieldType,
    ContactFlowModuleStateType,
    ContactFlowModuleStatusType,
    ContactFlowStateType,
    ContactFlowStatusType,
    ContactFlowTypeType,
    ContactInitiationMethodType,
    ContactInteractionTypeType,
    ContactMediaProcessingFailureModeType,
    ContactMetricNameType,
    ContactParticipantRoleType,
    ContactRecordingTypeType,
    ContactStateType,
    ContentDispositionType,
    CurrentMetricNameType,
    DataTableAttributeValueTypeType,
    DataTableLockLevelType,
    DateComparisonTypeType,
    DateTimeComparisonTypeType,
    DecimalComparisonTypeType,
    DeviceTypeType,
    DirectoryTypeType,
    EmailHeaderTypeType,
    EndpointTypeType,
    EntityTypeType,
    EvaluationEnablementStatusType,
    EvaluationFormAiMetricsFieldType,
    EvaluationFormAIVersionStatusType,
    EvaluationFormAutomatedParticipantRoleType,
    EvaluationFormContactFieldType,
    EvaluationFormItemEnablementActionType,
    EvaluationFormItemEnablementOperatorType,
    EvaluationFormItemEnablementSourceTypeType,
    EvaluationFormItemEnablementSourceValueTypeType,
    EvaluationFormItemSourceValuesComparatorType,
    EvaluationFormLanguageCodeType,
    EvaluationFormMultiSelectQuestionDisplayModeType,
    EvaluationFormQuestionAutomationAnswerSourceTypeType,
    EvaluationFormQuestionTypeType,
    EvaluationFormScoringModeType,
    EvaluationFormScoringStatusType,
    EvaluationFormSingleSelectQuestionDisplayModeType,
    EvaluationFormValidationFindingSeverityType,
    EvaluationFormValidationStatusType,
    EvaluationFormVersionStatusType,
    EvaluationItemResolutionStatusType,
    EvaluationQuestionAnswerAnalysisTypeType,
    EvaluationStatusType,
    EvaluationSuggestedAnswerStatusType,
    EvaluationTranscriptTypeType,
    EvaluationTypeType,
    EventPositionType,
    EventSourceNameType,
    ExecutionRecordStatusType,
    FailureReasonCodeType,
    FileStatusTypeType,
    FileUseCaseTypeType,
    FlowAssociationResourceTypeType,
    GroupingType,
    HierarchyGroupMatchTypeType,
    HistoricalMetricNameType,
    HoursOfOperationDaysType,
    InitiateAsType,
    InstanceAttributeTypeType,
    InstanceReplicationStatusType,
    InstanceStatusType,
    InstanceStorageResourceTypeType,
    IntegrationTypeType,
    IntervalPeriodType,
    LexVersionType,
    ListFlowAssociationResourceTypeType,
    LocaleCodeType,
    MaskModeType,
    MediaStreamTypeType,
    MediaTypeType,
    MeetingFeatureStatusType,
    MetricCreationMethodType,
    MetricFilterBooleanConditionComparisonType,
    MetricFilterNumberConditionComparisonType,
    MetricFilterStringConditionComparisonType,
    MetricResultTypeType,
    MetricStatusType,
    MetricThresholdComparisonType,
    MetricTypeType,
    MetricUnitType,
    MonitorCapabilityType,
    MultiSelectQuestionRuleCategoryAutomationConditionType,
    NotFoundBehaviorTypeType,
    NotificationPriorityType,
    NotificationSourceType,
    NotificationStatusType,
    NotificationTypeType,
    NumberComparisonTypeType,
    NumericQuestionPropertyAutomationLabelType,
    OperationalStatusType,
    OutboundMessageSourceTypeType,
    OverrideDaysType,
    OverrideTypeType,
    ParticipantRoleType,
    ParticipantStateType,
    ParticipantTimerTypeType,
    ParticipantTypeType,
    PerformanceCategoryNameType,
    PersonaCommunicationStyleType,
    PersonaCooperativenessType,
    PersonaEmotionalStateType,
    PersonaVoiceEngineType,
    PhoneNumberCountryCodeType,
    PhoneNumberTypeType,
    PhoneNumberWorkflowStatusType,
    PhoneTypeType,
    PolicyType,
    PreEvaluationFilterResourceTypeType,
    QuestionRuleCategoryAutomationConditionType,
    QueueStatusType,
    QueueTypeType,
    QuickConnectTypeType,
    RealTimeContactAnalysisExtractedInformationFailureCodeType,
    RealTimeContactAnalysisOutputTypeType,
    RealTimeContactAnalysisPostContactSummaryFailureCodeType,
    RealTimeContactAnalysisPostContactSummaryStatusType,
    RealTimeContactAnalysisSegmentTypeType,
    RealTimeContactAnalysisSentimentLabelType,
    RealTimeContactAnalysisStatusType,
    RealTimeContactAnalysisSupportedChannelType,
    RecordingStatusType,
    RecordTypeType,
    RecurrenceFrequencyType,
    ReferenceStatusType,
    ReferenceTypeType,
    RehydrationTypeType,
    RelationshipCardinalityType,
    ResponseModeType,
    RoutingCriteriaStepStatusType,
    RulePublishStatusType,
    SearchContactsMatchTypeType,
    SearchContactsTimeRangeTypeType,
    SecurityProfileTypeType,
    SingleSelectQuestionRuleCategoryAutomationConditionType,
    SortableFieldNameType,
    SortOrderType,
    SourceTypeType,
    StatisticType,
    StatusType,
    StorageTypeType,
    StringComparisonTypeType,
    SummaryModeType,
    TaskTemplateFieldTypeType,
    TaskTemplateStatusType,
    TestCaseEntryPointTypeType,
    TestCaseExecutionStatusType,
    TestCaseStatusType,
    TimerEligibleParticipantRolesType,
    TrafficDistributionGroupStatusType,
    TrafficTypeType,
    TrendIndicatorType,
    UnitType,
    UseCaseTypeType,
    ViewStatusType,
    ViewTypeType,
    VisibilityType,
    VocabularyLanguageCodeType,
    VocabularyStateType,
    VoiceEnhancementModeType,
    VoiceRecordingTrackType,
    WorkspaceFontFamilyType,
)

if sys.version_info >= (3, 12):
    from typing import Literal, NotRequired, TypedDict
else:
    from typing_extensions import Literal, NotRequired, TypedDict


__all__ = (
    "AIAgentTypeDef",
    "ActionSummaryTypeDef",
    "ActivateEvaluationFormRequestTypeDef",
    "ActivateEvaluationFormResponseTypeDef",
    "AdditionalEmailRecipientsTypeDef",
    "AfterContactWorkConfigPerChannelTypeDef",
    "AfterContactWorkConfigTypeDef",
    "AgentConfigOutputTypeDef",
    "AgentConfigTypeDef",
    "AgentConfigUnionTypeDef",
    "AgentContactHandlingConfigTypeDef",
    "AgentContactReferenceTypeDef",
    "AgentFirstOutputTypeDef",
    "AgentFirstTypeDef",
    "AgentFirstUnionTypeDef",
    "AgentHierarchyGroupTypeDef",
    "AgentHierarchyGroupsTypeDef",
    "AgentInfoTypeDef",
    "AgentQualityMetricsTypeDef",
    "AgentStatusIdentifierTypeDef",
    "AgentStatusReferenceTypeDef",
    "AgentStatusSearchCriteriaPaginatorTypeDef",
    "AgentStatusSearchCriteriaTypeDef",
    "AgentStatusSearchFilterTypeDef",
    "AgentStatusSummaryTypeDef",
    "AgentStatusTypeDef",
    "AgentsCriteriaOutputTypeDef",
    "AgentsCriteriaTypeDef",
    "AgentsCriteriaUnionTypeDef",
    "AggregateReductionOutputTypeDef",
    "AggregateReductionTypeDef",
    "AggregateReductionUnionTypeDef",
    "AiAgentInfoTypeDef",
    "AiAgentInputTypeDef",
    "AiAgentSearchCriteriaTypeDef",
    "AiAgentsCriteriaTypeDef",
    "AliasConfigurationTypeDef",
    "AllowedCapabilitiesTypeDef",
    "AllowedExtensionTypeDef",
    "AnalyticsBooleanFilterConditionTypeDef",
    "AnalyticsConfigurationTypeDef",
    "AnalyticsDashboardDefinitionPaginatorTypeDef",
    "AnalyticsDashboardDefinitionTypeDef",
    "AnalyticsDashboardMetricConfigurationOutputTypeDef",
    "AnalyticsDashboardMetricConfigurationPaginatorTypeDef",
    "AnalyticsDashboardMetricConfigurationTypeDef",
    "AnalyticsDashboardMetricConfigurationUnionTypeDef",
    "AnalyticsDashboardSearchCriteriaPaginatorTypeDef",
    "AnalyticsDashboardSearchCriteriaTypeDef",
    "AnalyticsDashboardSearchFilterTypeDef",
    "AnalyticsDashboardSummaryTypeDef",
    "AnalyticsDashboardWidgetOutputTypeDef",
    "AnalyticsDashboardWidgetPaginatorTypeDef",
    "AnalyticsDashboardWidgetTypeDef",
    "AnalyticsDashboardWidgetUnionTypeDef",
    "AnalyticsDataAssociationResultTypeDef",
    "AnalyticsDataSegmentOutputTypeDef",
    "AnalyticsDataSegmentPaginatorTypeDef",
    "AnalyticsDataSegmentTypeDef",
    "AnalyticsDataSegmentUnionTypeDef",
    "AnalyticsDataSetsResultTypeDef",
    "AnalyticsFilterOptionTypeDef",
    "AnalyticsFilterSearchCriteriaOutputTypeDef",
    "AnalyticsFilterSearchCriteriaPaginatorTypeDef",
    "AnalyticsFilterSearchCriteriaTypeDef",
    "AnalyticsFilterSearchCriteriaUnionTypeDef",
    "AnalyticsMetricConfigurationOverridesOutputTypeDef",
    "AnalyticsMetricConfigurationOverridesPaginatorTypeDef",
    "AnalyticsMetricConfigurationOverridesTypeDef",
    "AnalyticsMetricConfigurationOverridesUnionTypeDef",
    "AnalyticsMetricDefinitionOutputTypeDef",
    "AnalyticsMetricDefinitionTypeDef",
    "AnalyticsMetricDefinitionUnionTypeDef",
    "AnalyticsMetricExpressionComponentOutputTypeDef",
    "AnalyticsMetricExpressionComponentTypeDef",
    "AnalyticsMetricExpressionComponentUnionTypeDef",
    "AnalyticsMetricFilterConditionOutputTypeDef",
    "AnalyticsMetricFilterConditionTypeDef",
    "AnalyticsMetricFilterConditionUnionTypeDef",
    "AnalyticsNumberFilterConditionOutputTypeDef",
    "AnalyticsNumberFilterConditionTypeDef",
    "AnalyticsNumberFilterConditionUnionTypeDef",
    "AnalyticsStringFilterConditionOutputTypeDef",
    "AnalyticsStringFilterConditionTypeDef",
    "AnalyticsStringFilterConditionUnionTypeDef",
    "AnalyticsTagFilterConditionOutputTypeDef",
    "AnalyticsTagFilterConditionTypeDef",
    "AnalyticsTagFilterConditionUnionTypeDef",
    "AnalyticsTagFilterValueTypeDef",
    "AnalyticsTimeRangeSegmentTypeDef",
    "AnalyticsWidgetDefinitionPaginatorTypeDef",
    "AnalyticsWidgetDefinitionTypeDef",
    "AnalyticsWidgetGroupingTypeDef",
    "AnalyticsWidgetMetricConfigurationOutputTypeDef",
    "AnalyticsWidgetMetricConfigurationPaginatorTypeDef",
    "AnalyticsWidgetMetricConfigurationTypeDef",
    "AnalyticsWidgetMetricConfigurationUnionTypeDef",
    "AnalyticsWidgetMetricOutputTypeDef",
    "AnalyticsWidgetMetricOverridesTypeDef",
    "AnalyticsWidgetMetricTypeDef",
    "AnalyticsWidgetMetricUnionTypeDef",
    "AnalyticsWidgetSearchCriteriaPaginatorTypeDef",
    "AnalyticsWidgetSearchCriteriaTypeDef",
    "AnalyticsWidgetSearchFilterTypeDef",
    "AnalyticsWidgetSortOrderTypeDef",
    "AnalyticsWidgetSummaryTypeDef",
    "AnswerMachineDetectionConfigTypeDef",
    "ApplicationOutputTypeDef",
    "ApplicationTypeDef",
    "ApplicationUnionTypeDef",
    "ApproximateDriftedResourceCountTypeDef",
    "AssignSlaActionDefinitionOutputTypeDef",
    "AssignSlaActionDefinitionTypeDef",
    "AssignSlaActionDefinitionUnionTypeDef",
    "AssociateAnalyticsDataSetRequestTypeDef",
    "AssociateAnalyticsDataSetResponseTypeDef",
    "AssociateApprovedOriginRequestTypeDef",
    "AssociateBotRequestTypeDef",
    "AssociateContactWithUserRequestTypeDef",
    "AssociateDefaultVocabularyRequestTypeDef",
    "AssociateEmailAddressAliasRequestTypeDef",
    "AssociateFlowRequestTypeDef",
    "AssociateHoursOfOperationsRequestTypeDef",
    "AssociateInstanceStorageConfigRequestTypeDef",
    "AssociateInstanceStorageConfigResponseTypeDef",
    "AssociateLambdaFunctionRequestTypeDef",
    "AssociateLexBotRequestTypeDef",
    "AssociatePhoneNumberContactFlowRequestTypeDef",
    "AssociateQueueEmailAddressesRequestTypeDef",
    "AssociateQueueQuickConnectsRequestTypeDef",
    "AssociateRoutingProfileQueuesRequestTypeDef",
    "AssociateSecurityKeyRequestTypeDef",
    "AssociateSecurityKeyResponseTypeDef",
    "AssociateSecurityProfilesRequestTypeDef",
    "AssociateTrafficDistributionGroupUserRequestTypeDef",
    "AssociateUserProficienciesRequestTypeDef",
    "AssociateWorkspaceRequestTypeDef",
    "AssociateWorkspaceResponseTypeDef",
    "AssociatedContactSummaryTypeDef",
    "AttachedFileErrorTypeDef",
    "AttachedFileTypeDef",
    "AttachedFilesConfigurationSummaryTypeDef",
    "AttachedFilesConfigurationTypeDef",
    "AttachmentReferenceTypeDef",
    "AttendeeTypeDef",
    "AttributeAndConditionTypeDef",
    "AttributeConditionOutputTypeDef",
    "AttributeConditionTypeDef",
    "AttributeConditionUnionTypeDef",
    "AttributeTypeDef",
    "AudioFeaturesTypeDef",
    "AudioQualityMetricsInfoTypeDef",
    "AuthScopeTypeDef",
    "AuthenticationProfileSummaryTypeDef",
    "AuthenticationProfileTypeDef",
    "AutoAcceptConfigTypeDef",
    "AutoEvaluationConfigurationTypeDef",
    "AutoEvaluationDetailsTypeDef",
    "AutoEvaluationParticipantSelectionOutputTypeDef",
    "AutoEvaluationParticipantSelectionTypeDef",
    "AutoEvaluationParticipantSelectionUnionTypeDef",
    "AutomaticFailConfigurationTypeDef",
    "AvailableFilterTypeDef",
    "AvailableNumberSummaryTypeDef",
    "BatchAssociateAnalyticsDataSetRequestTypeDef",
    "BatchAssociateAnalyticsDataSetResponseTypeDef",
    "BatchCreateDataTableValueFailureResultTypeDef",
    "BatchCreateDataTableValueRequestTypeDef",
    "BatchCreateDataTableValueResponseTypeDef",
    "BatchCreateDataTableValueSuccessResultTypeDef",
    "BatchDeleteDataTableValueFailureResultTypeDef",
    "BatchDeleteDataTableValueRequestTypeDef",
    "BatchDeleteDataTableValueResponseTypeDef",
    "BatchDeleteDataTableValueSuccessResultTypeDef",
    "BatchDescribeDataTableValueFailureResultTypeDef",
    "BatchDescribeDataTableValueRequestTypeDef",
    "BatchDescribeDataTableValueResponseTypeDef",
    "BatchDescribeDataTableValueSuccessResultTypeDef",
    "BatchDisassociateAnalyticsDataSetRequestTypeDef",
    "BatchDisassociateAnalyticsDataSetResponseTypeDef",
    "BatchGetAttachedFileMetadataRequestTypeDef",
    "BatchGetAttachedFileMetadataResponseTypeDef",
    "BatchGetFlowAssociationRequestTypeDef",
    "BatchGetFlowAssociationResponseTypeDef",
    "BatchPutContactRequestTypeDef",
    "BatchPutContactResponseTypeDef",
    "BatchUpdateDataTableValueFailureResultTypeDef",
    "BatchUpdateDataTableValueRequestTypeDef",
    "BatchUpdateDataTableValueResponseTypeDef",
    "BatchUpdateDataTableValueSuccessResultTypeDef",
    "BooleanConditionTypeDef",
    "CalculationComponentOutputTypeDef",
    "CalculationComponentTypeDef",
    "CampaignTypeDef",
    "CaseEntryTypeDef",
    "CaseSlaConfigurationOutputTypeDef",
    "CaseSlaConfigurationTypeDef",
    "CaseSlaConfigurationUnionTypeDef",
    "CategoriesAttributeAndConditionTypeDef",
    "CategoriesAttributeFilterTypeDef",
    "ChannelsConfigOutputTypeDef",
    "ChannelsConfigTypeDef",
    "ChannelsConfigUnionTypeDef",
    "ChannelsDistributionTypeDef",
    "ChatContactMetricsTypeDef",
    "ChatEntryPointParametersTypeDef",
    "ChatEventTypeDef",
    "ChatMessageTypeDef",
    "ChatMetricsTypeDef",
    "ChatParticipantRoleConfigTypeDef",
    "ChatStreamingConfigurationTypeDef",
    "ClaimPhoneNumberRequestTypeDef",
    "ClaimPhoneNumberResponseTypeDef",
    "ClaimedPhoneNumberSummaryTypeDef",
    "CommonAttributeAndConditionTypeDef",
    "CompleteAttachedFileUploadRequestTypeDef",
    "ConditionTypeDef",
    "ConnectionCredentialsTypeDef",
    "ConnectionDataTypeDef",
    "ContactAnalysisReferenceStateTypeDef",
    "ContactAnalysisReferenceTypeDef",
    "ContactAnalysisTypeDef",
    "ContactConfigurationTypeDef",
    "ContactDataRequestTypeDef",
    "ContactDetailsTypeDef",
    "ContactEvaluationAttributeAndConditionTypeDef",
    "ContactEvaluationAttributeConditionTypeDef",
    "ContactEvaluationAttributeFilterTypeDef",
    "ContactEvaluationAttributeValueTypeDef",
    "ContactEvaluationTypeDef",
    "ContactFilterTypeDef",
    "ContactFlowAliasInfoTypeDef",
    "ContactFlowAliasSummaryTypeDef",
    "ContactFlowAttributeAndConditionTypeDef",
    "ContactFlowAttributeFilterTypeDef",
    "ContactFlowModuleAliasInfoTypeDef",
    "ContactFlowModuleAliasSummaryTypeDef",
    "ContactFlowModuleSearchCriteriaPaginatorTypeDef",
    "ContactFlowModuleSearchCriteriaTypeDef",
    "ContactFlowModuleSearchFilterTypeDef",
    "ContactFlowModuleSummaryTypeDef",
    "ContactFlowModuleTypeDef",
    "ContactFlowModuleVersionSummaryTypeDef",
    "ContactFlowSearchCriteriaPaginatorTypeDef",
    "ContactFlowSearchCriteriaTypeDef",
    "ContactFlowSearchFilterTypeDef",
    "ContactFlowSummaryTypeDef",
    "ContactFlowTypeConditionTypeDef",
    "ContactFlowTypeDef",
    "ContactFlowVersionSummaryTypeDef",
    "ContactLensChannelConfigurationTypeDef",
    "ContactLensRedactionConfigurationTypeDef",
    "ContactLensSentimentConfigurationTypeDef",
    "ContactLensSummaryConfigurationTypeDef",
    "ContactLensTypeDef",
    "ContactMetricInfoTypeDef",
    "ContactMetricResultTypeDef",
    "ContactMetricValueTypeDef",
    "ContactSearchSummaryAgentInfoTypeDef",
    "ContactSearchSummaryAiAgentInfoTypeDef",
    "ContactSearchSummaryPaginatorTypeDef",
    "ContactSearchSummaryQueueInfoTypeDef",
    "ContactSearchSummarySegmentAttributeValuePaginatorTypeDef",
    "ContactSearchSummarySegmentAttributeValueTypeDef",
    "ContactSearchSummaryTypeDef",
    "ContactTypeDef",
    "ContentAttributesTypeDef",
    "ControlPlaneAttributeFilterTypeDef",
    "ControlPlaneTagFilterTypeDef",
    "ControlPlaneUserAttributeFilterTypeDef",
    "ConversationalAnalyticsConfigurationTypeDef",
    "ConversationalAnalyticsTypeDef",
    "CreateAgentStatusRequestTypeDef",
    "CreateAgentStatusResponseTypeDef",
    "CreateAnalyticsDashboardRequestTypeDef",
    "CreateAnalyticsDashboardResponseTypeDef",
    "CreateAnalyticsWidgetRequestTypeDef",
    "CreateAnalyticsWidgetResponseTypeDef",
    "CreateAttachedFileRequestTypeDef",
    "CreateAttachedFileResponseTypeDef",
    "CreateAuthCodeRequestTypeDef",
    "CreateAuthCodeResponseTypeDef",
    "CreateCaseActionDefinitionOutputTypeDef",
    "CreateCaseActionDefinitionTypeDef",
    "CreateCaseActionDefinitionUnionTypeDef",
    "CreateContactFlowAliasRequestTypeDef",
    "CreateContactFlowAliasResponseTypeDef",
    "CreateContactFlowModuleAliasRequestTypeDef",
    "CreateContactFlowModuleAliasResponseTypeDef",
    "CreateContactFlowModuleRequestTypeDef",
    "CreateContactFlowModuleResponseTypeDef",
    "CreateContactFlowModuleVersionRequestTypeDef",
    "CreateContactFlowModuleVersionResponseTypeDef",
    "CreateContactFlowRequestTypeDef",
    "CreateContactFlowResponseTypeDef",
    "CreateContactFlowVersionRequestTypeDef",
    "CreateContactFlowVersionResponseTypeDef",
    "CreateContactRequestTypeDef",
    "CreateContactResponseTypeDef",
    "CreateDataTableAttributeRequestTypeDef",
    "CreateDataTableAttributeResponseTypeDef",
    "CreateDataTableRequestTypeDef",
    "CreateDataTableResponseTypeDef",
    "CreateEmailAddressRequestTypeDef",
    "CreateEmailAddressResponseTypeDef",
    "CreateEvaluationFormRequestTypeDef",
    "CreateEvaluationFormResponseTypeDef",
    "CreateExtractionDefinitionRequestTypeDef",
    "CreateExtractionDefinitionResponseTypeDef",
    "CreateHoursOfOperationOverrideRequestTypeDef",
    "CreateHoursOfOperationOverrideResponseTypeDef",
    "CreateHoursOfOperationRequestTypeDef",
    "CreateHoursOfOperationResponseTypeDef",
    "CreateInstanceRequestTypeDef",
    "CreateInstanceResponseTypeDef",
    "CreateIntegrationAssociationRequestTypeDef",
    "CreateIntegrationAssociationResponseTypeDef",
    "CreateMetricRequestTypeDef",
    "CreateMetricResponseTypeDef",
    "CreateNotificationRequestTypeDef",
    "CreateNotificationResponseTypeDef",
    "CreateParticipantRequestTypeDef",
    "CreateParticipantResponseTypeDef",
    "CreatePersistentContactAssociationRequestTypeDef",
    "CreatePersistentContactAssociationResponseTypeDef",
    "CreatePredefinedAttributeRequestTypeDef",
    "CreatePromptRequestTypeDef",
    "CreatePromptResponseTypeDef",
    "CreatePushNotificationRegistrationRequestTypeDef",
    "CreatePushNotificationRegistrationResponseTypeDef",
    "CreateQueueRequestTypeDef",
    "CreateQueueResponseTypeDef",
    "CreateQuickConnectRequestTypeDef",
    "CreateQuickConnectResponseTypeDef",
    "CreateRoutingProfileRequestTypeDef",
    "CreateRoutingProfileResponseTypeDef",
    "CreateRuleRequestTypeDef",
    "CreateRuleResponseTypeDef",
    "CreateSecurityProfileRequestTypeDef",
    "CreateSecurityProfileResponseTypeDef",
    "CreateTaskTemplateRequestTypeDef",
    "CreateTaskTemplateResponseTypeDef",
    "CreateTestCaseRequestTypeDef",
    "CreateTestCaseResponseTypeDef",
    "CreateTrafficDistributionGroupRequestTypeDef",
    "CreateTrafficDistributionGroupResponseTypeDef",
    "CreateUseCaseRequestTypeDef",
    "CreateUseCaseResponseTypeDef",
    "CreateUserHierarchyGroupRequestTypeDef",
    "CreateUserHierarchyGroupResponseTypeDef",
    "CreateUserRequestTypeDef",
    "CreateUserResponseTypeDef",
    "CreateViewRequestTypeDef",
    "CreateViewResponseTypeDef",
    "CreateViewVersionRequestTypeDef",
    "CreateViewVersionResponseTypeDef",
    "CreateVocabularyRequestTypeDef",
    "CreateVocabularyResponseTypeDef",
    "CreateWorkspacePageRequestTypeDef",
    "CreateWorkspaceRequestTypeDef",
    "CreateWorkspaceResponseTypeDef",
    "CreatedByInfoTypeDef",
    "CredentialsTypeDef",
    "CrossChannelBehaviorTypeDef",
    "CrossChannelWorkloadBehaviorTypeDef",
    "CurrentMetricDataTypeDef",
    "CurrentMetricResultTypeDef",
    "CurrentMetricSortCriteriaTypeDef",
    "CurrentMetricTypeDef",
    "CustomerQualityMetricsTypeDef",
    "CustomerTypeDef",
    "CustomerVoiceActivityTypeDef",
    "DataTableAccessControlConfigurationOutputTypeDef",
    "DataTableAccessControlConfigurationTypeDef",
    "DataTableAttributeTypeDef",
    "DataTableDeleteValueIdentifierTypeDef",
    "DataTableEvaluatedValueTypeDef",
    "DataTableLockVersionTypeDef",
    "DataTableSearchCriteriaPaginatorTypeDef",
    "DataTableSearchCriteriaTypeDef",
    "DataTableSearchFilterTypeDef",
    "DataTableSummaryTypeDef",
    "DataTableTypeDef",
    "DataTableValueEvaluationSetTypeDef",
    "DataTableValueIdentifierTypeDef",
    "DataTableValueSummaryTypeDef",
    "DataTableValueTypeDef",
    "DateConditionTypeDef",
    "DateReferenceTypeDef",
    "DateTimeConditionTypeDef",
    "DeactivateEvaluationFormRequestTypeDef",
    "DeactivateEvaluationFormResponseTypeDef",
    "DecimalConditionTypeDef",
    "DefaultVocabularyTypeDef",
    "DeleteAllEntitySessionsRequestTypeDef",
    "DeleteAnalyticsDashboardRequestTypeDef",
    "DeleteAnalyticsWidgetRequestTypeDef",
    "DeleteAttachedFileRequestTypeDef",
    "DeleteContactDataRequestTypeDef",
    "DeleteContactEvaluationRequestTypeDef",
    "DeleteContactFlowAliasRequestTypeDef",
    "DeleteContactFlowModuleAliasRequestTypeDef",
    "DeleteContactFlowModuleRequestTypeDef",
    "DeleteContactFlowModuleVersionRequestTypeDef",
    "DeleteContactFlowRequestTypeDef",
    "DeleteContactFlowVersionRequestTypeDef",
    "DeleteDataTableAttributeRequestTypeDef",
    "DeleteDataTableAttributeResponseTypeDef",
    "DeleteDataTableRequestTypeDef",
    "DeleteEmailAddressRequestTypeDef",
    "DeleteEvaluationFormRequestTypeDef",
    "DeleteExtractionDefinitionRequestTypeDef",
    "DeleteHoursOfOperationOverrideRequestTypeDef",
    "DeleteHoursOfOperationRequestTypeDef",
    "DeleteInstanceRequestTypeDef",
    "DeleteIntegrationAssociationRequestTypeDef",
    "DeleteMetricRequestTypeDef",
    "DeleteNotificationRequestTypeDef",
    "DeletePredefinedAttributeRequestTypeDef",
    "DeletePromptRequestTypeDef",
    "DeletePushNotificationRegistrationRequestTypeDef",
    "DeleteQueueRequestTypeDef",
    "DeleteQuickConnectRequestTypeDef",
    "DeleteRoutingProfileRequestTypeDef",
    "DeleteRuleRequestTypeDef",
    "DeleteSecurityProfileRequestTypeDef",
    "DeleteSessionRequestTypeDef",
    "DeleteTaskTemplateRequestTypeDef",
    "DeleteTestCaseRequestTypeDef",
    "DeleteTrafficDistributionGroupRequestTypeDef",
    "DeleteUseCaseRequestTypeDef",
    "DeleteUserHierarchyGroupRequestTypeDef",
    "DeleteUserRequestTypeDef",
    "DeleteViewRequestTypeDef",
    "DeleteViewVersionRequestTypeDef",
    "DeleteVocabularyRequestTypeDef",
    "DeleteVocabularyResponseTypeDef",
    "DeleteWorkspaceMediaRequestTypeDef",
    "DeleteWorkspacePageRequestTypeDef",
    "DeleteWorkspaceRequestTypeDef",
    "DescribeAgentStatusRequestTypeDef",
    "DescribeAgentStatusResponseTypeDef",
    "DescribeAnalyticsDashboardRequestTypeDef",
    "DescribeAnalyticsDashboardResponseTypeDef",
    "DescribeAnalyticsWidgetRequestTypeDef",
    "DescribeAnalyticsWidgetResponseTypeDef",
    "DescribeAttachedFilesConfigurationRequestTypeDef",
    "DescribeAttachedFilesConfigurationResponseTypeDef",
    "DescribeAuthenticationProfileRequestTypeDef",
    "DescribeAuthenticationProfileResponseTypeDef",
    "DescribeContactEvaluationRequestTypeDef",
    "DescribeContactEvaluationResponseTypeDef",
    "DescribeContactFlowAliasRequestTypeDef",
    "DescribeContactFlowAliasResponseTypeDef",
    "DescribeContactFlowModuleAliasRequestTypeDef",
    "DescribeContactFlowModuleAliasResponseTypeDef",
    "DescribeContactFlowModuleRequestTypeDef",
    "DescribeContactFlowModuleResponseTypeDef",
    "DescribeContactFlowRequestTypeDef",
    "DescribeContactFlowResponseTypeDef",
    "DescribeContactRequestTypeDef",
    "DescribeContactResponseTypeDef",
    "DescribeDataTableAttributeRequestTypeDef",
    "DescribeDataTableAttributeResponseTypeDef",
    "DescribeDataTableRequestTypeDef",
    "DescribeDataTableResponseTypeDef",
    "DescribeEmailAddressRequestTypeDef",
    "DescribeEmailAddressResponseTypeDef",
    "DescribeEvaluationFormRequestTypeDef",
    "DescribeEvaluationFormResponseTypeDef",
    "DescribeExtractionDefinitionRequestTypeDef",
    "DescribeExtractionDefinitionResponseTypeDef",
    "DescribeHoursOfOperationOverrideRequestTypeDef",
    "DescribeHoursOfOperationOverrideResponseTypeDef",
    "DescribeHoursOfOperationRequestTypeDef",
    "DescribeHoursOfOperationResponseTypeDef",
    "DescribeInstanceAttributeRequestTypeDef",
    "DescribeInstanceAttributeResponseTypeDef",
    "DescribeInstanceRequestTypeDef",
    "DescribeInstanceResponseTypeDef",
    "DescribeInstanceStorageConfigRequestTypeDef",
    "DescribeInstanceStorageConfigResponseTypeDef",
    "DescribeMetricRequestTypeDef",
    "DescribeMetricResponseTypeDef",
    "DescribeNotificationRequestTypeDef",
    "DescribeNotificationResponseTypeDef",
    "DescribePhoneNumberRequestTypeDef",
    "DescribePhoneNumberResponseTypeDef",
    "DescribePredefinedAttributeRequestTypeDef",
    "DescribePredefinedAttributeResponseTypeDef",
    "DescribePromptRequestTypeDef",
    "DescribePromptResponseTypeDef",
    "DescribeQueueRequestTypeDef",
    "DescribeQueueResponseTypeDef",
    "DescribeQuickConnectRequestTypeDef",
    "DescribeQuickConnectResponseTypeDef",
    "DescribeRoutingProfileRequestTypeDef",
    "DescribeRoutingProfileResponseTypeDef",
    "DescribeRuleRequestTypeDef",
    "DescribeRuleResponseTypeDef",
    "DescribeSecurityProfileRequestTypeDef",
    "DescribeSecurityProfileResponseTypeDef",
    "DescribeTestCaseRequestTypeDef",
    "DescribeTestCaseResponseTypeDef",
    "DescribeTrafficDistributionGroupRequestTypeDef",
    "DescribeTrafficDistributionGroupResponseTypeDef",
    "DescribeUserHierarchyGroupRequestTypeDef",
    "DescribeUserHierarchyGroupResponseTypeDef",
    "DescribeUserHierarchyStructureRequestTypeDef",
    "DescribeUserHierarchyStructureResponseTypeDef",
    "DescribeUserRequestTypeDef",
    "DescribeUserResponseTypeDef",
    "DescribeViewRequestTypeDef",
    "DescribeViewResponseTypeDef",
    "DescribeVocabularyRequestTypeDef",
    "DescribeVocabularyResponseTypeDef",
    "DescribeWorkspaceRequestTypeDef",
    "DescribeWorkspaceResponseTypeDef",
    "DeviceInfoTypeDef",
    "DimensionsTypeDef",
    "DisassociateAnalyticsDataSetRequestTypeDef",
    "DisassociateApprovedOriginRequestTypeDef",
    "DisassociateBotRequestTypeDef",
    "DisassociateEmailAddressAliasRequestTypeDef",
    "DisassociateFlowRequestTypeDef",
    "DisassociateHoursOfOperationsRequestTypeDef",
    "DisassociateInstanceStorageConfigRequestTypeDef",
    "DisassociateLambdaFunctionRequestTypeDef",
    "DisassociateLexBotRequestTypeDef",
    "DisassociatePhoneNumberContactFlowRequestTypeDef",
    "DisassociateQueueEmailAddressesRequestTypeDef",
    "DisassociateQueueQuickConnectsRequestTypeDef",
    "DisassociateRoutingProfileQueuesRequestTypeDef",
    "DisassociateSecurityKeyRequestTypeDef",
    "DisassociateSecurityProfilesRequestTypeDef",
    "DisassociateTrafficDistributionGroupUserRequestTypeDef",
    "DisassociateUserProficienciesRequestTypeDef",
    "DisassociateWorkspaceRequestTypeDef",
    "DisassociateWorkspaceResponseTypeDef",
    "DisconnectDetailsTypeDef",
    "DisconnectReasonTypeDef",
    "DismissUserContactRequestTypeDef",
    "DistributionTypeDef",
    "DownloadUrlMetadataTypeDef",
    "EffectiveHoursOfOperationsTypeDef",
    "EffectiveOverrideHoursTypeDef",
    "EmailAddressConfigTypeDef",
    "EmailAddressInfoTypeDef",
    "EmailAddressMetadataTypeDef",
    "EmailAddressSearchCriteriaTypeDef",
    "EmailAddressSearchFilterTypeDef",
    "EmailAddressSummaryTypeDef",
    "EmailAttachmentTypeDef",
    "EmailMessageReferenceTypeDef",
    "EmailRecipientTypeDef",
    "EmailReferenceTypeDef",
    "EmptyResponseMetadataTypeDef",
    "EncryptionConfigTypeDef",
    "EndpointInfoTypeDef",
    "EndpointTypeDef",
    "ErrorResultTypeDef",
    "EvaluateDataTableValuesRequestTypeDef",
    "EvaluateDataTableValuesResponseTypeDef",
    "EvaluationAcknowledgementSummaryTypeDef",
    "EvaluationAcknowledgementTypeDef",
    "EvaluationAnswerDataOutputTypeDef",
    "EvaluationAnswerDataTypeDef",
    "EvaluationAnswerDataUnionTypeDef",
    "EvaluationAnswerInputTypeDef",
    "EvaluationAnswerOutputTypeDef",
    "EvaluationAutomationRuleCategoryTypeDef",
    "EvaluationContactLensAnswerAnalysisDetailsTypeDef",
    "EvaluationContactParticipantTypeDef",
    "EvaluationFormAIVersionLifecycleTypeDef",
    "EvaluationFormAIVersionSummaryTypeDef",
    "EvaluationFormAutoEvaluationConfigurationTypeDef",
    "EvaluationFormContentTypeDef",
    "EvaluationFormItemEnablementConditionOperandOutputTypeDef",
    "EvaluationFormItemEnablementConditionOperandTypeDef",
    "EvaluationFormItemEnablementConditionOperandUnionTypeDef",
    "EvaluationFormItemEnablementConditionOutputTypeDef",
    "EvaluationFormItemEnablementConditionTypeDef",
    "EvaluationFormItemEnablementConditionUnionTypeDef",
    "EvaluationFormItemEnablementConfigurationOutputTypeDef",
    "EvaluationFormItemEnablementConfigurationTypeDef",
    "EvaluationFormItemEnablementConfigurationUnionTypeDef",
    "EvaluationFormItemEnablementExpressionOutputTypeDef",
    "EvaluationFormItemEnablementExpressionTypeDef",
    "EvaluationFormItemEnablementExpressionUnionTypeDef",
    "EvaluationFormItemEnablementSourceTypeDef",
    "EvaluationFormItemEnablementSourceValueOutputTypeDef",
    "EvaluationFormItemEnablementSourceValueTypeDef",
    "EvaluationFormItemEnablementSourceValueUnionTypeDef",
    "EvaluationFormItemOutputTypeDef",
    "EvaluationFormItemTypeDef",
    "EvaluationFormItemUnionTypeDef",
    "EvaluationFormLanguageConfigurationTypeDef",
    "EvaluationFormMetricConfigurationTypeDef",
    "EvaluationFormMultiSelectQuestionAutomationOptionOutputTypeDef",
    "EvaluationFormMultiSelectQuestionAutomationOptionTypeDef",
    "EvaluationFormMultiSelectQuestionAutomationOptionUnionTypeDef",
    "EvaluationFormMultiSelectQuestionAutomationOutputTypeDef",
    "EvaluationFormMultiSelectQuestionAutomationTypeDef",
    "EvaluationFormMultiSelectQuestionAutomationUnionTypeDef",
    "EvaluationFormMultiSelectQuestionOptionTypeDef",
    "EvaluationFormMultiSelectQuestionPropertiesOutputTypeDef",
    "EvaluationFormMultiSelectQuestionPropertiesTypeDef",
    "EvaluationFormMultiSelectQuestionPropertiesUnionTypeDef",
    "EvaluationFormNumericQuestionAutomationTypeDef",
    "EvaluationFormNumericQuestionOptionTypeDef",
    "EvaluationFormNumericQuestionPropertiesOutputTypeDef",
    "EvaluationFormNumericQuestionPropertiesTypeDef",
    "EvaluationFormNumericQuestionPropertiesUnionTypeDef",
    "EvaluationFormQuestionAutomationAnswerSourceTypeDef",
    "EvaluationFormQuestionOutputTypeDef",
    "EvaluationFormQuestionScoringConfigurationOutputTypeDef",
    "EvaluationFormQuestionScoringConfigurationTypeDef",
    "EvaluationFormQuestionScoringConfigurationUnionTypeDef",
    "EvaluationFormQuestionTypeDef",
    "EvaluationFormQuestionTypePropertiesOutputTypeDef",
    "EvaluationFormQuestionTypePropertiesTypeDef",
    "EvaluationFormQuestionTypePropertiesUnionTypeDef",
    "EvaluationFormQuestionUnionTypeDef",
    "EvaluationFormScoreThresholdTypeDef",
    "EvaluationFormScoringStrategyOutputTypeDef",
    "EvaluationFormScoringStrategyTypeDef",
    "EvaluationFormScoringStrategyUnionTypeDef",
    "EvaluationFormSearchCriteriaTypeDef",
    "EvaluationFormSearchFilterTypeDef",
    "EvaluationFormSearchSummaryTypeDef",
    "EvaluationFormSectionOutputTypeDef",
    "EvaluationFormSectionTypeDef",
    "EvaluationFormSectionUnionTypeDef",
    "EvaluationFormSingleSelectQuestionAutomationOptionOutputTypeDef",
    "EvaluationFormSingleSelectQuestionAutomationOptionTypeDef",
    "EvaluationFormSingleSelectQuestionAutomationOptionUnionTypeDef",
    "EvaluationFormSingleSelectQuestionAutomationOutputTypeDef",
    "EvaluationFormSingleSelectQuestionAutomationTypeDef",
    "EvaluationFormSingleSelectQuestionAutomationUnionTypeDef",
    "EvaluationFormSingleSelectQuestionOptionTypeDef",
    "EvaluationFormSingleSelectQuestionPropertiesOutputTypeDef",
    "EvaluationFormSingleSelectQuestionPropertiesTypeDef",
    "EvaluationFormSingleSelectQuestionPropertiesUnionTypeDef",
    "EvaluationFormSummaryTypeDef",
    "EvaluationFormTargetConfigurationTypeDef",
    "EvaluationFormTextQuestionAutomationTypeDef",
    "EvaluationFormTextQuestionPropertiesTypeDef",
    "EvaluationFormTypeDef",
    "EvaluationFormValidationFindingItemTypeDef",
    "EvaluationFormValidationFindingTypeDef",
    "EvaluationFormVersionSummaryTypeDef",
    "EvaluationGenAIAnswerAnalysisDetailsTypeDef",
    "EvaluationMetadataTypeDef",
    "EvaluationNoteTypeDef",
    "EvaluationQuestionAnswerAnalysisDetailsTypeDef",
    "EvaluationQuestionInputDetailsTypeDef",
    "EvaluationResolvedSourceTypeDef",
    "EvaluationReviewConfigurationOutputTypeDef",
    "EvaluationReviewConfigurationTypeDef",
    "EvaluationReviewConfigurationUnionTypeDef",
    "EvaluationReviewMetadataTypeDef",
    "EvaluationReviewNotificationRecipientTypeDef",
    "EvaluationReviewNotificationRecipientValueTypeDef",
    "EvaluationReviewRequestCommentTypeDef",
    "EvaluationScoreTypeDef",
    "EvaluationSearchCriteriaTypeDef",
    "EvaluationSearchFilterTypeDef",
    "EvaluationSearchMetadataTypeDef",
    "EvaluationSearchSummaryTypeDef",
    "EvaluationSuggestedAnswerTranscriptMillisecondOffsetsTypeDef",
    "EvaluationSuggestedAnswerTypeDef",
    "EvaluationSummaryTypeDef",
    "EvaluationTranscriptPointOfInterestTypeDef",
    "EvaluationTypeDef",
    "EvaluatorUserUnionTypeDef",
    "EventAggregateTypeDef",
    "EventBridgeActionDefinitionTypeDef",
    "ExecutionRecordTypeDef",
    "ExpiryTypeDef",
    "ExpressionOutputTypeDef",
    "ExpressionPaginatorTypeDef",
    "ExpressionTypeDef",
    "ExpressionUnionTypeDef",
    "ExtensionConfigurationOutputTypeDef",
    "ExtensionConfigurationTypeDef",
    "ExtensionConfigurationUnionTypeDef",
    "ExternalInvocationConfigurationTypeDef",
    "ExtractInformationActionDefinitionOutputTypeDef",
    "ExtractInformationActionDefinitionTypeDef",
    "ExtractInformationActionDefinitionUnionTypeDef",
    "ExtractionConfigurationTypeDef",
    "ExtractionDefinitionDisplayTypeDef",
    "ExtractionDefinitionNotFoundBehaviorTypeDef",
    "ExtractionDefinitionSummaryTypeDef",
    "ExtractionDefinitionTypeDef",
    "FailedBatchAssociationSummaryTypeDef",
    "FailedRequestTypeDef",
    "FieldValueOutputTypeDef",
    "FieldValueTypeDef",
    "FieldValueUnionExtraTypeDef",
    "FieldValueUnionOutputTypeDef",
    "FieldValueUnionTypeDef",
    "FieldValueUnionUnionTypeDef",
    "FilterV2StringConditionTypeDef",
    "FilterV2TypeDef",
    "FiltersTypeDef",
    "FlowAssociationSummaryTypeDef",
    "FlowModuleTypeDef",
    "FlowQuickConnectConfigTypeDef",
    "FontFamilyTypeDef",
    "GetAttachedFileRequestTypeDef",
    "GetAttachedFileResponseTypeDef",
    "GetContactAttributesRequestTypeDef",
    "GetContactAttributesResponseTypeDef",
    "GetContactMetricsRequestTypeDef",
    "GetContactMetricsResponseTypeDef",
    "GetCrossRegionRoutingRequestTypeDef",
    "GetCrossRegionRoutingResponseTypeDef",
    "GetCurrentMetricDataRequestTypeDef",
    "GetCurrentMetricDataResponseTypeDef",
    "GetCurrentUserDataRequestTypeDef",
    "GetCurrentUserDataResponseTypeDef",
    "GetEffectiveHoursOfOperationsRequestTypeDef",
    "GetEffectiveHoursOfOperationsResponseTypeDef",
    "GetEvaluationFormValidationRequestTypeDef",
    "GetEvaluationFormValidationResponseTypeDef",
    "GetFederationTokenRequestTypeDef",
    "GetFederationTokenResponseTypeDef",
    "GetFlowAssociationRequestTypeDef",
    "GetFlowAssociationResponseTypeDef",
    "GetMetricDataRequestPaginateTypeDef",
    "GetMetricDataRequestTypeDef",
    "GetMetricDataResponseTypeDef",
    "GetMetricDataV2RequestTypeDef",
    "GetMetricDataV2ResponseTypeDef",
    "GetPromptFileRequestTypeDef",
    "GetPromptFileResponseTypeDef",
    "GetTaskTemplateRequestTypeDef",
    "GetTaskTemplateResponseTypeDef",
    "GetTestCaseExecutionSummaryRequestTypeDef",
    "GetTestCaseExecutionSummaryResponseTypeDef",
    "GetTrafficDistributionRequestTypeDef",
    "GetTrafficDistributionResponseTypeDef",
    "GlobalResiliencyMetadataTypeDef",
    "GranularAccessControlConfigurationOutputTypeDef",
    "GranularAccessControlConfigurationTypeDef",
    "GranularAccessControlConfigurationUnionTypeDef",
    "HierarchyGroupConditionTypeDef",
    "HierarchyGroupSummaryReferenceTypeDef",
    "HierarchyGroupSummaryTypeDef",
    "HierarchyGroupTypeDef",
    "HierarchyGroupsTypeDef",
    "HierarchyLevelTypeDef",
    "HierarchyLevelUpdateTypeDef",
    "HierarchyPathReferenceTypeDef",
    "HierarchyPathTypeDef",
    "HierarchyStructureTypeDef",
    "HierarchyStructureUpdateTypeDef",
    "HistoricalMetricDataTypeDef",
    "HistoricalMetricResultTypeDef",
    "HistoricalMetricTypeDef",
    "HoursOfOperationConfigTypeDef",
    "HoursOfOperationOverrideConfigTypeDef",
    "HoursOfOperationOverrideSearchCriteriaPaginatorTypeDef",
    "HoursOfOperationOverrideSearchCriteriaTypeDef",
    "HoursOfOperationOverrideTypeDef",
    "HoursOfOperationSearchCriteriaPaginatorTypeDef",
    "HoursOfOperationSearchCriteriaTypeDef",
    "HoursOfOperationSearchFilterTypeDef",
    "HoursOfOperationSummaryTypeDef",
    "HoursOfOperationTimeSliceTypeDef",
    "HoursOfOperationTypeDef",
    "HoursOfOperationsIdentifierTypeDef",
    "ImagesLogoTypeDef",
    "ImportPhoneNumberRequestTypeDef",
    "ImportPhoneNumberResponseTypeDef",
    "ImportWorkspaceMediaRequestTypeDef",
    "InboundAdditionalRecipientsTypeDef",
    "InboundEmailContentTypeDef",
    "InboundRawMessageTypeDef",
    "InputPredefinedAttributeConfigurationTypeDef",
    "InstanceStatusReasonTypeDef",
    "InstanceStorageConfigTypeDef",
    "InstanceSummaryTypeDef",
    "InstanceTypeDef",
    "IntegrationAssociationSummaryTypeDef",
    "IntervalDetailsTypeDef",
    "InvisibleFieldInfoTypeDef",
    "KinesisFirehoseConfigTypeDef",
    "KinesisStreamConfigTypeDef",
    "KinesisVideoStreamConfigTypeDef",
    "LanguageConfigurationTypeDef",
    "LexBotConfigTypeDef",
    "LexBotTypeDef",
    "LexV2BotTypeDef",
    "ListAgentStatusRequestPaginateTypeDef",
    "ListAgentStatusRequestTypeDef",
    "ListAgentStatusResponseTypeDef",
    "ListAnalyticsDashboardsRequestPaginateTypeDef",
    "ListAnalyticsDashboardsRequestTypeDef",
    "ListAnalyticsDashboardsResponseTypeDef",
    "ListAnalyticsDataAssociationsRequestTypeDef",
    "ListAnalyticsDataAssociationsResponseTypeDef",
    "ListAnalyticsDataLakeDataSetsRequestTypeDef",
    "ListAnalyticsDataLakeDataSetsResponseTypeDef",
    "ListAnalyticsWidgetsRequestPaginateTypeDef",
    "ListAnalyticsWidgetsRequestTypeDef",
    "ListAnalyticsWidgetsResponseTypeDef",
    "ListApprovedOriginsRequestPaginateTypeDef",
    "ListApprovedOriginsRequestTypeDef",
    "ListApprovedOriginsResponseTypeDef",
    "ListAssociatedContactsRequestTypeDef",
    "ListAssociatedContactsResponseTypeDef",
    "ListAttachedFilesConfigurationsRequestPaginateTypeDef",
    "ListAttachedFilesConfigurationsRequestTypeDef",
    "ListAttachedFilesConfigurationsResponseTypeDef",
    "ListAuthenticationProfilesRequestPaginateTypeDef",
    "ListAuthenticationProfilesRequestTypeDef",
    "ListAuthenticationProfilesResponseTypeDef",
    "ListBotsRequestPaginateTypeDef",
    "ListBotsRequestTypeDef",
    "ListBotsResponseTypeDef",
    "ListChildHoursOfOperationsRequestPaginateTypeDef",
    "ListChildHoursOfOperationsRequestTypeDef",
    "ListChildHoursOfOperationsResponseTypeDef",
    "ListConditionTypeDef",
    "ListContactEvaluationsRequestPaginateTypeDef",
    "ListContactEvaluationsRequestTypeDef",
    "ListContactEvaluationsResponseTypeDef",
    "ListContactFlowAliasesRequestPaginateTypeDef",
    "ListContactFlowAliasesRequestTypeDef",
    "ListContactFlowAliasesResponseTypeDef",
    "ListContactFlowModuleAliasesRequestPaginateTypeDef",
    "ListContactFlowModuleAliasesRequestTypeDef",
    "ListContactFlowModuleAliasesResponseTypeDef",
    "ListContactFlowModuleVersionsRequestPaginateTypeDef",
    "ListContactFlowModuleVersionsRequestTypeDef",
    "ListContactFlowModuleVersionsResponseTypeDef",
    "ListContactFlowModulesRequestPaginateTypeDef",
    "ListContactFlowModulesRequestTypeDef",
    "ListContactFlowModulesResponseTypeDef",
    "ListContactFlowVersionsRequestPaginateTypeDef",
    "ListContactFlowVersionsRequestTypeDef",
    "ListContactFlowVersionsResponseTypeDef",
    "ListContactFlowsRequestPaginateTypeDef",
    "ListContactFlowsRequestTypeDef",
    "ListContactFlowsResponseTypeDef",
    "ListContactReferencesRequestPaginateTypeDef",
    "ListContactReferencesRequestTypeDef",
    "ListContactReferencesResponseTypeDef",
    "ListDataTableAttributesRequestPaginateTypeDef",
    "ListDataTableAttributesRequestTypeDef",
    "ListDataTableAttributesResponseTypeDef",
    "ListDataTablePrimaryValuesRequestPaginateTypeDef",
    "ListDataTablePrimaryValuesRequestTypeDef",
    "ListDataTablePrimaryValuesResponseTypeDef",
    "ListDataTableValuesRequestPaginateTypeDef",
    "ListDataTableValuesRequestTypeDef",
    "ListDataTableValuesResponseTypeDef",
    "ListDataTablesRequestPaginateTypeDef",
    "ListDataTablesRequestTypeDef",
    "ListDataTablesResponseTypeDef",
    "ListDefaultVocabulariesRequestPaginateTypeDef",
    "ListDefaultVocabulariesRequestTypeDef",
    "ListDefaultVocabulariesResponseTypeDef",
    "ListEntitySecurityProfilesRequestPaginateTypeDef",
    "ListEntitySecurityProfilesRequestTypeDef",
    "ListEntitySecurityProfilesResponseTypeDef",
    "ListEvaluationFormAIVersionsRequestPaginateTypeDef",
    "ListEvaluationFormAIVersionsRequestTypeDef",
    "ListEvaluationFormAIVersionsResponseTypeDef",
    "ListEvaluationFormVersionsRequestPaginateTypeDef",
    "ListEvaluationFormVersionsRequestTypeDef",
    "ListEvaluationFormVersionsResponseTypeDef",
    "ListEvaluationFormsRequestPaginateTypeDef",
    "ListEvaluationFormsRequestTypeDef",
    "ListEvaluationFormsResponseTypeDef",
    "ListExtractionDefinitionsRequestPaginateTypeDef",
    "ListExtractionDefinitionsRequestTypeDef",
    "ListExtractionDefinitionsResponseTypeDef",
    "ListFlowAssociationsRequestPaginateTypeDef",
    "ListFlowAssociationsRequestTypeDef",
    "ListFlowAssociationsResponseTypeDef",
    "ListHoursOfOperationOverridesRequestPaginateTypeDef",
    "ListHoursOfOperationOverridesRequestTypeDef",
    "ListHoursOfOperationOverridesResponseTypeDef",
    "ListHoursOfOperationsRequestPaginateTypeDef",
    "ListHoursOfOperationsRequestTypeDef",
    "ListHoursOfOperationsResponseTypeDef",
    "ListInstanceAttributesRequestPaginateTypeDef",
    "ListInstanceAttributesRequestTypeDef",
    "ListInstanceAttributesResponseTypeDef",
    "ListInstanceStorageConfigsRequestPaginateTypeDef",
    "ListInstanceStorageConfigsRequestTypeDef",
    "ListInstanceStorageConfigsResponseTypeDef",
    "ListInstancesRequestPaginateTypeDef",
    "ListInstancesRequestTypeDef",
    "ListInstancesResponseTypeDef",
    "ListIntegrationAssociationsRequestPaginateTypeDef",
    "ListIntegrationAssociationsRequestTypeDef",
    "ListIntegrationAssociationsResponseTypeDef",
    "ListLambdaFunctionsRequestPaginateTypeDef",
    "ListLambdaFunctionsRequestTypeDef",
    "ListLambdaFunctionsResponseTypeDef",
    "ListLexBotsRequestPaginateTypeDef",
    "ListLexBotsRequestTypeDef",
    "ListLexBotsResponseTypeDef",
    "ListMetricsRequestPaginateTypeDef",
    "ListMetricsRequestTypeDef",
    "ListMetricsResponseTypeDef",
    "ListNotificationsRequestTypeDef",
    "ListNotificationsResponseTypeDef",
    "ListPhoneNumbersRequestPaginateTypeDef",
    "ListPhoneNumbersRequestTypeDef",
    "ListPhoneNumbersResponseTypeDef",
    "ListPhoneNumbersSummaryTypeDef",
    "ListPhoneNumbersV2RequestPaginateTypeDef",
    "ListPhoneNumbersV2RequestTypeDef",
    "ListPhoneNumbersV2ResponseTypeDef",
    "ListPredefinedAttributesRequestPaginateTypeDef",
    "ListPredefinedAttributesRequestTypeDef",
    "ListPredefinedAttributesResponseTypeDef",
    "ListPromptsRequestPaginateTypeDef",
    "ListPromptsRequestTypeDef",
    "ListPromptsResponseTypeDef",
    "ListQueueEmailAddressesRequestTypeDef",
    "ListQueueEmailAddressesResponseTypeDef",
    "ListQueueQuickConnectsRequestPaginateTypeDef",
    "ListQueueQuickConnectsRequestTypeDef",
    "ListQueueQuickConnectsResponseTypeDef",
    "ListQueuesRequestPaginateTypeDef",
    "ListQueuesRequestTypeDef",
    "ListQueuesResponseTypeDef",
    "ListQuickConnectsRequestPaginateTypeDef",
    "ListQuickConnectsRequestTypeDef",
    "ListQuickConnectsResponseTypeDef",
    "ListRealtimeContactAnalysisSegmentsV2RequestTypeDef",
    "ListRealtimeContactAnalysisSegmentsV2ResponseTypeDef",
    "ListReplicationFindingsRequestPaginateTypeDef",
    "ListReplicationFindingsRequestTypeDef",
    "ListReplicationFindingsResponseTypeDef",
    "ListRoutingProfileManualAssignmentQueuesRequestPaginateTypeDef",
    "ListRoutingProfileManualAssignmentQueuesRequestTypeDef",
    "ListRoutingProfileManualAssignmentQueuesResponseTypeDef",
    "ListRoutingProfileQueuesRequestPaginateTypeDef",
    "ListRoutingProfileQueuesRequestTypeDef",
    "ListRoutingProfileQueuesResponseTypeDef",
    "ListRoutingProfilesRequestPaginateTypeDef",
    "ListRoutingProfilesRequestTypeDef",
    "ListRoutingProfilesResponseTypeDef",
    "ListRulesRequestPaginateTypeDef",
    "ListRulesRequestTypeDef",
    "ListRulesResponseTypeDef",
    "ListSecurityKeysRequestPaginateTypeDef",
    "ListSecurityKeysRequestTypeDef",
    "ListSecurityKeysResponseTypeDef",
    "ListSecurityProfileAIAgentsRequestPaginateTypeDef",
    "ListSecurityProfileAIAgentsRequestTypeDef",
    "ListSecurityProfileAIAgentsResponseTypeDef",
    "ListSecurityProfileApplicationsRequestPaginateTypeDef",
    "ListSecurityProfileApplicationsRequestTypeDef",
    "ListSecurityProfileApplicationsResponseTypeDef",
    "ListSecurityProfileFlowModulesRequestPaginateTypeDef",
    "ListSecurityProfileFlowModulesRequestTypeDef",
    "ListSecurityProfileFlowModulesResponseTypeDef",
    "ListSecurityProfilePermissionsRequestPaginateTypeDef",
    "ListSecurityProfilePermissionsRequestTypeDef",
    "ListSecurityProfilePermissionsResponseTypeDef",
    "ListSecurityProfilesRequestPaginateTypeDef",
    "ListSecurityProfilesRequestTypeDef",
    "ListSecurityProfilesResponseTypeDef",
    "ListTagsForResourceRequestTypeDef",
    "ListTagsForResourceResponseTypeDef",
    "ListTaskTemplatesRequestPaginateTypeDef",
    "ListTaskTemplatesRequestTypeDef",
    "ListTaskTemplatesResponseTypeDef",
    "ListTestCaseExecutionRecordsRequestTypeDef",
    "ListTestCaseExecutionRecordsResponseTypeDef",
    "ListTestCaseExecutionsRequestTypeDef",
    "ListTestCaseExecutionsResponseTypeDef",
    "ListTestCasesRequestPaginateTypeDef",
    "ListTestCasesRequestTypeDef",
    "ListTestCasesResponseTypeDef",
    "ListTrafficDistributionGroupUsersRequestPaginateTypeDef",
    "ListTrafficDistributionGroupUsersRequestTypeDef",
    "ListTrafficDistributionGroupUsersResponseTypeDef",
    "ListTrafficDistributionGroupsRequestPaginateTypeDef",
    "ListTrafficDistributionGroupsRequestTypeDef",
    "ListTrafficDistributionGroupsResponseTypeDef",
    "ListUseCasesRequestPaginateTypeDef",
    "ListUseCasesRequestTypeDef",
    "ListUseCasesResponseTypeDef",
    "ListUserHierarchyGroupsRequestPaginateTypeDef",
    "ListUserHierarchyGroupsRequestTypeDef",
    "ListUserHierarchyGroupsResponseTypeDef",
    "ListUserNotificationsRequestTypeDef",
    "ListUserNotificationsResponseTypeDef",
    "ListUserProficienciesRequestPaginateTypeDef",
    "ListUserProficienciesRequestTypeDef",
    "ListUserProficienciesResponseTypeDef",
    "ListUsersRequestPaginateTypeDef",
    "ListUsersRequestTypeDef",
    "ListUsersResponseTypeDef",
    "ListViewVersionsRequestPaginateTypeDef",
    "ListViewVersionsRequestTypeDef",
    "ListViewVersionsResponseTypeDef",
    "ListViewsRequestPaginateTypeDef",
    "ListViewsRequestTypeDef",
    "ListViewsResponseTypeDef",
    "ListWorkspaceMediaRequestTypeDef",
    "ListWorkspaceMediaResponseTypeDef",
    "ListWorkspacePagesRequestPaginateTypeDef",
    "ListWorkspacePagesRequestTypeDef",
    "ListWorkspacePagesResponseTypeDef",
    "ListWorkspacesRequestPaginateTypeDef",
    "ListWorkspacesRequestTypeDef",
    "ListWorkspacesResponseTypeDef",
    "MatchCriteriaOutputTypeDef",
    "MatchCriteriaTypeDef",
    "MatchCriteriaUnionTypeDef",
    "MediaConcurrencyOutputTypeDef",
    "MediaConcurrencyTypeDef",
    "MediaConcurrencyUnionTypeDef",
    "MediaItemTypeDef",
    "MediaPlacementTypeDef",
    "MeetingFeaturesConfigurationTypeDef",
    "MeetingTypeDef",
    "MetricCalculationOutputTypeDef",
    "MetricCalculationTypeDef",
    "MetricCalculationUnionTypeDef",
    "MetricDataV2TypeDef",
    "MetricDefinitionTypeDef",
    "MetricFilterBooleanConditionTypeDef",
    "MetricFilterNumberConditionOutputTypeDef",
    "MetricFilterNumberConditionTypeDef",
    "MetricFilterNumberConditionUnionTypeDef",
    "MetricFilterOutputTypeDef",
    "MetricFilterStringConditionOutputTypeDef",
    "MetricFilterStringConditionTypeDef",
    "MetricFilterStringConditionUnionTypeDef",
    "MetricFilterTypeDef",
    "MetricFilterV2OutputTypeDef",
    "MetricFilterV2TypeDef",
    "MetricFilterV2UnionTypeDef",
    "MetricIntervalTypeDef",
    "MetricResultV2TypeDef",
    "MetricSearchCriteriaPaginatorTypeDef",
    "MetricSearchCriteriaTypeDef",
    "MetricSearchFilterTypeDef",
    "MetricSummaryTypeDef",
    "MetricThresholdTypeDef",
    "MetricV2OutputTypeDef",
    "MetricV2TypeDef",
    "MetricV2UnionTypeDef",
    "MonitorContactRequestTypeDef",
    "MonitorContactResponseTypeDef",
    "MultiSelectQuestionRuleCategoryAutomationOutputTypeDef",
    "MultiSelectQuestionRuleCategoryAutomationTypeDef",
    "MultiSelectQuestionRuleCategoryAutomationUnionTypeDef",
    "NameCriteriaTypeDef",
    "NewSessionDetailsTypeDef",
    "NextContactEntryTypeDef",
    "NextContactMetadataTypeDef",
    "NotificationRecipientTypeOutputTypeDef",
    "NotificationRecipientTypeTypeDef",
    "NotificationRecipientTypeUnionTypeDef",
    "NotificationSearchCriteriaTypeDef",
    "NotificationSearchFilterTypeDef",
    "NotificationSearchSummaryTypeDef",
    "NotificationTypeDef",
    "NullableAdditionalRecipientsTypeDef",
    "NumberConditionTypeDef",
    "NumberReferenceTypeDef",
    "NumericQuestionPropertyValueAutomationTypeDef",
    "ObservationSummaryTypeDef",
    "OperationalHourTypeDef",
    "OutboundAdditionalRecipientsTypeDef",
    "OutboundCallerConfigTypeDef",
    "OutboundEmailConfigTypeDef",
    "OutboundEmailContentTypeDef",
    "OutboundRawMessageTypeDef",
    "OutboundStrategyConfigOutputTypeDef",
    "OutboundStrategyConfigTypeDef",
    "OutboundStrategyConfigUnionTypeDef",
    "OutboundStrategyOutputTypeDef",
    "OutboundStrategyTypeDef",
    "OutboundStrategyUnionTypeDef",
    "OverrideHourTypeDef",
    "OverrideTimeSliceTypeDef",
    "PaginatorConfigTypeDef",
    "PaletteCanvasTypeDef",
    "PaletteHeaderTypeDef",
    "PaletteNavigationTypeDef",
    "PalettePrimaryTypeDef",
    "ParentHoursOfOperationConfigTypeDef",
    "ParticipantCapabilitiesTypeDef",
    "ParticipantConfigurationTypeDef",
    "ParticipantDetailsToAddTypeDef",
    "ParticipantDetailsTypeDef",
    "ParticipantMetricsTypeDef",
    "ParticipantTimerConfigurationTypeDef",
    "ParticipantTimerValueTypeDef",
    "ParticipantTokenCredentialsTypeDef",
    "PauseContactRequestTypeDef",
    "PersistentChatTypeDef",
    "PersistentConnectionConfigTypeDef",
    "PhoneNumberConfigTypeDef",
    "PhoneNumberQuickConnectConfigTypeDef",
    "PhoneNumberStatusTypeDef",
    "PhoneNumberSummaryTypeDef",
    "PostAcceptTimeoutConfigTypeDef",
    "PreEvaluationFilterTypeDef",
    "PreEvaluationFiltersOutputTypeDef",
    "PreEvaluationFiltersTypeDef",
    "PreEvaluationFiltersUnionTypeDef",
    "PredefinedAttributeConfigurationTypeDef",
    "PredefinedAttributeSearchCriteriaPaginatorTypeDef",
    "PredefinedAttributeSearchCriteriaTypeDef",
    "PredefinedAttributeSummaryTypeDef",
    "PredefinedAttributeTypeDef",
    "PredefinedAttributeValuesOutputTypeDef",
    "PredefinedAttributeValuesTypeDef",
    "PredefinedAttributeValuesUnionTypeDef",
    "PreviewOutputTypeDef",
    "PreviewTypeDef",
    "PreviewUnionTypeDef",
    "PrimaryAttributeAccessControlConfigurationItemOutputTypeDef",
    "PrimaryAttributeAccessControlConfigurationItemTypeDef",
    "PrimaryAttributeValueFilterTypeDef",
    "PrimaryAttributeValueOutputTypeDef",
    "PrimaryAttributeValueTypeDef",
    "PrimaryValueResponseTypeDef",
    "PrimaryValueTypeDef",
    "PromptSearchCriteriaPaginatorTypeDef",
    "PromptSearchCriteriaTypeDef",
    "PromptSearchFilterTypeDef",
    "PromptSummaryTypeDef",
    "PromptTypeDef",
    "PutUserStatusRequestTypeDef",
    "QualityMetricsTypeDef",
    "QuestionOptionPointsConfigurationTypeDef",
    "QuestionPointsConfigurationTypeDef",
    "QueueInfoInputTypeDef",
    "QueueInfoTypeDef",
    "QueueQuickConnectConfigTypeDef",
    "QueueReferenceTypeDef",
    "QueueSearchCriteriaPaginatorTypeDef",
    "QueueSearchCriteriaTypeDef",
    "QueueSearchFilterTypeDef",
    "QueueSummaryTypeDef",
    "QueueTypeDef",
    "QuickConnectConfigTypeDef",
    "QuickConnectContactDataTypeDef",
    "QuickConnectSearchCriteriaPaginatorTypeDef",
    "QuickConnectSearchCriteriaTypeDef",
    "QuickConnectSearchFilterTypeDef",
    "QuickConnectSummaryTypeDef",
    "QuickConnectTypeDef",
    "RangeTypeDef",
    "ReadOnlyFieldInfoTypeDef",
    "RealTimeContactAnalysisAttachmentTypeDef",
    "RealTimeContactAnalysisCategoryDetailsTypeDef",
    "RealTimeContactAnalysisCharacterIntervalTypeDef",
    "RealTimeContactAnalysisExtractedInformationValueTypeDef",
    "RealTimeContactAnalysisIssueDetectedTypeDef",
    "RealTimeContactAnalysisPointOfInterestTypeDef",
    "RealTimeContactAnalysisSegmentAttachmentsTypeDef",
    "RealTimeContactAnalysisSegmentCategoriesTypeDef",
    "RealTimeContactAnalysisSegmentEventTypeDef",
    "RealTimeContactAnalysisSegmentExtractedInformationTypeDef",
    "RealTimeContactAnalysisSegmentIssuesTypeDef",
    "RealTimeContactAnalysisSegmentPostContactSummaryTypeDef",
    "RealTimeContactAnalysisSegmentTranscriptTypeDef",
    "RealTimeContactAnalysisSegmentsFilterTypeDef",
    "RealTimeContactAnalysisTimeDataTypeDef",
    "RealTimeContactAnalysisTranscriptItemRedactionTypeDef",
    "RealTimeContactAnalysisTranscriptItemWithCharacterOffsetsTypeDef",
    "RealTimeContactAnalysisTranscriptItemWithContentTypeDef",
    "RealtimeContactAnalysisSegmentTypeDef",
    "RecommenderConfigTypeDef",
    "RecordPrimaryValueTypeDef",
    "RecordingInfoTypeDef",
    "RecurrenceConfigOutputTypeDef",
    "RecurrenceConfigTypeDef",
    "RecurrenceConfigUnionTypeDef",
    "RecurrencePatternOutputTypeDef",
    "RecurrencePatternTypeDef",
    "RedactionConfigurationTypeDef",
    "ReferenceSummaryTypeDef",
    "ReferenceTypeDef",
    "RelatedEventSourceAttributeConditionOutputTypeDef",
    "RelatedEventSourceAttributeConditionTypeDef",
    "RelatedEventSourceAttributeConditionUnionTypeDef",
    "RelatedEventSourceConditionOutputTypeDef",
    "RelatedEventSourceConditionTypeDef",
    "RelatedEventSourceConditionUnionTypeDef",
    "RelatedEventSourceOutputTypeDef",
    "RelatedEventSourceTypeDef",
    "RelatedEventSourceUnionTypeDef",
    "RelationshipCardinalityReductionOutputTypeDef",
    "RelationshipCardinalityReductionTypeDef",
    "RelationshipCardinalityReductionUnionTypeDef",
    "ReleasePhoneNumberRequestTypeDef",
    "ReplicateInstanceRequestTypeDef",
    "ReplicateInstanceResponseTypeDef",
    "ReplicationConfigurationTypeDef",
    "ReplicationFindingTypeDef",
    "ReplicationStatusSummaryTypeDef",
    "RequiredFieldInfoTypeDef",
    "ResourceReplicationStatusTypeDef",
    "ResourceTagsSearchCriteriaTypeDef",
    "ResponseMetadataTypeDef",
    "ResumeContactRecordingRequestTypeDef",
    "ResumeContactRequestTypeDef",
    "RoutingCriteriaInputStepExpiryTypeDef",
    "RoutingCriteriaInputStepTypeDef",
    "RoutingCriteriaInputTypeDef",
    "RoutingCriteriaPaginatorTypeDef",
    "RoutingCriteriaTypeDef",
    "RoutingProfileManualAssignmentQueueConfigSummaryTypeDef",
    "RoutingProfileManualAssignmentQueueConfigTypeDef",
    "RoutingProfileQueueConfigSummaryTypeDef",
    "RoutingProfileQueueConfigTypeDef",
    "RoutingProfileQueueReferenceTypeDef",
    "RoutingProfileReferenceTypeDef",
    "RoutingProfileSearchCriteriaPaginatorTypeDef",
    "RoutingProfileSearchCriteriaTypeDef",
    "RoutingProfileSearchFilterTypeDef",
    "RoutingProfileSummaryTypeDef",
    "RoutingProfileTypeDef",
    "RuleActionOutputTypeDef",
    "RuleActionTypeDef",
    "RuleActionUnionTypeDef",
    "RuleAttributeAndConditionTypeDef",
    "RuleAttributeFilterTypeDef",
    "RuleSearchSummaryTypeDef",
    "RuleSummaryTypeDef",
    "RuleTriggerEventSourceTypeDef",
    "RuleTypeDef",
    "RulesConfigurationTypeDef",
    "RulesExtractionDefinitionIdentifierTypeDef",
    "RulesSearchCriteriaPaginatorTypeDef",
    "RulesSearchCriteriaTypeDef",
    "RulesSearchFilterTypeDef",
    "S3ConfigTypeDef",
    "ScenarioKnownInputTypeDef",
    "ScenarioStopConditionsTypeDef",
    "SearchAgentStatusesRequestPaginateTypeDef",
    "SearchAgentStatusesRequestTypeDef",
    "SearchAgentStatusesResponseTypeDef",
    "SearchAnalyticsDashboardsRequestPaginateTypeDef",
    "SearchAnalyticsDashboardsRequestTypeDef",
    "SearchAnalyticsDashboardsResponsePaginatorTypeDef",
    "SearchAnalyticsDashboardsResponseTypeDef",
    "SearchAnalyticsWidgetsRequestPaginateTypeDef",
    "SearchAnalyticsWidgetsRequestTypeDef",
    "SearchAnalyticsWidgetsResponsePaginatorTypeDef",
    "SearchAnalyticsWidgetsResponseTypeDef",
    "SearchAvailablePhoneNumbersRequestPaginateTypeDef",
    "SearchAvailablePhoneNumbersRequestTypeDef",
    "SearchAvailablePhoneNumbersResponseTypeDef",
    "SearchContactEvaluationsRequestTypeDef",
    "SearchContactEvaluationsResponseTypeDef",
    "SearchContactFlowModulesRequestPaginateTypeDef",
    "SearchContactFlowModulesRequestTypeDef",
    "SearchContactFlowModulesResponseTypeDef",
    "SearchContactFlowsRequestPaginateTypeDef",
    "SearchContactFlowsRequestTypeDef",
    "SearchContactFlowsResponseTypeDef",
    "SearchContactsAdditionalTimeRangeCriteriaTypeDef",
    "SearchContactsAdditionalTimeRangeTypeDef",
    "SearchContactsRequestPaginateTypeDef",
    "SearchContactsRequestTypeDef",
    "SearchContactsResponsePaginatorTypeDef",
    "SearchContactsResponseTypeDef",
    "SearchContactsTimeRangeTypeDef",
    "SearchContactsTimestampConditionTypeDef",
    "SearchCriteriaTypeDef",
    "SearchDataTablesRequestPaginateTypeDef",
    "SearchDataTablesRequestTypeDef",
    "SearchDataTablesResponseTypeDef",
    "SearchEmailAddressesRequestTypeDef",
    "SearchEmailAddressesResponseTypeDef",
    "SearchEvaluationFormsRequestTypeDef",
    "SearchEvaluationFormsResponseTypeDef",
    "SearchHoursOfOperationOverridesRequestPaginateTypeDef",
    "SearchHoursOfOperationOverridesRequestTypeDef",
    "SearchHoursOfOperationOverridesResponseTypeDef",
    "SearchHoursOfOperationsRequestPaginateTypeDef",
    "SearchHoursOfOperationsRequestTypeDef",
    "SearchHoursOfOperationsResponseTypeDef",
    "SearchMetricsRequestPaginateTypeDef",
    "SearchMetricsRequestTypeDef",
    "SearchMetricsResponseTypeDef",
    "SearchNotificationsRequestTypeDef",
    "SearchNotificationsResponseTypeDef",
    "SearchPredefinedAttributesRequestPaginateTypeDef",
    "SearchPredefinedAttributesRequestTypeDef",
    "SearchPredefinedAttributesResponseTypeDef",
    "SearchPromptsRequestPaginateTypeDef",
    "SearchPromptsRequestTypeDef",
    "SearchPromptsResponseTypeDef",
    "SearchQueuesRequestPaginateTypeDef",
    "SearchQueuesRequestTypeDef",
    "SearchQueuesResponseTypeDef",
    "SearchQuickConnectsRequestPaginateTypeDef",
    "SearchQuickConnectsRequestTypeDef",
    "SearchQuickConnectsResponseTypeDef",
    "SearchResourceTagsRequestPaginateTypeDef",
    "SearchResourceTagsRequestTypeDef",
    "SearchResourceTagsResponseTypeDef",
    "SearchRoutingProfilesRequestPaginateTypeDef",
    "SearchRoutingProfilesRequestTypeDef",
    "SearchRoutingProfilesResponseTypeDef",
    "SearchRulesRequestPaginateTypeDef",
    "SearchRulesRequestTypeDef",
    "SearchRulesResponseTypeDef",
    "SearchSecurityProfilesRequestPaginateTypeDef",
    "SearchSecurityProfilesRequestTypeDef",
    "SearchSecurityProfilesResponseTypeDef",
    "SearchTaskTemplatesRequestPaginateTypeDef",
    "SearchTaskTemplatesRequestTypeDef",
    "SearchTaskTemplatesResponseTypeDef",
    "SearchTestCasesRequestPaginateTypeDef",
    "SearchTestCasesRequestTypeDef",
    "SearchTestCasesResponseTypeDef",
    "SearchUserHierarchyGroupsRequestPaginateTypeDef",
    "SearchUserHierarchyGroupsRequestTypeDef",
    "SearchUserHierarchyGroupsResponseTypeDef",
    "SearchUsersRequestPaginateTypeDef",
    "SearchUsersRequestTypeDef",
    "SearchUsersResponseTypeDef",
    "SearchViewsRequestPaginateTypeDef",
    "SearchViewsRequestTypeDef",
    "SearchViewsResponseTypeDef",
    "SearchVocabulariesRequestPaginateTypeDef",
    "SearchVocabulariesRequestTypeDef",
    "SearchVocabulariesResponseTypeDef",
    "SearchWorkspaceAssociationsRequestPaginateTypeDef",
    "SearchWorkspaceAssociationsRequestTypeDef",
    "SearchWorkspaceAssociationsResponseTypeDef",
    "SearchWorkspacesRequestPaginateTypeDef",
    "SearchWorkspacesRequestTypeDef",
    "SearchWorkspacesResponseTypeDef",
    "SearchableAgentCriteriaStepTypeDef",
    "SearchableContactAttributesCriteriaTypeDef",
    "SearchableContactAttributesTypeDef",
    "SearchableRoutingCriteriaStepTypeDef",
    "SearchableRoutingCriteriaTypeDef",
    "SearchableSegmentAttributesCriteriaTypeDef",
    "SearchableSegmentAttributesTypeDef",
    "SecurityKeyTypeDef",
    "SecurityProfileItemTypeDef",
    "SecurityProfileSearchCriteriaPaginatorTypeDef",
    "SecurityProfileSearchCriteriaTypeDef",
    "SecurityProfileSearchSummaryTypeDef",
    "SecurityProfileSummaryTypeDef",
    "SecurityProfileTypeDef",
    "SecurityProfilesSearchFilterTypeDef",
    "SegmentAttributeValueOutputTypeDef",
    "SegmentAttributeValuePaginatorTypeDef",
    "SegmentAttributeValueTypeDef",
    "SegmentAttributeValueUnionTypeDef",
    "SendChatIntegrationEventRequestTypeDef",
    "SendChatIntegrationEventResponseTypeDef",
    "SendInAppNotificationActionDefinitionOutputTypeDef",
    "SendInAppNotificationActionDefinitionTypeDef",
    "SendInAppNotificationActionDefinitionUnionTypeDef",
    "SendNotificationActionDefinitionOutputTypeDef",
    "SendNotificationActionDefinitionTypeDef",
    "SendNotificationActionDefinitionUnionTypeDef",
    "SendOutboundEmailRequestTypeDef",
    "SendOutboundWebNotificationRequestTypeDef",
    "SentimentConfigurationTypeDef",
    "SignInConfigOutputTypeDef",
    "SignInConfigTypeDef",
    "SignInConfigUnionTypeDef",
    "SignInDistributionTypeDef",
    "SingleEventSelectionTypeDef",
    "SingleSelectQuestionAutomationRuleOutputTypeDef",
    "SingleSelectQuestionAutomationRuleTypeDef",
    "SingleSelectQuestionAutomationRuleUnionTypeDef",
    "SingleSelectQuestionRuleCategoryAutomationTypeDef",
    "SortTypeDef",
    "SourceCampaignTypeDef",
    "StartAssistantContactRequestTypeDef",
    "StartAssistantContactResponseTypeDef",
    "StartAttachedFileUploadRequestTypeDef",
    "StartAttachedFileUploadResponseTypeDef",
    "StartChatContactRequestTypeDef",
    "StartChatContactResponseTypeDef",
    "StartContactConversationalAnalyticsJobRequestTypeDef",
    "StartContactConversationalAnalyticsJobResponseTypeDef",
    "StartContactEvaluationRequestTypeDef",
    "StartContactEvaluationResponseTypeDef",
    "StartContactMediaProcessingRequestTypeDef",
    "StartContactRecordingRequestTypeDef",
    "StartContactStreamingRequestTypeDef",
    "StartContactStreamingResponseTypeDef",
    "StartEmailContactRequestTypeDef",
    "StartEmailContactResponseTypeDef",
    "StartEvaluationFormValidationRequestTypeDef",
    "StartEvaluationFormValidationResponseTypeDef",
    "StartOutboundChatContactRequestTypeDef",
    "StartOutboundChatContactResponseTypeDef",
    "StartOutboundEmailContactRequestTypeDef",
    "StartOutboundEmailContactResponseTypeDef",
    "StartOutboundVoiceContactRequestTypeDef",
    "StartOutboundVoiceContactResponseTypeDef",
    "StartScreenSharingRequestTypeDef",
    "StartTaskContactRequestTypeDef",
    "StartTaskContactResponseTypeDef",
    "StartTestCaseExecutionRequestTypeDef",
    "StartTestCaseExecutionResponseTypeDef",
    "StartWebRTCContactRequestTypeDef",
    "StartWebRTCContactResponseTypeDef",
    "StateTransitionTypeDef",
    "StepPaginatorTypeDef",
    "StepTypeDef",
    "StopContactMediaProcessingRequestTypeDef",
    "StopContactRecordingRequestTypeDef",
    "StopContactRequestTypeDef",
    "StopContactStreamingRequestTypeDef",
    "StopTestCaseExecutionRequestTypeDef",
    "StringConditionTypeDef",
    "StringReferenceTypeDef",
    "SubmitAutoEvaluationActionDefinitionOutputTypeDef",
    "SubmitAutoEvaluationActionDefinitionTypeDef",
    "SubmitAutoEvaluationActionDefinitionUnionTypeDef",
    "SubmitContactEvaluationRequestTypeDef",
    "SubmitContactEvaluationResponseTypeDef",
    "SuccessfulBatchAssociationSummaryTypeDef",
    "SuccessfulRequestTypeDef",
    "SummaryConfigurationTypeDef",
    "SuspendContactRecordingRequestTypeDef",
    "SyntheticCustomerConfigurationOutputTypeDef",
    "SyntheticCustomerConfigurationTypeDef",
    "SyntheticCustomerConfigurationUnionTypeDef",
    "SyntheticCustomerPersonaTypeDef",
    "SyntheticCustomerScenarioOutputTypeDef",
    "SyntheticCustomerScenarioTypeDef",
    "TagConditionTypeDef",
    "TagContactRequestTypeDef",
    "TagResourceRequestTypeDef",
    "TagSearchConditionTypeDef",
    "TagSetTypeDef",
    "TaskActionDefinitionOutputTypeDef",
    "TaskActionDefinitionTypeDef",
    "TaskActionDefinitionUnionTypeDef",
    "TaskAttachmentTypeDef",
    "TaskTemplateAttributeAndConditionTypeDef",
    "TaskTemplateAttributeFilterTypeDef",
    "TaskTemplateConstraintsOutputTypeDef",
    "TaskTemplateConstraintsTypeDef",
    "TaskTemplateConstraintsUnionTypeDef",
    "TaskTemplateContactHooksTypeDef",
    "TaskTemplateDefaultFieldValueTypeDef",
    "TaskTemplateDefaultsOutputTypeDef",
    "TaskTemplateDefaultsTypeDef",
    "TaskTemplateDefaultsUnionTypeDef",
    "TaskTemplateFieldIdentifierTypeDef",
    "TaskTemplateFieldOutputTypeDef",
    "TaskTemplateFieldTypeDef",
    "TaskTemplateFieldUnionTypeDef",
    "TaskTemplateInfoV2TypeDef",
    "TaskTemplateMetadataTypeDef",
    "TaskTemplateSearchCriteriaPaginatorTypeDef",
    "TaskTemplateSearchCriteriaTypeDef",
    "TaskTemplateSearchFilterTypeDef",
    "TaskTemplateSearchSummaryTypeDef",
    "TelephonyConfigOutputTypeDef",
    "TelephonyConfigTypeDef",
    "TelephonyConfigUnionTypeDef",
    "TemplateAttributesTypeDef",
    "TemplatedMessageConfigTypeDef",
    "TestCaseEntryPointOutputTypeDef",
    "TestCaseEntryPointTypeDef",
    "TestCaseEntryPointUnionTypeDef",
    "TestCaseExecutionTypeDef",
    "TestCaseSearchCriteriaPaginatorTypeDef",
    "TestCaseSearchCriteriaTypeDef",
    "TestCaseSearchFilterTypeDef",
    "TestCaseSummaryTypeDef",
    "TestCaseTypeDef",
    "ThresholdTypeDef",
    "ThresholdV2TypeDef",
    "TimestampTypeDef",
    "TrafficDistributionGroupSummaryTypeDef",
    "TrafficDistributionGroupTypeDef",
    "TrafficDistributionGroupUserSummaryTypeDef",
    "TranscriptCriteriaTypeDef",
    "TranscriptTypeDef",
    "TransferContactRequestTypeDef",
    "TransferContactResponseTypeDef",
    "UntagContactRequestTypeDef",
    "UntagResourceRequestTypeDef",
    "UpdateAgentStatusRequestTypeDef",
    "UpdateAnalyticsDashboardContentRequestTypeDef",
    "UpdateAnalyticsDashboardMetadataRequestTypeDef",
    "UpdateAnalyticsWidgetContentRequestTypeDef",
    "UpdateAnalyticsWidgetMetadataRequestTypeDef",
    "UpdateAttachedFilesConfigurationRequestTypeDef",
    "UpdateAttachedFilesConfigurationResponseTypeDef",
    "UpdateAuthenticationProfileRequestTypeDef",
    "UpdateCaseActionDefinitionOutputTypeDef",
    "UpdateCaseActionDefinitionTypeDef",
    "UpdateCaseActionDefinitionUnionTypeDef",
    "UpdateContactAttributesRequestTypeDef",
    "UpdateContactEvaluationRequestTypeDef",
    "UpdateContactEvaluationResponseTypeDef",
    "UpdateContactFlowAliasRequestTypeDef",
    "UpdateContactFlowContentRequestTypeDef",
    "UpdateContactFlowMetadataRequestTypeDef",
    "UpdateContactFlowModuleAliasRequestTypeDef",
    "UpdateContactFlowModuleContentRequestTypeDef",
    "UpdateContactFlowModuleMetadataRequestTypeDef",
    "UpdateContactFlowNameRequestTypeDef",
    "UpdateContactRequestTypeDef",
    "UpdateContactRoutingDataRequestTypeDef",
    "UpdateContactScheduleRequestTypeDef",
    "UpdateContactTaskTemplateRequestTypeDef",
    "UpdateCrossRegionRoutingRequestTypeDef",
    "UpdateDataTableAttributeRequestTypeDef",
    "UpdateDataTableAttributeResponseTypeDef",
    "UpdateDataTableMetadataRequestTypeDef",
    "UpdateDataTableMetadataResponseTypeDef",
    "UpdateDataTablePrimaryValuesRequestTypeDef",
    "UpdateDataTablePrimaryValuesResponseTypeDef",
    "UpdateEmailAddressMetadataRequestTypeDef",
    "UpdateEmailAddressMetadataResponseTypeDef",
    "UpdateEvaluationFormRequestTypeDef",
    "UpdateEvaluationFormResponseTypeDef",
    "UpdateExtractionDefinitionRequestTypeDef",
    "UpdateHoursOfOperationOverrideRequestTypeDef",
    "UpdateHoursOfOperationRequestTypeDef",
    "UpdateInstanceAttributeRequestTypeDef",
    "UpdateInstanceStorageConfigRequestTypeDef",
    "UpdateMetricContentRequestTypeDef",
    "UpdateMetricMetadataRequestTypeDef",
    "UpdateNotificationContentRequestTypeDef",
    "UpdateOutboundEmailContactMessageRequestTypeDef",
    "UpdateOutboundEmailContactMessageResponseTypeDef",
    "UpdateOutboundEmailContentTypeDef",
    "UpdateOutboundRawMessageTypeDef",
    "UpdateParticipantAuthenticationRequestTypeDef",
    "UpdateParticipantRoleConfigChannelInfoTypeDef",
    "UpdateParticipantRoleConfigRequestTypeDef",
    "UpdatePhoneNumberMetadataRequestTypeDef",
    "UpdatePhoneNumberRequestTypeDef",
    "UpdatePhoneNumberResponseTypeDef",
    "UpdatePredefinedAttributeRequestTypeDef",
    "UpdatePromptRequestTypeDef",
    "UpdatePromptResponseTypeDef",
    "UpdateQueueHoursOfOperationRequestTypeDef",
    "UpdateQueueMaxContactsRequestTypeDef",
    "UpdateQueueNameRequestTypeDef",
    "UpdateQueueOutboundCallerConfigRequestTypeDef",
    "UpdateQueueOutboundEmailConfigRequestTypeDef",
    "UpdateQueueStatusRequestTypeDef",
    "UpdateQuickConnectConfigRequestTypeDef",
    "UpdateQuickConnectNameRequestTypeDef",
    "UpdateRoutingProfileAgentAvailabilityTimerRequestTypeDef",
    "UpdateRoutingProfileConcurrencyRequestTypeDef",
    "UpdateRoutingProfileDefaultOutboundQueueRequestTypeDef",
    "UpdateRoutingProfileNameRequestTypeDef",
    "UpdateRoutingProfileQueuesRequestTypeDef",
    "UpdateRuleRequestTypeDef",
    "UpdateSecurityProfileRequestTypeDef",
    "UpdateTaskTemplateRequestTypeDef",
    "UpdateTaskTemplateResponseTypeDef",
    "UpdateTestCaseRequestTypeDef",
    "UpdateTrafficDistributionRequestTypeDef",
    "UpdateUserConfigRequestTypeDef",
    "UpdateUserHierarchyGroupNameRequestTypeDef",
    "UpdateUserHierarchyRequestTypeDef",
    "UpdateUserHierarchyStructureRequestTypeDef",
    "UpdateUserIdentityInfoRequestTypeDef",
    "UpdateUserNotificationStatusRequestTypeDef",
    "UpdateUserPhoneConfigRequestTypeDef",
    "UpdateUserProficienciesRequestTypeDef",
    "UpdateUserRoutingProfileRequestTypeDef",
    "UpdateUserSecurityProfilesRequestTypeDef",
    "UpdateViewContentRequestTypeDef",
    "UpdateViewContentResponseTypeDef",
    "UpdateViewMetadataRequestTypeDef",
    "UpdateWorkspaceMetadataRequestTypeDef",
    "UpdateWorkspacePageRequestTypeDef",
    "UpdateWorkspaceThemeRequestTypeDef",
    "UpdateWorkspaceVisibilityRequestTypeDef",
    "UploadUrlMetadataTypeDef",
    "UrlReferenceTypeDef",
    "UseCaseTypeDef",
    "UserDataFiltersTypeDef",
    "UserDataTypeDef",
    "UserHierarchyGroupSearchCriteriaPaginatorTypeDef",
    "UserHierarchyGroupSearchCriteriaTypeDef",
    "UserHierarchyGroupSearchFilterTypeDef",
    "UserIdentityInfoLiteTypeDef",
    "UserIdentityInfoTypeDef",
    "UserInfoTypeDef",
    "UserNotificationSummaryTypeDef",
    "UserPhoneConfigTypeDef",
    "UserProficiencyDisassociateTypeDef",
    "UserProficiencyTypeDef",
    "UserQuickConnectConfigTypeDef",
    "UserReferenceTypeDef",
    "UserSearchCriteriaPaginatorTypeDef",
    "UserSearchCriteriaTypeDef",
    "UserSearchFilterTypeDef",
    "UserSearchSummaryTypeDef",
    "UserSummaryTypeDef",
    "UserTypeDef",
    "ValidationEnumOutputTypeDef",
    "ValidationEnumTypeDef",
    "ValidationOutputTypeDef",
    "ValidationTypeDef",
    "ValidationUnionTypeDef",
    "ViewContentTypeDef",
    "ViewInputContentTypeDef",
    "ViewSearchCriteriaPaginatorTypeDef",
    "ViewSearchCriteriaTypeDef",
    "ViewSearchFilterTypeDef",
    "ViewSummaryTypeDef",
    "ViewTypeDef",
    "ViewVersionSummaryTypeDef",
    "VocabularySummaryTypeDef",
    "VocabularyTypeDef",
    "VoiceCallEntryPointParametersOutputTypeDef",
    "VoiceCallEntryPointParametersTypeDef",
    "VoiceEnhancementConfigTypeDef",
    "VoiceRecordingConfigurationTypeDef",
    "VoicemailAnalysisReferenceTypeDef",
    "VoicemailInfoTypeDef",
    "VoicemailRecordingReferenceTypeDef",
    "WebNotificationContentTypeDef",
    "WebNotificationSourceTypeDef",
    "WebsocketTypeDef",
    "WidgetDestinationTypeDef",
    "WisdomInfoTypeDef",
    "WorkloadTypeConcurrencyTypeDef",
    "WorkspaceAssociationSearchCriteriaPaginatorTypeDef",
    "WorkspaceAssociationSearchCriteriaTypeDef",
    "WorkspaceAssociationSearchFilterTypeDef",
    "WorkspaceAssociationSearchSummaryTypeDef",
    "WorkspacePageTypeDef",
    "WorkspaceSearchCriteriaPaginatorTypeDef",
    "WorkspaceSearchCriteriaTypeDef",
    "WorkspaceSearchFilterTypeDef",
    "WorkspaceSearchSummaryTypeDef",
    "WorkspaceSummaryTypeDef",
    "WorkspaceThemeConfigTypeDef",
    "WorkspaceThemeImagesTypeDef",
    "WorkspaceThemePaletteTypeDef",
    "WorkspaceThemeTypeDef",
    "WorkspaceThemeTypographyTypeDef",
    "WorkspaceTypeDef",
)

AIAgentTypeDef = TypedDict(
    "AIAgentTypeDef",
    {
        "Arn": NotRequired[str],
        "Type": NotRequired[Literal["THIRD_PARTY"]],
    },
)


class ActionSummaryTypeDef(TypedDict):
    ActionType: ActionTypeType


class ActivateEvaluationFormRequestTypeDef(TypedDict):
    InstanceId: str
    EvaluationFormId: str
    EvaluationFormVersion: int


class ResponseMetadataTypeDef(TypedDict):
    RequestId: str
    HTTPStatusCode: int
    HTTPHeaders: dict[str, str]
    RetryAttempts: int
    HostId: NotRequired[str]


class EmailRecipientTypeDef(TypedDict):
    Address: NotRequired[str]
    DisplayName: NotRequired[str]


class AfterContactWorkConfigTypeDef(TypedDict):
    AfterContactWorkMode: NotRequired[AfterContactWorkModeType]
    AfterContactWorkTimeLimit: NotRequired[int]


class DistributionTypeDef(TypedDict):
    Region: str
    Percentage: int


class AgentContactHandlingConfigTypeDef(TypedDict):
    AfterContactWorkHandling: NotRequired[AfterContactWorkHandlingType]


class QueueReferenceTypeDef(TypedDict):
    Id: NotRequired[str]
    Arn: NotRequired[str]


class AgentHierarchyGroupTypeDef(TypedDict):
    Arn: NotRequired[str]


class AgentHierarchyGroupsTypeDef(TypedDict):
    L1Ids: NotRequired[Sequence[str]]
    L2Ids: NotRequired[Sequence[str]]
    L3Ids: NotRequired[Sequence[str]]
    L4Ids: NotRequired[Sequence[str]]
    L5Ids: NotRequired[Sequence[str]]


class DeviceInfoTypeDef(TypedDict):
    PlatformName: NotRequired[str]
    PlatformVersion: NotRequired[str]
    OperatingSystem: NotRequired[str]


class ParticipantCapabilitiesTypeDef(TypedDict):
    Video: NotRequired[Literal["SEND"]]
    ScreenShare: NotRequired[Literal["SEND"]]


class StateTransitionTypeDef(TypedDict):
    State: NotRequired[ParticipantStateType]
    StateStartTimestamp: NotRequired[datetime]
    StateEndTimestamp: NotRequired[datetime]


class AudioQualityMetricsInfoTypeDef(TypedDict):
    QualityScore: NotRequired[float]
    PotentialQualityIssues: NotRequired[list[str]]


class AgentStatusIdentifierTypeDef(TypedDict):
    Arn: NotRequired[str]
    Id: NotRequired[str]


class AgentStatusReferenceTypeDef(TypedDict):
    StatusStartTimestamp: NotRequired[datetime]
    StatusArn: NotRequired[str]
    StatusName: NotRequired[str]


StringConditionTypeDef = TypedDict(
    "StringConditionTypeDef",
    {
        "FieldName": NotRequired[str],
        "Value": NotRequired[str],
        "ComparisonType": NotRequired[StringComparisonTypeType],
    },
)
AgentStatusSummaryTypeDef = TypedDict(
    "AgentStatusSummaryTypeDef",
    {
        "Id": NotRequired[str],
        "Arn": NotRequired[str],
        "Name": NotRequired[str],
        "Type": NotRequired[AgentStatusTypeType],
        "LastModifiedTime": NotRequired[datetime],
        "LastModifiedRegion": NotRequired[str],
    },
)
AgentStatusTypeDef = TypedDict(
    "AgentStatusTypeDef",
    {
        "AgentStatusARN": NotRequired[str],
        "AgentStatusId": NotRequired[str],
        "Name": NotRequired[str],
        "Description": NotRequired[str],
        "Type": NotRequired[AgentStatusTypeType],
        "DisplayOrder": NotRequired[int],
        "State": NotRequired[AgentStatusStateType],
        "Tags": NotRequired[dict[str, str]],
        "LastModifiedTime": NotRequired[datetime],
        "LastModifiedRegion": NotRequired[str],
    },
)


class AgentsCriteriaOutputTypeDef(TypedDict):
    AgentIds: NotRequired[list[str]]


class AgentsCriteriaTypeDef(TypedDict):
    AgentIds: NotRequired[Sequence[str]]


class EventAggregateTypeDef(TypedDict):
    MetricName: str
    Alias: str
    Stat: str


class AiAgentInfoTypeDef(TypedDict):
    AiUseCase: NotRequired[AiUseCaseType]
    AiAgentVersionId: NotRequired[str]
    AiAgentEscalated: NotRequired[bool]


class AiAgentInputTypeDef(TypedDict):
    AiAgentId: str


class AiAgentSearchCriteriaTypeDef(TypedDict):
    Id: NotRequired[str]
    VersionNumber: NotRequired[int]
    AiAgentEscalated: NotRequired[bool]
    AiUseCase: NotRequired[AiUseCaseType]


class AliasConfigurationTypeDef(TypedDict):
    EmailAddressId: str


class AllowedExtensionTypeDef(TypedDict):
    Extension: str


class AnalyticsBooleanFilterConditionTypeDef(TypedDict):
    Key: str
    Comparison: AnalyticsBooleanConditionComparisonType


class LanguageConfigurationTypeDef(TypedDict):
    LanguageLocale: NotRequired[str]


class RedactionConfigurationTypeDef(TypedDict):
    Behavior: BehaviorType
    Policy: PolicyType
    Entities: NotRequired[Sequence[str]]
    MaskMode: NotRequired[MaskModeType]


class RulesConfigurationTypeDef(TypedDict):
    Behavior: NotRequired[BehaviorType]


class SentimentConfigurationTypeDef(TypedDict):
    Behavior: BehaviorType


class SummaryConfigurationTypeDef(TypedDict):
    SummaryModes: Sequence[SummaryModeType]


class AnalyticsFilterOptionTypeDef(TypedDict):
    Id: NotRequired[str]


class CreatedByInfoTypeDef(TypedDict):
    ConnectUserArn: NotRequired[str]
    AWSIdentityArn: NotRequired[str]


class AnalyticsWidgetGroupingTypeDef(TypedDict):
    Id: NotRequired[str]
    DisplayProperties: NotRequired[str]


class AnalyticsWidgetSortOrderTypeDef(TypedDict):
    MetricAlias: NotRequired[str]
    Direction: NotRequired[AnalyticsWidgetSortDirectionType]


DateTimeConditionTypeDef = TypedDict(
    "DateTimeConditionTypeDef",
    {
        "FieldName": NotRequired[str],
        "MinValue": NotRequired[str],
        "MaxValue": NotRequired[str],
        "ComparisonType": NotRequired[DateTimeComparisonTypeType],
    },
)
AnalyticsDashboardSummaryTypeDef = TypedDict(
    "AnalyticsDashboardSummaryTypeDef",
    {
        "Arn": str,
        "Id": str,
        "Name": str,
        "Status": AnalyticsDashboardStatusType,
        "Type": AnalyticsDashboardTypeType,
        "LastModifiedRegion": NotRequired[str],
        "LastModifiedTime": NotRequired[datetime],
    },
)


class AnalyticsDataAssociationResultTypeDef(TypedDict):
    DataSetId: NotRequired[str]
    TargetAccountId: NotRequired[str]
    ResourceShareId: NotRequired[str]
    ResourceShareArn: NotRequired[str]
    ResourceShareStatus: NotRequired[str]


class AnalyticsTimeRangeSegmentTypeDef(TypedDict):
    Start: str
    End: NotRequired[str]
    Timezone: NotRequired[str]


class AnalyticsDataSetsResultTypeDef(TypedDict):
    DataSetId: NotRequired[str]
    DataSetName: NotRequired[str]


class AnalyticsMetricFilterConditionOutputTypeDef(TypedDict):
    MetricAlias: str
    Comparison: AnalyticsMetricConditionComparisonType
    Values: NotRequired[list[float]]


class AnalyticsNumberFilterConditionOutputTypeDef(TypedDict):
    Key: str
    Comparison: AnalyticsNumberConditionComparisonType
    Values: list[float]
    FilterKeyType: NotRequired[str]
    Unit: NotRequired[AnalyticsWidgetUnitType]


class AnalyticsStringFilterConditionOutputTypeDef(TypedDict):
    Key: str
    Comparison: AnalyticsStringConditionComparisonType
    Values: NotRequired[list[str]]
    FilterKeyType: NotRequired[str]


class MetricFilterV2OutputTypeDef(TypedDict):
    MetricFilterKey: NotRequired[str]
    MetricFilterValues: NotRequired[list[str]]
    Negate: NotRequired[bool]


class MetricThresholdTypeDef(TypedDict):
    Comparison: MetricThresholdComparisonType
    ThresholdValue: float
    Unit: NotRequired[AnalyticsWidgetUnitType]


class AnalyticsMetricFilterConditionTypeDef(TypedDict):
    MetricAlias: str
    Comparison: AnalyticsMetricConditionComparisonType
    Values: NotRequired[Sequence[float]]


class AnalyticsNumberFilterConditionTypeDef(TypedDict):
    Key: str
    Comparison: AnalyticsNumberConditionComparisonType
    Values: Sequence[float]
    FilterKeyType: NotRequired[str]
    Unit: NotRequired[AnalyticsWidgetUnitType]


class AnalyticsStringFilterConditionTypeDef(TypedDict):
    Key: str
    Comparison: AnalyticsStringConditionComparisonType
    Values: NotRequired[Sequence[str]]
    FilterKeyType: NotRequired[str]


class AnalyticsTagFilterValueTypeDef(TypedDict):
    Key: str
    Value: str


class AnalyticsWidgetMetricOverridesTypeDef(TypedDict):
    Name: NotRequired[str]


AnalyticsWidgetSummaryTypeDef = TypedDict(
    "AnalyticsWidgetSummaryTypeDef",
    {
        "Arn": str,
        "Id": str,
        "Name": str,
        "Status": AnalyticsWidgetStatusType,
        "Type": AnalyticsWidgetTypeType,
        "LastModifiedRegion": NotRequired[str],
        "LastModifiedTime": NotRequired[datetime],
    },
)


class AnswerMachineDetectionConfigTypeDef(TypedDict):
    EnableAnswerMachineDetection: NotRequired[bool]
    AwaitAnswerMachinePrompt: NotRequired[bool]


ApplicationOutputTypeDef = TypedDict(
    "ApplicationOutputTypeDef",
    {
        "Namespace": NotRequired[str],
        "ApplicationPermissions": NotRequired[list[str]],
        "Type": NotRequired[ApplicationTypeType],
    },
)
ApplicationTypeDef = TypedDict(
    "ApplicationTypeDef",
    {
        "Namespace": NotRequired[str],
        "ApplicationPermissions": NotRequired[Sequence[str]],
        "Type": NotRequired[ApplicationTypeType],
    },
)


class ApproximateDriftedResourceCountTypeDef(TypedDict):
    Region: str
    Count: int
    Timestamp: datetime


class AssociateAnalyticsDataSetRequestTypeDef(TypedDict):
    InstanceId: str
    DataSetId: str
    TargetAccountId: NotRequired[str]


class AssociateApprovedOriginRequestTypeDef(TypedDict):
    InstanceId: str
    Origin: str
    ClientToken: NotRequired[str]


class LexBotTypeDef(TypedDict):
    Name: str
    LexRegion: str


class LexV2BotTypeDef(TypedDict):
    AliasArn: NotRequired[str]


class AssociateContactWithUserRequestTypeDef(TypedDict):
    InstanceId: str
    ContactId: str
    UserId: str


class AssociateDefaultVocabularyRequestTypeDef(TypedDict):
    InstanceId: str
    LanguageCode: VocabularyLanguageCodeType
    VocabularyId: NotRequired[str]


class AssociateFlowRequestTypeDef(TypedDict):
    InstanceId: str
    ResourceId: str
    FlowId: str
    ResourceType: FlowAssociationResourceTypeType


class ParentHoursOfOperationConfigTypeDef(TypedDict):
    HoursOfOperationId: NotRequired[str]


class AssociateLambdaFunctionRequestTypeDef(TypedDict):
    InstanceId: str
    FunctionArn: str
    ClientToken: NotRequired[str]


class AssociatePhoneNumberContactFlowRequestTypeDef(TypedDict):
    PhoneNumberId: str
    InstanceId: str
    ContactFlowId: str


class EmailAddressConfigTypeDef(TypedDict):
    EmailAddressId: str


class AssociateQueueQuickConnectsRequestTypeDef(TypedDict):
    InstanceId: str
    QueueId: str
    QuickConnectIds: Sequence[str]


class AssociateSecurityKeyRequestTypeDef(TypedDict):
    InstanceId: str
    Key: str
    ClientToken: NotRequired[str]


class SecurityProfileItemTypeDef(TypedDict):
    Id: NotRequired[str]


class AssociateTrafficDistributionGroupUserRequestTypeDef(TypedDict):
    TrafficDistributionGroupId: str
    UserId: str
    InstanceId: str


class UserProficiencyTypeDef(TypedDict):
    AttributeName: str
    AttributeValue: str
    Level: float


class AssociateWorkspaceRequestTypeDef(TypedDict):
    InstanceId: str
    WorkspaceId: str
    ResourceArns: Sequence[str]


class FailedBatchAssociationSummaryTypeDef(TypedDict):
    ResourceArn: NotRequired[str]
    ErrorCode: NotRequired[str]
    ErrorMessage: NotRequired[str]


class SuccessfulBatchAssociationSummaryTypeDef(TypedDict):
    ResourceArn: NotRequired[str]


class AssociatedContactSummaryTypeDef(TypedDict):
    ContactId: NotRequired[str]
    ContactArn: NotRequired[str]
    InitiationTimestamp: NotRequired[datetime]
    DisconnectTimestamp: NotRequired[datetime]
    InitialContactId: NotRequired[str]
    PreviousContactId: NotRequired[str]
    RelatedContactId: NotRequired[str]
    InitiationMethod: NotRequired[ContactInitiationMethodType]
    Channel: NotRequired[ChannelType]


class AttachedFileErrorTypeDef(TypedDict):
    ErrorCode: NotRequired[str]
    ErrorMessage: NotRequired[str]
    FileId: NotRequired[str]


class AttachmentReferenceTypeDef(TypedDict):
    Name: NotRequired[str]
    Value: NotRequired[str]
    Status: NotRequired[ReferenceStatusType]
    Arn: NotRequired[str]


class AttendeeTypeDef(TypedDict):
    AttendeeId: NotRequired[str]
    JoinToken: NotRequired[str]


class HierarchyGroupConditionTypeDef(TypedDict):
    Value: NotRequired[str]
    HierarchyGroupMatchType: NotRequired[HierarchyGroupMatchTypeType]


class TagConditionTypeDef(TypedDict):
    TagKey: NotRequired[str]
    TagValue: NotRequired[str]


class RangeTypeDef(TypedDict):
    MinProficiencyLevel: NotRequired[float]
    MaxProficiencyLevel: NotRequired[float]


class AttributeTypeDef(TypedDict):
    AttributeType: NotRequired[InstanceAttributeTypeType]
    Value: NotRequired[str]


class AudioFeaturesTypeDef(TypedDict):
    EchoReduction: NotRequired[MeetingFeatureStatusType]


class AuthScopeTypeDef(TypedDict):
    EntityType: Literal["CUSTOMER_PROFILE"]
    SecurityProfileIds: NotRequired[Sequence[str]]
    EntityId: NotRequired[str]
    DomainName: NotRequired[str]


class AuthenticationProfileSummaryTypeDef(TypedDict):
    Id: NotRequired[str]
    Arn: NotRequired[str]
    Name: NotRequired[str]
    IsDefault: NotRequired[bool]
    LastModifiedTime: NotRequired[datetime]
    LastModifiedRegion: NotRequired[str]


class AuthenticationProfileTypeDef(TypedDict):
    Id: NotRequired[str]
    Arn: NotRequired[str]
    Name: NotRequired[str]
    Description: NotRequired[str]
    AllowedIps: NotRequired[list[str]]
    BlockedIps: NotRequired[list[str]]
    IsDefault: NotRequired[bool]
    CreatedTime: NotRequired[datetime]
    LastModifiedTime: NotRequired[datetime]
    LastModifiedRegion: NotRequired[str]
    PeriodicSessionDuration: NotRequired[int]
    MaxSessionDuration: NotRequired[int]
    SessionInactivityDuration: NotRequired[int]
    SessionInactivityHandlingEnabled: NotRequired[bool]


class AutoAcceptConfigTypeDef(TypedDict):
    Channel: ChannelType
    AutoAccept: bool
    AgentFirstCallbackAutoAccept: NotRequired[bool]


class AutoEvaluationConfigurationTypeDef(TypedDict):
    Enabled: bool


class AutoEvaluationDetailsTypeDef(TypedDict):
    AutoEvaluationEnabled: bool
    AutoEvaluationStatus: NotRequired[AutoEvaluationStatusType]


class AutoEvaluationParticipantSelectionOutputTypeDef(TypedDict):
    ParticipantType: AutoEvaluationParticipantTypeType
    SelectionMode: AutoEvaluationParticipantSelectionModeType
    ParticipantIdentifiers: NotRequired[list[str]]


class AutoEvaluationParticipantSelectionTypeDef(TypedDict):
    ParticipantType: AutoEvaluationParticipantTypeType
    SelectionMode: AutoEvaluationParticipantSelectionModeType
    ParticipantIdentifiers: NotRequired[Sequence[str]]


class AutomaticFailConfigurationTypeDef(TypedDict):
    TargetSection: NotRequired[str]


AvailableFilterTypeDef = TypedDict(
    "AvailableFilterTypeDef",
    {
        "Id": NotRequired[str],
        "Type": NotRequired[AvailableFilterTypeType],
    },
)


class AvailableNumberSummaryTypeDef(TypedDict):
    PhoneNumber: NotRequired[str]
    PhoneNumberCountryCode: NotRequired[PhoneNumberCountryCodeType]
    PhoneNumberType: NotRequired[PhoneNumberTypeType]


class BatchAssociateAnalyticsDataSetRequestTypeDef(TypedDict):
    InstanceId: str
    DataSetIds: Sequence[str]
    TargetAccountId: NotRequired[str]


class ErrorResultTypeDef(TypedDict):
    ErrorCode: NotRequired[str]
    ErrorMessage: NotRequired[str]


class PrimaryValueTypeDef(TypedDict):
    AttributeName: str
    Value: str


class DataTableLockVersionTypeDef(TypedDict):
    DataTable: NotRequired[str]
    Attribute: NotRequired[str]
    PrimaryValues: NotRequired[str]
    Value: NotRequired[str]


class PrimaryValueResponseTypeDef(TypedDict):
    AttributeName: NotRequired[str]
    AttributeId: NotRequired[str]
    Value: NotRequired[str]


class BatchDisassociateAnalyticsDataSetRequestTypeDef(TypedDict):
    InstanceId: str
    DataSetIds: Sequence[str]
    TargetAccountId: NotRequired[str]


class BatchGetAttachedFileMetadataRequestTypeDef(TypedDict):
    FileIds: Sequence[str]
    InstanceId: str
    AssociatedResourceArn: str


class BatchGetFlowAssociationRequestTypeDef(TypedDict):
    InstanceId: str
    ResourceIds: Sequence[str]
    ResourceType: NotRequired[ListFlowAssociationResourceTypeType]


class FlowAssociationSummaryTypeDef(TypedDict):
    ResourceId: NotRequired[str]
    FlowId: NotRequired[str]
    ResourceType: NotRequired[ListFlowAssociationResourceTypeType]


class FailedRequestTypeDef(TypedDict):
    RequestIdentifier: NotRequired[str]
    FailureReasonCode: NotRequired[FailureReasonCodeType]
    FailureReasonMessage: NotRequired[str]


class SuccessfulRequestTypeDef(TypedDict):
    RequestIdentifier: NotRequired[str]
    ContactId: NotRequired[str]


BooleanConditionTypeDef = TypedDict(
    "BooleanConditionTypeDef",
    {
        "FieldName": NotRequired[str],
        "ComparisonType": NotRequired[BooleanComparisonTypeType],
    },
)


class CampaignTypeDef(TypedDict):
    CampaignId: NotRequired[str]


class CaseEntryTypeDef(TypedDict):
    CaseId: NotRequired[str]
    CaseReferenceNumber: NotRequired[str]
    CaseReferenceId: NotRequired[str]


class FieldValueUnionOutputTypeDef(TypedDict):
    BooleanValue: NotRequired[bool]
    DoubleValue: NotRequired[float]
    EmptyValue: NotRequired[dict[str, Any]]
    StringValue: NotRequired[str]


class ChannelsDistributionTypeDef(TypedDict):
    Region: str
    Enabled: bool


class ChatContactMetricsTypeDef(TypedDict):
    MultiParty: NotRequired[bool]
    TotalMessages: NotRequired[int]
    TotalBotMessages: NotRequired[int]
    TotalBotMessageLengthInChars: NotRequired[int]
    ConversationCloseTimeInMillis: NotRequired[int]
    ConversationTurnCount: NotRequired[int]
    AgentFirstResponseTimestamp: NotRequired[datetime]
    AgentFirstResponseTimeInMillis: NotRequired[int]


class ChatEntryPointParametersTypeDef(TypedDict):
    FlowId: NotRequired[str]


ChatEventTypeDef = TypedDict(
    "ChatEventTypeDef",
    {
        "Type": ChatEventTypeType,
        "ContentType": NotRequired[str],
        "Content": NotRequired[str],
    },
)


class ChatMessageTypeDef(TypedDict):
    ContentType: str
    Content: str


class ParticipantMetricsTypeDef(TypedDict):
    ParticipantId: NotRequired[str]
    ParticipantType: NotRequired[ParticipantTypeType]
    ConversationAbandon: NotRequired[bool]
    MessagesSent: NotRequired[int]
    NumResponses: NotRequired[int]
    MessageLengthInChars: NotRequired[int]
    TotalResponseTimeInMillis: NotRequired[int]
    MaxResponseTimeInMillis: NotRequired[int]
    LastMessageTimestamp: NotRequired[datetime]


class ChatStreamingConfigurationTypeDef(TypedDict):
    StreamingEndpointArn: str


class ClaimPhoneNumberRequestTypeDef(TypedDict):
    PhoneNumber: str
    TargetArn: NotRequired[str]
    InstanceId: NotRequired[str]
    PhoneNumberDescription: NotRequired[str]
    Tags: NotRequired[Mapping[str, str]]
    ClientToken: NotRequired[str]


class PhoneNumberStatusTypeDef(TypedDict):
    Status: NotRequired[PhoneNumberWorkflowStatusType]
    Message: NotRequired[str]


class CompleteAttachedFileUploadRequestTypeDef(TypedDict):
    InstanceId: str
    FileId: str
    AssociatedResourceArn: str


NumberConditionTypeDef = TypedDict(
    "NumberConditionTypeDef",
    {
        "FieldName": NotRequired[str],
        "MinValue": NotRequired[int],
        "MaxValue": NotRequired[int],
        "ComparisonType": NotRequired[NumberComparisonTypeType],
    },
)


class ConnectionCredentialsTypeDef(TypedDict):
    ConnectionToken: NotRequired[str]
    Expiry: NotRequired[str]


class ContactAnalysisReferenceStateTypeDef(TypedDict):
    Status: NotRequired[str]
    StatusReason: NotRequired[str]


class ContactAnalysisReferenceTypeDef(TypedDict):
    Name: NotRequired[str]
    Value: NotRequired[str]
    Status: NotRequired[ReferenceStatusType]
    Arn: NotRequired[str]
    AnalyticsMode: NotRequired[AnalyticsModeType]
    IsRedacted: NotRequired[bool]


class ContactConfigurationTypeDef(TypedDict):
    ContactId: str
    ParticipantRole: NotRequired[ParticipantRoleType]
    IncludeRawMessage: NotRequired[bool]


EndpointTypeDef = TypedDict(
    "EndpointTypeDef",
    {
        "Type": NotRequired[EndpointTypeType],
        "Address": NotRequired[str],
    },
)


class ContactDetailsTypeDef(TypedDict):
    Name: NotRequired[str]
    Description: NotRequired[str]


class ContactEvaluationAttributeValueTypeDef(TypedDict):
    StringValue: NotRequired[str]


class ContactEvaluationTypeDef(TypedDict):
    FormId: NotRequired[str]
    EvaluationArn: NotRequired[str]
    Status: NotRequired[StatusType]
    StartTimestamp: NotRequired[datetime]
    EndTimestamp: NotRequired[datetime]
    DeleteTimestamp: NotRequired[datetime]
    ExportLocation: NotRequired[str]


class ContactFilterTypeDef(TypedDict):
    ContactStates: NotRequired[Sequence[ContactStateType]]


class ContactFlowAliasInfoTypeDef(TypedDict):
    ContactFlowId: NotRequired[str]
    ContactFlowArn: NotRequired[str]
    AliasId: NotRequired[str]
    Version: NotRequired[int]
    Name: NotRequired[str]
    Description: NotRequired[str]
    LastModifiedRegion: NotRequired[str]
    LastModifiedTime: NotRequired[datetime]


class ContactFlowAliasSummaryTypeDef(TypedDict):
    Arn: NotRequired[str]
    AliasId: NotRequired[str]
    Version: NotRequired[int]
    AliasName: NotRequired[str]
    AliasDescription: NotRequired[str]
    LastModifiedTime: NotRequired[datetime]
    LastModifiedRegion: NotRequired[str]


class ContactFlowTypeConditionTypeDef(TypedDict):
    ContactFlowType: NotRequired[ContactFlowTypeType]


class ContactFlowModuleAliasInfoTypeDef(TypedDict):
    ContactFlowModuleId: NotRequired[str]
    ContactFlowModuleArn: NotRequired[str]
    AliasId: NotRequired[str]
    Version: NotRequired[int]
    Name: NotRequired[str]
    Description: NotRequired[str]
    LastModifiedRegion: NotRequired[str]
    LastModifiedTime: NotRequired[datetime]


class ContactFlowModuleAliasSummaryTypeDef(TypedDict):
    Arn: NotRequired[str]
    AliasId: NotRequired[str]
    Version: NotRequired[int]
    AliasName: NotRequired[str]
    AliasDescription: NotRequired[str]
    LastModifiedTime: NotRequired[datetime]


class ContactFlowModuleSummaryTypeDef(TypedDict):
    Id: NotRequired[str]
    Arn: NotRequired[str]
    Name: NotRequired[str]
    State: NotRequired[ContactFlowModuleStateType]


class ExternalInvocationConfigurationTypeDef(TypedDict):
    Enabled: NotRequired[bool]


class ContactFlowModuleVersionSummaryTypeDef(TypedDict):
    Arn: NotRequired[str]
    VersionDescription: NotRequired[str]
    Version: NotRequired[int]


class ContactFlowSummaryTypeDef(TypedDict):
    Id: NotRequired[str]
    Arn: NotRequired[str]
    Name: NotRequired[str]
    ContactFlowType: NotRequired[ContactFlowTypeType]
    ContactFlowState: NotRequired[ContactFlowStateType]
    ContactFlowStatus: NotRequired[ContactFlowStatusType]


ContactFlowTypeDef = TypedDict(
    "ContactFlowTypeDef",
    {
        "Arn": NotRequired[str],
        "Id": NotRequired[str],
        "Name": NotRequired[str],
        "Type": NotRequired[ContactFlowTypeType],
        "State": NotRequired[ContactFlowStateType],
        "Status": NotRequired[ContactFlowStatusType],
        "Description": NotRequired[str],
        "Content": NotRequired[str],
        "Tags": NotRequired[dict[str, str]],
        "FlowContentSha256": NotRequired[str],
        "Version": NotRequired[int],
        "VersionDescription": NotRequired[str],
        "LastModifiedTime": NotRequired[datetime],
        "LastModifiedRegion": NotRequired[str],
    },
)


class ContactFlowVersionSummaryTypeDef(TypedDict):
    Arn: NotRequired[str]
    VersionDescription: NotRequired[str]
    Version: NotRequired[int]
    LastModifiedTime: NotRequired[datetime]
    LastModifiedRegion: NotRequired[str]


class ContactLensChannelConfigurationTypeDef(TypedDict):
    AnalyticsModes: NotRequired[list[str]]


class ContactLensRedactionConfigurationTypeDef(TypedDict):
    Behavior: NotRequired[str]
    Policy: NotRequired[str]
    Entities: NotRequired[list[str]]
    MaskMode: NotRequired[str]


class ContactLensSentimentConfigurationTypeDef(TypedDict):
    Behavior: NotRequired[str]


class ContactLensSummaryConfigurationTypeDef(TypedDict):
    SummaryModes: NotRequired[list[str]]


class ContactMetricInfoTypeDef(TypedDict):
    Name: ContactMetricNameType


class ContactMetricValueTypeDef(TypedDict):
    Number: NotRequired[float]


class ContactSearchSummaryAgentInfoTypeDef(TypedDict):
    Id: NotRequired[str]
    ConnectedToAgentTimestamp: NotRequired[datetime]


class ContactSearchSummaryAiAgentInfoTypeDef(TypedDict):
    AiAgentVersionId: NotRequired[str]
    AiAgentEscalated: NotRequired[bool]
    AiUseCase: NotRequired[AiUseCaseType]


class ContactSearchSummaryQueueInfoTypeDef(TypedDict):
    Id: NotRequired[str]
    EnqueueTimestamp: NotRequired[datetime]


class GlobalResiliencyMetadataTypeDef(TypedDict):
    ActiveRegion: NotRequired[str]
    OriginRegion: NotRequired[str]
    TrafficDistributionGroupId: NotRequired[str]


class SegmentAttributeValuePaginatorTypeDef(TypedDict):
    ValueString: NotRequired[str]
    ValueMap: NotRequired[dict[str, dict[str, Any]]]
    ValueInteger: NotRequired[int]
    ValueList: NotRequired[list[dict[str, Any]]]
    ValueArn: NotRequired[str]


class SegmentAttributeValueOutputTypeDef(TypedDict):
    ValueString: NotRequired[str]
    ValueMap: NotRequired[dict[str, dict[str, Any]]]
    ValueInteger: NotRequired[int]
    ValueList: NotRequired[list[dict[str, Any]]]
    ValueArn: NotRequired[str]


class CustomerVoiceActivityTypeDef(TypedDict):
    GreetingStartTimestamp: NotRequired[datetime]
    GreetingEndTimestamp: NotRequired[datetime]


class DisconnectDetailsTypeDef(TypedDict):
    PotentialDisconnectIssue: NotRequired[str]


EndpointInfoTypeDef = TypedDict(
    "EndpointInfoTypeDef",
    {
        "Type": NotRequired[EndpointTypeType],
        "Address": NotRequired[str],
        "DisplayName": NotRequired[str],
    },
)


class QueueInfoTypeDef(TypedDict):
    Id: NotRequired[str]
    EnqueueTimestamp: NotRequired[datetime]


class RecordingInfoTypeDef(TypedDict):
    StorageType: NotRequired[StorageTypeType]
    Location: NotRequired[str]
    MediaStreamType: NotRequired[MediaStreamTypeType]
    ParticipantType: NotRequired[ParticipantTypeType]
    FragmentStartNumber: NotRequired[str]
    FragmentStopNumber: NotRequired[str]
    StartTimestamp: NotRequired[datetime]
    StopTimestamp: NotRequired[datetime]
    Status: NotRequired[RecordingStatusType]
    DeletionReason: NotRequired[str]
    UnprocessedTranscriptLocation: NotRequired[str]


class TaskTemplateInfoV2TypeDef(TypedDict):
    Arn: NotRequired[str]
    Name: NotRequired[str]


class VoicemailInfoTypeDef(TypedDict):
    NumberOfVoicemails: NotRequired[int]


class RecommenderConfigTypeDef(TypedDict):
    DomainName: str
    RecommenderName: str
    Context: NotRequired[Mapping[str, str]]


class CreateAgentStatusRequestTypeDef(TypedDict):
    InstanceId: str
    Name: str
    State: AgentStatusStateType
    Description: NotRequired[str]
    DisplayOrder: NotRequired[int]
    Tags: NotRequired[Mapping[str, str]]


class CreateAttachedFileRequestTypeDef(TypedDict):
    InstanceId: str
    FileUseCaseType: FileUseCaseTypeType
    FileSourceUri: str
    AssociatedResourceArn: str
    ClientToken: NotRequired[str]
    Tags: NotRequired[Mapping[str, str]]


class CreateContactFlowAliasRequestTypeDef(TypedDict):
    InstanceId: str
    ContactFlowId: str
    ContactFlowVersion: int
    AliasName: str
    Description: NotRequired[str]


class CreateContactFlowModuleAliasRequestTypeDef(TypedDict):
    InstanceId: str
    ContactFlowModuleId: str
    ContactFlowModuleVersion: int
    AliasName: str
    Description: NotRequired[str]


class CreateContactFlowModuleVersionRequestTypeDef(TypedDict):
    InstanceId: str
    ContactFlowModuleId: str
    Description: NotRequired[str]
    FlowModuleContentSha256: NotRequired[str]


CreateContactFlowRequestTypeDef = TypedDict(
    "CreateContactFlowRequestTypeDef",
    {
        "InstanceId": str,
        "Name": str,
        "Type": ContactFlowTypeType,
        "Content": str,
        "Description": NotRequired[str],
        "Status": NotRequired[ContactFlowStatusType],
        "Tags": NotRequired[Mapping[str, str]],
    },
)
TimestampTypeDef = Union[datetime, str]
ReferenceTypeDef = TypedDict(
    "ReferenceTypeDef",
    {
        "Type": ReferenceTypeType,
        "Value": NotRequired[str],
        "Status": NotRequired[ReferenceStatusType],
        "Arn": NotRequired[str],
        "StatusReason": NotRequired[str],
    },
)


class UserInfoTypeDef(TypedDict):
    UserId: NotRequired[str]


class CreateDataTableRequestTypeDef(TypedDict):
    InstanceId: str
    Name: str
    TimeZone: str
    ValueLockLevel: DataTableLockLevelType
    Status: Literal["PUBLISHED"]
    Description: NotRequired[str]
    Tags: NotRequired[Mapping[str, str]]


class CreateEmailAddressRequestTypeDef(TypedDict):
    InstanceId: str
    EmailAddress: str
    Description: NotRequired[str]
    DisplayName: NotRequired[str]
    Tags: NotRequired[Mapping[str, str]]
    ClientToken: NotRequired[str]


class EvaluationFormAutoEvaluationConfigurationTypeDef(TypedDict):
    Enabled: bool


class EvaluationFormLanguageConfigurationTypeDef(TypedDict):
    FormLanguage: NotRequired[EvaluationFormLanguageCodeType]


class EvaluationFormTargetConfigurationTypeDef(TypedDict):
    ContactInteractionType: ContactInteractionTypeType
    AutomatedParticipantRole: NotRequired[EvaluationFormAutomatedParticipantRoleType]


class ExtractionDefinitionDisplayTypeDef(TypedDict):
    Label: NotRequired[str]


class CreateInstanceRequestTypeDef(TypedDict):
    IdentityManagementType: DirectoryTypeType
    InboundCallsEnabled: bool
    OutboundCallsEnabled: bool
    ClientToken: NotRequired[str]
    InstanceAlias: NotRequired[str]
    DirectoryId: NotRequired[str]
    Tags: NotRequired[Mapping[str, str]]


class CreateIntegrationAssociationRequestTypeDef(TypedDict):
    InstanceId: str
    IntegrationType: IntegrationTypeType
    IntegrationArn: str
    SourceApplicationUrl: NotRequired[str]
    SourceApplicationName: NotRequired[str]
    SourceType: NotRequired[SourceTypeType]
    Tags: NotRequired[Mapping[str, str]]


class ParticipantTokenCredentialsTypeDef(TypedDict):
    ParticipantToken: NotRequired[str]
    Expiry: NotRequired[str]


class CreatePersistentContactAssociationRequestTypeDef(TypedDict):
    InstanceId: str
    InitialContactId: str
    RehydrationType: RehydrationTypeType
    SourceContactId: str
    ClientToken: NotRequired[str]


class InputPredefinedAttributeConfigurationTypeDef(TypedDict):
    EnableValueValidationOnAssociation: NotRequired[bool]


class CreatePromptRequestTypeDef(TypedDict):
    InstanceId: str
    Name: str
    S3Uri: str
    Description: NotRequired[str]
    Tags: NotRequired[Mapping[str, str]]


class OutboundCallerConfigTypeDef(TypedDict):
    OutboundCallerIdName: NotRequired[str]
    OutboundCallerIdNumberId: NotRequired[str]
    OutboundFlowId: NotRequired[str]


class OutboundEmailConfigTypeDef(TypedDict):
    OutboundEmailAddressId: NotRequired[str]


class RuleTriggerEventSourceTypeDef(TypedDict):
    EventSourceName: EventSourceNameType
    IntegrationAssociationId: NotRequired[str]


FlowModuleTypeDef = TypedDict(
    "FlowModuleTypeDef",
    {
        "Type": NotRequired[Literal["MCP"]],
        "FlowModuleId": NotRequired[str],
    },
)


class TaskTemplateContactHooksTypeDef(TypedDict):
    WrapUpFlowId: NotRequired[str]


class CreateTrafficDistributionGroupRequestTypeDef(TypedDict):
    Name: str
    InstanceId: str
    Description: NotRequired[str]
    ClientToken: NotRequired[str]
    Tags: NotRequired[Mapping[str, str]]


class CreateUseCaseRequestTypeDef(TypedDict):
    InstanceId: str
    IntegrationAssociationId: str
    UseCaseType: UseCaseTypeType
    Tags: NotRequired[Mapping[str, str]]


class CreateUserHierarchyGroupRequestTypeDef(TypedDict):
    Name: str
    InstanceId: str
    ParentGroupId: NotRequired[str]
    Tags: NotRequired[Mapping[str, str]]


class PersistentConnectionConfigTypeDef(TypedDict):
    Channel: ChannelType
    PersistentConnection: bool


class PhoneNumberConfigTypeDef(TypedDict):
    Channel: ChannelType
    PhoneType: PhoneTypeType
    PhoneNumber: NotRequired[str]


class UserIdentityInfoTypeDef(TypedDict):
    FirstName: NotRequired[str]
    LastName: NotRequired[str]
    Email: NotRequired[str]
    SecondaryEmail: NotRequired[str]
    Mobile: NotRequired[str]


class UserPhoneConfigTypeDef(TypedDict):
    PhoneType: NotRequired[PhoneTypeType]
    AutoAccept: NotRequired[bool]
    AfterContactWorkTimeLimit: NotRequired[int]
    DeskPhoneNumber: NotRequired[str]
    PersistentConnection: NotRequired[bool]


class VoiceEnhancementConfigTypeDef(TypedDict):
    Channel: ChannelType
    VoiceEnhancementMode: VoiceEnhancementModeType


class ViewInputContentTypeDef(TypedDict):
    Template: NotRequired[str]
    Actions: NotRequired[Sequence[str]]


class CreateViewVersionRequestTypeDef(TypedDict):
    InstanceId: str
    ViewId: str
    VersionDescription: NotRequired[str]
    ViewContentSha256: NotRequired[str]


class CreateVocabularyRequestTypeDef(TypedDict):
    InstanceId: str
    VocabularyName: str
    LanguageCode: VocabularyLanguageCodeType
    Content: str
    ClientToken: NotRequired[str]
    Tags: NotRequired[Mapping[str, str]]


class CreateWorkspacePageRequestTypeDef(TypedDict):
    InstanceId: str
    WorkspaceId: str
    ResourceArn: str
    Page: str
    Slug: NotRequired[str]
    InputData: NotRequired[str]


class CredentialsTypeDef(TypedDict):
    AccessToken: NotRequired[str]
    AccessTokenExpiration: NotRequired[datetime]
    RefreshToken: NotRequired[str]
    RefreshTokenExpiration: NotRequired[datetime]


CrossChannelBehaviorTypeDef = TypedDict(
    "CrossChannelBehaviorTypeDef",
    {
        "BehaviorType": BehaviorTypeType,
    },
)


class CrossChannelWorkloadBehaviorTypeDef(TypedDict):
    ChannelWorkloadBehaviorType: NotRequired[ChannelWorkloadBehaviorTypeType]


class CurrentMetricTypeDef(TypedDict):
    Name: NotRequired[CurrentMetricNameType]
    MetricId: NotRequired[str]
    Unit: NotRequired[UnitType]


class CurrentMetricSortCriteriaTypeDef(TypedDict):
    SortByMetric: NotRequired[CurrentMetricNameType]
    SortOrder: NotRequired[SortOrderType]


class DataTableSummaryTypeDef(TypedDict):
    Name: NotRequired[str]
    Id: NotRequired[str]
    Arn: NotRequired[str]
    LastModifiedTime: NotRequired[datetime]
    LastModifiedRegion: NotRequired[str]


DateConditionTypeDef = TypedDict(
    "DateConditionTypeDef",
    {
        "FieldName": NotRequired[str],
        "Value": NotRequired[str],
        "ComparisonType": NotRequired[DateComparisonTypeType],
    },
)


class DateReferenceTypeDef(TypedDict):
    Name: NotRequired[str]
    Value: NotRequired[str]


class DeactivateEvaluationFormRequestTypeDef(TypedDict):
    InstanceId: str
    EvaluationFormId: str
    EvaluationFormVersion: int


DecimalConditionTypeDef = TypedDict(
    "DecimalConditionTypeDef",
    {
        "FieldName": NotRequired[str],
        "MinValue": NotRequired[float],
        "MaxValue": NotRequired[float],
        "ComparisonType": NotRequired[DecimalComparisonTypeType],
    },
)


class DefaultVocabularyTypeDef(TypedDict):
    InstanceId: str
    LanguageCode: VocabularyLanguageCodeType
    VocabularyId: str
    VocabularyName: str


class DeleteAllEntitySessionsRequestTypeDef(TypedDict):
    InstanceId: str
    EntityId: str
    EntityType: Literal["USER"]


class DeleteAnalyticsDashboardRequestTypeDef(TypedDict):
    InstanceId: str
    DashboardId: str


class DeleteAnalyticsWidgetRequestTypeDef(TypedDict):
    InstanceId: str
    WidgetId: str


class DeleteAttachedFileRequestTypeDef(TypedDict):
    InstanceId: str
    FileId: str
    AssociatedResourceArn: str


class DeleteContactDataRequestTypeDef(TypedDict):
    InstanceId: str
    ContactId: str
    ContactFields: Sequence[ContactFieldType]


class DeleteContactEvaluationRequestTypeDef(TypedDict):
    InstanceId: str
    EvaluationId: str


class DeleteContactFlowAliasRequestTypeDef(TypedDict):
    InstanceId: str
    ContactFlowId: str
    AliasId: str


class DeleteContactFlowModuleAliasRequestTypeDef(TypedDict):
    InstanceId: str
    ContactFlowModuleId: str
    AliasId: str


class DeleteContactFlowModuleRequestTypeDef(TypedDict):
    InstanceId: str
    ContactFlowModuleId: str


class DeleteContactFlowModuleVersionRequestTypeDef(TypedDict):
    InstanceId: str
    ContactFlowModuleId: str
    ContactFlowModuleVersion: int


class DeleteContactFlowRequestTypeDef(TypedDict):
    InstanceId: str
    ContactFlowId: str


class DeleteContactFlowVersionRequestTypeDef(TypedDict):
    InstanceId: str
    ContactFlowId: str
    ContactFlowVersion: int


class DeleteDataTableAttributeRequestTypeDef(TypedDict):
    InstanceId: str
    DataTableId: str
    AttributeName: str


class DeleteDataTableRequestTypeDef(TypedDict):
    InstanceId: str
    DataTableId: str


class DeleteEmailAddressRequestTypeDef(TypedDict):
    InstanceId: str
    EmailAddressId: str


class DeleteEvaluationFormRequestTypeDef(TypedDict):
    InstanceId: str
    EvaluationFormId: str
    EvaluationFormVersion: NotRequired[int]


class DeleteExtractionDefinitionRequestTypeDef(TypedDict):
    InstanceId: str
    ExtractionDefinitionId: str


class DeleteHoursOfOperationOverrideRequestTypeDef(TypedDict):
    InstanceId: str
    HoursOfOperationId: str
    HoursOfOperationOverrideId: str


class DeleteHoursOfOperationRequestTypeDef(TypedDict):
    InstanceId: str
    HoursOfOperationId: str


class DeleteInstanceRequestTypeDef(TypedDict):
    InstanceId: str
    ClientToken: NotRequired[str]


class DeleteIntegrationAssociationRequestTypeDef(TypedDict):
    InstanceId: str
    IntegrationAssociationId: str


class DeleteMetricRequestTypeDef(TypedDict):
    InstanceId: str
    MetricId: str


class DeleteNotificationRequestTypeDef(TypedDict):
    InstanceId: str
    NotificationId: str


class DeletePredefinedAttributeRequestTypeDef(TypedDict):
    InstanceId: str
    Name: str


class DeletePromptRequestTypeDef(TypedDict):
    InstanceId: str
    PromptId: str


class DeletePushNotificationRegistrationRequestTypeDef(TypedDict):
    InstanceId: str
    RegistrationId: str
    ContactId: str


class DeleteQueueRequestTypeDef(TypedDict):
    InstanceId: str
    QueueId: str


class DeleteQuickConnectRequestTypeDef(TypedDict):
    InstanceId: str
    QuickConnectId: str


class DeleteRoutingProfileRequestTypeDef(TypedDict):
    InstanceId: str
    RoutingProfileId: str


class DeleteRuleRequestTypeDef(TypedDict):
    InstanceId: str
    RuleId: str


class DeleteSecurityProfileRequestTypeDef(TypedDict):
    InstanceId: str
    SecurityProfileId: str


class DeleteSessionRequestTypeDef(TypedDict):
    InstanceId: str
    SessionId: str


class DeleteTaskTemplateRequestTypeDef(TypedDict):
    InstanceId: str
    TaskTemplateId: str


class DeleteTestCaseRequestTypeDef(TypedDict):
    InstanceId: str
    TestCaseId: str


class DeleteTrafficDistributionGroupRequestTypeDef(TypedDict):
    TrafficDistributionGroupId: str


class DeleteUseCaseRequestTypeDef(TypedDict):
    InstanceId: str
    IntegrationAssociationId: str
    UseCaseId: str


class DeleteUserHierarchyGroupRequestTypeDef(TypedDict):
    HierarchyGroupId: str
    InstanceId: str


class DeleteUserRequestTypeDef(TypedDict):
    InstanceId: str
    UserId: str


class DeleteViewRequestTypeDef(TypedDict):
    InstanceId: str
    ViewId: str


class DeleteViewVersionRequestTypeDef(TypedDict):
    InstanceId: str
    ViewId: str
    ViewVersion: int


class DeleteVocabularyRequestTypeDef(TypedDict):
    InstanceId: str
    VocabularyId: str


class DeleteWorkspaceMediaRequestTypeDef(TypedDict):
    InstanceId: str
    WorkspaceId: str
    MediaType: MediaTypeType


class DeleteWorkspacePageRequestTypeDef(TypedDict):
    InstanceId: str
    WorkspaceId: str
    Page: str


class DeleteWorkspaceRequestTypeDef(TypedDict):
    InstanceId: str
    WorkspaceId: str


class DescribeAgentStatusRequestTypeDef(TypedDict):
    InstanceId: str
    AgentStatusId: str


class DescribeAnalyticsDashboardRequestTypeDef(TypedDict):
    InstanceId: str
    DashboardId: str


class DescribeAnalyticsWidgetRequestTypeDef(TypedDict):
    InstanceId: str
    WidgetId: str


class DescribeAttachedFilesConfigurationRequestTypeDef(TypedDict):
    InstanceId: str
    AttachmentScope: AttachmentScopeType


class DescribeAuthenticationProfileRequestTypeDef(TypedDict):
    AuthenticationProfileId: str
    InstanceId: str


class DescribeContactEvaluationRequestTypeDef(TypedDict):
    InstanceId: str
    EvaluationId: str


class DescribeContactFlowAliasRequestTypeDef(TypedDict):
    InstanceId: str
    ContactFlowId: str
    AliasId: str


class DescribeContactFlowModuleAliasRequestTypeDef(TypedDict):
    InstanceId: str
    ContactFlowModuleId: str
    AliasId: str


class DescribeContactFlowModuleRequestTypeDef(TypedDict):
    InstanceId: str
    ContactFlowModuleId: str


class DescribeContactFlowRequestTypeDef(TypedDict):
    InstanceId: str
    ContactFlowId: str


class DescribeContactRequestTypeDef(TypedDict):
    InstanceId: str
    ContactId: str


class DescribeDataTableAttributeRequestTypeDef(TypedDict):
    InstanceId: str
    DataTableId: str
    AttributeName: str


class DescribeDataTableRequestTypeDef(TypedDict):
    InstanceId: str
    DataTableId: str


class DescribeEmailAddressRequestTypeDef(TypedDict):
    InstanceId: str
    EmailAddressId: str


class DescribeEvaluationFormRequestTypeDef(TypedDict):
    InstanceId: str
    EvaluationFormId: str
    EvaluationFormVersion: NotRequired[int]


class DescribeExtractionDefinitionRequestTypeDef(TypedDict):
    InstanceId: str
    ExtractionDefinitionId: str


class DescribeHoursOfOperationOverrideRequestTypeDef(TypedDict):
    InstanceId: str
    HoursOfOperationId: str
    HoursOfOperationOverrideId: str


class DescribeHoursOfOperationRequestTypeDef(TypedDict):
    InstanceId: str
    HoursOfOperationId: str


class DescribeInstanceAttributeRequestTypeDef(TypedDict):
    InstanceId: str
    AttributeType: InstanceAttributeTypeType


class DescribeInstanceRequestTypeDef(TypedDict):
    InstanceId: str


class DescribeInstanceStorageConfigRequestTypeDef(TypedDict):
    InstanceId: str
    AssociationId: str
    ResourceType: InstanceStorageResourceTypeType


class DescribeMetricRequestTypeDef(TypedDict):
    InstanceId: str
    MetricId: str


class DescribeNotificationRequestTypeDef(TypedDict):
    InstanceId: str
    NotificationId: str


class NotificationTypeDef(TypedDict):
    Id: str
    Arn: str
    LastModifiedTime: datetime
    Content: NotRequired[dict[LocaleCodeType, str]]
    Priority: NotRequired[NotificationPriorityType]
    Recipients: NotRequired[list[str]]
    CreatedAt: NotRequired[datetime]
    ExpiresAt: NotRequired[datetime]
    LastModifiedRegion: NotRequired[str]
    Tags: NotRequired[dict[str, str]]


class DescribePhoneNumberRequestTypeDef(TypedDict):
    PhoneNumberId: str


class DescribePredefinedAttributeRequestTypeDef(TypedDict):
    InstanceId: str
    Name: str


class DescribePromptRequestTypeDef(TypedDict):
    InstanceId: str
    PromptId: str


class PromptTypeDef(TypedDict):
    PromptARN: NotRequired[str]
    PromptId: NotRequired[str]
    Name: NotRequired[str]
    Description: NotRequired[str]
    Tags: NotRequired[dict[str, str]]
    LastModifiedTime: NotRequired[datetime]
    LastModifiedRegion: NotRequired[str]


class DescribeQueueRequestTypeDef(TypedDict):
    InstanceId: str
    QueueId: str


class DescribeQuickConnectRequestTypeDef(TypedDict):
    InstanceId: str
    QuickConnectId: str


class DescribeRoutingProfileRequestTypeDef(TypedDict):
    InstanceId: str
    RoutingProfileId: str


class DescribeRuleRequestTypeDef(TypedDict):
    InstanceId: str
    RuleId: str


class DescribeSecurityProfileRequestTypeDef(TypedDict):
    SecurityProfileId: str
    InstanceId: str


class DescribeTestCaseRequestTypeDef(TypedDict):
    InstanceId: str
    TestCaseId: str
    Status: NotRequired[TestCaseStatusType]


class DescribeTrafficDistributionGroupRequestTypeDef(TypedDict):
    TrafficDistributionGroupId: str


class TrafficDistributionGroupTypeDef(TypedDict):
    Id: NotRequired[str]
    Arn: NotRequired[str]
    Name: NotRequired[str]
    Description: NotRequired[str]
    InstanceArn: NotRequired[str]
    Status: NotRequired[TrafficDistributionGroupStatusType]
    Tags: NotRequired[dict[str, str]]
    IsDefault: NotRequired[bool]


class DescribeUserHierarchyGroupRequestTypeDef(TypedDict):
    HierarchyGroupId: str
    InstanceId: str


class DescribeUserHierarchyStructureRequestTypeDef(TypedDict):
    InstanceId: str


class DescribeUserRequestTypeDef(TypedDict):
    UserId: str
    InstanceId: str


class DescribeViewRequestTypeDef(TypedDict):
    InstanceId: str
    ViewId: str


class DescribeVocabularyRequestTypeDef(TypedDict):
    InstanceId: str
    VocabularyId: str


class VocabularyTypeDef(TypedDict):
    Name: str
    Id: str
    Arn: str
    LanguageCode: VocabularyLanguageCodeType
    State: VocabularyStateType
    LastModifiedTime: datetime
    FailureReason: NotRequired[str]
    Content: NotRequired[str]
    Tags: NotRequired[dict[str, str]]


class DescribeWorkspaceRequestTypeDef(TypedDict):
    InstanceId: str
    WorkspaceId: str


class RoutingProfileReferenceTypeDef(TypedDict):
    Id: NotRequired[str]
    Arn: NotRequired[str]


class DisassociateAnalyticsDataSetRequestTypeDef(TypedDict):
    InstanceId: str
    DataSetId: str
    TargetAccountId: NotRequired[str]


class DisassociateApprovedOriginRequestTypeDef(TypedDict):
    InstanceId: str
    Origin: str
    ClientToken: NotRequired[str]


class DisassociateFlowRequestTypeDef(TypedDict):
    InstanceId: str
    ResourceId: str
    ResourceType: FlowAssociationResourceTypeType


class DisassociateHoursOfOperationsRequestTypeDef(TypedDict):
    InstanceId: str
    HoursOfOperationId: str
    ParentHoursOfOperationIds: Sequence[str]


class DisassociateInstanceStorageConfigRequestTypeDef(TypedDict):
    InstanceId: str
    AssociationId: str
    ResourceType: InstanceStorageResourceTypeType
    ClientToken: NotRequired[str]


class DisassociateLambdaFunctionRequestTypeDef(TypedDict):
    InstanceId: str
    FunctionArn: str
    ClientToken: NotRequired[str]


class DisassociateLexBotRequestTypeDef(TypedDict):
    InstanceId: str
    BotName: str
    LexRegion: str
    ClientToken: NotRequired[str]


class DisassociatePhoneNumberContactFlowRequestTypeDef(TypedDict):
    PhoneNumberId: str
    InstanceId: str


class DisassociateQueueEmailAddressesRequestTypeDef(TypedDict):
    InstanceId: str
    QueueId: str
    EmailAddressesId: Sequence[str]
    ClientToken: NotRequired[str]


class DisassociateQueueQuickConnectsRequestTypeDef(TypedDict):
    InstanceId: str
    QueueId: str
    QuickConnectIds: Sequence[str]


class RoutingProfileQueueReferenceTypeDef(TypedDict):
    QueueId: str
    Channel: ChannelType


class DisassociateSecurityKeyRequestTypeDef(TypedDict):
    InstanceId: str
    AssociationId: str
    ClientToken: NotRequired[str]


class DisassociateTrafficDistributionGroupUserRequestTypeDef(TypedDict):
    TrafficDistributionGroupId: str
    UserId: str
    InstanceId: str


class UserProficiencyDisassociateTypeDef(TypedDict):
    AttributeName: str
    AttributeValue: str


class DisassociateWorkspaceRequestTypeDef(TypedDict):
    InstanceId: str
    WorkspaceId: str
    ResourceArns: Sequence[str]


class DisconnectReasonTypeDef(TypedDict):
    Code: NotRequired[str]


class DismissUserContactRequestTypeDef(TypedDict):
    UserId: str
    InstanceId: str
    ContactId: str


class DownloadUrlMetadataTypeDef(TypedDict):
    Url: NotRequired[str]
    UrlExpiry: NotRequired[str]


class EmailAddressInfoTypeDef(TypedDict):
    EmailAddress: str
    DisplayName: NotRequired[str]


class EmailAddressSummaryTypeDef(TypedDict):
    Id: NotRequired[str]
    Arn: NotRequired[str]
    IsDefaultOutboundEmail: NotRequired[bool]


class EmailAttachmentTypeDef(TypedDict):
    FileName: str
    S3Url: str


class EmailMessageReferenceTypeDef(TypedDict):
    Name: NotRequired[str]
    Arn: NotRequired[str]


class EmailReferenceTypeDef(TypedDict):
    Name: NotRequired[str]
    Value: NotRequired[str]


class EncryptionConfigTypeDef(TypedDict):
    EncryptionType: Literal["KMS"]
    KeyId: str


class EvaluationAcknowledgementSummaryTypeDef(TypedDict):
    AcknowledgedTime: NotRequired[datetime]
    AcknowledgedBy: NotRequired[str]
    AcknowledgerComment: NotRequired[str]


class EvaluationAcknowledgementTypeDef(TypedDict):
    AcknowledgedTime: datetime
    AcknowledgedBy: str
    AcknowledgerComment: NotRequired[str]


class EvaluationAnswerDataOutputTypeDef(TypedDict):
    StringValue: NotRequired[str]
    NumericValue: NotRequired[float]
    StringValues: NotRequired[list[str]]
    DateTimeValue: NotRequired[str]
    NotApplicable: NotRequired[bool]


class EvaluationAnswerDataTypeDef(TypedDict):
    StringValue: NotRequired[str]
    NumericValue: NotRequired[float]
    StringValues: NotRequired[Sequence[str]]
    DateTimeValue: NotRequired[str]
    NotApplicable: NotRequired[bool]


class EvaluationContactParticipantTypeDef(TypedDict):
    ContactParticipantRole: NotRequired[ContactParticipantRoleType]
    ContactParticipantId: NotRequired[str]


class EvaluationFormAIVersionLifecycleTypeDef(TypedDict):
    Status: EvaluationFormAIVersionStatusType
    StartOfLifeTime: datetime
    EndOfLifeTime: NotRequired[datetime]


EvaluationFormItemEnablementSourceTypeDef = TypedDict(
    "EvaluationFormItemEnablementSourceTypeDef",
    {
        "Type": EvaluationFormItemEnablementSourceTypeType,
        "RefId": NotRequired[str],
        "ContactField": NotRequired[EvaluationFormContactFieldType],
        "ContactAttributeKey": NotRequired[str],
        "SegmentAttributeKey": NotRequired[str],
        "EvaluationMetadataField": NotRequired[Literal["EVALUATION_TYPE"]],
        "AiMetricsField": NotRequired[EvaluationFormAiMetricsFieldType],
    },
)
EvaluationFormItemEnablementSourceValueOutputTypeDef = TypedDict(
    "EvaluationFormItemEnablementSourceValueOutputTypeDef",
    {
        "Type": EvaluationFormItemEnablementSourceValueTypeType,
        "RefId": NotRequired[str],
        "StringValue": NotRequired[str],
        "NumericValue": NotRequired[float],
        "BooleanValue": NotRequired[bool],
        "DateTimeValue": NotRequired[datetime],
    },
)


class EvaluationFormMetricConfigurationTypeDef(TypedDict):
    MetricType: Literal["BUSINESS_OUTCOME"]
    MetricName: str


class MultiSelectQuestionRuleCategoryAutomationOutputTypeDef(TypedDict):
    Category: str
    Condition: MultiSelectQuestionRuleCategoryAutomationConditionType
    OptionRefIds: list[str]


class EvaluationFormQuestionAutomationAnswerSourceTypeDef(TypedDict):
    SourceType: EvaluationFormQuestionAutomationAnswerSourceTypeType


class QuestionOptionPointsConfigurationTypeDef(TypedDict):
    PointValue: int
    IsBonus: NotRequired[bool]


class NumericQuestionPropertyValueAutomationTypeDef(TypedDict):
    Label: NumericQuestionPropertyAutomationLabelType


class EvaluationFormScoreThresholdTypeDef(TypedDict):
    PerformanceCategory: PerformanceCategoryNameType
    MinScorePercentage: NotRequired[float]
    MaxScorePercentage: NotRequired[float]


class QuestionPointsConfigurationTypeDef(TypedDict):
    MaxPointValue: NotRequired[int]
    MinPointValue: NotRequired[int]
    IsBonus: NotRequired[bool]


class EvaluationFormSearchSummaryTypeDef(TypedDict):
    EvaluationFormId: str
    EvaluationFormArn: str
    Title: str
    Status: EvaluationFormVersionStatusType
    CreatedTime: datetime
    CreatedBy: str
    LastModifiedTime: datetime
    LastModifiedBy: str
    LatestVersion: int
    Description: NotRequired[str]
    LastActivatedTime: NotRequired[datetime]
    LastActivatedBy: NotRequired[str]
    ActiveVersion: NotRequired[int]
    AutoEvaluationEnabled: NotRequired[bool]
    EvaluationFormLanguage: NotRequired[EvaluationFormLanguageCodeType]
    ContactInteractionType: NotRequired[ContactInteractionTypeType]
    AutomatedParticipantRole: NotRequired[EvaluationFormAutomatedParticipantRoleType]
    Tags: NotRequired[dict[str, str]]
    AIVersion: NotRequired[str]


class SingleSelectQuestionRuleCategoryAutomationTypeDef(TypedDict):
    Category: str
    Condition: SingleSelectQuestionRuleCategoryAutomationConditionType
    OptionRefId: str


class EvaluationFormSummaryTypeDef(TypedDict):
    EvaluationFormId: str
    EvaluationFormArn: str
    Title: str
    CreatedTime: datetime
    CreatedBy: str
    LastModifiedTime: datetime
    LastModifiedBy: str
    LatestVersion: int
    LastActivatedTime: NotRequired[datetime]
    LastActivatedBy: NotRequired[str]
    ActiveVersion: NotRequired[int]


class EvaluationFormValidationFindingItemTypeDef(TypedDict):
    RefId: NotRequired[str]
    Property: NotRequired[str]


class EvaluationFormVersionSummaryTypeDef(TypedDict):
    EvaluationFormArn: str
    EvaluationFormId: str
    EvaluationFormVersion: int
    Locked: bool
    Status: EvaluationFormVersionStatusType
    CreatedTime: datetime
    CreatedBy: str
    LastModifiedTime: datetime
    LastModifiedBy: str


class EvaluationScoreTypeDef(TypedDict):
    Percentage: NotRequired[float]
    NotApplicable: NotRequired[bool]
    AutomaticFail: NotRequired[bool]
    AppliedWeight: NotRequired[float]
    EarnedPoints: NotRequired[int]
    MaxBasePoint: NotRequired[int]
    PerformanceCategory: NotRequired[PerformanceCategoryNameType]


class EvaluationNoteTypeDef(TypedDict):
    Value: NotRequired[str]


class EvaluationQuestionInputDetailsTypeDef(TypedDict):
    TranscriptType: NotRequired[EvaluationTranscriptTypeType]


class EvaluationReviewRequestCommentTypeDef(TypedDict):
    Comment: NotRequired[str]
    CreatedTime: NotRequired[datetime]
    CreatedBy: NotRequired[str]


class EvaluationReviewNotificationRecipientValueTypeDef(TypedDict):
    UserId: NotRequired[str]


class EvaluationSearchMetadataTypeDef(TypedDict):
    ContactId: str
    EvaluatorArn: str
    ContactAgentId: NotRequired[str]
    CalibrationSessionId: NotRequired[str]
    ScorePercentage: NotRequired[float]
    ScoreAutomaticFail: NotRequired[bool]
    ScoreNotApplicable: NotRequired[bool]
    AutoEvaluationEnabled: NotRequired[bool]
    AutoEvaluationStatus: NotRequired[AutoEvaluationStatusType]
    AcknowledgedTime: NotRequired[datetime]
    AcknowledgedBy: NotRequired[str]
    AcknowledgerComment: NotRequired[str]
    SamplingJobId: NotRequired[str]
    ReviewId: NotRequired[str]
    ContactParticipantRole: NotRequired[ContactParticipantRoleType]
    ContactParticipantId: NotRequired[str]
    EarnedPoints: NotRequired[int]
    MaxBasePoint: NotRequired[int]
    PerformanceCategory: NotRequired[PerformanceCategoryNameType]


class EvaluationSuggestedAnswerTranscriptMillisecondOffsetsTypeDef(TypedDict):
    BeginOffsetMillis: int


class EvaluatorUserUnionTypeDef(TypedDict):
    ConnectUserArn: NotRequired[str]


class EventBridgeActionDefinitionTypeDef(TypedDict):
    Name: str


class ExecutionRecordTypeDef(TypedDict):
    ObservationId: NotRequired[str]
    Status: NotRequired[ExecutionRecordStatusType]
    Timestamp: NotRequired[datetime]
    Record: NotRequired[str]
    RecordType: NotRequired[RecordTypeType]


class ExpiryTypeDef(TypedDict):
    DurationInSeconds: NotRequired[int]
    ExpiryTimestamp: NotRequired[datetime]


class RulesExtractionDefinitionIdentifierTypeDef(TypedDict):
    Identifier: str


class ExtractionDefinitionNotFoundBehaviorTypeDef(TypedDict):
    Behavior: NotFoundBehaviorTypeType
    DefaultValue: NotRequired[str]


class ExtractionDefinitionSummaryTypeDef(TypedDict):
    Name: str
    ExtractionDefinitionId: str
    ExtractionDefinitionArn: str
    CreatedTime: datetime
    LastUpdatedTime: datetime
    LastUpdatedBy: str


class FieldValueUnionTypeDef(TypedDict):
    BooleanValue: NotRequired[bool]
    DoubleValue: NotRequired[float]
    EmptyValue: NotRequired[Mapping[str, Any]]
    StringValue: NotRequired[str]


class FilterV2StringConditionTypeDef(TypedDict):
    Comparison: NotRequired[Literal["NOT_EXISTS"]]


class FiltersTypeDef(TypedDict):
    Queues: NotRequired[Sequence[str]]
    Channels: NotRequired[Sequence[ChannelType]]
    RoutingProfiles: NotRequired[Sequence[str]]
    RoutingStepExpressions: NotRequired[Sequence[str]]
    AgentStatuses: NotRequired[Sequence[str]]
    Subtypes: NotRequired[Sequence[str]]
    ValidationTestTypes: NotRequired[Sequence[str]]


class FlowQuickConnectConfigTypeDef(TypedDict):
    ContactFlowId: str


class FontFamilyTypeDef(TypedDict):
    Default: NotRequired[WorkspaceFontFamilyType]


class GetAttachedFileRequestTypeDef(TypedDict):
    InstanceId: str
    FileId: str
    AssociatedResourceArn: str
    UrlExpiryInSeconds: NotRequired[int]
    UrlContentDisposition: NotRequired[ContentDispositionType]


class GetContactAttributesRequestTypeDef(TypedDict):
    InstanceId: str
    InitialContactId: str


class GetCrossRegionRoutingRequestTypeDef(TypedDict):
    InstanceId: str


class GetEffectiveHoursOfOperationsRequestTypeDef(TypedDict):
    InstanceId: str
    HoursOfOperationId: str
    FromDate: str
    ToDate: str


class GetEvaluationFormValidationRequestTypeDef(TypedDict):
    InstanceId: str
    EvaluationFormId: str
    EvaluationFormVersion: NotRequired[int]


class GetFederationTokenRequestTypeDef(TypedDict):
    InstanceId: str


class GetFlowAssociationRequestTypeDef(TypedDict):
    InstanceId: str
    ResourceId: str
    ResourceType: FlowAssociationResourceTypeType


class PaginatorConfigTypeDef(TypedDict):
    MaxItems: NotRequired[int]
    PageSize: NotRequired[int]
    StartingToken: NotRequired[str]


class IntervalDetailsTypeDef(TypedDict):
    TimeZone: NotRequired[str]
    IntervalPeriod: NotRequired[IntervalPeriodType]


class GetPromptFileRequestTypeDef(TypedDict):
    InstanceId: str
    PromptId: str


class GetTaskTemplateRequestTypeDef(TypedDict):
    InstanceId: str
    TaskTemplateId: str
    SnapshotVersion: NotRequired[str]


class GetTestCaseExecutionSummaryRequestTypeDef(TypedDict):
    InstanceId: str
    TestCaseId: str
    TestCaseExecutionId: str


class ObservationSummaryTypeDef(TypedDict):
    TotalObservations: NotRequired[int]
    ObservationsPassed: NotRequired[int]
    ObservationsFailed: NotRequired[int]


class GetTrafficDistributionRequestTypeDef(TypedDict):
    Id: str


class HierarchyGroupSummaryReferenceTypeDef(TypedDict):
    Id: NotRequired[str]
    Arn: NotRequired[str]


class HierarchyGroupSummaryTypeDef(TypedDict):
    Id: NotRequired[str]
    Arn: NotRequired[str]
    Name: NotRequired[str]
    LastModifiedTime: NotRequired[datetime]
    LastModifiedRegion: NotRequired[str]


class HierarchyLevelTypeDef(TypedDict):
    Id: NotRequired[str]
    Arn: NotRequired[str]
    Name: NotRequired[str]
    LastModifiedTime: NotRequired[datetime]
    LastModifiedRegion: NotRequired[str]


class HierarchyLevelUpdateTypeDef(TypedDict):
    Name: str


class ThresholdTypeDef(TypedDict):
    Comparison: NotRequired[Literal["LT"]]
    ThresholdValue: NotRequired[float]


class HoursOfOperationTimeSliceTypeDef(TypedDict):
    Hours: int
    Minutes: int


class OverrideTimeSliceTypeDef(TypedDict):
    Hours: int
    Minutes: int


class HoursOfOperationSummaryTypeDef(TypedDict):
    Id: NotRequired[str]
    Arn: NotRequired[str]
    Name: NotRequired[str]
    LastModifiedTime: NotRequired[datetime]
    LastModifiedRegion: NotRequired[str]


class HoursOfOperationsIdentifierTypeDef(TypedDict):
    Name: str
    Id: str
    Arn: NotRequired[str]


class ImagesLogoTypeDef(TypedDict):
    Default: NotRequired[str]
    Favicon: NotRequired[str]


class ImportPhoneNumberRequestTypeDef(TypedDict):
    InstanceId: str
    SourcePhoneNumberArn: str
    PhoneNumberDescription: NotRequired[str]
    Tags: NotRequired[Mapping[str, str]]
    ClientToken: NotRequired[str]


class ImportWorkspaceMediaRequestTypeDef(TypedDict):
    InstanceId: str
    WorkspaceId: str
    MediaType: MediaTypeType
    MediaSource: str


class InboundRawMessageTypeDef(TypedDict):
    Subject: str
    Body: str
    ContentType: str
    Headers: NotRequired[Mapping[EmailHeaderTypeType, str]]


class InstanceStatusReasonTypeDef(TypedDict):
    Message: NotRequired[str]


class KinesisFirehoseConfigTypeDef(TypedDict):
    FirehoseArn: str


class KinesisStreamConfigTypeDef(TypedDict):
    StreamArn: str


class InstanceSummaryTypeDef(TypedDict):
    Id: NotRequired[str]
    Arn: NotRequired[str]
    IdentityManagementType: NotRequired[DirectoryTypeType]
    InstanceAlias: NotRequired[str]
    CreatedTime: NotRequired[datetime]
    ServiceRole: NotRequired[str]
    InstanceStatus: NotRequired[InstanceStatusType]
    InboundCallsEnabled: NotRequired[bool]
    OutboundCallsEnabled: NotRequired[bool]
    InstanceAccessUrl: NotRequired[str]


class IntegrationAssociationSummaryTypeDef(TypedDict):
    IntegrationAssociationId: NotRequired[str]
    IntegrationAssociationArn: NotRequired[str]
    InstanceId: NotRequired[str]
    IntegrationType: NotRequired[IntegrationTypeType]
    IntegrationArn: NotRequired[str]
    SourceApplicationUrl: NotRequired[str]
    SourceApplicationName: NotRequired[str]
    SourceType: NotRequired[SourceTypeType]
    LastModifiedTime: NotRequired[datetime]
    LastModifiedRegion: NotRequired[str]


class TaskTemplateFieldIdentifierTypeDef(TypedDict):
    Name: NotRequired[str]


class ListAgentStatusRequestTypeDef(TypedDict):
    InstanceId: str
    NextToken: NotRequired[str]
    MaxResults: NotRequired[int]
    AgentStatusTypes: NotRequired[Sequence[AgentStatusTypeType]]


ListAnalyticsDashboardsRequestTypeDef = TypedDict(
    "ListAnalyticsDashboardsRequestTypeDef",
    {
        "InstanceId": str,
        "Type": NotRequired[AnalyticsDashboardTypeType],
        "MaxResults": NotRequired[int],
        "NextToken": NotRequired[str],
    },
)


class ListAnalyticsDataAssociationsRequestTypeDef(TypedDict):
    InstanceId: str
    DataSetId: NotRequired[str]
    NextToken: NotRequired[str]
    MaxResults: NotRequired[int]


class ListAnalyticsDataLakeDataSetsRequestTypeDef(TypedDict):
    InstanceId: str
    NextToken: NotRequired[str]
    MaxResults: NotRequired[int]


ListAnalyticsWidgetsRequestTypeDef = TypedDict(
    "ListAnalyticsWidgetsRequestTypeDef",
    {
        "InstanceId": str,
        "Type": NotRequired[AnalyticsWidgetTypeType],
        "MaxResults": NotRequired[int],
        "NextToken": NotRequired[str],
    },
)


class ListApprovedOriginsRequestTypeDef(TypedDict):
    InstanceId: str
    NextToken: NotRequired[str]
    MaxResults: NotRequired[int]


class ListAssociatedContactsRequestTypeDef(TypedDict):
    InstanceId: str
    ContactId: str
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class ListAttachedFilesConfigurationsRequestTypeDef(TypedDict):
    InstanceId: str
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class ListAuthenticationProfilesRequestTypeDef(TypedDict):
    InstanceId: str
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class ListBotsRequestTypeDef(TypedDict):
    InstanceId: str
    LexVersion: LexVersionType
    NextToken: NotRequired[str]
    MaxResults: NotRequired[int]


class ListChildHoursOfOperationsRequestTypeDef(TypedDict):
    InstanceId: str
    HoursOfOperationId: str
    NextToken: NotRequired[str]
    MaxResults: NotRequired[int]


class ListContactEvaluationsRequestTypeDef(TypedDict):
    InstanceId: str
    ContactId: str
    NextToken: NotRequired[str]


class ListContactFlowAliasesRequestTypeDef(TypedDict):
    InstanceId: str
    ContactFlowId: str
    NextToken: NotRequired[str]
    MaxResults: NotRequired[int]


class ListContactFlowModuleAliasesRequestTypeDef(TypedDict):
    InstanceId: str
    ContactFlowModuleId: str
    NextToken: NotRequired[str]
    MaxResults: NotRequired[int]


class ListContactFlowModuleVersionsRequestTypeDef(TypedDict):
    InstanceId: str
    ContactFlowModuleId: str
    NextToken: NotRequired[str]
    MaxResults: NotRequired[int]


class ListContactFlowModulesRequestTypeDef(TypedDict):
    InstanceId: str
    NextToken: NotRequired[str]
    MaxResults: NotRequired[int]
    ContactFlowModuleState: NotRequired[ContactFlowModuleStateType]


class ListContactFlowVersionsRequestTypeDef(TypedDict):
    InstanceId: str
    ContactFlowId: str
    NextToken: NotRequired[str]
    MaxResults: NotRequired[int]


class ListContactFlowsRequestTypeDef(TypedDict):
    InstanceId: str
    ContactFlowTypes: NotRequired[Sequence[ContactFlowTypeType]]
    NextToken: NotRequired[str]
    MaxResults: NotRequired[int]


class ListContactReferencesRequestTypeDef(TypedDict):
    InstanceId: str
    ContactId: str
    ReferenceTypes: Sequence[ReferenceTypeType]
    NextToken: NotRequired[str]


class ListDataTableAttributesRequestTypeDef(TypedDict):
    InstanceId: str
    DataTableId: str
    AttributeIds: NotRequired[Sequence[str]]
    NextToken: NotRequired[str]
    MaxResults: NotRequired[int]


class PrimaryAttributeValueFilterTypeDef(TypedDict):
    AttributeName: str
    Values: Sequence[str]


class ListDataTablesRequestTypeDef(TypedDict):
    InstanceId: str
    NextToken: NotRequired[str]
    MaxResults: NotRequired[int]


class ListDefaultVocabulariesRequestTypeDef(TypedDict):
    InstanceId: str
    LanguageCode: NotRequired[VocabularyLanguageCodeType]
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class ListEntitySecurityProfilesRequestTypeDef(TypedDict):
    InstanceId: str
    EntityType: EntityTypeType
    EntityArn: str
    NextToken: NotRequired[str]
    MaxResults: NotRequired[int]


class ListEvaluationFormAIVersionsRequestTypeDef(TypedDict):
    InstanceId: str
    ContactInteractionType: ContactInteractionTypeType
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class ListEvaluationFormVersionsRequestTypeDef(TypedDict):
    InstanceId: str
    EvaluationFormId: str
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class ListEvaluationFormsRequestTypeDef(TypedDict):
    InstanceId: str
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class ListExtractionDefinitionsRequestTypeDef(TypedDict):
    InstanceId: str
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class ListFlowAssociationsRequestTypeDef(TypedDict):
    InstanceId: str
    ResourceType: NotRequired[ListFlowAssociationResourceTypeType]
    NextToken: NotRequired[str]
    MaxResults: NotRequired[int]


class ListHoursOfOperationOverridesRequestTypeDef(TypedDict):
    InstanceId: str
    HoursOfOperationId: str
    NextToken: NotRequired[str]
    MaxResults: NotRequired[int]


class ListHoursOfOperationsRequestTypeDef(TypedDict):
    InstanceId: str
    NextToken: NotRequired[str]
    MaxResults: NotRequired[int]


class ListInstanceAttributesRequestTypeDef(TypedDict):
    InstanceId: str
    NextToken: NotRequired[str]
    MaxResults: NotRequired[int]


class ListInstanceStorageConfigsRequestTypeDef(TypedDict):
    InstanceId: str
    ResourceType: InstanceStorageResourceTypeType
    NextToken: NotRequired[str]
    MaxResults: NotRequired[int]


class ListInstancesRequestTypeDef(TypedDict):
    NextToken: NotRequired[str]
    MaxResults: NotRequired[int]


class ListIntegrationAssociationsRequestTypeDef(TypedDict):
    InstanceId: str
    IntegrationType: NotRequired[IntegrationTypeType]
    NextToken: NotRequired[str]
    MaxResults: NotRequired[int]
    IntegrationArn: NotRequired[str]


class ListLambdaFunctionsRequestTypeDef(TypedDict):
    InstanceId: str
    NextToken: NotRequired[str]
    MaxResults: NotRequired[int]


class ListLexBotsRequestTypeDef(TypedDict):
    InstanceId: str
    NextToken: NotRequired[str]
    MaxResults: NotRequired[int]


ListMetricsRequestTypeDef = TypedDict(
    "ListMetricsRequestTypeDef",
    {
        "InstanceId": str,
        "Type": NotRequired[MetricTypeType],
        "MaxResults": NotRequired[int],
        "NextToken": NotRequired[str],
    },
)
MetricSummaryTypeDef = TypedDict(
    "MetricSummaryTypeDef",
    {
        "Arn": str,
        "Id": str,
        "Name": str,
        "Status": MetricStatusType,
        "Type": MetricTypeType,
        "LastModifiedRegion": NotRequired[str],
        "LastModifiedTime": NotRequired[datetime],
    },
)


class ListNotificationsRequestTypeDef(TypedDict):
    InstanceId: str
    NextToken: NotRequired[str]
    MaxResults: NotRequired[int]


class ListPhoneNumbersRequestTypeDef(TypedDict):
    InstanceId: str
    PhoneNumberTypes: NotRequired[Sequence[PhoneNumberTypeType]]
    PhoneNumberCountryCodes: NotRequired[Sequence[PhoneNumberCountryCodeType]]
    NextToken: NotRequired[str]
    MaxResults: NotRequired[int]


class PhoneNumberSummaryTypeDef(TypedDict):
    Id: NotRequired[str]
    Arn: NotRequired[str]
    PhoneNumber: NotRequired[str]
    PhoneNumberType: NotRequired[PhoneNumberTypeType]
    PhoneNumberCountryCode: NotRequired[PhoneNumberCountryCodeType]


class ListPhoneNumbersSummaryTypeDef(TypedDict):
    PhoneNumberId: NotRequired[str]
    PhoneNumberArn: NotRequired[str]
    PhoneNumber: NotRequired[str]
    PhoneNumberCountryCode: NotRequired[PhoneNumberCountryCodeType]
    PhoneNumberType: NotRequired[PhoneNumberTypeType]
    TargetArn: NotRequired[str]
    InstanceId: NotRequired[str]
    PhoneNumberDescription: NotRequired[str]
    SourcePhoneNumberArn: NotRequired[str]


class ListPhoneNumbersV2RequestTypeDef(TypedDict):
    TargetArn: NotRequired[str]
    InstanceId: NotRequired[str]
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]
    PhoneNumberCountryCodes: NotRequired[Sequence[PhoneNumberCountryCodeType]]
    PhoneNumberTypes: NotRequired[Sequence[PhoneNumberTypeType]]
    PhoneNumberPrefix: NotRequired[str]


class ListPredefinedAttributesRequestTypeDef(TypedDict):
    InstanceId: str
    NextToken: NotRequired[str]
    MaxResults: NotRequired[int]


class PredefinedAttributeSummaryTypeDef(TypedDict):
    Name: NotRequired[str]
    LastModifiedTime: NotRequired[datetime]
    LastModifiedRegion: NotRequired[str]


class ListPromptsRequestTypeDef(TypedDict):
    InstanceId: str
    NextToken: NotRequired[str]
    MaxResults: NotRequired[int]


class PromptSummaryTypeDef(TypedDict):
    Id: NotRequired[str]
    Arn: NotRequired[str]
    Name: NotRequired[str]
    LastModifiedTime: NotRequired[datetime]
    LastModifiedRegion: NotRequired[str]


class ListQueueEmailAddressesRequestTypeDef(TypedDict):
    InstanceId: str
    QueueId: str
    NextToken: NotRequired[str]
    MaxResults: NotRequired[int]


class ListQueueQuickConnectsRequestTypeDef(TypedDict):
    InstanceId: str
    QueueId: str
    NextToken: NotRequired[str]
    MaxResults: NotRequired[int]


class QuickConnectSummaryTypeDef(TypedDict):
    Id: NotRequired[str]
    Arn: NotRequired[str]
    Name: NotRequired[str]
    QuickConnectType: NotRequired[QuickConnectTypeType]
    LastModifiedTime: NotRequired[datetime]
    LastModifiedRegion: NotRequired[str]


class ListQueuesRequestTypeDef(TypedDict):
    InstanceId: str
    QueueTypes: NotRequired[Sequence[QueueTypeType]]
    NextToken: NotRequired[str]
    MaxResults: NotRequired[int]


class QueueSummaryTypeDef(TypedDict):
    Id: NotRequired[str]
    Arn: NotRequired[str]
    Name: NotRequired[str]
    QueueType: NotRequired[QueueTypeType]
    LastModifiedTime: NotRequired[datetime]
    LastModifiedRegion: NotRequired[str]


class ListQuickConnectsRequestTypeDef(TypedDict):
    InstanceId: str
    NextToken: NotRequired[str]
    MaxResults: NotRequired[int]
    QuickConnectTypes: NotRequired[Sequence[QuickConnectTypeType]]


class ListReplicationFindingsRequestTypeDef(TypedDict):
    InstanceId: str
    ResourceType: str
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class ReplicationFindingTypeDef(TypedDict):
    Arn: str
    Id: str
    ResourceType: str
    Region: NotRequired[str]
    Name: NotRequired[str]
    Operation: NotRequired[str]
    ReferenceCode: NotRequired[str]
    Message: NotRequired[str]


class ResourceReplicationStatusTypeDef(TypedDict):
    Region: str
    Status: str


class ListRoutingProfileManualAssignmentQueuesRequestTypeDef(TypedDict):
    InstanceId: str
    RoutingProfileId: str
    NextToken: NotRequired[str]
    MaxResults: NotRequired[int]


class RoutingProfileManualAssignmentQueueConfigSummaryTypeDef(TypedDict):
    QueueId: str
    QueueArn: str
    QueueName: str
    Channel: ChannelType


class ListRoutingProfileQueuesRequestTypeDef(TypedDict):
    InstanceId: str
    RoutingProfileId: str
    NextToken: NotRequired[str]
    MaxResults: NotRequired[int]


class RoutingProfileQueueConfigSummaryTypeDef(TypedDict):
    QueueId: str
    QueueArn: str
    QueueName: str
    Priority: int
    Delay: int
    Channel: ChannelType


class ListRoutingProfilesRequestTypeDef(TypedDict):
    InstanceId: str
    NextToken: NotRequired[str]
    MaxResults: NotRequired[int]


class RoutingProfileSummaryTypeDef(TypedDict):
    Id: NotRequired[str]
    Arn: NotRequired[str]
    Name: NotRequired[str]
    LastModifiedTime: NotRequired[datetime]
    LastModifiedRegion: NotRequired[str]


class ListRulesRequestTypeDef(TypedDict):
    InstanceId: str
    PublishStatus: NotRequired[RulePublishStatusType]
    EventSourceName: NotRequired[EventSourceNameType]
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class ListSecurityKeysRequestTypeDef(TypedDict):
    InstanceId: str
    NextToken: NotRequired[str]
    MaxResults: NotRequired[int]


class SecurityKeyTypeDef(TypedDict):
    AssociationId: NotRequired[str]
    Key: NotRequired[str]
    CreationTime: NotRequired[datetime]


class ListSecurityProfileAIAgentsRequestTypeDef(TypedDict):
    SecurityProfileId: str
    InstanceId: str
    NextToken: NotRequired[str]
    MaxResults: NotRequired[int]


class ListSecurityProfileApplicationsRequestTypeDef(TypedDict):
    SecurityProfileId: str
    InstanceId: str
    NextToken: NotRequired[str]
    MaxResults: NotRequired[int]


class ListSecurityProfileFlowModulesRequestTypeDef(TypedDict):
    SecurityProfileId: str
    InstanceId: str
    NextToken: NotRequired[str]
    MaxResults: NotRequired[int]


class ListSecurityProfilePermissionsRequestTypeDef(TypedDict):
    SecurityProfileId: str
    InstanceId: str
    NextToken: NotRequired[str]
    MaxResults: NotRequired[int]


class ListSecurityProfilesRequestTypeDef(TypedDict):
    InstanceId: str
    NextToken: NotRequired[str]
    MaxResults: NotRequired[int]


SecurityProfileSummaryTypeDef = TypedDict(
    "SecurityProfileSummaryTypeDef",
    {
        "Id": NotRequired[str],
        "Arn": NotRequired[str],
        "Name": NotRequired[str],
        "LastModifiedTime": NotRequired[datetime],
        "LastModifiedRegion": NotRequired[str],
        "Type": NotRequired[SecurityProfileTypeType],
    },
)


class ListTagsForResourceRequestTypeDef(TypedDict):
    resourceArn: str


class ListTaskTemplatesRequestTypeDef(TypedDict):
    InstanceId: str
    NextToken: NotRequired[str]
    MaxResults: NotRequired[int]
    Status: NotRequired[TaskTemplateStatusType]
    Name: NotRequired[str]


class TaskTemplateMetadataTypeDef(TypedDict):
    Id: NotRequired[str]
    Arn: NotRequired[str]
    Name: NotRequired[str]
    Description: NotRequired[str]
    Status: NotRequired[TaskTemplateStatusType]
    LastModifiedTime: NotRequired[datetime]
    CreatedTime: NotRequired[datetime]


class ListTestCaseExecutionRecordsRequestTypeDef(TypedDict):
    InstanceId: str
    TestCaseId: str
    TestCaseExecutionId: str
    Status: NotRequired[TestCaseExecutionStatusType]
    NextToken: NotRequired[str]
    MaxResults: NotRequired[int]


class ListTestCaseExecutionsRequestTypeDef(TypedDict):
    InstanceId: str
    TestCaseId: NotRequired[str]
    TestCaseName: NotRequired[str]
    StartTime: NotRequired[int]
    EndTime: NotRequired[int]
    Status: NotRequired[TestCaseExecutionStatusType]
    NextToken: NotRequired[str]
    MaxResults: NotRequired[int]


class TestCaseExecutionTypeDef(TypedDict):
    StartTime: NotRequired[datetime]
    EndTime: NotRequired[datetime]
    TestCaseExecutionId: NotRequired[str]
    TestCaseId: NotRequired[str]
    TestCaseExecutionStatus: NotRequired[TestCaseExecutionStatusType]
    Tags: NotRequired[dict[str, str]]


class ListTestCasesRequestTypeDef(TypedDict):
    InstanceId: str
    NextToken: NotRequired[str]
    MaxResults: NotRequired[int]


class TestCaseSummaryTypeDef(TypedDict):
    Id: NotRequired[str]
    Arn: NotRequired[str]
    Name: NotRequired[str]
    Status: NotRequired[TestCaseStatusType]
    LastModifiedTime: NotRequired[datetime]
    LastModifiedRegion: NotRequired[str]


class ListTrafficDistributionGroupUsersRequestTypeDef(TypedDict):
    TrafficDistributionGroupId: str
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class TrafficDistributionGroupUserSummaryTypeDef(TypedDict):
    UserId: NotRequired[str]


class ListTrafficDistributionGroupsRequestTypeDef(TypedDict):
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]
    InstanceId: NotRequired[str]


class TrafficDistributionGroupSummaryTypeDef(TypedDict):
    Id: NotRequired[str]
    Arn: NotRequired[str]
    Name: NotRequired[str]
    InstanceArn: NotRequired[str]
    Status: NotRequired[TrafficDistributionGroupStatusType]
    IsDefault: NotRequired[bool]


class ListUseCasesRequestTypeDef(TypedDict):
    InstanceId: str
    IntegrationAssociationId: str
    NextToken: NotRequired[str]
    MaxResults: NotRequired[int]


class UseCaseTypeDef(TypedDict):
    UseCaseId: NotRequired[str]
    UseCaseArn: NotRequired[str]
    UseCaseType: NotRequired[UseCaseTypeType]


class ListUserHierarchyGroupsRequestTypeDef(TypedDict):
    InstanceId: str
    NextToken: NotRequired[str]
    MaxResults: NotRequired[int]


class ListUserNotificationsRequestTypeDef(TypedDict):
    InstanceId: str
    UserId: str
    NextToken: NotRequired[str]
    MaxResults: NotRequired[int]


class UserNotificationSummaryTypeDef(TypedDict):
    NotificationId: NotRequired[str]
    NotificationStatus: NotRequired[NotificationStatusType]
    InstanceId: NotRequired[str]
    RecipientId: NotRequired[str]
    Content: NotRequired[dict[LocaleCodeType, str]]
    Priority: NotRequired[NotificationPriorityType]
    Source: NotRequired[NotificationSourceType]
    CreatedAt: NotRequired[datetime]
    ExpiresAt: NotRequired[datetime]


class ListUserProficienciesRequestTypeDef(TypedDict):
    InstanceId: str
    UserId: str
    NextToken: NotRequired[str]
    MaxResults: NotRequired[int]


class ListUsersRequestTypeDef(TypedDict):
    InstanceId: str
    NextToken: NotRequired[str]
    MaxResults: NotRequired[int]


class UserSummaryTypeDef(TypedDict):
    Id: NotRequired[str]
    Arn: NotRequired[str]
    Username: NotRequired[str]
    LastModifiedTime: NotRequired[datetime]
    LastModifiedRegion: NotRequired[str]


class ListViewVersionsRequestTypeDef(TypedDict):
    InstanceId: str
    ViewId: str
    NextToken: NotRequired[str]
    MaxResults: NotRequired[int]


ViewVersionSummaryTypeDef = TypedDict(
    "ViewVersionSummaryTypeDef",
    {
        "Id": NotRequired[str],
        "Arn": NotRequired[str],
        "Description": NotRequired[str],
        "Name": NotRequired[str],
        "Type": NotRequired[ViewTypeType],
        "Version": NotRequired[int],
        "VersionDescription": NotRequired[str],
    },
)
ListViewsRequestTypeDef = TypedDict(
    "ListViewsRequestTypeDef",
    {
        "InstanceId": str,
        "Type": NotRequired[ViewTypeType],
        "NextToken": NotRequired[str],
        "MaxResults": NotRequired[int],
    },
)
ViewSummaryTypeDef = TypedDict(
    "ViewSummaryTypeDef",
    {
        "Id": NotRequired[str],
        "Arn": NotRequired[str],
        "Name": NotRequired[str],
        "Type": NotRequired[ViewTypeType],
        "Status": NotRequired[ViewStatusType],
        "Description": NotRequired[str],
    },
)


class ListWorkspaceMediaRequestTypeDef(TypedDict):
    InstanceId: str
    WorkspaceId: str


MediaItemTypeDef = TypedDict(
    "MediaItemTypeDef",
    {
        "Type": NotRequired[MediaTypeType],
        "Source": NotRequired[str],
    },
)


class ListWorkspacePagesRequestTypeDef(TypedDict):
    InstanceId: str
    WorkspaceId: str
    NextToken: NotRequired[str]
    MaxResults: NotRequired[int]


class WorkspacePageTypeDef(TypedDict):
    ResourceArn: NotRequired[str]
    Page: NotRequired[str]
    Slug: NotRequired[str]
    InputData: NotRequired[str]


class ListWorkspacesRequestTypeDef(TypedDict):
    InstanceId: str
    NextToken: NotRequired[str]
    MaxResults: NotRequired[int]


class WorkspaceSummaryTypeDef(TypedDict):
    Id: NotRequired[str]
    Name: NotRequired[str]
    Arn: NotRequired[str]
    LastModifiedTime: NotRequired[datetime]
    LastModifiedRegion: NotRequired[str]


class MediaPlacementTypeDef(TypedDict):
    AudioHostUrl: NotRequired[str]
    AudioFallbackUrl: NotRequired[str]
    SignalingUrl: NotRequired[str]
    TurnControlUrl: NotRequired[str]
    EventIngestionUrl: NotRequired[str]


class MetricFilterBooleanConditionTypeDef(TypedDict):
    Comparison: MetricFilterBooleanConditionComparisonType


class MetricFilterNumberConditionOutputTypeDef(TypedDict):
    Comparison: MetricFilterNumberConditionComparisonType
    Values: list[float]


class MetricFilterNumberConditionTypeDef(TypedDict):
    Comparison: MetricFilterNumberConditionComparisonType
    Values: Sequence[float]


class MetricFilterStringConditionOutputTypeDef(TypedDict):
    Comparison: MetricFilterStringConditionComparisonType
    Values: list[str]


class MetricFilterStringConditionTypeDef(TypedDict):
    Comparison: MetricFilterStringConditionComparisonType
    Values: Sequence[str]


class MetricFilterV2TypeDef(TypedDict):
    MetricFilterKey: NotRequired[str]
    MetricFilterValues: NotRequired[Sequence[str]]
    Negate: NotRequired[bool]


class MetricIntervalTypeDef(TypedDict):
    Interval: NotRequired[IntervalPeriodType]
    StartTime: NotRequired[datetime]
    EndTime: NotRequired[datetime]


class ThresholdV2TypeDef(TypedDict):
    Comparison: NotRequired[str]
    ThresholdValue: NotRequired[float]


class MonitorContactRequestTypeDef(TypedDict):
    InstanceId: str
    ContactId: str
    UserId: str
    AllowedMonitorCapabilities: NotRequired[Sequence[MonitorCapabilityType]]
    ClientToken: NotRequired[str]


class MultiSelectQuestionRuleCategoryAutomationTypeDef(TypedDict):
    Category: str
    Condition: MultiSelectQuestionRuleCategoryAutomationConditionType
    OptionRefIds: Sequence[str]


class NameCriteriaTypeDef(TypedDict):
    SearchText: Sequence[str]
    MatchType: SearchContactsMatchTypeType


class ParticipantDetailsTypeDef(TypedDict):
    DisplayName: str


class QuickConnectContactDataTypeDef(TypedDict):
    ContactId: NotRequired[str]
    InitiationTimestamp: NotRequired[datetime]
    QuickConnectId: NotRequired[str]
    QuickConnectName: NotRequired[str]
    QuickConnectType: NotRequired[QuickConnectTypeType]


class NotificationRecipientTypeOutputTypeDef(TypedDict):
    UserTags: NotRequired[dict[str, str]]
    UserIds: NotRequired[list[str]]


class NotificationRecipientTypeTypeDef(TypedDict):
    UserTags: NotRequired[Mapping[str, str]]
    UserIds: NotRequired[Sequence[str]]


class NotificationSearchSummaryTypeDef(TypedDict):
    Id: NotRequired[str]
    Arn: NotRequired[str]
    InstanceId: NotRequired[str]
    Content: NotRequired[dict[LocaleCodeType, str]]
    Priority: NotRequired[NotificationPriorityType]
    Recipients: NotRequired[list[str]]
    CreatedAt: NotRequired[datetime]
    ExpiresAt: NotRequired[datetime]
    LastModifiedRegion: NotRequired[str]
    LastModifiedTime: NotRequired[datetime]
    Tags: NotRequired[dict[str, str]]


class NumberReferenceTypeDef(TypedDict):
    Name: NotRequired[str]
    Value: NotRequired[str]


class OutboundRawMessageTypeDef(TypedDict):
    Subject: str
    Body: str
    ContentType: str


class PaletteCanvasTypeDef(TypedDict):
    ContainerBackground: NotRequired[str]
    PageBackground: NotRequired[str]
    ActiveBackground: NotRequired[str]


PaletteHeaderTypeDef = TypedDict(
    "PaletteHeaderTypeDef",
    {
        "Background": NotRequired[str],
        "Text": NotRequired[str],
        "TextHover": NotRequired[str],
        "InvertActionsColors": NotRequired[bool],
    },
)
PaletteNavigationTypeDef = TypedDict(
    "PaletteNavigationTypeDef",
    {
        "Background": NotRequired[str],
        "TextBackgroundHover": NotRequired[str],
        "TextBackgroundActive": NotRequired[str],
        "Text": NotRequired[str],
        "TextHover": NotRequired[str],
        "TextActive": NotRequired[str],
        "InvertActionsColors": NotRequired[bool],
    },
)


class PalettePrimaryTypeDef(TypedDict):
    Default: NotRequired[str]
    Active: NotRequired[str]
    ContrastText: NotRequired[str]


class ParticipantConfigurationTypeDef(TypedDict):
    ResponseMode: NotRequired[ResponseModeType]


class ParticipantTimerValueTypeDef(TypedDict):
    ParticipantTimerAction: NotRequired[Literal["Unset"]]
    ParticipantTimerDurationInMinutes: NotRequired[int]


class PauseContactRequestTypeDef(TypedDict):
    ContactId: str
    InstanceId: str
    ContactFlowId: NotRequired[str]


class PersistentChatTypeDef(TypedDict):
    RehydrationType: NotRequired[RehydrationTypeType]
    SourceContactId: NotRequired[str]


class PhoneNumberQuickConnectConfigTypeDef(TypedDict):
    PhoneNumber: str


class PostAcceptTimeoutConfigTypeDef(TypedDict):
    DurationInSeconds: int


class PreEvaluationFilterTypeDef(TypedDict):
    ResourceType: PreEvaluationFilterResourceTypeType
    FilterType: Literal["TAG"]
    FilterKey: str
    FilterValue: str
    Operator: Literal["EQUALS"]


class PredefinedAttributeConfigurationTypeDef(TypedDict):
    EnableValueValidationOnAssociation: NotRequired[bool]
    IsReadOnly: NotRequired[bool]


class PredefinedAttributeValuesOutputTypeDef(TypedDict):
    StringList: NotRequired[list[str]]


class PredefinedAttributeValuesTypeDef(TypedDict):
    StringList: NotRequired[Sequence[str]]


class PrimaryAttributeValueOutputTypeDef(TypedDict):
    AccessType: NotRequired[Literal["ALLOW"]]
    AttributeName: NotRequired[str]
    Values: NotRequired[list[str]]


class PrimaryAttributeValueTypeDef(TypedDict):
    AccessType: NotRequired[Literal["ALLOW"]]
    AttributeName: NotRequired[str]
    Values: NotRequired[Sequence[str]]


class PutUserStatusRequestTypeDef(TypedDict):
    UserId: str
    InstanceId: str
    AgentStatusId: str


class QueueInfoInputTypeDef(TypedDict):
    Id: NotRequired[str]


class QueueQuickConnectConfigTypeDef(TypedDict):
    QueueId: str
    ContactFlowId: str


class UserQuickConnectConfigTypeDef(TypedDict):
    UserId: str
    ContactFlowId: str


class RealTimeContactAnalysisAttachmentTypeDef(TypedDict):
    AttachmentName: str
    AttachmentId: str
    ContentType: NotRequired[str]
    Status: NotRequired[ArtifactStatusType]


class RealTimeContactAnalysisCharacterIntervalTypeDef(TypedDict):
    BeginOffsetChar: int
    EndOffsetChar: int


class RealTimeContactAnalysisTimeDataTypeDef(TypedDict):
    AbsoluteTime: NotRequired[datetime]


class RealTimeContactAnalysisSegmentPostContactSummaryTypeDef(TypedDict):
    Status: RealTimeContactAnalysisPostContactSummaryStatusType
    Content: NotRequired[str]
    FailureCode: NotRequired[RealTimeContactAnalysisPostContactSummaryFailureCodeType]


class RecurrencePatternOutputTypeDef(TypedDict):
    Frequency: RecurrenceFrequencyType
    Interval: int
    ByMonth: NotRequired[list[int]]
    ByMonthDay: NotRequired[list[int]]
    ByWeekdayOccurrence: NotRequired[list[int]]


class RecurrencePatternTypeDef(TypedDict):
    Frequency: RecurrenceFrequencyType
    Interval: int
    ByMonth: NotRequired[Sequence[int]]
    ByMonthDay: NotRequired[Sequence[int]]
    ByWeekdayOccurrence: NotRequired[Sequence[int]]


class StringReferenceTypeDef(TypedDict):
    Name: NotRequired[str]
    Value: NotRequired[str]


class UrlReferenceTypeDef(TypedDict):
    Name: NotRequired[str]
    Value: NotRequired[str]


class VoicemailAnalysisReferenceTypeDef(TypedDict):
    Name: NotRequired[str]
    Value: NotRequired[str]
    Status: NotRequired[ReferenceStatusType]
    Arn: NotRequired[str]


class VoicemailRecordingReferenceTypeDef(TypedDict):
    Name: NotRequired[str]
    Value: NotRequired[str]
    Status: NotRequired[ReferenceStatusType]
    Arn: NotRequired[str]


class SingleEventSelectionTypeDef(TypedDict):
    SelectedPosition: EventPositionType
    PositionAttribute: NotRequired[str]


class ReleasePhoneNumberRequestTypeDef(TypedDict):
    PhoneNumberId: str
    ClientToken: NotRequired[str]


class ReplicateInstanceRequestTypeDef(TypedDict):
    InstanceId: str
    ReplicaRegion: str
    ClientToken: NotRequired[str]
    ReplicaAlias: NotRequired[str]


class ReplicationStatusSummaryTypeDef(TypedDict):
    Region: NotRequired[str]
    ReplicationStatus: NotRequired[InstanceReplicationStatusType]
    ReplicationStatusReason: NotRequired[str]
    RegionalAccessUrl: NotRequired[str]


class TagSearchConditionTypeDef(TypedDict):
    tagKey: NotRequired[str]
    tagValue: NotRequired[str]
    tagKeyComparisonType: NotRequired[StringComparisonTypeType]
    tagValueComparisonType: NotRequired[StringComparisonTypeType]


class ResumeContactRecordingRequestTypeDef(TypedDict):
    InstanceId: str
    ContactId: str
    InitialContactId: str
    ContactRecordingType: NotRequired[ContactRecordingTypeType]


class ResumeContactRequestTypeDef(TypedDict):
    ContactId: str
    InstanceId: str
    ContactFlowId: NotRequired[str]


class RoutingCriteriaInputStepExpiryTypeDef(TypedDict):
    DurationInSeconds: NotRequired[int]


class ScenarioKnownInputTypeDef(TypedDict):
    InputName: str
    InputValue: str


class ScenarioStopConditionsTypeDef(TypedDict):
    MaxTurns: NotRequired[int]


class SearchAvailablePhoneNumbersRequestTypeDef(TypedDict):
    PhoneNumberCountryCode: PhoneNumberCountryCodeType
    PhoneNumberType: PhoneNumberTypeType
    TargetArn: NotRequired[str]
    InstanceId: NotRequired[str]
    PhoneNumberPrefix: NotRequired[str]
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


SearchContactsTimestampConditionTypeDef = TypedDict(
    "SearchContactsTimestampConditionTypeDef",
    {
        "Type": SearchContactsTimeRangeTypeType,
        "ConditionType": Literal["NOT_EXISTS"],
    },
)


class SortTypeDef(TypedDict):
    FieldName: SortableFieldNameType
    Order: SortOrderType


class TagSetTypeDef(TypedDict):
    key: NotRequired[str]
    value: NotRequired[str]


SecurityProfileSearchSummaryTypeDef = TypedDict(
    "SecurityProfileSearchSummaryTypeDef",
    {
        "Id": NotRequired[str],
        "OrganizationResourceId": NotRequired[str],
        "Arn": NotRequired[str],
        "SecurityProfileName": NotRequired[str],
        "Description": NotRequired[str],
        "Tags": NotRequired[dict[str, str]],
        "Type": NotRequired[SecurityProfileTypeType],
    },
)


class SearchVocabulariesRequestTypeDef(TypedDict):
    InstanceId: str
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]
    State: NotRequired[VocabularyStateType]
    NameStartsWith: NotRequired[str]
    LanguageCode: NotRequired[VocabularyLanguageCodeType]


class VocabularySummaryTypeDef(TypedDict):
    Name: str
    Id: str
    Arn: str
    LanguageCode: VocabularyLanguageCodeType
    State: VocabularyStateType
    LastModifiedTime: datetime
    FailureReason: NotRequired[str]


class WorkspaceAssociationSearchSummaryTypeDef(TypedDict):
    WorkspaceId: NotRequired[str]
    WorkspaceArn: NotRequired[str]
    ResourceId: NotRequired[str]
    ResourceArn: NotRequired[str]
    ResourceType: NotRequired[str]
    ResourceName: NotRequired[str]


class WorkspaceSearchSummaryTypeDef(TypedDict):
    Id: NotRequired[str]
    Name: NotRequired[str]
    Visibility: NotRequired[VisibilityType]
    Description: NotRequired[str]
    Title: NotRequired[str]
    Arn: NotRequired[str]
    CreatedAt: NotRequired[datetime]
    Tags: NotRequired[dict[str, str]]


class SearchableAgentCriteriaStepTypeDef(TypedDict):
    AgentIds: NotRequired[Sequence[str]]
    MatchType: NotRequired[SearchContactsMatchTypeType]


class SearchableContactAttributesCriteriaTypeDef(TypedDict):
    Key: str
    Values: Sequence[str]


class SearchableSegmentAttributesCriteriaTypeDef(TypedDict):
    Key: str
    Values: Sequence[str]


class SegmentAttributeValueTypeDef(TypedDict):
    ValueString: NotRequired[str]
    ValueMap: NotRequired[Mapping[str, Mapping[str, Any]]]
    ValueInteger: NotRequired[int]
    ValueList: NotRequired[Sequence[Mapping[str, Any]]]
    ValueArn: NotRequired[str]


class SourceCampaignTypeDef(TypedDict):
    CampaignId: NotRequired[str]
    OutboundRequestId: NotRequired[str]


class WidgetDestinationTypeDef(TypedDict):
    WidgetId: str
    ProfileId: str


class SignInDistributionTypeDef(TypedDict):
    Region: str
    Enabled: bool


class UploadUrlMetadataTypeDef(TypedDict):
    Url: NotRequired[str]
    UrlExpiry: NotRequired[str]
    HeadersToInclude: NotRequired[dict[str, str]]


class WebsocketTypeDef(TypedDict):
    Url: NotRequired[str]
    ConnectionExpiry: NotRequired[str]


class StartContactMediaProcessingRequestTypeDef(TypedDict):
    InstanceId: NotRequired[str]
    ContactId: NotRequired[str]
    ProcessorArn: NotRequired[str]
    FailureMode: NotRequired[ContactMediaProcessingFailureModeType]


class VoiceRecordingConfigurationTypeDef(TypedDict):
    VoiceRecordingTrack: NotRequired[VoiceRecordingTrackType]
    IvrRecordingTrack: NotRequired[Literal["ALL"]]


class StartEvaluationFormValidationRequestTypeDef(TypedDict):
    InstanceId: str
    EvaluationFormId: str
    EvaluationFormVersion: int


class StartScreenSharingRequestTypeDef(TypedDict):
    InstanceId: str
    ContactId: str
    ClientToken: NotRequired[str]


class TaskAttachmentTypeDef(TypedDict):
    FileName: str
    S3Url: str


class StartTestCaseExecutionRequestTypeDef(TypedDict):
    InstanceId: str
    TestCaseId: str
    ClientToken: NotRequired[str]


class StopContactMediaProcessingRequestTypeDef(TypedDict):
    InstanceId: NotRequired[str]
    ContactId: NotRequired[str]


class StopContactRecordingRequestTypeDef(TypedDict):
    InstanceId: str
    ContactId: str
    InitialContactId: str
    ContactRecordingType: NotRequired[ContactRecordingTypeType]


class StopContactStreamingRequestTypeDef(TypedDict):
    InstanceId: str
    ContactId: str
    StreamingId: str


class StopTestCaseExecutionRequestTypeDef(TypedDict):
    InstanceId: str
    TestCaseExecutionId: str
    TestCaseId: str
    ClientToken: NotRequired[str]


class SuspendContactRecordingRequestTypeDef(TypedDict):
    InstanceId: str
    ContactId: str
    InitialContactId: str
    ContactRecordingType: NotRequired[ContactRecordingTypeType]


class SyntheticCustomerPersonaTypeDef(TypedDict):
    Name: NotRequired[str]
    CommunicationStyle: NotRequired[PersonaCommunicationStyleType]
    Language: NotRequired[str]
    Voice: NotRequired[str]
    VoiceEngine: NotRequired[PersonaVoiceEngineType]
    DomainKnowledge: NotRequired[str]
    EmotionalState: NotRequired[PersonaEmotionalStateType]
    Cooperativeness: NotRequired[PersonaCooperativenessType]


class TagContactRequestTypeDef(TypedDict):
    ContactId: str
    InstanceId: str
    Tags: Mapping[str, str]


class TagResourceRequestTypeDef(TypedDict):
    resourceArn: str
    tags: Mapping[str, str]


class TemplateAttributesTypeDef(TypedDict):
    CustomAttributes: NotRequired[Mapping[str, str]]
    CustomerProfileAttributes: NotRequired[str]


class VoiceCallEntryPointParametersOutputTypeDef(TypedDict):
    SourcePhoneNumber: NotRequired[str]
    DestinationPhoneNumber: NotRequired[str]
    FlowId: NotRequired[str]
    TranscriptionLanguageCodes: NotRequired[list[str]]


class VoiceCallEntryPointParametersTypeDef(TypedDict):
    SourcePhoneNumber: NotRequired[str]
    DestinationPhoneNumber: NotRequired[str]
    FlowId: NotRequired[str]
    TranscriptionLanguageCodes: NotRequired[Sequence[str]]


class TranscriptCriteriaTypeDef(TypedDict):
    ParticipantRole: ParticipantRoleType
    SearchText: Sequence[str]
    MatchType: SearchContactsMatchTypeType


class TransferContactRequestTypeDef(TypedDict):
    InstanceId: str
    ContactId: str
    ContactFlowId: str
    QueueId: NotRequired[str]
    UserId: NotRequired[str]
    ClientToken: NotRequired[str]


class UntagContactRequestTypeDef(TypedDict):
    ContactId: str
    InstanceId: str
    TagKeys: Sequence[str]


class UntagResourceRequestTypeDef(TypedDict):
    resourceArn: str
    tagKeys: Sequence[str]


class UpdateAgentStatusRequestTypeDef(TypedDict):
    InstanceId: str
    AgentStatusId: str
    Name: NotRequired[str]
    Description: NotRequired[str]
    State: NotRequired[AgentStatusStateType]
    DisplayOrder: NotRequired[int]
    ResetOrderNumber: NotRequired[bool]


class UpdateAnalyticsDashboardMetadataRequestTypeDef(TypedDict):
    InstanceId: str
    DashboardId: str
    Name: NotRequired[str]
    Description: NotRequired[str]
    Status: NotRequired[AnalyticsDashboardStatusType]
    OwnerId: NotRequired[str]


class UpdateAnalyticsWidgetMetadataRequestTypeDef(TypedDict):
    InstanceId: str
    WidgetId: str
    Name: NotRequired[str]
    Description: NotRequired[str]
    Status: NotRequired[AnalyticsWidgetStatusType]


class UpdateAuthenticationProfileRequestTypeDef(TypedDict):
    AuthenticationProfileId: str
    InstanceId: str
    Name: NotRequired[str]
    Description: NotRequired[str]
    AllowedIps: NotRequired[Sequence[str]]
    BlockedIps: NotRequired[Sequence[str]]
    PeriodicSessionDuration: NotRequired[int]
    SessionInactivityDuration: NotRequired[int]
    SessionInactivityHandlingEnabled: NotRequired[bool]


class UpdateContactAttributesRequestTypeDef(TypedDict):
    InitialContactId: str
    InstanceId: str
    Attributes: Mapping[str, str]


class UpdateContactFlowAliasRequestTypeDef(TypedDict):
    InstanceId: str
    ContactFlowId: str
    AliasId: str
    Name: NotRequired[str]
    Description: NotRequired[str]
    ContactFlowVersion: NotRequired[int]


class UpdateContactFlowContentRequestTypeDef(TypedDict):
    InstanceId: str
    ContactFlowId: str
    Content: str


class UpdateContactFlowMetadataRequestTypeDef(TypedDict):
    InstanceId: str
    ContactFlowId: str
    Name: NotRequired[str]
    Description: NotRequired[str]
    ContactFlowState: NotRequired[ContactFlowStateType]


class UpdateContactFlowModuleAliasRequestTypeDef(TypedDict):
    InstanceId: str
    ContactFlowModuleId: str
    AliasId: str
    Name: NotRequired[str]
    Description: NotRequired[str]
    ContactFlowModuleVersion: NotRequired[int]


class UpdateContactFlowModuleContentRequestTypeDef(TypedDict):
    InstanceId: str
    ContactFlowModuleId: str
    Content: NotRequired[str]
    Settings: NotRequired[str]


class UpdateContactFlowModuleMetadataRequestTypeDef(TypedDict):
    InstanceId: str
    ContactFlowModuleId: str
    Name: NotRequired[str]
    Description: NotRequired[str]
    State: NotRequired[ContactFlowModuleStateType]


class UpdateContactFlowNameRequestTypeDef(TypedDict):
    InstanceId: str
    ContactFlowId: str
    Name: NotRequired[str]
    Description: NotRequired[str]


class UpdateContactTaskTemplateRequestTypeDef(TypedDict):
    InstanceId: str
    TaskTemplateId: str
    ContactId: str


class UpdateCrossRegionRoutingRequestTypeDef(TypedDict):
    InstanceId: str
    IsolatedAll: bool


class UpdateDataTableMetadataRequestTypeDef(TypedDict):
    InstanceId: str
    DataTableId: str
    Name: str
    ValueLockLevel: DataTableLockLevelType
    TimeZone: str
    Description: NotRequired[str]


class UpdateEmailAddressMetadataRequestTypeDef(TypedDict):
    InstanceId: str
    EmailAddressId: str
    Description: NotRequired[str]
    DisplayName: NotRequired[str]
    ClientToken: NotRequired[str]


class UpdateInstanceAttributeRequestTypeDef(TypedDict):
    InstanceId: str
    AttributeType: InstanceAttributeTypeType
    Value: str
    ClientToken: NotRequired[str]


class UpdateMetricMetadataRequestTypeDef(TypedDict):
    InstanceId: str
    MetricId: str
    Name: NotRequired[str]
    Description: NotRequired[str]


class UpdateNotificationContentRequestTypeDef(TypedDict):
    InstanceId: str
    NotificationId: str
    Content: Mapping[LocaleCodeType, str]


class UpdateOutboundRawMessageTypeDef(TypedDict):
    Body: str
    ContentType: str


class UpdateParticipantAuthenticationRequestTypeDef(TypedDict):
    State: str
    InstanceId: str
    Code: NotRequired[str]
    Error: NotRequired[str]
    ErrorDescription: NotRequired[str]


class UpdatePhoneNumberMetadataRequestTypeDef(TypedDict):
    PhoneNumberId: str
    PhoneNumberDescription: NotRequired[str]
    ClientToken: NotRequired[str]


class UpdatePhoneNumberRequestTypeDef(TypedDict):
    PhoneNumberId: str
    TargetArn: NotRequired[str]
    InstanceId: NotRequired[str]
    ClientToken: NotRequired[str]


class UpdatePromptRequestTypeDef(TypedDict):
    InstanceId: str
    PromptId: str
    Name: NotRequired[str]
    Description: NotRequired[str]
    S3Uri: NotRequired[str]


class UpdateQueueHoursOfOperationRequestTypeDef(TypedDict):
    InstanceId: str
    QueueId: str
    HoursOfOperationId: str


class UpdateQueueMaxContactsRequestTypeDef(TypedDict):
    InstanceId: str
    QueueId: str
    MaxContacts: NotRequired[int]


class UpdateQueueNameRequestTypeDef(TypedDict):
    InstanceId: str
    QueueId: str
    Name: NotRequired[str]
    Description: NotRequired[str]


class UpdateQueueStatusRequestTypeDef(TypedDict):
    InstanceId: str
    QueueId: str
    Status: QueueStatusType


class UpdateQuickConnectNameRequestTypeDef(TypedDict):
    InstanceId: str
    QuickConnectId: str
    Name: NotRequired[str]
    Description: NotRequired[str]


class UpdateRoutingProfileAgentAvailabilityTimerRequestTypeDef(TypedDict):
    InstanceId: str
    RoutingProfileId: str
    AgentAvailabilityTimer: AgentAvailabilityTimerType


class UpdateRoutingProfileDefaultOutboundQueueRequestTypeDef(TypedDict):
    InstanceId: str
    RoutingProfileId: str
    DefaultOutboundQueueId: str


class UpdateRoutingProfileNameRequestTypeDef(TypedDict):
    InstanceId: str
    RoutingProfileId: str
    Name: NotRequired[str]
    Description: NotRequired[str]


class UpdateUserHierarchyGroupNameRequestTypeDef(TypedDict):
    Name: str
    HierarchyGroupId: str
    InstanceId: str


class UpdateUserHierarchyRequestTypeDef(TypedDict):
    UserId: str
    InstanceId: str
    HierarchyGroupId: NotRequired[str]


class UpdateUserRoutingProfileRequestTypeDef(TypedDict):
    RoutingProfileId: str
    UserId: str
    InstanceId: str


class UpdateUserSecurityProfilesRequestTypeDef(TypedDict):
    SecurityProfileIds: Sequence[str]
    UserId: str
    InstanceId: str


class UpdateViewMetadataRequestTypeDef(TypedDict):
    InstanceId: str
    ViewId: str
    Name: NotRequired[str]
    Description: NotRequired[str]


class UpdateWorkspaceMetadataRequestTypeDef(TypedDict):
    InstanceId: str
    WorkspaceId: str
    Name: NotRequired[str]
    Description: NotRequired[str]
    Title: NotRequired[str]


class UpdateWorkspacePageRequestTypeDef(TypedDict):
    InstanceId: str
    WorkspaceId: str
    Page: str
    NewPage: NotRequired[str]
    ResourceArn: NotRequired[str]
    Slug: NotRequired[str]
    InputData: NotRequired[str]


class UpdateWorkspaceVisibilityRequestTypeDef(TypedDict):
    InstanceId: str
    WorkspaceId: str
    Visibility: VisibilityType


class UserReferenceTypeDef(TypedDict):
    Id: NotRequired[str]
    Arn: NotRequired[str]


class UserIdentityInfoLiteTypeDef(TypedDict):
    FirstName: NotRequired[str]
    LastName: NotRequired[str]


class ValidationEnumOutputTypeDef(TypedDict):
    Strict: NotRequired[bool]
    Values: NotRequired[list[str]]


class ValidationEnumTypeDef(TypedDict):
    Strict: NotRequired[bool]
    Values: NotRequired[Sequence[str]]


class ViewContentTypeDef(TypedDict):
    InputSchema: NotRequired[str]
    Template: NotRequired[str]
    Actions: NotRequired[list[str]]


class RuleSummaryTypeDef(TypedDict):
    Name: str
    RuleId: str
    RuleArn: str
    EventSourceName: EventSourceNameType
    PublishStatus: RulePublishStatusType
    ActionSummaries: list[ActionSummaryTypeDef]
    CreatedTime: datetime
    LastUpdatedTime: datetime
    RuleCapabilityTiers: NotRequired[list[Literal["GenerativeAI"]]]


class ActivateEvaluationFormResponseTypeDef(TypedDict):
    EvaluationFormId: str
    EvaluationFormArn: str
    EvaluationFormVersion: int
    ResponseMetadata: ResponseMetadataTypeDef


class AssociateAnalyticsDataSetResponseTypeDef(TypedDict):
    DataSetId: str
    TargetAccountId: str
    ResourceShareId: str
    ResourceShareArn: str
    ResponseMetadata: ResponseMetadataTypeDef


class AssociateInstanceStorageConfigResponseTypeDef(TypedDict):
    AssociationId: str
    ResponseMetadata: ResponseMetadataTypeDef


class AssociateSecurityKeyResponseTypeDef(TypedDict):
    AssociationId: str
    ResponseMetadata: ResponseMetadataTypeDef


class ClaimPhoneNumberResponseTypeDef(TypedDict):
    PhoneNumberId: str
    PhoneNumberArn: str
    ResponseMetadata: ResponseMetadataTypeDef


class CreateAgentStatusResponseTypeDef(TypedDict):
    AgentStatusARN: str
    AgentStatusId: str
    ResponseMetadata: ResponseMetadataTypeDef


class CreateAnalyticsDashboardResponseTypeDef(TypedDict):
    DashboardArn: str
    DashboardId: str
    ResponseMetadata: ResponseMetadataTypeDef


class CreateAnalyticsWidgetResponseTypeDef(TypedDict):
    WidgetArn: str
    WidgetId: str
    ResponseMetadata: ResponseMetadataTypeDef


class CreateAttachedFileResponseTypeDef(TypedDict):
    FileArn: str
    FileId: str
    CreationTime: str
    FileStatus: FileStatusTypeType
    ResponseMetadata: ResponseMetadataTypeDef


class CreateAuthCodeResponseTypeDef(TypedDict):
    AuthCode: str
    SessionId: str
    EntityType: Literal["CUSTOMER_PROFILE"]
    EntityId: str
    ResponseMetadata: ResponseMetadataTypeDef


class CreateContactFlowAliasResponseTypeDef(TypedDict):
    ContactFlowArn: str
    Id: str
    ResponseMetadata: ResponseMetadataTypeDef


class CreateContactFlowModuleAliasResponseTypeDef(TypedDict):
    ContactFlowModuleArn: str
    Id: str
    ResponseMetadata: ResponseMetadataTypeDef


class CreateContactFlowModuleResponseTypeDef(TypedDict):
    Id: str
    Arn: str
    ResponseMetadata: ResponseMetadataTypeDef


class CreateContactFlowModuleVersionResponseTypeDef(TypedDict):
    ContactFlowModuleArn: str
    Version: int
    ResponseMetadata: ResponseMetadataTypeDef


class CreateContactFlowResponseTypeDef(TypedDict):
    ContactFlowId: str
    ContactFlowArn: str
    FlowContentSha256: str
    ResponseMetadata: ResponseMetadataTypeDef


class CreateContactFlowVersionResponseTypeDef(TypedDict):
    ContactFlowArn: str
    Version: int
    ResponseMetadata: ResponseMetadataTypeDef


class CreateContactResponseTypeDef(TypedDict):
    ContactId: str
    ContactArn: str
    ResponseMetadata: ResponseMetadataTypeDef


class CreateEmailAddressResponseTypeDef(TypedDict):
    EmailAddressId: str
    EmailAddressArn: str
    ResponseMetadata: ResponseMetadataTypeDef


class CreateEvaluationFormResponseTypeDef(TypedDict):
    EvaluationFormId: str
    EvaluationFormArn: str
    ResponseMetadata: ResponseMetadataTypeDef


class CreateExtractionDefinitionResponseTypeDef(TypedDict):
    ExtractionDefinitionArn: str
    ExtractionDefinitionId: str
    ResponseMetadata: ResponseMetadataTypeDef


class CreateHoursOfOperationOverrideResponseTypeDef(TypedDict):
    HoursOfOperationOverrideId: str
    ResponseMetadata: ResponseMetadataTypeDef


class CreateHoursOfOperationResponseTypeDef(TypedDict):
    HoursOfOperationId: str
    HoursOfOperationArn: str
    ResponseMetadata: ResponseMetadataTypeDef


class CreateInstanceResponseTypeDef(TypedDict):
    Id: str
    Arn: str
    ResponseMetadata: ResponseMetadataTypeDef


class CreateIntegrationAssociationResponseTypeDef(TypedDict):
    IntegrationAssociationId: str
    IntegrationAssociationArn: str
    ResponseMetadata: ResponseMetadataTypeDef


class CreateMetricResponseTypeDef(TypedDict):
    MetricArn: str
    MetricId: str
    ResponseMetadata: ResponseMetadataTypeDef


class CreateNotificationResponseTypeDef(TypedDict):
    NotificationId: str
    NotificationArn: str
    ResponseMetadata: ResponseMetadataTypeDef


class CreatePersistentContactAssociationResponseTypeDef(TypedDict):
    ContinuedFromContactId: str
    ResponseMetadata: ResponseMetadataTypeDef


class CreatePromptResponseTypeDef(TypedDict):
    PromptARN: str
    PromptId: str
    ResponseMetadata: ResponseMetadataTypeDef


class CreatePushNotificationRegistrationResponseTypeDef(TypedDict):
    RegistrationId: str
    ResponseMetadata: ResponseMetadataTypeDef


class CreateQueueResponseTypeDef(TypedDict):
    QueueArn: str
    QueueId: str
    ResponseMetadata: ResponseMetadataTypeDef


class CreateQuickConnectResponseTypeDef(TypedDict):
    QuickConnectARN: str
    QuickConnectId: str
    ResponseMetadata: ResponseMetadataTypeDef


class CreateRoutingProfileResponseTypeDef(TypedDict):
    RoutingProfileArn: str
    RoutingProfileId: str
    ResponseMetadata: ResponseMetadataTypeDef


class CreateRuleResponseTypeDef(TypedDict):
    RuleArn: str
    RuleId: str
    ResponseMetadata: ResponseMetadataTypeDef


class CreateSecurityProfileResponseTypeDef(TypedDict):
    SecurityProfileId: str
    SecurityProfileArn: str
    ResponseMetadata: ResponseMetadataTypeDef


class CreateTaskTemplateResponseTypeDef(TypedDict):
    Id: str
    Arn: str
    ResponseMetadata: ResponseMetadataTypeDef


class CreateTestCaseResponseTypeDef(TypedDict):
    TestCaseId: str
    TestCaseArn: str
    ResponseMetadata: ResponseMetadataTypeDef


class CreateTrafficDistributionGroupResponseTypeDef(TypedDict):
    Id: str
    Arn: str
    ResponseMetadata: ResponseMetadataTypeDef


class CreateUseCaseResponseTypeDef(TypedDict):
    UseCaseId: str
    UseCaseArn: str
    ResponseMetadata: ResponseMetadataTypeDef


class CreateUserHierarchyGroupResponseTypeDef(TypedDict):
    HierarchyGroupId: str
    HierarchyGroupArn: str
    ResponseMetadata: ResponseMetadataTypeDef


class CreateUserResponseTypeDef(TypedDict):
    UserId: str
    UserArn: str
    ResponseMetadata: ResponseMetadataTypeDef


class CreateVocabularyResponseTypeDef(TypedDict):
    VocabularyArn: str
    VocabularyId: str
    State: VocabularyStateType
    ResponseMetadata: ResponseMetadataTypeDef


class CreateWorkspaceResponseTypeDef(TypedDict):
    WorkspaceId: str
    WorkspaceArn: str
    ResponseMetadata: ResponseMetadataTypeDef


class DeactivateEvaluationFormResponseTypeDef(TypedDict):
    EvaluationFormId: str
    EvaluationFormArn: str
    EvaluationFormVersion: int
    ResponseMetadata: ResponseMetadataTypeDef


class DeleteVocabularyResponseTypeDef(TypedDict):
    VocabularyArn: str
    VocabularyId: str
    State: VocabularyStateType
    ResponseMetadata: ResponseMetadataTypeDef


class EmptyResponseMetadataTypeDef(TypedDict):
    ResponseMetadata: ResponseMetadataTypeDef


class GetContactAttributesResponseTypeDef(TypedDict):
    Attributes: dict[str, str]
    ResponseMetadata: ResponseMetadataTypeDef


class GetCrossRegionRoutingResponseTypeDef(TypedDict):
    IsolatedRegions: list[str]
    ResponseMetadata: ResponseMetadataTypeDef


class GetFlowAssociationResponseTypeDef(TypedDict):
    ResourceId: str
    FlowId: str
    ResourceType: FlowAssociationResourceTypeType
    ResponseMetadata: ResponseMetadataTypeDef


class GetPromptFileResponseTypeDef(TypedDict):
    PromptPresignedUrl: str
    LastModifiedTime: datetime
    LastModifiedRegion: str
    ResponseMetadata: ResponseMetadataTypeDef


class ImportPhoneNumberResponseTypeDef(TypedDict):
    PhoneNumberId: str
    PhoneNumberArn: str
    ResponseMetadata: ResponseMetadataTypeDef


class ListApprovedOriginsResponseTypeDef(TypedDict):
    Origins: list[str]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class ListLambdaFunctionsResponseTypeDef(TypedDict):
    LambdaFunctions: list[str]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class ListSecurityProfileAIAgentsResponseTypeDef(TypedDict):
    AllowedAIAgents: list[AIAgentTypeDef]
    LastModifiedTime: datetime
    LastModifiedRegion: str
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class ListSecurityProfilePermissionsResponseTypeDef(TypedDict):
    Permissions: list[str]
    LastModifiedTime: datetime
    LastModifiedRegion: str
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class ListTagsForResourceResponseTypeDef(TypedDict):
    tags: dict[str, str]
    ResponseMetadata: ResponseMetadataTypeDef


class MonitorContactResponseTypeDef(TypedDict):
    ContactId: str
    ContactArn: str
    ResponseMetadata: ResponseMetadataTypeDef


class ReplicateInstanceResponseTypeDef(TypedDict):
    Id: str
    Arn: str
    ResponseMetadata: ResponseMetadataTypeDef


class SendChatIntegrationEventResponseTypeDef(TypedDict):
    InitialContactId: str
    NewChatCreated: bool
    ResponseMetadata: ResponseMetadataTypeDef


class StartAssistantContactResponseTypeDef(TypedDict):
    ContactId: str
    ParticipantId: str
    ParticipantToken: str
    ContinuedFromContactId: str
    ResponseMetadata: ResponseMetadataTypeDef


class StartContactConversationalAnalyticsJobResponseTypeDef(TypedDict):
    InstanceId: str
    ContactId: str
    ResponseMetadata: ResponseMetadataTypeDef


class StartContactEvaluationResponseTypeDef(TypedDict):
    EvaluationId: str
    EvaluationArn: str
    ResponseMetadata: ResponseMetadataTypeDef


class StartContactStreamingResponseTypeDef(TypedDict):
    StreamingId: str
    ResponseMetadata: ResponseMetadataTypeDef


class StartEmailContactResponseTypeDef(TypedDict):
    ContactId: str
    ResponseMetadata: ResponseMetadataTypeDef


class StartEvaluationFormValidationResponseTypeDef(TypedDict):
    EvaluationFormId: str
    EvaluationFormArn: str
    EvaluationFormVersion: int
    ResponseMetadata: ResponseMetadataTypeDef


class StartOutboundChatContactResponseTypeDef(TypedDict):
    ContactId: str
    ResponseMetadata: ResponseMetadataTypeDef


class StartOutboundEmailContactResponseTypeDef(TypedDict):
    ContactId: str
    ResponseMetadata: ResponseMetadataTypeDef


class StartOutboundVoiceContactResponseTypeDef(TypedDict):
    ContactId: str
    ResponseMetadata: ResponseMetadataTypeDef


class StartTaskContactResponseTypeDef(TypedDict):
    ContactId: str
    ResponseMetadata: ResponseMetadataTypeDef


class StartTestCaseExecutionResponseTypeDef(TypedDict):
    TestCaseExecutionId: str
    TestCaseId: str
    Status: TestCaseExecutionStatusType
    ResponseMetadata: ResponseMetadataTypeDef


class SubmitContactEvaluationResponseTypeDef(TypedDict):
    EvaluationId: str
    EvaluationArn: str
    ResponseMetadata: ResponseMetadataTypeDef


class TransferContactResponseTypeDef(TypedDict):
    ContactId: str
    ContactArn: str
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateContactEvaluationResponseTypeDef(TypedDict):
    EvaluationId: str
    EvaluationArn: str
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateEmailAddressMetadataResponseTypeDef(TypedDict):
    EmailAddressId: str
    EmailAddressArn: str
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateEvaluationFormResponseTypeDef(TypedDict):
    EvaluationFormId: str
    EvaluationFormArn: str
    EvaluationFormVersion: int
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateOutboundEmailContactMessageResponseTypeDef(TypedDict):
    ContactId: str
    ResponseMetadata: ResponseMetadataTypeDef


class UpdatePhoneNumberResponseTypeDef(TypedDict):
    PhoneNumberId: str
    PhoneNumberArn: str
    ResponseMetadata: ResponseMetadataTypeDef


class UpdatePromptResponseTypeDef(TypedDict):
    PromptARN: str
    PromptId: str
    ResponseMetadata: ResponseMetadataTypeDef


class AdditionalEmailRecipientsTypeDef(TypedDict):
    ToList: NotRequired[list[EmailRecipientTypeDef]]
    CcList: NotRequired[list[EmailRecipientTypeDef]]


class AfterContactWorkConfigPerChannelTypeDef(TypedDict):
    Channel: ChannelType
    AfterContactWorkConfig: AfterContactWorkConfigTypeDef
    AgentFirstCallbackAfterContactWorkConfig: NotRequired[AfterContactWorkConfigTypeDef]


class AgentConfigOutputTypeDef(TypedDict):
    Distributions: list[DistributionTypeDef]


class AgentConfigTypeDef(TypedDict):
    Distributions: Sequence[DistributionTypeDef]


class TelephonyConfigOutputTypeDef(TypedDict):
    Distributions: list[DistributionTypeDef]


class TelephonyConfigTypeDef(TypedDict):
    Distributions: Sequence[DistributionTypeDef]


class AgentContactReferenceTypeDef(TypedDict):
    ContactId: NotRequired[str]
    Channel: NotRequired[ChannelType]
    InitiationMethod: NotRequired[ContactInitiationMethodType]
    AgentContactState: NotRequired[ContactStateType]
    StateStartTimestamp: NotRequired[datetime]
    ConnectedToAgentTimestamp: NotRequired[datetime]
    Queue: NotRequired[QueueReferenceTypeDef]


class HierarchyGroupsTypeDef(TypedDict):
    Level1: NotRequired[AgentHierarchyGroupTypeDef]
    Level2: NotRequired[AgentHierarchyGroupTypeDef]
    Level3: NotRequired[AgentHierarchyGroupTypeDef]
    Level4: NotRequired[AgentHierarchyGroupTypeDef]
    Level5: NotRequired[AgentHierarchyGroupTypeDef]


class AllowedCapabilitiesTypeDef(TypedDict):
    Customer: NotRequired[ParticipantCapabilitiesTypeDef]
    Agent: NotRequired[ParticipantCapabilitiesTypeDef]


class CustomerTypeDef(TypedDict):
    DeviceInfo: NotRequired[DeviceInfoTypeDef]
    Capabilities: NotRequired[ParticipantCapabilitiesTypeDef]


class ParticipantDetailsToAddTypeDef(TypedDict):
    ParticipantRole: NotRequired[ParticipantRoleType]
    DisplayName: NotRequired[str]
    ParticipantCapabilities: NotRequired[ParticipantCapabilitiesTypeDef]


class AgentQualityMetricsTypeDef(TypedDict):
    Audio: NotRequired[AudioQualityMetricsInfoTypeDef]


class CustomerQualityMetricsTypeDef(TypedDict):
    Audio: NotRequired[AudioQualityMetricsInfoTypeDef]


class AgentStatusSearchCriteriaPaginatorTypeDef(TypedDict):
    OrConditions: NotRequired[Sequence[Mapping[str, Any]]]
    AndConditions: NotRequired[Sequence[Mapping[str, Any]]]
    StringCondition: NotRequired[StringConditionTypeDef]


class AgentStatusSearchCriteriaTypeDef(TypedDict):
    OrConditions: NotRequired[Sequence[Mapping[str, Any]]]
    AndConditions: NotRequired[Sequence[Mapping[str, Any]]]
    StringCondition: NotRequired[StringConditionTypeDef]


class ContactFlowModuleSearchCriteriaPaginatorTypeDef(TypedDict):
    OrConditions: NotRequired[Sequence[Mapping[str, Any]]]
    AndConditions: NotRequired[Sequence[Mapping[str, Any]]]
    StringCondition: NotRequired[StringConditionTypeDef]
    StateCondition: NotRequired[ContactFlowModuleStateType]
    StatusCondition: NotRequired[ContactFlowModuleStatusType]


class ContactFlowModuleSearchCriteriaTypeDef(TypedDict):
    OrConditions: NotRequired[Sequence[Mapping[str, Any]]]
    AndConditions: NotRequired[Sequence[Mapping[str, Any]]]
    StringCondition: NotRequired[StringConditionTypeDef]
    StateCondition: NotRequired[ContactFlowModuleStateType]
    StatusCondition: NotRequired[ContactFlowModuleStatusType]


class ContactFlowSearchCriteriaPaginatorTypeDef(TypedDict):
    OrConditions: NotRequired[Sequence[Mapping[str, Any]]]
    AndConditions: NotRequired[Sequence[Mapping[str, Any]]]
    StringCondition: NotRequired[StringConditionTypeDef]
    TypeCondition: NotRequired[ContactFlowTypeType]
    StateCondition: NotRequired[ContactFlowStateType]
    StatusCondition: NotRequired[ContactFlowStatusType]


class ContactFlowSearchCriteriaTypeDef(TypedDict):
    OrConditions: NotRequired[Sequence[Mapping[str, Any]]]
    AndConditions: NotRequired[Sequence[Mapping[str, Any]]]
    StringCondition: NotRequired[StringConditionTypeDef]
    TypeCondition: NotRequired[ContactFlowTypeType]
    StateCondition: NotRequired[ContactFlowStateType]
    StatusCondition: NotRequired[ContactFlowStatusType]


class DataTableSearchCriteriaPaginatorTypeDef(TypedDict):
    OrConditions: NotRequired[Sequence[Mapping[str, Any]]]
    AndConditions: NotRequired[Sequence[Mapping[str, Any]]]
    StringCondition: NotRequired[StringConditionTypeDef]


class DataTableSearchCriteriaTypeDef(TypedDict):
    OrConditions: NotRequired[Sequence[Mapping[str, Any]]]
    AndConditions: NotRequired[Sequence[Mapping[str, Any]]]
    StringCondition: NotRequired[StringConditionTypeDef]


class EmailAddressSearchCriteriaTypeDef(TypedDict):
    OrConditions: NotRequired[Sequence[Mapping[str, Any]]]
    AndConditions: NotRequired[Sequence[Mapping[str, Any]]]
    StringCondition: NotRequired[StringConditionTypeDef]


class HoursOfOperationSearchCriteriaPaginatorTypeDef(TypedDict):
    OrConditions: NotRequired[Sequence[Mapping[str, Any]]]
    AndConditions: NotRequired[Sequence[Mapping[str, Any]]]
    StringCondition: NotRequired[StringConditionTypeDef]


class HoursOfOperationSearchCriteriaTypeDef(TypedDict):
    OrConditions: NotRequired[Sequence[Mapping[str, Any]]]
    AndConditions: NotRequired[Sequence[Mapping[str, Any]]]
    StringCondition: NotRequired[StringConditionTypeDef]


class NotificationSearchCriteriaTypeDef(TypedDict):
    OrConditions: NotRequired[Sequence[Mapping[str, Any]]]
    AndConditions: NotRequired[Sequence[Mapping[str, Any]]]
    StringCondition: NotRequired[StringConditionTypeDef]


class PredefinedAttributeSearchCriteriaPaginatorTypeDef(TypedDict):
    OrConditions: NotRequired[Sequence[Mapping[str, Any]]]
    AndConditions: NotRequired[Sequence[Mapping[str, Any]]]
    StringCondition: NotRequired[StringConditionTypeDef]


class PredefinedAttributeSearchCriteriaTypeDef(TypedDict):
    OrConditions: NotRequired[Sequence[Mapping[str, Any]]]
    AndConditions: NotRequired[Sequence[Mapping[str, Any]]]
    StringCondition: NotRequired[StringConditionTypeDef]


class PromptSearchCriteriaPaginatorTypeDef(TypedDict):
    OrConditions: NotRequired[Sequence[Mapping[str, Any]]]
    AndConditions: NotRequired[Sequence[Mapping[str, Any]]]
    StringCondition: NotRequired[StringConditionTypeDef]


class PromptSearchCriteriaTypeDef(TypedDict):
    OrConditions: NotRequired[Sequence[Mapping[str, Any]]]
    AndConditions: NotRequired[Sequence[Mapping[str, Any]]]
    StringCondition: NotRequired[StringConditionTypeDef]


class QueueSearchCriteriaPaginatorTypeDef(TypedDict):
    OrConditions: NotRequired[Sequence[Mapping[str, Any]]]
    AndConditions: NotRequired[Sequence[Mapping[str, Any]]]
    StringCondition: NotRequired[StringConditionTypeDef]
    QueueTypeCondition: NotRequired[Literal["STANDARD"]]


class QueueSearchCriteriaTypeDef(TypedDict):
    OrConditions: NotRequired[Sequence[Mapping[str, Any]]]
    AndConditions: NotRequired[Sequence[Mapping[str, Any]]]
    StringCondition: NotRequired[StringConditionTypeDef]
    QueueTypeCondition: NotRequired[Literal["STANDARD"]]


class QuickConnectSearchCriteriaPaginatorTypeDef(TypedDict):
    OrConditions: NotRequired[Sequence[Mapping[str, Any]]]
    AndConditions: NotRequired[Sequence[Mapping[str, Any]]]
    StringCondition: NotRequired[StringConditionTypeDef]


class QuickConnectSearchCriteriaTypeDef(TypedDict):
    OrConditions: NotRequired[Sequence[Mapping[str, Any]]]
    AndConditions: NotRequired[Sequence[Mapping[str, Any]]]
    StringCondition: NotRequired[StringConditionTypeDef]


class RoutingProfileSearchCriteriaPaginatorTypeDef(TypedDict):
    OrConditions: NotRequired[Sequence[Mapping[str, Any]]]
    AndConditions: NotRequired[Sequence[Mapping[str, Any]]]
    StringCondition: NotRequired[StringConditionTypeDef]


class RoutingProfileSearchCriteriaTypeDef(TypedDict):
    OrConditions: NotRequired[Sequence[Mapping[str, Any]]]
    AndConditions: NotRequired[Sequence[Mapping[str, Any]]]
    StringCondition: NotRequired[StringConditionTypeDef]


class RulesSearchCriteriaPaginatorTypeDef(TypedDict):
    OrConditions: NotRequired[Sequence[Mapping[str, Any]]]
    AndConditions: NotRequired[Sequence[Mapping[str, Any]]]
    StringCondition: NotRequired[StringConditionTypeDef]


class RulesSearchCriteriaTypeDef(TypedDict):
    OrConditions: NotRequired[Sequence[Mapping[str, Any]]]
    AndConditions: NotRequired[Sequence[Mapping[str, Any]]]
    StringCondition: NotRequired[StringConditionTypeDef]


class SecurityProfileSearchCriteriaPaginatorTypeDef(TypedDict):
    OrConditions: NotRequired[Sequence[Mapping[str, Any]]]
    AndConditions: NotRequired[Sequence[Mapping[str, Any]]]
    StringCondition: NotRequired[StringConditionTypeDef]


class SecurityProfileSearchCriteriaTypeDef(TypedDict):
    OrConditions: NotRequired[Sequence[Mapping[str, Any]]]
    AndConditions: NotRequired[Sequence[Mapping[str, Any]]]
    StringCondition: NotRequired[StringConditionTypeDef]


class TaskTemplateSearchCriteriaPaginatorTypeDef(TypedDict):
    OrConditions: NotRequired[Sequence[Mapping[str, Any]]]
    AndConditions: NotRequired[Sequence[Mapping[str, Any]]]
    StringCondition: NotRequired[StringConditionTypeDef]


class TaskTemplateSearchCriteriaTypeDef(TypedDict):
    OrConditions: NotRequired[Sequence[Mapping[str, Any]]]
    AndConditions: NotRequired[Sequence[Mapping[str, Any]]]
    StringCondition: NotRequired[StringConditionTypeDef]


class TestCaseSearchCriteriaPaginatorTypeDef(TypedDict):
    OrConditions: NotRequired[Sequence[Mapping[str, Any]]]
    AndConditions: NotRequired[Sequence[Mapping[str, Any]]]
    StringCondition: NotRequired[StringConditionTypeDef]
    StatusCondition: NotRequired[TestCaseStatusType]


class TestCaseSearchCriteriaTypeDef(TypedDict):
    OrConditions: NotRequired[Sequence[Mapping[str, Any]]]
    AndConditions: NotRequired[Sequence[Mapping[str, Any]]]
    StringCondition: NotRequired[StringConditionTypeDef]
    StatusCondition: NotRequired[TestCaseStatusType]


class UserHierarchyGroupSearchCriteriaPaginatorTypeDef(TypedDict):
    OrConditions: NotRequired[Sequence[Mapping[str, Any]]]
    AndConditions: NotRequired[Sequence[Mapping[str, Any]]]
    StringCondition: NotRequired[StringConditionTypeDef]


class UserHierarchyGroupSearchCriteriaTypeDef(TypedDict):
    OrConditions: NotRequired[Sequence[Mapping[str, Any]]]
    AndConditions: NotRequired[Sequence[Mapping[str, Any]]]
    StringCondition: NotRequired[StringConditionTypeDef]


class ViewSearchCriteriaPaginatorTypeDef(TypedDict):
    OrConditions: NotRequired[Sequence[Mapping[str, Any]]]
    AndConditions: NotRequired[Sequence[Mapping[str, Any]]]
    StringCondition: NotRequired[StringConditionTypeDef]
    ViewTypeCondition: NotRequired[ViewTypeType]
    ViewStatusCondition: NotRequired[ViewStatusType]


class ViewSearchCriteriaTypeDef(TypedDict):
    OrConditions: NotRequired[Sequence[Mapping[str, Any]]]
    AndConditions: NotRequired[Sequence[Mapping[str, Any]]]
    StringCondition: NotRequired[StringConditionTypeDef]
    ViewTypeCondition: NotRequired[ViewTypeType]
    ViewStatusCondition: NotRequired[ViewStatusType]


class WorkspaceAssociationSearchCriteriaPaginatorTypeDef(TypedDict):
    OrConditions: NotRequired[Sequence[Mapping[str, Any]]]
    AndConditions: NotRequired[Sequence[Mapping[str, Any]]]
    StringCondition: NotRequired[StringConditionTypeDef]


class WorkspaceAssociationSearchCriteriaTypeDef(TypedDict):
    OrConditions: NotRequired[Sequence[Mapping[str, Any]]]
    AndConditions: NotRequired[Sequence[Mapping[str, Any]]]
    StringCondition: NotRequired[StringConditionTypeDef]


class WorkspaceSearchCriteriaPaginatorTypeDef(TypedDict):
    OrConditions: NotRequired[Sequence[Mapping[str, Any]]]
    AndConditions: NotRequired[Sequence[Mapping[str, Any]]]
    StringCondition: NotRequired[StringConditionTypeDef]


class WorkspaceSearchCriteriaTypeDef(TypedDict):
    OrConditions: NotRequired[Sequence[Mapping[str, Any]]]
    AndConditions: NotRequired[Sequence[Mapping[str, Any]]]
    StringCondition: NotRequired[StringConditionTypeDef]


class ListAgentStatusResponseTypeDef(TypedDict):
    AgentStatusSummaryList: list[AgentStatusSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class DescribeAgentStatusResponseTypeDef(TypedDict):
    AgentStatus: AgentStatusTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class SearchAgentStatusesResponseTypeDef(TypedDict):
    AgentStatuses: list[AgentStatusTypeDef]
    ApproximateTotalCount: int
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class MatchCriteriaOutputTypeDef(TypedDict):
    AgentsCriteria: NotRequired[AgentsCriteriaOutputTypeDef]


AgentsCriteriaUnionTypeDef = Union[AgentsCriteriaTypeDef, AgentsCriteriaOutputTypeDef]


class AggregateReductionOutputTypeDef(TypedDict):
    Aggregates: list[EventAggregateTypeDef]


class AggregateReductionTypeDef(TypedDict):
    Aggregates: Sequence[EventAggregateTypeDef]


class WisdomInfoTypeDef(TypedDict):
    SessionArn: NotRequired[str]
    AiAgents: NotRequired[list[AiAgentInfoTypeDef]]


class AiAgentsCriteriaTypeDef(TypedDict):
    Criteria: NotRequired[Sequence[AiAgentSearchCriteriaTypeDef]]


class AssociateEmailAddressAliasRequestTypeDef(TypedDict):
    EmailAddressId: str
    InstanceId: str
    AliasConfiguration: AliasConfigurationTypeDef
    ClientToken: NotRequired[str]


class DescribeEmailAddressResponseTypeDef(TypedDict):
    EmailAddressId: str
    EmailAddressArn: str
    EmailAddress: str
    DisplayName: str
    Description: str
    CreateTimestamp: str
    ModifiedTimestamp: str
    AliasConfigurations: list[AliasConfigurationTypeDef]
    Tags: dict[str, str]
    ResponseMetadata: ResponseMetadataTypeDef


class DisassociateEmailAddressAliasRequestTypeDef(TypedDict):
    EmailAddressId: str
    InstanceId: str
    AliasConfiguration: AliasConfigurationTypeDef
    ClientToken: NotRequired[str]


class EmailAddressMetadataTypeDef(TypedDict):
    EmailAddressId: NotRequired[str]
    EmailAddressArn: NotRequired[str]
    EmailAddress: NotRequired[str]
    Description: NotRequired[str]
    DisplayName: NotRequired[str]
    AliasConfigurations: NotRequired[list[AliasConfigurationTypeDef]]


class ExtensionConfigurationOutputTypeDef(TypedDict):
    AllowedExtensions: list[AllowedExtensionTypeDef]


class ExtensionConfigurationTypeDef(TypedDict):
    AllowedExtensions: Sequence[AllowedExtensionTypeDef]


class AnalyticsConfigurationTypeDef(TypedDict):
    LanguageConfiguration: LanguageConfigurationTypeDef
    RedactionConfiguration: RedactionConfigurationTypeDef
    SentimentConfiguration: SentimentConfigurationTypeDef
    SummaryConfiguration: SummaryConfigurationTypeDef
    RulesConfiguration: RulesConfigurationTypeDef


class AttachedFileTypeDef(TypedDict):
    CreationTime: str
    FileArn: str
    FileId: str
    FileName: str
    FileSizeInBytes: int
    FileStatus: FileStatusTypeType
    CreatedBy: NotRequired[CreatedByInfoTypeDef]
    FileUseCaseType: NotRequired[FileUseCaseTypeType]
    AssociatedResourceArn: NotRequired[str]
    Tags: NotRequired[dict[str, str]]


class StartAttachedFileUploadRequestTypeDef(TypedDict):
    InstanceId: str
    FileName: str
    FileSizeInBytes: int
    FileUseCaseType: FileUseCaseTypeType
    AssociatedResourceArn: str
    ClientToken: NotRequired[str]
    UrlExpiryInSeconds: NotRequired[int]
    CreatedBy: NotRequired[CreatedByInfoTypeDef]
    Tags: NotRequired[Mapping[str, str]]


class AnalyticsDashboardSearchCriteriaPaginatorTypeDef(TypedDict):
    OrConditions: NotRequired[Sequence[Mapping[str, Any]]]
    AndConditions: NotRequired[Sequence[Mapping[str, Any]]]
    StringCondition: NotRequired[StringConditionTypeDef]
    DateTimeCondition: NotRequired[DateTimeConditionTypeDef]


class AnalyticsDashboardSearchCriteriaTypeDef(TypedDict):
    OrConditions: NotRequired[Sequence[Mapping[str, Any]]]
    AndConditions: NotRequired[Sequence[Mapping[str, Any]]]
    StringCondition: NotRequired[StringConditionTypeDef]
    DateTimeCondition: NotRequired[DateTimeConditionTypeDef]


class AnalyticsWidgetSearchCriteriaPaginatorTypeDef(TypedDict):
    OrConditions: NotRequired[Sequence[Mapping[str, Any]]]
    AndConditions: NotRequired[Sequence[Mapping[str, Any]]]
    StringCondition: NotRequired[StringConditionTypeDef]
    DateTimeCondition: NotRequired[DateTimeConditionTypeDef]


class AnalyticsWidgetSearchCriteriaTypeDef(TypedDict):
    OrConditions: NotRequired[Sequence[Mapping[str, Any]]]
    AndConditions: NotRequired[Sequence[Mapping[str, Any]]]
    StringCondition: NotRequired[StringConditionTypeDef]
    DateTimeCondition: NotRequired[DateTimeConditionTypeDef]


class ListAnalyticsDashboardsResponseTypeDef(TypedDict):
    DashboardSummaryList: list[AnalyticsDashboardSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class ListAnalyticsDataAssociationsResponseTypeDef(TypedDict):
    Results: list[AnalyticsDataAssociationResultTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class ListAnalyticsDataLakeDataSetsResponseTypeDef(TypedDict):
    Results: list[AnalyticsDataSetsResultTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class AnalyticsMetricExpressionComponentOutputTypeDef(TypedDict):
    MetricId: NotRequired[str]
    SegmentId: NotRequired[str]
    Alias: NotRequired[str]
    Thresholds: NotRequired[list[MetricThresholdTypeDef]]
    MetricFilters: NotRequired[list[MetricFilterV2OutputTypeDef]]
    DropLastGrouping: NotRequired[bool]


AnalyticsMetricFilterConditionUnionTypeDef = Union[
    AnalyticsMetricFilterConditionTypeDef, AnalyticsMetricFilterConditionOutputTypeDef
]
AnalyticsNumberFilterConditionUnionTypeDef = Union[
    AnalyticsNumberFilterConditionTypeDef, AnalyticsNumberFilterConditionOutputTypeDef
]
AnalyticsStringFilterConditionUnionTypeDef = Union[
    AnalyticsStringFilterConditionTypeDef, AnalyticsStringFilterConditionOutputTypeDef
]


class AnalyticsTagFilterConditionOutputTypeDef(TypedDict):
    ResourceType: str
    Values: NotRequired[list[AnalyticsTagFilterValueTypeDef]]


class AnalyticsTagFilterConditionTypeDef(TypedDict):
    ResourceType: str
    Values: NotRequired[Sequence[AnalyticsTagFilterValueTypeDef]]


class ListAnalyticsWidgetsResponseTypeDef(TypedDict):
    WidgetSummaryList: list[AnalyticsWidgetSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class ListSecurityProfileApplicationsResponseTypeDef(TypedDict):
    Applications: list[ApplicationOutputTypeDef]
    LastModifiedTime: datetime
    LastModifiedRegion: str
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


ApplicationUnionTypeDef = Union[ApplicationTypeDef, ApplicationOutputTypeDef]


class AssociateLexBotRequestTypeDef(TypedDict):
    InstanceId: str
    LexBot: LexBotTypeDef
    ClientToken: NotRequired[str]


class ListLexBotsResponseTypeDef(TypedDict):
    LexBots: list[LexBotTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class AssociateBotRequestTypeDef(TypedDict):
    InstanceId: str
    LexBot: NotRequired[LexBotTypeDef]
    LexV2Bot: NotRequired[LexV2BotTypeDef]
    ClientToken: NotRequired[str]


class DisassociateBotRequestTypeDef(TypedDict):
    InstanceId: str
    LexBot: NotRequired[LexBotTypeDef]
    LexV2Bot: NotRequired[LexV2BotTypeDef]
    ClientToken: NotRequired[str]


class LexBotConfigTypeDef(TypedDict):
    LexBot: NotRequired[LexBotTypeDef]
    LexV2Bot: NotRequired[LexV2BotTypeDef]


class AssociateHoursOfOperationsRequestTypeDef(TypedDict):
    InstanceId: str
    HoursOfOperationId: str
    ParentHoursOfOperationConfigs: Sequence[ParentHoursOfOperationConfigTypeDef]


class AssociateQueueEmailAddressesRequestTypeDef(TypedDict):
    InstanceId: str
    QueueId: str
    EmailAddressesConfig: Sequence[EmailAddressConfigTypeDef]
    ClientToken: NotRequired[str]


class AssociateSecurityProfilesRequestTypeDef(TypedDict):
    InstanceId: str
    SecurityProfiles: Sequence[SecurityProfileItemTypeDef]
    EntityType: EntityTypeType
    EntityArn: str


class DisassociateSecurityProfilesRequestTypeDef(TypedDict):
    InstanceId: str
    SecurityProfiles: Sequence[SecurityProfileItemTypeDef]
    EntityType: EntityTypeType
    EntityArn: str


class ListEntitySecurityProfilesResponseTypeDef(TypedDict):
    SecurityProfiles: list[SecurityProfileItemTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class AssociateUserProficienciesRequestTypeDef(TypedDict):
    InstanceId: str
    UserId: str
    UserProficiencies: Sequence[UserProficiencyTypeDef]


class ListUserProficienciesResponseTypeDef(TypedDict):
    UserProficiencyList: list[UserProficiencyTypeDef]
    LastModifiedTime: datetime
    LastModifiedRegion: str
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class UpdateUserProficienciesRequestTypeDef(TypedDict):
    InstanceId: str
    UserId: str
    UserProficiencies: Sequence[UserProficiencyTypeDef]


class AssociateWorkspaceResponseTypeDef(TypedDict):
    SuccessfulList: list[SuccessfulBatchAssociationSummaryTypeDef]
    FailedList: list[FailedBatchAssociationSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class DisassociateWorkspaceResponseTypeDef(TypedDict):
    SuccessfulList: list[SuccessfulBatchAssociationSummaryTypeDef]
    FailedList: list[FailedBatchAssociationSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class ListAssociatedContactsResponseTypeDef(TypedDict):
    ContactSummaryList: list[AssociatedContactSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class AttributeAndConditionTypeDef(TypedDict):
    TagConditions: NotRequired[Sequence[TagConditionTypeDef]]
    HierarchyGroupCondition: NotRequired[HierarchyGroupConditionTypeDef]


class CategoriesAttributeAndConditionTypeDef(TypedDict):
    TagConditions: NotRequired[Sequence[TagConditionTypeDef]]


class CommonAttributeAndConditionTypeDef(TypedDict):
    TagConditions: NotRequired[Sequence[TagConditionTypeDef]]


class ControlPlaneTagFilterTypeDef(TypedDict):
    OrConditions: NotRequired[Sequence[Sequence[TagConditionTypeDef]]]
    AndConditions: NotRequired[Sequence[TagConditionTypeDef]]
    TagCondition: NotRequired[TagConditionTypeDef]


class RuleAttributeAndConditionTypeDef(TypedDict):
    TagConditions: NotRequired[Sequence[TagConditionTypeDef]]


class TaskTemplateAttributeAndConditionTypeDef(TypedDict):
    TagConditions: NotRequired[Sequence[TagConditionTypeDef]]


class DescribeInstanceAttributeResponseTypeDef(TypedDict):
    Attribute: AttributeTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class ListInstanceAttributesResponseTypeDef(TypedDict):
    Attributes: list[AttributeTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class MeetingFeaturesConfigurationTypeDef(TypedDict):
    Audio: NotRequired[AudioFeaturesTypeDef]


class CreateAuthCodeRequestTypeDef(TypedDict):
    InstanceId: str
    Scope: AuthScopeTypeDef
    SessionInactivityDurationMinutes: int
    MaxSessionDurationMinutes: NotRequired[int]


class ListAuthenticationProfilesResponseTypeDef(TypedDict):
    AuthenticationProfileSummaryList: list[AuthenticationProfileSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class DescribeAuthenticationProfileResponseTypeDef(TypedDict):
    AuthenticationProfile: AuthenticationProfileTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class SubmitAutoEvaluationActionDefinitionOutputTypeDef(TypedDict):
    EvaluationFormId: str
    ParticipantSelection: NotRequired[AutoEvaluationParticipantSelectionOutputTypeDef]


AutoEvaluationParticipantSelectionUnionTypeDef = Union[
    AutoEvaluationParticipantSelectionTypeDef, AutoEvaluationParticipantSelectionOutputTypeDef
]


class SearchAvailablePhoneNumbersResponseTypeDef(TypedDict):
    AvailableNumbersList: list[AvailableNumberSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class BatchAssociateAnalyticsDataSetResponseTypeDef(TypedDict):
    Created: list[AnalyticsDataAssociationResultTypeDef]
    Errors: list[ErrorResultTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class BatchDisassociateAnalyticsDataSetResponseTypeDef(TypedDict):
    Deleted: list[str]
    Errors: list[ErrorResultTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class BatchCreateDataTableValueFailureResultTypeDef(TypedDict):
    PrimaryValues: list[PrimaryValueTypeDef]
    AttributeName: str
    Message: str


class BatchDeleteDataTableValueFailureResultTypeDef(TypedDict):
    PrimaryValues: list[PrimaryValueTypeDef]
    AttributeName: str
    Message: str


class BatchDescribeDataTableValueFailureResultTypeDef(TypedDict):
    PrimaryValues: list[PrimaryValueTypeDef]
    AttributeName: str
    Message: str


class BatchUpdateDataTableValueFailureResultTypeDef(TypedDict):
    PrimaryValues: list[PrimaryValueTypeDef]
    AttributeName: str
    Message: str


class DataTableEvaluatedValueTypeDef(TypedDict):
    RecordId: str
    PrimaryValues: list[PrimaryValueTypeDef]
    AttributeName: str
    ValueType: DataTableAttributeValueTypeType
    Found: bool
    Error: bool
    EvaluatedValue: str


class DataTableValueEvaluationSetTypeDef(TypedDict):
    AttributeNames: Sequence[str]
    PrimaryValues: NotRequired[Sequence[PrimaryValueTypeDef]]


class DataTableValueIdentifierTypeDef(TypedDict):
    AttributeName: str
    PrimaryValues: NotRequired[Sequence[PrimaryValueTypeDef]]


class BatchCreateDataTableValueSuccessResultTypeDef(TypedDict):
    PrimaryValues: list[PrimaryValueTypeDef]
    AttributeName: str
    RecordId: str
    LockVersion: DataTableLockVersionTypeDef


class BatchDeleteDataTableValueSuccessResultTypeDef(TypedDict):
    PrimaryValues: list[PrimaryValueTypeDef]
    AttributeName: str
    LockVersion: DataTableLockVersionTypeDef


class BatchUpdateDataTableValueSuccessResultTypeDef(TypedDict):
    PrimaryValues: list[PrimaryValueTypeDef]
    AttributeName: str
    LockVersion: DataTableLockVersionTypeDef


class CreateDataTableAttributeResponseTypeDef(TypedDict):
    Name: str
    AttributeId: str
    LockVersion: DataTableLockVersionTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class CreateDataTableResponseTypeDef(TypedDict):
    Id: str
    Arn: str
    LockVersion: DataTableLockVersionTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class DataTableDeleteValueIdentifierTypeDef(TypedDict):
    AttributeName: str
    LockVersion: DataTableLockVersionTypeDef
    PrimaryValues: NotRequired[Sequence[PrimaryValueTypeDef]]


class DataTableTypeDef(TypedDict):
    Name: str
    Id: str
    Arn: str
    TimeZone: str
    LastModifiedTime: datetime
    Description: NotRequired[str]
    ValueLockLevel: NotRequired[DataTableLockLevelType]
    LockVersion: NotRequired[DataTableLockVersionTypeDef]
    Version: NotRequired[str]
    VersionDescription: NotRequired[str]
    Status: NotRequired[Literal["PUBLISHED"]]
    CreatedTime: NotRequired[datetime]
    LastModifiedRegion: NotRequired[str]
    Tags: NotRequired[dict[str, str]]


class DeleteDataTableAttributeResponseTypeDef(TypedDict):
    LockVersion: DataTableLockVersionTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateDataTableAttributeResponseTypeDef(TypedDict):
    Name: str
    LockVersion: DataTableLockVersionTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateDataTableMetadataResponseTypeDef(TypedDict):
    LockVersion: DataTableLockVersionTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateDataTablePrimaryValuesRequestTypeDef(TypedDict):
    InstanceId: str
    DataTableId: str
    PrimaryValues: Sequence[PrimaryValueTypeDef]
    NewPrimaryValues: Sequence[PrimaryValueTypeDef]
    LockVersion: DataTableLockVersionTypeDef


class UpdateDataTablePrimaryValuesResponseTypeDef(TypedDict):
    LockVersion: DataTableLockVersionTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class BatchDescribeDataTableValueSuccessResultTypeDef(TypedDict):
    RecordId: str
    AttributeId: str
    PrimaryValues: list[PrimaryValueResponseTypeDef]
    AttributeName: str
    LockVersion: DataTableLockVersionTypeDef
    Value: NotRequired[str]
    LastModifiedTime: NotRequired[datetime]
    LastModifiedRegion: NotRequired[str]


class DataTableValueSummaryTypeDef(TypedDict):
    PrimaryValues: list[PrimaryValueResponseTypeDef]
    AttributeName: str
    ValueType: DataTableAttributeValueTypeType
    Value: str
    RecordId: NotRequired[str]
    AttributeId: NotRequired[str]
    LockVersion: NotRequired[DataTableLockVersionTypeDef]
    LastModifiedTime: NotRequired[datetime]
    LastModifiedRegion: NotRequired[str]


class RecordPrimaryValueTypeDef(TypedDict):
    RecordId: NotRequired[str]
    PrimaryValues: NotRequired[list[PrimaryValueResponseTypeDef]]
    LastModifiedTime: NotRequired[datetime]
    LastModifiedRegion: NotRequired[str]


class BatchGetFlowAssociationResponseTypeDef(TypedDict):
    FlowAssociationSummaryList: list[FlowAssociationSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class ListFlowAssociationsResponseTypeDef(TypedDict):
    FlowAssociationSummaryList: list[FlowAssociationSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class BatchPutContactResponseTypeDef(TypedDict):
    SuccessfulRequestList: list[SuccessfulRequestTypeDef]
    FailedRequestList: list[FailedRequestTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class MetricSearchCriteriaPaginatorTypeDef(TypedDict):
    OrConditions: NotRequired[Sequence[Mapping[str, Any]]]
    AndConditions: NotRequired[Sequence[Mapping[str, Any]]]
    StringCondition: NotRequired[StringConditionTypeDef]
    BooleanCondition: NotRequired[BooleanConditionTypeDef]
    DateTimeCondition: NotRequired[DateTimeConditionTypeDef]


class MetricSearchCriteriaTypeDef(TypedDict):
    OrConditions: NotRequired[Sequence[Mapping[str, Any]]]
    AndConditions: NotRequired[Sequence[Mapping[str, Any]]]
    StringCondition: NotRequired[StringConditionTypeDef]
    BooleanCondition: NotRequired[BooleanConditionTypeDef]
    DateTimeCondition: NotRequired[DateTimeConditionTypeDef]


CaseSlaConfigurationOutputTypeDef = TypedDict(
    "CaseSlaConfigurationOutputTypeDef",
    {
        "Name": str,
        "Type": Literal["CaseField"],
        "TargetSlaMinutes": int,
        "FieldId": NotRequired[str],
        "TargetFieldValues": NotRequired[list[FieldValueUnionOutputTypeDef]],
    },
)


class FieldValueOutputTypeDef(TypedDict):
    Id: str
    Value: FieldValueUnionOutputTypeDef


class ChannelsConfigOutputTypeDef(TypedDict):
    Distributions: list[ChannelsDistributionTypeDef]


class ChannelsConfigTypeDef(TypedDict):
    Distributions: Sequence[ChannelsDistributionTypeDef]


class ChatMetricsTypeDef(TypedDict):
    ChatContactMetrics: NotRequired[ChatContactMetricsTypeDef]
    AgentMetrics: NotRequired[ParticipantMetricsTypeDef]
    CustomerMetrics: NotRequired[ParticipantMetricsTypeDef]


class StartContactStreamingRequestTypeDef(TypedDict):
    InstanceId: str
    ContactId: str
    ChatStreamingConfiguration: ChatStreamingConfigurationTypeDef
    ClientToken: str


class ClaimedPhoneNumberSummaryTypeDef(TypedDict):
    PhoneNumberId: NotRequired[str]
    PhoneNumberArn: NotRequired[str]
    PhoneNumber: NotRequired[str]
    PhoneNumberCountryCode: NotRequired[PhoneNumberCountryCodeType]
    PhoneNumberType: NotRequired[PhoneNumberTypeType]
    PhoneNumberDescription: NotRequired[str]
    TargetArn: NotRequired[str]
    InstanceId: NotRequired[str]
    Tags: NotRequired[dict[str, str]]
    PhoneNumberStatus: NotRequired[PhoneNumberStatusTypeDef]
    SourcePhoneNumberArn: NotRequired[str]


class ConditionTypeDef(TypedDict):
    StringCondition: NotRequired[StringConditionTypeDef]
    NumberCondition: NotRequired[NumberConditionTypeDef]


class EvaluationFormSearchCriteriaTypeDef(TypedDict):
    OrConditions: NotRequired[Sequence[Mapping[str, Any]]]
    AndConditions: NotRequired[Sequence[Mapping[str, Any]]]
    StringCondition: NotRequired[StringConditionTypeDef]
    NumberCondition: NotRequired[NumberConditionTypeDef]
    BooleanCondition: NotRequired[BooleanConditionTypeDef]
    DateTimeCondition: NotRequired[DateTimeConditionTypeDef]


class CreatePushNotificationRegistrationRequestTypeDef(TypedDict):
    InstanceId: str
    PinpointAppArn: str
    DeviceToken: str
    DeviceType: DeviceTypeType
    ContactConfiguration: ContactConfigurationTypeDef
    ClientToken: NotRequired[str]


ContactEvaluationAttributeConditionTypeDef = TypedDict(
    "ContactEvaluationAttributeConditionTypeDef",
    {
        "AttributeKey": NotRequired[Literal["ContactAgentId"]],
        "AttributeValue": NotRequired[ContactEvaluationAttributeValueTypeDef],
        "ComparisonType": NotRequired[Literal["EXACT"]],
    },
)


class UserDataFiltersTypeDef(TypedDict):
    Queues: NotRequired[Sequence[str]]
    ContactFilter: NotRequired[ContactFilterTypeDef]
    RoutingProfiles: NotRequired[Sequence[str]]
    Agents: NotRequired[Sequence[str]]
    UserHierarchyGroups: NotRequired[Sequence[str]]


class DescribeContactFlowAliasResponseTypeDef(TypedDict):
    ContactFlowAlias: ContactFlowAliasInfoTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class ListContactFlowAliasesResponseTypeDef(TypedDict):
    ContactFlowAliasSummaryList: list[ContactFlowAliasSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class ContactFlowAttributeAndConditionTypeDef(TypedDict):
    TagConditions: NotRequired[Sequence[TagConditionTypeDef]]
    ContactFlowTypeCondition: NotRequired[ContactFlowTypeConditionTypeDef]


class DescribeContactFlowModuleAliasResponseTypeDef(TypedDict):
    ContactFlowModuleAlias: ContactFlowModuleAliasInfoTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class ListContactFlowModuleAliasesResponseTypeDef(TypedDict):
    ContactFlowModuleAliasSummaryList: list[ContactFlowModuleAliasSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class ListContactFlowModulesResponseTypeDef(TypedDict):
    ContactFlowModulesSummaryList: list[ContactFlowModuleSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class ContactFlowModuleTypeDef(TypedDict):
    Arn: NotRequired[str]
    Id: NotRequired[str]
    Name: NotRequired[str]
    Content: NotRequired[str]
    Description: NotRequired[str]
    State: NotRequired[ContactFlowModuleStateType]
    Status: NotRequired[ContactFlowModuleStatusType]
    Tags: NotRequired[dict[str, str]]
    FlowModuleContentSha256: NotRequired[str]
    Version: NotRequired[int]
    VersionDescription: NotRequired[str]
    Settings: NotRequired[str]
    ExternalInvocationConfiguration: NotRequired[ExternalInvocationConfigurationTypeDef]


class CreateContactFlowModuleRequestTypeDef(TypedDict):
    InstanceId: str
    Name: str
    Content: str
    Description: NotRequired[str]
    Tags: NotRequired[Mapping[str, str]]
    ClientToken: NotRequired[str]
    Settings: NotRequired[str]
    ExternalInvocationConfiguration: NotRequired[ExternalInvocationConfigurationTypeDef]


class ListContactFlowModuleVersionsResponseTypeDef(TypedDict):
    ContactFlowModuleVersionSummaryList: list[ContactFlowModuleVersionSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class ListContactFlowsResponseTypeDef(TypedDict):
    ContactFlowSummaryList: list[ContactFlowSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class DescribeContactFlowResponseTypeDef(TypedDict):
    ContactFlow: ContactFlowTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class SearchContactFlowsResponseTypeDef(TypedDict):
    ContactFlows: list[ContactFlowTypeDef]
    ApproximateTotalCount: int
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class ListContactFlowVersionsResponseTypeDef(TypedDict):
    ContactFlowVersionSummaryList: list[ContactFlowVersionSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class ConversationalAnalyticsConfigurationTypeDef(TypedDict):
    Enabled: NotRequired[bool]
    LanguageLocale: NotRequired[str]
    LanguageLocales: NotRequired[list[str]]
    ChannelConfiguration: NotRequired[ContactLensChannelConfigurationTypeDef]
    RedactionConfiguration: NotRequired[ContactLensRedactionConfigurationTypeDef]
    SummaryConfiguration: NotRequired[ContactLensSummaryConfigurationTypeDef]
    SentimentConfiguration: NotRequired[ContactLensSentimentConfigurationTypeDef]


class GetContactMetricsRequestTypeDef(TypedDict):
    InstanceId: str
    ContactId: str
    Metrics: Sequence[ContactMetricInfoTypeDef]


class ContactMetricResultTypeDef(TypedDict):
    Name: ContactMetricNameType
    Value: ContactMetricValueTypeDef


class ContactSearchSummarySegmentAttributeValuePaginatorTypeDef(TypedDict):
    ValueString: NotRequired[str]
    ValueMap: NotRequired[dict[str, SegmentAttributeValuePaginatorTypeDef]]


class ContactSearchSummarySegmentAttributeValueTypeDef(TypedDict):
    ValueString: NotRequired[str]
    ValueMap: NotRequired[dict[str, SegmentAttributeValueOutputTypeDef]]


class ContentAttributesTypeDef(TypedDict):
    RecommenderConfig: NotRequired[RecommenderConfigTypeDef]


class CreateContactFlowVersionRequestTypeDef(TypedDict):
    InstanceId: str
    ContactFlowId: str
    Description: NotRequired[str]
    FlowContentSha256: NotRequired[str]
    ContactFlowVersion: NotRequired[int]
    LastModifiedTime: NotRequired[TimestampTypeDef]
    LastModifiedRegion: NotRequired[str]


class CreateNotificationRequestTypeDef(TypedDict):
    InstanceId: str
    Recipients: Sequence[str]
    Content: Mapping[LocaleCodeType, str]
    ExpiresAt: NotRequired[TimestampTypeDef]
    Priority: NotRequired[ConfigurableNotificationPriorityType]
    Tags: NotRequired[Mapping[str, str]]
    PredefinedNotificationId: NotRequired[str]
    ClientToken: NotRequired[str]


class DataTableValueTypeDef(TypedDict):
    AttributeName: str
    Value: str
    PrimaryValues: NotRequired[Sequence[PrimaryValueTypeDef]]
    LockVersion: NotRequired[DataTableLockVersionTypeDef]
    LastModifiedTime: NotRequired[TimestampTypeDef]
    LastModifiedRegion: NotRequired[str]


EvaluationFormItemEnablementSourceValueTypeDef = TypedDict(
    "EvaluationFormItemEnablementSourceValueTypeDef",
    {
        "Type": EvaluationFormItemEnablementSourceValueTypeType,
        "RefId": NotRequired[str],
        "StringValue": NotRequired[str],
        "NumericValue": NotRequired[float],
        "BooleanValue": NotRequired[bool],
        "DateTimeValue": NotRequired[TimestampTypeDef],
    },
)
SearchContactsTimeRangeTypeDef = TypedDict(
    "SearchContactsTimeRangeTypeDef",
    {
        "Type": SearchContactsTimeRangeTypeType,
        "StartTime": TimestampTypeDef,
        "EndTime": TimestampTypeDef,
    },
)


class UpdateContactScheduleRequestTypeDef(TypedDict):
    InstanceId: str
    ContactId: str
    ScheduledTime: TimestampTypeDef


class UpdateUserNotificationStatusRequestTypeDef(TypedDict):
    InstanceId: str
    NotificationId: str
    UserId: str
    Status: NotificationStatusType
    LastModifiedTime: NotRequired[TimestampTypeDef]
    LastModifiedRegion: NotRequired[str]


class TaskActionDefinitionOutputTypeDef(TypedDict):
    Name: str
    ContactFlowId: str
    Description: NotRequired[str]
    References: NotRequired[dict[str, ReferenceTypeDef]]


class TaskActionDefinitionTypeDef(TypedDict):
    Name: str
    ContactFlowId: str
    Description: NotRequired[str]
    References: NotRequired[Mapping[str, ReferenceTypeDef]]


class CreateParticipantResponseTypeDef(TypedDict):
    ParticipantCredentials: ParticipantTokenCredentialsTypeDef
    ParticipantId: str
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateQueueOutboundCallerConfigRequestTypeDef(TypedDict):
    InstanceId: str
    QueueId: str
    OutboundCallerConfig: OutboundCallerConfigTypeDef


class CreateQueueRequestTypeDef(TypedDict):
    InstanceId: str
    Name: str
    HoursOfOperationId: str
    Description: NotRequired[str]
    OutboundCallerConfig: NotRequired[OutboundCallerConfigTypeDef]
    OutboundEmailConfig: NotRequired[OutboundEmailConfigTypeDef]
    MaxContacts: NotRequired[int]
    QuickConnectIds: NotRequired[Sequence[str]]
    EmailAddressesConfig: NotRequired[Sequence[EmailAddressConfigTypeDef]]
    Tags: NotRequired[Mapping[str, str]]


class QueueTypeDef(TypedDict):
    Name: NotRequired[str]
    QueueArn: NotRequired[str]
    QueueId: NotRequired[str]
    Description: NotRequired[str]
    OutboundCallerConfig: NotRequired[OutboundCallerConfigTypeDef]
    OutboundEmailConfig: NotRequired[OutboundEmailConfigTypeDef]
    HoursOfOperationId: NotRequired[str]
    MaxContacts: NotRequired[int]
    Status: NotRequired[QueueStatusType]
    Tags: NotRequired[dict[str, str]]
    LastModifiedTime: NotRequired[datetime]
    LastModifiedRegion: NotRequired[str]


class UpdateQueueOutboundEmailConfigRequestTypeDef(TypedDict):
    InstanceId: str
    QueueId: str
    OutboundEmailConfig: OutboundEmailConfigTypeDef


class ListSecurityProfileFlowModulesResponseTypeDef(TypedDict):
    AllowedFlowModules: list[FlowModuleTypeDef]
    LastModifiedTime: datetime
    LastModifiedRegion: str
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class UpdateUserIdentityInfoRequestTypeDef(TypedDict):
    IdentityInfo: UserIdentityInfoTypeDef
    UserId: str
    InstanceId: str


class UpdateUserPhoneConfigRequestTypeDef(TypedDict):
    PhoneConfig: UserPhoneConfigTypeDef
    UserId: str
    InstanceId: str


class CreateViewRequestTypeDef(TypedDict):
    InstanceId: str
    Status: ViewStatusType
    Content: ViewInputContentTypeDef
    Name: str
    ClientToken: NotRequired[str]
    Description: NotRequired[str]
    Tags: NotRequired[Mapping[str, str]]


class UpdateViewContentRequestTypeDef(TypedDict):
    InstanceId: str
    ViewId: str
    Status: ViewStatusType
    Content: ViewInputContentTypeDef


class GetFederationTokenResponseTypeDef(TypedDict):
    UserId: str
    UserArn: str
    Credentials: CredentialsTypeDef
    SignInUrl: str
    ResponseMetadata: ResponseMetadataTypeDef


class WorkloadTypeConcurrencyTypeDef(TypedDict):
    WorkloadType: str
    Concurrency: int
    CrossChannelWorkloadBehavior: NotRequired[CrossChannelWorkloadBehaviorTypeDef]


class CurrentMetricDataTypeDef(TypedDict):
    Metric: NotRequired[CurrentMetricTypeDef]
    Value: NotRequired[float]


class ListDataTablesResponseTypeDef(TypedDict):
    DataTableSummaryList: list[DataTableSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class HoursOfOperationOverrideSearchCriteriaPaginatorTypeDef(TypedDict):
    OrConditions: NotRequired[Sequence[Mapping[str, Any]]]
    AndConditions: NotRequired[Sequence[Mapping[str, Any]]]
    StringCondition: NotRequired[StringConditionTypeDef]
    DateCondition: NotRequired[DateConditionTypeDef]


class HoursOfOperationOverrideSearchCriteriaTypeDef(TypedDict):
    OrConditions: NotRequired[Sequence[Mapping[str, Any]]]
    AndConditions: NotRequired[Sequence[Mapping[str, Any]]]
    StringCondition: NotRequired[StringConditionTypeDef]
    DateCondition: NotRequired[DateConditionTypeDef]


class EvaluationSearchCriteriaTypeDef(TypedDict):
    OrConditions: NotRequired[Sequence[Mapping[str, Any]]]
    AndConditions: NotRequired[Sequence[Mapping[str, Any]]]
    StringCondition: NotRequired[StringConditionTypeDef]
    NumberCondition: NotRequired[NumberConditionTypeDef]
    BooleanCondition: NotRequired[BooleanConditionTypeDef]
    DateTimeCondition: NotRequired[DateTimeConditionTypeDef]
    DecimalCondition: NotRequired[DecimalConditionTypeDef]


class ListDefaultVocabulariesResponseTypeDef(TypedDict):
    DefaultVocabularyList: list[DefaultVocabularyTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class DescribeNotificationResponseTypeDef(TypedDict):
    Notification: NotificationTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class ListNotificationsResponseTypeDef(TypedDict):
    NotificationSummaryList: list[NotificationTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class DescribePromptResponseTypeDef(TypedDict):
    Prompt: PromptTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class SearchPromptsResponseTypeDef(TypedDict):
    Prompts: list[PromptTypeDef]
    ApproximateTotalCount: int
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class DescribeTrafficDistributionGroupResponseTypeDef(TypedDict):
    TrafficDistributionGroup: TrafficDistributionGroupTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class DescribeVocabularyResponseTypeDef(TypedDict):
    Vocabulary: VocabularyTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class DimensionsTypeDef(TypedDict):
    Queue: NotRequired[QueueReferenceTypeDef]
    Channel: NotRequired[ChannelType]
    RoutingProfile: NotRequired[RoutingProfileReferenceTypeDef]
    RoutingStepExpression: NotRequired[str]
    AgentStatus: NotRequired[AgentStatusIdentifierTypeDef]
    Subtype: NotRequired[str]
    ValidationTestType: NotRequired[str]


class DisassociateRoutingProfileQueuesRequestTypeDef(TypedDict):
    InstanceId: str
    RoutingProfileId: str
    QueueReferences: NotRequired[Sequence[RoutingProfileQueueReferenceTypeDef]]
    ManualAssignmentQueueReferences: NotRequired[Sequence[RoutingProfileQueueReferenceTypeDef]]


class RoutingProfileManualAssignmentQueueConfigTypeDef(TypedDict):
    QueueReference: RoutingProfileQueueReferenceTypeDef


class RoutingProfileQueueConfigTypeDef(TypedDict):
    QueueReference: RoutingProfileQueueReferenceTypeDef
    Priority: int
    Delay: int


class DisassociateUserProficienciesRequestTypeDef(TypedDict):
    InstanceId: str
    UserId: str
    UserProficiencies: Sequence[UserProficiencyDisassociateTypeDef]


class StopContactRequestTypeDef(TypedDict):
    ContactId: str
    InstanceId: str
    DisconnectReason: NotRequired[DisconnectReasonTypeDef]


class GetAttachedFileResponseTypeDef(TypedDict):
    FileArn: str
    FileId: str
    CreationTime: str
    FileStatus: FileStatusTypeType
    FileName: str
    FileSizeInBytes: int
    AssociatedResourceArn: str
    FileUseCaseType: FileUseCaseTypeType
    CreatedBy: CreatedByInfoTypeDef
    DownloadUrlMetadata: DownloadUrlMetadataTypeDef
    Tags: dict[str, str]
    ResponseMetadata: ResponseMetadataTypeDef


class InboundAdditionalRecipientsTypeDef(TypedDict):
    ToAddresses: NotRequired[Sequence[EmailAddressInfoTypeDef]]
    CcAddresses: NotRequired[Sequence[EmailAddressInfoTypeDef]]


class NullableAdditionalRecipientsTypeDef(TypedDict):
    CcEmailAddresses: NotRequired[Sequence[EmailAddressInfoTypeDef]]


class OutboundAdditionalRecipientsTypeDef(TypedDict):
    CcEmailAddresses: NotRequired[Sequence[EmailAddressInfoTypeDef]]


class ListQueueEmailAddressesResponseTypeDef(TypedDict):
    EmailAddressMetadataList: list[EmailAddressSummaryTypeDef]
    LastModifiedTime: datetime
    LastModifiedRegion: str
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class KinesisVideoStreamConfigTypeDef(TypedDict):
    Prefix: str
    RetentionPeriodHours: int
    EncryptionConfig: EncryptionConfigTypeDef


class S3ConfigTypeDef(TypedDict):
    BucketName: str
    BucketPrefix: str
    EncryptionConfig: NotRequired[EncryptionConfigTypeDef]


EvaluationAnswerDataUnionTypeDef = Union[
    EvaluationAnswerDataTypeDef, EvaluationAnswerDataOutputTypeDef
]


class StartContactEvaluationRequestTypeDef(TypedDict):
    InstanceId: str
    ContactId: str
    EvaluationFormId: str
    ContactParticipant: NotRequired[EvaluationContactParticipantTypeDef]
    AutoEvaluationConfiguration: NotRequired[AutoEvaluationConfigurationTypeDef]
    ClientToken: NotRequired[str]
    Tags: NotRequired[Mapping[str, str]]


class EvaluationFormAIVersionSummaryTypeDef(TypedDict):
    AIVersionName: str
    AIVersionLifecycle: EvaluationFormAIVersionLifecycleTypeDef


class EvaluationFormItemEnablementExpressionOutputTypeDef(TypedDict):
    Source: EvaluationFormItemEnablementSourceTypeDef
    Values: list[EvaluationFormItemEnablementSourceValueOutputTypeDef]
    Comparator: EvaluationFormItemSourceValuesComparatorType


class EvaluationResolvedSourceTypeDef(TypedDict):
    Source: EvaluationFormItemEnablementSourceTypeDef
    Status: EvaluationItemResolutionStatusType
    Values: NotRequired[list[EvaluationFormItemEnablementSourceValueOutputTypeDef]]


class EvaluationFormMultiSelectQuestionAutomationOptionOutputTypeDef(TypedDict):
    RuleCategory: NotRequired[MultiSelectQuestionRuleCategoryAutomationOutputTypeDef]


class EvaluationFormTextQuestionAutomationTypeDef(TypedDict):
    AnswerSource: NotRequired[EvaluationFormQuestionAutomationAnswerSourceTypeDef]


EvaluationFormMultiSelectQuestionOptionTypeDef = TypedDict(
    "EvaluationFormMultiSelectQuestionOptionTypeDef",
    {
        "RefId": str,
        "Text": str,
        "Score": NotRequired[int],
        "AutomaticFail": NotRequired[bool],
        "AutomaticFailConfiguration": NotRequired[AutomaticFailConfigurationTypeDef],
        "PointsConfiguration": NotRequired[QuestionOptionPointsConfigurationTypeDef],
    },
)


class EvaluationFormNumericQuestionOptionTypeDef(TypedDict):
    MinValue: int
    MaxValue: int
    Score: NotRequired[int]
    AutomaticFail: NotRequired[bool]
    AutomaticFailConfiguration: NotRequired[AutomaticFailConfigurationTypeDef]
    PointsConfiguration: NotRequired[QuestionOptionPointsConfigurationTypeDef]


EvaluationFormSingleSelectQuestionOptionTypeDef = TypedDict(
    "EvaluationFormSingleSelectQuestionOptionTypeDef",
    {
        "RefId": str,
        "Text": str,
        "Score": NotRequired[int],
        "AutomaticFail": NotRequired[bool],
        "AutomaticFailConfiguration": NotRequired[AutomaticFailConfigurationTypeDef],
        "PointsConfiguration": NotRequired[QuestionOptionPointsConfigurationTypeDef],
    },
)


class EvaluationFormNumericQuestionAutomationTypeDef(TypedDict):
    PropertyValue: NotRequired[NumericQuestionPropertyValueAutomationTypeDef]
    AnswerSource: NotRequired[EvaluationFormQuestionAutomationAnswerSourceTypeDef]


class EvaluationFormScoringStrategyOutputTypeDef(TypedDict):
    Mode: EvaluationFormScoringModeType
    Status: EvaluationFormScoringStatusType
    ScoreThresholds: NotRequired[list[EvaluationFormScoreThresholdTypeDef]]


class EvaluationFormScoringStrategyTypeDef(TypedDict):
    Mode: EvaluationFormScoringModeType
    Status: EvaluationFormScoringStatusType
    ScoreThresholds: NotRequired[Sequence[EvaluationFormScoreThresholdTypeDef]]


class EvaluationFormQuestionScoringConfigurationOutputTypeDef(TypedDict):
    PointsConfiguration: NotRequired[QuestionPointsConfigurationTypeDef]
    IsExcludedFromScoring: NotRequired[bool]
    ScoreThresholds: NotRequired[list[EvaluationFormScoreThresholdTypeDef]]


class EvaluationFormQuestionScoringConfigurationTypeDef(TypedDict):
    PointsConfiguration: NotRequired[QuestionPointsConfigurationTypeDef]
    IsExcludedFromScoring: NotRequired[bool]
    ScoreThresholds: NotRequired[Sequence[EvaluationFormScoreThresholdTypeDef]]


class SearchEvaluationFormsResponseTypeDef(TypedDict):
    EvaluationFormSearchSummaryList: list[EvaluationFormSearchSummaryTypeDef]
    ApproximateTotalCount: int
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class ListEvaluationFormsResponseTypeDef(TypedDict):
    EvaluationFormSummaryList: list[EvaluationFormSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class EvaluationFormValidationFindingTypeDef(TypedDict):
    IssueCode: str
    Description: str
    Severity: EvaluationFormValidationFindingSeverityType
    Items: NotRequired[list[EvaluationFormValidationFindingItemTypeDef]]
    Suggestion: NotRequired[str]


class ListEvaluationFormVersionsResponseTypeDef(TypedDict):
    EvaluationFormVersionSummaryList: list[EvaluationFormVersionSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class EvaluationSummaryTypeDef(TypedDict):
    EvaluationId: str
    EvaluationArn: str
    EvaluationFormTitle: str
    EvaluationFormId: str
    Status: EvaluationStatusType
    EvaluatorArn: str
    CreatedTime: datetime
    LastModifiedTime: datetime
    CalibrationSessionId: NotRequired[str]
    AutoEvaluationEnabled: NotRequired[bool]
    AutoEvaluationStatus: NotRequired[AutoEvaluationStatusType]
    Score: NotRequired[EvaluationScoreTypeDef]
    Acknowledgement: NotRequired[EvaluationAcknowledgementSummaryTypeDef]
    EvaluationType: NotRequired[EvaluationTypeType]
    ContactParticipant: NotRequired[EvaluationContactParticipantTypeDef]


class EvaluationReviewMetadataTypeDef(TypedDict):
    ReviewRequestComments: list[EvaluationReviewRequestCommentTypeDef]
    ReviewId: NotRequired[str]
    RequestedTime: NotRequired[datetime]
    RequestedBy: NotRequired[str]
    CreatedTime: NotRequired[datetime]
    CreatedBy: NotRequired[str]


EvaluationReviewNotificationRecipientTypeDef = TypedDict(
    "EvaluationReviewNotificationRecipientTypeDef",
    {
        "Type": Literal["USER_ID"],
        "Value": EvaluationReviewNotificationRecipientValueTypeDef,
    },
)


class EvaluationSearchSummaryTypeDef(TypedDict):
    EvaluationId: str
    EvaluationArn: str
    EvaluationFormVersion: int
    Metadata: EvaluationSearchMetadataTypeDef
    Status: EvaluationStatusType
    CreatedTime: datetime
    LastModifiedTime: datetime
    EvaluationFormId: NotRequired[str]
    EvaluationFormTitle: NotRequired[str]
    EvaluationType: NotRequired[EvaluationTypeType]
    Tags: NotRequired[dict[str, str]]


class EvaluationTranscriptPointOfInterestTypeDef(TypedDict):
    MillisecondOffsets: NotRequired[EvaluationSuggestedAnswerTranscriptMillisecondOffsetsTypeDef]
    TranscriptSegment: NotRequired[str]


class ListTestCaseExecutionRecordsResponseTypeDef(TypedDict):
    ExecutionRecords: list[ExecutionRecordTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class ExtractInformationActionDefinitionOutputTypeDef(TypedDict):
    RulesExtractionDefinitions: list[RulesExtractionDefinitionIdentifierTypeDef]


class ExtractInformationActionDefinitionTypeDef(TypedDict):
    RulesExtractionDefinitions: Sequence[RulesExtractionDefinitionIdentifierTypeDef]


class ExtractionConfigurationTypeDef(TypedDict):
    PromptHint: str
    NotFoundBehavior: NotRequired[ExtractionDefinitionNotFoundBehaviorTypeDef]


class ListExtractionDefinitionsResponseTypeDef(TypedDict):
    ExtractionDefinitionSummaryList: list[ExtractionDefinitionSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


FieldValueUnionUnionTypeDef = Union[FieldValueUnionTypeDef, FieldValueUnionOutputTypeDef]


class FilterV2TypeDef(TypedDict):
    FilterKey: NotRequired[str]
    FilterValues: NotRequired[Sequence[str]]
    StringCondition: NotRequired[FilterV2StringConditionTypeDef]


class GetCurrentMetricDataRequestTypeDef(TypedDict):
    InstanceId: str
    Filters: FiltersTypeDef
    CurrentMetrics: Sequence[CurrentMetricTypeDef]
    Groupings: NotRequired[Sequence[GroupingType]]
    NextToken: NotRequired[str]
    MaxResults: NotRequired[int]
    SortCriteria: NotRequired[Sequence[CurrentMetricSortCriteriaTypeDef]]


class WorkspaceThemeTypographyTypeDef(TypedDict):
    FontFamily: NotRequired[FontFamilyTypeDef]


class ListAgentStatusRequestPaginateTypeDef(TypedDict):
    InstanceId: str
    AgentStatusTypes: NotRequired[Sequence[AgentStatusTypeType]]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


ListAnalyticsDashboardsRequestPaginateTypeDef = TypedDict(
    "ListAnalyticsDashboardsRequestPaginateTypeDef",
    {
        "InstanceId": str,
        "Type": NotRequired[AnalyticsDashboardTypeType],
        "PaginationConfig": NotRequired[PaginatorConfigTypeDef],
    },
)
ListAnalyticsWidgetsRequestPaginateTypeDef = TypedDict(
    "ListAnalyticsWidgetsRequestPaginateTypeDef",
    {
        "InstanceId": str,
        "Type": NotRequired[AnalyticsWidgetTypeType],
        "PaginationConfig": NotRequired[PaginatorConfigTypeDef],
    },
)


class ListApprovedOriginsRequestPaginateTypeDef(TypedDict):
    InstanceId: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListAttachedFilesConfigurationsRequestPaginateTypeDef(TypedDict):
    InstanceId: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListAuthenticationProfilesRequestPaginateTypeDef(TypedDict):
    InstanceId: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListBotsRequestPaginateTypeDef(TypedDict):
    InstanceId: str
    LexVersion: LexVersionType
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListChildHoursOfOperationsRequestPaginateTypeDef(TypedDict):
    InstanceId: str
    HoursOfOperationId: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListContactEvaluationsRequestPaginateTypeDef(TypedDict):
    InstanceId: str
    ContactId: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListContactFlowAliasesRequestPaginateTypeDef(TypedDict):
    InstanceId: str
    ContactFlowId: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListContactFlowModuleAliasesRequestPaginateTypeDef(TypedDict):
    InstanceId: str
    ContactFlowModuleId: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListContactFlowModuleVersionsRequestPaginateTypeDef(TypedDict):
    InstanceId: str
    ContactFlowModuleId: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListContactFlowModulesRequestPaginateTypeDef(TypedDict):
    InstanceId: str
    ContactFlowModuleState: NotRequired[ContactFlowModuleStateType]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListContactFlowVersionsRequestPaginateTypeDef(TypedDict):
    InstanceId: str
    ContactFlowId: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListContactFlowsRequestPaginateTypeDef(TypedDict):
    InstanceId: str
    ContactFlowTypes: NotRequired[Sequence[ContactFlowTypeType]]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListContactReferencesRequestPaginateTypeDef(TypedDict):
    InstanceId: str
    ContactId: str
    ReferenceTypes: Sequence[ReferenceTypeType]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListDataTableAttributesRequestPaginateTypeDef(TypedDict):
    InstanceId: str
    DataTableId: str
    AttributeIds: NotRequired[Sequence[str]]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListDataTablesRequestPaginateTypeDef(TypedDict):
    InstanceId: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListDefaultVocabulariesRequestPaginateTypeDef(TypedDict):
    InstanceId: str
    LanguageCode: NotRequired[VocabularyLanguageCodeType]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListEntitySecurityProfilesRequestPaginateTypeDef(TypedDict):
    InstanceId: str
    EntityType: EntityTypeType
    EntityArn: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListEvaluationFormAIVersionsRequestPaginateTypeDef(TypedDict):
    InstanceId: str
    ContactInteractionType: ContactInteractionTypeType
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListEvaluationFormVersionsRequestPaginateTypeDef(TypedDict):
    InstanceId: str
    EvaluationFormId: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListEvaluationFormsRequestPaginateTypeDef(TypedDict):
    InstanceId: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListExtractionDefinitionsRequestPaginateTypeDef(TypedDict):
    InstanceId: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListFlowAssociationsRequestPaginateTypeDef(TypedDict):
    InstanceId: str
    ResourceType: NotRequired[ListFlowAssociationResourceTypeType]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListHoursOfOperationOverridesRequestPaginateTypeDef(TypedDict):
    InstanceId: str
    HoursOfOperationId: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListHoursOfOperationsRequestPaginateTypeDef(TypedDict):
    InstanceId: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListInstanceAttributesRequestPaginateTypeDef(TypedDict):
    InstanceId: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListInstanceStorageConfigsRequestPaginateTypeDef(TypedDict):
    InstanceId: str
    ResourceType: InstanceStorageResourceTypeType
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListInstancesRequestPaginateTypeDef(TypedDict):
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListIntegrationAssociationsRequestPaginateTypeDef(TypedDict):
    InstanceId: str
    IntegrationType: NotRequired[IntegrationTypeType]
    IntegrationArn: NotRequired[str]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListLambdaFunctionsRequestPaginateTypeDef(TypedDict):
    InstanceId: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListLexBotsRequestPaginateTypeDef(TypedDict):
    InstanceId: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


ListMetricsRequestPaginateTypeDef = TypedDict(
    "ListMetricsRequestPaginateTypeDef",
    {
        "InstanceId": str,
        "Type": NotRequired[MetricTypeType],
        "PaginationConfig": NotRequired[PaginatorConfigTypeDef],
    },
)


class ListPhoneNumbersRequestPaginateTypeDef(TypedDict):
    InstanceId: str
    PhoneNumberTypes: NotRequired[Sequence[PhoneNumberTypeType]]
    PhoneNumberCountryCodes: NotRequired[Sequence[PhoneNumberCountryCodeType]]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListPhoneNumbersV2RequestPaginateTypeDef(TypedDict):
    TargetArn: NotRequired[str]
    InstanceId: NotRequired[str]
    PhoneNumberCountryCodes: NotRequired[Sequence[PhoneNumberCountryCodeType]]
    PhoneNumberTypes: NotRequired[Sequence[PhoneNumberTypeType]]
    PhoneNumberPrefix: NotRequired[str]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListPredefinedAttributesRequestPaginateTypeDef(TypedDict):
    InstanceId: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListPromptsRequestPaginateTypeDef(TypedDict):
    InstanceId: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListQueueQuickConnectsRequestPaginateTypeDef(TypedDict):
    InstanceId: str
    QueueId: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListQueuesRequestPaginateTypeDef(TypedDict):
    InstanceId: str
    QueueTypes: NotRequired[Sequence[QueueTypeType]]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListQuickConnectsRequestPaginateTypeDef(TypedDict):
    InstanceId: str
    QuickConnectTypes: NotRequired[Sequence[QuickConnectTypeType]]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListReplicationFindingsRequestPaginateTypeDef(TypedDict):
    InstanceId: str
    ResourceType: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListRoutingProfileManualAssignmentQueuesRequestPaginateTypeDef(TypedDict):
    InstanceId: str
    RoutingProfileId: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListRoutingProfileQueuesRequestPaginateTypeDef(TypedDict):
    InstanceId: str
    RoutingProfileId: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListRoutingProfilesRequestPaginateTypeDef(TypedDict):
    InstanceId: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListRulesRequestPaginateTypeDef(TypedDict):
    InstanceId: str
    PublishStatus: NotRequired[RulePublishStatusType]
    EventSourceName: NotRequired[EventSourceNameType]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListSecurityKeysRequestPaginateTypeDef(TypedDict):
    InstanceId: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListSecurityProfileAIAgentsRequestPaginateTypeDef(TypedDict):
    SecurityProfileId: str
    InstanceId: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListSecurityProfileApplicationsRequestPaginateTypeDef(TypedDict):
    SecurityProfileId: str
    InstanceId: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListSecurityProfileFlowModulesRequestPaginateTypeDef(TypedDict):
    SecurityProfileId: str
    InstanceId: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListSecurityProfilePermissionsRequestPaginateTypeDef(TypedDict):
    SecurityProfileId: str
    InstanceId: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListSecurityProfilesRequestPaginateTypeDef(TypedDict):
    InstanceId: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListTaskTemplatesRequestPaginateTypeDef(TypedDict):
    InstanceId: str
    Status: NotRequired[TaskTemplateStatusType]
    Name: NotRequired[str]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListTestCasesRequestPaginateTypeDef(TypedDict):
    InstanceId: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListTrafficDistributionGroupUsersRequestPaginateTypeDef(TypedDict):
    TrafficDistributionGroupId: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListTrafficDistributionGroupsRequestPaginateTypeDef(TypedDict):
    InstanceId: NotRequired[str]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListUseCasesRequestPaginateTypeDef(TypedDict):
    InstanceId: str
    IntegrationAssociationId: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListUserHierarchyGroupsRequestPaginateTypeDef(TypedDict):
    InstanceId: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListUserProficienciesRequestPaginateTypeDef(TypedDict):
    InstanceId: str
    UserId: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListUsersRequestPaginateTypeDef(TypedDict):
    InstanceId: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListViewVersionsRequestPaginateTypeDef(TypedDict):
    InstanceId: str
    ViewId: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


ListViewsRequestPaginateTypeDef = TypedDict(
    "ListViewsRequestPaginateTypeDef",
    {
        "InstanceId": str,
        "Type": NotRequired[ViewTypeType],
        "PaginationConfig": NotRequired[PaginatorConfigTypeDef],
    },
)


class ListWorkspacePagesRequestPaginateTypeDef(TypedDict):
    InstanceId: str
    WorkspaceId: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListWorkspacesRequestPaginateTypeDef(TypedDict):
    InstanceId: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class SearchAvailablePhoneNumbersRequestPaginateTypeDef(TypedDict):
    PhoneNumberCountryCode: PhoneNumberCountryCodeType
    PhoneNumberType: PhoneNumberTypeType
    TargetArn: NotRequired[str]
    InstanceId: NotRequired[str]
    PhoneNumberPrefix: NotRequired[str]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class SearchVocabulariesRequestPaginateTypeDef(TypedDict):
    InstanceId: str
    State: NotRequired[VocabularyStateType]
    NameStartsWith: NotRequired[str]
    LanguageCode: NotRequired[VocabularyLanguageCodeType]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class GetTestCaseExecutionSummaryResponseTypeDef(TypedDict):
    StartTime: datetime
    EndTime: datetime
    Status: TestCaseExecutionStatusType
    ObservationSummary: ObservationSummaryTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class HierarchyPathReferenceTypeDef(TypedDict):
    LevelOne: NotRequired[HierarchyGroupSummaryReferenceTypeDef]
    LevelTwo: NotRequired[HierarchyGroupSummaryReferenceTypeDef]
    LevelThree: NotRequired[HierarchyGroupSummaryReferenceTypeDef]
    LevelFour: NotRequired[HierarchyGroupSummaryReferenceTypeDef]
    LevelFive: NotRequired[HierarchyGroupSummaryReferenceTypeDef]


class HierarchyPathTypeDef(TypedDict):
    LevelOne: NotRequired[HierarchyGroupSummaryTypeDef]
    LevelTwo: NotRequired[HierarchyGroupSummaryTypeDef]
    LevelThree: NotRequired[HierarchyGroupSummaryTypeDef]
    LevelFour: NotRequired[HierarchyGroupSummaryTypeDef]
    LevelFive: NotRequired[HierarchyGroupSummaryTypeDef]


class ListUserHierarchyGroupsResponseTypeDef(TypedDict):
    UserHierarchyGroupSummaryList: list[HierarchyGroupSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class HierarchyStructureTypeDef(TypedDict):
    LevelOne: NotRequired[HierarchyLevelTypeDef]
    LevelTwo: NotRequired[HierarchyLevelTypeDef]
    LevelThree: NotRequired[HierarchyLevelTypeDef]
    LevelFour: NotRequired[HierarchyLevelTypeDef]
    LevelFive: NotRequired[HierarchyLevelTypeDef]


class HierarchyStructureUpdateTypeDef(TypedDict):
    LevelOne: NotRequired[HierarchyLevelUpdateTypeDef]
    LevelTwo: NotRequired[HierarchyLevelUpdateTypeDef]
    LevelThree: NotRequired[HierarchyLevelUpdateTypeDef]
    LevelFour: NotRequired[HierarchyLevelUpdateTypeDef]
    LevelFive: NotRequired[HierarchyLevelUpdateTypeDef]


class HistoricalMetricTypeDef(TypedDict):
    Name: NotRequired[HistoricalMetricNameType]
    Threshold: NotRequired[ThresholdTypeDef]
    Statistic: NotRequired[StatisticType]
    Unit: NotRequired[UnitType]


class HoursOfOperationConfigTypeDef(TypedDict):
    Day: HoursOfOperationDaysType
    StartTime: HoursOfOperationTimeSliceTypeDef
    EndTime: HoursOfOperationTimeSliceTypeDef


class HoursOfOperationOverrideConfigTypeDef(TypedDict):
    Day: NotRequired[OverrideDaysType]
    StartTime: NotRequired[OverrideTimeSliceTypeDef]
    EndTime: NotRequired[OverrideTimeSliceTypeDef]


class OperationalHourTypeDef(TypedDict):
    Start: NotRequired[OverrideTimeSliceTypeDef]
    End: NotRequired[OverrideTimeSliceTypeDef]


class OverrideHourTypeDef(TypedDict):
    Start: NotRequired[OverrideTimeSliceTypeDef]
    End: NotRequired[OverrideTimeSliceTypeDef]
    OverrideName: NotRequired[str]
    OperationalStatus: NotRequired[OperationalStatusType]


class ListHoursOfOperationsResponseTypeDef(TypedDict):
    HoursOfOperationSummaryList: list[HoursOfOperationSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class ListChildHoursOfOperationsResponseTypeDef(TypedDict):
    ChildHoursOfOperationsSummaryList: list[HoursOfOperationsIdentifierTypeDef]
    LastModifiedTime: datetime
    LastModifiedRegion: str
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class WorkspaceThemeImagesTypeDef(TypedDict):
    Logo: NotRequired[ImagesLogoTypeDef]


class InboundEmailContentTypeDef(TypedDict):
    MessageSourceType: Literal["RAW"]
    RawMessage: NotRequired[InboundRawMessageTypeDef]


class InstanceTypeDef(TypedDict):
    Id: NotRequired[str]
    Arn: NotRequired[str]
    IdentityManagementType: NotRequired[DirectoryTypeType]
    InstanceAlias: NotRequired[str]
    CreatedTime: NotRequired[datetime]
    ServiceRole: NotRequired[str]
    InstanceStatus: NotRequired[InstanceStatusType]
    StatusReason: NotRequired[InstanceStatusReasonTypeDef]
    InboundCallsEnabled: NotRequired[bool]
    OutboundCallsEnabled: NotRequired[bool]
    InstanceAccessUrl: NotRequired[str]
    Tags: NotRequired[dict[str, str]]


class ListInstancesResponseTypeDef(TypedDict):
    InstanceSummaryList: list[InstanceSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class ListIntegrationAssociationsResponseTypeDef(TypedDict):
    IntegrationAssociationSummaryList: list[IntegrationAssociationSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class InvisibleFieldInfoTypeDef(TypedDict):
    Id: NotRequired[TaskTemplateFieldIdentifierTypeDef]


class ReadOnlyFieldInfoTypeDef(TypedDict):
    Id: NotRequired[TaskTemplateFieldIdentifierTypeDef]


class RequiredFieldInfoTypeDef(TypedDict):
    Id: NotRequired[TaskTemplateFieldIdentifierTypeDef]


class TaskTemplateDefaultFieldValueTypeDef(TypedDict):
    Id: NotRequired[TaskTemplateFieldIdentifierTypeDef]
    DefaultValue: NotRequired[str]


TaskTemplateFieldOutputTypeDef = TypedDict(
    "TaskTemplateFieldOutputTypeDef",
    {
        "Id": TaskTemplateFieldIdentifierTypeDef,
        "Description": NotRequired[str],
        "Type": NotRequired[TaskTemplateFieldTypeType],
        "SingleSelectOptions": NotRequired[list[str]],
    },
)
TaskTemplateFieldTypeDef = TypedDict(
    "TaskTemplateFieldTypeDef",
    {
        "Id": TaskTemplateFieldIdentifierTypeDef,
        "Description": NotRequired[str],
        "Type": NotRequired[TaskTemplateFieldTypeType],
        "SingleSelectOptions": NotRequired[Sequence[str]],
    },
)


class ListDataTablePrimaryValuesRequestPaginateTypeDef(TypedDict):
    InstanceId: str
    DataTableId: str
    RecordIds: NotRequired[Sequence[str]]
    PrimaryAttributeValues: NotRequired[Sequence[PrimaryAttributeValueFilterTypeDef]]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListDataTablePrimaryValuesRequestTypeDef(TypedDict):
    InstanceId: str
    DataTableId: str
    RecordIds: NotRequired[Sequence[str]]
    PrimaryAttributeValues: NotRequired[Sequence[PrimaryAttributeValueFilterTypeDef]]
    NextToken: NotRequired[str]
    MaxResults: NotRequired[int]


class ListDataTableValuesRequestPaginateTypeDef(TypedDict):
    InstanceId: str
    DataTableId: str
    RecordIds: NotRequired[Sequence[str]]
    PrimaryAttributeValues: NotRequired[Sequence[PrimaryAttributeValueFilterTypeDef]]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListDataTableValuesRequestTypeDef(TypedDict):
    InstanceId: str
    DataTableId: str
    RecordIds: NotRequired[Sequence[str]]
    PrimaryAttributeValues: NotRequired[Sequence[PrimaryAttributeValueFilterTypeDef]]
    NextToken: NotRequired[str]
    MaxResults: NotRequired[int]


class ListMetricsResponseTypeDef(TypedDict):
    MetricSummaryList: list[MetricSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class ListPhoneNumbersResponseTypeDef(TypedDict):
    PhoneNumberSummaryList: list[PhoneNumberSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class ListPhoneNumbersV2ResponseTypeDef(TypedDict):
    ListPhoneNumbersSummaryList: list[ListPhoneNumbersSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class ListPredefinedAttributesResponseTypeDef(TypedDict):
    PredefinedAttributeSummaryList: list[PredefinedAttributeSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class ListPromptsResponseTypeDef(TypedDict):
    PromptSummaryList: list[PromptSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class ListQueueQuickConnectsResponseTypeDef(TypedDict):
    QuickConnectSummaryList: list[QuickConnectSummaryTypeDef]
    LastModifiedTime: datetime
    LastModifiedRegion: str
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class ListQuickConnectsResponseTypeDef(TypedDict):
    QuickConnectSummaryList: list[QuickConnectSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class ListQueuesResponseTypeDef(TypedDict):
    QueueSummaryList: list[QueueSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class ListReplicationFindingsResponseTypeDef(TypedDict):
    ReplicationFindingsList: list[ReplicationFindingTypeDef]
    ApproximateDriftedResourceCounts: list[ApproximateDriftedResourceCountTypeDef]
    ResourceReplicationStatuses: list[ResourceReplicationStatusTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class ListRoutingProfileManualAssignmentQueuesResponseTypeDef(TypedDict):
    RoutingProfileManualAssignmentQueueConfigSummaryList: list[
        RoutingProfileManualAssignmentQueueConfigSummaryTypeDef
    ]
    LastModifiedTime: datetime
    LastModifiedRegion: str
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class ListRoutingProfileQueuesResponseTypeDef(TypedDict):
    RoutingProfileQueueConfigSummaryList: list[RoutingProfileQueueConfigSummaryTypeDef]
    LastModifiedTime: datetime
    LastModifiedRegion: str
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class ListRoutingProfilesResponseTypeDef(TypedDict):
    RoutingProfileSummaryList: list[RoutingProfileSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class ListSecurityKeysResponseTypeDef(TypedDict):
    SecurityKeys: list[SecurityKeyTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class ListSecurityProfilesResponseTypeDef(TypedDict):
    SecurityProfileSummaryList: list[SecurityProfileSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class ListTaskTemplatesResponseTypeDef(TypedDict):
    TaskTemplates: list[TaskTemplateMetadataTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class ListTestCaseExecutionsResponseTypeDef(TypedDict):
    TestCaseExecutions: list[TestCaseExecutionTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class ListTestCasesResponseTypeDef(TypedDict):
    TestCaseSummaryList: list[TestCaseSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class ListTrafficDistributionGroupUsersResponseTypeDef(TypedDict):
    TrafficDistributionGroupUserSummaryList: list[TrafficDistributionGroupUserSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class ListTrafficDistributionGroupsResponseTypeDef(TypedDict):
    TrafficDistributionGroupSummaryList: list[TrafficDistributionGroupSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class ListUseCasesResponseTypeDef(TypedDict):
    UseCaseSummaryList: list[UseCaseTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class ListUserNotificationsResponseTypeDef(TypedDict):
    UserNotifications: list[UserNotificationSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class ListUsersResponseTypeDef(TypedDict):
    UserSummaryList: list[UserSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class ListViewVersionsResponseTypeDef(TypedDict):
    ViewVersionSummaryList: list[ViewVersionSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class ListViewsResponseTypeDef(TypedDict):
    ViewsSummaryList: list[ViewSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class ListWorkspaceMediaResponseTypeDef(TypedDict):
    Media: list[MediaItemTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class ListWorkspacePagesResponseTypeDef(TypedDict):
    WorkspacePageList: list[WorkspacePageTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class ListWorkspacesResponseTypeDef(TypedDict):
    WorkspaceSummaryList: list[WorkspaceSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


MetricFilterNumberConditionUnionTypeDef = Union[
    MetricFilterNumberConditionTypeDef, MetricFilterNumberConditionOutputTypeDef
]


class MetricFilterOutputTypeDef(TypedDict):
    MetricFilterKey: str
    Negate: NotRequired[bool]
    NumberCondition: NotRequired[MetricFilterNumberConditionOutputTypeDef]
    StringCondition: NotRequired[MetricFilterStringConditionOutputTypeDef]
    BooleanCondition: NotRequired[MetricFilterBooleanConditionTypeDef]


class RelatedEventSourceAttributeConditionOutputTypeDef(TypedDict):
    NumberCondition: NotRequired[MetricFilterNumberConditionOutputTypeDef]
    StringCondition: NotRequired[MetricFilterStringConditionOutputTypeDef]
    BooleanCondition: NotRequired[MetricFilterBooleanConditionTypeDef]


MetricFilterStringConditionUnionTypeDef = Union[
    MetricFilterStringConditionTypeDef, MetricFilterStringConditionOutputTypeDef
]


class MetricFilterTypeDef(TypedDict):
    MetricFilterKey: str
    Negate: NotRequired[bool]
    NumberCondition: NotRequired[MetricFilterNumberConditionTypeDef]
    StringCondition: NotRequired[MetricFilterStringConditionTypeDef]
    BooleanCondition: NotRequired[MetricFilterBooleanConditionTypeDef]


MetricFilterV2UnionTypeDef = Union[MetricFilterV2TypeDef, MetricFilterV2OutputTypeDef]


class MetricV2OutputTypeDef(TypedDict):
    Name: NotRequired[str]
    Threshold: NotRequired[list[ThresholdV2TypeDef]]
    MetricId: NotRequired[str]
    MetricFilters: NotRequired[list[MetricFilterV2OutputTypeDef]]


MultiSelectQuestionRuleCategoryAutomationUnionTypeDef = Union[
    MultiSelectQuestionRuleCategoryAutomationTypeDef,
    MultiSelectQuestionRuleCategoryAutomationOutputTypeDef,
]


class NewSessionDetailsTypeDef(TypedDict):
    SupportedMessagingContentTypes: NotRequired[Sequence[str]]
    ParticipantDetails: NotRequired[ParticipantDetailsTypeDef]
    Attributes: NotRequired[Mapping[str, str]]
    StreamingConfiguration: NotRequired[ChatStreamingConfigurationTypeDef]


class NextContactMetadataTypeDef(TypedDict):
    QuickConnectContactData: NotRequired[QuickConnectContactDataTypeDef]


class SendInAppNotificationActionDefinitionOutputTypeDef(TypedDict):
    Content: dict[LocaleCodeType, str]
    Recipient: NotificationRecipientTypeOutputTypeDef
    Exclusion: NotRequired[NotificationRecipientTypeOutputTypeDef]
    Priority: NotRequired[ConfigurableNotificationPriorityType]


class SendNotificationActionDefinitionOutputTypeDef(TypedDict):
    DeliveryMethod: Literal["EMAIL"]
    Content: str
    ContentType: Literal["PLAIN_TEXT"]
    Recipient: NotificationRecipientTypeOutputTypeDef
    Subject: NotRequired[str]
    Exclusion: NotRequired[NotificationRecipientTypeOutputTypeDef]


NotificationRecipientTypeUnionTypeDef = Union[
    NotificationRecipientTypeTypeDef, NotificationRecipientTypeOutputTypeDef
]


class SearchNotificationsResponseTypeDef(TypedDict):
    Notifications: list[NotificationSearchSummaryTypeDef]
    ApproximateTotalCount: int
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class WorkspaceThemePaletteTypeDef(TypedDict):
    Header: NotRequired[PaletteHeaderTypeDef]
    Navigation: NotRequired[PaletteNavigationTypeDef]
    Canvas: NotRequired[PaletteCanvasTypeDef]
    Primary: NotRequired[PalettePrimaryTypeDef]


class ParticipantTimerConfigurationTypeDef(TypedDict):
    ParticipantRole: TimerEligibleParticipantRolesType
    TimerType: ParticipantTimerTypeType
    TimerValue: ParticipantTimerValueTypeDef


class StartAssistantContactRequestTypeDef(TypedDict):
    InstanceId: str
    AiAgent: AiAgentInputTypeDef
    ParticipantDetails: ParticipantDetailsTypeDef
    InitialMessage: NotRequired[ChatMessageTypeDef]
    Attributes: NotRequired[Mapping[str, str]]
    ClientToken: NotRequired[str]
    PersistentChat: NotRequired[PersistentChatTypeDef]
    RelatedContactId: NotRequired[str]


class PreviewOutputTypeDef(TypedDict):
    PostAcceptTimeoutConfig: PostAcceptTimeoutConfigTypeDef
    AllowedUserActions: list[AllowedUserActionType]


class PreviewTypeDef(TypedDict):
    PostAcceptTimeoutConfig: PostAcceptTimeoutConfigTypeDef
    AllowedUserActions: Sequence[AllowedUserActionType]


class PreEvaluationFiltersOutputTypeDef(TypedDict):
    AndConditions: NotRequired[list[PreEvaluationFilterTypeDef]]


class PreEvaluationFiltersTypeDef(TypedDict):
    AndConditions: NotRequired[Sequence[PreEvaluationFilterTypeDef]]


class PredefinedAttributeTypeDef(TypedDict):
    Name: NotRequired[str]
    Values: NotRequired[PredefinedAttributeValuesOutputTypeDef]
    Purposes: NotRequired[list[str]]
    AttributeConfiguration: NotRequired[PredefinedAttributeConfigurationTypeDef]
    LastModifiedTime: NotRequired[datetime]
    LastModifiedRegion: NotRequired[str]


PredefinedAttributeValuesUnionTypeDef = Union[
    PredefinedAttributeValuesTypeDef, PredefinedAttributeValuesOutputTypeDef
]


class PrimaryAttributeAccessControlConfigurationItemOutputTypeDef(TypedDict):
    PrimaryAttributeValues: NotRequired[list[PrimaryAttributeValueOutputTypeDef]]


class PrimaryAttributeAccessControlConfigurationItemTypeDef(TypedDict):
    PrimaryAttributeValues: NotRequired[Sequence[PrimaryAttributeValueTypeDef]]


class QuickConnectConfigTypeDef(TypedDict):
    QuickConnectType: QuickConnectTypeType
    UserConfig: NotRequired[UserQuickConnectConfigTypeDef]
    QueueConfig: NotRequired[QueueQuickConnectConfigTypeDef]
    PhoneConfig: NotRequired[PhoneNumberQuickConnectConfigTypeDef]
    FlowConfig: NotRequired[FlowQuickConnectConfigTypeDef]


class RealTimeContactAnalysisTranscriptItemRedactionTypeDef(TypedDict):
    CharacterOffsets: NotRequired[list[RealTimeContactAnalysisCharacterIntervalTypeDef]]


class RealTimeContactAnalysisTranscriptItemWithCharacterOffsetsTypeDef(TypedDict):
    Id: str
    CharacterOffsets: NotRequired[RealTimeContactAnalysisCharacterIntervalTypeDef]


class RealTimeContactAnalysisTranscriptItemWithContentTypeDef(TypedDict):
    Id: str
    Content: NotRequired[str]
    CharacterOffsets: NotRequired[RealTimeContactAnalysisCharacterIntervalTypeDef]


class RealTimeContactAnalysisSegmentAttachmentsTypeDef(TypedDict):
    Id: str
    ParticipantId: str
    ParticipantRole: ParticipantRoleType
    Attachments: list[RealTimeContactAnalysisAttachmentTypeDef]
    Time: RealTimeContactAnalysisTimeDataTypeDef
    DisplayName: NotRequired[str]


class RealTimeContactAnalysisSegmentEventTypeDef(TypedDict):
    Id: str
    EventType: str
    Time: RealTimeContactAnalysisTimeDataTypeDef
    ParticipantId: NotRequired[str]
    ParticipantRole: NotRequired[ParticipantRoleType]
    DisplayName: NotRequired[str]


class RecurrenceConfigOutputTypeDef(TypedDict):
    RecurrencePattern: RecurrencePatternOutputTypeDef


class RecurrenceConfigTypeDef(TypedDict):
    RecurrencePattern: RecurrencePatternTypeDef


class ReferenceSummaryTypeDef(TypedDict):
    Url: NotRequired[UrlReferenceTypeDef]
    Attachment: NotRequired[AttachmentReferenceTypeDef]
    EmailMessage: NotRequired[EmailMessageReferenceTypeDef]
    EmailMessageRedacted: NotRequired[EmailMessageReferenceTypeDef]
    EmailMessagePlainText: NotRequired[EmailMessageReferenceTypeDef]
    EmailMessagePlainTextRedacted: NotRequired[EmailMessageReferenceTypeDef]
    String: NotRequired[StringReferenceTypeDef]
    Number: NotRequired[NumberReferenceTypeDef]
    Date: NotRequired[DateReferenceTypeDef]
    Email: NotRequired[EmailReferenceTypeDef]
    ContactAnalysis: NotRequired[ContactAnalysisReferenceTypeDef]
    VoicemailRecording: NotRequired[VoicemailRecordingReferenceTypeDef]
    VoicemailRecordingRedacted: NotRequired[VoicemailRecordingReferenceTypeDef]
    VoicemailAnalysis: NotRequired[VoicemailAnalysisReferenceTypeDef]
    VoicemailAnalysisRedacted: NotRequired[VoicemailAnalysisReferenceTypeDef]


class ReplicationConfigurationTypeDef(TypedDict):
    ReplicationStatusSummaryList: NotRequired[list[ReplicationStatusSummaryTypeDef]]
    SourceRegion: NotRequired[str]
    GlobalSignInEndpoint: NotRequired[str]


class ResourceTagsSearchCriteriaTypeDef(TypedDict):
    TagSearchCondition: NotRequired[TagSearchConditionTypeDef]


class SyntheticCustomerScenarioOutputTypeDef(TypedDict):
    Name: NotRequired[str]
    Goal: NotRequired[str]
    ExpectedOutcome: NotRequired[str]
    InitialQuery: NotRequired[str]
    StopConditions: NotRequired[ScenarioStopConditionsTypeDef]
    KnownInputs: NotRequired[list[ScenarioKnownInputTypeDef]]


class SyntheticCustomerScenarioTypeDef(TypedDict):
    Name: NotRequired[str]
    Goal: NotRequired[str]
    ExpectedOutcome: NotRequired[str]
    InitialQuery: NotRequired[str]
    StopConditions: NotRequired[ScenarioStopConditionsTypeDef]
    KnownInputs: NotRequired[Sequence[ScenarioKnownInputTypeDef]]


class SearchResourceTagsResponseTypeDef(TypedDict):
    Tags: list[TagSetTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class SearchSecurityProfilesResponseTypeDef(TypedDict):
    SecurityProfiles: list[SecurityProfileSearchSummaryTypeDef]
    ApproximateTotalCount: int
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class SearchVocabulariesResponseTypeDef(TypedDict):
    VocabularySummaryList: list[VocabularySummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class SearchWorkspaceAssociationsResponseTypeDef(TypedDict):
    WorkspaceAssociations: list[WorkspaceAssociationSearchSummaryTypeDef]
    ApproximateTotalCount: int
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class SearchWorkspacesResponseTypeDef(TypedDict):
    Workspaces: list[WorkspaceSearchSummaryTypeDef]
    ApproximateTotalCount: int
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class SearchableRoutingCriteriaStepTypeDef(TypedDict):
    AgentCriteria: NotRequired[SearchableAgentCriteriaStepTypeDef]


class SearchableContactAttributesTypeDef(TypedDict):
    Criteria: Sequence[SearchableContactAttributesCriteriaTypeDef]
    MatchType: NotRequired[SearchContactsMatchTypeType]


class SearchableSegmentAttributesTypeDef(TypedDict):
    Criteria: Sequence[SearchableSegmentAttributesCriteriaTypeDef]
    MatchType: NotRequired[SearchContactsMatchTypeType]


SegmentAttributeValueUnionTypeDef = Union[
    SegmentAttributeValueTypeDef, SegmentAttributeValueOutputTypeDef
]


class WebNotificationSourceTypeDef(TypedDict):
    SourceCampaign: SourceCampaignTypeDef


class SignInConfigOutputTypeDef(TypedDict):
    Distributions: list[SignInDistributionTypeDef]


class SignInConfigTypeDef(TypedDict):
    Distributions: Sequence[SignInDistributionTypeDef]


class StartAttachedFileUploadResponseTypeDef(TypedDict):
    FileArn: str
    FileId: str
    CreationTime: str
    FileStatus: FileStatusTypeType
    CreatedBy: CreatedByInfoTypeDef
    UploadUrlMetadata: UploadUrlMetadataTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class StartChatContactResponseTypeDef(TypedDict):
    ContactId: str
    ParticipantId: str
    ParticipantToken: str
    ContinuedFromContactId: str
    ConnectionCredentials: ConnectionCredentialsTypeDef
    Websocket: WebsocketTypeDef
    StreamingId: str
    ResponseMetadata: ResponseMetadataTypeDef


class StartContactRecordingRequestTypeDef(TypedDict):
    InstanceId: str
    ContactId: str
    InitialContactId: str
    VoiceRecordingConfiguration: VoiceRecordingConfigurationTypeDef


class TemplatedMessageConfigTypeDef(TypedDict):
    KnowledgeBaseId: str
    MessageTemplateId: str
    TemplateAttributes: TemplateAttributesTypeDef


TestCaseEntryPointOutputTypeDef = TypedDict(
    "TestCaseEntryPointOutputTypeDef",
    {
        "Type": NotRequired[TestCaseEntryPointTypeType],
        "VoiceCallEntryPointParameters": NotRequired[VoiceCallEntryPointParametersOutputTypeDef],
        "ChatEntryPointParameters": NotRequired[ChatEntryPointParametersTypeDef],
    },
)
TestCaseEntryPointTypeDef = TypedDict(
    "TestCaseEntryPointTypeDef",
    {
        "Type": NotRequired[TestCaseEntryPointTypeType],
        "VoiceCallEntryPointParameters": NotRequired[VoiceCallEntryPointParametersTypeDef],
        "ChatEntryPointParameters": NotRequired[ChatEntryPointParametersTypeDef],
    },
)


class TranscriptTypeDef(TypedDict):
    Criteria: Sequence[TranscriptCriteriaTypeDef]
    MatchType: NotRequired[SearchContactsMatchTypeType]


class UpdateOutboundEmailContentTypeDef(TypedDict):
    MessageSourceType: Literal["RAW"]
    RawMessage: UpdateOutboundRawMessageTypeDef


class ValidationOutputTypeDef(TypedDict):
    MinLength: NotRequired[int]
    MaxLength: NotRequired[int]
    MinValues: NotRequired[int]
    MaxValues: NotRequired[int]
    IgnoreCase: NotRequired[bool]
    Minimum: NotRequired[float]
    Maximum: NotRequired[float]
    ExclusiveMinimum: NotRequired[float]
    ExclusiveMaximum: NotRequired[float]
    MultipleOf: NotRequired[float]
    Enum: NotRequired[ValidationEnumOutputTypeDef]


class ValidationTypeDef(TypedDict):
    MinLength: NotRequired[int]
    MaxLength: NotRequired[int]
    MinValues: NotRequired[int]
    MaxValues: NotRequired[int]
    IgnoreCase: NotRequired[bool]
    Minimum: NotRequired[float]
    Maximum: NotRequired[float]
    ExclusiveMinimum: NotRequired[float]
    ExclusiveMaximum: NotRequired[float]
    MultipleOf: NotRequired[float]
    Enum: NotRequired[ValidationEnumTypeDef]


ViewTypeDef = TypedDict(
    "ViewTypeDef",
    {
        "Id": NotRequired[str],
        "Arn": NotRequired[str],
        "Name": NotRequired[str],
        "Status": NotRequired[ViewStatusType],
        "Type": NotRequired[ViewTypeType],
        "Description": NotRequired[str],
        "Version": NotRequired[int],
        "VersionDescription": NotRequired[str],
        "Content": NotRequired[ViewContentTypeDef],
        "Tags": NotRequired[dict[str, str]],
        "CreatedTime": NotRequired[datetime],
        "LastModifiedTime": NotRequired[datetime],
        "ViewContentSha256": NotRequired[str],
    },
)


class ListRulesResponseTypeDef(TypedDict):
    RuleSummaryList: list[RuleSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class CreateUserRequestTypeDef(TypedDict):
    Username: str
    SecurityProfileIds: Sequence[str]
    RoutingProfileId: str
    InstanceId: str
    Password: NotRequired[str]
    IdentityInfo: NotRequired[UserIdentityInfoTypeDef]
    PhoneConfig: NotRequired[UserPhoneConfigTypeDef]
    DirectoryUserId: NotRequired[str]
    HierarchyGroupId: NotRequired[str]
    AutoAcceptConfigs: NotRequired[Sequence[AutoAcceptConfigTypeDef]]
    AfterContactWorkConfigs: NotRequired[Sequence[AfterContactWorkConfigPerChannelTypeDef]]
    PhoneNumberConfigs: NotRequired[Sequence[PhoneNumberConfigTypeDef]]
    PersistentConnectionConfigs: NotRequired[Sequence[PersistentConnectionConfigTypeDef]]
    VoiceEnhancementConfigs: NotRequired[Sequence[VoiceEnhancementConfigTypeDef]]
    Tags: NotRequired[Mapping[str, str]]


class UpdateUserConfigRequestTypeDef(TypedDict):
    UserId: str
    InstanceId: str
    AutoAcceptConfigs: NotRequired[Sequence[AutoAcceptConfigTypeDef]]
    AfterContactWorkConfigs: NotRequired[Sequence[AfterContactWorkConfigPerChannelTypeDef]]
    PhoneNumberConfigs: NotRequired[Sequence[PhoneNumberConfigTypeDef]]
    PersistentConnectionConfigs: NotRequired[Sequence[PersistentConnectionConfigTypeDef]]
    VoiceEnhancementConfigs: NotRequired[Sequence[VoiceEnhancementConfigTypeDef]]


class UserSearchSummaryTypeDef(TypedDict):
    Arn: NotRequired[str]
    DirectoryUserId: NotRequired[str]
    HierarchyGroupId: NotRequired[str]
    Id: NotRequired[str]
    IdentityInfo: NotRequired[UserIdentityInfoLiteTypeDef]
    PhoneConfig: NotRequired[UserPhoneConfigTypeDef]
    RoutingProfileId: NotRequired[str]
    SecurityProfileIds: NotRequired[list[str]]
    Tags: NotRequired[dict[str, str]]
    Username: NotRequired[str]
    AutoAcceptConfigs: NotRequired[list[AutoAcceptConfigTypeDef]]
    AfterContactWorkConfigs: NotRequired[list[AfterContactWorkConfigPerChannelTypeDef]]
    PhoneNumberConfigs: NotRequired[list[PhoneNumberConfigTypeDef]]
    PersistentConnectionConfigs: NotRequired[list[PersistentConnectionConfigTypeDef]]
    VoiceEnhancementConfigs: NotRequired[list[VoiceEnhancementConfigTypeDef]]


class UserTypeDef(TypedDict):
    Id: NotRequired[str]
    Arn: NotRequired[str]
    Username: NotRequired[str]
    IdentityInfo: NotRequired[UserIdentityInfoTypeDef]
    PhoneConfig: NotRequired[UserPhoneConfigTypeDef]
    DirectoryUserId: NotRequired[str]
    SecurityProfileIds: NotRequired[list[str]]
    RoutingProfileId: NotRequired[str]
    HierarchyGroupId: NotRequired[str]
    Tags: NotRequired[dict[str, str]]
    AutoAcceptConfigs: NotRequired[list[AutoAcceptConfigTypeDef]]
    AfterContactWorkConfigs: NotRequired[list[AfterContactWorkConfigPerChannelTypeDef]]
    PhoneNumberConfigs: NotRequired[list[PhoneNumberConfigTypeDef]]
    PersistentConnectionConfigs: NotRequired[list[PersistentConnectionConfigTypeDef]]
    VoiceEnhancementConfigs: NotRequired[list[VoiceEnhancementConfigTypeDef]]
    LastModifiedTime: NotRequired[datetime]
    LastModifiedRegion: NotRequired[str]


AgentConfigUnionTypeDef = Union[AgentConfigTypeDef, AgentConfigOutputTypeDef]
TelephonyConfigUnionTypeDef = Union[TelephonyConfigTypeDef, TelephonyConfigOutputTypeDef]


class AgentInfoTypeDef(TypedDict):
    Id: NotRequired[str]
    AcceptedByAgentTimestamp: NotRequired[datetime]
    PreviewEndTimestamp: NotRequired[datetime]
    ConnectedToAgentTimestamp: NotRequired[datetime]
    AgentPauseDurationInSeconds: NotRequired[int]
    HierarchyGroups: NotRequired[HierarchyGroupsTypeDef]
    DeviceInfo: NotRequired[DeviceInfoTypeDef]
    Capabilities: NotRequired[ParticipantCapabilitiesTypeDef]
    AfterContactWorkDuration: NotRequired[int]
    AfterContactWorkStartTimestamp: NotRequired[datetime]
    AfterContactWorkEndTimestamp: NotRequired[datetime]
    AgentInitiatedHoldDuration: NotRequired[int]
    StateTransitions: NotRequired[list[StateTransitionTypeDef]]
    VoiceEnhancementMode: NotRequired[VoiceEnhancementModeType]
    ActiveRegion: NotRequired[str]


class CreateParticipantRequestTypeDef(TypedDict):
    InstanceId: str
    ContactId: str
    ParticipantDetails: ParticipantDetailsToAddTypeDef
    ClientToken: NotRequired[str]


class QualityMetricsTypeDef(TypedDict):
    Agent: NotRequired[AgentQualityMetricsTypeDef]
    Customer: NotRequired[CustomerQualityMetricsTypeDef]


class SearchPredefinedAttributesRequestPaginateTypeDef(TypedDict):
    InstanceId: str
    SearchCriteria: NotRequired[PredefinedAttributeSearchCriteriaPaginatorTypeDef]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class SearchPredefinedAttributesRequestTypeDef(TypedDict):
    InstanceId: str
    NextToken: NotRequired[str]
    MaxResults: NotRequired[int]
    SearchCriteria: NotRequired[PredefinedAttributeSearchCriteriaTypeDef]


class AttributeConditionOutputTypeDef(TypedDict):
    Name: NotRequired[str]
    Value: NotRequired[str]
    ProficiencyLevel: NotRequired[float]
    Range: NotRequired[RangeTypeDef]
    MatchCriteria: NotRequired[MatchCriteriaOutputTypeDef]
    ComparisonOperator: NotRequired[str]


class MatchCriteriaTypeDef(TypedDict):
    AgentsCriteria: NotRequired[AgentsCriteriaUnionTypeDef]


class RelationshipCardinalityReductionOutputTypeDef(TypedDict):
    SingleEventSelection: NotRequired[SingleEventSelectionTypeDef]
    AggregateReduction: NotRequired[AggregateReductionOutputTypeDef]


AggregateReductionUnionTypeDef = Union[AggregateReductionTypeDef, AggregateReductionOutputTypeDef]


class SearchEmailAddressesResponseTypeDef(TypedDict):
    EmailAddresses: list[EmailAddressMetadataTypeDef]
    ApproximateTotalCount: int
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class AttachedFilesConfigurationSummaryTypeDef(TypedDict):
    InstanceId: str
    AttachmentScope: AttachmentScopeType
    MaximumSizeLimitInBytes: NotRequired[int]
    ExtensionConfiguration: NotRequired[ExtensionConfigurationOutputTypeDef]


class AttachedFilesConfigurationTypeDef(TypedDict):
    InstanceId: str
    AttachmentScope: AttachmentScopeType
    MaximumSizeLimitInBytes: NotRequired[int]
    ExtensionConfiguration: NotRequired[ExtensionConfigurationOutputTypeDef]
    LastModifiedTime: NotRequired[datetime]


class UpdateAttachedFilesConfigurationResponseTypeDef(TypedDict):
    InstanceId: str
    AttachmentScope: AttachmentScopeType
    MaximumSizeLimitInBytes: int
    ExtensionConfiguration: ExtensionConfigurationOutputTypeDef
    LastModifiedTime: datetime
    ResponseMetadata: ResponseMetadataTypeDef


ExtensionConfigurationUnionTypeDef = Union[
    ExtensionConfigurationTypeDef, ExtensionConfigurationOutputTypeDef
]


class StartContactConversationalAnalyticsJobRequestTypeDef(TypedDict):
    InstanceId: str
    ContactId: str
    AnalyticsModes: Sequence[AnalyticsModeType]
    AnalyticsConfiguration: AnalyticsConfigurationTypeDef
    ClientToken: NotRequired[str]


class BatchGetAttachedFileMetadataResponseTypeDef(TypedDict):
    Files: list[AttachedFileTypeDef]
    Errors: list[AttachedFileErrorTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class AnalyticsMetricDefinitionOutputTypeDef(TypedDict):
    MetricId: NotRequired[str]
    MetricExpression: NotRequired[str]
    MetricExpressionComponents: NotRequired[list[AnalyticsMetricExpressionComponentOutputTypeDef]]
    SegmentId: NotRequired[str]
    Alias: NotRequired[str]
    MetricFilters: NotRequired[list[MetricFilterV2OutputTypeDef]]
    Thresholds: NotRequired[list[MetricThresholdTypeDef]]


class AnalyticsFilterSearchCriteriaOutputTypeDef(TypedDict):
    OrConditions: NotRequired[list[dict[str, Any]]]
    AndConditions: NotRequired[list[dict[str, Any]]]
    NumberCondition: NotRequired[AnalyticsNumberFilterConditionOutputTypeDef]
    StringCondition: NotRequired[AnalyticsStringFilterConditionOutputTypeDef]
    BooleanCondition: NotRequired[AnalyticsBooleanFilterConditionTypeDef]
    MetricCondition: NotRequired[AnalyticsMetricFilterConditionOutputTypeDef]
    TagCondition: NotRequired[AnalyticsTagFilterConditionOutputTypeDef]


class AnalyticsFilterSearchCriteriaPaginatorTypeDef(TypedDict):
    OrConditions: NotRequired[list[dict[str, Any]]]
    AndConditions: NotRequired[list[dict[str, Any]]]
    NumberCondition: NotRequired[AnalyticsNumberFilterConditionOutputTypeDef]
    StringCondition: NotRequired[AnalyticsStringFilterConditionOutputTypeDef]
    BooleanCondition: NotRequired[AnalyticsBooleanFilterConditionTypeDef]
    MetricCondition: NotRequired[AnalyticsMetricFilterConditionOutputTypeDef]
    TagCondition: NotRequired[AnalyticsTagFilterConditionOutputTypeDef]


AnalyticsTagFilterConditionUnionTypeDef = Union[
    AnalyticsTagFilterConditionTypeDef, AnalyticsTagFilterConditionOutputTypeDef
]


class ListBotsResponseTypeDef(TypedDict):
    LexBots: list[LexBotConfigTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class ControlPlaneUserAttributeFilterTypeDef(TypedDict):
    OrConditions: NotRequired[Sequence[AttributeAndConditionTypeDef]]
    AndCondition: NotRequired[AttributeAndConditionTypeDef]
    TagCondition: NotRequired[TagConditionTypeDef]
    HierarchyGroupCondition: NotRequired[HierarchyGroupConditionTypeDef]


class CategoriesAttributeFilterTypeDef(TypedDict):
    OrConditions: NotRequired[Sequence[CategoriesAttributeAndConditionTypeDef]]
    AndCondition: NotRequired[CategoriesAttributeAndConditionTypeDef]
    TagCondition: NotRequired[TagConditionTypeDef]


class ControlPlaneAttributeFilterTypeDef(TypedDict):
    OrConditions: NotRequired[Sequence[CommonAttributeAndConditionTypeDef]]
    AndCondition: NotRequired[CommonAttributeAndConditionTypeDef]
    TagCondition: NotRequired[TagConditionTypeDef]


class AnalyticsDashboardSearchFilterTypeDef(TypedDict):
    TagFilter: NotRequired[ControlPlaneTagFilterTypeDef]


class AnalyticsWidgetSearchFilterTypeDef(TypedDict):
    TagFilter: NotRequired[ControlPlaneTagFilterTypeDef]


class ContactFlowModuleSearchFilterTypeDef(TypedDict):
    TagFilter: NotRequired[ControlPlaneTagFilterTypeDef]


class EmailAddressSearchFilterTypeDef(TypedDict):
    TagFilter: NotRequired[ControlPlaneTagFilterTypeDef]


class HoursOfOperationSearchFilterTypeDef(TypedDict):
    TagFilter: NotRequired[ControlPlaneTagFilterTypeDef]


class MetricSearchFilterTypeDef(TypedDict):
    TagFilter: NotRequired[ControlPlaneTagFilterTypeDef]


class PromptSearchFilterTypeDef(TypedDict):
    TagFilter: NotRequired[ControlPlaneTagFilterTypeDef]


class QueueSearchFilterTypeDef(TypedDict):
    TagFilter: NotRequired[ControlPlaneTagFilterTypeDef]


class QuickConnectSearchFilterTypeDef(TypedDict):
    TagFilter: NotRequired[ControlPlaneTagFilterTypeDef]


class RoutingProfileSearchFilterTypeDef(TypedDict):
    TagFilter: NotRequired[ControlPlaneTagFilterTypeDef]


class SecurityProfilesSearchFilterTypeDef(TypedDict):
    TagFilter: NotRequired[ControlPlaneTagFilterTypeDef]


class TestCaseSearchFilterTypeDef(TypedDict):
    TagFilter: NotRequired[ControlPlaneTagFilterTypeDef]


class RuleAttributeFilterTypeDef(TypedDict):
    OrConditions: NotRequired[Sequence[RuleAttributeAndConditionTypeDef]]
    AndCondition: NotRequired[RuleAttributeAndConditionTypeDef]
    TagCondition: NotRequired[TagConditionTypeDef]


class TaskTemplateAttributeFilterTypeDef(TypedDict):
    OrConditions: NotRequired[Sequence[TaskTemplateAttributeAndConditionTypeDef]]
    AndCondition: NotRequired[TaskTemplateAttributeAndConditionTypeDef]
    TagCondition: NotRequired[TagConditionTypeDef]


class MeetingTypeDef(TypedDict):
    MediaRegion: NotRequired[str]
    MediaPlacement: NotRequired[MediaPlacementTypeDef]
    MeetingFeatures: NotRequired[MeetingFeaturesConfigurationTypeDef]
    MeetingId: NotRequired[str]


class SubmitAutoEvaluationActionDefinitionTypeDef(TypedDict):
    EvaluationFormId: str
    ParticipantSelection: NotRequired[AutoEvaluationParticipantSelectionUnionTypeDef]


class EvaluateDataTableValuesResponseTypeDef(TypedDict):
    Values: list[DataTableEvaluatedValueTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class EvaluateDataTableValuesRequestTypeDef(TypedDict):
    InstanceId: str
    DataTableId: str
    Values: Sequence[DataTableValueEvaluationSetTypeDef]
    TimeZone: NotRequired[str]
    NextToken: NotRequired[str]
    MaxResults: NotRequired[int]


class BatchDescribeDataTableValueRequestTypeDef(TypedDict):
    InstanceId: str
    DataTableId: str
    Values: Sequence[DataTableValueIdentifierTypeDef]


class BatchCreateDataTableValueResponseTypeDef(TypedDict):
    Successful: list[BatchCreateDataTableValueSuccessResultTypeDef]
    Failed: list[BatchCreateDataTableValueFailureResultTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class BatchDeleteDataTableValueResponseTypeDef(TypedDict):
    Successful: list[BatchDeleteDataTableValueSuccessResultTypeDef]
    Failed: list[BatchDeleteDataTableValueFailureResultTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class BatchUpdateDataTableValueResponseTypeDef(TypedDict):
    Successful: list[BatchUpdateDataTableValueSuccessResultTypeDef]
    Failed: list[BatchUpdateDataTableValueFailureResultTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class BatchDeleteDataTableValueRequestTypeDef(TypedDict):
    InstanceId: str
    DataTableId: str
    Values: Sequence[DataTableDeleteValueIdentifierTypeDef]


class DescribeDataTableResponseTypeDef(TypedDict):
    DataTable: DataTableTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class SearchDataTablesResponseTypeDef(TypedDict):
    DataTables: list[DataTableTypeDef]
    ApproximateTotalCount: int
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class BatchDescribeDataTableValueResponseTypeDef(TypedDict):
    Successful: list[BatchDescribeDataTableValueSuccessResultTypeDef]
    Failed: list[BatchDescribeDataTableValueFailureResultTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class ListDataTableValuesResponseTypeDef(TypedDict):
    Values: list[DataTableValueSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class ListDataTablePrimaryValuesResponseTypeDef(TypedDict):
    PrimaryValuesList: list[RecordPrimaryValueTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class AssignSlaActionDefinitionOutputTypeDef(TypedDict):
    SlaAssignmentType: Literal["CASES"]
    CaseSlaConfiguration: NotRequired[CaseSlaConfigurationOutputTypeDef]


class CreateCaseActionDefinitionOutputTypeDef(TypedDict):
    Fields: list[FieldValueOutputTypeDef]
    TemplateId: str


class UpdateCaseActionDefinitionOutputTypeDef(TypedDict):
    Fields: list[FieldValueOutputTypeDef]


ChannelsConfigUnionTypeDef = Union[ChannelsConfigTypeDef, ChannelsConfigOutputTypeDef]


class DescribePhoneNumberResponseTypeDef(TypedDict):
    ClaimedPhoneNumberSummary: ClaimedPhoneNumberSummaryTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class ListConditionTypeDef(TypedDict):
    TargetListType: NotRequired[Literal["PROFICIENCIES"]]
    Conditions: NotRequired[Sequence[ConditionTypeDef]]


class ContactEvaluationAttributeAndConditionTypeDef(TypedDict):
    TagConditions: NotRequired[Sequence[TagConditionTypeDef]]
    AttributeConditions: NotRequired[Sequence[ContactEvaluationAttributeConditionTypeDef]]


class GetCurrentUserDataRequestTypeDef(TypedDict):
    InstanceId: str
    Filters: UserDataFiltersTypeDef
    NextToken: NotRequired[str]
    MaxResults: NotRequired[int]


class ContactFlowAttributeFilterTypeDef(TypedDict):
    OrConditions: NotRequired[Sequence[ContactFlowAttributeAndConditionTypeDef]]
    AndCondition: NotRequired[ContactFlowAttributeAndConditionTypeDef]
    TagCondition: NotRequired[TagConditionTypeDef]
    ContactFlowTypeCondition: NotRequired[ContactFlowTypeConditionTypeDef]


class DescribeContactFlowModuleResponseTypeDef(TypedDict):
    ContactFlowModule: ContactFlowModuleTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class SearchContactFlowModulesResponseTypeDef(TypedDict):
    ContactFlowModules: list[ContactFlowModuleTypeDef]
    ApproximateTotalCount: int
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class ConversationalAnalyticsTypeDef(TypedDict):
    Configuration: NotRequired[ConversationalAnalyticsConfigurationTypeDef]
    ContactAnalysisReferenceState: NotRequired[ContactAnalysisReferenceStateTypeDef]


class GetContactMetricsResponseTypeDef(TypedDict):
    MetricResults: list[ContactMetricResultTypeDef]
    Id: str
    Arn: str
    ResponseMetadata: ResponseMetadataTypeDef


WebNotificationContentTypeDef = TypedDict(
    "WebNotificationContentTypeDef",
    {
        "Type": NotificationTypeType,
        "ViewArn": NotRequired[str],
        "Attributes": NotRequired[ContentAttributesTypeDef],
    },
)


class BatchCreateDataTableValueRequestTypeDef(TypedDict):
    InstanceId: str
    DataTableId: str
    Values: Sequence[DataTableValueTypeDef]


class BatchUpdateDataTableValueRequestTypeDef(TypedDict):
    InstanceId: str
    DataTableId: str
    Values: Sequence[DataTableValueTypeDef]


EvaluationFormItemEnablementSourceValueUnionTypeDef = Union[
    EvaluationFormItemEnablementSourceValueTypeDef,
    EvaluationFormItemEnablementSourceValueOutputTypeDef,
]


class SearchContactsAdditionalTimeRangeCriteriaTypeDef(TypedDict):
    TimeRange: NotRequired[SearchContactsTimeRangeTypeDef]
    TimestampCondition: NotRequired[SearchContactsTimestampConditionTypeDef]


TaskActionDefinitionUnionTypeDef = Union[
    TaskActionDefinitionTypeDef, TaskActionDefinitionOutputTypeDef
]


class DescribeQueueResponseTypeDef(TypedDict):
    Queue: QueueTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class SearchQueuesResponseTypeDef(TypedDict):
    Queues: list[QueueTypeDef]
    ApproximateTotalCount: int
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class MediaConcurrencyOutputTypeDef(TypedDict):
    Channel: ChannelType
    Concurrency: NotRequired[int]
    CrossChannelBehavior: NotRequired[CrossChannelBehaviorTypeDef]
    WorkloadTypeConcurrencies: NotRequired[list[WorkloadTypeConcurrencyTypeDef]]


class MediaConcurrencyTypeDef(TypedDict):
    Channel: ChannelType
    Concurrency: NotRequired[int]
    CrossChannelBehavior: NotRequired[CrossChannelBehaviorTypeDef]
    WorkloadTypeConcurrencies: NotRequired[Sequence[WorkloadTypeConcurrencyTypeDef]]


class CurrentMetricResultTypeDef(TypedDict):
    Dimensions: NotRequired[DimensionsTypeDef]
    Collections: NotRequired[list[CurrentMetricDataTypeDef]]


class AssociateRoutingProfileQueuesRequestTypeDef(TypedDict):
    InstanceId: str
    RoutingProfileId: str
    QueueConfigs: NotRequired[Sequence[RoutingProfileQueueConfigTypeDef]]
    ManualAssignmentQueueConfigs: NotRequired[
        Sequence[RoutingProfileManualAssignmentQueueConfigTypeDef]
    ]


class UpdateRoutingProfileQueuesRequestTypeDef(TypedDict):
    InstanceId: str
    RoutingProfileId: str
    QueueConfigs: Sequence[RoutingProfileQueueConfigTypeDef]


class InstanceStorageConfigTypeDef(TypedDict):
    StorageType: StorageTypeType
    AssociationId: NotRequired[str]
    S3Config: NotRequired[S3ConfigTypeDef]
    KinesisVideoStreamConfig: NotRequired[KinesisVideoStreamConfigTypeDef]
    KinesisStreamConfig: NotRequired[KinesisStreamConfigTypeDef]
    KinesisFirehoseConfig: NotRequired[KinesisFirehoseConfigTypeDef]


class EvaluationAnswerInputTypeDef(TypedDict):
    Value: NotRequired[EvaluationAnswerDataUnionTypeDef]


class ListEvaluationFormAIVersionsResponseTypeDef(TypedDict):
    AIVersionSummaries: list[EvaluationFormAIVersionSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class EvaluationFormItemEnablementConditionOperandOutputTypeDef(TypedDict):
    Expression: NotRequired[EvaluationFormItemEnablementExpressionOutputTypeDef]
    Condition: NotRequired[dict[str, Any]]


class EvaluationFormMultiSelectQuestionAutomationOutputTypeDef(TypedDict):
    Options: NotRequired[list[EvaluationFormMultiSelectQuestionAutomationOptionOutputTypeDef]]
    DefaultOptionRefIds: NotRequired[list[str]]
    AnswerSource: NotRequired[EvaluationFormQuestionAutomationAnswerSourceTypeDef]


class EvaluationFormTextQuestionPropertiesTypeDef(TypedDict):
    Automation: NotRequired[EvaluationFormTextQuestionAutomationTypeDef]


class EvaluationFormNumericQuestionPropertiesOutputTypeDef(TypedDict):
    MinValue: int
    MaxValue: int
    Options: NotRequired[list[EvaluationFormNumericQuestionOptionTypeDef]]
    Automation: NotRequired[EvaluationFormNumericQuestionAutomationTypeDef]


class EvaluationFormNumericQuestionPropertiesTypeDef(TypedDict):
    MinValue: int
    MaxValue: int
    Options: NotRequired[Sequence[EvaluationFormNumericQuestionOptionTypeDef]]
    Automation: NotRequired[EvaluationFormNumericQuestionAutomationTypeDef]


EvaluationFormScoringStrategyUnionTypeDef = Union[
    EvaluationFormScoringStrategyTypeDef, EvaluationFormScoringStrategyOutputTypeDef
]
EvaluationFormQuestionScoringConfigurationUnionTypeDef = Union[
    EvaluationFormQuestionScoringConfigurationTypeDef,
    EvaluationFormQuestionScoringConfigurationOutputTypeDef,
]


class GetEvaluationFormValidationResponseTypeDef(TypedDict):
    Status: EvaluationFormValidationStatusType
    FailureReason: str
    EvaluationFormId: str
    EvaluationFormVersion: int
    StartedTime: datetime
    Findings: list[EvaluationFormValidationFindingTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class ListContactEvaluationsResponseTypeDef(TypedDict):
    EvaluationSummaryList: list[EvaluationSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class EvaluationMetadataTypeDef(TypedDict):
    ContactId: str
    EvaluatorArn: str
    ContactAgentId: NotRequired[str]
    CalibrationSessionId: NotRequired[str]
    Score: NotRequired[EvaluationScoreTypeDef]
    AutoEvaluation: NotRequired[AutoEvaluationDetailsTypeDef]
    Acknowledgement: NotRequired[EvaluationAcknowledgementTypeDef]
    Review: NotRequired[EvaluationReviewMetadataTypeDef]
    ContactParticipant: NotRequired[EvaluationContactParticipantTypeDef]
    SamplingJobId: NotRequired[str]


class EvaluationReviewConfigurationOutputTypeDef(TypedDict):
    ReviewNotificationRecipients: list[EvaluationReviewNotificationRecipientTypeDef]
    EligibilityDays: NotRequired[int]


class EvaluationReviewConfigurationTypeDef(TypedDict):
    ReviewNotificationRecipients: Sequence[EvaluationReviewNotificationRecipientTypeDef]
    EligibilityDays: NotRequired[int]


class SearchContactEvaluationsResponseTypeDef(TypedDict):
    EvaluationSearchSummaryList: list[EvaluationSearchSummaryTypeDef]
    ApproximateTotalCount: int
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class EvaluationAutomationRuleCategoryTypeDef(TypedDict):
    Category: str
    Condition: QuestionRuleCategoryAutomationConditionType
    PointsOfInterest: NotRequired[list[EvaluationTranscriptPointOfInterestTypeDef]]


class EvaluationGenAIAnswerAnalysisDetailsTypeDef(TypedDict):
    Justification: NotRequired[str]
    PointsOfInterest: NotRequired[list[EvaluationTranscriptPointOfInterestTypeDef]]


ExtractInformationActionDefinitionUnionTypeDef = Union[
    ExtractInformationActionDefinitionTypeDef, ExtractInformationActionDefinitionOutputTypeDef
]


class CreateExtractionDefinitionRequestTypeDef(TypedDict):
    InstanceId: str
    Name: str
    ExtractionConfiguration: ExtractionConfigurationTypeDef
    ClientToken: NotRequired[str]
    Display: NotRequired[ExtractionDefinitionDisplayTypeDef]
    Tags: NotRequired[Mapping[str, str]]


class ExtractionDefinitionTypeDef(TypedDict):
    Name: str
    ExtractionDefinitionId: str
    ExtractionDefinitionArn: str
    ExtractionConfiguration: ExtractionConfigurationTypeDef
    CreatedTime: datetime
    LastUpdatedTime: datetime
    LastUpdatedBy: str
    Display: NotRequired[ExtractionDefinitionDisplayTypeDef]
    Tags: NotRequired[dict[str, str]]


class UpdateExtractionDefinitionRequestTypeDef(TypedDict):
    ExtractionDefinitionId: str
    InstanceId: str
    Name: str
    ExtractionConfiguration: ExtractionConfigurationTypeDef
    ClientToken: NotRequired[str]
    Display: NotRequired[ExtractionDefinitionDisplayTypeDef]


CaseSlaConfigurationTypeDef = TypedDict(
    "CaseSlaConfigurationTypeDef",
    {
        "Name": str,
        "Type": Literal["CaseField"],
        "TargetSlaMinutes": int,
        "FieldId": NotRequired[str],
        "TargetFieldValues": NotRequired[Sequence[FieldValueUnionUnionTypeDef]],
    },
)


class FieldValueTypeDef(TypedDict):
    Id: str
    Value: FieldValueUnionUnionTypeDef


class UserDataTypeDef(TypedDict):
    User: NotRequired[UserReferenceTypeDef]
    RoutingProfile: NotRequired[RoutingProfileReferenceTypeDef]
    HierarchyPath: NotRequired[HierarchyPathReferenceTypeDef]
    Status: NotRequired[AgentStatusReferenceTypeDef]
    AvailableSlotsByChannel: NotRequired[dict[ChannelType, int]]
    MaxSlotsByChannel: NotRequired[dict[ChannelType, int]]
    ActiveSlotsByChannel: NotRequired[dict[ChannelType, int]]
    Contacts: NotRequired[list[AgentContactReferenceTypeDef]]
    NextStatus: NotRequired[str]


class HierarchyGroupTypeDef(TypedDict):
    Id: NotRequired[str]
    Arn: NotRequired[str]
    Name: NotRequired[str]
    LevelId: NotRequired[str]
    HierarchyPath: NotRequired[HierarchyPathTypeDef]
    Tags: NotRequired[dict[str, str]]
    LastModifiedTime: NotRequired[datetime]
    LastModifiedRegion: NotRequired[str]


class DescribeUserHierarchyStructureResponseTypeDef(TypedDict):
    HierarchyStructure: HierarchyStructureTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateUserHierarchyStructureRequestTypeDef(TypedDict):
    HierarchyStructure: HierarchyStructureUpdateTypeDef
    InstanceId: str


class GetMetricDataRequestPaginateTypeDef(TypedDict):
    InstanceId: str
    StartTime: TimestampTypeDef
    EndTime: TimestampTypeDef
    Filters: FiltersTypeDef
    HistoricalMetrics: Sequence[HistoricalMetricTypeDef]
    Groupings: NotRequired[Sequence[GroupingType]]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class GetMetricDataRequestTypeDef(TypedDict):
    InstanceId: str
    StartTime: TimestampTypeDef
    EndTime: TimestampTypeDef
    Filters: FiltersTypeDef
    HistoricalMetrics: Sequence[HistoricalMetricTypeDef]
    Groupings: NotRequired[Sequence[GroupingType]]
    NextToken: NotRequired[str]
    MaxResults: NotRequired[int]


class HistoricalMetricDataTypeDef(TypedDict):
    Metric: NotRequired[HistoricalMetricTypeDef]
    Value: NotRequired[float]


class CreateHoursOfOperationRequestTypeDef(TypedDict):
    InstanceId: str
    Name: str
    TimeZone: str
    Config: Sequence[HoursOfOperationConfigTypeDef]
    Description: NotRequired[str]
    ParentHoursOfOperationConfigs: NotRequired[Sequence[ParentHoursOfOperationConfigTypeDef]]
    Tags: NotRequired[Mapping[str, str]]


class HoursOfOperationTypeDef(TypedDict):
    HoursOfOperationId: NotRequired[str]
    HoursOfOperationArn: NotRequired[str]
    Name: NotRequired[str]
    Description: NotRequired[str]
    TimeZone: NotRequired[str]
    Config: NotRequired[list[HoursOfOperationConfigTypeDef]]
    ParentHoursOfOperations: NotRequired[list[HoursOfOperationsIdentifierTypeDef]]
    Tags: NotRequired[dict[str, str]]
    LastModifiedTime: NotRequired[datetime]
    LastModifiedRegion: NotRequired[str]


class UpdateHoursOfOperationRequestTypeDef(TypedDict):
    InstanceId: str
    HoursOfOperationId: str
    Name: NotRequired[str]
    Description: NotRequired[str]
    TimeZone: NotRequired[str]
    Config: NotRequired[Sequence[HoursOfOperationConfigTypeDef]]


class EffectiveHoursOfOperationsTypeDef(TypedDict):
    Date: NotRequired[str]
    OperationalHours: NotRequired[list[OperationalHourTypeDef]]


class EffectiveOverrideHoursTypeDef(TypedDict):
    Date: NotRequired[str]
    OverrideHours: NotRequired[list[OverrideHourTypeDef]]


class TaskTemplateConstraintsOutputTypeDef(TypedDict):
    RequiredFields: NotRequired[list[RequiredFieldInfoTypeDef]]
    ReadOnlyFields: NotRequired[list[ReadOnlyFieldInfoTypeDef]]
    InvisibleFields: NotRequired[list[InvisibleFieldInfoTypeDef]]


class TaskTemplateConstraintsTypeDef(TypedDict):
    RequiredFields: NotRequired[Sequence[RequiredFieldInfoTypeDef]]
    ReadOnlyFields: NotRequired[Sequence[ReadOnlyFieldInfoTypeDef]]
    InvisibleFields: NotRequired[Sequence[InvisibleFieldInfoTypeDef]]


class TaskTemplateDefaultsOutputTypeDef(TypedDict):
    DefaultFieldValues: NotRequired[list[TaskTemplateDefaultFieldValueTypeDef]]


class TaskTemplateDefaultsTypeDef(TypedDict):
    DefaultFieldValues: NotRequired[Sequence[TaskTemplateDefaultFieldValueTypeDef]]


class TaskTemplateSearchSummaryTypeDef(TypedDict):
    Id: str
    Arn: str
    Name: str
    InstanceId: NotRequired[str]
    Description: NotRequired[str]
    Status: NotRequired[TaskTemplateStatusType]
    ContactFlowId: NotRequired[str]
    SelfAssignFlowId: NotRequired[str]
    Fields: NotRequired[list[TaskTemplateFieldOutputTypeDef]]
    Tags: NotRequired[dict[str, str]]
    LastModifiedTime: NotRequired[datetime]
    CreatedTime: NotRequired[datetime]


TaskTemplateFieldUnionTypeDef = Union[TaskTemplateFieldTypeDef, TaskTemplateFieldOutputTypeDef]


class CalculationComponentOutputTypeDef(TypedDict):
    Alias: str
    MetricName: NotRequired[str]
    MetricId: NotRequired[str]
    MetricFilters: NotRequired[list[MetricFilterOutputTypeDef]]


class RelatedEventSourceConditionOutputTypeDef(TypedDict):
    Attribute: str
    Condition: RelatedEventSourceAttributeConditionOutputTypeDef


class RelatedEventSourceAttributeConditionTypeDef(TypedDict):
    NumberCondition: NotRequired[MetricFilterNumberConditionUnionTypeDef]
    StringCondition: NotRequired[MetricFilterStringConditionUnionTypeDef]
    BooleanCondition: NotRequired[MetricFilterBooleanConditionTypeDef]


class CalculationComponentTypeDef(TypedDict):
    Alias: str
    MetricName: NotRequired[str]
    MetricId: NotRequired[str]
    MetricFilters: NotRequired[Sequence[MetricFilterTypeDef]]


class AnalyticsMetricExpressionComponentTypeDef(TypedDict):
    MetricId: NotRequired[str]
    SegmentId: NotRequired[str]
    Alias: NotRequired[str]
    Thresholds: NotRequired[Sequence[MetricThresholdTypeDef]]
    MetricFilters: NotRequired[Sequence[MetricFilterV2UnionTypeDef]]
    DropLastGrouping: NotRequired[bool]


class MetricV2TypeDef(TypedDict):
    Name: NotRequired[str]
    Threshold: NotRequired[Sequence[ThresholdV2TypeDef]]
    MetricId: NotRequired[str]
    MetricFilters: NotRequired[Sequence[MetricFilterV2UnionTypeDef]]


class MetricDataV2TypeDef(TypedDict):
    Metric: NotRequired[MetricV2OutputTypeDef]
    Value: NotRequired[float]


class EvaluationFormMultiSelectQuestionAutomationOptionTypeDef(TypedDict):
    RuleCategory: NotRequired[MultiSelectQuestionRuleCategoryAutomationUnionTypeDef]


class SendChatIntegrationEventRequestTypeDef(TypedDict):
    SourceId: str
    DestinationId: str
    Event: ChatEventTypeDef
    Subtype: NotRequired[str]
    NewSessionDetails: NotRequired[NewSessionDetailsTypeDef]


NextContactEntryTypeDef = TypedDict(
    "NextContactEntryTypeDef",
    {
        "Type": NotRequired[Literal["QUICK_CONNECT"]],
        "NextContactMetadata": NotRequired[NextContactMetadataTypeDef],
    },
)


class SendInAppNotificationActionDefinitionTypeDef(TypedDict):
    Content: Mapping[LocaleCodeType, str]
    Recipient: NotificationRecipientTypeUnionTypeDef
    Exclusion: NotRequired[NotificationRecipientTypeUnionTypeDef]
    Priority: NotRequired[ConfigurableNotificationPriorityType]


class SendNotificationActionDefinitionTypeDef(TypedDict):
    DeliveryMethod: Literal["EMAIL"]
    Content: str
    ContentType: Literal["PLAIN_TEXT"]
    Recipient: NotificationRecipientTypeUnionTypeDef
    Subject: NotRequired[str]
    Exclusion: NotRequired[NotificationRecipientTypeUnionTypeDef]


class WorkspaceThemeConfigTypeDef(TypedDict):
    Palette: NotRequired[WorkspaceThemePaletteTypeDef]
    Images: NotRequired[WorkspaceThemeImagesTypeDef]
    Typography: NotRequired[WorkspaceThemeTypographyTypeDef]


class ChatParticipantRoleConfigTypeDef(TypedDict):
    ParticipantTimerConfigList: Sequence[ParticipantTimerConfigurationTypeDef]


class AgentFirstOutputTypeDef(TypedDict):
    Preview: NotRequired[PreviewOutputTypeDef]


PreviewUnionTypeDef = Union[PreviewTypeDef, PreviewOutputTypeDef]


class RuleSearchSummaryTypeDef(TypedDict):
    Name: str
    RuleId: str
    RuleArn: str
    TriggerEventSource: RuleTriggerEventSourceTypeDef
    ActionSummaries: list[ActionSummaryTypeDef]
    PublishStatus: RulePublishStatusType
    CreatedTime: datetime
    LastUpdatedTime: datetime
    LastUpdatedBy: str
    RuleCapabilityTiers: NotRequired[list[Literal["GenerativeAI"]]]
    PreEvaluationFilters: NotRequired[PreEvaluationFiltersOutputTypeDef]
    Tags: NotRequired[dict[str, str]]


PreEvaluationFiltersUnionTypeDef = Union[
    PreEvaluationFiltersTypeDef, PreEvaluationFiltersOutputTypeDef
]


class DescribePredefinedAttributeResponseTypeDef(TypedDict):
    PredefinedAttribute: PredefinedAttributeTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class SearchPredefinedAttributesResponseTypeDef(TypedDict):
    PredefinedAttributes: list[PredefinedAttributeTypeDef]
    ApproximateTotalCount: int
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class CreatePredefinedAttributeRequestTypeDef(TypedDict):
    InstanceId: str
    Name: str
    Values: NotRequired[PredefinedAttributeValuesUnionTypeDef]
    Purposes: NotRequired[Sequence[str]]
    AttributeConfiguration: NotRequired[InputPredefinedAttributeConfigurationTypeDef]


class UpdatePredefinedAttributeRequestTypeDef(TypedDict):
    InstanceId: str
    Name: str
    Values: NotRequired[PredefinedAttributeValuesUnionTypeDef]
    Purposes: NotRequired[Sequence[str]]
    AttributeConfiguration: NotRequired[InputPredefinedAttributeConfigurationTypeDef]


class DataTableAccessControlConfigurationOutputTypeDef(TypedDict):
    PrimaryAttributeAccessControlConfiguration: NotRequired[
        PrimaryAttributeAccessControlConfigurationItemOutputTypeDef
    ]


class DataTableAccessControlConfigurationTypeDef(TypedDict):
    PrimaryAttributeAccessControlConfiguration: NotRequired[
        PrimaryAttributeAccessControlConfigurationItemTypeDef
    ]


class CreateQuickConnectRequestTypeDef(TypedDict):
    InstanceId: str
    Name: str
    QuickConnectConfig: QuickConnectConfigTypeDef
    Description: NotRequired[str]
    Tags: NotRequired[Mapping[str, str]]


class QuickConnectTypeDef(TypedDict):
    QuickConnectARN: NotRequired[str]
    QuickConnectId: NotRequired[str]
    Name: NotRequired[str]
    Description: NotRequired[str]
    QuickConnectConfig: NotRequired[QuickConnectConfigTypeDef]
    Tags: NotRequired[dict[str, str]]
    LastModifiedTime: NotRequired[datetime]
    LastModifiedRegion: NotRequired[str]


class UpdateQuickConnectConfigRequestTypeDef(TypedDict):
    InstanceId: str
    QuickConnectId: str
    QuickConnectConfig: QuickConnectConfigTypeDef


class RealTimeContactAnalysisSegmentTranscriptTypeDef(TypedDict):
    Id: str
    ParticipantId: str
    ParticipantRole: ParticipantRoleType
    Content: str
    Time: RealTimeContactAnalysisTimeDataTypeDef
    DisplayName: NotRequired[str]
    ContentType: NotRequired[str]
    Redaction: NotRequired[RealTimeContactAnalysisTranscriptItemRedactionTypeDef]
    Sentiment: NotRequired[RealTimeContactAnalysisSentimentLabelType]


class RealTimeContactAnalysisExtractedInformationValueTypeDef(TypedDict):
    Content: str
    PointsOfInterest: list[RealTimeContactAnalysisTranscriptItemWithCharacterOffsetsTypeDef]


class RealTimeContactAnalysisPointOfInterestTypeDef(TypedDict):
    TranscriptItems: NotRequired[
        list[RealTimeContactAnalysisTranscriptItemWithCharacterOffsetsTypeDef]
    ]


class RealTimeContactAnalysisIssueDetectedTypeDef(TypedDict):
    TranscriptItems: list[RealTimeContactAnalysisTranscriptItemWithContentTypeDef]


class HoursOfOperationOverrideTypeDef(TypedDict):
    HoursOfOperationOverrideId: NotRequired[str]
    HoursOfOperationId: NotRequired[str]
    HoursOfOperationArn: NotRequired[str]
    Name: NotRequired[str]
    Description: NotRequired[str]
    Config: NotRequired[list[HoursOfOperationOverrideConfigTypeDef]]
    EffectiveFrom: NotRequired[str]
    EffectiveTill: NotRequired[str]
    RecurrenceConfig: NotRequired[RecurrenceConfigOutputTypeDef]
    OverrideType: NotRequired[OverrideTypeType]


RecurrenceConfigUnionTypeDef = Union[RecurrenceConfigTypeDef, RecurrenceConfigOutputTypeDef]


class ListContactReferencesResponseTypeDef(TypedDict):
    ReferenceSummaryList: list[ReferenceSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class DescribeInstanceResponseTypeDef(TypedDict):
    Instance: InstanceTypeDef
    ReplicationConfiguration: ReplicationConfigurationTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class SearchResourceTagsRequestPaginateTypeDef(TypedDict):
    InstanceId: str
    ResourceTypes: NotRequired[Sequence[str]]
    SearchCriteria: NotRequired[ResourceTagsSearchCriteriaTypeDef]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class SearchResourceTagsRequestTypeDef(TypedDict):
    InstanceId: str
    ResourceTypes: NotRequired[Sequence[str]]
    NextToken: NotRequired[str]
    MaxResults: NotRequired[int]
    SearchCriteria: NotRequired[ResourceTagsSearchCriteriaTypeDef]


class SyntheticCustomerConfigurationOutputTypeDef(TypedDict):
    Enabled: bool
    Persona: NotRequired[SyntheticCustomerPersonaTypeDef]
    Scenario: NotRequired[SyntheticCustomerScenarioOutputTypeDef]


class SyntheticCustomerConfigurationTypeDef(TypedDict):
    Enabled: bool
    Persona: NotRequired[SyntheticCustomerPersonaTypeDef]
    Scenario: NotRequired[SyntheticCustomerScenarioTypeDef]


class SearchableRoutingCriteriaTypeDef(TypedDict):
    Steps: NotRequired[Sequence[SearchableRoutingCriteriaStepTypeDef]]


class CreateContactRequestTypeDef(TypedDict):
    InstanceId: str
    Channel: ChannelType
    InitiationMethod: ContactInitiationMethodType
    ClientToken: NotRequired[str]
    RelatedContactId: NotRequired[str]
    Attributes: NotRequired[Mapping[str, str]]
    References: NotRequired[Mapping[str, ReferenceTypeDef]]
    ExpiryDurationInMinutes: NotRequired[int]
    UserInfo: NotRequired[UserInfoTypeDef]
    InitiateAs: NotRequired[InitiateAsType]
    Name: NotRequired[str]
    Description: NotRequired[str]
    SegmentAttributes: NotRequired[Mapping[str, SegmentAttributeValueUnionTypeDef]]
    PreviousContactId: NotRequired[str]


class StartChatContactRequestTypeDef(TypedDict):
    InstanceId: str
    ContactFlowId: str
    ParticipantDetails: ParticipantDetailsTypeDef
    Attributes: NotRequired[Mapping[str, str]]
    ParticipantConfiguration: NotRequired[ParticipantConfigurationTypeDef]
    InitialMessage: NotRequired[ChatMessageTypeDef]
    ClientToken: NotRequired[str]
    ChatDurationInMinutes: NotRequired[int]
    SupportedMessagingContentTypes: NotRequired[Sequence[str]]
    PersistentChat: NotRequired[PersistentChatTypeDef]
    RelatedContactId: NotRequired[str]
    SegmentAttributes: NotRequired[Mapping[str, SegmentAttributeValueUnionTypeDef]]
    CustomerId: NotRequired[str]
    DisconnectOnCustomerExit: NotRequired[Sequence[Literal["AGENT"]]]
    ConnectionTypes: NotRequired[Sequence[ConnectionTypeType]]
    ChatStreamingConfiguration: NotRequired[ChatStreamingConfigurationTypeDef]


class StartEmailContactRequestTypeDef(TypedDict):
    InstanceId: str
    FromEmailAddress: EmailAddressInfoTypeDef
    DestinationEmailAddress: str
    EmailMessage: InboundEmailContentTypeDef
    Description: NotRequired[str]
    References: NotRequired[Mapping[str, ReferenceTypeDef]]
    Name: NotRequired[str]
    AdditionalRecipients: NotRequired[InboundAdditionalRecipientsTypeDef]
    Attachments: NotRequired[Sequence[EmailAttachmentTypeDef]]
    ContactFlowId: NotRequired[str]
    RelatedContactId: NotRequired[str]
    Attributes: NotRequired[Mapping[str, str]]
    SegmentAttributes: NotRequired[Mapping[str, SegmentAttributeValueUnionTypeDef]]
    ClientToken: NotRequired[str]


class StartTaskContactRequestTypeDef(TypedDict):
    InstanceId: str
    Name: str
    PreviousContactId: NotRequired[str]
    ContactFlowId: NotRequired[str]
    Attributes: NotRequired[Mapping[str, str]]
    References: NotRequired[Mapping[str, ReferenceTypeDef]]
    Description: NotRequired[str]
    ClientToken: NotRequired[str]
    ScheduledTime: NotRequired[TimestampTypeDef]
    TaskTemplateId: NotRequired[str]
    QuickConnectId: NotRequired[str]
    RelatedContactId: NotRequired[str]
    SegmentAttributes: NotRequired[Mapping[str, SegmentAttributeValueUnionTypeDef]]
    Attachments: NotRequired[Sequence[TaskAttachmentTypeDef]]


class StartWebRTCContactRequestTypeDef(TypedDict):
    ContactFlowId: str
    InstanceId: str
    ParticipantDetails: ParticipantDetailsTypeDef
    Attributes: NotRequired[Mapping[str, str]]
    ClientToken: NotRequired[str]
    AllowedCapabilities: NotRequired[AllowedCapabilitiesTypeDef]
    RelatedContactId: NotRequired[str]
    References: NotRequired[Mapping[str, ReferenceTypeDef]]
    Description: NotRequired[str]
    SegmentAttributes: NotRequired[Mapping[str, SegmentAttributeValueUnionTypeDef]]


class UpdateContactRequestTypeDef(TypedDict):
    InstanceId: str
    ContactId: str
    Name: NotRequired[str]
    Description: NotRequired[str]
    References: NotRequired[Mapping[str, ReferenceTypeDef]]
    SegmentAttributes: NotRequired[Mapping[str, SegmentAttributeValueUnionTypeDef]]
    QueueInfo: NotRequired[QueueInfoInputTypeDef]
    UserInfo: NotRequired[UserInfoTypeDef]
    CustomerEndpoint: NotRequired[EndpointTypeDef]
    SystemEndpoint: NotRequired[EndpointTypeDef]
    AdditionalRecipients: NotRequired[NullableAdditionalRecipientsTypeDef]
    AgentContactHandlingConfig: NotRequired[AgentContactHandlingConfigTypeDef]


class GetTrafficDistributionResponseTypeDef(TypedDict):
    TelephonyConfig: TelephonyConfigOutputTypeDef
    Id: str
    Arn: str
    SignInConfig: SignInConfigOutputTypeDef
    AgentConfig: AgentConfigOutputTypeDef
    ChannelsConfig: ChannelsConfigOutputTypeDef
    LastFailoverTime: datetime
    ResponseMetadata: ResponseMetadataTypeDef


SignInConfigUnionTypeDef = Union[SignInConfigTypeDef, SignInConfigOutputTypeDef]


class OutboundEmailContentTypeDef(TypedDict):
    MessageSourceType: OutboundMessageSourceTypeType
    TemplatedMessageConfig: NotRequired[TemplatedMessageConfigTypeDef]
    RawMessage: NotRequired[OutboundRawMessageTypeDef]


class StartOutboundChatContactRequestTypeDef(TypedDict):
    SourceEndpoint: EndpointTypeDef
    DestinationEndpoint: EndpointTypeDef
    InstanceId: str
    SegmentAttributes: Mapping[str, SegmentAttributeValueUnionTypeDef]
    ContactFlowId: str
    Attributes: NotRequired[Mapping[str, str]]
    ChatDurationInMinutes: NotRequired[int]
    ParticipantDetails: NotRequired[ParticipantDetailsTypeDef]
    InitialSystemMessage: NotRequired[ChatMessageTypeDef]
    InitialTemplatedSystemMessage: NotRequired[TemplatedMessageConfigTypeDef]
    RelatedContactId: NotRequired[str]
    SupportedMessagingContentTypes: NotRequired[Sequence[str]]
    ClientToken: NotRequired[str]


TestCaseEntryPointUnionTypeDef = Union[TestCaseEntryPointTypeDef, TestCaseEntryPointOutputTypeDef]


class ContactAnalysisTypeDef(TypedDict):
    Transcript: NotRequired[TranscriptTypeDef]


class UpdateOutboundEmailContactMessageRequestTypeDef(TypedDict):
    InstanceId: str
    ContactId: str
    EmailMessage: UpdateOutboundEmailContentTypeDef


class DataTableAttributeTypeDef(TypedDict):
    Name: str
    ValueType: DataTableAttributeValueTypeType
    AttributeId: NotRequired[str]
    Description: NotRequired[str]
    DataTableId: NotRequired[str]
    DataTableArn: NotRequired[str]
    Primary: NotRequired[bool]
    Version: NotRequired[str]
    LockVersion: NotRequired[DataTableLockVersionTypeDef]
    LastModifiedTime: NotRequired[datetime]
    LastModifiedRegion: NotRequired[str]
    Validation: NotRequired[ValidationOutputTypeDef]


ValidationUnionTypeDef = Union[ValidationTypeDef, ValidationOutputTypeDef]


class CreateViewResponseTypeDef(TypedDict):
    View: ViewTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class CreateViewVersionResponseTypeDef(TypedDict):
    View: ViewTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class DescribeViewResponseTypeDef(TypedDict):
    View: ViewTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class SearchViewsResponseTypeDef(TypedDict):
    Views: list[ViewTypeDef]
    ApproximateTotalCount: int
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class UpdateViewContentResponseTypeDef(TypedDict):
    View: ViewTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class SearchUsersResponseTypeDef(TypedDict):
    Users: list[UserSearchSummaryTypeDef]
    ApproximateTotalCount: int
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class DescribeUserResponseTypeDef(TypedDict):
    User: UserTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class ExpressionOutputTypeDef(TypedDict):
    AttributeCondition: NotRequired[AttributeConditionOutputTypeDef]
    AndExpression: NotRequired[list[dict[str, Any]]]
    OrExpression: NotRequired[list[dict[str, Any]]]
    NotAttributeCondition: NotRequired[AttributeConditionOutputTypeDef]


class ExpressionPaginatorTypeDef(TypedDict):
    AttributeCondition: NotRequired[AttributeConditionOutputTypeDef]
    AndExpression: NotRequired[list[dict[str, Any]]]
    OrExpression: NotRequired[list[dict[str, Any]]]
    NotAttributeCondition: NotRequired[AttributeConditionOutputTypeDef]


MatchCriteriaUnionTypeDef = Union[MatchCriteriaTypeDef, MatchCriteriaOutputTypeDef]


class RelationshipCardinalityReductionTypeDef(TypedDict):
    SingleEventSelection: NotRequired[SingleEventSelectionTypeDef]
    AggregateReduction: NotRequired[AggregateReductionUnionTypeDef]


class ListAttachedFilesConfigurationsResponseTypeDef(TypedDict):
    AttachedFilesConfigurations: list[AttachedFilesConfigurationSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class DescribeAttachedFilesConfigurationResponseTypeDef(TypedDict):
    AttachedFilesConfiguration: AttachedFilesConfigurationTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateAttachedFilesConfigurationRequestTypeDef(TypedDict):
    InstanceId: str
    AttachmentScope: AttachmentScopeType
    MaximumSizeLimitInBytes: NotRequired[int]
    ExtensionConfiguration: NotRequired[ExtensionConfigurationUnionTypeDef]


class AnalyticsWidgetMetricOutputTypeDef(TypedDict):
    MetricDefinition: AnalyticsMetricDefinitionOutputTypeDef
    DisplayProperties: NotRequired[str]
    Overrides: NotRequired[AnalyticsWidgetMetricOverridesTypeDef]
    Visibility: NotRequired[str]


class AnalyticsDataSegmentOutputTypeDef(TypedDict):
    Id: NotRequired[str]
    TimeRange: NotRequired[AnalyticsTimeRangeSegmentTypeDef]
    Filters: NotRequired[AnalyticsFilterSearchCriteriaOutputTypeDef]


class AnalyticsMetricConfigurationOverridesOutputTypeDef(TypedDict):
    SortOrder: NotRequired[AnalyticsWidgetSortOrderTypeDef]
    Filters: NotRequired[AnalyticsFilterSearchCriteriaOutputTypeDef]


class AnalyticsDataSegmentPaginatorTypeDef(TypedDict):
    Id: NotRequired[str]
    TimeRange: NotRequired[AnalyticsTimeRangeSegmentTypeDef]
    Filters: NotRequired[AnalyticsFilterSearchCriteriaPaginatorTypeDef]


class AnalyticsMetricConfigurationOverridesPaginatorTypeDef(TypedDict):
    SortOrder: NotRequired[AnalyticsWidgetSortOrderTypeDef]
    Filters: NotRequired[AnalyticsFilterSearchCriteriaPaginatorTypeDef]


class AnalyticsFilterSearchCriteriaTypeDef(TypedDict):
    OrConditions: NotRequired[Sequence[Mapping[str, Any]]]
    AndConditions: NotRequired[Sequence[Mapping[str, Any]]]
    NumberCondition: NotRequired[AnalyticsNumberFilterConditionUnionTypeDef]
    StringCondition: NotRequired[AnalyticsStringFilterConditionUnionTypeDef]
    BooleanCondition: NotRequired[AnalyticsBooleanFilterConditionTypeDef]
    MetricCondition: NotRequired[AnalyticsMetricFilterConditionUnionTypeDef]
    TagCondition: NotRequired[AnalyticsTagFilterConditionUnionTypeDef]


class UserSearchFilterTypeDef(TypedDict):
    TagFilter: NotRequired[ControlPlaneTagFilterTypeDef]
    UserAttributeFilter: NotRequired[ControlPlaneUserAttributeFilterTypeDef]


class RealTimeContactAnalysisSegmentsFilterTypeDef(TypedDict):
    CategoriesAttributeFilter: NotRequired[CategoriesAttributeFilterTypeDef]


class AgentStatusSearchFilterTypeDef(TypedDict):
    AttributeFilter: NotRequired[ControlPlaneAttributeFilterTypeDef]


class DataTableSearchFilterTypeDef(TypedDict):
    AttributeFilter: NotRequired[ControlPlaneAttributeFilterTypeDef]


class EvaluationFormSearchFilterTypeDef(TypedDict):
    AttributeFilter: NotRequired[ControlPlaneAttributeFilterTypeDef]


class NotificationSearchFilterTypeDef(TypedDict):
    AttributeFilter: NotRequired[ControlPlaneAttributeFilterTypeDef]


class UserHierarchyGroupSearchFilterTypeDef(TypedDict):
    AttributeFilter: NotRequired[ControlPlaneAttributeFilterTypeDef]


class ViewSearchFilterTypeDef(TypedDict):
    AttributeFilter: NotRequired[ControlPlaneAttributeFilterTypeDef]


class WorkspaceAssociationSearchFilterTypeDef(TypedDict):
    AttributeFilter: NotRequired[ControlPlaneAttributeFilterTypeDef]


class WorkspaceSearchFilterTypeDef(TypedDict):
    AttributeFilter: NotRequired[ControlPlaneAttributeFilterTypeDef]


class SearchAnalyticsDashboardsRequestPaginateTypeDef(TypedDict):
    InstanceId: str
    SearchFilter: NotRequired[AnalyticsDashboardSearchFilterTypeDef]
    SearchCriteria: NotRequired[AnalyticsDashboardSearchCriteriaPaginatorTypeDef]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class SearchAnalyticsDashboardsRequestTypeDef(TypedDict):
    InstanceId: str
    NextToken: NotRequired[str]
    MaxResults: NotRequired[int]
    SearchFilter: NotRequired[AnalyticsDashboardSearchFilterTypeDef]
    SearchCriteria: NotRequired[AnalyticsDashboardSearchCriteriaTypeDef]


class SearchAnalyticsWidgetsRequestPaginateTypeDef(TypedDict):
    InstanceId: str
    SearchFilter: NotRequired[AnalyticsWidgetSearchFilterTypeDef]
    SearchCriteria: NotRequired[AnalyticsWidgetSearchCriteriaPaginatorTypeDef]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class SearchAnalyticsWidgetsRequestTypeDef(TypedDict):
    InstanceId: str
    NextToken: NotRequired[str]
    MaxResults: NotRequired[int]
    SearchFilter: NotRequired[AnalyticsWidgetSearchFilterTypeDef]
    SearchCriteria: NotRequired[AnalyticsWidgetSearchCriteriaTypeDef]


class SearchContactFlowModulesRequestPaginateTypeDef(TypedDict):
    InstanceId: str
    SearchFilter: NotRequired[ContactFlowModuleSearchFilterTypeDef]
    SearchCriteria: NotRequired[ContactFlowModuleSearchCriteriaPaginatorTypeDef]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class SearchContactFlowModulesRequestTypeDef(TypedDict):
    InstanceId: str
    NextToken: NotRequired[str]
    MaxResults: NotRequired[int]
    SearchFilter: NotRequired[ContactFlowModuleSearchFilterTypeDef]
    SearchCriteria: NotRequired[ContactFlowModuleSearchCriteriaTypeDef]


class SearchEmailAddressesRequestTypeDef(TypedDict):
    InstanceId: str
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]
    SearchCriteria: NotRequired[EmailAddressSearchCriteriaTypeDef]
    SearchFilter: NotRequired[EmailAddressSearchFilterTypeDef]


class SearchHoursOfOperationOverridesRequestPaginateTypeDef(TypedDict):
    InstanceId: str
    SearchFilter: NotRequired[HoursOfOperationSearchFilterTypeDef]
    SearchCriteria: NotRequired[HoursOfOperationOverrideSearchCriteriaPaginatorTypeDef]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class SearchHoursOfOperationOverridesRequestTypeDef(TypedDict):
    InstanceId: str
    NextToken: NotRequired[str]
    MaxResults: NotRequired[int]
    SearchFilter: NotRequired[HoursOfOperationSearchFilterTypeDef]
    SearchCriteria: NotRequired[HoursOfOperationOverrideSearchCriteriaTypeDef]


class SearchHoursOfOperationsRequestPaginateTypeDef(TypedDict):
    InstanceId: str
    SearchFilter: NotRequired[HoursOfOperationSearchFilterTypeDef]
    SearchCriteria: NotRequired[HoursOfOperationSearchCriteriaPaginatorTypeDef]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class SearchHoursOfOperationsRequestTypeDef(TypedDict):
    InstanceId: str
    NextToken: NotRequired[str]
    MaxResults: NotRequired[int]
    SearchFilter: NotRequired[HoursOfOperationSearchFilterTypeDef]
    SearchCriteria: NotRequired[HoursOfOperationSearchCriteriaTypeDef]


class SearchMetricsRequestPaginateTypeDef(TypedDict):
    InstanceId: str
    SearchFilter: NotRequired[MetricSearchFilterTypeDef]
    SearchCriteria: NotRequired[MetricSearchCriteriaPaginatorTypeDef]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class SearchMetricsRequestTypeDef(TypedDict):
    InstanceId: str
    NextToken: NotRequired[str]
    MaxResults: NotRequired[int]
    SearchFilter: NotRequired[MetricSearchFilterTypeDef]
    SearchCriteria: NotRequired[MetricSearchCriteriaTypeDef]


class SearchPromptsRequestPaginateTypeDef(TypedDict):
    InstanceId: str
    SearchFilter: NotRequired[PromptSearchFilterTypeDef]
    SearchCriteria: NotRequired[PromptSearchCriteriaPaginatorTypeDef]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class SearchPromptsRequestTypeDef(TypedDict):
    InstanceId: str
    NextToken: NotRequired[str]
    MaxResults: NotRequired[int]
    SearchFilter: NotRequired[PromptSearchFilterTypeDef]
    SearchCriteria: NotRequired[PromptSearchCriteriaTypeDef]


class SearchQueuesRequestPaginateTypeDef(TypedDict):
    InstanceId: str
    SearchFilter: NotRequired[QueueSearchFilterTypeDef]
    SearchCriteria: NotRequired[QueueSearchCriteriaPaginatorTypeDef]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class SearchQueuesRequestTypeDef(TypedDict):
    InstanceId: str
    NextToken: NotRequired[str]
    MaxResults: NotRequired[int]
    SearchFilter: NotRequired[QueueSearchFilterTypeDef]
    SearchCriteria: NotRequired[QueueSearchCriteriaTypeDef]


class SearchQuickConnectsRequestPaginateTypeDef(TypedDict):
    InstanceId: str
    SearchFilter: NotRequired[QuickConnectSearchFilterTypeDef]
    SearchCriteria: NotRequired[QuickConnectSearchCriteriaPaginatorTypeDef]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class SearchQuickConnectsRequestTypeDef(TypedDict):
    InstanceId: str
    NextToken: NotRequired[str]
    MaxResults: NotRequired[int]
    SearchFilter: NotRequired[QuickConnectSearchFilterTypeDef]
    SearchCriteria: NotRequired[QuickConnectSearchCriteriaTypeDef]


class SearchRoutingProfilesRequestPaginateTypeDef(TypedDict):
    InstanceId: str
    SearchFilter: NotRequired[RoutingProfileSearchFilterTypeDef]
    SearchCriteria: NotRequired[RoutingProfileSearchCriteriaPaginatorTypeDef]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class SearchRoutingProfilesRequestTypeDef(TypedDict):
    InstanceId: str
    NextToken: NotRequired[str]
    MaxResults: NotRequired[int]
    SearchFilter: NotRequired[RoutingProfileSearchFilterTypeDef]
    SearchCriteria: NotRequired[RoutingProfileSearchCriteriaTypeDef]


class SearchSecurityProfilesRequestPaginateTypeDef(TypedDict):
    InstanceId: str
    SearchCriteria: NotRequired[SecurityProfileSearchCriteriaPaginatorTypeDef]
    SearchFilter: NotRequired[SecurityProfilesSearchFilterTypeDef]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class SearchSecurityProfilesRequestTypeDef(TypedDict):
    InstanceId: str
    NextToken: NotRequired[str]
    MaxResults: NotRequired[int]
    SearchCriteria: NotRequired[SecurityProfileSearchCriteriaTypeDef]
    SearchFilter: NotRequired[SecurityProfilesSearchFilterTypeDef]


class SearchTestCasesRequestPaginateTypeDef(TypedDict):
    InstanceId: str
    SearchFilter: NotRequired[TestCaseSearchFilterTypeDef]
    SearchCriteria: NotRequired[TestCaseSearchCriteriaPaginatorTypeDef]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class SearchTestCasesRequestTypeDef(TypedDict):
    InstanceId: str
    NextToken: NotRequired[str]
    MaxResults: NotRequired[int]
    SearchFilter: NotRequired[TestCaseSearchFilterTypeDef]
    SearchCriteria: NotRequired[TestCaseSearchCriteriaTypeDef]


class RulesSearchFilterTypeDef(TypedDict):
    AttributeFilter: NotRequired[RuleAttributeFilterTypeDef]


class TaskTemplateSearchFilterTypeDef(TypedDict):
    AttributeFilter: NotRequired[ControlPlaneAttributeFilterTypeDef]
    TaskTemplateAttributeFilter: NotRequired[TaskTemplateAttributeFilterTypeDef]


class ConnectionDataTypeDef(TypedDict):
    Attendee: NotRequired[AttendeeTypeDef]
    Meeting: NotRequired[MeetingTypeDef]


SubmitAutoEvaluationActionDefinitionUnionTypeDef = Union[
    SubmitAutoEvaluationActionDefinitionTypeDef, SubmitAutoEvaluationActionDefinitionOutputTypeDef
]


class RuleActionOutputTypeDef(TypedDict):
    ActionType: ActionTypeType
    TaskAction: NotRequired[TaskActionDefinitionOutputTypeDef]
    EventBridgeAction: NotRequired[EventBridgeActionDefinitionTypeDef]
    AssignContactCategoryAction: NotRequired[dict[str, Any]]
    SendNotificationAction: NotRequired[SendNotificationActionDefinitionOutputTypeDef]
    CreateCaseAction: NotRequired[CreateCaseActionDefinitionOutputTypeDef]
    UpdateCaseAction: NotRequired[UpdateCaseActionDefinitionOutputTypeDef]
    AssignSlaAction: NotRequired[AssignSlaActionDefinitionOutputTypeDef]
    EndAssociatedTasksAction: NotRequired[dict[str, Any]]
    EndAssociatedEmailsAction: NotRequired[dict[str, Any]]
    SubmitAutoEvaluationAction: NotRequired[SubmitAutoEvaluationActionDefinitionOutputTypeDef]
    ExtractInformationAction: NotRequired[ExtractInformationActionDefinitionOutputTypeDef]
    SendInAppNotificationAction: NotRequired[SendInAppNotificationActionDefinitionOutputTypeDef]


class UserSearchCriteriaPaginatorTypeDef(TypedDict):
    OrConditions: NotRequired[Sequence[Mapping[str, Any]]]
    AndConditions: NotRequired[Sequence[Mapping[str, Any]]]
    StringCondition: NotRequired[StringConditionTypeDef]
    ListCondition: NotRequired[ListConditionTypeDef]
    HierarchyGroupCondition: NotRequired[HierarchyGroupConditionTypeDef]


class UserSearchCriteriaTypeDef(TypedDict):
    OrConditions: NotRequired[Sequence[Mapping[str, Any]]]
    AndConditions: NotRequired[Sequence[Mapping[str, Any]]]
    StringCondition: NotRequired[StringConditionTypeDef]
    ListCondition: NotRequired[ListConditionTypeDef]
    HierarchyGroupCondition: NotRequired[HierarchyGroupConditionTypeDef]


class ContactEvaluationAttributeFilterTypeDef(TypedDict):
    OrConditions: NotRequired[Sequence[ContactEvaluationAttributeAndConditionTypeDef]]
    AndCondition: NotRequired[ContactEvaluationAttributeAndConditionTypeDef]
    TagCondition: NotRequired[TagConditionTypeDef]
    ContactEvaluationAttributeCondition: NotRequired[ContactEvaluationAttributeConditionTypeDef]


class ContactFlowSearchFilterTypeDef(TypedDict):
    TagFilter: NotRequired[ControlPlaneTagFilterTypeDef]
    FlowAttributeFilter: NotRequired[ContactFlowAttributeFilterTypeDef]


class ContactLensTypeDef(TypedDict):
    ConversationalAnalytics: NotRequired[ConversationalAnalyticsTypeDef]


class SendOutboundWebNotificationRequestTypeDef(TypedDict):
    InstanceId: str
    BrowserId: str
    SessionId: str
    ExpiresAt: TimestampTypeDef
    Source: WebNotificationSourceTypeDef
    Destination: WidgetDestinationTypeDef
    Content: WebNotificationContentTypeDef
    ClientToken: NotRequired[str]


class EvaluationFormItemEnablementExpressionTypeDef(TypedDict):
    Source: EvaluationFormItemEnablementSourceTypeDef
    Values: Sequence[EvaluationFormItemEnablementSourceValueUnionTypeDef]
    Comparator: EvaluationFormItemSourceValuesComparatorType


class SearchContactsAdditionalTimeRangeTypeDef(TypedDict):
    Criteria: Sequence[SearchContactsAdditionalTimeRangeCriteriaTypeDef]
    MatchType: SearchContactsMatchTypeType


class RoutingProfileTypeDef(TypedDict):
    InstanceId: NotRequired[str]
    Name: NotRequired[str]
    RoutingProfileArn: NotRequired[str]
    RoutingProfileId: NotRequired[str]
    Description: NotRequired[str]
    MediaConcurrencies: NotRequired[list[MediaConcurrencyOutputTypeDef]]
    DefaultOutboundQueueId: NotRequired[str]
    Tags: NotRequired[dict[str, str]]
    NumberOfAssociatedQueues: NotRequired[int]
    NumberOfAssociatedManualAssignmentQueues: NotRequired[int]
    NumberOfAssociatedUsers: NotRequired[int]
    AgentAvailabilityTimer: NotRequired[AgentAvailabilityTimerType]
    LastModifiedTime: NotRequired[datetime]
    LastModifiedRegion: NotRequired[str]
    IsDefault: NotRequired[bool]
    AssociatedQueueIds: NotRequired[list[str]]
    AssociatedManualAssignmentQueueIds: NotRequired[list[str]]


MediaConcurrencyUnionTypeDef = Union[MediaConcurrencyTypeDef, MediaConcurrencyOutputTypeDef]


class GetCurrentMetricDataResponseTypeDef(TypedDict):
    MetricResults: list[CurrentMetricResultTypeDef]
    DataSnapshotTime: datetime
    ApproximateTotalCount: int
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class AssociateInstanceStorageConfigRequestTypeDef(TypedDict):
    InstanceId: str
    ResourceType: InstanceStorageResourceTypeType
    StorageConfig: InstanceStorageConfigTypeDef
    ClientToken: NotRequired[str]


class DescribeInstanceStorageConfigResponseTypeDef(TypedDict):
    StorageConfig: InstanceStorageConfigTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class ListInstanceStorageConfigsResponseTypeDef(TypedDict):
    StorageConfigs: list[InstanceStorageConfigTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class UpdateInstanceStorageConfigRequestTypeDef(TypedDict):
    InstanceId: str
    AssociationId: str
    ResourceType: InstanceStorageResourceTypeType
    StorageConfig: InstanceStorageConfigTypeDef
    ClientToken: NotRequired[str]


class SubmitContactEvaluationRequestTypeDef(TypedDict):
    InstanceId: str
    EvaluationId: str
    Answers: NotRequired[Mapping[str, EvaluationAnswerInputTypeDef]]
    Notes: NotRequired[Mapping[str, EvaluationNoteTypeDef]]
    SubmittedBy: NotRequired[EvaluatorUserUnionTypeDef]


class UpdateContactEvaluationRequestTypeDef(TypedDict):
    InstanceId: str
    EvaluationId: str
    Answers: NotRequired[Mapping[str, EvaluationAnswerInputTypeDef]]
    Notes: NotRequired[Mapping[str, EvaluationNoteTypeDef]]
    UpdatedBy: NotRequired[EvaluatorUserUnionTypeDef]


class EvaluationFormItemEnablementConditionOutputTypeDef(TypedDict):
    Operands: list[EvaluationFormItemEnablementConditionOperandOutputTypeDef]
    Operator: NotRequired[EvaluationFormItemEnablementOperatorType]


class EvaluationFormMultiSelectQuestionPropertiesOutputTypeDef(TypedDict):
    Options: list[EvaluationFormMultiSelectQuestionOptionTypeDef]
    DisplayAs: NotRequired[EvaluationFormMultiSelectQuestionDisplayModeType]
    Automation: NotRequired[EvaluationFormMultiSelectQuestionAutomationOutputTypeDef]


EvaluationFormNumericQuestionPropertiesUnionTypeDef = Union[
    EvaluationFormNumericQuestionPropertiesTypeDef,
    EvaluationFormNumericQuestionPropertiesOutputTypeDef,
]
EvaluationReviewConfigurationUnionTypeDef = Union[
    EvaluationReviewConfigurationTypeDef, EvaluationReviewConfigurationOutputTypeDef
]


class EvaluationContactLensAnswerAnalysisDetailsTypeDef(TypedDict):
    MatchedRuleCategories: NotRequired[list[EvaluationAutomationRuleCategoryTypeDef]]


class DescribeExtractionDefinitionResponseTypeDef(TypedDict):
    ExtractionDefinition: ExtractionDefinitionTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


CaseSlaConfigurationUnionTypeDef = Union[
    CaseSlaConfigurationTypeDef, CaseSlaConfigurationOutputTypeDef
]
FieldValueUnionExtraTypeDef = Union[FieldValueTypeDef, FieldValueOutputTypeDef]


class GetCurrentUserDataResponseTypeDef(TypedDict):
    UserDataList: list[UserDataTypeDef]
    ApproximateTotalCount: int
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class DescribeUserHierarchyGroupResponseTypeDef(TypedDict):
    HierarchyGroup: HierarchyGroupTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class SearchUserHierarchyGroupsResponseTypeDef(TypedDict):
    UserHierarchyGroups: list[HierarchyGroupTypeDef]
    ApproximateTotalCount: int
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class HistoricalMetricResultTypeDef(TypedDict):
    Dimensions: NotRequired[DimensionsTypeDef]
    Collections: NotRequired[list[HistoricalMetricDataTypeDef]]


class DescribeHoursOfOperationResponseTypeDef(TypedDict):
    HoursOfOperation: HoursOfOperationTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class SearchHoursOfOperationsResponseTypeDef(TypedDict):
    HoursOfOperations: list[HoursOfOperationTypeDef]
    ApproximateTotalCount: int
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class GetEffectiveHoursOfOperationsResponseTypeDef(TypedDict):
    EffectiveHoursOfOperationList: list[EffectiveHoursOfOperationsTypeDef]
    EffectiveOverrideHoursList: list[EffectiveOverrideHoursTypeDef]
    TimeZone: str
    ResponseMetadata: ResponseMetadataTypeDef


TaskTemplateConstraintsUnionTypeDef = Union[
    TaskTemplateConstraintsTypeDef, TaskTemplateConstraintsOutputTypeDef
]


class GetTaskTemplateResponseTypeDef(TypedDict):
    InstanceId: str
    Id: str
    Arn: str
    Name: str
    Description: str
    ContactFlowId: str
    SelfAssignFlowId: str
    ContactHooks: TaskTemplateContactHooksTypeDef
    Constraints: TaskTemplateConstraintsOutputTypeDef
    Defaults: TaskTemplateDefaultsOutputTypeDef
    Fields: list[TaskTemplateFieldOutputTypeDef]
    Status: TaskTemplateStatusType
    LastModifiedTime: datetime
    CreatedTime: datetime
    Tags: dict[str, str]
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateTaskTemplateResponseTypeDef(TypedDict):
    InstanceId: str
    Id: str
    Arn: str
    Name: str
    Description: str
    ContactFlowId: str
    SelfAssignFlowId: str
    ContactHooks: TaskTemplateContactHooksTypeDef
    Constraints: TaskTemplateConstraintsOutputTypeDef
    Defaults: TaskTemplateDefaultsOutputTypeDef
    Fields: list[TaskTemplateFieldOutputTypeDef]
    Status: TaskTemplateStatusType
    LastModifiedTime: datetime
    CreatedTime: datetime
    ResponseMetadata: ResponseMetadataTypeDef


TaskTemplateDefaultsUnionTypeDef = Union[
    TaskTemplateDefaultsTypeDef, TaskTemplateDefaultsOutputTypeDef
]


class SearchTaskTemplatesResponseTypeDef(TypedDict):
    TaskTemplates: list[TaskTemplateSearchSummaryTypeDef]
    ApproximateTotalCount: int
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class MetricCalculationOutputTypeDef(TypedDict):
    CalculationComponents: list[CalculationComponentOutputTypeDef]
    Calculation: str


class RelatedEventSourceOutputTypeDef(TypedDict):
    Alias: str
    Relationship: str
    ParentAlias: NotRequired[str]
    RelationshipCardinality: NotRequired[RelationshipCardinalityType]
    Conditions: NotRequired[list[RelatedEventSourceConditionOutputTypeDef]]
    RelationshipCardinalityReduction: NotRequired[RelationshipCardinalityReductionOutputTypeDef]


RelatedEventSourceAttributeConditionUnionTypeDef = Union[
    RelatedEventSourceAttributeConditionTypeDef, RelatedEventSourceAttributeConditionOutputTypeDef
]


class MetricCalculationTypeDef(TypedDict):
    CalculationComponents: Sequence[CalculationComponentTypeDef]
    Calculation: str


AnalyticsMetricExpressionComponentUnionTypeDef = Union[
    AnalyticsMetricExpressionComponentTypeDef, AnalyticsMetricExpressionComponentOutputTypeDef
]
MetricV2UnionTypeDef = Union[MetricV2TypeDef, MetricV2OutputTypeDef]


class MetricResultV2TypeDef(TypedDict):
    MetricResultType: NotRequired[MetricResultTypeType]
    Dimensions: NotRequired[dict[str, str]]
    MetricInterval: NotRequired[MetricIntervalTypeDef]
    Collections: NotRequired[list[MetricDataV2TypeDef]]


EvaluationFormMultiSelectQuestionAutomationOptionUnionTypeDef = Union[
    EvaluationFormMultiSelectQuestionAutomationOptionTypeDef,
    EvaluationFormMultiSelectQuestionAutomationOptionOutputTypeDef,
]
SendInAppNotificationActionDefinitionUnionTypeDef = Union[
    SendInAppNotificationActionDefinitionTypeDef, SendInAppNotificationActionDefinitionOutputTypeDef
]
SendNotificationActionDefinitionUnionTypeDef = Union[
    SendNotificationActionDefinitionTypeDef, SendNotificationActionDefinitionOutputTypeDef
]


class WorkspaceThemeTypeDef(TypedDict):
    Light: NotRequired[WorkspaceThemeConfigTypeDef]
    Dark: NotRequired[WorkspaceThemeConfigTypeDef]


class UpdateParticipantRoleConfigChannelInfoTypeDef(TypedDict):
    Chat: NotRequired[ChatParticipantRoleConfigTypeDef]


class OutboundStrategyConfigOutputTypeDef(TypedDict):
    AgentFirst: NotRequired[AgentFirstOutputTypeDef]


class AgentFirstTypeDef(TypedDict):
    Preview: NotRequired[PreviewUnionTypeDef]


class SearchRulesResponseTypeDef(TypedDict):
    Rules: list[RuleSearchSummaryTypeDef]
    ApproximateTotalCount: int
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class GranularAccessControlConfigurationOutputTypeDef(TypedDict):
    DataTableAccessControlConfiguration: NotRequired[
        DataTableAccessControlConfigurationOutputTypeDef
    ]


class GranularAccessControlConfigurationTypeDef(TypedDict):
    DataTableAccessControlConfiguration: NotRequired[DataTableAccessControlConfigurationTypeDef]


class DescribeQuickConnectResponseTypeDef(TypedDict):
    QuickConnect: QuickConnectTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class SearchQuickConnectsResponseTypeDef(TypedDict):
    QuickConnects: list[QuickConnectTypeDef]
    ApproximateTotalCount: int
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class RealTimeContactAnalysisSegmentExtractedInformationTypeDef(TypedDict):
    ExtractionDefinitionId: str
    ExtractionDefinitionName: str
    ExtractionDefinitionDisplayLabel: NotRequired[str]
    ExtractedValues: NotRequired[list[RealTimeContactAnalysisExtractedInformationValueTypeDef]]
    FailureCode: NotRequired[RealTimeContactAnalysisExtractedInformationFailureCodeType]


class RealTimeContactAnalysisCategoryDetailsTypeDef(TypedDict):
    PointsOfInterest: list[RealTimeContactAnalysisPointOfInterestTypeDef]
    RuleId: NotRequired[str]


class RealTimeContactAnalysisSegmentIssuesTypeDef(TypedDict):
    IssuesDetected: list[RealTimeContactAnalysisIssueDetectedTypeDef]


class DescribeHoursOfOperationOverrideResponseTypeDef(TypedDict):
    HoursOfOperationOverride: HoursOfOperationOverrideTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class ListHoursOfOperationOverridesResponseTypeDef(TypedDict):
    HoursOfOperationOverrideList: list[HoursOfOperationOverrideTypeDef]
    LastModifiedRegion: str
    LastModifiedTime: datetime
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class SearchHoursOfOperationOverridesResponseTypeDef(TypedDict):
    HoursOfOperationOverrides: list[HoursOfOperationOverrideTypeDef]
    ApproximateTotalCount: int
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class CreateHoursOfOperationOverrideRequestTypeDef(TypedDict):
    InstanceId: str
    HoursOfOperationId: str
    Name: str
    Config: Sequence[HoursOfOperationOverrideConfigTypeDef]
    EffectiveFrom: str
    EffectiveTill: str
    Description: NotRequired[str]
    RecurrenceConfig: NotRequired[RecurrenceConfigUnionTypeDef]
    OverrideType: NotRequired[OverrideTypeType]


class UpdateHoursOfOperationOverrideRequestTypeDef(TypedDict):
    InstanceId: str
    HoursOfOperationId: str
    HoursOfOperationOverrideId: str
    Name: NotRequired[str]
    Description: NotRequired[str]
    Config: NotRequired[Sequence[HoursOfOperationOverrideConfigTypeDef]]
    EffectiveFrom: NotRequired[str]
    EffectiveTill: NotRequired[str]
    RecurrenceConfig: NotRequired[RecurrenceConfigUnionTypeDef]
    OverrideType: NotRequired[OverrideTypeType]


class TestCaseTypeDef(TypedDict):
    Arn: NotRequired[str]
    Id: NotRequired[str]
    Name: NotRequired[str]
    Content: NotRequired[str]
    EntryPoint: NotRequired[TestCaseEntryPointOutputTypeDef]
    InitializationData: NotRequired[str]
    SyntheticCustomerConfiguration: NotRequired[SyntheticCustomerConfigurationOutputTypeDef]
    Description: NotRequired[str]
    Status: NotRequired[TestCaseStatusType]
    LastModifiedTime: NotRequired[datetime]
    LastModifiedRegion: NotRequired[str]
    Tags: NotRequired[dict[str, str]]
    TestCaseSha256: NotRequired[str]


SyntheticCustomerConfigurationUnionTypeDef = Union[
    SyntheticCustomerConfigurationTypeDef, SyntheticCustomerConfigurationOutputTypeDef
]


class UpdateTrafficDistributionRequestTypeDef(TypedDict):
    Id: str
    TelephonyConfig: NotRequired[TelephonyConfigUnionTypeDef]
    SignInConfig: NotRequired[SignInConfigUnionTypeDef]
    AgentConfig: NotRequired[AgentConfigUnionTypeDef]
    ChannelsConfig: NotRequired[ChannelsConfigUnionTypeDef]


class SendOutboundEmailRequestTypeDef(TypedDict):
    InstanceId: str
    FromEmailAddress: EmailAddressInfoTypeDef
    DestinationEmailAddress: EmailAddressInfoTypeDef
    EmailMessage: OutboundEmailContentTypeDef
    TrafficType: TrafficTypeType
    AdditionalRecipients: NotRequired[OutboundAdditionalRecipientsTypeDef]
    SourceCampaign: NotRequired[SourceCampaignTypeDef]
    ClientToken: NotRequired[str]


class StartOutboundEmailContactRequestTypeDef(TypedDict):
    InstanceId: str
    ContactId: str
    DestinationEmailAddress: EmailAddressInfoTypeDef
    EmailMessage: OutboundEmailContentTypeDef
    FromEmailAddress: NotRequired[EmailAddressInfoTypeDef]
    AdditionalRecipients: NotRequired[OutboundAdditionalRecipientsTypeDef]
    ClientToken: NotRequired[str]


class DescribeDataTableAttributeResponseTypeDef(TypedDict):
    Attribute: DataTableAttributeTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class ListDataTableAttributesResponseTypeDef(TypedDict):
    Attributes: list[DataTableAttributeTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class CreateDataTableAttributeRequestTypeDef(TypedDict):
    InstanceId: str
    DataTableId: str
    Name: str
    ValueType: DataTableAttributeValueTypeType
    Description: NotRequired[str]
    Primary: NotRequired[bool]
    Validation: NotRequired[ValidationUnionTypeDef]


class UpdateDataTableAttributeRequestTypeDef(TypedDict):
    InstanceId: str
    DataTableId: str
    AttributeName: str
    Name: str
    ValueType: DataTableAttributeValueTypeType
    Description: NotRequired[str]
    Primary: NotRequired[bool]
    Validation: NotRequired[ValidationUnionTypeDef]


class StepTypeDef(TypedDict):
    Expiry: NotRequired[ExpiryTypeDef]
    Expression: NotRequired[ExpressionOutputTypeDef]
    Status: NotRequired[RoutingCriteriaStepStatusType]


class StepPaginatorTypeDef(TypedDict):
    Expiry: NotRequired[ExpiryTypeDef]
    Expression: NotRequired[ExpressionPaginatorTypeDef]
    Status: NotRequired[RoutingCriteriaStepStatusType]


class AttributeConditionTypeDef(TypedDict):
    Name: NotRequired[str]
    Value: NotRequired[str]
    ProficiencyLevel: NotRequired[float]
    Range: NotRequired[RangeTypeDef]
    MatchCriteria: NotRequired[MatchCriteriaUnionTypeDef]
    ComparisonOperator: NotRequired[str]


RelationshipCardinalityReductionUnionTypeDef = Union[
    RelationshipCardinalityReductionTypeDef, RelationshipCardinalityReductionOutputTypeDef
]


class AnalyticsWidgetMetricConfigurationOutputTypeDef(TypedDict):
    Metrics: list[AnalyticsWidgetMetricOutputTypeDef]
    DataSegments: NotRequired[list[AnalyticsDataSegmentOutputTypeDef]]
    Groupings: NotRequired[list[AnalyticsWidgetGroupingTypeDef]]
    SortOrder: NotRequired[AnalyticsWidgetSortOrderTypeDef]
    Filters: NotRequired[AnalyticsFilterSearchCriteriaOutputTypeDef]
    DefaultResourceType: NotRequired[str]


class AnalyticsDashboardMetricConfigurationOutputTypeDef(TypedDict):
    DataSegments: NotRequired[list[AnalyticsDataSegmentOutputTypeDef]]
    Groupings: NotRequired[list[AnalyticsWidgetGroupingTypeDef]]
    Metrics: NotRequired[list[AnalyticsWidgetMetricOutputTypeDef]]
    SortOrder: NotRequired[AnalyticsWidgetSortOrderTypeDef]
    Filters: NotRequired[AnalyticsFilterSearchCriteriaOutputTypeDef]
    DefaultResourceType: NotRequired[str]
    Overrides: NotRequired[AnalyticsMetricConfigurationOverridesOutputTypeDef]


class AnalyticsWidgetMetricConfigurationPaginatorTypeDef(TypedDict):
    Metrics: list[AnalyticsWidgetMetricOutputTypeDef]
    DataSegments: NotRequired[list[AnalyticsDataSegmentPaginatorTypeDef]]
    Groupings: NotRequired[list[AnalyticsWidgetGroupingTypeDef]]
    SortOrder: NotRequired[AnalyticsWidgetSortOrderTypeDef]
    Filters: NotRequired[AnalyticsFilterSearchCriteriaPaginatorTypeDef]
    DefaultResourceType: NotRequired[str]


class AnalyticsDashboardMetricConfigurationPaginatorTypeDef(TypedDict):
    DataSegments: NotRequired[list[AnalyticsDataSegmentPaginatorTypeDef]]
    Groupings: NotRequired[list[AnalyticsWidgetGroupingTypeDef]]
    Metrics: NotRequired[list[AnalyticsWidgetMetricOutputTypeDef]]
    SortOrder: NotRequired[AnalyticsWidgetSortOrderTypeDef]
    Filters: NotRequired[AnalyticsFilterSearchCriteriaPaginatorTypeDef]
    DefaultResourceType: NotRequired[str]
    Overrides: NotRequired[AnalyticsMetricConfigurationOverridesPaginatorTypeDef]


AnalyticsFilterSearchCriteriaUnionTypeDef = Union[
    AnalyticsFilterSearchCriteriaTypeDef, AnalyticsFilterSearchCriteriaOutputTypeDef
]


class ListRealtimeContactAnalysisSegmentsV2RequestTypeDef(TypedDict):
    InstanceId: str
    ContactId: str
    OutputType: RealTimeContactAnalysisOutputTypeType
    SegmentTypes: Sequence[RealTimeContactAnalysisSegmentTypeType]
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]
    ListFilter: NotRequired[RealTimeContactAnalysisSegmentsFilterTypeDef]


class SearchAgentStatusesRequestPaginateTypeDef(TypedDict):
    InstanceId: str
    SearchFilter: NotRequired[AgentStatusSearchFilterTypeDef]
    SearchCriteria: NotRequired[AgentStatusSearchCriteriaPaginatorTypeDef]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class SearchAgentStatusesRequestTypeDef(TypedDict):
    InstanceId: str
    NextToken: NotRequired[str]
    MaxResults: NotRequired[int]
    SearchFilter: NotRequired[AgentStatusSearchFilterTypeDef]
    SearchCriteria: NotRequired[AgentStatusSearchCriteriaTypeDef]


class SearchDataTablesRequestPaginateTypeDef(TypedDict):
    InstanceId: str
    SearchFilter: NotRequired[DataTableSearchFilterTypeDef]
    SearchCriteria: NotRequired[DataTableSearchCriteriaPaginatorTypeDef]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class SearchDataTablesRequestTypeDef(TypedDict):
    InstanceId: str
    NextToken: NotRequired[str]
    MaxResults: NotRequired[int]
    SearchFilter: NotRequired[DataTableSearchFilterTypeDef]
    SearchCriteria: NotRequired[DataTableSearchCriteriaTypeDef]


class SearchEvaluationFormsRequestTypeDef(TypedDict):
    InstanceId: str
    NextToken: NotRequired[str]
    MaxResults: NotRequired[int]
    SearchCriteria: NotRequired[EvaluationFormSearchCriteriaTypeDef]
    SearchFilter: NotRequired[EvaluationFormSearchFilterTypeDef]


class SearchNotificationsRequestTypeDef(TypedDict):
    InstanceId: str
    NextToken: NotRequired[str]
    MaxResults: NotRequired[int]
    SearchFilter: NotRequired[NotificationSearchFilterTypeDef]
    SearchCriteria: NotRequired[NotificationSearchCriteriaTypeDef]


class SearchUserHierarchyGroupsRequestPaginateTypeDef(TypedDict):
    InstanceId: str
    SearchFilter: NotRequired[UserHierarchyGroupSearchFilterTypeDef]
    SearchCriteria: NotRequired[UserHierarchyGroupSearchCriteriaPaginatorTypeDef]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class SearchUserHierarchyGroupsRequestTypeDef(TypedDict):
    InstanceId: str
    NextToken: NotRequired[str]
    MaxResults: NotRequired[int]
    SearchFilter: NotRequired[UserHierarchyGroupSearchFilterTypeDef]
    SearchCriteria: NotRequired[UserHierarchyGroupSearchCriteriaTypeDef]


class SearchViewsRequestPaginateTypeDef(TypedDict):
    InstanceId: str
    SearchFilter: NotRequired[ViewSearchFilterTypeDef]
    SearchCriteria: NotRequired[ViewSearchCriteriaPaginatorTypeDef]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class SearchViewsRequestTypeDef(TypedDict):
    InstanceId: str
    NextToken: NotRequired[str]
    MaxResults: NotRequired[int]
    SearchFilter: NotRequired[ViewSearchFilterTypeDef]
    SearchCriteria: NotRequired[ViewSearchCriteriaTypeDef]


class SearchWorkspaceAssociationsRequestPaginateTypeDef(TypedDict):
    InstanceId: str
    SearchFilter: NotRequired[WorkspaceAssociationSearchFilterTypeDef]
    SearchCriteria: NotRequired[WorkspaceAssociationSearchCriteriaPaginatorTypeDef]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class SearchWorkspaceAssociationsRequestTypeDef(TypedDict):
    InstanceId: str
    NextToken: NotRequired[str]
    MaxResults: NotRequired[int]
    SearchFilter: NotRequired[WorkspaceAssociationSearchFilterTypeDef]
    SearchCriteria: NotRequired[WorkspaceAssociationSearchCriteriaTypeDef]


class SearchWorkspacesRequestPaginateTypeDef(TypedDict):
    InstanceId: str
    SearchFilter: NotRequired[WorkspaceSearchFilterTypeDef]
    SearchCriteria: NotRequired[WorkspaceSearchCriteriaPaginatorTypeDef]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class SearchWorkspacesRequestTypeDef(TypedDict):
    InstanceId: str
    NextToken: NotRequired[str]
    MaxResults: NotRequired[int]
    SearchFilter: NotRequired[WorkspaceSearchFilterTypeDef]
    SearchCriteria: NotRequired[WorkspaceSearchCriteriaTypeDef]


class SearchRulesRequestPaginateTypeDef(TypedDict):
    InstanceId: str
    SearchCriteria: NotRequired[RulesSearchCriteriaPaginatorTypeDef]
    SearchFilter: NotRequired[RulesSearchFilterTypeDef]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class SearchRulesRequestTypeDef(TypedDict):
    InstanceId: str
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]
    SearchCriteria: NotRequired[RulesSearchCriteriaTypeDef]
    SearchFilter: NotRequired[RulesSearchFilterTypeDef]


class SearchTaskTemplatesRequestPaginateTypeDef(TypedDict):
    InstanceId: str
    SearchFilter: NotRequired[TaskTemplateSearchFilterTypeDef]
    SearchCriteria: NotRequired[TaskTemplateSearchCriteriaPaginatorTypeDef]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class SearchTaskTemplatesRequestTypeDef(TypedDict):
    InstanceId: str
    NextToken: NotRequired[str]
    MaxResults: NotRequired[int]
    SearchFilter: NotRequired[TaskTemplateSearchFilterTypeDef]
    SearchCriteria: NotRequired[TaskTemplateSearchCriteriaTypeDef]


class StartWebRTCContactResponseTypeDef(TypedDict):
    ConnectionData: ConnectionDataTypeDef
    ContactId: str
    ParticipantId: str
    ParticipantToken: str
    ResponseMetadata: ResponseMetadataTypeDef


class RuleTypeDef(TypedDict):
    Name: str
    RuleId: str
    RuleArn: str
    TriggerEventSource: RuleTriggerEventSourceTypeDef
    Function: str
    Actions: list[RuleActionOutputTypeDef]
    PublishStatus: RulePublishStatusType
    CreatedTime: datetime
    LastUpdatedTime: datetime
    LastUpdatedBy: str
    RuleCapabilityTiers: NotRequired[list[Literal["GenerativeAI"]]]
    PreEvaluationFilters: NotRequired[PreEvaluationFiltersOutputTypeDef]
    Tags: NotRequired[dict[str, str]]


class SearchUsersRequestPaginateTypeDef(TypedDict):
    InstanceId: str
    SearchFilter: NotRequired[UserSearchFilterTypeDef]
    SearchCriteria: NotRequired[UserSearchCriteriaPaginatorTypeDef]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class SearchUsersRequestTypeDef(TypedDict):
    InstanceId: str
    NextToken: NotRequired[str]
    MaxResults: NotRequired[int]
    SearchFilter: NotRequired[UserSearchFilterTypeDef]
    SearchCriteria: NotRequired[UserSearchCriteriaTypeDef]


class EvaluationSearchFilterTypeDef(TypedDict):
    AttributeFilter: NotRequired[ControlPlaneAttributeFilterTypeDef]
    ContactEvaluationAttributeFilter: NotRequired[ContactEvaluationAttributeFilterTypeDef]


class SearchContactFlowsRequestPaginateTypeDef(TypedDict):
    InstanceId: str
    SearchFilter: NotRequired[ContactFlowSearchFilterTypeDef]
    SearchCriteria: NotRequired[ContactFlowSearchCriteriaPaginatorTypeDef]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class SearchContactFlowsRequestTypeDef(TypedDict):
    InstanceId: str
    NextToken: NotRequired[str]
    MaxResults: NotRequired[int]
    SearchFilter: NotRequired[ContactFlowSearchFilterTypeDef]
    SearchCriteria: NotRequired[ContactFlowSearchCriteriaTypeDef]


EvaluationFormItemEnablementExpressionUnionTypeDef = Union[
    EvaluationFormItemEnablementExpressionTypeDef,
    EvaluationFormItemEnablementExpressionOutputTypeDef,
]


class SearchCriteriaTypeDef(TypedDict):
    Name: NotRequired[NameCriteriaTypeDef]
    AgentIds: NotRequired[Sequence[str]]
    AgentHierarchyGroups: NotRequired[AgentHierarchyGroupsTypeDef]
    Channels: NotRequired[Sequence[ChannelType]]
    ContactAnalysis: NotRequired[ContactAnalysisTypeDef]
    InitiationMethods: NotRequired[Sequence[ContactInitiationMethodType]]
    QueueIds: NotRequired[Sequence[str]]
    RoutingCriteria: NotRequired[SearchableRoutingCriteriaTypeDef]
    AdditionalTimeRange: NotRequired[SearchContactsAdditionalTimeRangeTypeDef]
    SearchableContactAttributes: NotRequired[SearchableContactAttributesTypeDef]
    SearchableSegmentAttributes: NotRequired[SearchableSegmentAttributesTypeDef]
    ActiveRegions: NotRequired[Sequence[str]]
    ContactTags: NotRequired[ControlPlaneTagFilterTypeDef]
    AiAgents: NotRequired[AiAgentsCriteriaTypeDef]


class DescribeRoutingProfileResponseTypeDef(TypedDict):
    RoutingProfile: RoutingProfileTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class SearchRoutingProfilesResponseTypeDef(TypedDict):
    RoutingProfiles: list[RoutingProfileTypeDef]
    ApproximateTotalCount: int
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class CreateRoutingProfileRequestTypeDef(TypedDict):
    InstanceId: str
    Name: str
    Description: str
    DefaultOutboundQueueId: str
    MediaConcurrencies: Sequence[MediaConcurrencyUnionTypeDef]
    QueueConfigs: NotRequired[Sequence[RoutingProfileQueueConfigTypeDef]]
    ManualAssignmentQueueConfigs: NotRequired[
        Sequence[RoutingProfileManualAssignmentQueueConfigTypeDef]
    ]
    Tags: NotRequired[Mapping[str, str]]
    AgentAvailabilityTimer: NotRequired[AgentAvailabilityTimerType]


class UpdateRoutingProfileConcurrencyRequestTypeDef(TypedDict):
    InstanceId: str
    RoutingProfileId: str
    MediaConcurrencies: Sequence[MediaConcurrencyUnionTypeDef]


class EvaluationFormItemEnablementConfigurationOutputTypeDef(TypedDict):
    Condition: EvaluationFormItemEnablementConditionOutputTypeDef
    Action: EvaluationFormItemEnablementActionType
    DefaultAction: NotRequired[EvaluationFormItemEnablementActionType]


class SingleSelectQuestionAutomationRuleOutputTypeDef(TypedDict):
    Condition: EvaluationFormItemEnablementConditionOutputTypeDef
    OptionRefId: str


class EvaluationQuestionAnswerAnalysisDetailsTypeDef(TypedDict):
    GenAI: NotRequired[EvaluationGenAIAnswerAnalysisDetailsTypeDef]
    ContactLens: NotRequired[EvaluationContactLensAnswerAnalysisDetailsTypeDef]


class AssignSlaActionDefinitionTypeDef(TypedDict):
    SlaAssignmentType: Literal["CASES"]
    CaseSlaConfiguration: NotRequired[CaseSlaConfigurationUnionTypeDef]


class CreateCaseActionDefinitionTypeDef(TypedDict):
    Fields: Sequence[FieldValueUnionExtraTypeDef]
    TemplateId: str


class UpdateCaseActionDefinitionTypeDef(TypedDict):
    Fields: Sequence[FieldValueUnionExtraTypeDef]


class GetMetricDataResponseTypeDef(TypedDict):
    MetricResults: list[HistoricalMetricResultTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class CreateTaskTemplateRequestTypeDef(TypedDict):
    InstanceId: str
    Name: str
    Fields: Sequence[TaskTemplateFieldUnionTypeDef]
    Description: NotRequired[str]
    ContactFlowId: NotRequired[str]
    SelfAssignFlowId: NotRequired[str]
    ContactHooks: NotRequired[TaskTemplateContactHooksTypeDef]
    Constraints: NotRequired[TaskTemplateConstraintsUnionTypeDef]
    Defaults: NotRequired[TaskTemplateDefaultsUnionTypeDef]
    Status: NotRequired[TaskTemplateStatusType]
    ClientToken: NotRequired[str]
    Tags: NotRequired[Mapping[str, str]]


class UpdateTaskTemplateRequestTypeDef(TypedDict):
    TaskTemplateId: str
    InstanceId: str
    Name: NotRequired[str]
    Description: NotRequired[str]
    ContactFlowId: NotRequired[str]
    SelfAssignFlowId: NotRequired[str]
    ContactHooks: NotRequired[TaskTemplateContactHooksTypeDef]
    Constraints: NotRequired[TaskTemplateConstraintsUnionTypeDef]
    Defaults: NotRequired[TaskTemplateDefaultsUnionTypeDef]
    Status: NotRequired[TaskTemplateStatusType]
    Fields: NotRequired[Sequence[TaskTemplateFieldUnionTypeDef]]


MetricDefinitionTypeDef = TypedDict(
    "MetricDefinitionTypeDef",
    {
        "Arn": str,
        "Id": str,
        "Name": str,
        "Type": MetricTypeType,
        "Unit": MetricUnitType,
        "Groupings": list[str],
        "Filters": list[AvailableFilterTypeDef],
        "Category": str,
        "SupportsPreaggregateCalculation": bool,
        "SupportsCustomCalculation": bool,
        "Description": NotRequired[str],
        "MetricCalculation": NotRequired[MetricCalculationOutputTypeDef],
        "CreationMethod": NotRequired[MetricCreationMethodType],
        "Status": NotRequired[MetricStatusType],
        "PositiveTrendIndicator": NotRequired[TrendIndicatorType],
        "EffectiveTime": NotRequired[datetime],
        "RefreshRate": NotRequired[int],
        "SupportedStats": NotRequired[list[str]],
        "DefaultStat": NotRequired[str],
        "PrimaryEventSource": NotRequired[str],
        "RelatedEventSources": NotRequired[list[RelatedEventSourceOutputTypeDef]],
        "PrimaryEventSourceEffectiveTimestampType": NotRequired[str],
        "CreatedTime": NotRequired[datetime],
        "CreatedUser": NotRequired[CreatedByInfoTypeDef],
        "LastModifiedRegion": NotRequired[str],
        "LastModifiedTime": NotRequired[datetime],
        "LastModifiedUser": NotRequired[CreatedByInfoTypeDef],
        "Tags": NotRequired[dict[str, str]],
    },
)


class RelatedEventSourceConditionTypeDef(TypedDict):
    Attribute: str
    Condition: RelatedEventSourceAttributeConditionUnionTypeDef


MetricCalculationUnionTypeDef = Union[MetricCalculationTypeDef, MetricCalculationOutputTypeDef]


class AnalyticsMetricDefinitionTypeDef(TypedDict):
    MetricId: NotRequired[str]
    MetricExpression: NotRequired[str]
    MetricExpressionComponents: NotRequired[
        Sequence[AnalyticsMetricExpressionComponentUnionTypeDef]
    ]
    SegmentId: NotRequired[str]
    Alias: NotRequired[str]
    MetricFilters: NotRequired[Sequence[MetricFilterV2UnionTypeDef]]
    Thresholds: NotRequired[Sequence[MetricThresholdTypeDef]]


class GetMetricDataV2RequestTypeDef(TypedDict):
    ResourceArn: str
    Filters: Sequence[FilterV2TypeDef]
    Metrics: Sequence[MetricV2UnionTypeDef]
    StartTime: NotRequired[TimestampTypeDef]
    EndTime: NotRequired[TimestampTypeDef]
    SnapshotTimes: NotRequired[Sequence[TimestampTypeDef]]
    Interval: NotRequired[IntervalDetailsTypeDef]
    Groupings: NotRequired[Sequence[str]]
    NextToken: NotRequired[str]
    MaxResults: NotRequired[int]


class GetMetricDataV2ResponseTypeDef(TypedDict):
    MetricResults: list[MetricResultV2TypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class EvaluationFormMultiSelectQuestionAutomationTypeDef(TypedDict):
    Options: NotRequired[Sequence[EvaluationFormMultiSelectQuestionAutomationOptionUnionTypeDef]]
    DefaultOptionRefIds: NotRequired[Sequence[str]]
    AnswerSource: NotRequired[EvaluationFormQuestionAutomationAnswerSourceTypeDef]


class CreateWorkspaceRequestTypeDef(TypedDict):
    InstanceId: str
    Name: str
    Description: NotRequired[str]
    Theme: NotRequired[WorkspaceThemeTypeDef]
    Title: NotRequired[str]
    Tags: NotRequired[Mapping[str, str]]


class UpdateWorkspaceThemeRequestTypeDef(TypedDict):
    InstanceId: str
    WorkspaceId: str
    Theme: NotRequired[WorkspaceThemeTypeDef]


class WorkspaceTypeDef(TypedDict):
    Id: str
    Name: str
    Arn: str
    LastModifiedTime: datetime
    Visibility: NotRequired[VisibilityType]
    Description: NotRequired[str]
    Theme: NotRequired[WorkspaceThemeTypeDef]
    Title: NotRequired[str]
    LastModifiedRegion: NotRequired[str]
    Tags: NotRequired[dict[str, str]]


class UpdateParticipantRoleConfigRequestTypeDef(TypedDict):
    InstanceId: str
    ContactId: str
    ChannelConfiguration: UpdateParticipantRoleConfigChannelInfoTypeDef


OutboundStrategyOutputTypeDef = TypedDict(
    "OutboundStrategyOutputTypeDef",
    {
        "Type": Literal["AGENT_FIRST"],
        "Config": NotRequired[OutboundStrategyConfigOutputTypeDef],
    },
)
AgentFirstUnionTypeDef = Union[AgentFirstTypeDef, AgentFirstOutputTypeDef]
SecurityProfileTypeDef = TypedDict(
    "SecurityProfileTypeDef",
    {
        "Id": NotRequired[str],
        "OrganizationResourceId": NotRequired[str],
        "Arn": NotRequired[str],
        "SecurityProfileName": NotRequired[str],
        "Description": NotRequired[str],
        "Tags": NotRequired[dict[str, str]],
        "AllowedAccessControlTags": NotRequired[dict[str, str]],
        "TagRestrictedResources": NotRequired[list[str]],
        "LastModifiedTime": NotRequired[datetime],
        "LastModifiedRegion": NotRequired[str],
        "HierarchyRestrictedResources": NotRequired[list[str]],
        "AllowedAccessControlHierarchyGroupId": NotRequired[str],
        "GranularAccessControlConfiguration": NotRequired[
            GranularAccessControlConfigurationOutputTypeDef
        ],
        "Type": NotRequired[SecurityProfileTypeType],
    },
)
GranularAccessControlConfigurationUnionTypeDef = Union[
    GranularAccessControlConfigurationTypeDef, GranularAccessControlConfigurationOutputTypeDef
]


class RealTimeContactAnalysisSegmentCategoriesTypeDef(TypedDict):
    MatchedDetails: dict[str, RealTimeContactAnalysisCategoryDetailsTypeDef]


class DescribeTestCaseResponseTypeDef(TypedDict):
    TestCase: TestCaseTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class SearchTestCasesResponseTypeDef(TypedDict):
    TestCases: list[TestCaseTypeDef]
    ApproximateTotalCount: int
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class CreateTestCaseRequestTypeDef(TypedDict):
    InstanceId: str
    Name: str
    Content: str
    Description: NotRequired[str]
    EntryPoint: NotRequired[TestCaseEntryPointUnionTypeDef]
    InitializationData: NotRequired[str]
    SyntheticCustomerConfiguration: NotRequired[SyntheticCustomerConfigurationUnionTypeDef]
    Status: NotRequired[TestCaseStatusType]
    TestCaseId: NotRequired[str]
    Tags: NotRequired[Mapping[str, str]]
    LastModifiedTime: NotRequired[TimestampTypeDef]
    LastModifiedRegion: NotRequired[str]


class UpdateTestCaseRequestTypeDef(TypedDict):
    InstanceId: str
    TestCaseId: str
    Content: NotRequired[str]
    EntryPoint: NotRequired[TestCaseEntryPointUnionTypeDef]
    InitializationData: NotRequired[str]
    SyntheticCustomerConfiguration: NotRequired[SyntheticCustomerConfigurationUnionTypeDef]
    Name: NotRequired[str]
    Description: NotRequired[str]
    Status: NotRequired[TestCaseStatusType]
    LastModifiedTime: NotRequired[TimestampTypeDef]
    LastModifiedRegion: NotRequired[str]


class RoutingCriteriaTypeDef(TypedDict):
    Steps: NotRequired[list[StepTypeDef]]
    ActivationTimestamp: NotRequired[datetime]
    Index: NotRequired[int]


class RoutingCriteriaPaginatorTypeDef(TypedDict):
    Steps: NotRequired[list[StepPaginatorTypeDef]]
    ActivationTimestamp: NotRequired[datetime]
    Index: NotRequired[int]


AttributeConditionUnionTypeDef = Union[AttributeConditionTypeDef, AttributeConditionOutputTypeDef]
AnalyticsWidgetDefinitionTypeDef = TypedDict(
    "AnalyticsWidgetDefinitionTypeDef",
    {
        "Arn": str,
        "Id": str,
        "Name": str,
        "Status": AnalyticsWidgetStatusType,
        "Type": AnalyticsWidgetTypeType,
        "Presentation": str,
        "MetricConfiguration": AnalyticsWidgetMetricConfigurationOutputTypeDef,
        "Description": NotRequired[str],
        "Category": NotRequired[str],
        "CreatedTime": NotRequired[datetime],
        "CreatedUser": NotRequired[CreatedByInfoTypeDef],
        "LastModifiedRegion": NotRequired[str],
        "LastModifiedTime": NotRequired[datetime],
        "LastModifiedUser": NotRequired[CreatedByInfoTypeDef],
        "TemplateType": NotRequired[str],
        "TemplateVersion": NotRequired[int],
        "Tags": NotRequired[dict[str, str]],
    },
)


class AnalyticsDashboardWidgetOutputTypeDef(TypedDict):
    Id: NotRequired[str]
    Name: NotRequired[str]
    Description: NotRequired[str]
    Presentation: NotRequired[str]
    FilterOptions: NotRequired[list[AnalyticsFilterOptionTypeDef]]
    MetricConfiguration: NotRequired[AnalyticsDashboardMetricConfigurationOutputTypeDef]
    TemplateType: NotRequired[str]
    TemplateVersion: NotRequired[int]
    RefId: NotRequired[str]
    Overrides: NotRequired[str]


AnalyticsWidgetDefinitionPaginatorTypeDef = TypedDict(
    "AnalyticsWidgetDefinitionPaginatorTypeDef",
    {
        "Arn": str,
        "Id": str,
        "Name": str,
        "Status": AnalyticsWidgetStatusType,
        "Type": AnalyticsWidgetTypeType,
        "Presentation": str,
        "MetricConfiguration": AnalyticsWidgetMetricConfigurationPaginatorTypeDef,
        "Description": NotRequired[str],
        "Category": NotRequired[str],
        "CreatedTime": NotRequired[datetime],
        "CreatedUser": NotRequired[CreatedByInfoTypeDef],
        "LastModifiedRegion": NotRequired[str],
        "LastModifiedTime": NotRequired[datetime],
        "LastModifiedUser": NotRequired[CreatedByInfoTypeDef],
        "TemplateType": NotRequired[str],
        "TemplateVersion": NotRequired[int],
        "Tags": NotRequired[dict[str, str]],
    },
)


class AnalyticsDashboardWidgetPaginatorTypeDef(TypedDict):
    Id: NotRequired[str]
    Name: NotRequired[str]
    Description: NotRequired[str]
    Presentation: NotRequired[str]
    FilterOptions: NotRequired[list[AnalyticsFilterOptionTypeDef]]
    MetricConfiguration: NotRequired[AnalyticsDashboardMetricConfigurationPaginatorTypeDef]
    TemplateType: NotRequired[str]
    TemplateVersion: NotRequired[int]
    RefId: NotRequired[str]
    Overrides: NotRequired[str]


class AnalyticsDataSegmentTypeDef(TypedDict):
    Id: NotRequired[str]
    TimeRange: NotRequired[AnalyticsTimeRangeSegmentTypeDef]
    Filters: NotRequired[AnalyticsFilterSearchCriteriaUnionTypeDef]


class AnalyticsMetricConfigurationOverridesTypeDef(TypedDict):
    SortOrder: NotRequired[AnalyticsWidgetSortOrderTypeDef]
    Filters: NotRequired[AnalyticsFilterSearchCriteriaUnionTypeDef]


class DescribeRuleResponseTypeDef(TypedDict):
    Rule: RuleTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class SearchContactEvaluationsRequestTypeDef(TypedDict):
    InstanceId: str
    NextToken: NotRequired[str]
    MaxResults: NotRequired[int]
    SearchCriteria: NotRequired[EvaluationSearchCriteriaTypeDef]
    SearchFilter: NotRequired[EvaluationSearchFilterTypeDef]


class EvaluationFormItemEnablementConditionOperandTypeDef(TypedDict):
    Expression: NotRequired[EvaluationFormItemEnablementExpressionUnionTypeDef]
    Condition: NotRequired[Mapping[str, Any]]


class SearchContactsRequestPaginateTypeDef(TypedDict):
    InstanceId: str
    TimeRange: SearchContactsTimeRangeTypeDef
    SearchCriteria: NotRequired[SearchCriteriaTypeDef]
    Sort: NotRequired[SortTypeDef]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class SearchContactsRequestTypeDef(TypedDict):
    InstanceId: str
    TimeRange: SearchContactsTimeRangeTypeDef
    SearchCriteria: NotRequired[SearchCriteriaTypeDef]
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]
    Sort: NotRequired[SortTypeDef]


class EvaluationFormSectionOutputTypeDef(TypedDict):
    Title: str
    RefId: str
    Items: list[dict[str, Any]]
    Instructions: NotRequired[str]
    Weight: NotRequired[float]
    IsExcludedFromScoring: NotRequired[bool]
    ScoreThresholds: NotRequired[list[EvaluationFormScoreThresholdTypeDef]]
    Enablement: NotRequired[EvaluationFormItemEnablementConfigurationOutputTypeDef]


class EvaluationFormSingleSelectQuestionAutomationOptionOutputTypeDef(TypedDict):
    RuleCategory: NotRequired[SingleSelectQuestionRuleCategoryAutomationTypeDef]
    AutomationRule: NotRequired[SingleSelectQuestionAutomationRuleOutputTypeDef]


class EvaluationSuggestedAnswerTypeDef(TypedDict):
    Status: EvaluationSuggestedAnswerStatusType
    AnalysisType: EvaluationQuestionAnswerAnalysisTypeType
    Value: NotRequired[EvaluationAnswerDataOutputTypeDef]
    Input: NotRequired[EvaluationQuestionInputDetailsTypeDef]
    AnalysisDetails: NotRequired[EvaluationQuestionAnswerAnalysisDetailsTypeDef]


AssignSlaActionDefinitionUnionTypeDef = Union[
    AssignSlaActionDefinitionTypeDef, AssignSlaActionDefinitionOutputTypeDef
]
CreateCaseActionDefinitionUnionTypeDef = Union[
    CreateCaseActionDefinitionTypeDef, CreateCaseActionDefinitionOutputTypeDef
]
UpdateCaseActionDefinitionUnionTypeDef = Union[
    UpdateCaseActionDefinitionTypeDef, UpdateCaseActionDefinitionOutputTypeDef
]


class DescribeMetricResponseTypeDef(TypedDict):
    Metric: MetricDefinitionTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class SearchMetricsResponseTypeDef(TypedDict):
    Metrics: list[MetricDefinitionTypeDef]
    ApproximateTotalCount: int
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


RelatedEventSourceConditionUnionTypeDef = Union[
    RelatedEventSourceConditionTypeDef, RelatedEventSourceConditionOutputTypeDef
]
AnalyticsMetricDefinitionUnionTypeDef = Union[
    AnalyticsMetricDefinitionTypeDef, AnalyticsMetricDefinitionOutputTypeDef
]
EvaluationFormMultiSelectQuestionAutomationUnionTypeDef = Union[
    EvaluationFormMultiSelectQuestionAutomationTypeDef,
    EvaluationFormMultiSelectQuestionAutomationOutputTypeDef,
]


class DescribeWorkspaceResponseTypeDef(TypedDict):
    Workspace: WorkspaceTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class OutboundStrategyConfigTypeDef(TypedDict):
    AgentFirst: NotRequired[AgentFirstUnionTypeDef]


class DescribeSecurityProfileResponseTypeDef(TypedDict):
    SecurityProfile: SecurityProfileTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class CreateSecurityProfileRequestTypeDef(TypedDict):
    SecurityProfileName: str
    InstanceId: str
    Description: NotRequired[str]
    Permissions: NotRequired[Sequence[str]]
    Tags: NotRequired[Mapping[str, str]]
    AllowedAccessControlTags: NotRequired[Mapping[str, str]]
    TagRestrictedResources: NotRequired[Sequence[str]]
    Applications: NotRequired[Sequence[ApplicationUnionTypeDef]]
    HierarchyRestrictedResources: NotRequired[Sequence[str]]
    AllowedAccessControlHierarchyGroupId: NotRequired[str]
    AllowedFlowModules: NotRequired[Sequence[FlowModuleTypeDef]]
    AllowedAIAgents: NotRequired[Sequence[AIAgentTypeDef]]
    GranularAccessControlConfiguration: NotRequired[GranularAccessControlConfigurationUnionTypeDef]


class UpdateSecurityProfileRequestTypeDef(TypedDict):
    SecurityProfileId: str
    InstanceId: str
    Description: NotRequired[str]
    Permissions: NotRequired[Sequence[str]]
    AllowedAccessControlTags: NotRequired[Mapping[str, str]]
    TagRestrictedResources: NotRequired[Sequence[str]]
    Applications: NotRequired[Sequence[ApplicationUnionTypeDef]]
    HierarchyRestrictedResources: NotRequired[Sequence[str]]
    AllowedAccessControlHierarchyGroupId: NotRequired[str]
    AllowedFlowModules: NotRequired[Sequence[FlowModuleTypeDef]]
    AllowedAIAgents: NotRequired[Sequence[AIAgentTypeDef]]
    GranularAccessControlConfiguration: NotRequired[GranularAccessControlConfigurationUnionTypeDef]


class RealtimeContactAnalysisSegmentTypeDef(TypedDict):
    Transcript: NotRequired[RealTimeContactAnalysisSegmentTranscriptTypeDef]
    Categories: NotRequired[RealTimeContactAnalysisSegmentCategoriesTypeDef]
    Issues: NotRequired[RealTimeContactAnalysisSegmentIssuesTypeDef]
    Event: NotRequired[RealTimeContactAnalysisSegmentEventTypeDef]
    Attachments: NotRequired[RealTimeContactAnalysisSegmentAttachmentsTypeDef]
    PostContactSummary: NotRequired[RealTimeContactAnalysisSegmentPostContactSummaryTypeDef]
    ExtractedInformation: NotRequired[RealTimeContactAnalysisSegmentExtractedInformationTypeDef]


class ContactSearchSummaryTypeDef(TypedDict):
    Arn: NotRequired[str]
    Id: NotRequired[str]
    InitialContactId: NotRequired[str]
    PreviousContactId: NotRequired[str]
    InitiationMethod: NotRequired[ContactInitiationMethodType]
    Channel: NotRequired[ChannelType]
    QueueInfo: NotRequired[ContactSearchSummaryQueueInfoTypeDef]
    AgentInfo: NotRequired[ContactSearchSummaryAgentInfoTypeDef]
    InitiationTimestamp: NotRequired[datetime]
    DisconnectTimestamp: NotRequired[datetime]
    ScheduledTimestamp: NotRequired[datetime]
    SegmentAttributes: NotRequired[dict[str, ContactSearchSummarySegmentAttributeValueTypeDef]]
    Name: NotRequired[str]
    RoutingCriteria: NotRequired[RoutingCriteriaTypeDef]
    Tags: NotRequired[dict[str, str]]
    GlobalResiliencyMetadata: NotRequired[GlobalResiliencyMetadataTypeDef]
    AiAgentInfo: NotRequired[list[ContactSearchSummaryAiAgentInfoTypeDef]]


class ContactTypeDef(TypedDict):
    Arn: NotRequired[str]
    Id: NotRequired[str]
    InitialContactId: NotRequired[str]
    PreviousContactId: NotRequired[str]
    ContactAssociationId: NotRequired[str]
    InitiationMethod: NotRequired[ContactInitiationMethodType]
    Name: NotRequired[str]
    Description: NotRequired[str]
    Channel: NotRequired[ChannelType]
    QueueInfo: NotRequired[QueueInfoTypeDef]
    AgentInfo: NotRequired[AgentInfoTypeDef]
    InitiationTimestamp: NotRequired[datetime]
    DisconnectTimestamp: NotRequired[datetime]
    LastUpdateTimestamp: NotRequired[datetime]
    LastPausedTimestamp: NotRequired[datetime]
    LastResumedTimestamp: NotRequired[datetime]
    RingStartTimestamp: NotRequired[datetime]
    TotalPauseCount: NotRequired[int]
    TotalPauseDurationInSeconds: NotRequired[int]
    ScheduledTimestamp: NotRequired[datetime]
    RelatedContactId: NotRequired[str]
    WisdomInfo: NotRequired[WisdomInfoTypeDef]
    CustomerId: NotRequired[str]
    CustomerEndpoint: NotRequired[EndpointInfoTypeDef]
    SystemEndpoint: NotRequired[EndpointInfoTypeDef]
    QueueTimeAdjustmentSeconds: NotRequired[int]
    QueuePriority: NotRequired[int]
    Tags: NotRequired[dict[str, str]]
    ConnectedToSystemTimestamp: NotRequired[datetime]
    RoutingCriteria: NotRequired[RoutingCriteriaTypeDef]
    Customer: NotRequired[CustomerTypeDef]
    Campaign: NotRequired[CampaignTypeDef]
    AnsweringMachineDetectionStatus: NotRequired[AnsweringMachineDetectionStatusType]
    CustomerVoiceActivity: NotRequired[CustomerVoiceActivityTypeDef]
    QualityMetrics: NotRequired[QualityMetricsTypeDef]
    ChatMetrics: NotRequired[ChatMetricsTypeDef]
    DisconnectDetails: NotRequired[DisconnectDetailsTypeDef]
    AdditionalEmailRecipients: NotRequired[AdditionalEmailRecipientsTypeDef]
    SegmentAttributes: NotRequired[dict[str, SegmentAttributeValueOutputTypeDef]]
    Recordings: NotRequired[list[RecordingInfoTypeDef]]
    DisconnectReason: NotRequired[str]
    ContactEvaluations: NotRequired[dict[str, ContactEvaluationTypeDef]]
    TaskTemplateInfo: NotRequired[TaskTemplateInfoV2TypeDef]
    Cases: NotRequired[list[CaseEntryTypeDef]]
    ContactDetails: NotRequired[ContactDetailsTypeDef]
    OutboundStrategy: NotRequired[OutboundStrategyOutputTypeDef]
    Attributes: NotRequired[dict[str, str]]
    NextContacts: NotRequired[list[NextContactEntryTypeDef]]
    GlobalResiliencyMetadata: NotRequired[GlobalResiliencyMetadataTypeDef]
    ContactLens: NotRequired[ContactLensTypeDef]
    VoicemailInfo: NotRequired[VoicemailInfoTypeDef]
    AgentContactHandlingConfig: NotRequired[AgentContactHandlingConfigTypeDef]


class ContactSearchSummaryPaginatorTypeDef(TypedDict):
    Arn: NotRequired[str]
    Id: NotRequired[str]
    InitialContactId: NotRequired[str]
    PreviousContactId: NotRequired[str]
    InitiationMethod: NotRequired[ContactInitiationMethodType]
    Channel: NotRequired[ChannelType]
    QueueInfo: NotRequired[ContactSearchSummaryQueueInfoTypeDef]
    AgentInfo: NotRequired[ContactSearchSummaryAgentInfoTypeDef]
    InitiationTimestamp: NotRequired[datetime]
    DisconnectTimestamp: NotRequired[datetime]
    ScheduledTimestamp: NotRequired[datetime]
    SegmentAttributes: NotRequired[
        dict[str, ContactSearchSummarySegmentAttributeValuePaginatorTypeDef]
    ]
    Name: NotRequired[str]
    RoutingCriteria: NotRequired[RoutingCriteriaPaginatorTypeDef]
    Tags: NotRequired[dict[str, str]]
    GlobalResiliencyMetadata: NotRequired[GlobalResiliencyMetadataTypeDef]
    AiAgentInfo: NotRequired[list[ContactSearchSummaryAiAgentInfoTypeDef]]


class ExpressionTypeDef(TypedDict):
    AttributeCondition: NotRequired[AttributeConditionUnionTypeDef]
    AndExpression: NotRequired[Sequence[Mapping[str, Any]]]
    OrExpression: NotRequired[Sequence[Mapping[str, Any]]]
    NotAttributeCondition: NotRequired[AttributeConditionUnionTypeDef]


class DescribeAnalyticsWidgetResponseTypeDef(TypedDict):
    Widget: AnalyticsWidgetDefinitionTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class SearchAnalyticsWidgetsResponseTypeDef(TypedDict):
    Widgets: list[AnalyticsWidgetDefinitionTypeDef]
    ApproximateTotalCount: int
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


AnalyticsDashboardDefinitionTypeDef = TypedDict(
    "AnalyticsDashboardDefinitionTypeDef",
    {
        "Arn": str,
        "Id": str,
        "Name": str,
        "Status": AnalyticsDashboardStatusType,
        "Type": AnalyticsDashboardTypeType,
        "DataSegments": list[AnalyticsDataSegmentOutputTypeDef],
        "Widgets": list[AnalyticsDashboardWidgetOutputTypeDef],
        "Description": NotRequired[str],
        "OwnerId": NotRequired[str],
        "TemplateType": NotRequired[str],
        "TemplateVersion": NotRequired[int],
        "FilterOptions": NotRequired[list[AnalyticsFilterOptionTypeDef]],
        "Filters": NotRequired[AnalyticsFilterSearchCriteriaOutputTypeDef],
        "CreatedTime": NotRequired[datetime],
        "CreatedUser": NotRequired[CreatedByInfoTypeDef],
        "LastModifiedRegion": NotRequired[str],
        "LastModifiedTime": NotRequired[datetime],
        "LastModifiedUser": NotRequired[CreatedByInfoTypeDef],
        "Tags": NotRequired[dict[str, str]],
    },
)


class SearchAnalyticsWidgetsResponsePaginatorTypeDef(TypedDict):
    Widgets: list[AnalyticsWidgetDefinitionPaginatorTypeDef]
    ApproximateTotalCount: int
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


AnalyticsDashboardDefinitionPaginatorTypeDef = TypedDict(
    "AnalyticsDashboardDefinitionPaginatorTypeDef",
    {
        "Arn": str,
        "Id": str,
        "Name": str,
        "Status": AnalyticsDashboardStatusType,
        "Type": AnalyticsDashboardTypeType,
        "DataSegments": list[AnalyticsDataSegmentPaginatorTypeDef],
        "Widgets": list[AnalyticsDashboardWidgetPaginatorTypeDef],
        "Description": NotRequired[str],
        "OwnerId": NotRequired[str],
        "TemplateType": NotRequired[str],
        "TemplateVersion": NotRequired[int],
        "FilterOptions": NotRequired[list[AnalyticsFilterOptionTypeDef]],
        "Filters": NotRequired[AnalyticsFilterSearchCriteriaPaginatorTypeDef],
        "CreatedTime": NotRequired[datetime],
        "CreatedUser": NotRequired[CreatedByInfoTypeDef],
        "LastModifiedRegion": NotRequired[str],
        "LastModifiedTime": NotRequired[datetime],
        "LastModifiedUser": NotRequired[CreatedByInfoTypeDef],
        "Tags": NotRequired[dict[str, str]],
    },
)
AnalyticsDataSegmentUnionTypeDef = Union[
    AnalyticsDataSegmentTypeDef, AnalyticsDataSegmentOutputTypeDef
]
AnalyticsMetricConfigurationOverridesUnionTypeDef = Union[
    AnalyticsMetricConfigurationOverridesTypeDef, AnalyticsMetricConfigurationOverridesOutputTypeDef
]
EvaluationFormItemEnablementConditionOperandUnionTypeDef = Union[
    EvaluationFormItemEnablementConditionOperandTypeDef,
    EvaluationFormItemEnablementConditionOperandOutputTypeDef,
]


class EvaluationFormSingleSelectQuestionAutomationOutputTypeDef(TypedDict):
    Options: NotRequired[list[EvaluationFormSingleSelectQuestionAutomationOptionOutputTypeDef]]
    DefaultOptionRefId: NotRequired[str]
    AnswerSource: NotRequired[EvaluationFormQuestionAutomationAnswerSourceTypeDef]


class EvaluationAnswerOutputTypeDef(TypedDict):
    Value: NotRequired[EvaluationAnswerDataOutputTypeDef]
    SystemSuggestedValue: NotRequired[EvaluationAnswerDataOutputTypeDef]
    SuggestedAnswers: NotRequired[list[EvaluationSuggestedAnswerTypeDef]]


class RuleActionTypeDef(TypedDict):
    ActionType: ActionTypeType
    TaskAction: NotRequired[TaskActionDefinitionUnionTypeDef]
    EventBridgeAction: NotRequired[EventBridgeActionDefinitionTypeDef]
    AssignContactCategoryAction: NotRequired[Mapping[str, Any]]
    SendNotificationAction: NotRequired[SendNotificationActionDefinitionUnionTypeDef]
    CreateCaseAction: NotRequired[CreateCaseActionDefinitionUnionTypeDef]
    UpdateCaseAction: NotRequired[UpdateCaseActionDefinitionUnionTypeDef]
    AssignSlaAction: NotRequired[AssignSlaActionDefinitionUnionTypeDef]
    EndAssociatedTasksAction: NotRequired[Mapping[str, Any]]
    EndAssociatedEmailsAction: NotRequired[Mapping[str, Any]]
    SubmitAutoEvaluationAction: NotRequired[SubmitAutoEvaluationActionDefinitionUnionTypeDef]
    ExtractInformationAction: NotRequired[ExtractInformationActionDefinitionUnionTypeDef]
    SendInAppNotificationAction: NotRequired[SendInAppNotificationActionDefinitionUnionTypeDef]


class RelatedEventSourceTypeDef(TypedDict):
    Alias: str
    Relationship: str
    ParentAlias: NotRequired[str]
    RelationshipCardinality: NotRequired[RelationshipCardinalityType]
    Conditions: NotRequired[Sequence[RelatedEventSourceConditionUnionTypeDef]]
    RelationshipCardinalityReduction: NotRequired[RelationshipCardinalityReductionUnionTypeDef]


class AnalyticsWidgetMetricTypeDef(TypedDict):
    MetricDefinition: AnalyticsMetricDefinitionUnionTypeDef
    DisplayProperties: NotRequired[str]
    Overrides: NotRequired[AnalyticsWidgetMetricOverridesTypeDef]
    Visibility: NotRequired[str]


class EvaluationFormMultiSelectQuestionPropertiesTypeDef(TypedDict):
    Options: Sequence[EvaluationFormMultiSelectQuestionOptionTypeDef]
    DisplayAs: NotRequired[EvaluationFormMultiSelectQuestionDisplayModeType]
    Automation: NotRequired[EvaluationFormMultiSelectQuestionAutomationUnionTypeDef]


OutboundStrategyConfigUnionTypeDef = Union[
    OutboundStrategyConfigTypeDef, OutboundStrategyConfigOutputTypeDef
]


class ListRealtimeContactAnalysisSegmentsV2ResponseTypeDef(TypedDict):
    Channel: RealTimeContactAnalysisSupportedChannelType
    Status: RealTimeContactAnalysisStatusType
    Segments: list[RealtimeContactAnalysisSegmentTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class SearchContactsResponseTypeDef(TypedDict):
    Contacts: list[ContactSearchSummaryTypeDef]
    TotalCount: int
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class DescribeContactResponseTypeDef(TypedDict):
    Contact: ContactTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class SearchContactsResponsePaginatorTypeDef(TypedDict):
    Contacts: list[ContactSearchSummaryPaginatorTypeDef]
    TotalCount: int
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


ExpressionUnionTypeDef = Union[ExpressionTypeDef, ExpressionOutputTypeDef]


class DescribeAnalyticsDashboardResponseTypeDef(TypedDict):
    Dashboard: AnalyticsDashboardDefinitionTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class SearchAnalyticsDashboardsResponseTypeDef(TypedDict):
    Dashboards: list[AnalyticsDashboardDefinitionTypeDef]
    ApproximateTotalCount: int
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class SearchAnalyticsDashboardsResponsePaginatorTypeDef(TypedDict):
    Dashboards: list[AnalyticsDashboardDefinitionPaginatorTypeDef]
    ApproximateTotalCount: int
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class EvaluationFormItemEnablementConditionTypeDef(TypedDict):
    Operands: Sequence[EvaluationFormItemEnablementConditionOperandUnionTypeDef]
    Operator: NotRequired[EvaluationFormItemEnablementOperatorType]


class EvaluationFormSingleSelectQuestionPropertiesOutputTypeDef(TypedDict):
    Options: list[EvaluationFormSingleSelectQuestionOptionTypeDef]
    DisplayAs: NotRequired[EvaluationFormSingleSelectQuestionDisplayModeType]
    Automation: NotRequired[EvaluationFormSingleSelectQuestionAutomationOutputTypeDef]


class EvaluationTypeDef(TypedDict):
    EvaluationId: str
    EvaluationArn: str
    Metadata: EvaluationMetadataTypeDef
    Answers: dict[str, EvaluationAnswerOutputTypeDef]
    Notes: dict[str, EvaluationNoteTypeDef]
    Status: EvaluationStatusType
    CreatedTime: datetime
    LastModifiedTime: datetime
    Scores: NotRequired[dict[str, EvaluationScoreTypeDef]]
    EvaluationType: NotRequired[EvaluationTypeType]
    Tags: NotRequired[dict[str, str]]
    ItemEnablementStatus: NotRequired[dict[str, EvaluationEnablementStatusType]]
    SourceResolutionStatus: NotRequired[EvaluationItemResolutionStatusType]
    SourceValues: NotRequired[list[EvaluationResolvedSourceTypeDef]]


RuleActionUnionTypeDef = Union[RuleActionTypeDef, RuleActionOutputTypeDef]
RelatedEventSourceUnionTypeDef = Union[RelatedEventSourceTypeDef, RelatedEventSourceOutputTypeDef]


class AnalyticsWidgetMetricConfigurationTypeDef(TypedDict):
    Metrics: Sequence[AnalyticsWidgetMetricTypeDef]
    DataSegments: NotRequired[Sequence[AnalyticsDataSegmentTypeDef]]
    Groupings: NotRequired[Sequence[AnalyticsWidgetGroupingTypeDef]]
    SortOrder: NotRequired[AnalyticsWidgetSortOrderTypeDef]
    Filters: NotRequired[AnalyticsFilterSearchCriteriaTypeDef]
    DefaultResourceType: NotRequired[str]


AnalyticsWidgetMetricUnionTypeDef = Union[
    AnalyticsWidgetMetricTypeDef, AnalyticsWidgetMetricOutputTypeDef
]
EvaluationFormMultiSelectQuestionPropertiesUnionTypeDef = Union[
    EvaluationFormMultiSelectQuestionPropertiesTypeDef,
    EvaluationFormMultiSelectQuestionPropertiesOutputTypeDef,
]
OutboundStrategyTypeDef = TypedDict(
    "OutboundStrategyTypeDef",
    {
        "Type": Literal["AGENT_FIRST"],
        "Config": NotRequired[OutboundStrategyConfigUnionTypeDef],
    },
)


class RoutingCriteriaInputStepTypeDef(TypedDict):
    Expiry: NotRequired[RoutingCriteriaInputStepExpiryTypeDef]
    Expression: NotRequired[ExpressionUnionTypeDef]


EvaluationFormItemEnablementConditionUnionTypeDef = Union[
    EvaluationFormItemEnablementConditionTypeDef, EvaluationFormItemEnablementConditionOutputTypeDef
]
EvaluationFormQuestionTypePropertiesOutputTypeDef = TypedDict(
    "EvaluationFormQuestionTypePropertiesOutputTypeDef",
    {
        "Numeric": NotRequired[EvaluationFormNumericQuestionPropertiesOutputTypeDef],
        "SingleSelect": NotRequired[EvaluationFormSingleSelectQuestionPropertiesOutputTypeDef],
        "Text": NotRequired[EvaluationFormTextQuestionPropertiesTypeDef],
        "MultiSelect": NotRequired[EvaluationFormMultiSelectQuestionPropertiesOutputTypeDef],
    },
)


class CreateRuleRequestTypeDef(TypedDict):
    InstanceId: str
    Name: str
    TriggerEventSource: RuleTriggerEventSourceTypeDef
    Function: str
    Actions: Sequence[RuleActionUnionTypeDef]
    PublishStatus: RulePublishStatusType
    PreEvaluationFilters: NotRequired[PreEvaluationFiltersUnionTypeDef]
    ClientToken: NotRequired[str]
    Tags: NotRequired[Mapping[str, str]]


class UpdateRuleRequestTypeDef(TypedDict):
    RuleId: str
    InstanceId: str
    Name: str
    Function: str
    Actions: Sequence[RuleActionUnionTypeDef]
    PublishStatus: RulePublishStatusType
    PreEvaluationFilters: NotRequired[PreEvaluationFiltersUnionTypeDef]


class CreateMetricRequestTypeDef(TypedDict):
    InstanceId: str
    Name: str
    MetricCalculation: MetricCalculationUnionTypeDef
    Unit: MetricUnitType
    Status: NotRequired[MetricStatusType]
    RelatedEventSources: NotRequired[Sequence[RelatedEventSourceUnionTypeDef]]
    PrimaryEventSource: NotRequired[str]
    ClientToken: NotRequired[str]
    Description: NotRequired[str]
    PositiveTrendIndicator: NotRequired[TrendIndicatorType]
    Tags: NotRequired[Mapping[str, str]]


class UpdateMetricContentRequestTypeDef(TypedDict):
    InstanceId: str
    MetricId: str
    MetricCalculation: NotRequired[MetricCalculationUnionTypeDef]
    Unit: NotRequired[MetricUnitType]
    PositiveTrendIndicator: NotRequired[TrendIndicatorType]
    RelatedEventSources: NotRequired[Sequence[RelatedEventSourceUnionTypeDef]]
    PrimaryEventSource: NotRequired[str]


AnalyticsWidgetMetricConfigurationUnionTypeDef = Union[
    AnalyticsWidgetMetricConfigurationTypeDef, AnalyticsWidgetMetricConfigurationOutputTypeDef
]


class AnalyticsDashboardMetricConfigurationTypeDef(TypedDict):
    DataSegments: NotRequired[Sequence[AnalyticsDataSegmentUnionTypeDef]]
    Groupings: NotRequired[Sequence[AnalyticsWidgetGroupingTypeDef]]
    Metrics: NotRequired[Sequence[AnalyticsWidgetMetricUnionTypeDef]]
    SortOrder: NotRequired[AnalyticsWidgetSortOrderTypeDef]
    Filters: NotRequired[AnalyticsFilterSearchCriteriaUnionTypeDef]
    DefaultResourceType: NotRequired[str]
    Overrides: NotRequired[AnalyticsMetricConfigurationOverridesUnionTypeDef]


OutboundStrategyUnionTypeDef = Union[OutboundStrategyTypeDef, OutboundStrategyOutputTypeDef]


class RoutingCriteriaInputTypeDef(TypedDict):
    Steps: NotRequired[Sequence[RoutingCriteriaInputStepTypeDef]]


class EvaluationFormItemEnablementConfigurationTypeDef(TypedDict):
    Condition: EvaluationFormItemEnablementConditionUnionTypeDef
    Action: EvaluationFormItemEnablementActionType
    DefaultAction: NotRequired[EvaluationFormItemEnablementActionType]


class SingleSelectQuestionAutomationRuleTypeDef(TypedDict):
    Condition: EvaluationFormItemEnablementConditionUnionTypeDef
    OptionRefId: str


class EvaluationFormQuestionOutputTypeDef(TypedDict):
    Title: str
    RefId: str
    QuestionType: EvaluationFormQuestionTypeType
    Instructions: NotRequired[str]
    NotApplicableEnabled: NotRequired[bool]
    QuestionTypeProperties: NotRequired[EvaluationFormQuestionTypePropertiesOutputTypeDef]
    Enablement: NotRequired[EvaluationFormItemEnablementConfigurationOutputTypeDef]
    Weight: NotRequired[float]
    ScoringConfiguration: NotRequired[EvaluationFormQuestionScoringConfigurationOutputTypeDef]
    MetricConfiguration: NotRequired[EvaluationFormMetricConfigurationTypeDef]


class CreateAnalyticsWidgetRequestTypeDef(TypedDict):
    InstanceId: str
    Name: str
    Status: AnalyticsWidgetStatusType
    Presentation: str
    MetricConfiguration: AnalyticsWidgetMetricConfigurationUnionTypeDef
    Description: NotRequired[str]
    Tags: NotRequired[Mapping[str, str]]
    TemplateType: NotRequired[str]
    TemplateVersion: NotRequired[int]
    ClientToken: NotRequired[str]


class UpdateAnalyticsWidgetContentRequestTypeDef(TypedDict):
    InstanceId: str
    WidgetId: str
    Presentation: NotRequired[str]
    MetricConfiguration: NotRequired[AnalyticsWidgetMetricConfigurationUnionTypeDef]
    TemplateType: NotRequired[str]
    TemplateVersion: NotRequired[int]


AnalyticsDashboardMetricConfigurationUnionTypeDef = Union[
    AnalyticsDashboardMetricConfigurationTypeDef, AnalyticsDashboardMetricConfigurationOutputTypeDef
]


class ContactDataRequestTypeDef(TypedDict):
    SystemEndpoint: NotRequired[EndpointTypeDef]
    CustomerEndpoint: NotRequired[EndpointTypeDef]
    RequestIdentifier: NotRequired[str]
    QueueId: NotRequired[str]
    Attributes: NotRequired[Mapping[str, str]]
    Campaign: NotRequired[CampaignTypeDef]
    OutboundStrategy: NotRequired[OutboundStrategyUnionTypeDef]


class StartOutboundVoiceContactRequestTypeDef(TypedDict):
    DestinationPhoneNumber: str
    ContactFlowId: str
    InstanceId: str
    Name: NotRequired[str]
    Description: NotRequired[str]
    References: NotRequired[Mapping[str, ReferenceTypeDef]]
    RelatedContactId: NotRequired[str]
    ClientToken: NotRequired[str]
    SourcePhoneNumber: NotRequired[str]
    QueueId: NotRequired[str]
    Attributes: NotRequired[Mapping[str, str]]
    AnswerMachineDetectionConfig: NotRequired[AnswerMachineDetectionConfigTypeDef]
    CampaignId: NotRequired[str]
    TrafficType: NotRequired[TrafficTypeType]
    OutboundStrategy: NotRequired[OutboundStrategyUnionTypeDef]
    RingTimeoutInSeconds: NotRequired[int]


class UpdateContactRoutingDataRequestTypeDef(TypedDict):
    InstanceId: str
    ContactId: str
    QueueTimeAdjustmentSeconds: NotRequired[int]
    QueuePriority: NotRequired[int]
    RoutingCriteria: NotRequired[RoutingCriteriaInputTypeDef]


EvaluationFormItemEnablementConfigurationUnionTypeDef = Union[
    EvaluationFormItemEnablementConfigurationTypeDef,
    EvaluationFormItemEnablementConfigurationOutputTypeDef,
]
SingleSelectQuestionAutomationRuleUnionTypeDef = Union[
    SingleSelectQuestionAutomationRuleTypeDef, SingleSelectQuestionAutomationRuleOutputTypeDef
]


class EvaluationFormItemOutputTypeDef(TypedDict):
    Section: NotRequired[EvaluationFormSectionOutputTypeDef]
    Question: NotRequired[EvaluationFormQuestionOutputTypeDef]


class AnalyticsDashboardWidgetTypeDef(TypedDict):
    Id: NotRequired[str]
    Name: NotRequired[str]
    Description: NotRequired[str]
    Presentation: NotRequired[str]
    FilterOptions: NotRequired[Sequence[AnalyticsFilterOptionTypeDef]]
    MetricConfiguration: NotRequired[AnalyticsDashboardMetricConfigurationUnionTypeDef]
    TemplateType: NotRequired[str]
    TemplateVersion: NotRequired[int]
    RefId: NotRequired[str]
    Overrides: NotRequired[str]


class BatchPutContactRequestTypeDef(TypedDict):
    InstanceId: str
    ContactDataRequestList: Sequence[ContactDataRequestTypeDef]
    ClientToken: NotRequired[str]


class EvaluationFormSectionTypeDef(TypedDict):
    Title: str
    RefId: str
    Items: Sequence[Mapping[str, Any]]
    Instructions: NotRequired[str]
    Weight: NotRequired[float]
    IsExcludedFromScoring: NotRequired[bool]
    ScoreThresholds: NotRequired[Sequence[EvaluationFormScoreThresholdTypeDef]]
    Enablement: NotRequired[EvaluationFormItemEnablementConfigurationUnionTypeDef]


class EvaluationFormSingleSelectQuestionAutomationOptionTypeDef(TypedDict):
    RuleCategory: NotRequired[SingleSelectQuestionRuleCategoryAutomationTypeDef]
    AutomationRule: NotRequired[SingleSelectQuestionAutomationRuleUnionTypeDef]


class EvaluationFormContentTypeDef(TypedDict):
    EvaluationFormVersion: int
    EvaluationFormId: str
    EvaluationFormArn: str
    Title: str
    Items: list[EvaluationFormItemOutputTypeDef]
    Description: NotRequired[str]
    ScoringStrategy: NotRequired[EvaluationFormScoringStrategyOutputTypeDef]
    AutoEvaluationConfiguration: NotRequired[EvaluationFormAutoEvaluationConfigurationTypeDef]
    TargetConfiguration: NotRequired[EvaluationFormTargetConfigurationTypeDef]
    LanguageConfiguration: NotRequired[EvaluationFormLanguageConfigurationTypeDef]
    ReviewConfiguration: NotRequired[EvaluationReviewConfigurationOutputTypeDef]
    AIVersion: NotRequired[str]


class EvaluationFormTypeDef(TypedDict):
    EvaluationFormId: str
    EvaluationFormVersion: int
    Locked: bool
    EvaluationFormArn: str
    Title: str
    Status: EvaluationFormVersionStatusType
    Items: list[EvaluationFormItemOutputTypeDef]
    CreatedTime: datetime
    CreatedBy: str
    LastModifiedTime: datetime
    LastModifiedBy: str
    Description: NotRequired[str]
    ScoringStrategy: NotRequired[EvaluationFormScoringStrategyOutputTypeDef]
    AutoEvaluationConfiguration: NotRequired[EvaluationFormAutoEvaluationConfigurationTypeDef]
    ReviewConfiguration: NotRequired[EvaluationReviewConfigurationOutputTypeDef]
    Tags: NotRequired[dict[str, str]]
    TargetConfiguration: NotRequired[EvaluationFormTargetConfigurationTypeDef]
    LanguageConfiguration: NotRequired[EvaluationFormLanguageConfigurationTypeDef]
    LatestValidationStatus: NotRequired[EvaluationFormValidationStatusType]
    LastValidationTime: NotRequired[datetime]
    AIVersion: NotRequired[str]


AnalyticsDashboardWidgetUnionTypeDef = Union[
    AnalyticsDashboardWidgetTypeDef, AnalyticsDashboardWidgetOutputTypeDef
]
EvaluationFormSectionUnionTypeDef = Union[
    EvaluationFormSectionTypeDef, EvaluationFormSectionOutputTypeDef
]
EvaluationFormSingleSelectQuestionAutomationOptionUnionTypeDef = Union[
    EvaluationFormSingleSelectQuestionAutomationOptionTypeDef,
    EvaluationFormSingleSelectQuestionAutomationOptionOutputTypeDef,
]


class DescribeContactEvaluationResponseTypeDef(TypedDict):
    Evaluation: EvaluationTypeDef
    EvaluationForm: EvaluationFormContentTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class DescribeEvaluationFormResponseTypeDef(TypedDict):
    EvaluationForm: EvaluationFormTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class CreateAnalyticsDashboardRequestTypeDef(TypedDict):
    InstanceId: str
    Name: str
    Status: AnalyticsDashboardStatusType
    Description: NotRequired[str]
    OwnerId: NotRequired[str]
    DataSegments: NotRequired[Sequence[AnalyticsDataSegmentUnionTypeDef]]
    Filters: NotRequired[AnalyticsFilterSearchCriteriaUnionTypeDef]
    FilterOptions: NotRequired[Sequence[AnalyticsFilterOptionTypeDef]]
    TemplateType: NotRequired[str]
    TemplateVersion: NotRequired[int]
    Tags: NotRequired[Mapping[str, str]]
    Widgets: NotRequired[Sequence[AnalyticsDashboardWidgetUnionTypeDef]]
    ClientToken: NotRequired[str]


class UpdateAnalyticsDashboardContentRequestTypeDef(TypedDict):
    InstanceId: str
    DashboardId: str
    DataSegments: NotRequired[Sequence[AnalyticsDataSegmentUnionTypeDef]]
    Filters: NotRequired[AnalyticsFilterSearchCriteriaUnionTypeDef]
    FilterOptions: NotRequired[Sequence[AnalyticsFilterOptionTypeDef]]
    TemplateType: NotRequired[str]
    TemplateVersion: NotRequired[int]
    Widgets: NotRequired[Sequence[AnalyticsDashboardWidgetUnionTypeDef]]


class EvaluationFormSingleSelectQuestionAutomationTypeDef(TypedDict):
    Options: NotRequired[Sequence[EvaluationFormSingleSelectQuestionAutomationOptionUnionTypeDef]]
    DefaultOptionRefId: NotRequired[str]
    AnswerSource: NotRequired[EvaluationFormQuestionAutomationAnswerSourceTypeDef]


EvaluationFormSingleSelectQuestionAutomationUnionTypeDef = Union[
    EvaluationFormSingleSelectQuestionAutomationTypeDef,
    EvaluationFormSingleSelectQuestionAutomationOutputTypeDef,
]


class EvaluationFormSingleSelectQuestionPropertiesTypeDef(TypedDict):
    Options: Sequence[EvaluationFormSingleSelectQuestionOptionTypeDef]
    DisplayAs: NotRequired[EvaluationFormSingleSelectQuestionDisplayModeType]
    Automation: NotRequired[EvaluationFormSingleSelectQuestionAutomationUnionTypeDef]


EvaluationFormSingleSelectQuestionPropertiesUnionTypeDef = Union[
    EvaluationFormSingleSelectQuestionPropertiesTypeDef,
    EvaluationFormSingleSelectQuestionPropertiesOutputTypeDef,
]
EvaluationFormQuestionTypePropertiesTypeDef = TypedDict(
    "EvaluationFormQuestionTypePropertiesTypeDef",
    {
        "Numeric": NotRequired[EvaluationFormNumericQuestionPropertiesUnionTypeDef],
        "SingleSelect": NotRequired[EvaluationFormSingleSelectQuestionPropertiesUnionTypeDef],
        "Text": NotRequired[EvaluationFormTextQuestionPropertiesTypeDef],
        "MultiSelect": NotRequired[EvaluationFormMultiSelectQuestionPropertiesUnionTypeDef],
    },
)
EvaluationFormQuestionTypePropertiesUnionTypeDef = Union[
    EvaluationFormQuestionTypePropertiesTypeDef, EvaluationFormQuestionTypePropertiesOutputTypeDef
]


class EvaluationFormQuestionTypeDef(TypedDict):
    Title: str
    RefId: str
    QuestionType: EvaluationFormQuestionTypeType
    Instructions: NotRequired[str]
    NotApplicableEnabled: NotRequired[bool]
    QuestionTypeProperties: NotRequired[EvaluationFormQuestionTypePropertiesUnionTypeDef]
    Enablement: NotRequired[EvaluationFormItemEnablementConfigurationUnionTypeDef]
    Weight: NotRequired[float]
    ScoringConfiguration: NotRequired[EvaluationFormQuestionScoringConfigurationUnionTypeDef]
    MetricConfiguration: NotRequired[EvaluationFormMetricConfigurationTypeDef]


EvaluationFormQuestionUnionTypeDef = Union[
    EvaluationFormQuestionTypeDef, EvaluationFormQuestionOutputTypeDef
]


class EvaluationFormItemTypeDef(TypedDict):
    Section: NotRequired[EvaluationFormSectionUnionTypeDef]
    Question: NotRequired[EvaluationFormQuestionUnionTypeDef]


EvaluationFormItemUnionTypeDef = Union[EvaluationFormItemTypeDef, EvaluationFormItemOutputTypeDef]


class CreateEvaluationFormRequestTypeDef(TypedDict):
    InstanceId: str
    Title: str
    Items: Sequence[EvaluationFormItemUnionTypeDef]
    Description: NotRequired[str]
    ScoringStrategy: NotRequired[EvaluationFormScoringStrategyUnionTypeDef]
    AutoEvaluationConfiguration: NotRequired[EvaluationFormAutoEvaluationConfigurationTypeDef]
    ClientToken: NotRequired[str]
    AsDraft: NotRequired[bool]
    Tags: NotRequired[Mapping[str, str]]
    ReviewConfiguration: NotRequired[EvaluationReviewConfigurationUnionTypeDef]
    TargetConfiguration: NotRequired[EvaluationFormTargetConfigurationTypeDef]
    LanguageConfiguration: NotRequired[EvaluationFormLanguageConfigurationTypeDef]
    AIVersion: NotRequired[str]


class UpdateEvaluationFormRequestTypeDef(TypedDict):
    InstanceId: str
    EvaluationFormId: str
    EvaluationFormVersion: int
    Title: str
    Items: Sequence[EvaluationFormItemUnionTypeDef]
    CreateNewVersion: NotRequired[bool]
    Description: NotRequired[str]
    ScoringStrategy: NotRequired[EvaluationFormScoringStrategyUnionTypeDef]
    AutoEvaluationConfiguration: NotRequired[EvaluationFormAutoEvaluationConfigurationTypeDef]
    ReviewConfiguration: NotRequired[EvaluationReviewConfigurationUnionTypeDef]
    AsDraft: NotRequired[bool]
    ClientToken: NotRequired[str]
    TargetConfiguration: NotRequired[EvaluationFormTargetConfigurationTypeDef]
    LanguageConfiguration: NotRequired[EvaluationFormLanguageConfigurationTypeDef]
    AIVersion: NotRequired[str]
