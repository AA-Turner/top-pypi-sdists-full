"""
Type annotations for cloudwatch service type definitions.

[Documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_cloudwatch/type_defs/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from types_aiobotocore_cloudwatch.type_defs import AlarmTagsPropagationOutputTypeDef

    data: AlarmTagsPropagationOutputTypeDef = ...
    ```
"""

from __future__ import annotations

import sys
from collections.abc import Mapping, Sequence
from datetime import datetime
from typing import Any, Union

from .literals import (
    ActionsSuppressedByType,
    AlarmMuteRuleStatusType,
    AlarmTypeType,
    AnomalyDetectorAdaptationSpeedType,
    AnomalyDetectorOutlierFilteringStrengthType,
    AnomalyDetectorStateValueType,
    AnomalyDetectorTypeType,
    ComparisonOperatorType,
    EvaluationStateType,
    HistoryItemTypeType,
    MetricStreamOutputFormatType,
    OTelEnrichmentStatusType,
    QueryTypeType,
    ScanByType,
    StandardUnitType,
    StateValueType,
    StatisticType,
    StatusCodeType,
)

if sys.version_info >= (3, 12):
    from typing import Literal, NotRequired, TypedDict
else:
    from typing_extensions import Literal, NotRequired, TypedDict


__all__ = (
    "ActionConfigurationOutputTypeDef",
    "ActionConfigurationTypeDef",
    "ActionConfigurationUnionTypeDef",
    "AlarmContributorTypeDef",
    "AlarmHistoryItemTypeDef",
    "AlarmMuteRuleSummaryTypeDef",
    "AlarmPromQLCriteriaTypeDef",
    "AlarmTagsPropagationOutputTypeDef",
    "AlarmTagsPropagationTypeDef",
    "AnomalyDetectorConfigurationOutputTypeDef",
    "AnomalyDetectorConfigurationTypeDef",
    "AnomalyDetectorConfigurationUnionTypeDef",
    "AnomalyDetectorTypeDef",
    "AssociateDatasetKmsKeyInputTypeDef",
    "CloudwatchEventDetailConfigurationTypeDef",
    "CloudwatchEventDetailTypeDef",
    "CloudwatchEventMetricStatsMetricTypeDef",
    "CloudwatchEventMetricStatsTypeDef",
    "CloudwatchEventMetricTypeDef",
    "CloudwatchEventStateTypeDef",
    "CloudwatchEventTypeDef",
    "CompositeAlarmTypeDef",
    "CreateResourceMetricsConfigurationInputTypeDef",
    "CreateResourceMetricsConfigurationOutputTypeDef",
    "DashboardEntryTypeDef",
    "DashboardValidationMessageTypeDef",
    "DatapointTypeDef",
    "DeleteAlarmMuteRuleInputTypeDef",
    "DeleteAlarmsInputTypeDef",
    "DeleteAnomalyDetectorInputTypeDef",
    "DeleteDashboardsInputTypeDef",
    "DeleteInsightRulesInputTypeDef",
    "DeleteInsightRulesOutputTypeDef",
    "DeleteMetricDataQueryDefinitionInputTypeDef",
    "DeleteMetricStreamInputTypeDef",
    "DeleteResourceMetricsConfigurationInputTypeDef",
    "DescribeAlarmContributorsInputTypeDef",
    "DescribeAlarmContributorsOutputTypeDef",
    "DescribeAlarmHistoryInputAlarmDescribeHistoryTypeDef",
    "DescribeAlarmHistoryInputPaginateTypeDef",
    "DescribeAlarmHistoryInputTypeDef",
    "DescribeAlarmHistoryOutputTypeDef",
    "DescribeAlarmsForMetricInputTypeDef",
    "DescribeAlarmsForMetricOutputTypeDef",
    "DescribeAlarmsInputPaginateTypeDef",
    "DescribeAlarmsInputTypeDef",
    "DescribeAlarmsInputWaitExtraExtraTypeDef",
    "DescribeAlarmsInputWaitExtraTypeDef",
    "DescribeAlarmsInputWaitTypeDef",
    "DescribeAlarmsOutputTypeDef",
    "DescribeAnomalyDetectorsInputPaginateTypeDef",
    "DescribeAnomalyDetectorsInputTypeDef",
    "DescribeAnomalyDetectorsOutputTypeDef",
    "DescribeInsightRulesInputTypeDef",
    "DescribeInsightRulesOutputTypeDef",
    "DimensionFilterTypeDef",
    "DimensionTypeDef",
    "DisableAlarmActionsInputTypeDef",
    "DisableInsightRulesInputTypeDef",
    "DisableInsightRulesOutputTypeDef",
    "DisassociateDatasetKmsKeyInputTypeDef",
    "EmptyResponseMetadataTypeDef",
    "EnableAlarmActionsInputTypeDef",
    "EnableInsightRulesInputTypeDef",
    "EnableInsightRulesOutputTypeDef",
    "EntityMetricDataTypeDef",
    "EntityTypeDef",
    "EvaluationCriteriaTypeDef",
    "EvaluationWindowOutputTypeDef",
    "EvaluationWindowTypeDef",
    "EvaluationWindowUnionTypeDef",
    "GetAlarmMuteRuleInputTypeDef",
    "GetAlarmMuteRuleInputWaitTypeDef",
    "GetAlarmMuteRuleOutputTypeDef",
    "GetDashboardInputTypeDef",
    "GetDashboardOutputTypeDef",
    "GetDatasetInputTypeDef",
    "GetDatasetOutputTypeDef",
    "GetInsightRuleReportInputTypeDef",
    "GetInsightRuleReportOutputTypeDef",
    "GetMetricDataInputPaginateTypeDef",
    "GetMetricDataInputTypeDef",
    "GetMetricDataOutputTypeDef",
    "GetMetricDataQueryDefinitionInputTypeDef",
    "GetMetricDataQueryDefinitionOutputTypeDef",
    "GetMetricStatisticsInputMetricGetStatisticsTypeDef",
    "GetMetricStatisticsInputTypeDef",
    "GetMetricStatisticsOutputTypeDef",
    "GetMetricStreamInputTypeDef",
    "GetMetricStreamOutputTypeDef",
    "GetMetricWidgetImageInputTypeDef",
    "GetMetricWidgetImageOutputTypeDef",
    "GetOTelEnrichmentOutputTypeDef",
    "GetResourceMetricsConfigurationInputTypeDef",
    "GetResourceMetricsConfigurationOutputTypeDef",
    "InsightRuleContributorDatapointTypeDef",
    "InsightRuleContributorTypeDef",
    "InsightRuleMetricDatapointTypeDef",
    "InsightRuleTypeDef",
    "LabelOptionsTypeDef",
    "ListAlarmMuteRulesInputPaginateTypeDef",
    "ListAlarmMuteRulesInputTypeDef",
    "ListAlarmMuteRulesOutputTypeDef",
    "ListDashboardsInputPaginateTypeDef",
    "ListDashboardsInputTypeDef",
    "ListDashboardsOutputTypeDef",
    "ListManagedInsightRulesInputTypeDef",
    "ListManagedInsightRulesOutputTypeDef",
    "ListMetricDataQueryDefinitionsInputPaginateTypeDef",
    "ListMetricDataQueryDefinitionsInputTypeDef",
    "ListMetricDataQueryDefinitionsOutputTypeDef",
    "ListMetricStreamsInputTypeDef",
    "ListMetricStreamsOutputTypeDef",
    "ListMetricsInputPaginateTypeDef",
    "ListMetricsInputTypeDef",
    "ListMetricsOutputTypeDef",
    "ListTagsForResourceInputTypeDef",
    "ListTagsForResourceOutputTypeDef",
    "LogAlarmTypeDef",
    "ManagedRuleDescriptionTypeDef",
    "ManagedRuleStateTypeDef",
    "ManagedRuleTypeDef",
    "MessageDataTypeDef",
    "MetricAlarmTypeDef",
    "MetricCharacteristicsTypeDef",
    "MetricDataQueryAlarmTypeDef",
    "MetricDataQueryDefinitionSummaryTypeDef",
    "MetricDataQueryOutputTypeDef",
    "MetricDataQueryTypeDef",
    "MetricDataQueryUnionTypeDef",
    "MetricDataResultTypeDef",
    "MetricDatumTypeDef",
    "MetricMathAnomalyDetectorOutputTypeDef",
    "MetricMathAnomalyDetectorTypeDef",
    "MetricMathAnomalyDetectorUnionTypeDef",
    "MetricOutputTypeDef",
    "MetricStatAlarmTypeDef",
    "MetricStatOutputTypeDef",
    "MetricStatTypeDef",
    "MetricStatUnionTypeDef",
    "MetricStreamEntryTypeDef",
    "MetricStreamFilterOutputTypeDef",
    "MetricStreamFilterTypeDef",
    "MetricStreamFilterUnionTypeDef",
    "MetricStreamStatisticsConfigurationOutputTypeDef",
    "MetricStreamStatisticsConfigurationTypeDef",
    "MetricStreamStatisticsConfigurationUnionTypeDef",
    "MetricStreamStatisticsMetricTypeDef",
    "MetricTypeDef",
    "MetricUnionTypeDef",
    "MuteTargetsOutputTypeDef",
    "MuteTargetsTypeDef",
    "MuteTargetsUnionTypeDef",
    "OTelEnrichmentMetricSelectorOutputTypeDef",
    "OTelEnrichmentMetricSelectorTypeDef",
    "OTelEnrichmentMetricSelectorUnionTypeDef",
    "PaginatorConfigTypeDef",
    "PartialFailureTypeDef",
    "PutAlarmMuteRuleInputTypeDef",
    "PutAnomalyDetectorInputTypeDef",
    "PutAnomalyDetectorOutputTypeDef",
    "PutCompositeAlarmInputTypeDef",
    "PutDashboardInputTypeDef",
    "PutDashboardOutputTypeDef",
    "PutInsightRuleInputTypeDef",
    "PutLogAlarmInputTypeDef",
    "PutManagedInsightRulesInputTypeDef",
    "PutManagedInsightRulesOutputTypeDef",
    "PutMetricAlarmInputMetricPutAlarmTypeDef",
    "PutMetricAlarmInputTypeDef",
    "PutMetricDataInputMetricPutDataTypeDef",
    "PutMetricDataInputTypeDef",
    "PutMetricDataQueryDefinitionInputTypeDef",
    "PutMetricDataQueryDefinitionOutputTypeDef",
    "PutMetricStreamInputTypeDef",
    "PutMetricStreamOutputTypeDef",
    "RangeOutputTypeDef",
    "RangeTypeDef",
    "ResourceMetricSelectionOutputTypeDef",
    "ResourceMetricSelectionTypeDef",
    "ResourceMetricSelectionUnionTypeDef",
    "ResourceMetricsConfigurationTypeDef",
    "ResponseMetadataTypeDef",
    "RuleTypeDef",
    "ScheduleConfigurationTypeDef",
    "ScheduleTypeDef",
    "ScheduledQueryConfigurationOutputTypeDef",
    "ScheduledQueryConfigurationTypeDef",
    "ScheduledQueryConfigurationUnionTypeDef",
    "SetAlarmStateInputAlarmSetStateTypeDef",
    "SetAlarmStateInputTypeDef",
    "SingleMetricAnomalyDetectorOutputTypeDef",
    "SingleMetricAnomalyDetectorTypeDef",
    "SingleMetricAnomalyDetectorUnionTypeDef",
    "StartMetricStreamsInputTypeDef",
    "StartOTelEnrichmentInputTypeDef",
    "StartOTelEnrichmentOutputTypeDef",
    "StatisticSetTypeDef",
    "StopMetricStreamsInputTypeDef",
    "TagResourceInputTypeDef",
    "TagTypeDef",
    "TimestampTypeDef",
    "UntagResourceInputTypeDef",
    "UpdateOTelEnrichmentInputTypeDef",
    "UpdateOTelEnrichmentOutputTypeDef",
    "UpdateResourceMetricsConfigurationInputTypeDef",
    "UpdateResourceMetricsConfigurationOutputTypeDef",
    "WaiterConfigTypeDef",
    "WallClockWindowTypeDef",
    "WarmUpConfigurationTypeDef",
)


