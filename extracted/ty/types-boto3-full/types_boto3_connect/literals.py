"""
Type annotations for connect service literal definitions.

[Documentation](https://youtype.github.io/types_boto3_docs/types_boto3_connect/literals/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from types_boto3_connect.literals import AIAgentTypeType

    data: AIAgentTypeType = "THIRD_PARTY"
    ```
"""

import sys

if sys.version_info >= (3, 12):
    from typing import Literal
else:
    from typing_extensions import Literal


__all__ = (
    "AIAgentTypeType",
    "AccessTypeType",
    "ActionTypeType",
    "AfterContactWorkHandlingType",
    "AfterContactWorkModeType",
    "AgentAvailabilityTimerType",
    "AgentStatusStateType",
    "AgentStatusTypeType",
    "AiUseCaseType",
    "AllowedUserActionType",
    "AnalyticsBooleanConditionComparisonType",
    "AnalyticsDashboardStatusType",
    "AnalyticsDashboardTypeType",
    "AnalyticsMetricConditionComparisonType",
    "AnalyticsModeType",
    "AnalyticsNumberConditionComparisonType",
    "AnalyticsStringConditionComparisonType",
    "AnalyticsWidgetSortDirectionType",
    "AnalyticsWidgetStatusType",
    "AnalyticsWidgetTypeType",
    "AnalyticsWidgetUnitType",
    "AnsweringMachineDetectionStatusType",
    "ApplicationTypeType",
    "ArtifactStatusType",
    "AttachmentScopeType",
    "AuthCodeEntityTypeType",
    "AutoEvaluationParticipantSelectionModeType",
    "AutoEvaluationParticipantTypeType",
    "AutoEvaluationStatusType",
    "AvailableFilterTypeType",
    "BehaviorType",
    "BehaviorTypeType",
    "BooleanComparisonTypeType",
    "ChannelType",
    "ChannelWorkloadBehaviorTypeType",
    "ChatEventTypeType",
    "ComparisonType",
    "ConfigurableNotificationPriorityType",
    "ConnectServiceName",
    "ConnectionTypeType",
    "ContactEvaluationAttributeComparisonTypeType",
    "ContactEvaluationAttributeKeyType",
    "ContactFieldType",
    "ContactFlowModuleStateType",
    "ContactFlowModuleStatusType",
    "ContactFlowStateType",
    "ContactFlowStatusType",
    "ContactFlowTypeType",
    "ContactInitiationMethodType",
    "ContactInteractionTypeType",
    "ContactMediaProcessingFailureModeType",
    "ContactMetricNameType",
    "ContactParticipantRoleType",
    "ContactRecordingTypeType",
    "ContactStateType",
    "ContentDispositionType",
    "CurrentMetricNameType",
    "DataTableAttributeValueTypeType",
    "DataTableLockLevelType",
    "DataTableStatusType",
    "DateComparisonTypeType",
    "DateTimeComparisonTypeType",
    "DecimalComparisonTypeType",
    "DeviceTypeType",
    "DirectoryTypeType",
    "DisconnectOnCustomerExitParticipantTypeType",
    "EmailHeaderTypeType",
    "EncryptionTypeType",
    "EndpointTypeType",
    "EntityTypeType",
    "EvaluationEnablementStatusType",
    "EvaluationFormAIVersionStatusType",
    "EvaluationFormAiMetricsFieldType",
    "EvaluationFormAutomatedParticipantRoleType",
    "EvaluationFormContactFieldType",
    "EvaluationFormEvaluationMetadataFieldType",
    "EvaluationFormItemEnablementActionType",
    "EvaluationFormItemEnablementOperatorType",
    "EvaluationFormItemEnablementSourceTypeType",
    "EvaluationFormItemEnablementSourceValueTypeType",
    "EvaluationFormItemSourceValuesComparatorType",
    "EvaluationFormLanguageCodeType",
    "EvaluationFormMetricTypeType",
    "EvaluationFormMultiSelectQuestionDisplayModeType",
    "EvaluationFormQuestionAutomationAnswerSourceTypeType",
    "EvaluationFormQuestionTypeType",
    "EvaluationFormScoringModeType",
    "EvaluationFormScoringStatusType",
    "EvaluationFormSingleSelectQuestionDisplayModeType",
    "EvaluationFormValidationFindingSeverityType",
    "EvaluationFormValidationStatusType",
    "EvaluationFormVersionStatusType",
    "EvaluationItemResolutionStatusType",
    "EvaluationQuestionAnswerAnalysisTypeType",
    "EvaluationReviewNotificationRecipientTypeType",
    "EvaluationStatusType",
    "EvaluationSuggestedAnswerStatusType",
    "EvaluationTranscriptTypeType",
    "EvaluationTypeType",
    "EventPositionType",
    "EventSourceNameType",
    "ExecutionRecordStatusType",
    "FailureReasonCodeType",
    "FileStatusTypeType",
    "FileUseCaseTypeType",
    "FilterV2StringConditionComparisonOperatorType",
    "FlowAssociationResourceTypeType",
    "FlowModuleTypeType",
    "GetMetricDataPaginatorName",
    "GroupingType",
    "HierarchyGroupMatchTypeType",
    "HistoricalMetricNameType",
    "HoursOfOperationDaysType",
    "InboundMessageSourceTypeType",
    "InitiateAsType",
    "InstanceAttributeTypeType",
    "InstanceReplicationStatusType",
    "InstanceStatusType",
    "InstanceStorageResourceTypeType",
    "IntegrationTypeType",
    "IntervalPeriodType",
    "IvrRecordingTrackType",
    "LexVersionType",
    "ListAgentStatusesPaginatorName",
    "ListAnalyticsDashboardsPaginatorName",
    "ListAnalyticsWidgetsPaginatorName",
    "ListApprovedOriginsPaginatorName",
    "ListAttachedFilesConfigurationsPaginatorName",
    "ListAuthenticationProfilesPaginatorName",
    "ListBotsPaginatorName",
    "ListChildHoursOfOperationsPaginatorName",
    "ListContactEvaluationsPaginatorName",
    "ListContactFlowAliasesPaginatorName",
    "ListContactFlowModuleAliasesPaginatorName",
    "ListContactFlowModuleVersionsPaginatorName",
    "ListContactFlowModulesPaginatorName",
    "ListContactFlowVersionsPaginatorName",
    "ListContactFlowsPaginatorName",
    "ListContactReferencesPaginatorName",
    "ListDataTableAttributesPaginatorName",
    "ListDataTablePrimaryValuesPaginatorName",
    "ListDataTableValuesPaginatorName",
    "ListDataTablesPaginatorName",
    "ListDefaultVocabulariesPaginatorName",
    "ListEntitySecurityProfilesPaginatorName",
    "ListEvaluationFormAIVersionsPaginatorName",
    "ListEvaluationFormVersionsPaginatorName",
    "ListEvaluationFormsPaginatorName",
    "ListExtractionDefinitionsPaginatorName",
    "ListFlowAssociationResourceTypeType",
    "ListFlowAssociationsPaginatorName",
    "ListHoursOfOperationOverridesPaginatorName",
    "ListHoursOfOperationsPaginatorName",
    "ListInstanceAttributesPaginatorName",
    "ListInstanceStorageConfigsPaginatorName",
    "ListInstancesPaginatorName",
    "ListIntegrationAssociationsPaginatorName",
    "ListLambdaFunctionsPaginatorName",
    "ListLexBotsPaginatorName",
    "ListMetricsPaginatorName",
    "ListPhoneNumbersPaginatorName",
    "ListPhoneNumbersV2PaginatorName",
    "ListPredefinedAttributesPaginatorName",
    "ListPromptsPaginatorName",
    "ListQueueQuickConnectsPaginatorName",
    "ListQueuesPaginatorName",
    "ListQuickConnectsPaginatorName",
    "ListReplicationFindingsPaginatorName",
    "ListRoutingProfileManualAssignmentQueuesPaginatorName",
    "ListRoutingProfileQueuesPaginatorName",
    "ListRoutingProfilesPaginatorName",
    "ListRulesPaginatorName",
    "ListSecurityKeysPaginatorName",
    "ListSecurityProfileAIAgentsPaginatorName",
    "ListSecurityProfileApplicationsPaginatorName",
    "ListSecurityProfileFlowModulesPaginatorName",
    "ListSecurityProfilePermissionsPaginatorName",
    "ListSecurityProfilesPaginatorName",
    "ListTaskTemplatesPaginatorName",
    "ListTestCasesPaginatorName",
    "ListTrafficDistributionGroupUsersPaginatorName",
    "ListTrafficDistributionGroupsPaginatorName",
    "ListUseCasesPaginatorName",
    "ListUserHierarchyGroupsPaginatorName",
    "ListUserProficienciesPaginatorName",
    "ListUsersPaginatorName",
    "ListViewVersionsPaginatorName",
    "ListViewsPaginatorName",
    "ListWorkspacePagesPaginatorName",
    "ListWorkspacesPaginatorName",
    "LocaleCodeType",
    "MaskModeType",
    "MediaStreamTypeType",
    "MediaTypeType",
    "MeetingFeatureStatusType",
    "MetricCreationMethodType",
    "MetricFilterBooleanConditionComparisonType",
    "MetricFilterNumberConditionComparisonType",
    "MetricFilterStringConditionComparisonType",
    "MetricResultTypeType",
    "MetricStatusType",
    "MetricThresholdComparisonType",
    "MetricTypeType",
    "MetricUnitType",
    "MonitorCapabilityType",
    "MultiSelectQuestionRuleCategoryAutomationConditionType",
    "NextContactTypeType",
    "NotFoundBehaviorTypeType",
    "NotificationContentTypeType",
    "NotificationDeliveryTypeType",
    "NotificationPriorityType",
    "NotificationSourceType",
    "NotificationStatusType",
    "NotificationTypeType",
    "NumberComparisonTypeType",
    "NumericQuestionPropertyAutomationLabelType",
    "OperationalStatusType",
    "OutboundMessageSourceTypeType",
    "OutboundStrategyTypeType",
    "OverrideDaysType",
    "OverrideTypeType",
    "PaginatorName",
    "ParticipantRoleType",
    "ParticipantStateType",
    "ParticipantTimerActionType",
    "ParticipantTimerTypeType",
    "ParticipantTypeType",
    "PerformanceCategoryNameType",
    "PersonaCommunicationStyleType",
    "PersonaCooperativenessType",
    "PersonaEmotionalStateType",
    "PersonaVoiceEngineType",
    "PhoneNumberCountryCodeType",
    "PhoneNumberTypeType",
    "PhoneNumberWorkflowStatusType",
    "PhoneTypeType",
    "PolicyType",
    "PreEvaluationFilterOperatorType",
    "PreEvaluationFilterResourceTypeType",
    "PreEvaluationFilterTypeType",
    "QuestionRuleCategoryAutomationConditionType",
    "QueueStatusType",
    "QueueTypeType",
    "QuickConnectTypeType",
    "RealTimeContactAnalysisExtractedInformationFailureCodeType",
    "RealTimeContactAnalysisOutputTypeType",
    "RealTimeContactAnalysisPostContactSummaryFailureCodeType",
    "RealTimeContactAnalysisPostContactSummaryStatusType",
    "RealTimeContactAnalysisSegmentTypeType",
    "RealTimeContactAnalysisSentimentLabelType",
    "RealTimeContactAnalysisStatusType",
    "RealTimeContactAnalysisSupportedChannelType",
    "RecordTypeType",
    "RecordingStatusType",
    "RecurrenceFrequencyType",
    "ReferenceStatusType",
    "ReferenceTypeType",
    "RegionName",
    "RehydrationTypeType",
    "RelationshipCardinalityType",
    "ResourceServiceName",
    "ResponseModeType",
    "RoutingCriteriaStepStatusType",
    "RuleCapabilityTierType",
    "RulePublishStatusType",
    "ScreenShareCapabilityType",
    "SearchAgentStatusesPaginatorName",
    "SearchAnalyticsDashboardsPaginatorName",
    "SearchAnalyticsWidgetsPaginatorName",
    "SearchAvailablePhoneNumbersPaginatorName",
    "SearchContactFlowModulesPaginatorName",
    "SearchContactFlowsPaginatorName",
    "SearchContactsMatchTypeType",
    "SearchContactsPaginatorName",
    "SearchContactsTimeRangeConditionTypeType",
    "SearchContactsTimeRangeTypeType",
    "SearchDataTablesPaginatorName",
    "SearchHoursOfOperationOverridesPaginatorName",
    "SearchHoursOfOperationsPaginatorName",
    "SearchMetricsPaginatorName",
    "SearchPredefinedAttributesPaginatorName",
    "SearchPromptsPaginatorName",
    "SearchQueuesPaginatorName",
    "SearchQuickConnectsPaginatorName",
    "SearchResourceTagsPaginatorName",
    "SearchRoutingProfilesPaginatorName",
    "SearchRulesPaginatorName",
    "SearchSecurityProfilesPaginatorName",
    "SearchTaskTemplatesPaginatorName",
    "SearchTestCasesPaginatorName",
    "SearchUserHierarchyGroupsPaginatorName",
    "SearchUsersPaginatorName",
    "SearchViewsPaginatorName",
    "SearchVocabulariesPaginatorName",
    "SearchWorkspaceAssociationsPaginatorName",
    "SearchWorkspacesPaginatorName",
    "SearchableQueueTypeType",
    "SecurityProfileTypeType",
    "ServiceName",
    "SessionEntityTypeType",
    "SingleSelectQuestionRuleCategoryAutomationConditionType",
    "SlaAssignmentTypeType",
    "SlaTypeType",
    "SortOrderType",
    "SortableFieldNameType",
    "SourceTypeType",
    "StatisticType",
    "StatusType",
    "StorageTypeType",
    "StringComparisonTypeType",
    "SummaryModeType",
    "TargetListTypeType",
    "TaskTemplateFieldTypeType",
    "TaskTemplateStatusType",
    "TestCaseEntryPointTypeType",
    "TestCaseExecutionStatusType",
    "TestCaseStatusType",
    "TimerEligibleParticipantRolesType",
    "TrafficDistributionGroupStatusType",
    "TrafficTypeType",
    "TrendIndicatorType",
    "UnitType",
    "UpdateOutboundEmailMessageSourceTypeType",
    "UseCaseTypeType",
    "VideoCapabilityType",
    "ViewStatusType",
    "ViewTypeType",
    "VisibilityType",
    "VocabularyLanguageCodeType",
    "VocabularyStateType",
    "VoiceEnhancementModeType",
    "VoiceRecordingTrackType",
    "WorkspaceFontFamilyType",
)


