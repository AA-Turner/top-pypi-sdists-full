"""
Type annotations for context service type definitions.

[Documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_context/type_defs/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from types_aiobotocore_context.type_defs import AcceptCurationProposalRequestTypeDef

    data: AcceptCurationProposalRequestTypeDef = ...
    ```
"""

from __future__ import annotations

import sys
from collections.abc import Mapping, Sequence
from datetime import datetime
from typing import IO, Any, Union

from aiobotocore.eventstream import AioEventStream
from aiobotocore.response import StreamingBody

from .literals import (
    AccessControlType,
    AccessEffectType,
    ActivityType,
    AgentContextStatusType,
    AgenticRetrieveStepStatusType,
    AgenticRetrieveStepType,
    ChangeSetStatusType,
    ConnectionStatusType,
    ConnectionTypeType,
    ContextAgentTracesStatusType,
    CurationPolicyStatusFilterType,
    CurationPolicyStatusType,
    CurationProposalStatusType,
    DeletionModeType,
    DocumentContentTypeType,
    EmitTraceType,
    EncryptionModeType,
    EntityResolutionStatusType,
    EntityTypeType,
    MessageRoleType,
    OntologyInductionDocumentContentTypeType,
    OntologyInductionStatusType,
    OntologyStatusType,
    PrincipalTypeType,
    ResourceSubStatusType,
    ResourceTypeType,
    RetrievedContextEntityTypeType,
    SearchAgentContextTypeType,
    SqlTypeType,
    StatusReasonCodeType,
    SyncFrequencyType,
    TaskStatusReasonCodeType,
    TaskStatusType,
    TaskTypeType,
    TraceAnalysisStatusType,
    TraceFormatType,
    TraversalDirectionType,
    WorkforceSignInStatusType,
)

if sys.version_info >= (3, 12):
    from typing import Literal, NotRequired, TypedDict
else:
    from typing_extensions import Literal, NotRequired, TypedDict


__all__ = (
    "AcceptCurationProposalRequestTypeDef",
    "AcceptCurationProposalResponseTypeDef",
    "AccessConfigTypeDef",
    "AccessControlConfigTypeDef",
    "AccessControlEntryTypeDef",
    "AccessDeniedExceptionTypeDef",
    "AgentContextSummaryTypeDef",
    "AgenticRetrieveActionTypeDef",
    "AgenticRetrieveFailureTypeDef",
    "AgenticRetrieveRequestTypeDef",
    "AgenticRetrieveResponseEventTypeDef",
    "AgenticRetrieveResponseTypeDef",
    "AgenticRetrieveResultEventTypeDef",
    "AgenticRetrieveSourceRetrieverTypeDef",
    "AgenticRetrieveStreamOutputTypeDef",
    "AgenticRetrieveStreamRequestTypeDef",
    "AgenticRetrieveStreamResponseTypeDef",
    "AgenticRetrieveTraceEventAttributesTypeDef",
    "AgenticRetrieveTraceEventTypeDef",
    "AgenticRetrieveWarningTypeDef",
    "AnalysisConfigurationTypeDef",
    "AnyValueOutputTypeDef",
    "AnyValueTypeDef",
    "AnyValueUnionTypeDef",
    "AssociateCurationPolicyRequestTypeDef",
    "AssociateCurationPolicyResponseTypeDef",
    "AuthorizationRequiredTypeDef",
    "BlobTypeDef",
    "CancelOntologyInductionRequestTypeDef",
    "CancelOntologyInductionResponseTypeDef",
    "CancelTaskRequestTypeDef",
    "CancelTaskResponseTypeDef",
    "ChangeSetOperationOutputTypeDef",
    "ChangeSetOperationTypeDef",
    "ChangeSetOperationUnionTypeDef",
    "ChangeSetReferenceTypeDef",
    "ChangeSetSummaryTypeDef",
    "CitationTypeDef",
    "ConnectionFailureTypeDef",
    "ConnectionMappingOutputTypeDef",
    "ConnectionMappingTypeDef",
    "ConnectionMappingUnionTypeDef",
    "ConnectionSummaryTypeDef",
    "CreateAgentContextRequestTypeDef",
    "CreateAgentContextResponseTypeDef",
    "CreateChangeSetRequestTypeDef",
    "CreateChangeSetResponseTypeDef",
    "CreateConnectionRequestTypeDef",
    "CreateConnectionResponseTypeDef",
    "CreateCurationPolicyRequestTypeDef",
    "CreateCurationPolicyResponseTypeDef",
    "CreateCurationPolicyVersionRequestTypeDef",
    "CreateCurationPolicyVersionResponseTypeDef",
    "CreateOntologyRequestTypeDef",
    "CreateOntologyResponseTypeDef",
    "CurationPolicySummaryTypeDef",
    "CurationProposalSummaryTypeDef",
    "DataFilterOutputTypeDef",
    "DataFilterTypeDef",
    "DataFilterUnionTypeDef",
    "DataSourceLocationTypeDef",
    "DataSourceReferenceTypeDef",
    "DataSourceScopeOutputTypeDef",
    "DataSourceScopeTypeDef",
    "DataSourceScopeUnionTypeDef",
    "DeleteAgentContextRequestTypeDef",
    "DeleteConnectionRequestTypeDef",
    "DeleteCurationPolicyRequestTypeDef",
    "DeleteOntologyInductionRequestTypeDef",
    "DeleteOntologyRequestTypeDef",
    "DeleteOperationOutputTypeDef",
    "DeleteOperationTypeDef",
    "DeleteOperationUnionTypeDef",
    "DeleteResourcePolicyRequestTypeDef",
    "DisassociateCurationPolicyRequestTypeDef",
    "EdgeIdentifierTypeDef",
    "EncryptionConfigTypeDef",
    "EntityResolutionConfigTypeDef",
    "EntityTypeDef",
    "ExecuteSqlRequestTypeDef",
    "ExecuteSqlResponseTypeDef",
    "FilterAttributeTypeDef",
    "FilterOutputTypeDef",
    "FilterTypeDef",
    "FilterUnionTypeDef",
    "FilterValueTypeDef",
    "GetAgentContextRequestTypeDef",
    "GetAgentContextResponseTypeDef",
    "GetChangeSetRequestTypeDef",
    "GetChangeSetResponseTypeDef",
    "GetConnectionRequestTypeDef",
    "GetConnectionResponseTypeDef",
    "GetCurationPolicyRequestTypeDef",
    "GetCurationPolicyResponseTypeDef",
    "GetCurationProposalRequestTypeDef",
    "GetCurationProposalResponseTypeDef",
    "GetOntologyInductionRequestTypeDef",
    "GetOntologyInductionResponseTypeDef",
    "GetOntologyRequestTypeDef",
    "GetOntologyResponseTypeDef",
    "GetResourcePolicyRequestTypeDef",
    "GetResourcePolicyResponseTypeDef",
    "GetTaskRequestTypeDef",
    "GetTaskResponseTypeDef",
    "GlueConnectionMappingOutputTypeDef",
    "GlueConnectionMappingTypeDef",
    "GlueConnectionMappingUnionTypeDef",
    "IamRoleAccessTypeDef",
    "ImportDataDictionaryTaskConfigurationTypeDef",
    "ImportDataDictionaryTaskSummaryTypeDef",
    "ImportOntologyTaskConfigurationTypeDef",
    "ImportOntologyTaskSummaryTypeDef",
    "ImportVerifiedQueriesTaskConfigurationTypeDef",
    "ImportVerifiedQueriesTaskSummaryTypeDef",
    "IngestionConfigTypeDef",
    "InputDocumentTypeDef",
    "InternalServerExceptionTypeDef",
    "ListAgentContextsRequestPaginateTypeDef",
    "ListAgentContextsRequestTypeDef",
    "ListAgentContextsResponseTypeDef",
    "ListChangeSetOperationsRequestPaginateTypeDef",
    "ListChangeSetOperationsRequestTypeDef",
    "ListChangeSetOperationsResponseTypeDef",
    "ListChangeSetsRequestPaginateTypeDef",
    "ListChangeSetsRequestTypeDef",
    "ListChangeSetsResponseTypeDef",
    "ListConnectionsRequestPaginateTypeDef",
    "ListConnectionsRequestTypeDef",
    "ListConnectionsResponseTypeDef",
    "ListCurationPoliciesRequestPaginateTypeDef",
    "ListCurationPoliciesRequestTypeDef",
    "ListCurationPoliciesResponseTypeDef",
    "ListCurationProposalsRequestPaginateTypeDef",
    "ListCurationProposalsRequestTypeDef",
    "ListCurationProposalsResponseTypeDef",
    "ListOntologiesRequestPaginateTypeDef",
    "ListOntologiesRequestTypeDef",
    "ListOntologiesResponseTypeDef",
    "ListOntologyInductionsRequestPaginateTypeDef",
    "ListOntologyInductionsRequestTypeDef",
    "ListOntologyInductionsResponseTypeDef",
    "ListTagsForResourceRequestTypeDef",
    "ListTagsForResourceResponseTypeDef",
    "ListTasksRequestPaginateTypeDef",
    "ListTasksRequestTypeDef",
    "ListTasksResponseTypeDef",
    "MessageTypeDef",
    "NeighborNodeTypeDef",
    "OntologyInductionDocumentSummaryTypeDef",
    "OntologyInductionDocumentTypeDef",
    "OntologyInductionFailureTypeDef",
    "OntologyInductionInputConfigSummaryTypeDef",
    "OntologyInductionInputConfigTypeDef",
    "OntologyInductionSummaryTypeDef",
    "OntologyMappingTypeDef",
    "OntologyReferenceSummaryTypeDef",
    "OntologyReferenceTypeDef",
    "OntologySummaryTypeDef",
    "OntologyValidationIssueTypeDef",
    "PaginatorConfigTypeDef",
    "PathEdgeTypeDef",
    "PathSegmentTypeDef",
    "PutOperationOutputTypeDef",
    "PutOperationTypeDef",
    "PutOperationUnionTypeDef",
    "PutResourcePolicyRequestTypeDef",
    "PutResourcePolicyResponseTypeDef",
    "PutTraceRequestTypeDef",
    "PutTraceResponseTypeDef",
    "ReferenceTypeDef",
    "RejectCurationProposalRequestTypeDef",
    "RejectCurationProposalResponseTypeDef",
    "ResourceNotFoundExceptionTypeDef",
    "ResourceSelectorOutputTypeDef",
    "ResourceSelectorTypeDef",
    "ResponseMetadataTypeDef",
    "RetrievalConfigurationTypeDef",
    "RetrievedContextContentTypeDef",
    "RetrievedContextTypeDef",
    "SearchAgentContextRequestPaginateTypeDef",
    "SearchAgentContextRequestTypeDef",
    "SearchAgentContextResponseTypeDef",
    "SearchAgentContextResultEntityTypeDef",
    "SearchFilterPaginatorTypeDef",
    "SearchFilterTypeDef",
    "SqlColumnMetadataTypeDef",
    "SqlDataQueryTypeDef",
    "SqlQueryTypeDef",
    "SqlRowTypeDef",
    "SqlTableReferenceTypeDef",
    "SqlValueTypeDef",
    "StartOntologyInductionRequestTypeDef",
    "StartOntologyInductionResponseTypeDef",
    "StartTaskRequestTypeDef",
    "StartTaskResponseTypeDef",
    "StatusReasonTypeDef",
    "StreamRetrievalConfigurationTypeDef",
    "SyncScheduleTypeDef",
    "TagResourceRequestTypeDef",
    "TaskDocumentTypeDef",
    "TaskInputConfigurationSummaryTypeDef",
    "TaskInputConfigurationTypeDef",
    "TaskOutputTypeDef",
    "TaskStatisticsTypeDef",
    "TaskSummaryTypeDef",
    "TimestampTypeDef",
    "TraceAnalysisConfigTypeDef",
    "TraversalStrategyTypeDef",
    "TraverseAgentContextRequestPaginateTypeDef",
    "TraverseAgentContextRequestTypeDef",
    "TraverseAgentContextResponseTypeDef",
    "TriggeringPolicyTypeDef",
    "TrustedIdentitySourceTypeDef",
    "UntagResourceRequestTypeDef",
    "UpdateAgentContextRequestTypeDef",
    "UpdateAgentContextResponseTypeDef",
    "UpdateChangeSetRequestTypeDef",
    "UpdateChangeSetResponseTypeDef",
    "UpdateConnectionRequestTypeDef",
    "UpdateConnectionResponseTypeDef",
    "UpdateCurationPolicyRequestTypeDef",
    "UpdateCurationPolicyResponseTypeDef",
    "UpdateOperationOutputTypeDef",
    "UpdateOperationTypeDef",
    "UpdateOperationUnionTypeDef",
    "WorkforceSignInConfigTypeDef",
)