class AlarmTagsPropagationOutputTypeDef(TypedDict):
    Enabled: bool
    IncludedTagKeys: NotRequired[list[str]]
    ExcludedTagKeys: NotRequired[list[str]]


class AlarmTagsPropagationTypeDef(TypedDict):
    Enabled: bool
    IncludedTagKeys: NotRequired[Sequence[str]]
    ExcludedTagKeys: NotRequired[Sequence[str]]


class AlarmContributorTypeDef(TypedDict):
    ContributorId: str
    ContributorAttributes: dict[str, str]
    StateReason: str
    StateTransitionedTimestamp: NotRequired[datetime]


class AlarmHistoryItemTypeDef(TypedDict):
    AlarmName: NotRequired[str]
    AlarmContributorId: NotRequired[str]
    AlarmType: NotRequired[AlarmTypeType]
    Timestamp: NotRequired[datetime]
    HistoryItemType: NotRequired[HistoryItemTypeType]
    HistorySummary: NotRequired[str]
    HistoryData: NotRequired[str]
    AlarmContributorAttributes: NotRequired[dict[str, str]]


class AlarmMuteRuleSummaryTypeDef(TypedDict):
    AlarmMuteRuleArn: NotRequired[str]
    ExpireDate: NotRequired[datetime]
    Status: NotRequired[AlarmMuteRuleStatusType]
    MuteType: NotRequired[str]
    LastUpdatedTimestamp: NotRequired[datetime]


class AlarmPromQLCriteriaTypeDef(TypedDict):
    Query: str
    PendingPeriod: NotRequired[int]
    RecoveryPeriod: NotRequired[int]


class RangeOutputTypeDef(TypedDict):
    StartTime: datetime
    EndTime: datetime


class DimensionTypeDef(TypedDict):
    Name: str
    Value: str


class MetricCharacteristicsTypeDef(TypedDict):
    PeriodicSpikes: NotRequired[bool]


class AssociateDatasetKmsKeyInputTypeDef(TypedDict):
    DatasetIdentifier: str
    KmsKeyArn: str


class CloudwatchEventStateTypeDef(TypedDict):
    timestamp: str
    value: str
    reason: NotRequired[str]
    reasonData: NotRequired[str]
    actionsSuppressedBy: NotRequired[str]
    actionsSuppressedReason: NotRequired[str]


class CloudwatchEventMetricStatsMetricTypeDef(TypedDict):
    metricName: str
    namespace: str
    dimensions: dict[str, str]


class ResponseMetadataTypeDef(TypedDict):
    RequestId: str
    HTTPStatusCode: int
    HTTPHeaders: dict[str, str]
    RetryAttempts: int
    HostId: NotRequired[str]


class DashboardEntryTypeDef(TypedDict):
    DashboardName: NotRequired[str]
    DashboardArn: NotRequired[str]
    LastModified: NotRequired[datetime]
    Size: NotRequired[int]


class DashboardValidationMessageTypeDef(TypedDict):
    DataPath: NotRequired[str]
    Message: NotRequired[str]


class DatapointTypeDef(TypedDict):
    Timestamp: NotRequired[datetime]
    SampleCount: NotRequired[float]
    Average: NotRequired[float]
    Sum: NotRequired[float]
    Minimum: NotRequired[float]
    Maximum: NotRequired[float]
    Unit: NotRequired[StandardUnitType]
    ExtendedStatistics: NotRequired[dict[str, float]]


class DeleteAlarmMuteRuleInputTypeDef(TypedDict):
    AlarmMuteRuleName: str


class DeleteAlarmsInputTypeDef(TypedDict):
    AlarmNames: Sequence[str]


class DeleteDashboardsInputTypeDef(TypedDict):
    DashboardNames: Sequence[str]


class DeleteInsightRulesInputTypeDef(TypedDict):
    RuleNames: Sequence[str]


class PartialFailureTypeDef(TypedDict):
    FailureResource: NotRequired[str]
    ExceptionType: NotRequired[str]
    FailureCode: NotRequired[str]
    FailureDescription: NotRequired[str]


class DeleteMetricDataQueryDefinitionInputTypeDef(TypedDict):
    Id: str


class DeleteMetricStreamInputTypeDef(TypedDict):
    Name: str


class DeleteResourceMetricsConfigurationInputTypeDef(TypedDict):
    ResourceArn: str


class DescribeAlarmContributorsInputTypeDef(TypedDict):
    AlarmName: str
    NextToken: NotRequired[str]


TimestampTypeDef = Union[datetime, str]