AIAgentTypeType = Literal["THIRD_PARTY"]
AccessTypeType = Literal["ALLOW"]
ActionTypeType = Literal[
    "ASSIGN_CONTACT_CATEGORY",
    "ASSIGN_SLA",
    "CREATE_CASE",
    "CREATE_TASK",
    "END_ASSOCIATED_EMAILS",
    "END_ASSOCIATED_TASKS",
    "EXTRACT_INFORMATION",
    "GENERATE_EVENTBRIDGE_EVENT",
    "SEND_IN_APP_NOTIFICATION",
    "SEND_NOTIFICATION",
    "SUBMIT_AUTO_EVALUATION",
    "UPDATE_CASE",
]
AfterContactWorkHandlingType = Literal["DISABLED", "ENABLED"]
AfterContactWorkModeType = Literal["OFF", "ON", "ON_DEMAND"]
AgentAvailabilityTimerType = Literal["TIME_SINCE_LAST_ACTIVITY", "TIME_SINCE_LAST_INBOUND"]
AgentStatusStateType = Literal["DISABLED", "ENABLED"]
AgentStatusTypeType = Literal["CUSTOM", "OFFLINE", "ROUTABLE"]
AiUseCaseType = Literal["AgentAssistance", "SelfService"]
AllowedUserActionType = Literal["CALL", "DISCARD"]
AnalyticsBooleanConditionComparisonType = Literal["IS_FALSE", "IS_TRUE"]
AnalyticsDashboardStatusType = Literal["PUBLISHED", "SAVED"]
AnalyticsDashboardTypeType = Literal["AWS_MANAGED", "CUSTOMER_MANAGED"]
AnalyticsMetricConditionComparisonType = Literal[
    "EQUAL", "GREATER", "GREATER_OR_EQUAL", "LESSER", "LESSER_OR_EQUAL", "NOT_APPLICABLE"
]
AnalyticsModeType = Literal["AutomatedInteraction", "ContactLens", "PostContact", "RealTime"]
AnalyticsNumberConditionComparisonType = Literal[
    "BETWEEN", "EQUAL", "GREATER", "GREATER_OR_EQUAL", "LESSER", "LESSER_OR_EQUAL"
]
AnalyticsStringConditionComparisonType = Literal["MATCHES_ANY", "NOT_EXISTS"]
AnalyticsWidgetSortDirectionType = Literal["ASC", "DESC"]
AnalyticsWidgetStatusType = Literal["PUBLISHED", "SAVED"]
AnalyticsWidgetTypeType = Literal["AWS_MANAGED", "CUSTOMER_MANAGED"]
AnalyticsWidgetUnitType = Literal["DAYS", "HOURS", "MINUTES", "SECONDS"]
AnsweringMachineDetectionStatusType = Literal[
    "AMD_ERROR",
    "AMD_NOT_APPLICABLE",
    "AMD_UNANSWERED",
    "AMD_UNRESOLVED",
    "ANSWERED",
    "ERROR",
    "FAX_MACHINE_DETECTED",
    "HUMAN_ANSWERED",
    "SIT_TONE_BUSY",
    "SIT_TONE_DETECTED",
    "SIT_TONE_INVALID_NUMBER",
    "UNDETECTED",
    "VOICEMAIL_BEEP",
    "VOICEMAIL_NO_BEEP",
]
ApplicationTypeType = Literal["MCP", "THIRD_PARTY_APPLICATION"]
ArtifactStatusType = Literal["APPROVED", "IN_PROGRESS", "REJECTED"]
AttachmentScopeType = Literal["CASE", "CHAT", "EMAIL", "TASK"]
AuthCodeEntityTypeType = Literal["CUSTOMER_PROFILE"]
AutoEvaluationParticipantSelectionModeType = Literal["ALL", "SPECIFIC"]
AutoEvaluationParticipantTypeType = Literal["AI_AGENT", "LEX_BOT"]
AutoEvaluationStatusType = Literal["FAILED", "IN_PROGRESS", "SUCCEEDED"]
AvailableFilterTypeType = Literal["METRIC_LEVEL", "RESOURCE_LEVEL"]
BehaviorType = Literal["Disable", "Enable"]
BehaviorTypeType = Literal["ROUTE_ANY_CHANNEL", "ROUTE_CURRENT_CHANNEL_ONLY"]
BooleanComparisonTypeType = Literal["IS_FALSE", "IS_TRUE"]
ChannelType = Literal["CHAT", "EMAIL", "TASK", "VOICE"]
ChannelWorkloadBehaviorTypeType = Literal[
    "ROUTE_ANY_CHANNEL_ANY_WORKLOAD_TYPE",
    "ROUTE_CURRENT_CHANNEL_ANY_WORKLOADTYPE_ONLY",
    "ROUTE_CURRENT_CHANNEL_CURRENT_WORKLOADTYPE_ONLY",
]
ChatEventTypeType = Literal["DISCONNECT", "EVENT", "MESSAGE"]
ComparisonType = Literal["LT"]
ConfigurableNotificationPriorityType = Literal["HIGH", "LOW"]
ConnectionTypeType = Literal[
    "AUTHENTICATION_SESSION", "CONNECTION_CREDENTIALS", "WEBRTC_CONNECTION", "WEBSOCKET"
]
ContactEvaluationAttributeComparisonTypeType = Literal["EXACT"]
ContactEvaluationAttributeKeyType = Literal["ContactAgentId"]
ContactFieldType = Literal["ADDITIONAL_EMAIL_RECIPIENTS", "CUSTOMER_ENDPOINT", "EMAIL_SUBJECT"]
ContactFlowModuleStateType = Literal["ACTIVE", "ARCHIVED"]
ContactFlowModuleStatusType = Literal["PUBLISHED", "SAVED"]
ContactFlowStateType = Literal["ACTIVE", "ARCHIVED"]
ContactFlowStatusType = Literal["PUBLISHED", "SAVED"]
ContactFlowTypeType = Literal[
    "AGENT_HOLD",
    "AGENT_TRANSFER",
    "AGENT_WHISPER",
    "CAMPAIGN",
    "CONTACT_FLOW",
    "CUSTOMER_HOLD",
    "CUSTOMER_QUEUE",
    "CUSTOMER_WHISPER",
    "OUTBOUND_WHISPER",
    "QUEUE_TRANSFER",
]
ContactInitiationMethodType = Literal[
    "AGENT_REPLY",
    "API",
    "CALLBACK",
    "DISCONNECT",
    "EXTERNAL_OUTBOUND",
    "FLOW",
    "INBOUND",
    "MONITOR",
    "OUTBOUND",
    "QUEUE_TRANSFER",
    "TRANSFER",
    "WEBRTC_API",
]
ContactInteractionTypeType = Literal["AGENT", "AUTOMATED", "CUSTOMER"]
ContactMediaProcessingFailureModeType = Literal[
    "DELIVER_UNPROCESSED_MESSAGE", "DO_NOT_DELIVER_UNPROCESSED_MESSAGE"
]
ContactMetricNameType = Literal["ESTIMATED_WAIT_TIME", "POSITION_IN_QUEUE"]
ContactParticipantRoleType = Literal[
    "AGENT", "AI_AGENT", "CUSTOMER", "CUSTOM_BOT", "LEX_BOT", "SYSTEM"
]
ContactRecordingTypeType = Literal["AGENT", "IVR", "SCREEN"]
ContactStateType = Literal[
    "CONNECTED",
    "CONNECTED_ONHOLD",
    "CONNECTING",
    "ENDED",
    "ERROR",
    "INCOMING",
    "MISSED",
    "PENDING",
    "REJECTED",
]
ContentDispositionType = Literal["ATTACHMENT", "INLINE"]
CurrentMetricNameType = Literal[
    "AGENTS_AFTER_CONTACT_WORK",
    "AGENTS_AVAILABLE",
    "AGENTS_ERROR",
    "AGENTS_NON_PRODUCTIVE",
    "AGENTS_ONLINE",
    "AGENTS_ON_CALL",
    "AGENTS_ON_CONTACT",
    "AGENTS_STAFFED",
    "CONTACTS_IN_QUEUE",
    "CONTACTS_SCHEDULED",
    "ESTIMATED_WAIT_TIME",
    "OLDEST_CONTACT_AGE",
    "SLOTS_ACTIVE",
    "SLOTS_AVAILABLE",
]
DataTableAttributeValueTypeType = Literal["BOOLEAN", "NUMBER", "NUMBER_LIST", "TEXT", "TEXT_LIST"]
DataTableLockLevelType = Literal["ATTRIBUTE", "DATA_TABLE", "NONE", "PRIMARY_VALUE", "VALUE"]
DataTableStatusType = Literal["PUBLISHED"]
DateComparisonTypeType = Literal[
    "EQUAL_TO", "GREATER_THAN", "GREATER_THAN_OR_EQUAL_TO", "LESS_THAN", "LESS_THAN_OR_EQUAL_TO"
]
DateTimeComparisonTypeType = Literal[
    "EQUAL_TO",
    "GREATER_THAN",
    "GREATER_THAN_OR_EQUAL_TO",
    "LESS_THAN",
    "LESS_THAN_OR_EQUAL_TO",
    "RANGE",
]
DecimalComparisonTypeType = Literal[
    "EQUAL", "GREATER", "GREATER_OR_EQUAL", "LESSER", "LESSER_OR_EQUAL", "NOT_EQUAL", "RANGE"
]
DeviceTypeType = Literal["APNS", "APNS_SANDBOX", "GCM"]
DirectoryTypeType = Literal["CONNECT_MANAGED", "EXISTING_DIRECTORY", "SAML"]
DisconnectOnCustomerExitParticipantTypeType = Literal["AGENT"]
EmailHeaderTypeType = Literal[
    "IN_REPLY_TO", "MESSAGE_ID", "REFERENCES", "X_SES_SPAM_VERDICT", "X_SES_VIRUS_VERDICT"
]
EncryptionTypeType = Literal["KMS"]
EndpointTypeType = Literal[
    "CONNECT_PHONENUMBER_ARN", "CONTACT_FLOW", "EMAIL_ADDRESS", "TELEPHONE_NUMBER", "VOIP"
]
EntityTypeType = Literal["AI_AGENT", "USER"]
EvaluationEnablementStatusType = Literal["DISABLED", "ENABLED"]
EvaluationFormAIVersionStatusType = Literal["ACTIVE", "DEPRECATED", "LATEST", "PREVIEW"]
EvaluationFormAiMetricsFieldType = Literal[
    "AI_AGENT_GOAL_SUCCESS",
    "AI_AGENT_INVOCATION_SUCCESS",
    "AI_AGENT_MAX_PROMPT_LATENCY",
    "AI_SESSION_COMPLETENESS_SCORE",
    "AI_SESSION_FAITHFULNESS_SCORE",
    "AI_SESSION_GOAL_SUCCESS_RATE",
    "AI_SESSION_IS_HANDED_OFF",
    "AI_SESSION_SELF_SERVICE_DURATION",
    "AI_TOOL_MAX_LATENCY",
    "AI_TOOL_PARAMETER_ACCURACY",
    "AI_TOOL_SELECTION_ACCURACY",
    "AI_TOOL_UTILIZATION_ACCURACY",
]
EvaluationFormAutomatedParticipantRoleType = Literal["AI_AGENT", "LEX_BOT", "SYSTEM"]
EvaluationFormContactFieldType = Literal[
    "AGENT_ARN",
    "AGENT_INTERACTION_AND_HOLD_DURATION",
    "AGENT_INTERACTION_DURATION",
    "CATEGORIES",
    "CHANNEL",
    "CONTACT_DURATION",
    "CUSTOMER_HOLD_TIME",
    "CUSTOMER_SENTIMENT_SCORE_WITHOUT_AGENT",
    "CUSTOMER_SENTIMENT_SCORE_WITH_AGENT",
    "INITIATION_METHOD",
    "IS_QUEUED",
    "LONGEST_HOLD_DURATION",
    "NON_TALK_TIME",
    "NON_TALK_TIME_PERCENTAGE",
    "NUMBER_OF_HOLDS",
    "NUMBER_OF_INTERRUPTIONS",
    "OVERALL_AGENT_SENTIMENT_SCORE",
    "OVERALL_CUSTOMER_SENTIMENT_SCORE",
    "QUEUE_ARN",
    "RECORDING_MEDIA_STREAM_TYPES",
    "ROUTING_PROFILE_ARN",
]
EvaluationFormEvaluationMetadataFieldType = Literal["EVALUATION_TYPE"]
EvaluationFormItemEnablementActionType = Literal["DISABLE", "ENABLE"]
EvaluationFormItemEnablementOperatorType = Literal["AND", "OR"]
EvaluationFormItemEnablementSourceTypeType = Literal[
    "AI_METRICS", "CONTACT", "EVALUATION_METADATA", "FORM_METADATA", "QUESTION_REF_ID"
]
EvaluationFormItemEnablementSourceValueTypeType = Literal[
    "BOOLEAN_VALUE", "DATETIME_VALUE", "NUMERIC_VALUE", "OPTION_REF_ID", "STRING_VALUE"
]
EvaluationFormItemSourceValuesComparatorType = Literal[
    "ALL_IN",
    "EQUAL_TO",
    "EXACT",
    "GREATER_THAN",
    "GREATER_THAN_OR_EQUAL_TO",
    "IN",
    "LESS_THAN",
    "LESS_THAN_OR_EQUAL_TO",
    "NOT_EQUAL_TO",
    "NOT_IN",
]
EvaluationFormLanguageCodeType = Literal[
    "af-ZA",
    "am-ET",
    "ar-AE",
    "ar-SA",
    "be-BY",
    "bg-BG",
    "bn-BD",
    "bs-BA",
    "ca-ES",
    "ckb-IQ",
    "ckb-IR",
    "cs-CZ",
    "cy-GB",
    "da-DK",
    "de-AT",
    "de-CH",
    "de-DE",
    "el-GR",
    "en-AB",
    "en-AU",
    "en-GB",
    "en-IE",
    "en-IN",
    "en-NZ",
    "en-SG",
    "en-US",
    "en-WL",
    "en-ZA",
    "es-ES",
    "es-MX",
    "es-US",
    "et-EE",
    "eu-ES",
    "fa-AF",
    "fa-IR",
    "fi-FI",
    "fr-BE",
    "fr-CA",
    "fr-FR",
    "ga-IE",
    "gl-ES",
    "gu-IN",
    "he-IL",
    "hi-IN",
    "hmn",
    "hr-HR",
    "ht-HT",
    "hu-HU",
    "hy-AM",
    "id-ID",
    "is-IS",
    "it-IT",
    "ja-JP",
    "jv-ID",
    "ka-GE",
    "kk-KZ",
    "km-KH",
    "kn-IN",
    "ko-KR",
    "lg-UG",
    "lo-LA",
    "lt-LT",
    "lv-LV",
    "mk-MK",
    "ml-IN",
    "mr-IN",
    "ms-MY",
    "my-MM",
    "ne-NP",
    "nl-BE",
    "nl-NL",
    "no-NO",
    "or-IN",
    "pa-IN",
    "pl-PL",
    "ps-AF",
    "pt-BR",
    "pt-PT",
    "ro-RO",
    "ru-RU",
    "si-LK",
    "sk-SK",
    "sl-SI",
    "so-SO",
    "sq-AL",
    "sr-RS",
    "su-ID",
    "sv-SE",
    "sw-BI",
    "sw-KE",
    "sw-RW",
    "sw-TZ",
    "sw-UG",
    "ta-IN",
    "te-IN",
    "th-TH",
    "tl-PH",
    "tr-TR",
    "uk-UA",
    "uz-UZ",
    "vi-VN",
    "xh-ZA",
    "yue-HK",
    "zh-CN",
    "zh-TW",
    "zu-ZA",
]
EvaluationFormMetricTypeType = Literal["BUSINESS_OUTCOME"]
EvaluationFormMultiSelectQuestionDisplayModeType = Literal["CHECKBOX", "DROPDOWN"]
EvaluationFormQuestionAutomationAnswerSourceTypeType = Literal[
    "CONDITION", "CONTACT_LENS_DATA", "GEN_AI"
]
EvaluationFormQuestionTypeType = Literal[
    "DATETIME", "MULTISELECT", "NUMERIC", "SINGLESELECT", "TEXT"
]
EvaluationFormScoringModeType = Literal["POINTS_BASED", "QUESTION_ONLY", "SECTION_ONLY"]
EvaluationFormScoringStatusType = Literal["DISABLED", "ENABLED"]
EvaluationFormSingleSelectQuestionDisplayModeType = Literal["DROPDOWN", "RADIO"]
EvaluationFormValidationFindingSeverityType = Literal["ERROR", "WARNING"]
EvaluationFormValidationStatusType = Literal["COMPLETED", "FAILED", "IN_PROGRESS"]
EvaluationFormVersionStatusType = Literal["ACTIVE", "DRAFT"]
EvaluationItemResolutionStatusType = Literal["FAILED", "PENDING", "RESOLVED"]
EvaluationQuestionAnswerAnalysisTypeType = Literal["CONDITION", "CONTACT_LENS_DATA", "GEN_AI"]
EvaluationReviewNotificationRecipientTypeType = Literal["USER_ID"]
EvaluationStatusType = Literal["DRAFT", "REVIEW_REQUESTED", "SUBMITTED", "UNDER_REVIEW"]
EvaluationSuggestedAnswerStatusType = Literal["FAILED", "IN_PROGRESS", "SUCCEEDED"]
EvaluationTranscriptTypeType = Literal["RAW", "REDACTED"]
EvaluationTypeType = Literal["CALIBRATION", "STANDARD"]
EventPositionType = Literal["FIRST", "LAST"]
EventSourceNameType = Literal[
    "OnAIAgentLogAvailable",
    "OnAfterCallWorkAvailable",
    "OnAfterChatWorkAvailable",
    "OnAlertUpdate",
    "OnCaseCreate",
    "OnCaseUpdate",
    "OnContactEvaluationSubmit",
    "OnEmailAnalysisAvailable",
    "OnMetricDataUpdate",
    "OnPostCallAnalysisAvailable",
    "OnPostChatAnalysisAvailable",
    "OnRealTimeCallAnalysisAvailable",
    "OnRealTimeChatAnalysisAvailable",
    "OnSalesforceCaseCreate",
    "OnSchedulePublish",
    "OnScheduleTimeOffRequestActivity",
    "OnScheduleUpdate",
    "OnSlaBreach",
    "OnZendeskTicketCreate",
    "OnZendeskTicketStatusUpdate",
]
ExecutionRecordStatusType = Literal["FAILED", "IN_PROGRESS", "PASSED", "STOPPED"]
FailureReasonCodeType = Literal[
    "IDEMPOTENCY_EXCEPTION",
    "INTERNAL_ERROR",
    "INVALID_ATTRIBUTE_KEY",
    "INVALID_CUSTOMER_ENDPOINT",
    "INVALID_OUTBOUND_STRATEGY",
    "INVALID_QUEUE",
    "INVALID_SYSTEM_ENDPOINT",
    "MISSING_CAMPAIGN",
    "MISSING_CUSTOMER_ENDPOINT",
    "MISSING_QUEUE_ID_AND_SYSTEM_ENDPOINT",
    "REQUEST_THROTTLED",
]
FileStatusTypeType = Literal["APPROVED", "DRAFTING", "FAILED", "PROCESSING", "REJECTED"]
FileUseCaseTypeType = Literal[
    "ATTACHMENT",
    "CONTACT_ANALYSIS",
    "EMAIL_MESSAGE",
    "EMAIL_MESSAGE_PLAIN_TEXT",
    "EMAIL_MESSAGE_PLAIN_TEXT_REDACTED",
    "EMAIL_MESSAGE_REDACTED",
    "VOICEMAIL_ANALYSIS",
    "VOICEMAIL_ANALYSIS_REDACTED",
    "VOICEMAIL_RECORDING",
    "VOICEMAIL_RECORDING_REDACTED",
    "VOICE_RECORDING",
]
FilterV2StringConditionComparisonOperatorType = Literal["NOT_EXISTS"]
FlowAssociationResourceTypeType = Literal[
    "ANALYTICS_CONNECTOR",
    "INBOUND_EMAIL",
    "OUTBOUND_EMAIL",
    "SMS_PHONE_NUMBER",
    "WHATSAPP_MESSAGING_PHONE_NUMBER",
]
FlowModuleTypeType = Literal["MCP"]
GetMetricDataPaginatorName = Literal["get_metric_data"]
GroupingType = Literal[
    "AGENT_STATUS",
    "CHANNEL",
    "QUEUE",
    "ROUTING_PROFILE",
    "ROUTING_STEP_EXPRESSION",
    "SUBTYPE",
    "VALIDATION_TEST_TYPE",
]
HierarchyGroupMatchTypeType = Literal["EXACT", "WITH_CHILD_GROUPS"]
HistoricalMetricNameType = Literal[
    "ABANDON_TIME",
    "AFTER_CONTACT_WORK_TIME",
    "API_CONTACTS_HANDLED",
    "CALLBACK_CONTACTS_HANDLED",
    "CONTACTS_ABANDONED",
    "CONTACTS_AGENT_HUNG_UP_FIRST",
    "CONTACTS_CONSULTED",
    "CONTACTS_HANDLED",
    "CONTACTS_HANDLED_INCOMING",
    "CONTACTS_HANDLED_OUTBOUND",
    "CONTACTS_HOLD_ABANDONS",
    "CONTACTS_MISSED",
    "CONTACTS_QUEUED",
    "CONTACTS_TRANSFERRED_IN",
    "CONTACTS_TRANSFERRED_IN_FROM_QUEUE",
    "CONTACTS_TRANSFERRED_OUT",
    "CONTACTS_TRANSFERRED_OUT_FROM_QUEUE",
    "HANDLE_TIME",
    "HOLD_TIME",
    "INTERACTION_AND_HOLD_TIME",
    "INTERACTION_TIME",
    "OCCUPANCY",
    "QUEUED_TIME",
    "QUEUE_ANSWER_TIME",
    "SERVICE_LEVEL",
]
HoursOfOperationDaysType = Literal[
    "FRIDAY", "MONDAY", "SATURDAY", "SUNDAY", "THURSDAY", "TUESDAY", "WEDNESDAY"
]
InboundMessageSourceTypeType = Literal["RAW"]
InitiateAsType = Literal["COMPLETED", "CONNECTED_TO_USER"]
InstanceAttributeTypeType = Literal[
    "AUTO_MUTE_AGENT_ON_HOLD",
    "AUTO_RESOLVE_BEST_VOICES",
    "CONTACTFLOW_LOGS",
    "CONTACT_LENS",
    "EARLY_MEDIA",
    "ENHANCED_CHAT_MONITORING",
    "ENHANCED_CONTACT_MONITORING",
    "HIGH_VOLUME_OUTBOUND",
    "INBOUND_CALLS",
    "LIVE_SCREEN_MONITORING",
    "MESSAGE_STREAMING",
    "MULTI_PARTY_CHAT_CONFERENCE",
    "MULTI_PARTY_CONFERENCE",
    "OUTBOUND_CALLS",
    "USE_CUSTOM_TTS_VOICES",
]
InstanceReplicationStatusType = Literal[
    "INSTANCE_REPLICATION_COMPLETE",
    "INSTANCE_REPLICATION_DELETION_FAILED",
    "INSTANCE_REPLICATION_FAILED",
    "INSTANCE_REPLICATION_IN_PROGRESS",
    "INSTANCE_REPLICA_DELETING",
    "RESOURCE_REPLICATION_NOT_STARTED",
]
InstanceStatusType = Literal["ACTIVE", "CREATION_FAILED", "CREATION_IN_PROGRESS"]
InstanceStorageResourceTypeType = Literal[
    "AGENT_EVENTS",
    "ATTACHMENTS",
    "CALL_RECORDINGS",
    "CHAT_TRANSCRIPTS",
    "CONTACT_EVALUATIONS",
    "CONTACT_TRACE_RECORDS",
    "EMAIL_MESSAGES",
    "MEDIA_STREAMS",
    "REAL_TIME_CONTACT_ANALYSIS_CHAT_SEGMENTS",
    "REAL_TIME_CONTACT_ANALYSIS_SEGMENTS",
    "REAL_TIME_CONTACT_ANALYSIS_VOICE_SEGMENTS",
    "SCHEDULED_REPORTS",
    "SCREEN_RECORDINGS",
]
IntegrationTypeType = Literal[
    "ANALYTICS_CONNECTOR",
    "APPLICATION",
    "CALL_TRANSFER_CONNECTOR",
    "CASES_DOMAIN",
    "COGNITO_USER_POOL",
    "EVENT",
    "FILE_SCANNER",
    "MESSAGE_PROCESSOR",
    "PINPOINT_APP",
    "Q_MESSAGE_TEMPLATES",
    "SES_IDENTITY",
    "VOICE_ID",
    "WISDOM_ASSISTANT",
    "WISDOM_KNOWLEDGE_BASE",
    "WISDOM_QUICK_RESPONSES",
]
IntervalPeriodType = Literal["DAY", "FIFTEEN_MIN", "HOUR", "THIRTY_MIN", "TOTAL", "WEEK"]
IvrRecordingTrackType = Literal["ALL"]
LexVersionType = Literal["V1", "V2"]
ListAgentStatusesPaginatorName = Literal["list_agent_statuses"]
ListAnalyticsDashboardsPaginatorName = Literal["list_analytics_dashboards"]
ListAnalyticsWidgetsPaginatorName = Literal["list_analytics_widgets"]
ListApprovedOriginsPaginatorName = Literal["list_approved_origins"]
ListAttachedFilesConfigurationsPaginatorName = Literal["list_attached_files_configurations"]
ListAuthenticationProfilesPaginatorName = Literal["list_authentication_profiles"]
ListBotsPaginatorName = Literal["list_bots"]
ListChildHoursOfOperationsPaginatorName = Literal["list_child_hours_of_operations"]
ListContactEvaluationsPaginatorName = Literal["list_contact_evaluations"]
ListContactFlowAliasesPaginatorName = Literal["list_contact_flow_aliases"]
ListContactFlowModuleAliasesPaginatorName = Literal["list_contact_flow_module_aliases"]
ListContactFlowModuleVersionsPaginatorName = Literal["list_contact_flow_module_versions"]
ListContactFlowModulesPaginatorName = Literal["list_contact_flow_modules"]
ListContactFlowVersionsPaginatorName = Literal["list_contact_flow_versions"]
ListContactFlowsPaginatorName = Literal["list_contact_flows"]
ListContactReferencesPaginatorName = Literal["list_contact_references"]
ListDataTableAttributesPaginatorName = Literal["list_data_table_attributes"]
ListDataTablePrimaryValuesPaginatorName = Literal["list_data_table_primary_values"]
ListDataTableValuesPaginatorName = Literal["list_data_table_values"]
ListDataTablesPaginatorName = Literal["list_data_tables"]
ListDefaultVocabulariesPaginatorName = Literal["list_default_vocabularies"]
ListEntitySecurityProfilesPaginatorName = Literal["list_entity_security_profiles"]
ListEvaluationFormAIVersionsPaginatorName = Literal["list_evaluation_form_ai_versions"]
ListEvaluationFormVersionsPaginatorName = Literal["list_evaluation_form_versions"]
ListEvaluationFormsPaginatorName = Literal["list_evaluation_forms"]
ListExtractionDefinitionsPaginatorName = Literal["list_extraction_definitions"]
ListFlowAssociationResourceTypeType = Literal[
    "ANALYTICS_CONNECTOR",
    "INBOUND_EMAIL",
    "OUTBOUND_EMAIL",
    "VOICE_PHONE_NUMBER",
    "WHATSAPP_MESSAGING_PHONE_NUMBER",
]
ListFlowAssociationsPaginatorName = Literal["list_flow_associations"]
ListHoursOfOperationOverridesPaginatorName = Literal["list_hours_of_operation_overrides"]
ListHoursOfOperationsPaginatorName = Literal["list_hours_of_operations"]
ListInstanceAttributesPaginatorName = Literal["list_instance_attributes"]
ListInstanceStorageConfigsPaginatorName = Literal["list_instance_storage_configs"]
ListInstancesPaginatorName = Literal["list_instances"]
ListIntegrationAssociationsPaginatorName = Literal["list_integration_associations"]
ListLambdaFunctionsPaginatorName = Literal["list_lambda_functions"]
ListLexBotsPaginatorName = Literal["list_lex_bots"]
ListMetricsPaginatorName = Literal["list_metrics"]
ListPhoneNumbersPaginatorName = Literal["list_phone_numbers"]
ListPhoneNumbersV2PaginatorName = Literal["list_phone_numbers_v2"]
ListPredefinedAttributesPaginatorName = Literal["list_predefined_attributes"]
ListPromptsPaginatorName = Literal["list_prompts"]
ListQueueQuickConnectsPaginatorName = Literal["list_queue_quick_connects"]
ListQueuesPaginatorName = Literal["list_queues"]
ListQuickConnectsPaginatorName = Literal["list_quick_connects"]
ListReplicationFindingsPaginatorName = Literal["list_replication_findings"]
ListRoutingProfileManualAssignmentQueuesPaginatorName = Literal[
    "list_routing_profile_manual_assignment_queues"
]
ListRoutingProfileQueuesPaginatorName = Literal["list_routing_profile_queues"]
ListRoutingProfilesPaginatorName = Literal["list_routing_profiles"]
ListRulesPaginatorName = Literal["list_rules"]
ListSecurityKeysPaginatorName = Literal["list_security_keys"]
ListSecurityProfileAIAgentsPaginatorName = Literal["list_security_profile_ai_agents"]
ListSecurityProfileApplicationsPaginatorName = Literal["list_security_profile_applications"]
ListSecurityProfileFlowModulesPaginatorName = Literal["list_security_profile_flow_modules"]
ListSecurityProfilePermissionsPaginatorName = Literal["list_security_profile_permissions"]
ListSecurityProfilesPaginatorName = Literal["list_security_profiles"]
ListTaskTemplatesPaginatorName = Literal["list_task_templates"]
ListTestCasesPaginatorName = Literal["list_test_cases"]
ListTrafficDistributionGroupUsersPaginatorName = Literal["list_traffic_distribution_group_users"]
ListTrafficDistributionGroupsPaginatorName = Literal["list_traffic_distribution_groups"]
ListUseCasesPaginatorName = Literal["list_use_cases"]
ListUserHierarchyGroupsPaginatorName = Literal["list_user_hierarchy_groups"]
ListUserProficienciesPaginatorName = Literal["list_user_proficiencies"]
ListUsersPaginatorName = Literal["list_users"]
ListViewVersionsPaginatorName = Literal["list_view_versions"]
ListViewsPaginatorName = Literal["list_views"]
ListWorkspacePagesPaginatorName = Literal["list_workspace_pages"]
ListWorkspacesPaginatorName = Literal["list_workspaces"]
LocaleCodeType = Literal[
    "de_DE",
    "en_US",
    "es_ES",
    "fr_FR",
    "id_ID",
    "it_IT",
    "ja_JP",
    "ko_KR",
    "pt_BR",
    "zh_CN",
    "zh_TW",
]
MaskModeType = Literal["EntityType", "PII"]
MediaStreamTypeType = Literal["AUDIO", "VIDEO"]
MediaTypeType = Literal[
    "IMAGE_LOGO_DARK_FAVICON",
    "IMAGE_LOGO_DARK_HORIZONTAL",
    "IMAGE_LOGO_LIGHT_FAVICON",
    "IMAGE_LOGO_LIGHT_HORIZONTAL",
]
MeetingFeatureStatusType = Literal["AVAILABLE", "UNAVAILABLE"]
MetricCreationMethodType = Literal["METRIC_BUILDER", "SERVICE_LEVEL_BUILDER"]
MetricFilterBooleanConditionComparisonType = Literal["IS_FALSE", "IS_TRUE"]
MetricFilterNumberConditionComparisonType = Literal[
    "GREATER", "GREATER_OR_EQUAL", "LESSER", "LESSER_OR_EQUAL"
]
MetricFilterStringConditionComparisonType = Literal["MATCHES_ANY", "MATCHES_NONE"]
MetricResultTypeType = Literal["INTERVAL", "SNAPSHOT"]
MetricStatusType = Literal["PUBLISHED", "SAVED"]
MetricThresholdComparisonType = Literal["GREATER", "LESSER", "LESSER_OR_EQUAL"]
MetricTypeType = Literal["AWS_MANAGED", "CUSTOMER_MANAGED"]
MetricUnitType = Literal["DOUBLE", "INTEGER", "PERCENT", "SECONDS"]
MonitorCapabilityType = Literal["BARGE", "SILENT_MONITOR"]
MultiSelectQuestionRuleCategoryAutomationConditionType = Literal["NOT_PRESENT", "PRESENT"]
NextContactTypeType = Literal["QUICK_CONNECT"]
NotFoundBehaviorTypeType = Literal["OMIT", "USE_DEFAULT_VALUE"]
NotificationContentTypeType = Literal["PLAIN_TEXT"]
NotificationDeliveryTypeType = Literal["EMAIL"]
NotificationPriorityType = Literal["HIGH", "LOW", "URGENT"]
NotificationSourceType = Literal["CUSTOMER", "RULES", "SYSTEM"]
NotificationStatusType = Literal["HIDDEN", "READ", "UNREAD"]
NotificationTypeType = Literal["WIDGET_ACTION", "WIDGET_VIEW"]
NumberComparisonTypeType = Literal[
    "EQUAL", "GREATER", "GREATER_OR_EQUAL", "LESSER", "LESSER_OR_EQUAL", "NOT_EQUAL", "RANGE"
]
NumericQuestionPropertyAutomationLabelType = Literal[
    "AGENT_INTERACTION_AND_HOLD_DURATION",
    "AGENT_INTERACTION_DURATION",
    "AI_AGENT_CONTEXT_FIDELITY_SCORE",
    "AI_AGENT_CONVERSATION_TURNS",
    "AI_AGENT_MAX_PROMPT_LATENCY",
    "AI_SESSION_COMPLETENESS_SCORE",
    "AI_SESSION_FAITHFULNESS_SCORE",
    "AI_SESSION_GOAL_SUCCESS_RATE",
    "AI_SESSION_SELF_SERVICE_DURATION",
    "AI_TOOL_MAX_LATENCY",
    "AI_TOOL_PARAMETER_ACCURACY",
    "AI_TOOL_SELECTION_ACCURACY",
    "AI_TOOL_UTILIZATION_ACCURACY",
    "CONTACT_DURATION",
    "CUSTOMER_HOLD_TIME",
    "CUSTOMER_SENTIMENT_SCORE_WITHOUT_AGENT",
    "CUSTOMER_SENTIMENT_SCORE_WITH_AGENT",
    "LEX_BOT_INTENTS_SUCCESS_RATE",
    "LONGEST_HOLD_DURATION",
    "NON_TALK_TIME",
    "NON_TALK_TIME_PERCENTAGE",
    "NUMBER_OF_HOLDS",
    "NUMBER_OF_INTERRUPTIONS",
    "OVERALL_AGENT_SENTIMENT_SCORE",
    "OVERALL_CUSTOMER_SENTIMENT_SCORE",
]
OperationalStatusType = Literal["CLOSED", "OPEN"]
OutboundMessageSourceTypeType = Literal["RAW", "TEMPLATE"]
OutboundStrategyTypeType = Literal["AGENT_FIRST"]
OverrideDaysType = Literal[
    "FRIDAY", "MONDAY", "SATURDAY", "SUNDAY", "THURSDAY", "TUESDAY", "WEDNESDAY"
]
OverrideTypeType = Literal["CLOSED", "OPEN", "STANDARD"]
ParticipantRoleType = Literal["AGENT", "CUSTOMER", "CUSTOM_BOT", "SUPERVISOR", "SYSTEM"]
ParticipantStateType = Literal["CONNECTED", "DISCONNECTED", "INITIAL", "MISSED"]
ParticipantTimerActionType = Literal["Unset"]
ParticipantTimerTypeType = Literal["DISCONNECT_NONCUSTOMER", "IDLE"]
ParticipantTypeType = Literal["AGENT", "ALL", "CUSTOMER", "MANAGER", "THIRDPARTY"]
PerformanceCategoryNameType = Literal["EXCEEDS_EXPECTATIONS", "NEEDS_IMPROVEMENT"]
PersonaCommunicationStyleType = Literal["CONCISE", "STANDARD", "TERSE", "VERBOSE"]
PersonaCooperativenessType = Literal["COOPERATIVE", "NEUTRAL", "UNCOOPERATIVE"]
PersonaEmotionalStateType = Literal[
    "ANGRY", "ANXIOUS", "CONFUSED", "FRUSTRATED", "HAPPY", "NEUTRAL"
]
PersonaVoiceEngineType = Literal["GENERATIVE", "NEURAL", "STANDARD"]
PhoneNumberCountryCodeType = Literal[
    "AD",
    "AE",
    "AF",
    "AG",
    "AI",
    "AL",
    "AM",
    "AN",
    "AO",
    "AQ",
    "AR",
    "AS",
    "AT",
    "AU",
    "AW",
    "AZ",
    "BA",
    "BB",
    "BD",
    "BE",
    "BF",
    "BG",
    "BH",
    "BI",
    "BJ",
    "BL",
    "BM",
    "BN",
    "BO",
    "BR",
    "BS",
    "BT",
    "BW",
    "BY",
    "BZ",
    "CA",
    "CC",
    "CD",
    "CF",
    "CG",
    "CH",
    "CI",
    "CK",
    "CL",
    "CM",
    "CN",
    "CO",
    "CR",
    "CU",
    "CV",
    "CW",
    "CX",
    "CY",
    "CZ",
    "DE",
    "DJ",
    "DK",
    "DM",
    "DO",
    "DZ",
    "EC",
    "EE",
    "EG",
    "EH",
    "ER",
    "ES",
    "ET",
    "FI",
    "FJ",
    "FK",
    "FM",
    "FO",
    "FR",
    "GA",
    "GB",
    "GD",
    "GE",
    "GG",
    "GH",
    "GI",
    "GL",
    "GM",
    "GN",
    "GQ",
    "GR",
    "GT",
    "GU",
    "GW",
    "GY",
    "HK",
    "HN",
    "HR",
    "HT",
    "HU",
    "ID",
    "IE",
    "IL",
    "IM",
    "IN",
    "IO",
    "IQ",
    "IR",
    "IS",
    "IT",
    "JE",
    "JM",
    "JO",
    "JP",
    "KE",
    "KG",
    "KH",
    "KI",
    "KM",
    "KN",
    "KP",
    "KR",
    "KW",
    "KY",
    "KZ",
    "LA",
    "LB",
    "LC",
    "LI",
    "LK",
    "LR",
    "LS",
    "LT",
    "LU",
    "LV",
    "LY",
    "MA",
    "MC",
    "MD",
    "ME",
    "MF",
    "MG",
    "MH",
    "MK",
    "ML",
    "MM",
    "MN",
    "MO",
    "MP",
    "MR",
    "MS",
    "MT",
    "MU",
    "MV",
    "MW",
    "MX",
    "MY",
    "MZ",
    "NA",
    "NC",
    "NE",
    "NG",
    "NI",
    "NL",
    "NO",
    "NP",
    "NR",
    "NU",
    "NZ",
    "OM",
    "PA",
    "PE",
    "PF",
    "PG",
    "PH",
    "PK",
    "PL",
    "PM",
    "PN",
    "PR",
    "PT",
    "PW",
    "PY",
    "QA",
    "RE",
    "RO",
    "RS",
    "RU",
    "RW",
    "SA",
    "SB",
    "SC",
    "SD",
    "SE",
    "SG",
    "SH",
    "SI",
    "SJ",
    "SK",
    "SL",
    "SM",
    "SN",
    "SO",
    "SR",
    "ST",
    "SV",
    "SX",
    "SY",
    "SZ",
    "TC",
    "TD",
    "TG",
    "TH",
    "TJ",
    "TK",
    "TL",
    "TM",
    "TN",
    "TO",
    "TR",
    "TT",
    "TV",
    "TW",
    "TZ",
    "UA",
    "UG",
    "US",
    "UY",
    "UZ",
    "VA",
    "VC",
    "VE",
    "VG",
    "VI",
    "VN",
    "VU",
    "WF",
    "WS",
    "YE",
    "YT",
    "ZA",
    "ZM",
    "ZW",
]
PhoneNumberTypeType = Literal[
    "DID", "SHARED", "SHORT_CODE", "THIRD_PARTY_DID", "THIRD_PARTY_TF", "TOLL_FREE", "UIFN"
]
PhoneNumberWorkflowStatusType = Literal["CLAIMED", "FAILED", "IN_PROGRESS"]
PhoneTypeType = Literal["DESK_PHONE", "SOFT_PHONE"]
PolicyType = Literal["None", "RedactedAndOriginal", "RedactedOnly"]
PreEvaluationFilterOperatorType = Literal["EQUALS"]
PreEvaluationFilterResourceTypeType = Literal["CONTACT", "CONTACT_EVALUATION"]
PreEvaluationFilterTypeType = Literal["TAG"]
QuestionRuleCategoryAutomationConditionType = Literal["NOT_PRESENT", "PRESENT"]
QueueStatusType = Literal["DISABLED", "ENABLED"]
QueueTypeType = Literal["AGENT", "STANDARD"]
QuickConnectTypeType = Literal["FLOW", "PHONE_NUMBER", "QUEUE", "USER"]
RealTimeContactAnalysisExtractedInformationFailureCodeType = Literal[
    "FAILED_SAFETY_GUIDELINES",
    "INSUFFICIENT_CONVERSATION_CONTENT",
    "INTERNAL_ERROR",
    "MAX_PACKAGE_FEATURE_ONLY",
    "QUOTA_EXCEEDED",
]
RealTimeContactAnalysisOutputTypeType = Literal["Raw", "Redacted"]
RealTimeContactAnalysisPostContactSummaryFailureCodeType = Literal[
    "FAILED_SAFETY_GUIDELINES",
    "INSUFFICIENT_CONVERSATION_CONTENT",
    "INTERNAL_ERROR",
    "INVALID_ANALYSIS_CONFIGURATION",
    "QUOTA_EXCEEDED",
]
RealTimeContactAnalysisPostContactSummaryStatusType = Literal["COMPLETED", "FAILED"]
RealTimeContactAnalysisSegmentTypeType = Literal[
    "Attachments",
    "Categories",
    "Event",
    "ExtractedInformation",
    "Issues",
    "PostContactSummary",
    "Transcript",
]
RealTimeContactAnalysisSentimentLabelType = Literal["NEGATIVE", "NEUTRAL", "POSITIVE"]
RealTimeContactAnalysisStatusType = Literal["COMPLETED", "FAILED", "IN_PROGRESS"]
RealTimeContactAnalysisSupportedChannelType = Literal["CHAT", "VOICE"]
RecordTypeType = Literal["COMPLETION", "EXECUTION_START", "INITIATION", "MESSAGE", "OBSERVATION"]
RecordingStatusType = Literal["AVAILABLE", "DELETED"]
RecurrenceFrequencyType = Literal["MONTHLY", "WEEKLY", "YEARLY"]
ReferenceStatusType = Literal[
    "APPROVED", "AVAILABLE", "DELETED", "DRAFTING", "FAILED", "PROCESSING", "REJECTED"
]
ReferenceTypeType = Literal[
    "ATTACHMENT",
    "CONTACT_ANALYSIS",
    "DATE",
    "EMAIL",
    "EMAIL_MESSAGE",
    "EMAIL_MESSAGE_PLAIN_TEXT",
    "EMAIL_MESSAGE_PLAIN_TEXT_REDACTED",
    "EMAIL_MESSAGE_REDACTED",
    "NUMBER",
    "STRING",
    "URL",
    "VOICEMAIL_ANALYSIS",
    "VOICEMAIL_ANALYSIS_REDACTED",
    "VOICEMAIL_RECORDING",
    "VOICEMAIL_RECORDING_REDACTED",
]
RehydrationTypeType = Literal["ENTIRE_PAST_SESSION", "FROM_SEGMENT"]
RelationshipCardinalityType = Literal["TO_MANY", "TO_ONE"]
ResponseModeType = Literal["COMPLETE", "INCREMENTAL"]
RoutingCriteriaStepStatusType = Literal["ACTIVE", "EXPIRED", "INACTIVE", "JOINED"]
RuleCapabilityTierType = Literal["GenerativeAI"]
RulePublishStatusType = Literal["DRAFT", "PUBLISHED"]
ScreenShareCapabilityType = Literal["SEND"]
SearchAgentStatusesPaginatorName = Literal["search_agent_statuses"]
SearchAnalyticsDashboardsPaginatorName = Literal["search_analytics_dashboards"]
SearchAnalyticsWidgetsPaginatorName = Literal["search_analytics_widgets"]
SearchAvailablePhoneNumbersPaginatorName = Literal["search_available_phone_numbers"]
SearchContactFlowModulesPaginatorName = Literal["search_contact_flow_modules"]
SearchContactFlowsPaginatorName = Literal["search_contact_flows"]
SearchContactsMatchTypeType = Literal["MATCH_ALL", "MATCH_ANY", "MATCH_EXACT", "MATCH_NONE"]
SearchContactsPaginatorName = Literal["search_contacts"]
SearchContactsTimeRangeConditionTypeType = Literal["NOT_EXISTS"]
SearchContactsTimeRangeTypeType = Literal[
    "CONNECTED_TO_AGENT_TIMESTAMP",
    "DISCONNECT_TIMESTAMP",
    "ENQUEUE_TIMESTAMP",
    "INITIATION_TIMESTAMP",
    "SCHEDULED_TIMESTAMP",
]
SearchDataTablesPaginatorName = Literal["search_data_tables"]
SearchHoursOfOperationOverridesPaginatorName = Literal["search_hours_of_operation_overrides"]
SearchHoursOfOperationsPaginatorName = Literal["search_hours_of_operations"]
SearchMetricsPaginatorName = Literal["search_metrics"]
SearchPredefinedAttributesPaginatorName = Literal["search_predefined_attributes"]
SearchPromptsPaginatorName = Literal["search_prompts"]
SearchQueuesPaginatorName = Literal["search_queues"]
SearchQuickConnectsPaginatorName = Literal["search_quick_connects"]
SearchResourceTagsPaginatorName = Literal["search_resource_tags"]
SearchRoutingProfilesPaginatorName = Literal["search_routing_profiles"]
SearchRulesPaginatorName = Literal["search_rules"]
SearchSecurityProfilesPaginatorName = Literal["search_security_profiles"]
SearchTaskTemplatesPaginatorName = Literal["search_task_templates"]
SearchTestCasesPaginatorName = Literal["search_test_cases"]
SearchUserHierarchyGroupsPaginatorName = Literal["search_user_hierarchy_groups"]
SearchUsersPaginatorName = Literal["search_users"]
SearchViewsPaginatorName = Literal["search_views"]
SearchVocabulariesPaginatorName = Literal["search_vocabularies"]
SearchWorkspaceAssociationsPaginatorName = Literal["search_workspace_associations"]
SearchWorkspacesPaginatorName = Literal["search_workspaces"]
SearchableQueueTypeType = Literal["STANDARD"]
SecurityProfileTypeType = Literal["AWS_MANAGED", "CUSTOMER_MANAGED"]
SessionEntityTypeType = Literal["USER"]
SingleSelectQuestionRuleCategoryAutomationConditionType = Literal["NOT_PRESENT", "PRESENT"]
SlaAssignmentTypeType = Literal["CASES"]
SlaTypeType = Literal["CaseField"]
SortOrderType = Literal["ASCENDING", "DESCENDING"]
SortableFieldNameType = Literal[
    "CHANNEL",
    "CONNECTED_TO_AGENT_TIMESTAMP",
    "DISCONNECT_TIMESTAMP",
    "EXPIRY_TIMESTAMP",
    "INITIATION_METHOD",
    "INITIATION_TIMESTAMP",
    "SCHEDULED_TIMESTAMP",
]
SourceTypeType = Literal["CASES", "SALESFORCE", "ZENDESK"]
StatisticType = Literal["AVG", "MAX", "SUM"]
StatusType = Literal["COMPLETE", "DELETED", "IN_PROGRESS"]
StorageTypeType = Literal["KINESIS_FIREHOSE", "KINESIS_STREAM", "KINESIS_VIDEO_STREAM", "S3"]
StringComparisonTypeType = Literal["CONTAINS", "EXACT", "RELEVANCE", "STARTS_WITH"]
SummaryModeType = Literal["AutomatedInteraction", "ContactChain", "PostContact"]
TargetListTypeType = Literal["PROFICIENCIES"]
TaskTemplateFieldTypeType = Literal[
    "BOOLEAN",
    "DATE_TIME",
    "DESCRIPTION",
    "EMAIL",
    "EXPIRY_DURATION",
    "NAME",
    "NUMBER",
    "QUICK_CONNECT",
    "SCHEDULED_TIME",
    "SELF_ASSIGN",
    "SINGLE_SELECT",
    "TEXT",
    "TEXT_AREA",
    "URL",
]
TaskTemplateStatusType = Literal["ACTIVE", "INACTIVE"]
TestCaseEntryPointTypeType = Literal["CHAT", "VOICE_CALL"]
TestCaseExecutionStatusType = Literal["FAILED", "INITIATED", "IN_PROGRESS", "PASSED", "STOPPED"]
TestCaseStatusType = Literal["PUBLISHED", "SAVED"]
TimerEligibleParticipantRolesType = Literal["AGENT", "CUSTOMER"]
TrafficDistributionGroupStatusType = Literal[
    "ACTIVE",
    "CREATION_FAILED",
    "CREATION_IN_PROGRESS",
    "DELETION_FAILED",
    "PENDING_DELETION",
    "UPDATE_IN_PROGRESS",
]
TrafficTypeType = Literal["CAMPAIGN", "GENERAL"]
TrendIndicatorType = Literal["NEGATIVE", "NEUTRAL", "POSITIVE"]
UnitType = Literal["COUNT", "PERCENT", "SECONDS"]
UpdateOutboundEmailMessageSourceTypeType = Literal["RAW"]
UseCaseTypeType = Literal["CONNECT_CAMPAIGNS", "RULES_EVALUATION"]
VideoCapabilityType = Literal["SEND"]
ViewStatusType = Literal["PUBLISHED", "SAVED"]
ViewTypeType = Literal["AWS_MANAGED", "CUSTOMER_MANAGED"]
VisibilityType = Literal["ALL", "ASSIGNED", "NONE", "PUBLIC"]
VocabularyLanguageCodeType = Literal[
    "ar-AE",
    "ca-ES",
    "da-DK",
    "de-CH",
    "de-DE",
    "en-AB",
    "en-AU",
    "en-GB",
    "en-IE",
    "en-IN",
    "en-NZ",
    "en-US",
    "en-WL",
    "en-ZA",
    "es-ES",
    "es-US",
    "fi-FI",
    "fr-CA",
    "fr-FR",
    "hi-IN",
    "id-ID",
    "it-IT",
    "ja-JP",
    "ko-KR",
    "ms-MY",
    "nl-NL",
    "no-NO",
    "pl-PL",
    "pt-BR",
    "pt-PT",
    "sv-SE",
    "tl-PH",
    "zh-CN",
]
VocabularyStateType = Literal[
    "ACTIVE", "CREATION_FAILED", "CREATION_IN_PROGRESS", "DELETE_IN_PROGRESS"
]
VoiceEnhancementModeType = Literal["NOISE_SUPPRESSION", "NONE", "VOICE_ISOLATION"]
VoiceRecordingTrackType = Literal["ALL", "FROM_AGENT", "TO_AGENT"]
WorkspaceFontFamilyType = Literal[
    "Arial", "Courier New", "Georgia", "Times New Roman", "Trebuchet", "Verdana"
]
ConnectServiceName = Literal["connect"]
ServiceName = Literal[
    "abuse-signal",
    "accessanalyzer",
    "account",
    "account-access",
    "account-access-runtime",
    "acm",
    "acm-pca",
    "agent-discovery",
    "agent-registry",
    "agent-registry-control",
    "aiops",
    "amp",
    "amplify",
    "amplifybackend",
    "amplifygen3",
    "amplifyuibuilder",
    "apigateway",
    "apigatewaymanagementapi",
    "apigatewayv2",
    "apiportal",
    "appconfig",
    "appconfigcloudextension",
    "appconfigdata",
    "appfabric",
    "appflow",
    "appintegrations",
    "application-autoscaling",
    "application-insights",
    "application-signals",
    "applicationcostprofiler",
    "appmesh",
    "appmonetization",
    "apprunner",
    "appstream",
    "appsync",
    "arc-region-switch",
    "arc-zonal-shift",
    "artifact",
    "assurance",
    "athena",
    "auditmanager",
    "autoscaling",
    "autoscaling-plans",
    "b2bi",
    "backup",
    "backup-external",
    "backup-gateway",
    "backupsearch",
    "batch",
    "bcm-dashboards",
    "bcm-data-exports",
    "bcm-pricing-calculator",
    "bcm-recommended-actions",
    "bedrock",
    "bedrock-agent",
    "bedrock-agent-runtime",
    "bedrock-agentcore",
    "bedrock-agentcore-control",
    "bedrock-data-automation",
    "bedrock-data-automation-runtime",
    "bedrock-runtime",
    "billing",
    "billingconductor",
    "braket",
    "budgets",
    "ce",
    "chatbot",
    "chime",
    "chime-sdk-identity",
    "chime-sdk-media-pipelines",
    "chime-sdk-meetings",
    "chime-sdk-messaging",
    "chime-sdk-voice",
    "cleanrooms",
    "cleanroomsml",
    "cloud9",
    "cloudcontrol",
    "clouddirectory",
    "cloudextensions",
    "cloudformation",
    "cloudfront",
    "cloudfront-keyvaluestore",
    "cloudhsm",
    "cloudhsmv2",
    "cloudsearch",
    "cloudsearchdomain",
    "cloudtrail",
    "cloudtrail-data",
    "cloudwatch",
    "cloudwatchomni",
    "coda",
    "coda-access",
    "codeartifact",
    "codebuild",
    "codecatalyst",
    "codecommit",
    "codeconnections",
    "codedeploy",
    "codeguru-reviewer",
    "codeguru-security",
    "codeguruprofiler",
    "codepipeline",
    "codestar-connections",
    "codestar-notifications",
    "cognito-identity",
    "cognito-idp",
    "cognito-sync",
    "comprehend",
    "comprehendmedical",
    "compute-optimizer",
    "compute-optimizer-automation",
    "config",
    "connect",
    "connect-contact-lens",
    "connectcampaigns",
    "connectcampaignsv2",
    "connectcases",
    "connecthealth",
    "connectparticipant",
    "connectscheduling",
    "context",
    "continuum",
    "controlcatalog",
    "controltower",
    "cost-optimization-hub",
    "credentialbroker",
    "credentialbroker-control",
    "cur",
    "customer-profiles",
    "databrew",
    "dataexchange",
    "datapipeline",
    "datasync",
    "datazone",
    "dax",
    "deadline",
    "detective",
    "devicefarm",
    "devops-agent",
    "devops-guru",
    "directconnect",
    "discovery",
    "dlm",
    "dms",
    "docdb",
    "docdb-elastic",
    "drs",
    "ds",
    "ds-data",
    "dsql",
    "dynamodb",
    "dynamodbstreams",
    "ebs",
    "ec2",
    "ec2-instance-connect",
    "ecr",
    "ecr-public",
    "ecs",
    "efs",
    "eks",
    "eks-auth",
    "elasticache",
    "elasticbeanstalk",
    "elb",
    "elb-proxy",
    "elbv2",
    "elementalinference",
    "emr",
    "emr-containers",
    "emr-serverless",
    "endusermessaging",
    "entityresolution",
    "es",
    "eventbridgev2",
    "events",
    "evs",
    "firehose",
    "fis",
    "fms",
    "forecast",
    "forecastquery",
    "frauddetector",
    "freetier",
    "fsx",
    "gamelift",
    "gameliftstreams",
    "geo-maps",
    "geo-places",
    "geo-routes",
    "glacier",
    "globalaccelerator",
    "glue",
    "grafana",
    "greengrass",
    "greengrassv2",
    "groundstation",
    "guardduty",
    "health",
    "healthlake",
    "iam",
    "iam-toolbox",
    "identitystore",
    "imagebuilder",
    "importexport",
    "inspector",
    "inspector-scan",
    "inspector2",
    "interconnect",
    "internetmonitor",
    "invoicing",
    "iot",
    "iot-data",
    "iot-jobs-data",
    "iot-managed-integrations",
    "iotdeviceadvisor",
    "iotfleetwise",
    "iotsecuretunneling",
    "iotsitewise",
    "iotthingsgraph",
    "iottwinmaker",
    "iotwireless",
    "ivs",
    "ivs-realtime",
    "ivschat",
    "kafka",
    "kafkaconnect",
    "kendra",
    "kendra-ranking",
    "keyspaces",
    "keyspacesstreams",
    "kinesis",
    "kinesis-video-archived-media",
    "kinesis-video-media",
    "kinesis-video-signaling",
    "kinesis-video-webrtc-storage",
    "kinesisanalytics",
    "kinesisanalyticsv2",
    "kinesisvideo",
    "kiro-admin",
    "kms",
    "lakeformation",
    "lambda",
    "lambda-core",
    "lambda-microvms",
    "lambda-web",
    "launch-wizard",
    "lex-models",
    "lex-runtime",
    "lexv2-models",
    "lexv2-runtime",
    "license-manager",
    "license-manager-linux-subscriptions",
    "license-manager-user-subscriptions",
    "lightsail",
    "location",
    "logs",
    "m2",
    "machinelearning",
    "macie2",
    "mailmanager",
    "managedblockchain",
    "managedblockchain-query",
    "marketplace-agreement",
    "marketplace-catalog",
    "marketplace-deployment",
    "marketplace-discovery",
    "marketplace-entitlement",
    "marketplace-reporting",
    "marketplacecommerceanalytics",
    "mediaconnect",
    "mediaconvert",
    "medialive",
    "mediapackage",
    "mediapackage-vod",
    "mediapackagev2",
    "mediastore",
    "mediastore-data",
    "mediatailor",
    "medical-imaging",
    "memorydb",
    "meteringmarketplace",
    "mgh",
    "mgn",
    "migration-hub-refactor-spaces",
    "migrationhub-config",
    "migrationhuborchestrator",
    "migrationhubstrategy",
    "mpa",
    "mq",
    "mturk",
    "mwaa",
    "mwaa-serverless",
    "neptune",
    "neptune-graph",
    "neptunedata",
    "network-firewall",
    "network-security-manager",
    "networkflowmonitor",
    "networkmanager",
    "networkmonitor",
    "notifications",
    "notificationscontacts",
    "nova-act",
    "oam",
    "observabilityadmin",
    "odb",
    "omics",
    "opensearch",
    "opensearchmemory",
    "opensearchserverless",
    "organizations",
    "osis",
    "outposts",
    "partnercentral-account",
    "partnercentral-analytics",
    "partnercentral-benefits",
    "partnercentral-channel",
    "partnercentral-marketing",
    "partnercentral-revenue-measurement",
    "partnercentral-selling",
    "payment-cryptography",
    "payment-cryptography-data",
    "payments",
    "pca-connector-ad",
    "pca-connector-scep",
    "pcs",
    "personalize",
    "personalize-events",
    "personalize-runtime",
    "pi",
    "pinpoint",
    "pinpoint-email",
    "pinpoint-sms-voice",
    "pinpoint-sms-voice-v2",
    "pipes",
    "polly",
    "pricing",
    "pricing-plan-manager",
    "qapps",
    "qbusiness",
    "qconnect",
    "quicksight",
    "ram",
    "rbin",
    "rds",
    "rds-data",
    "redshift",
    "redshift-data",
    "redshift-serverless",
    "rekognition",
    "repostspace",
    "resiliencehub",
    "resiliencehubv2",
    "resource-explorer-2",
    "resource-groups",
    "resourcegroupstaggingapi",
    "rolesanywhere",
    "route53",
    "route53-recovery-cluster",
    "route53-recovery-control-config",
    "route53-recovery-readiness",
    "route53domains",
    "route53globalresolver",
    "route53profiles",
    "route53resolver",
    "rtbfabric",
    "rum",
    "s3",
    "s3control",
    "s3files",
    "s3outposts",
    "s3tables",
    "s3vectors",
    "sagemaker",
    "sagemaker-a2i-runtime",
    "sagemaker-edge",
    "sagemaker-featurestore-runtime",
    "sagemaker-gateway-runtime",
    "sagemaker-geospatial",
    "sagemaker-inference-router-runtime",
    "sagemaker-metrics",
    "sagemaker-runtime",
    "sagemakerjobruntime",
    "sagemakertrainingsessionruntime",
    "savingsplans",
    "scheduler",
    "schemas",
    "sdb",
    "secretsmanager",
    "security-ir",
    "securityagent",
    "securityhub",
    "securitylake",
    "serverlessrepo",
    "service-quotas",
    "servicecatalog",
    "servicecatalog-appregistry",
    "servicediscovery",
    "ses",
    "sesv2",
    "shield",
    "signer",
    "signer-data",
    "signin",
    "simpledbv2",
    "snow-device-management",
    "snowball",
    "sns",
    "socialmessaging",
    "sqs",
    "ssm",
    "ssm-contacts",
    "ssm-guiconnect",
    "ssm-incidents",
    "ssm-quicksetup",
    "ssm-sap",
    "sso",
    "sso-admin",
    "sso-oidc",
    "startups",
    "stepfunctions",
    "storagegateway",
    "sts",
    "supplychain",
    "support",
    "support-app",
    "supportauthz",
    "sustainability",
    "swf",
    "synthetics",
    "taxsettings",
    "textract",
    "timestream-influxdb",
    "timestream-query",
    "timestream-write",
    "transcribe",
    "transfer",
    "translate",
    "trustedadvisor",
    "uxc",
    "verifiedpermissions",
    "voice-id",
    "vpc-lattice",
    "waf",
    "waf-regional",
    "wafv2",
    "wellarchitected",
    "wickr",
    "wisdom",
    "workdocs",
    "workmail",
    "workmailmessageflow",
    "workspaces",
    "workspaces-instances",
    "workspaces-thin-client",
    "workspaces-web",
    "xray",
]
ResourceServiceName = Literal[
    "cloudformation", "cloudwatch", "dynamodb", "ec2", "glacier", "iam", "s3", "sns", "sqs"
]
PaginatorName = Literal[
    "get_metric_data",
    "list_agent_statuses",
    "list_analytics_dashboards",
    "list_analytics_widgets",
    "list_approved_origins",
    "list_attached_files_configurations",
    "list_authentication_profiles",
    "list_bots",
    "list_child_hours_of_operations",
    "list_contact_evaluations",
    "list_contact_flow_aliases",
    "list_contact_flow_module_aliases",
    "list_contact_flow_module_versions",
    "list_contact_flow_modules",
    "list_contact_flow_versions",
    "list_contact_flows",
    "list_contact_references",
    "list_data_table_attributes",
    "list_data_table_primary_values",
    "list_data_table_values",
    "list_data_tables",
    "list_default_vocabularies",
    "list_entity_security_profiles",
    "list_evaluation_form_ai_versions",
    "list_evaluation_form_versions",
    "list_evaluation_forms",
    "list_extraction_definitions",
    "list_flow_associations",
    "list_hours_of_operation_overrides",
    "list_hours_of_operations",
    "list_instance_attributes",
    "list_instance_storage_configs",
    "list_instances",
    "list_integration_associations",
    "list_lambda_functions",
    "list_lex_bots",
    "list_metrics",
    "list_phone_numbers",
    "list_phone_numbers_v2",
    "list_predefined_attributes",
    "list_prompts",
    "list_queue_quick_connects",
    "list_queues",
    "list_quick_connects",
    "list_replication_findings",
    "list_routing_profile_manual_assignment_queues",
    "list_routing_profile_queues",
    "list_routing_profiles",
    "list_rules",
    "list_security_keys",
    "list_security_profile_ai_agents",
    "list_security_profile_applications",
    "list_security_profile_flow_modules",
    "list_security_profile_permissions",
    "list_security_profiles",
    "list_task_templates",
    "list_test_cases",
    "list_traffic_distribution_group_users",
    "list_traffic_distribution_groups",
    "list_use_cases",
    "list_user_hierarchy_groups",
    "list_user_proficiencies",
    "list_users",
    "list_view_versions",
    "list_views",
    "list_workspace_pages",
    "list_workspaces",
    "search_agent_statuses",
    "search_analytics_dashboards",
    "search_analytics_widgets",
    "search_available_phone_numbers",
    "search_contact_flow_modules",
    "search_contact_flows",
    "search_contacts",
    "search_data_tables",
    "search_hours_of_operation_overrides",
    "search_hours_of_operations",
    "search_metrics",
    "search_predefined_attributes",
    "search_prompts",
    "search_queues",
    "search_quick_connects",
    "search_resource_tags",
    "search_routing_profiles",
    "search_rules",
    "search_security_profiles",
    "search_task_templates",
    "search_test_cases",
    "search_user_hierarchy_groups",
    "search_users",
    "search_views",
    "search_vocabularies",
    "search_workspace_associations",
    "search_workspaces",
]
RegionName = Literal[
    "af-south-1",
    "ap-northeast-1",
    "ap-northeast-2",
    "ap-southeast-1",
    "ap-southeast-2",
    "ca-central-1",
    "eu-central-1",
    "eu-west-2",
    "us-east-1",
    "us-west-2",
]