class AcceptCurationProposalRequestTypeDef(TypedDict):
    curationProposalId: str
    agentContextId: str
    revisionId: str
    clientToken: NotRequired[str]


class ResponseMetadataTypeDef(TypedDict):
    RequestId: str
    HTTPStatusCode: int
    HTTPHeaders: dict[str, str]
    RetryAttempts: int
    HostId: NotRequired[str]


class StatusReasonTypeDef(TypedDict):
    code: StatusReasonCodeType
    message: str


class TriggeringPolicyTypeDef(TypedDict):
    policyId: str


class IamRoleAccessTypeDef(TypedDict):
    roleArn: str


class AccessControlEntryTypeDef(TypedDict):
    access: AccessEffectType
    principalId: str
    principalType: NotRequired[PrincipalTypeType]


class AccessDeniedExceptionTypeDef(TypedDict):
    message: str


class WorkforceSignInConfigTypeDef(TypedDict):
    status: NotRequired[WorkforceSignInStatusType]
    signInUrl: NotRequired[str]


class AgenticRetrieveSourceRetrieverTypeDef(TypedDict):
    identifier: str


class AgenticRetrieveFailureTypeDef(TypedDict):
    message: str


class AnalysisConfigurationTypeDef(TypedDict):
    emitTrace: NotRequired[EmitTraceType]


class MessageTypeDef(TypedDict):
    role: MessageRoleType
    content: str


class RetrievalConfigurationTypeDef(TypedDict):
    maxIterations: NotRequired[int]


class AgenticRetrieveResponseEventTypeDef(TypedDict):
    text: str


class AuthorizationRequiredTypeDef(TypedDict):
    authorizationUrl: str
    message: NotRequired[str]


class InternalServerExceptionTypeDef(TypedDict):
    message: str


class ResourceNotFoundExceptionTypeDef(TypedDict):
    message: str
    resourceId: NotRequired[str]
    resourceType: NotRequired[ResourceTypeType]


class StreamRetrievalConfigurationTypeDef(TypedDict):
    maxIterations: NotRequired[int]


class AgenticRetrieveWarningTypeDef(TypedDict):
    message: str


class AnyValueOutputTypeDef(TypedDict):
    stringValue: NotRequired[str]
    intValue: NotRequired[int]
    longValue: NotRequired[int]
    boolValue: NotRequired[bool]
    floatValue: NotRequired[float]
    doubleValue: NotRequired[float]
    stringListValue: NotRequired[list[str]]
    intListValue: NotRequired[list[int]]
    longListValue: NotRequired[list[int]]
    floatListValue: NotRequired[list[float]]
    doubleListValue: NotRequired[list[float]]
    boolListValue: NotRequired[list[bool]]


class AnyValueTypeDef(TypedDict):
    stringValue: NotRequired[str]
    intValue: NotRequired[int]
    longValue: NotRequired[int]
    boolValue: NotRequired[bool]
    floatValue: NotRequired[float]
    doubleValue: NotRequired[float]
    stringListValue: NotRequired[Sequence[str]]
    intListValue: NotRequired[Sequence[int]]
    longListValue: NotRequired[Sequence[int]]
    floatListValue: NotRequired[Sequence[float]]
    doubleListValue: NotRequired[Sequence[float]]
    boolListValue: NotRequired[Sequence[bool]]


class AssociateCurationPolicyRequestTypeDef(TypedDict):
    agentContextId: str
    curationPolicyId: str


BlobTypeDef = Union[str, bytes, IO[Any], StreamingBody]


class CancelOntologyInductionRequestTypeDef(TypedDict):
    ontologyInductionId: str


class CancelTaskRequestTypeDef(TypedDict):
    agentContextId: str
    taskId: str


class TaskStatisticsTypeDef(TypedDict):
    numberOfDocumentsAnalyzed: NotRequired[int]
    numberOfChangeSetsCreated: NotRequired[int]
    numberOfChangeSetsAutoApproved: NotRequired[int]