class PaginatorConfigTypeDef(TypedDict):
    MaxItems: NotRequired[int]
    PageSize: NotRequired[int]
    StartingToken: NotRequired[str]


class DescribeAlarmsInputTypeDef(TypedDict):
    AlarmNames: NotRequired[Sequence[str]]
    AlarmNamePrefix: NotRequired[str]
    AlarmTypes: NotRequired[Sequence[AlarmTypeType]]
    ChildrenOfAlarmName: NotRequired[str]
    ParentsOfAlarmName: NotRequired[str]
    StateValue: NotRequired[StateValueType]
    ActionPrefix: NotRequired[str]
    MaxRecords: NotRequired[int]
    NextToken: NotRequired[str]


class WaiterConfigTypeDef(TypedDict):
    Delay: NotRequired[int]
    MaxAttempts: NotRequired[int]


class DescribeInsightRulesInputTypeDef(TypedDict):
    NextToken: NotRequired[str]
    MaxResults: NotRequired[int]


class InsightRuleTypeDef(TypedDict):
    Name: str
    State: str
    Schema: str
    Definition: str
    ManagedRule: NotRequired[bool]
    ApplyOnTransformedLogs: NotRequired[bool]


class DimensionFilterTypeDef(TypedDict):
    Name: str
    Value: NotRequired[str]


class DisableAlarmActionsInputTypeDef(TypedDict):
    AlarmNames: Sequence[str]


class DisableInsightRulesInputTypeDef(TypedDict):
    RuleNames: Sequence[str]


class DisassociateDatasetKmsKeyInputTypeDef(TypedDict):
    DatasetIdentifier: str


class EnableAlarmActionsInputTypeDef(TypedDict):
    AlarmNames: Sequence[str]


class EnableInsightRulesInputTypeDef(TypedDict):
    RuleNames: Sequence[str]


class EntityTypeDef(TypedDict):
    KeyAttributes: NotRequired[Mapping[str, str]]
    Attributes: NotRequired[Mapping[str, str]]


class WallClockWindowTypeDef(TypedDict):
    Timezone: NotRequired[str]


class GetAlarmMuteRuleInputTypeDef(TypedDict):
    AlarmMuteRuleName: str


class MuteTargetsOutputTypeDef(TypedDict):
    AlarmNames: list[str]


class GetDashboardInputTypeDef(TypedDict):
    DashboardName: str


class GetDatasetInputTypeDef(TypedDict):
    DatasetIdentifier: str


class InsightRuleMetricDatapointTypeDef(TypedDict):
    Timestamp: datetime
    UniqueContributors: NotRequired[float]
    MaxContributorValue: NotRequired[float]
    SampleCount: NotRequired[float]
    Average: NotRequired[float]
    Sum: NotRequired[float]
    Minimum: NotRequired[float]
    Maximum: NotRequired[float]


class LabelOptionsTypeDef(TypedDict):
    Timezone: NotRequired[str]


class MessageDataTypeDef(TypedDict):
    Code: NotRequired[str]
    Value: NotRequired[str]


class GetMetricDataQueryDefinitionInputTypeDef(TypedDict):
    Id: str


class GetMetricStreamInputTypeDef(TypedDict):
    Name: str


class MetricStreamFilterOutputTypeDef(TypedDict):
    Namespace: NotRequired[str]
    MetricNames: NotRequired[list[str]]


class GetMetricWidgetImageInputTypeDef(TypedDict):
    MetricWidget: str
    OutputFormat: NotRequired[str]


class OTelEnrichmentMetricSelectorOutputTypeDef(TypedDict):
    Namespace: str
    MetricNames: NotRequired[list[str]]


class GetResourceMetricsConfigurationInputTypeDef(TypedDict):
    ResourceArn: str


class InsightRuleContributorDatapointTypeDef(TypedDict):
    Timestamp: datetime
    ApproximateValue: float


class ListAlarmMuteRulesInputTypeDef(TypedDict):
    AlarmName: NotRequired[str]
    Statuses: NotRequired[Sequence[AlarmMuteRuleStatusType]]
    MaxRecords: NotRequired[int]
    NextToken: NotRequired[str]


class ListDashboardsInputTypeDef(TypedDict):
    DashboardNamePrefix: NotRequired[str]
    NextToken: NotRequired[str]


class ListManagedInsightRulesInputTypeDef(TypedDict):
    ResourceARN: str
    NextToken: NotRequired[str]
    MaxResults: NotRequired[int]


class ListMetricDataQueryDefinitionsInputTypeDef(TypedDict):
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


MetricDataQueryDefinitionSummaryTypeDef = TypedDict(
    "MetricDataQueryDefinitionSummaryTypeDef",
    {
        "Id": str,
        "Path": str,
        "Type": QueryTypeType,
        "UpdatedAt": NotRequired[datetime],
    },
)


class ListMetricStreamsInputTypeDef(TypedDict):
    NextToken: NotRequired[str]
    MaxResults: NotRequired[int]


class MetricStreamEntryTypeDef(TypedDict):
    Arn: NotRequired[str]
    CreationDate: NotRequired[datetime]
    LastUpdateDate: NotRequired[datetime]
    Name: NotRequired[str]
    FirehoseArn: NotRequired[str]
    State: NotRequired[str]
    OutputFormat: NotRequired[MetricStreamOutputFormatType]


class ListTagsForResourceInputTypeDef(TypedDict):
    ResourceARN: str


class TagTypeDef(TypedDict):
    Key: str
    Value: str


class WarmUpConfigurationTypeDef(TypedDict):
    WarmUpPeriodDurationInMinutes: int
    OnlyStartEvaluatingAfterWarmUpPeriodEnds: NotRequired[bool]


class ManagedRuleStateTypeDef(TypedDict):
    RuleName: str
    State: str


class StatisticSetTypeDef(TypedDict):
    SampleCount: float
    Sum: float
    Minimum: float
    Maximum: float


class MetricStreamFilterTypeDef(TypedDict):
    Namespace: NotRequired[str]
    MetricNames: NotRequired[Sequence[str]]


class MetricStreamStatisticsMetricTypeDef(TypedDict):
    Namespace: str
    MetricName: str


class MuteTargetsTypeDef(TypedDict):
    AlarmNames: Sequence[str]


class OTelEnrichmentMetricSelectorTypeDef(TypedDict):
    Namespace: str
    MetricNames: NotRequired[Sequence[str]]


class ResourceMetricSelectionOutputTypeDef(TypedDict):
    IncludeMetrics: list[str]


class ResourceMetricSelectionTypeDef(TypedDict):
    IncludeMetrics: Sequence[str]


class ScheduleTypeDef(TypedDict):
    Expression: str
    Duration: str
    Timezone: NotRequired[str]


class ScheduleConfigurationTypeDef(TypedDict):
    ScheduleExpression: str
    StartTimeOffset: int
    EndTimeOffset: NotRequired[int]


class SetAlarmStateInputAlarmSetStateTypeDef(TypedDict):
    StateValue: StateValueType
    StateReason: str
    StateReasonData: NotRequired[str]


class SetAlarmStateInputTypeDef(TypedDict):
    AlarmName: str
    StateValue: StateValueType
    StateReason: str
    StateReasonData: NotRequired[str]


class StartMetricStreamsInputTypeDef(TypedDict):
    Names: Sequence[str]


class StopMetricStreamsInputTypeDef(TypedDict):
    Names: Sequence[str]


class UntagResourceInputTypeDef(TypedDict):
    ResourceARN: str
    TagKeys: Sequence[str]


class ActionConfigurationOutputTypeDef(TypedDict):
    AlarmTagsPropagation: NotRequired[AlarmTagsPropagationOutputTypeDef]


class ActionConfigurationTypeDef(TypedDict):
    AlarmTagsPropagation: NotRequired[AlarmTagsPropagationTypeDef]


class EvaluationCriteriaTypeDef(TypedDict):
    PromQLCriteria: NotRequired[AlarmPromQLCriteriaTypeDef]


class AnomalyDetectorConfigurationOutputTypeDef(TypedDict):
    ExcludedTimeRanges: NotRequired[list[RangeOutputTypeDef]]
    MetricTimezone: NotRequired[str]
    AdaptationSpeed: NotRequired[AnomalyDetectorAdaptationSpeedType]
    OutlierFilteringStrength: NotRequired[AnomalyDetectorOutlierFilteringStrengthType]