class ChangeSetReferenceTypeDef(TypedDict):
    changeSetId: str


class ConnectionFailureTypeDef(TypedDict):
    code: Literal["GLUE_CONNECTION_UNAVAILABLE"]
    message: str


class OntologyMappingTypeDef(TypedDict):
    ontologyId: str


PathSegmentTypeDef = TypedDict(
    "PathSegmentTypeDef",
    {
        "level": str,
        "id": str,
    },
)


class EntityResolutionConfigTypeDef(TypedDict):
    status: NotRequired[EntityResolutionStatusType]


class TraceAnalysisConfigTypeDef(TypedDict):
    status: NotRequired[TraceAnalysisStatusType]
    traceAnalysisRole: NotRequired[str]
    includeContextAgentTraces: NotRequired[ContextAgentTracesStatusType]


class TrustedIdentitySourceTypeDef(TypedDict):
    identityStoreArn: NotRequired[str]
    identityProviderArn: NotRequired[str]


class EncryptionConfigTypeDef(TypedDict):
    encryptionMode: EncryptionModeType
    keyArn: NotRequired[str]


class IngestionConfigTypeDef(TypedDict):
    roleArn: str


class SyncScheduleTypeDef(TypedDict):
    frequency: NotRequired[SyncFrequencyType]
    cronExpression: NotRequired[str]


class CreateCurationPolicyRequestTypeDef(TypedDict):
    name: str
    policyDocument: str
    clientToken: NotRequired[str]
    description: NotRequired[str]
    autoRejectAfterSeconds: NotRequired[int]
    tags: NotRequired[Mapping[str, str]]


class CreateCurationPolicyVersionRequestTypeDef(TypedDict):
    curationPolicyId: str
    revisionId: str
    clientToken: NotRequired[str]


class CreateOntologyRequestTypeDef(TypedDict):
    name: str
    sourceFormat: Literal["TURTLE"]
    source: str
    clientToken: NotRequired[str]
    description: NotRequired[str]
    tags: NotRequired[Mapping[str, str]]


class OntologyValidationIssueTypeDef(TypedDict):
    code: str
    message: str
    line: NotRequired[int]
    subject: NotRequired[str]


CurationPolicySummaryTypeDef = TypedDict(
    "CurationPolicySummaryTypeDef",
    {
        "id": str,
        "arn": str,
        "name": str,
        "revisionId": str,
        "createdAt": datetime,
        "updatedAt": datetime,
        "status": CurationPolicyStatusType,
        "lastPublishedVersion": NotRequired[str],
        "autoRejectAfterSeconds": NotRequired[int],
    },
)


class FilterOutputTypeDef(TypedDict):
    fileType: NotRequired[str]
    excludeTags: NotRequired[list[str]]
    includeTags: NotRequired[list[str]]
    updatedAfter: NotRequired[datetime]
    createdAfter: NotRequired[datetime]
    maxDocumentSizeBytes: NotRequired[int]


class DataSourceLocationTypeDef(TypedDict):
    arn: str


class DeleteAgentContextRequestTypeDef(TypedDict):
    agentContextId: str


class DeleteConnectionRequestTypeDef(TypedDict):
    connectionId: str
    deletionMode: NotRequired[DeletionModeType]


class DeleteCurationPolicyRequestTypeDef(TypedDict):
    curationPolicyId: str


class DeleteOntologyInductionRequestTypeDef(TypedDict):
    ontologyInductionId: str


class DeleteOntologyRequestTypeDef(TypedDict):
    ontologyId: str


class DeleteResourcePolicyRequestTypeDef(TypedDict):
    resourceArn: str
    expectedRevisionId: NotRequired[str]


class DisassociateCurationPolicyRequestTypeDef(TypedDict):
    agentContextId: str
    curationPolicyId: str


EdgeIdentifierTypeDef = TypedDict(
    "EdgeIdentifierTypeDef",
    {
        "from": str,
        "to": str,
    },
)
SqlColumnMetadataTypeDef = TypedDict(
    "SqlColumnMetadataTypeDef",
    {
        "name": str,
        "type": SqlTypeType,
        "typeName": str,
        "nullable": bool,
        "precision": NotRequired[int],
        "scale": NotRequired[int],
        "timeZone": NotRequired[str],
    },
)


class FilterValueTypeDef(TypedDict):
    stringValue: NotRequired[str]
    numberValue: NotRequired[float]
    booleanValue: NotRequired[bool]
    stringListValue: NotRequired[Sequence[str]]


TimestampTypeDef = Union[datetime, str]


class GetAgentContextRequestTypeDef(TypedDict):
    agentContextId: str


class GetChangeSetRequestTypeDef(TypedDict):
    changeSetId: str
    agentContextId: str


class GetConnectionRequestTypeDef(TypedDict):
    connectionId: str


class GetCurationPolicyRequestTypeDef(TypedDict):
    curationPolicyId: str
    version: NotRequired[str]


class GetCurationProposalRequestTypeDef(TypedDict):
    agentContextId: str
    curationProposalId: str


class GetOntologyInductionRequestTypeDef(TypedDict):
    ontologyInductionId: str


class OntologyInductionFailureTypeDef(TypedDict):
    code: str
    message: str


class GetOntologyRequestTypeDef(TypedDict):
    ontologyId: str
    version: NotRequired[str]
    sourceFormat: NotRequired[Literal["TURTLE"]]


class GetResourcePolicyRequestTypeDef(TypedDict):
    resourceArn: str


class GetTaskRequestTypeDef(TypedDict):
    agentContextId: str
    taskId: str


class TaskDocumentTypeDef(TypedDict):
    name: str
    sizeBytes: int
    contentType: DocumentContentTypeType


class OntologyReferenceTypeDef(TypedDict):
    ontologyId: str
    ontologyVersion: NotRequired[str]


class OntologyReferenceSummaryTypeDef(TypedDict):
    ontologyArn: str
    ontologyVersion: NotRequired[str]


class PaginatorConfigTypeDef(TypedDict):
    MaxItems: NotRequired[int]
    PageSize: NotRequired[int]
    StartingToken: NotRequired[str]


class ListAgentContextsRequestTypeDef(TypedDict):
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class ListChangeSetOperationsRequestTypeDef(TypedDict):
    changeSetId: str
    agentContextId: str
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class ListChangeSetsRequestTypeDef(TypedDict):
    agentContextId: str
    status: ChangeSetStatusType
    accessControl: NotRequired[AccessControlType]
    generatedBy: NotRequired[ActivityType]
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class ListConnectionsRequestTypeDef(TypedDict):
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class ListCurationPoliciesRequestTypeDef(TypedDict):
    agentContextId: NotRequired[str]
    status: NotRequired[CurationPolicyStatusFilterType]
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class ListCurationProposalsRequestTypeDef(TypedDict):
    agentContextId: str
    status: CurationProposalStatusType
    accessControl: NotRequired[AccessControlType]
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class ListOntologiesRequestTypeDef(TypedDict):
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


OntologySummaryTypeDef = TypedDict(
    "OntologySummaryTypeDef",
    {
        "id": str,
        "arn": str,
        "status": OntologyStatusType,
        "updatedAt": datetime,
        "name": NotRequired[str],
        "description": NotRequired[str],
        "ontologyInductionId": NotRequired[str],
        "defaultVersion": NotRequired[str],
        "publishedAt": NotRequired[datetime],
        "nodeTypeCount": NotRequired[int],
        "edgeTypeCount": NotRequired[int],
    },
)


class ListOntologyInductionsRequestTypeDef(TypedDict):
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


OntologyInductionSummaryTypeDef = TypedDict(
    "OntologyInductionSummaryTypeDef",
    {
        "id": str,
        "arn": str,
        "status": OntologyInductionStatusType,
        "createdAt": datetime,
        "updatedAt": datetime,
        "ontologyName": NotRequired[str],
        "ontologyDescription": NotRequired[str],
        "ontologyId": NotRequired[str],
        "ontologyArn": NotRequired[str],
    },
)


class ListTagsForResourceRequestTypeDef(TypedDict):
    resourceArn: str


ListTasksRequestTypeDef = TypedDict(
    "ListTasksRequestTypeDef",
    {
        "agentContextId": str,
        "status": NotRequired[TaskStatusType],
        "type": NotRequired[TaskTypeType],
        "maxResults": NotRequired[int],
        "nextToken": NotRequired[str],
    },
)