class DescribeAlarmsForMetricInputTypeDef(TypedDict):
    MetricName: str
    Namespace: str
    Statistic: NotRequired[StatisticType]
    ExtendedStatistic: NotRequired[str]
    Dimensions: NotRequired[Sequence[DimensionTypeDef]]
    Period: NotRequired[int]
    Unit: NotRequired[StandardUnitType]


class DescribeAnomalyDetectorsInputTypeDef(TypedDict):
    AnomalyDetectorIds: NotRequired[Sequence[str]]
    NextToken: NotRequired[str]
    MaxResults: NotRequired[int]
    Namespace: NotRequired[str]
    MetricName: NotRequired[str]
    Dimensions: NotRequired[Sequence[DimensionTypeDef]]
    AnomalyDetectorTypes: NotRequired[Sequence[AnomalyDetectorTypeType]]


class MetricOutputTypeDef(TypedDict):
    Namespace: NotRequired[str]
    MetricName: NotRequired[str]
    Dimensions: NotRequired[list[DimensionTypeDef]]


class MetricTypeDef(TypedDict):
    Namespace: NotRequired[str]
    MetricName: NotRequired[str]
    Dimensions: NotRequired[Sequence[DimensionTypeDef]]


class SingleMetricAnomalyDetectorOutputTypeDef(TypedDict):
    AccountId: NotRequired[str]
    Namespace: NotRequired[str]
    MetricName: NotRequired[str]
    Dimensions: NotRequired[list[DimensionTypeDef]]
    Stat: NotRequired[str]


class SingleMetricAnomalyDetectorTypeDef(TypedDict):
    AccountId: NotRequired[str]
    Namespace: NotRequired[str]
    MetricName: NotRequired[str]
    Dimensions: NotRequired[Sequence[DimensionTypeDef]]
    Stat: NotRequired[str]


class CloudwatchEventMetricStatsTypeDef(TypedDict):
    period: str
    stat: str
    metric: NotRequired[CloudwatchEventMetricStatsMetricTypeDef]