class OntologyInductionDocumentSummaryTypeDef(TypedDict):
    name: str
    sizeBytes: NotRequired[int]
    contentType: NotRequired[OntologyInductionDocumentContentTypeType]


class PutResourcePolicyRequestTypeDef(TypedDict):
    resourceArn: str
    policy: str
    expectedRevisionId: NotRequired[str]


class RejectCurationProposalRequestTypeDef(TypedDict):
    curationProposalId: str
    agentContextId: str
    revisionId: str
    clientToken: NotRequired[str]


class RetrievedContextContentTypeDef(TypedDict):
    byteContent: NotRequired[bytes]
    text: NotRequired[str]
    mimeType: NotRequired[str]


class SqlTableReferenceTypeDef(TypedDict):
    glueTableArn: NotRequired[str]


class SqlValueTypeDef(TypedDict):
    nullValue: NotRequired[bool]
    booleanValue: NotRequired[bool]
    longValue: NotRequired[int]
    doubleValue: NotRequired[float]
    stringValue: NotRequired[str]
    blobValue: NotRequired[bytes]
    jsonValue: NotRequired[str]


class TagResourceRequestTypeDef(TypedDict):
    resourceArn: str
    tags: Mapping[str, str]


class TraversalStrategyTypeDef(TypedDict):
    direction: TraversalDirectionType
    maxDepth: int
    edgeTypes: NotRequired[Sequence[str]]


class UntagResourceRequestTypeDef(TypedDict):
    resourceArn: str
    tagKeys: Sequence[str]


class UpdateCurationPolicyRequestTypeDef(TypedDict):
    curationPolicyId: str
    revisionId: str
    clientToken: NotRequired[str]
    name: NotRequired[str]
    description: NotRequired[str]
    policyDocument: NotRequired[str]
    autoRejectAfterSeconds: NotRequired[int]


class AssociateCurationPolicyResponseTypeDef(TypedDict):
    agentContextId: str
    curationPolicyId: str
    ResponseMetadata: ResponseMetadataTypeDef


CancelOntologyInductionResponseTypeDef = TypedDict(
    "CancelOntologyInductionResponseTypeDef",
    {
        "id": str,
        "arn": str,
        "status": OntologyInductionStatusType,
        "ResponseMetadata": ResponseMetadataTypeDef,
    },
)
CreateChangeSetResponseTypeDef = TypedDict(
    "CreateChangeSetResponseTypeDef",
    {
        "status": ChangeSetStatusType,
        "accessControl": AccessControlType,
        "id": str,
        "ResponseMetadata": ResponseMetadataTypeDef,
    },
)
CreateCurationPolicyResponseTypeDef = TypedDict(
    "CreateCurationPolicyResponseTypeDef",
    {
        "id": str,
        "arn": str,
        "name": str,
        "lastPublishedVersion": str,
        "revisionId": str,
        "createdAt": datetime,
        "updatedAt": datetime,
        "autoRejectAfterSeconds": int,
        "description": str,
        "policyDocument": str,
        "status": CurationPolicyStatusType,
        "ResponseMetadata": ResponseMetadataTypeDef,
    },
)
CreateCurationPolicyVersionResponseTypeDef = TypedDict(
    "CreateCurationPolicyVersionResponseTypeDef",
    {
        "id": str,
        "arn": str,
        "name": str,
        "lastPublishedVersion": str,
        "revisionId": str,
        "createdAt": datetime,
        "updatedAt": datetime,
        "autoRejectAfterSeconds": int,
        "description": str,
        "policyDocument": str,
        "status": CurationPolicyStatusType,
        "ResponseMetadata": ResponseMetadataTypeDef,
    },
)
GetCurationPolicyResponseTypeDef = TypedDict(
    "GetCurationPolicyResponseTypeDef",
    {
        "id": str,
        "arn": str,
        "name": str,
        "lastPublishedVersion": str,
        "revisionId": str,
        "createdAt": datetime,
        "updatedAt": datetime,
        "autoRejectAfterSeconds": int,
        "description": str,
        "policyDocument": str,
        "status": CurationPolicyStatusType,
        "ResponseMetadata": ResponseMetadataTypeDef,
    },
)


class GetResourcePolicyResponseTypeDef(TypedDict):
    resourceArn: str
    policy: str
    revisionId: str
    ResponseMetadata: ResponseMetadataTypeDef


class ListTagsForResourceResponseTypeDef(TypedDict):
    tags: dict[str, str]
    ResponseMetadata: ResponseMetadataTypeDef


class PutResourcePolicyResponseTypeDef(TypedDict):
    resourceArn: str
    revisionId: str
    ResponseMetadata: ResponseMetadataTypeDef


class PutTraceResponseTypeDef(TypedDict):
    sessionId: str
    ResponseMetadata: ResponseMetadataTypeDef


StartOntologyInductionResponseTypeDef = TypedDict(
    "StartOntologyInductionResponseTypeDef",
    {
        "id": str,
        "arn": str,
        "status": OntologyInductionStatusType,
        "ResponseMetadata": ResponseMetadataTypeDef,
    },
)
UpdateCurationPolicyResponseTypeDef = TypedDict(
    "UpdateCurationPolicyResponseTypeDef",
    {
        "id": str,
        "arn": str,
        "name": str,
        "lastPublishedVersion": str,
        "revisionId": str,
        "createdAt": datetime,
        "updatedAt": datetime,
        "autoRejectAfterSeconds": int,
        "description": str,
        "policyDocument": str,
        "status": CurationPolicyStatusType,
        "ResponseMetadata": ResponseMetadataTypeDef,
    },
)
ChangeSetSummaryTypeDef = TypedDict(
    "ChangeSetSummaryTypeDef",
    {
        "agentContextId": str,
        "status": ChangeSetStatusType,
        "createdAt": datetime,
        "updatedAt": datetime,
        "id": str,
        "accessControl": NotRequired[AccessControlType],
        "generatedBy": NotRequired[ActivityType],
        "statusReason": NotRequired[StatusReasonTypeDef],
    },
)
CurationProposalSummaryTypeDef = TypedDict(
    "CurationProposalSummaryTypeDef",
    {
        "changeSetId": str,
        "revisionId": str,
        "status": CurationProposalStatusType,
        "agentContextId": str,
        "createdAt": datetime,
        "updatedAt": datetime,
        "id": str,
        "title": NotRequired[str],
        "generatedBy": NotRequired[ActivityType],
        "statusReasonCode": NotRequired[StatusReasonCodeType],
        "accessControl": NotRequired[AccessControlType],
        "expiresAt": NotRequired[datetime],
        "statusReason": NotRequired[StatusReasonTypeDef],
    },
)
GetChangeSetResponseTypeDef = TypedDict(
    "GetChangeSetResponseTypeDef",
    {
        "agentContextId": str,
        "status": ChangeSetStatusType,
        "createdAt": datetime,
        "updatedAt": datetime,
        "accessControl": AccessControlType,
        "generatedBy": ActivityType,
        "statusReason": StatusReasonTypeDef,
        "id": str,
        "changeSetVersion": int,
        "connectionArn": str,
        "ResponseMetadata": ResponseMetadataTypeDef,
    },
)
UpdateChangeSetResponseTypeDef = TypedDict(
    "UpdateChangeSetResponseTypeDef",
    {
        "agentContextId": str,
        "status": ChangeSetStatusType,
        "createdAt": datetime,
        "updatedAt": datetime,
        "accessControl": AccessControlType,
        "generatedBy": ActivityType,
        "statusReason": StatusReasonTypeDef,
        "id": str,
        "changeSetVersion": int,
        "ResponseMetadata": ResponseMetadataTypeDef,
    },
)
AcceptCurationProposalResponseTypeDef = TypedDict(
    "AcceptCurationProposalResponseTypeDef",
    {
        "changeSetId": str,
        "title": str,
        "generatedBy": ActivityType,
        "revisionId": str,
        "status": CurationProposalStatusType,
        "statusReasonCode": StatusReasonCodeType,
        "accessControl": AccessControlType,
        "agentContextId": str,
        "expiresAt": datetime,
        "createdAt": datetime,
        "updatedAt": datetime,
        "statusReason": StatusReasonTypeDef,
        "id": str,
        "triggeringPolicies": list[TriggeringPolicyTypeDef],
        "ResponseMetadata": ResponseMetadataTypeDef,
    },
)
GetCurationProposalResponseTypeDef = TypedDict(
    "GetCurationProposalResponseTypeDef",
    {
        "changeSetId": str,
        "title": str,
        "generatedBy": ActivityType,
        "revisionId": str,
        "status": CurationProposalStatusType,
        "statusReasonCode": StatusReasonCodeType,
        "accessControl": AccessControlType,
        "agentContextId": str,
        "expiresAt": datetime,
        "createdAt": datetime,
        "updatedAt": datetime,
        "statusReason": StatusReasonTypeDef,
        "id": str,
        "triggeringPolicies": list[TriggeringPolicyTypeDef],
        "ResponseMetadata": ResponseMetadataTypeDef,
    },
)
RejectCurationProposalResponseTypeDef = TypedDict(
    "RejectCurationProposalResponseTypeDef",
    {
        "changeSetId": str,
        "title": str,
        "generatedBy": ActivityType,
        "revisionId": str,
        "status": CurationProposalStatusType,
        "statusReasonCode": StatusReasonCodeType,
        "accessControl": AccessControlType,
        "agentContextId": str,
        "expiresAt": datetime,
        "createdAt": datetime,
        "updatedAt": datetime,
        "statusReason": StatusReasonTypeDef,
        "id": str,
        "triggeringPolicies": list[TriggeringPolicyTypeDef],
        "ResponseMetadata": ResponseMetadataTypeDef,
    },
)


class AccessConfigTypeDef(TypedDict):
    iamRole: NotRequired[IamRoleAccessTypeDef]


class AccessControlConfigTypeDef(TypedDict):
    accessControlList: NotRequired[Sequence[AccessControlEntryTypeDef]]


AgentContextSummaryTypeDef = TypedDict(
    "AgentContextSummaryTypeDef",
    {
        "id": str,
        "updatedAt": datetime,
        "arn": NotRequired[str],
        "name": NotRequired[str],
        "description": NotRequired[str],
        "status": NotRequired[AgentContextStatusType],
        "createdAt": NotRequired[datetime],
        "workforceSignInConfig": NotRequired[WorkforceSignInConfigTypeDef],
    },
)


class AgenticRetrieveActionTypeDef(TypedDict):
    inputQuery: NotRequired[str]
    sourceRetrievers: NotRequired[list[AgenticRetrieveSourceRetrieverTypeDef]]


class AgenticRetrieveRequestTypeDef(TypedDict):
    agentContextId: str
    messages: Sequence[MessageTypeDef]
    sessionId: NotRequired[str]
    analysisConfiguration: NotRequired[AnalysisConfigurationTypeDef]
    retrievalConfiguration: NotRequired[RetrievalConfigurationTypeDef]


class AgenticRetrieveStreamRequestTypeDef(TypedDict):
    agentContextId: str
    messages: Sequence[MessageTypeDef]
    sessionId: NotRequired[str]
    analysisConfiguration: NotRequired[AnalysisConfigurationTypeDef]
    retrievalConfiguration: NotRequired[StreamRetrievalConfigurationTypeDef]


AnyValueUnionTypeDef = Union[AnyValueTypeDef, AnyValueOutputTypeDef]


class InputDocumentTypeDef(TypedDict):
    name: str
    contentType: DocumentContentTypeType
    content: BlobTypeDef


class OntologyInductionDocumentTypeDef(TypedDict):
    name: str
    contentType: OntologyInductionDocumentContentTypeType
    content: BlobTypeDef


TaskSummaryTypeDef = TypedDict(
    "TaskSummaryTypeDef",
    {
        "id": str,
        "arn": str,
        "agentContextId": str,
        "type": TaskTypeType,
        "status": TaskStatusType,
        "createdAt": datetime,
        "updatedAt": datetime,
        "description": NotRequired[str],
        "statusReasonCode": NotRequired[TaskStatusReasonCodeType],
        "statusMessage": NotRequired[str],
        "statistics": NotRequired[TaskStatisticsTypeDef],
    },
)


class TaskOutputTypeDef(TypedDict):
    changeSet: NotRequired[ChangeSetReferenceTypeDef]


class GlueConnectionMappingOutputTypeDef(TypedDict):
    path: list[PathSegmentTypeDef]
    glueConnectionArn: str


class GlueConnectionMappingTypeDef(TypedDict):
    path: Sequence[PathSegmentTypeDef]
    glueConnectionArn: str


class ResourceSelectorOutputTypeDef(TypedDict):
    path: list[PathSegmentTypeDef]


class ResourceSelectorTypeDef(TypedDict):
    path: Sequence[PathSegmentTypeDef]


CreateOntologyResponseTypeDef = TypedDict(
    "CreateOntologyResponseTypeDef",
    {
        "id": str,
        "arn": str,
        "updatedAt": datetime,
        "name": str,
        "description": str,
        "version": str,
        "validationIssues": list[OntologyValidationIssueTypeDef],
        "ResponseMetadata": ResponseMetadataTypeDef,
    },
)
GetOntologyResponseTypeDef = TypedDict(
    "GetOntologyResponseTypeDef",
    {
        "arn": str,
        "version": str,
        "template": str,
        "createdAt": datetime,
        "publishedAt": datetime,
        "name": str,
        "description": str,
        "derivationVersion": str,
        "id": str,
        "status": OntologyStatusType,
        "updatedAt": datetime,
        "ontologyInductionId": str,
        "source": str,
        "sourceFormat": Literal["TURTLE"],
        "revisionId": str,
        "validationIssues": list[OntologyValidationIssueTypeDef],
        "ResponseMetadata": ResponseMetadataTypeDef,
    },
)