class DescribeAlarmContributorsOutputTypeDef(TypedDict):
    AlarmContributors: list[AlarmContributorTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class DescribeAlarmHistoryOutputTypeDef(TypedDict):
    AlarmHistoryItems: list[AlarmHistoryItemTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class EmptyResponseMetadataTypeDef(TypedDict):
    ResponseMetadata: ResponseMetadataTypeDef


class GetDashboardOutputTypeDef(TypedDict):
    DashboardArn: str
    DashboardBody: str
    DashboardName: str
    ResponseMetadata: ResponseMetadataTypeDef


class GetDatasetOutputTypeDef(TypedDict):
    DatasetId: str
    Arn: str
    KmsKeyArn: str
    ResponseMetadata: ResponseMetadataTypeDef


GetMetricDataQueryDefinitionOutputTypeDef = TypedDict(
    "GetMetricDataQueryDefinitionOutputTypeDef",
    {
        "Id": str,
        "Arn": str,
        "Path": str,
        "Expression": str,
        "Type": QueryTypeType,
        "CreatedAt": datetime,
        "UpdatedAt": datetime,
        "ResponseMetadata": ResponseMetadataTypeDef,
    },
)


class GetMetricWidgetImageOutputTypeDef(TypedDict):
    MetricWidgetImage: bytes
    ResponseMetadata: ResponseMetadataTypeDef


class ListAlarmMuteRulesOutputTypeDef(TypedDict):
    AlarmMuteRuleSummaries: list[AlarmMuteRuleSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class PutAnomalyDetectorOutputTypeDef(TypedDict):
    AnomalyDetectorId: str
    ResponseMetadata: ResponseMetadataTypeDef


PutMetricDataQueryDefinitionOutputTypeDef = TypedDict(
    "PutMetricDataQueryDefinitionOutputTypeDef",
    {
        "Id": str,
        "Arn": str,
        "Path": str,
        "Expression": str,
        "Type": QueryTypeType,
        "CreatedAt": datetime,
        "UpdatedAt": datetime,
        "ResponseMetadata": ResponseMetadataTypeDef,
    },
)


class PutMetricStreamOutputTypeDef(TypedDict):
    Arn: str
    ResponseMetadata: ResponseMetadataTypeDef


class ListDashboardsOutputTypeDef(TypedDict):
    DashboardEntries: list[DashboardEntryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class PutDashboardOutputTypeDef(TypedDict):
    DashboardValidationMessages: list[DashboardValidationMessageTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class GetMetricStatisticsOutputTypeDef(TypedDict):
    Label: str
    Datapoints: list[DatapointTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class DeleteInsightRulesOutputTypeDef(TypedDict):
    Failures: list[PartialFailureTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class DisableInsightRulesOutputTypeDef(TypedDict):
    Failures: list[PartialFailureTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class EnableInsightRulesOutputTypeDef(TypedDict):
    Failures: list[PartialFailureTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class PutManagedInsightRulesOutputTypeDef(TypedDict):
    Failures: list[PartialFailureTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class DescribeAlarmHistoryInputAlarmDescribeHistoryTypeDef(TypedDict):
    AlarmContributorId: NotRequired[str]
    AlarmTypes: NotRequired[Sequence[AlarmTypeType]]
    HistoryItemType: NotRequired[HistoryItemTypeType]
    StartDate: NotRequired[TimestampTypeDef]
    EndDate: NotRequired[TimestampTypeDef]
    MaxRecords: NotRequired[int]
    NextToken: NotRequired[str]
    ScanBy: NotRequired[ScanByType]


class DescribeAlarmHistoryInputTypeDef(TypedDict):
    AlarmName: NotRequired[str]
    AlarmContributorId: NotRequired[str]
    AlarmTypes: NotRequired[Sequence[AlarmTypeType]]
    HistoryItemType: NotRequired[HistoryItemTypeType]
    StartDate: NotRequired[TimestampTypeDef]
    EndDate: NotRequired[TimestampTypeDef]
    MaxRecords: NotRequired[int]
    NextToken: NotRequired[str]
    ScanBy: NotRequired[ScanByType]


class GetInsightRuleReportInputTypeDef(TypedDict):
    RuleName: str
    StartTime: TimestampTypeDef
    EndTime: TimestampTypeDef
    Period: int
    MaxContributorCount: NotRequired[int]
    Metrics: NotRequired[Sequence[str]]
    OrderBy: NotRequired[str]


class GetMetricStatisticsInputMetricGetStatisticsTypeDef(TypedDict):
    StartTime: TimestampTypeDef
    EndTime: TimestampTypeDef
    Period: int
    Dimensions: NotRequired[Sequence[DimensionTypeDef]]
    Statistics: NotRequired[Sequence[StatisticType]]
    ExtendedStatistics: NotRequired[Sequence[str]]
    Unit: NotRequired[StandardUnitType]


class GetMetricStatisticsInputTypeDef(TypedDict):
    Namespace: str
    MetricName: str
    StartTime: TimestampTypeDef
    EndTime: TimestampTypeDef
    Period: int
    Dimensions: NotRequired[Sequence[DimensionTypeDef]]
    Statistics: NotRequired[Sequence[StatisticType]]
    ExtendedStatistics: NotRequired[Sequence[str]]
    Unit: NotRequired[StandardUnitType]


class RangeTypeDef(TypedDict):
    StartTime: TimestampTypeDef
    EndTime: TimestampTypeDef


class DescribeAlarmHistoryInputPaginateTypeDef(TypedDict):
    AlarmName: NotRequired[str]
    AlarmContributorId: NotRequired[str]
    AlarmTypes: NotRequired[Sequence[AlarmTypeType]]
    HistoryItemType: NotRequired[HistoryItemTypeType]
    StartDate: NotRequired[TimestampTypeDef]
    EndDate: NotRequired[TimestampTypeDef]
    ScanBy: NotRequired[ScanByType]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class DescribeAlarmsInputPaginateTypeDef(TypedDict):
    AlarmNames: NotRequired[Sequence[str]]
    AlarmNamePrefix: NotRequired[str]
    AlarmTypes: NotRequired[Sequence[AlarmTypeType]]
    ChildrenOfAlarmName: NotRequired[str]
    ParentsOfAlarmName: NotRequired[str]
    StateValue: NotRequired[StateValueType]
    ActionPrefix: NotRequired[str]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class DescribeAnomalyDetectorsInputPaginateTypeDef(TypedDict):
    AnomalyDetectorIds: NotRequired[Sequence[str]]
    Namespace: NotRequired[str]
    MetricName: NotRequired[str]
    Dimensions: NotRequired[Sequence[DimensionTypeDef]]
    AnomalyDetectorTypes: NotRequired[Sequence[AnomalyDetectorTypeType]]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListAlarmMuteRulesInputPaginateTypeDef(TypedDict):
    AlarmName: NotRequired[str]
    Statuses: NotRequired[Sequence[AlarmMuteRuleStatusType]]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListDashboardsInputPaginateTypeDef(TypedDict):
    DashboardNamePrefix: NotRequired[str]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListMetricDataQueryDefinitionsInputPaginateTypeDef(TypedDict):
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class DescribeAlarmsInputWaitExtraExtraTypeDef(TypedDict):
    AlarmNames: NotRequired[Sequence[str]]
    AlarmNamePrefix: NotRequired[str]
    AlarmTypes: NotRequired[Sequence[AlarmTypeType]]
    ChildrenOfAlarmName: NotRequired[str]
    ParentsOfAlarmName: NotRequired[str]
    StateValue: NotRequired[StateValueType]
    ActionPrefix: NotRequired[str]
    MaxRecords: NotRequired[int]
    NextToken: NotRequired[str]
    WaiterConfig: NotRequired[WaiterConfigTypeDef]


class DescribeAlarmsInputWaitExtraTypeDef(TypedDict):
    AlarmNames: NotRequired[Sequence[str]]
    AlarmNamePrefix: NotRequired[str]
    AlarmTypes: NotRequired[Sequence[AlarmTypeType]]
    ChildrenOfAlarmName: NotRequired[str]
    ParentsOfAlarmName: NotRequired[str]
    StateValue: NotRequired[StateValueType]
    ActionPrefix: NotRequired[str]
    MaxRecords: NotRequired[int]
    NextToken: NotRequired[str]
    WaiterConfig: NotRequired[WaiterConfigTypeDef]


class DescribeAlarmsInputWaitTypeDef(TypedDict):
    AlarmNames: NotRequired[Sequence[str]]
    AlarmNamePrefix: NotRequired[str]
    AlarmTypes: NotRequired[Sequence[AlarmTypeType]]
    ChildrenOfAlarmName: NotRequired[str]
    ParentsOfAlarmName: NotRequired[str]
    StateValue: NotRequired[StateValueType]
    ActionPrefix: NotRequired[str]
    MaxRecords: NotRequired[int]
    NextToken: NotRequired[str]
    WaiterConfig: NotRequired[WaiterConfigTypeDef]


class GetAlarmMuteRuleInputWaitTypeDef(TypedDict):
    AlarmMuteRuleName: str
    WaiterConfig: NotRequired[WaiterConfigTypeDef]


class DescribeInsightRulesOutputTypeDef(TypedDict):
    InsightRules: list[InsightRuleTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class ListMetricsInputPaginateTypeDef(TypedDict):
    Namespace: NotRequired[str]
    MetricName: NotRequired[str]
    Dimensions: NotRequired[Sequence[DimensionFilterTypeDef]]
    RecentlyActive: NotRequired[Literal["PT3H"]]
    IncludeLinkedAccounts: NotRequired[bool]
    OwningAccount: NotRequired[str]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListMetricsInputTypeDef(TypedDict):
    Namespace: NotRequired[str]
    MetricName: NotRequired[str]
    Dimensions: NotRequired[Sequence[DimensionFilterTypeDef]]
    NextToken: NotRequired[str]
    RecentlyActive: NotRequired[Literal["PT3H"]]
    IncludeLinkedAccounts: NotRequired[bool]
    OwningAccount: NotRequired[str]


class EvaluationWindowOutputTypeDef(TypedDict):
    WallClockWindow: NotRequired[WallClockWindowTypeDef]
    SlidingWindow: NotRequired[dict[str, Any]]


class EvaluationWindowTypeDef(TypedDict):
    WallClockWindow: NotRequired[WallClockWindowTypeDef]
    SlidingWindow: NotRequired[Mapping[str, Any]]


class MetricDataResultTypeDef(TypedDict):
    Id: NotRequired[str]
    Label: NotRequired[str]
    Timestamps: NotRequired[list[datetime]]
    Values: NotRequired[list[float]]
    StatusCode: NotRequired[StatusCodeType]
    Messages: NotRequired[list[MessageDataTypeDef]]


class GetOTelEnrichmentOutputTypeDef(TypedDict):
    Status: OTelEnrichmentStatusType
    IncludeFilters: list[OTelEnrichmentMetricSelectorOutputTypeDef]
    ExcludeFilters: list[OTelEnrichmentMetricSelectorOutputTypeDef]
    CreatedAt: datetime
    UpdatedAt: datetime
    EnableTagEnrichment: bool
    ResponseMetadata: ResponseMetadataTypeDef


class StartOTelEnrichmentOutputTypeDef(TypedDict):
    IncludeFilters: list[OTelEnrichmentMetricSelectorOutputTypeDef]
    ExcludeFilters: list[OTelEnrichmentMetricSelectorOutputTypeDef]
    CreatedAt: datetime
    UpdatedAt: datetime
    EnableTagEnrichment: bool
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateOTelEnrichmentOutputTypeDef(TypedDict):
    IncludeFilters: list[OTelEnrichmentMetricSelectorOutputTypeDef]
    ExcludeFilters: list[OTelEnrichmentMetricSelectorOutputTypeDef]
    CreatedAt: datetime
    UpdatedAt: datetime
    EnableTagEnrichment: bool
    ResponseMetadata: ResponseMetadataTypeDef


class InsightRuleContributorTypeDef(TypedDict):
    Keys: list[str]
    ApproximateAggregateValue: float
    Datapoints: list[InsightRuleContributorDatapointTypeDef]


class ListMetricDataQueryDefinitionsOutputTypeDef(TypedDict):
    Items: list[MetricDataQueryDefinitionSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class ListMetricStreamsOutputTypeDef(TypedDict):
    Entries: list[MetricStreamEntryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class ListTagsForResourceOutputTypeDef(TypedDict):
    Tags: list[TagTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class ManagedRuleTypeDef(TypedDict):
    TemplateName: str
    ResourceARN: str
    Tags: NotRequired[Sequence[TagTypeDef]]


class PutDashboardInputTypeDef(TypedDict):
    DashboardName: str
    DashboardBody: str
    Tags: NotRequired[Sequence[TagTypeDef]]


class PutInsightRuleInputTypeDef(TypedDict):
    RuleName: str
    RuleDefinition: str
    RuleState: NotRequired[str]
    Tags: NotRequired[Sequence[TagTypeDef]]
    ApplyOnTransformedLogs: NotRequired[bool]


PutMetricDataQueryDefinitionInputTypeDef = TypedDict(
    "PutMetricDataQueryDefinitionInputTypeDef",
    {
        "Path": str,
        "Expression": str,
        "Type": QueryTypeType,
        "Id": NotRequired[str],
        "Tags": NotRequired[Sequence[TagTypeDef]],
    },
)


class TagResourceInputTypeDef(TypedDict):
    ResourceARN: str
    Tags: Sequence[TagTypeDef]


class ManagedRuleDescriptionTypeDef(TypedDict):
    TemplateName: NotRequired[str]
    ResourceARN: NotRequired[str]
    RuleState: NotRequired[ManagedRuleStateTypeDef]


class MetricDatumTypeDef(TypedDict):
    MetricName: str
    Dimensions: NotRequired[Sequence[DimensionTypeDef]]
    Timestamp: NotRequired[TimestampTypeDef]
    Value: NotRequired[float]
    StatisticValues: NotRequired[StatisticSetTypeDef]
    Values: NotRequired[Sequence[float]]
    Counts: NotRequired[Sequence[float]]
    Unit: NotRequired[StandardUnitType]
    StorageResolution: NotRequired[int]


MetricStreamFilterUnionTypeDef = Union[MetricStreamFilterTypeDef, MetricStreamFilterOutputTypeDef]


class MetricStreamStatisticsConfigurationOutputTypeDef(TypedDict):
    IncludeMetrics: list[MetricStreamStatisticsMetricTypeDef]
    AdditionalStatistics: list[str]


class MetricStreamStatisticsConfigurationTypeDef(TypedDict):
    IncludeMetrics: Sequence[MetricStreamStatisticsMetricTypeDef]
    AdditionalStatistics: Sequence[str]


MuteTargetsUnionTypeDef = Union[MuteTargetsTypeDef, MuteTargetsOutputTypeDef]
OTelEnrichmentMetricSelectorUnionTypeDef = Union[
    OTelEnrichmentMetricSelectorTypeDef, OTelEnrichmentMetricSelectorOutputTypeDef
]


class ResourceMetricsConfigurationTypeDef(TypedDict):
    ResourceArn: str
    CreatedAt: datetime
    UpdatedAt: datetime
    MetricSelections: NotRequired[list[ResourceMetricSelectionOutputTypeDef]]


ResourceMetricSelectionUnionTypeDef = Union[
    ResourceMetricSelectionTypeDef, ResourceMetricSelectionOutputTypeDef
]


class RuleTypeDef(TypedDict):
    Schedule: ScheduleTypeDef


class ScheduledQueryConfigurationOutputTypeDef(TypedDict):
    QueryString: str
    ScheduledQueryRoleARN: str
    ScheduleConfiguration: ScheduleConfigurationTypeDef
    AggregationExpression: str
    LogGroupIdentifiers: NotRequired[list[str]]
    QueryARN: NotRequired[str]
    Tags: NotRequired[list[TagTypeDef]]


class ScheduledQueryConfigurationTypeDef(TypedDict):
    QueryString: str
    ScheduledQueryRoleARN: str
    ScheduleConfiguration: ScheduleConfigurationTypeDef
    AggregationExpression: str
    LogGroupIdentifiers: NotRequired[Sequence[str]]
    QueryARN: NotRequired[str]
    Tags: NotRequired[Sequence[TagTypeDef]]


class CompositeAlarmTypeDef(TypedDict):
    ActionsEnabled: NotRequired[bool]
    AlarmActions: NotRequired[list[str]]
    AlarmArn: NotRequired[str]
    AlarmConfigurationUpdatedTimestamp: NotRequired[datetime]
    AlarmDescription: NotRequired[str]
    AlarmName: NotRequired[str]
    AlarmRule: NotRequired[str]
    InsufficientDataActions: NotRequired[list[str]]
    OKActions: NotRequired[list[str]]
    StateReason: NotRequired[str]
    StateReasonData: NotRequired[str]
    StateUpdatedTimestamp: NotRequired[datetime]
    StateValue: NotRequired[StateValueType]
    StateTransitionedTimestamp: NotRequired[datetime]
    ActionsSuppressedBy: NotRequired[ActionsSuppressedByType]
    ActionsSuppressedReason: NotRequired[str]
    ActionsSuppressor: NotRequired[str]
    ActionsSuppressorWaitPeriod: NotRequired[int]
    ActionsSuppressorExtensionPeriod: NotRequired[int]
    ActionConfiguration: NotRequired[ActionConfigurationOutputTypeDef]


ActionConfigurationUnionTypeDef = Union[
    ActionConfigurationTypeDef, ActionConfigurationOutputTypeDef
]


class ListMetricsOutputTypeDef(TypedDict):
    Metrics: list[MetricOutputTypeDef]
    OwningAccounts: list[str]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class MetricStatOutputTypeDef(TypedDict):
    Metric: MetricOutputTypeDef
    Period: int
    Stat: str
    Unit: NotRequired[StandardUnitType]


MetricUnionTypeDef = Union[MetricTypeDef, MetricOutputTypeDef]
SingleMetricAnomalyDetectorUnionTypeDef = Union[
    SingleMetricAnomalyDetectorTypeDef, SingleMetricAnomalyDetectorOutputTypeDef
]
CloudwatchEventMetricTypeDef = TypedDict(
    "CloudwatchEventMetricTypeDef",
    {
        "id": str,
        "returnData": bool,
        "metricStat": NotRequired[CloudwatchEventMetricStatsTypeDef],
        "expression": NotRequired[str],
        "label": NotRequired[str],
        "period": NotRequired[int],
    },
)


class AnomalyDetectorConfigurationTypeDef(TypedDict):
    ExcludedTimeRanges: NotRequired[Sequence[RangeTypeDef]]
    MetricTimezone: NotRequired[str]
    AdaptationSpeed: NotRequired[AnomalyDetectorAdaptationSpeedType]
    OutlierFilteringStrength: NotRequired[AnomalyDetectorOutlierFilteringStrengthType]


EvaluationWindowUnionTypeDef = Union[EvaluationWindowTypeDef, EvaluationWindowOutputTypeDef]


class GetMetricDataOutputTypeDef(TypedDict):
    MetricDataResults: list[MetricDataResultTypeDef]
    Messages: list[MessageDataTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class GetInsightRuleReportOutputTypeDef(TypedDict):
    KeyLabels: list[str]
    AggregationStatistic: str
    AggregateValue: float
    ApproximateUniqueCount: int
    Contributors: list[InsightRuleContributorTypeDef]
    MetricDatapoints: list[InsightRuleMetricDatapointTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class PutManagedInsightRulesInputTypeDef(TypedDict):
    ManagedRules: Sequence[ManagedRuleTypeDef]


class ListManagedInsightRulesOutputTypeDef(TypedDict):
    ManagedRules: list[ManagedRuleDescriptionTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class EntityMetricDataTypeDef(TypedDict):
    Entity: NotRequired[EntityTypeDef]
    MetricData: NotRequired[Sequence[MetricDatumTypeDef]]


class GetMetricStreamOutputTypeDef(TypedDict):
    Arn: str
    Name: str
    IncludeFilters: list[MetricStreamFilterOutputTypeDef]
    ExcludeFilters: list[MetricStreamFilterOutputTypeDef]
    FirehoseArn: str
    RoleArn: str
    State: str
    CreationDate: datetime
    LastUpdateDate: datetime
    OutputFormat: MetricStreamOutputFormatType
    StatisticsConfigurations: list[MetricStreamStatisticsConfigurationOutputTypeDef]
    IncludeLinkedAccountsMetrics: bool
    ResponseMetadata: ResponseMetadataTypeDef


MetricStreamStatisticsConfigurationUnionTypeDef = Union[
    MetricStreamStatisticsConfigurationTypeDef, MetricStreamStatisticsConfigurationOutputTypeDef
]


class StartOTelEnrichmentInputTypeDef(TypedDict):
    IncludeFilters: NotRequired[Sequence[OTelEnrichmentMetricSelectorUnionTypeDef]]
    ExcludeFilters: NotRequired[Sequence[OTelEnrichmentMetricSelectorUnionTypeDef]]
    EnableTagEnrichment: NotRequired[bool]


class UpdateOTelEnrichmentInputTypeDef(TypedDict):
    IncludeFilters: NotRequired[Sequence[OTelEnrichmentMetricSelectorUnionTypeDef]]
    ExcludeFilters: NotRequired[Sequence[OTelEnrichmentMetricSelectorUnionTypeDef]]
    EnableTagEnrichment: NotRequired[bool]


class CreateResourceMetricsConfigurationOutputTypeDef(TypedDict):
    ResourceMetricsConfiguration: ResourceMetricsConfigurationTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class GetResourceMetricsConfigurationOutputTypeDef(TypedDict):
    ResourceMetricsConfiguration: ResourceMetricsConfigurationTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateResourceMetricsConfigurationOutputTypeDef(TypedDict):
    ResourceMetricsConfiguration: ResourceMetricsConfigurationTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class CreateResourceMetricsConfigurationInputTypeDef(TypedDict):
    ResourceArn: str
    MetricSelections: NotRequired[Sequence[ResourceMetricSelectionUnionTypeDef]]


class UpdateResourceMetricsConfigurationInputTypeDef(TypedDict):
    ResourceArn: str
    MetricSelections: NotRequired[Sequence[ResourceMetricSelectionUnionTypeDef]]


class GetAlarmMuteRuleOutputTypeDef(TypedDict):
    Name: str
    AlarmMuteRuleArn: str
    Description: str
    Rule: RuleTypeDef
    MuteTargets: MuteTargetsOutputTypeDef
    StartDate: datetime
    ExpireDate: datetime
    Status: AlarmMuteRuleStatusType
    LastUpdatedTimestamp: datetime
    MuteType: str
    ResponseMetadata: ResponseMetadataTypeDef


class PutAlarmMuteRuleInputTypeDef(TypedDict):
    Name: str
    Rule: RuleTypeDef
    Description: NotRequired[str]
    MuteTargets: NotRequired[MuteTargetsUnionTypeDef]
    Tags: NotRequired[Sequence[TagTypeDef]]
    StartDate: NotRequired[TimestampTypeDef]
    ExpireDate: NotRequired[TimestampTypeDef]


class LogAlarmTypeDef(TypedDict):
    AlarmName: NotRequired[str]
    AlarmArn: NotRequired[str]
    AlarmDescription: NotRequired[str]
    AlarmConfigurationUpdatedTimestamp: NotRequired[datetime]
    ActionsEnabled: NotRequired[bool]
    OKActions: NotRequired[list[str]]
    AlarmActions: NotRequired[list[str]]
    InsufficientDataActions: NotRequired[list[str]]
    StateValue: NotRequired[StateValueType]
    StateReason: NotRequired[str]
    StateReasonData: NotRequired[str]
    StateUpdatedTimestamp: NotRequired[datetime]
    ScheduledQueryConfiguration: NotRequired[ScheduledQueryConfigurationOutputTypeDef]
    QueryResultsToEvaluate: NotRequired[int]
    QueryResultsToAlarm: NotRequired[int]
    Threshold: NotRequired[float]
    ComparisonOperator: NotRequired[ComparisonOperatorType]
    TreatMissingData: NotRequired[str]
    StateTransitionedTimestamp: NotRequired[datetime]
    EvaluationState: NotRequired[EvaluationStateType]
    ActionLogLineCount: NotRequired[int]
    ActionLogLineRoleArn: NotRequired[str]
    WarmUpConfiguration: NotRequired[WarmUpConfigurationTypeDef]
    ActionConfiguration: NotRequired[ActionConfigurationOutputTypeDef]


ScheduledQueryConfigurationUnionTypeDef = Union[
    ScheduledQueryConfigurationTypeDef, ScheduledQueryConfigurationOutputTypeDef
]


class PutCompositeAlarmInputTypeDef(TypedDict):
    AlarmName: str
    AlarmRule: str
    ActionsEnabled: NotRequired[bool]
    AlarmActions: NotRequired[Sequence[str]]
    AlarmDescription: NotRequired[str]
    InsufficientDataActions: NotRequired[Sequence[str]]
    OKActions: NotRequired[Sequence[str]]
    Tags: NotRequired[Sequence[TagTypeDef]]
    ActionsSuppressor: NotRequired[str]
    ActionsSuppressorWaitPeriod: NotRequired[int]
    ActionsSuppressorExtensionPeriod: NotRequired[int]
    ActionConfiguration: NotRequired[ActionConfigurationUnionTypeDef]


class MetricDataQueryOutputTypeDef(TypedDict):
    Id: str
    MetricStat: NotRequired[MetricStatOutputTypeDef]
    Expression: NotRequired[str]
    Label: NotRequired[str]
    ReturnData: NotRequired[bool]
    Period: NotRequired[int]
    AccountId: NotRequired[str]


class MetricStatTypeDef(TypedDict):
    Metric: MetricUnionTypeDef
    Period: int
    Stat: str
    Unit: NotRequired[StandardUnitType]


CloudwatchEventDetailConfigurationTypeDef = TypedDict(
    "CloudwatchEventDetailConfigurationTypeDef",
    {
        "id": NotRequired[str],
        "description": NotRequired[str],
        "metrics": NotRequired[list[CloudwatchEventMetricTypeDef]],
        "actionsSuppressor": NotRequired[str],
        "actionsSuppressorWaitPeriod": NotRequired[int],
        "actionsSuppressorExtensionPeriod": NotRequired[int],
        "threshold": NotRequired[int],
        "evaluationPeriods": NotRequired[int],
        "alarmRule": NotRequired[str],
        "alarmName": NotRequired[str],
        "treatMissingData": NotRequired[str],
        "comparisonOperator": NotRequired[str],
        "timestamp": NotRequired[str],
        "actionsEnabled": NotRequired[bool],
        "okActions": NotRequired[list[str]],
        "alarmActions": NotRequired[list[str]],
        "insufficientDataActions": NotRequired[list[str]],
    },
)
AnomalyDetectorConfigurationUnionTypeDef = Union[
    AnomalyDetectorConfigurationTypeDef, AnomalyDetectorConfigurationOutputTypeDef
]


class PutMetricDataInputMetricPutDataTypeDef(TypedDict):
    EntityMetricData: NotRequired[Sequence[EntityMetricDataTypeDef]]
    StrictEntityValidation: NotRequired[bool]


class PutMetricDataInputTypeDef(TypedDict):
    Namespace: str
    MetricData: NotRequired[Sequence[MetricDatumTypeDef]]
    EntityMetricData: NotRequired[Sequence[EntityMetricDataTypeDef]]
    StrictEntityValidation: NotRequired[bool]


class PutMetricStreamInputTypeDef(TypedDict):
    Name: str
    FirehoseArn: str
    RoleArn: str
    OutputFormat: MetricStreamOutputFormatType
    IncludeFilters: NotRequired[Sequence[MetricStreamFilterUnionTypeDef]]
    ExcludeFilters: NotRequired[Sequence[MetricStreamFilterUnionTypeDef]]
    Tags: NotRequired[Sequence[TagTypeDef]]
    StatisticsConfigurations: NotRequired[Sequence[MetricStreamStatisticsConfigurationUnionTypeDef]]
    IncludeLinkedAccountsMetrics: NotRequired[bool]


class PutLogAlarmInputTypeDef(TypedDict):
    AlarmName: str
    ScheduledQueryConfiguration: ScheduledQueryConfigurationUnionTypeDef
    QueryResultsToEvaluate: int
    QueryResultsToAlarm: int
    Threshold: float
    ComparisonOperator: ComparisonOperatorType
    AlarmDescription: NotRequired[str]
    ActionLogLineCount: NotRequired[int]
    ActionLogLineRoleArn: NotRequired[str]
    ActionsEnabled: NotRequired[bool]
    OKActions: NotRequired[Sequence[str]]
    AlarmActions: NotRequired[Sequence[str]]
    InsufficientDataActions: NotRequired[Sequence[str]]
    TreatMissingData: NotRequired[str]
    Tags: NotRequired[Sequence[TagTypeDef]]
    WarmUpConfiguration: NotRequired[WarmUpConfigurationTypeDef]
    ActionConfiguration: NotRequired[ActionConfigurationUnionTypeDef]


class MetricAlarmTypeDef(TypedDict):
    AlarmName: NotRequired[str]
    AlarmArn: NotRequired[str]
    AlarmDescription: NotRequired[str]
    AlarmConfigurationUpdatedTimestamp: NotRequired[datetime]
    ActionsEnabled: NotRequired[bool]
    OKActions: NotRequired[list[str]]
    AlarmActions: NotRequired[list[str]]
    InsufficientDataActions: NotRequired[list[str]]
    StateValue: NotRequired[StateValueType]
    StateReason: NotRequired[str]
    StateReasonData: NotRequired[str]
    StateUpdatedTimestamp: NotRequired[datetime]
    MetricName: NotRequired[str]
    Namespace: NotRequired[str]
    Statistic: NotRequired[StatisticType]
    ExtendedStatistic: NotRequired[str]
    Dimensions: NotRequired[list[DimensionTypeDef]]
    Period: NotRequired[int]
    Unit: NotRequired[StandardUnitType]
    EvaluationPeriods: NotRequired[int]
    DatapointsToAlarm: NotRequired[int]
    Threshold: NotRequired[float]
    ComparisonOperator: NotRequired[ComparisonOperatorType]
    TreatMissingData: NotRequired[str]
    EvaluateLowSampleCountPercentile: NotRequired[str]
    Metrics: NotRequired[list[MetricDataQueryOutputTypeDef]]
    ThresholdMetricId: NotRequired[str]
    EvaluationState: NotRequired[EvaluationStateType]
    StateTransitionedTimestamp: NotRequired[datetime]
    EvaluationWindow: NotRequired[EvaluationWindowOutputTypeDef]
    WarmUpConfiguration: NotRequired[WarmUpConfigurationTypeDef]
    EvaluationCriteria: NotRequired[EvaluationCriteriaTypeDef]
    EvaluationInterval: NotRequired[int]
    ActionConfiguration: NotRequired[ActionConfigurationOutputTypeDef]


class MetricMathAnomalyDetectorOutputTypeDef(TypedDict):
    MetricDataQueries: NotRequired[list[MetricDataQueryOutputTypeDef]]


MetricStatUnionTypeDef = Union[MetricStatTypeDef, MetricStatOutputTypeDef]


class CloudwatchEventDetailTypeDef(TypedDict):
    alarmName: str
    state: CloudwatchEventStateTypeDef
    operation: NotRequired[str]
    configuration: NotRequired[CloudwatchEventDetailConfigurationTypeDef]
    previousConfiguration: NotRequired[CloudwatchEventDetailConfigurationTypeDef]
    previousState: NotRequired[CloudwatchEventStateTypeDef]


class DescribeAlarmsForMetricOutputTypeDef(TypedDict):
    MetricAlarms: list[MetricAlarmTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class DescribeAlarmsOutputTypeDef(TypedDict):
    CompositeAlarms: list[CompositeAlarmTypeDef]
    MetricAlarms: list[MetricAlarmTypeDef]
    LogAlarms: list[LogAlarmTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class MetricStatAlarmTypeDef(TypedDict):
    Metric: MetricAlarmTypeDef
    Period: int
    Stat: str
    Unit: NotRequired[StandardUnitType]


class AnomalyDetectorTypeDef(TypedDict):
    AnomalyDetectorId: NotRequired[str]
    Namespace: NotRequired[str]
    MetricName: NotRequired[str]
    Dimensions: NotRequired[list[DimensionTypeDef]]
    Stat: NotRequired[str]
    Configuration: NotRequired[AnomalyDetectorConfigurationOutputTypeDef]
    StateValue: NotRequired[AnomalyDetectorStateValueType]
    MetricCharacteristics: NotRequired[MetricCharacteristicsTypeDef]
    SingleMetricAnomalyDetector: NotRequired[SingleMetricAnomalyDetectorOutputTypeDef]
    MetricMathAnomalyDetector: NotRequired[MetricMathAnomalyDetectorOutputTypeDef]


class MetricDataQueryTypeDef(TypedDict):
    Id: str
    MetricStat: NotRequired[MetricStatUnionTypeDef]
    Expression: NotRequired[str]
    Label: NotRequired[str]
    ReturnData: NotRequired[bool]
    Period: NotRequired[int]
    AccountId: NotRequired[str]


CloudwatchEventTypeDef = TypedDict(
    "CloudwatchEventTypeDef",
    {
        "version": str,
        "id": str,
        "detail-type": str,
        "source": str,
        "account": str,
        "time": str,
        "region": str,
        "resources": list[str],
        "detail": CloudwatchEventDetailTypeDef,
    },
)


class MetricDataQueryAlarmTypeDef(TypedDict):
    Id: str
    MetricStat: NotRequired[MetricStatAlarmTypeDef]
    Expression: NotRequired[str]
    Label: NotRequired[str]
    ReturnData: NotRequired[bool]
    Period: NotRequired[int]
    AccountId: NotRequired[str]


class DescribeAnomalyDetectorsOutputTypeDef(TypedDict):
    AnomalyDetectors: list[AnomalyDetectorTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


MetricDataQueryUnionTypeDef = Union[MetricDataQueryTypeDef, MetricDataQueryOutputTypeDef]


class MetricMathAnomalyDetectorTypeDef(TypedDict):
    MetricDataQueries: NotRequired[Sequence[MetricDataQueryTypeDef]]


class GetMetricDataInputPaginateTypeDef(TypedDict):
    MetricDataQueries: Sequence[MetricDataQueryUnionTypeDef]
    StartTime: TimestampTypeDef
    EndTime: TimestampTypeDef
    ScanBy: NotRequired[ScanByType]
    LabelOptions: NotRequired[LabelOptionsTypeDef]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class GetMetricDataInputTypeDef(TypedDict):
    MetricDataQueries: Sequence[MetricDataQueryUnionTypeDef]
    StartTime: TimestampTypeDef
    EndTime: TimestampTypeDef
    NextToken: NotRequired[str]
    ScanBy: NotRequired[ScanByType]
    MaxDatapoints: NotRequired[int]
    LabelOptions: NotRequired[LabelOptionsTypeDef]


class PutMetricAlarmInputMetricPutAlarmTypeDef(TypedDict):
    AlarmName: str
    AlarmDescription: NotRequired[str]
    ActionsEnabled: NotRequired[bool]
    OKActions: NotRequired[Sequence[str]]
    AlarmActions: NotRequired[Sequence[str]]
    InsufficientDataActions: NotRequired[Sequence[str]]
    Statistic: NotRequired[StatisticType]
    ExtendedStatistic: NotRequired[str]
    Dimensions: NotRequired[Sequence[DimensionTypeDef]]
    Period: NotRequired[int]
    Unit: NotRequired[StandardUnitType]
    EvaluationPeriods: NotRequired[int]
    DatapointsToAlarm: NotRequired[int]
    Threshold: NotRequired[float]
    ComparisonOperator: NotRequired[ComparisonOperatorType]
    TreatMissingData: NotRequired[str]
    EvaluateLowSampleCountPercentile: NotRequired[str]
    Metrics: NotRequired[Sequence[MetricDataQueryUnionTypeDef]]
    Tags: NotRequired[Sequence[TagTypeDef]]
    ThresholdMetricId: NotRequired[str]
    EvaluationWindow: NotRequired[EvaluationWindowUnionTypeDef]
    WarmUpConfiguration: NotRequired[WarmUpConfigurationTypeDef]
    EvaluationCriteria: NotRequired[EvaluationCriteriaTypeDef]
    EvaluationInterval: NotRequired[int]
    ActionConfiguration: NotRequired[ActionConfigurationUnionTypeDef]


class PutMetricAlarmInputTypeDef(TypedDict):
    AlarmName: str
    AlarmDescription: NotRequired[str]
    ActionsEnabled: NotRequired[bool]
    OKActions: NotRequired[Sequence[str]]
    AlarmActions: NotRequired[Sequence[str]]
    InsufficientDataActions: NotRequired[Sequence[str]]
    MetricName: NotRequired[str]
    Namespace: NotRequired[str]
    Statistic: NotRequired[StatisticType]
    ExtendedStatistic: NotRequired[str]
    Dimensions: NotRequired[Sequence[DimensionTypeDef]]
    Period: NotRequired[int]
    Unit: NotRequired[StandardUnitType]
    EvaluationPeriods: NotRequired[int]
    DatapointsToAlarm: NotRequired[int]
    Threshold: NotRequired[float]
    ComparisonOperator: NotRequired[ComparisonOperatorType]
    TreatMissingData: NotRequired[str]
    EvaluateLowSampleCountPercentile: NotRequired[str]
    Metrics: NotRequired[Sequence[MetricDataQueryUnionTypeDef]]
    Tags: NotRequired[Sequence[TagTypeDef]]
    ThresholdMetricId: NotRequired[str]
    EvaluationWindow: NotRequired[EvaluationWindowUnionTypeDef]
    WarmUpConfiguration: NotRequired[WarmUpConfigurationTypeDef]
    EvaluationCriteria: NotRequired[EvaluationCriteriaTypeDef]
    EvaluationInterval: NotRequired[int]
    ActionConfiguration: NotRequired[ActionConfigurationUnionTypeDef]


MetricMathAnomalyDetectorUnionTypeDef = Union[
    MetricMathAnomalyDetectorTypeDef, MetricMathAnomalyDetectorOutputTypeDef
]


class DeleteAnomalyDetectorInputTypeDef(TypedDict):
    AnomalyDetectorId: NotRequired[str]
    Namespace: NotRequired[str]
    MetricName: NotRequired[str]
    Dimensions: NotRequired[Sequence[DimensionTypeDef]]
    Stat: NotRequired[str]
    SingleMetricAnomalyDetector: NotRequired[SingleMetricAnomalyDetectorUnionTypeDef]
    MetricMathAnomalyDetector: NotRequired[MetricMathAnomalyDetectorUnionTypeDef]


class PutAnomalyDetectorInputTypeDef(TypedDict):
    Namespace: NotRequired[str]
    MetricName: NotRequired[str]
    Dimensions: NotRequired[Sequence[DimensionTypeDef]]
    Stat: NotRequired[str]
    Configuration: NotRequired[AnomalyDetectorConfigurationUnionTypeDef]
    MetricCharacteristics: NotRequired[MetricCharacteristicsTypeDef]
    SingleMetricAnomalyDetector: NotRequired[SingleMetricAnomalyDetectorUnionTypeDef]
    MetricMathAnomalyDetector: NotRequired[MetricMathAnomalyDetectorUnionTypeDef]