class ListCurationPoliciesResponseTypeDef(TypedDict):
    items: list[CurationPolicySummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class DataFilterOutputTypeDef(TypedDict):
    filters: NotRequired[list[FilterOutputTypeDef]]


DataSourceReferenceTypeDef = TypedDict(
    "DataSourceReferenceTypeDef",
    {
        "type": ConnectionTypeType,
        "location": DataSourceLocationTypeDef,
    },
)


class EntityTypeDef(TypedDict):
    nodeId: NotRequired[str]
    edgeId: NotRequired[EdgeIdentifierTypeDef]


class PathEdgeTypeDef(TypedDict):
    edgeId: EdgeIdentifierTypeDef
    properties: NotRequired[dict[str, AnyValueOutputTypeDef]]


class ReferenceTypeDef(TypedDict):
    nodeId: NotRequired[str]
    edgeId: NotRequired[EdgeIdentifierTypeDef]
    documentId: NotRequired[str]


class SearchAgentContextResultEntityTypeDef(TypedDict):
    entityType: EntityTypeType
    score: float
    nodeId: NotRequired[str]
    edgeId: NotRequired[EdgeIdentifierTypeDef]
    summary: NotRequired[str]
    properties: NotRequired[dict[str, AnyValueOutputTypeDef]]


class FilterAttributeTypeDef(TypedDict):
    key: str
    value: FilterValueTypeDef


class FilterTypeDef(TypedDict):
    fileType: NotRequired[str]
    excludeTags: NotRequired[Sequence[str]]
    includeTags: NotRequired[Sequence[str]]
    updatedAfter: NotRequired[TimestampTypeDef]
    createdAfter: NotRequired[TimestampTypeDef]
    maxDocumentSizeBytes: NotRequired[int]


class ImportDataDictionaryTaskSummaryTypeDef(TypedDict):
    documents: list[TaskDocumentTypeDef]


class ImportVerifiedQueriesTaskSummaryTypeDef(TypedDict):
    documents: list[TaskDocumentTypeDef]


class ImportOntologyTaskConfigurationTypeDef(TypedDict):
    ontologies: Sequence[OntologyReferenceTypeDef]


class ImportOntologyTaskSummaryTypeDef(TypedDict):
    ontologies: list[OntologyReferenceSummaryTypeDef]


class ListAgentContextsRequestPaginateTypeDef(TypedDict):
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListChangeSetOperationsRequestPaginateTypeDef(TypedDict):
    changeSetId: str
    agentContextId: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListChangeSetsRequestPaginateTypeDef(TypedDict):
    agentContextId: str
    status: ChangeSetStatusType
    accessControl: NotRequired[AccessControlType]
    generatedBy: NotRequired[ActivityType]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListConnectionsRequestPaginateTypeDef(TypedDict):
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListCurationPoliciesRequestPaginateTypeDef(TypedDict):
    agentContextId: NotRequired[str]
    status: NotRequired[CurationPolicyStatusFilterType]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListCurationProposalsRequestPaginateTypeDef(TypedDict):
    agentContextId: str
    status: CurationProposalStatusType
    accessControl: NotRequired[AccessControlType]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListOntologiesRequestPaginateTypeDef(TypedDict):
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListOntologyInductionsRequestPaginateTypeDef(TypedDict):
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


ListTasksRequestPaginateTypeDef = TypedDict(
    "ListTasksRequestPaginateTypeDef",
    {
        "agentContextId": str,
        "status": NotRequired[TaskStatusType],
        "type": NotRequired[TaskTypeType],
        "PaginationConfig": NotRequired[PaginatorConfigTypeDef],
    },
)


class ListOntologiesResponseTypeDef(TypedDict):
    items: list[OntologySummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class ListOntologyInductionsResponseTypeDef(TypedDict):
    items: list[OntologyInductionSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class OntologyInductionInputConfigSummaryTypeDef(TypedDict):
    documents: NotRequired[list[OntologyInductionDocumentSummaryTypeDef]]


class RetrievedContextTypeDef(TypedDict):
    entityType: RetrievedContextEntityTypeType
    nodeId: NotRequired[str]
    edgeId: NotRequired[EdgeIdentifierTypeDef]
    documentId: NotRequired[str]
    summary: NotRequired[str]
    content: NotRequired[RetrievedContextContentTypeDef]
    properties: NotRequired[dict[str, AnyValueOutputTypeDef]]


class SqlQueryTypeDef(TypedDict):
    statement: str
    tables: Sequence[SqlTableReferenceTypeDef]


class SqlRowTypeDef(TypedDict):
    values: list[SqlValueTypeDef]


class TraverseAgentContextRequestPaginateTypeDef(TypedDict):
    agentContextId: str
    nodeId: str
    traversalStrategy: TraversalStrategyTypeDef
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class TraverseAgentContextRequestTypeDef(TypedDict):
    agentContextId: str
    nodeId: str
    traversalStrategy: TraversalStrategyTypeDef
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class ListChangeSetsResponseTypeDef(TypedDict):
    items: list[ChangeSetSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class ListCurationProposalsResponseTypeDef(TypedDict):
    items: list[CurationProposalSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


PutTraceRequestTypeDef = TypedDict(
    "PutTraceRequestTypeDef",
    {
        "format": TraceFormatType,
        "traceDocuments": Sequence[BlobTypeDef],
        "agentContextArns": Sequence[str],
        "sessionId": NotRequired[str],
        "clientToken": NotRequired[str],
        "traceMetadata": NotRequired[Mapping[str, str]],
        "accessControlConfig": NotRequired[AccessControlConfigTypeDef],
    },
)


class ListAgentContextsResponseTypeDef(TypedDict):
    items: list[AgentContextSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class AgenticRetrieveTraceEventAttributesTypeDef(TypedDict):
    step: AgenticRetrieveStepType
    status: AgenticRetrieveStepStatusType
    message: str
    actions: NotRequired[list[AgenticRetrieveActionTypeDef]]
    warnings: NotRequired[list[AgenticRetrieveWarningTypeDef]]
    failures: NotRequired[list[AgenticRetrieveFailureTypeDef]]


class ImportDataDictionaryTaskConfigurationTypeDef(TypedDict):
    documents: Sequence[InputDocumentTypeDef]


class ImportVerifiedQueriesTaskConfigurationTypeDef(TypedDict):
    documents: Sequence[InputDocumentTypeDef]


class OntologyInductionInputConfigTypeDef(TypedDict):
    documents: NotRequired[Sequence[OntologyInductionDocumentTypeDef]]


class ListTasksResponseTypeDef(TypedDict):
    items: list[TaskSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


GlueConnectionMappingUnionTypeDef = Union[
    GlueConnectionMappingTypeDef, GlueConnectionMappingOutputTypeDef
]


class DataSourceScopeOutputTypeDef(TypedDict):
    selectors: NotRequired[list[ResourceSelectorOutputTypeDef]]


class DataSourceScopeTypeDef(TypedDict):
    selectors: NotRequired[Sequence[ResourceSelectorTypeDef]]


ConnectionMappingOutputTypeDef = TypedDict(
    "ConnectionMappingOutputTypeDef",
    {
        "connectionId": str,
        "ontologyMappings": list[OntologyMappingTypeDef],
        "dataFilter": NotRequired[DataFilterOutputTypeDef],
        "extractionDepth": NotRequired[str],
        "pathSegments": NotRequired[list[PathSegmentTypeDef]],
        "type": NotRequired[ConnectionTypeType],
    },
)


class DeleteOperationOutputTypeDef(TypedDict):
    entity: EntityTypeDef
    properties: NotRequired[dict[str, AnyValueOutputTypeDef]]


class DeleteOperationTypeDef(TypedDict):
    entity: EntityTypeDef
    properties: NotRequired[Mapping[str, AnyValueUnionTypeDef]]


class PutOperationOutputTypeDef(TypedDict):
    properties: dict[str, AnyValueOutputTypeDef]
    entity: NotRequired[EntityTypeDef]


class PutOperationTypeDef(TypedDict):
    properties: Mapping[str, AnyValueTypeDef]
    entity: NotRequired[EntityTypeDef]


class UpdateOperationOutputTypeDef(TypedDict):
    entity: EntityTypeDef
    properties: dict[str, AnyValueOutputTypeDef]


class UpdateOperationTypeDef(TypedDict):
    entity: EntityTypeDef
    properties: Mapping[str, AnyValueUnionTypeDef]


class NeighborNodeTypeDef(TypedDict):
    nodeId: str
    depth: int
    properties: NotRequired[dict[str, AnyValueOutputTypeDef]]
    pathEdges: NotRequired[list[PathEdgeTypeDef]]


class CitationTypeDef(TypedDict):
    startIndex: int
    endIndex: int
    references: list[ReferenceTypeDef]


class SearchAgentContextResponseTypeDef(TypedDict):
    items: list[SearchAgentContextResultEntityTypeDef]
    authorizationRequired: AuthorizationRequiredTypeDef
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


SearchFilterPaginatorTypeDef = TypedDict(
    "SearchFilterPaginatorTypeDef",
    {
        "equalTo": NotRequired[FilterAttributeTypeDef],
        "notEqualTo": NotRequired[FilterAttributeTypeDef],
        "greaterThan": NotRequired[FilterAttributeTypeDef],
        "greaterThanOrEqualTo": NotRequired[FilterAttributeTypeDef],
        "lessThan": NotRequired[FilterAttributeTypeDef],
        "lessThanOrEqualTo": NotRequired[FilterAttributeTypeDef],
        "in": NotRequired[FilterAttributeTypeDef],
        "andAll": NotRequired[Sequence[Mapping[str, Any]]],
    },
)
SearchFilterTypeDef = TypedDict(
    "SearchFilterTypeDef",
    {
        "equalTo": NotRequired[FilterAttributeTypeDef],
        "notEqualTo": NotRequired[FilterAttributeTypeDef],
        "greaterThan": NotRequired[FilterAttributeTypeDef],
        "greaterThanOrEqualTo": NotRequired[FilterAttributeTypeDef],
        "lessThan": NotRequired[FilterAttributeTypeDef],
        "lessThanOrEqualTo": NotRequired[FilterAttributeTypeDef],
        "in": NotRequired[FilterAttributeTypeDef],
        "andAll": NotRequired[Sequence[Mapping[str, Any]]],
    },
)
FilterUnionTypeDef = Union[FilterTypeDef, FilterOutputTypeDef]


class TaskInputConfigurationSummaryTypeDef(TypedDict):
    importDataDictionary: NotRequired[ImportDataDictionaryTaskSummaryTypeDef]
    importVerifiedQueries: NotRequired[ImportVerifiedQueriesTaskSummaryTypeDef]
    importOntology: NotRequired[ImportOntologyTaskSummaryTypeDef]


GetOntologyInductionResponseTypeDef = TypedDict(
    "GetOntologyInductionResponseTypeDef",
    {
        "id": str,
        "arn": str,
        "status": OntologyInductionStatusType,
        "failure": OntologyInductionFailureTypeDef,
        "ontologyName": str,
        "ontologyDescription": str,
        "ontologyId": str,
        "ontologyArn": str,
        "createdAt": datetime,
        "updatedAt": datetime,
        "seedOntologyId": str,
        "prompt": str,
        "inputConfig": OntologyInductionInputConfigSummaryTypeDef,
        "ResponseMetadata": ResponseMetadataTypeDef,
    },
)


class SqlDataQueryTypeDef(TypedDict):
    sql: NotRequired[SqlQueryTypeDef]


class ExecuteSqlResponseTypeDef(TypedDict):
    columnMetadata: list[SqlColumnMetadataTypeDef]
    rows: list[SqlRowTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


AgenticRetrieveTraceEventTypeDef = TypedDict(
    "AgenticRetrieveTraceEventTypeDef",
    {
        "id": str,
        "occurredAt": datetime,
        "attributes": AgenticRetrieveTraceEventAttributesTypeDef,
    },
)


class TaskInputConfigurationTypeDef(TypedDict):
    importDataDictionary: NotRequired[ImportDataDictionaryTaskConfigurationTypeDef]
    importVerifiedQueries: NotRequired[ImportVerifiedQueriesTaskConfigurationTypeDef]
    importOntology: NotRequired[ImportOntologyTaskConfigurationTypeDef]


class StartOntologyInductionRequestTypeDef(TypedDict):
    ontologyName: str
    inputConfig: OntologyInductionInputConfigTypeDef
    clientToken: NotRequired[str]
    ontologyDescription: NotRequired[str]
    seedOntologyId: NotRequired[str]
    prompt: NotRequired[str]
    tags: NotRequired[Mapping[str, str]]
    ontologyTags: NotRequired[Mapping[str, str]]


ConnectionSummaryTypeDef = TypedDict(
    "ConnectionSummaryTypeDef",
    {
        "id": str,
        "arn": NotRequired[str],
        "name": NotRequired[str],
        "type": NotRequired[ConnectionTypeType],
        "status": NotRequired[ConnectionStatusType],
        "createdAt": NotRequired[datetime],
        "updatedAt": NotRequired[datetime],
        "dataSource": NotRequired[DataSourceReferenceTypeDef],
        "scope": NotRequired[DataSourceScopeOutputTypeDef],
    },
)
CreateConnectionResponseTypeDef = TypedDict(
    "CreateConnectionResponseTypeDef",
    {
        "id": str,
        "arn": str,
        "name": str,
        "dataSource": DataSourceReferenceTypeDef,
        "scope": DataSourceScopeOutputTypeDef,
        "accessConfig": AccessConfigTypeDef,
        "syncSchedule": SyncScheduleTypeDef,
        "ingestionConfig": IngestionConfigTypeDef,
        "glueConnectionMappings": list[GlueConnectionMappingOutputTypeDef],
        "status": ConnectionStatusType,
        "failure": ConnectionFailureTypeDef,
        "subStatus": ResourceSubStatusType,
        "createdAt": datetime,
        "updatedAt": datetime,
        "ResponseMetadata": ResponseMetadataTypeDef,
    },
)
GetConnectionResponseTypeDef = TypedDict(
    "GetConnectionResponseTypeDef",
    {
        "id": str,
        "arn": str,
        "name": str,
        "dataSource": DataSourceReferenceTypeDef,
        "scope": DataSourceScopeOutputTypeDef,
        "accessConfig": AccessConfigTypeDef,
        "syncSchedule": SyncScheduleTypeDef,
        "ingestionConfig": IngestionConfigTypeDef,
        "glueConnectionMappings": list[GlueConnectionMappingOutputTypeDef],
        "status": ConnectionStatusType,
        "failure": ConnectionFailureTypeDef,
        "subStatus": ResourceSubStatusType,
        "createdAt": datetime,
        "updatedAt": datetime,
        "ResponseMetadata": ResponseMetadataTypeDef,
    },
)
UpdateConnectionResponseTypeDef = TypedDict(
    "UpdateConnectionResponseTypeDef",
    {
        "id": str,
        "arn": str,
        "name": str,
        "dataSource": DataSourceReferenceTypeDef,
        "scope": DataSourceScopeOutputTypeDef,
        "accessConfig": AccessConfigTypeDef,
        "syncSchedule": SyncScheduleTypeDef,
        "ingestionConfig": IngestionConfigTypeDef,
        "glueConnectionMappings": list[GlueConnectionMappingOutputTypeDef],
        "status": ConnectionStatusType,
        "failure": ConnectionFailureTypeDef,
        "subStatus": ResourceSubStatusType,
        "createdAt": datetime,
        "updatedAt": datetime,
        "ResponseMetadata": ResponseMetadataTypeDef,
    },
)
DataSourceScopeUnionTypeDef = Union[DataSourceScopeTypeDef, DataSourceScopeOutputTypeDef]
CreateAgentContextResponseTypeDef = TypedDict(
    "CreateAgentContextResponseTypeDef",
    {
        "id": str,
        "arn": str,
        "name": str,
        "description": str,
        "status": AgentContextStatusType,
        "createdAt": datetime,
        "updatedAt": datetime,
        "connectionMappings": list[ConnectionMappingOutputTypeDef],
        "encryptionConfig": EncryptionConfigTypeDef,
        "traceAnalysisConfig": TraceAnalysisConfigTypeDef,
        "workforceSignInConfig": WorkforceSignInConfigTypeDef,
        "entityResolutionConfig": EntityResolutionConfigTypeDef,
        "mcpServerUrl": str,
        "trustedIdentitySources": list[TrustedIdentitySourceTypeDef],
        "ResponseMetadata": ResponseMetadataTypeDef,
    },
)
GetAgentContextResponseTypeDef = TypedDict(
    "GetAgentContextResponseTypeDef",
    {
        "id": str,
        "arn": str,
        "name": str,
        "description": str,
        "status": AgentContextStatusType,
        "createdAt": datetime,
        "updatedAt": datetime,
        "connectionMappings": list[ConnectionMappingOutputTypeDef],
        "encryptionConfig": EncryptionConfigTypeDef,
        "traceAnalysisConfig": TraceAnalysisConfigTypeDef,
        "workforceSignInConfig": WorkforceSignInConfigTypeDef,
        "entityResolutionConfig": EntityResolutionConfigTypeDef,
        "mcpServerUrl": str,
        "trustedIdentitySources": list[TrustedIdentitySourceTypeDef],
        "ResponseMetadata": ResponseMetadataTypeDef,
    },
)
UpdateAgentContextResponseTypeDef = TypedDict(
    "UpdateAgentContextResponseTypeDef",
    {
        "id": str,
        "arn": str,
        "name": str,
        "description": str,
        "status": AgentContextStatusType,
        "createdAt": datetime,
        "updatedAt": datetime,
        "connectionMappings": list[ConnectionMappingOutputTypeDef],
        "encryptionConfig": EncryptionConfigTypeDef,
        "traceAnalysisConfig": TraceAnalysisConfigTypeDef,
        "workforceSignInConfig": WorkforceSignInConfigTypeDef,
        "entityResolutionConfig": EntityResolutionConfigTypeDef,
        "mcpServerUrl": str,
        "trustedIdentitySources": list[TrustedIdentitySourceTypeDef],
        "ResponseMetadata": ResponseMetadataTypeDef,
    },
)
DeleteOperationUnionTypeDef = Union[DeleteOperationTypeDef, DeleteOperationOutputTypeDef]
PutOperationUnionTypeDef = Union[PutOperationTypeDef, PutOperationOutputTypeDef]


class ChangeSetOperationOutputTypeDef(TypedDict):
    put: NotRequired[PutOperationOutputTypeDef]
    update: NotRequired[UpdateOperationOutputTypeDef]
    delete: NotRequired[DeleteOperationOutputTypeDef]


UpdateOperationUnionTypeDef = Union[UpdateOperationTypeDef, UpdateOperationOutputTypeDef]


class TraverseAgentContextResponseTypeDef(TypedDict):
    items: list[NeighborNodeTypeDef]
    authorizationRequired: AuthorizationRequiredTypeDef
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class AgenticRetrieveResponseTypeDef(TypedDict):
    retrievedContext: list[RetrievedContextTypeDef]
    answer: str
    citations: list[CitationTypeDef]
    authorizationRequired: AuthorizationRequiredTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class AgenticRetrieveResultEventTypeDef(TypedDict):
    retrievedContext: list[RetrievedContextTypeDef]
    answer: NotRequired[str]
    citations: NotRequired[list[CitationTypeDef]]


SearchAgentContextRequestPaginateTypeDef = TypedDict(
    "SearchAgentContextRequestPaginateTypeDef",
    {
        "agentContextId": str,
        "query": str,
        "searchType": SearchAgentContextTypeType,
        "filter": NotRequired[SearchFilterPaginatorTypeDef],
        "PaginationConfig": NotRequired[PaginatorConfigTypeDef],
    },
)
SearchAgentContextRequestTypeDef = TypedDict(
    "SearchAgentContextRequestTypeDef",
    {
        "agentContextId": str,
        "query": str,
        "searchType": SearchAgentContextTypeType,
        "maxResults": NotRequired[int],
        "nextToken": NotRequired[str],
        "filter": NotRequired[SearchFilterTypeDef],
    },
)


class DataFilterTypeDef(TypedDict):
    filters: NotRequired[Sequence[FilterUnionTypeDef]]


CancelTaskResponseTypeDef = TypedDict(
    "CancelTaskResponseTypeDef",
    {
        "id": str,
        "arn": str,
        "agentContextId": str,
        "type": TaskTypeType,
        "status": TaskStatusType,
        "description": str,
        "createdAt": datetime,
        "updatedAt": datetime,
        "statusReasonCode": TaskStatusReasonCodeType,
        "statusMessage": str,
        "statistics": TaskStatisticsTypeDef,
        "inputConfiguration": TaskInputConfigurationSummaryTypeDef,
        "outputs": list[TaskOutputTypeDef],
        "ResponseMetadata": ResponseMetadataTypeDef,
    },
)
GetTaskResponseTypeDef = TypedDict(
    "GetTaskResponseTypeDef",
    {
        "id": str,
        "arn": str,
        "agentContextId": str,
        "type": TaskTypeType,
        "status": TaskStatusType,
        "description": str,
        "createdAt": datetime,
        "updatedAt": datetime,
        "statusReasonCode": TaskStatusReasonCodeType,
        "statusMessage": str,
        "statistics": TaskStatisticsTypeDef,
        "inputConfiguration": TaskInputConfigurationSummaryTypeDef,
        "outputs": list[TaskOutputTypeDef],
        "ResponseMetadata": ResponseMetadataTypeDef,
    },
)
StartTaskResponseTypeDef = TypedDict(
    "StartTaskResponseTypeDef",
    {
        "id": str,
        "arn": str,
        "agentContextId": str,
        "type": TaskTypeType,
        "status": TaskStatusType,
        "description": str,
        "createdAt": datetime,
        "updatedAt": datetime,
        "statusReasonCode": TaskStatusReasonCodeType,
        "statusMessage": str,
        "statistics": TaskStatisticsTypeDef,
        "inputConfiguration": TaskInputConfigurationSummaryTypeDef,
        "outputs": list[TaskOutputTypeDef],
        "ResponseMetadata": ResponseMetadataTypeDef,
    },
)


class ExecuteSqlRequestTypeDef(TypedDict):
    agentContextId: str
    connectionId: str
    query: SqlDataQueryTypeDef


class StartTaskRequestTypeDef(TypedDict):
    agentContextId: str
    inputConfiguration: TaskInputConfigurationTypeDef
    clientToken: NotRequired[str]
    description: NotRequired[str]
    accessControlConfig: NotRequired[AccessControlConfigTypeDef]


class ListConnectionsResponseTypeDef(TypedDict):
    items: list[ConnectionSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class CreateConnectionRequestTypeDef(TypedDict):
    name: str
    dataSource: DataSourceReferenceTypeDef
    ingestionConfig: IngestionConfigTypeDef
    clientToken: NotRequired[str]
    scope: NotRequired[DataSourceScopeUnionTypeDef]
    accessConfig: NotRequired[AccessConfigTypeDef]
    syncSchedule: NotRequired[SyncScheduleTypeDef]
    glueConnectionMappings: NotRequired[Sequence[GlueConnectionMappingUnionTypeDef]]
    publish: NotRequired[bool]
    acknowledgements: NotRequired[Sequence[str]]
    tags: NotRequired[Mapping[str, str]]


class UpdateConnectionRequestTypeDef(TypedDict):
    connectionId: str
    ingestionConfig: IngestionConfigTypeDef
    name: NotRequired[str]
    scope: NotRequired[DataSourceScopeUnionTypeDef]
    accessConfig: NotRequired[AccessConfigTypeDef]
    syncSchedule: NotRequired[SyncScheduleTypeDef]
    glueConnectionMappings: NotRequired[Sequence[GlueConnectionMappingUnionTypeDef]]
    publish: NotRequired[bool]


class ListChangeSetOperationsResponseTypeDef(TypedDict):
    items: list[ChangeSetOperationOutputTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class ChangeSetOperationTypeDef(TypedDict):
    put: NotRequired[PutOperationUnionTypeDef]
    update: NotRequired[UpdateOperationUnionTypeDef]
    delete: NotRequired[DeleteOperationUnionTypeDef]


class AgenticRetrieveStreamOutputTypeDef(TypedDict):
    traceEvent: NotRequired[AgenticRetrieveTraceEventTypeDef]
    responseEvent: NotRequired[AgenticRetrieveResponseEventTypeDef]
    result: NotRequired[AgenticRetrieveResultEventTypeDef]
    accessDeniedException: NotRequired[AccessDeniedExceptionTypeDef]
    resourceNotFoundException: NotRequired[ResourceNotFoundExceptionTypeDef]
    internalServerException: NotRequired[InternalServerExceptionTypeDef]


DataFilterUnionTypeDef = Union[DataFilterTypeDef, DataFilterOutputTypeDef]
ChangeSetOperationUnionTypeDef = Union[ChangeSetOperationTypeDef, ChangeSetOperationOutputTypeDef]


class AgenticRetrieveStreamResponseTypeDef(TypedDict):
    stream: AioEventStream[AgenticRetrieveStreamOutputTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


ConnectionMappingTypeDef = TypedDict(
    "ConnectionMappingTypeDef",
    {
        "connectionId": str,
        "ontologyMappings": Sequence[OntologyMappingTypeDef],
        "dataFilter": NotRequired[DataFilterUnionTypeDef],
        "extractionDepth": NotRequired[str],
        "pathSegments": NotRequired[Sequence[PathSegmentTypeDef]],
        "type": NotRequired[ConnectionTypeType],
    },
)


class CreateChangeSetRequestTypeDef(TypedDict):
    agentContextId: str
    operations: Sequence[ChangeSetOperationUnionTypeDef]
    clientToken: NotRequired[str]
    accessControlConfig: NotRequired[AccessControlConfigTypeDef]


class UpdateChangeSetRequestTypeDef(TypedDict):
    changeSetId: str
    agentContextId: str
    changeSetVersion: int
    operationsToRemove: Sequence[ChangeSetOperationUnionTypeDef]
    clientToken: NotRequired[str]


ConnectionMappingUnionTypeDef = Union[ConnectionMappingTypeDef, ConnectionMappingOutputTypeDef]


class CreateAgentContextRequestTypeDef(TypedDict):
    connectionMappings: Sequence[ConnectionMappingUnionTypeDef]
    clientToken: NotRequired[str]
    name: NotRequired[str]
    description: NotRequired[str]
    traceAnalysisConfig: NotRequired[TraceAnalysisConfigTypeDef]
    workforceSignInConfig: NotRequired[WorkforceSignInConfigTypeDef]
    entityResolutionConfig: NotRequired[EntityResolutionConfigTypeDef]
    trustedIdentitySources: NotRequired[Sequence[TrustedIdentitySourceTypeDef]]
    tags: NotRequired[Mapping[str, str]]
    curationPolicyIds: NotRequired[Sequence[str]]


class UpdateAgentContextRequestTypeDef(TypedDict):
    agentContextId: str
    name: NotRequired[str]
    description: NotRequired[str]
    connectionMappings: NotRequired[Sequence[ConnectionMappingUnionTypeDef]]
    traceAnalysisConfig: NotRequired[TraceAnalysisConfigTypeDef]
    workforceSignInConfig: NotRequired[WorkforceSignInConfigTypeDef]
    entityResolutionConfig: NotRequired[EntityResolutionConfigTypeDef]
    trustedIdentitySources: NotRequired[Sequence[TrustedIdentitySourceTypeDef]]
