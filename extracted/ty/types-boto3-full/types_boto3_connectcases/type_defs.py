"""
Type annotations for connectcases service type definitions.

[Documentation](https://youtype.github.io/types_boto3_docs/types_boto3_connectcases/type_defs/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from types_boto3_connectcases.type_defs import AuditEventFieldValueUnionTypeDef

    data: AuditEventFieldValueUnionTypeDef = ...
    ```
"""

from __future__ import annotations

import sys
from collections.abc import Mapping, Sequence
from datetime import datetime
from typing import Any, Union

from .literals import (
    AuditEventTypeType,
    AutoIncludeFieldsType,
    DomainStatusType,
    FieldNamespaceType,
    FieldTypeType,
    IdentifierTypeType,
    MergeStatusType,
    OrderType,
    RelatedItemTypeType,
    RuleTypeType,
    SearchAllRelatedItemsSortPropertyType,
    SlaStatusType,
    TemplateStatusType,
)

if sys.version_info >= (3, 12):
    from typing import Literal, NotRequired, TypedDict
else:
    from typing_extensions import Literal, NotRequired, TypedDict


__all__ = (
    "AuditEventFieldTypeDef",
    "AuditEventFieldValueUnionTypeDef",
    "AuditEventPerformedByTypeDef",
    "AuditEventTypeDef",
    "AuditMergeMetadataTypeDef",
    "BasicLayoutOutputTypeDef",
    "BasicLayoutTypeDef",
    "BatchCreateRelatedItemErrorEntryTypeDef",
    "BatchCreateRelatedItemIdentifierTypeDef",
    "BatchCreateRelatedItemRequestTypeDef",
    "BatchCreateRelatedItemResponseTypeDef",
    "BatchCreateRelatedItemSuccessEntryTypeDef",
    "BatchGetCaseRuleRequestTypeDef",
    "BatchGetCaseRuleResponseTypeDef",
    "BatchGetFieldRequestTypeDef",
    "BatchGetFieldResponseTypeDef",
    "BatchPutFieldOptionsRequestTypeDef",
    "BatchPutFieldOptionsResponseTypeDef",
    "BatchUpdateCaseErrorEntryTypeDef",
    "BatchUpdateCaseIdentifierTypeDef",
    "BatchUpdateCaseRequestTypeDef",
    "BatchUpdateCaseResponseTypeDef",
    "BatchUpdateCaseSuccessEntryTypeDef",
    "BooleanConditionOutputTypeDef",
    "BooleanConditionTypeDef",
    "BooleanOperandsOutputTypeDef",
    "BooleanOperandsTypeDef",
    "CaseEventIncludedDataOutputTypeDef",
    "CaseEventIncludedDataTypeDef",
    "CaseFilterPaginatorTypeDef",
    "CaseFilterTypeDef",
    "CaseIdentifierTypeDef",
    "CaseIdentifierUnionTypeDef",
    "CaseRuleDetailsOutputTypeDef",
    "CaseRuleDetailsTypeDef",
    "CaseRuleDetailsUnionTypeDef",
    "CaseRuleErrorTypeDef",
    "CaseRuleIdentifierTypeDef",
    "CaseRuleSummaryTypeDef",
    "CaseSummaryTypeDef",
    "CommentContentTypeDef",
    "CommentUpdateContentTypeDef",
    "CompoundConditionOutputTypeDef",
    "CompoundConditionTypeDef",
    "ConnectCaseContentTypeDef",
    "ConnectCaseFilterTypeDef",
    "ConnectCaseInputContentTypeDef",
    "ContactContentTypeDef",
    "ContactFilterTypeDef",
    "ContactTypeDef",
    "CreateCaseRequestTypeDef",
    "CreateCaseResponseTypeDef",
    "CreateCaseRuleRequestTypeDef",
    "CreateCaseRuleResponseTypeDef",
    "CreateDomainRequestTypeDef",
    "CreateDomainResponseTypeDef",
    "CreateFieldRequestTypeDef",
    "CreateFieldResponseTypeDef",
    "CreateLayoutRequestTypeDef",
    "CreateLayoutResponseTypeDef",
    "CreateRelatedItemRequestTypeDef",
    "CreateRelatedItemResponseTypeDef",
    "CreateTemplateRequestTypeDef",
    "CreateTemplateResponseTypeDef",
    "CustomContentTypeDef",
    "CustomFieldsFilterPaginatorTypeDef",
    "CustomFieldsFilterTypeDef",
    "CustomFilterPaginatorTypeDef",
    "CustomFilterTypeDef",
    "CustomInputContentTypeDef",
    "CustomUpdateContentTypeDef",
    "DeleteCaseRequestTypeDef",
    "DeleteCaseRuleRequestTypeDef",
    "DeleteDomainRequestTypeDef",
    "DeleteFieldRequestTypeDef",
    "DeleteLayoutRequestTypeDef",
    "DeleteRelatedItemRequestTypeDef",
    "DeleteTemplateRequestTypeDef",
    "DomainSummaryTypeDef",
    "EmptyResponseMetadataTypeDef",
    "EventBridgeConfigurationOutputTypeDef",
    "EventBridgeConfigurationTypeDef",
    "EventBridgeConfigurationUnionTypeDef",
    "EventIncludedDataOutputTypeDef",
    "EventIncludedDataTypeDef",
    "FieldAttributesTypeDef",
    "FieldErrorTypeDef",
    "FieldFilterTypeDef",
    "FieldGroupOutputTypeDef",
    "FieldGroupTypeDef",
    "FieldIdentifierTypeDef",
    "FieldIdentifierUnionTypeDef",
    "FieldItemTypeDef",
    "FieldOptionErrorTypeDef",
    "FieldOptionTypeDef",
    "FieldOptionsCaseRuleOutputTypeDef",
    "FieldOptionsCaseRuleTypeDef",
    "FieldSummaryTypeDef",
    "FieldValueInputTypeDef",
    "FieldValueOutputTypeDef",
    "FieldValueTypeDef",
    "FieldValueUnionExtraTypeDef",
    "FieldValueUnionOutputTypeDef",
    "FieldValueUnionTypeDef",
    "FieldValueUnionUnionTypeDef",
    "FieldsConfigurationTypeDef",
    "FileContentTypeDef",
    "FileFilterTypeDef",
    "GetCaseAuditEventsRequestTypeDef",
    "GetCaseAuditEventsResponseTypeDef",
    "GetCaseEventConfigurationRequestTypeDef",
    "GetCaseEventConfigurationResponseTypeDef",
    "GetCaseRequestTypeDef",
    "GetCaseResponseTypeDef",
    "GetCaseRuleResponseTypeDef",
    "GetDomainRequestTypeDef",
    "GetDomainResponseTypeDef",
    "GetFieldResponseTypeDef",
    "GetLayoutRequestTypeDef",
    "GetLayoutResponseTypeDef",
    "GetMergeCasesStatusRequestTypeDef",
    "GetMergeCasesStatusResponseTypeDef",
    "GetTemplateRequestTypeDef",
    "GetTemplateResponseTypeDef",
    "HiddenCaseRuleOutputTypeDef",
    "HiddenCaseRuleTypeDef",
    "LayoutConfigurationTypeDef",
    "LayoutContentOutputTypeDef",
    "LayoutContentTypeDef",
    "LayoutContentUnionTypeDef",
    "LayoutSectionsOutputTypeDef",
    "LayoutSectionsTypeDef",
    "LayoutSummaryTypeDef",
    "ListCaseRulesRequestPaginateTypeDef",
    "ListCaseRulesRequestTypeDef",
    "ListCaseRulesResponseTypeDef",
    "ListCasesForContactRequestTypeDef",
    "ListCasesForContactResponseTypeDef",
    "ListDomainsRequestTypeDef",
    "ListDomainsResponseTypeDef",
    "ListFieldOptionsRequestTypeDef",
    "ListFieldOptionsResponseTypeDef",
    "ListFieldsRequestTypeDef",
    "ListFieldsResponseTypeDef",
    "ListLayoutsRequestTypeDef",
    "ListLayoutsResponseTypeDef",
    "ListTagsForResourceRequestTypeDef",
    "ListTagsForResourceResponseTypeDef",
    "ListTemplatesRequestTypeDef",
    "ListTemplatesResponseTypeDef",
    "OperandOneTypeDef",
    "OperandTwoOutputTypeDef",
    "OperandTwoTypeDef",
    "PaginatorConfigTypeDef",
    "ParentChildFieldOptionsMappingOutputTypeDef",
    "ParentChildFieldOptionsMappingTypeDef",
    "PutCaseEventConfigurationRequestTypeDef",
    "RelatedItemContentTypeDef",
    "RelatedItemEventIncludedDataTypeDef",
    "RelatedItemInputContentTypeDef",
    "RelatedItemTypeFilterPaginatorTypeDef",
    "RelatedItemTypeFilterTypeDef",
    "RelatedItemUpdateContentTypeDef",
    "RelatedItemsConfigurationTypeDef",
    "RequiredCaseRuleOutputTypeDef",
    "RequiredCaseRuleTypeDef",
    "RequiredFieldTypeDef",
    "ResponseMetadataTypeDef",
    "SearchAllRelatedItemsRequestPaginateTypeDef",
    "SearchAllRelatedItemsRequestTypeDef",
    "SearchAllRelatedItemsResponseItemTypeDef",
    "SearchAllRelatedItemsResponseTypeDef",
    "SearchAllRelatedItemsSortTypeDef",
    "SearchCasesRequestPaginateTypeDef",
    "SearchCasesRequestTypeDef",
    "SearchCasesResponseItemTypeDef",
    "SearchCasesResponseTypeDef",
    "SearchRelatedItemsRequestPaginateTypeDef",
    "SearchRelatedItemsRequestTypeDef",
    "SearchRelatedItemsResponseItemTypeDef",
    "SearchRelatedItemsResponseTypeDef",
    "SectionOutputTypeDef",
    "SectionTypeDef",
    "SlaConfigurationTypeDef",
    "SlaContentTypeDef",
    "SlaFilterTypeDef",
    "SlaInputConfigurationTypeDef",
    "SlaInputContentTypeDef",
    "SlaUpdateConfigurationTypeDef",
    "SlaUpdateContentTypeDef",
    "SortTypeDef",
    "StartMergeCasesRequestTypeDef",
    "TagFilterTypeDef",
    "TagPropagationConfigurationOutputTypeDef",
    "TagPropagationConfigurationTypeDef",
    "TagPropagationConfigurationUnionTypeDef",
    "TagResourceRequestTypeDef",
    "TagValueTypeDef",
    "TemplateRuleTypeDef",
    "TemplateSummaryTypeDef",
    "TextAttributesTypeDef",
    "UntagResourceRequestTypeDef",
    "UpdateCaseRequestTypeDef",
    "UpdateCaseRuleRequestTypeDef",
    "UpdateFieldRequestTypeDef",
    "UpdateLayoutRequestTypeDef",
    "UpdateRelatedItemRequestTypeDef",
    "UpdateRelatedItemResponseTypeDef",
    "UpdateTemplateRequestTypeDef",
    "UserUnionTypeDef",
)


class AuditEventFieldValueUnionTypeDef(TypedDict):
    stringValue: NotRequired[str]
    doubleValue: NotRequired[float]
    booleanValue: NotRequired[bool]
    emptyValue: NotRequired[dict[str, Any]]
    userArnValue: NotRequired[str]


class UserUnionTypeDef(TypedDict):
    userArn: NotRequired[str]
    customEntity: NotRequired[str]


class AuditMergeMetadataTypeDef(TypedDict):
    mergeEventId: str
    primaryCaseId: str
    secondaryCaseId: str


class CaseIdentifierTypeDef(TypedDict):
    caseId: NotRequired[str]
    referenceNumber: NotRequired[str]
    referenceId: NotRequired[str]


class CaseIdentifierUnionTypeDef(TypedDict):
    caseId: NotRequired[str]
    referenceId: NotRequired[str]


class ResponseMetadataTypeDef(TypedDict):
    RequestId: str
    HTTPStatusCode: int
    HTTPHeaders: dict[str, str]
    RetryAttempts: int
    HostId: NotRequired[str]


CaseRuleIdentifierTypeDef = TypedDict(
    "CaseRuleIdentifierTypeDef",
    {
        "id": NotRequired[str],
        "name": NotRequired[str],
    },
)
CaseRuleErrorTypeDef = TypedDict(
    "CaseRuleErrorTypeDef",
    {
        "id": str,
        "errorCode": str,
        "message": NotRequired[str],
    },
)
FieldIdentifierTypeDef = TypedDict(
    "FieldIdentifierTypeDef",
    {
        "id": NotRequired[str],
        "name": NotRequired[str],
    },
)
FieldErrorTypeDef = TypedDict(
    "FieldErrorTypeDef",
    {
        "id": str,
        "errorCode": str,
        "message": NotRequired[str],
    },
)


class FieldOptionTypeDef(TypedDict):
    name: str
    value: str
    active: bool


class FieldOptionErrorTypeDef(TypedDict):
    message: str
    errorCode: str
    value: str


class CompoundConditionOutputTypeDef(TypedDict):
    conditions: list[dict[str, Any]]


class CompoundConditionTypeDef(TypedDict):
    conditions: Sequence[Mapping[str, Any]]


class OperandOneTypeDef(TypedDict):
    fieldId: NotRequired[str]


class OperandTwoOutputTypeDef(TypedDict):
    stringValue: NotRequired[str]
    booleanValue: NotRequired[bool]
    doubleValue: NotRequired[float]
    emptyValue: NotRequired[dict[str, Any]]


class OperandTwoTypeDef(TypedDict):
    stringValue: NotRequired[str]
    booleanValue: NotRequired[bool]
    doubleValue: NotRequired[float]
    emptyValue: NotRequired[Mapping[str, Any]]


class CaseRuleSummaryTypeDef(TypedDict):
    caseRuleId: str
    name: str
    caseRuleArn: str
    ruleType: RuleTypeType
    description: NotRequired[str]


class CaseSummaryTypeDef(TypedDict):
    caseId: str
    templateId: str


class CommentContentTypeDef(TypedDict):
    body: str
    contentType: Literal["Text/Plain"]


class CommentUpdateContentTypeDef(TypedDict):
    body: str
    contentType: Literal["Text/Plain"]


class ConnectCaseContentTypeDef(TypedDict):
    caseId: str


class ConnectCaseFilterTypeDef(TypedDict):
    caseId: NotRequired[str]


class ConnectCaseInputContentTypeDef(TypedDict):
    caseId: str


class ContactContentTypeDef(TypedDict):
    contactArn: str
    channel: str
    connectedToSystemTime: datetime


class ContactFilterTypeDef(TypedDict):
    channel: NotRequired[Sequence[str]]
    contactArn: NotRequired[str]


class ContactTypeDef(TypedDict):
    contactArn: str


class CreateDomainRequestTypeDef(TypedDict):
    name: str


class LayoutConfigurationTypeDef(TypedDict):
    defaultLayout: NotRequired[str]
    defaultLayoutName: NotRequired[str]


class RequiredFieldTypeDef(TypedDict):
    fieldId: NotRequired[str]
    name: NotRequired[str]


class TemplateRuleTypeDef(TypedDict):
    caseRuleId: str
    fieldId: NotRequired[str]


class DeleteCaseRequestTypeDef(TypedDict):
    domainId: str
    caseId: str
    identifierType: NotRequired[IdentifierTypeType]


class DeleteCaseRuleRequestTypeDef(TypedDict):
    domainId: str
    caseRuleId: str
    identifierType: NotRequired[IdentifierTypeType]


class DeleteDomainRequestTypeDef(TypedDict):
    domainId: str


class DeleteFieldRequestTypeDef(TypedDict):
    domainId: str
    fieldId: str
    identifierType: NotRequired[IdentifierTypeType]


class DeleteLayoutRequestTypeDef(TypedDict):
    domainId: str
    layoutId: str
    identifierType: NotRequired[IdentifierTypeType]


class DeleteRelatedItemRequestTypeDef(TypedDict):
    domainId: str
    caseId: str
    relatedItemId: str
    identifierType: NotRequired[IdentifierTypeType]


class DeleteTemplateRequestTypeDef(TypedDict):
    domainId: str
    templateId: str
    identifierType: NotRequired[IdentifierTypeType]


class DomainSummaryTypeDef(TypedDict):
    domainId: str
    domainArn: str
    name: str


class RelatedItemEventIncludedDataTypeDef(TypedDict):
    includeContent: bool


class TextAttributesTypeDef(TypedDict):
    isMultiline: bool


FieldItemTypeDef = TypedDict(
    "FieldItemTypeDef",
    {
        "id": NotRequired[str],
        "name": NotRequired[str],
    },
)
FieldIdentifierUnionTypeDef = TypedDict(
    "FieldIdentifierUnionTypeDef",
    {
        "id": NotRequired[str],
        "name": NotRequired[str],
    },
)


class ParentChildFieldOptionsMappingOutputTypeDef(TypedDict):
    parentFieldOptionValue: str
    childFieldOptionValues: list[str]


class ParentChildFieldOptionsMappingTypeDef(TypedDict):
    parentFieldOptionValue: str
    childFieldOptionValues: Sequence[str]


class FieldValueUnionOutputTypeDef(TypedDict):
    stringValue: NotRequired[str]
    doubleValue: NotRequired[float]
    booleanValue: NotRequired[bool]
    emptyValue: NotRequired[dict[str, Any]]
    userArnValue: NotRequired[str]


class FieldValueUnionTypeDef(TypedDict):
    stringValue: NotRequired[str]
    doubleValue: NotRequired[float]
    booleanValue: NotRequired[bool]
    emptyValue: NotRequired[Mapping[str, Any]]
    userArnValue: NotRequired[str]


class FileContentTypeDef(TypedDict):
    fileArn: str


class FileFilterTypeDef(TypedDict):
    fileArn: NotRequired[str]


class GetCaseAuditEventsRequestTypeDef(TypedDict):
    caseId: str
    domainId: str
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class GetCaseEventConfigurationRequestTypeDef(TypedDict):
    domainId: str


class GetDomainRequestTypeDef(TypedDict):
    domainId: str


class GetLayoutRequestTypeDef(TypedDict):
    domainId: str
    layoutId: str
    identifierType: NotRequired[IdentifierTypeType]


class GetMergeCasesStatusRequestTypeDef(TypedDict):
    domainId: str
    caseId: str


class GetTemplateRequestTypeDef(TypedDict):
    domainId: str
    templateId: str
    identifierType: NotRequired[IdentifierTypeType]


class TagPropagationConfigurationOutputTypeDef(TypedDict):
    resourceType: Literal["Cases"]
    tagMap: dict[str, str]


class LayoutSummaryTypeDef(TypedDict):
    layoutId: str
    layoutArn: str
    name: str


class PaginatorConfigTypeDef(TypedDict):
    MaxItems: NotRequired[int]
    PageSize: NotRequired[int]
    StartingToken: NotRequired[str]


class ListCaseRulesRequestTypeDef(TypedDict):
    domainId: str
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class ListCasesForContactRequestTypeDef(TypedDict):
    domainId: str
    contactArn: str
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class ListDomainsRequestTypeDef(TypedDict):
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class ListFieldOptionsRequestTypeDef(TypedDict):
    domainId: str
    fieldId: str
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]
    values: NotRequired[Sequence[str]]


class ListFieldsRequestTypeDef(TypedDict):
    domainId: str
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class ListLayoutsRequestTypeDef(TypedDict):
    domainId: str
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class ListTagsForResourceRequestTypeDef(TypedDict):
    arn: str


class ListTemplatesRequestTypeDef(TypedDict):
    domainId: str
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]
    status: NotRequired[Sequence[TemplateStatusType]]


class SlaFilterTypeDef(TypedDict):
    name: NotRequired[str]
    status: NotRequired[SlaStatusType]


class RelatedItemsConfigurationTypeDef(TypedDict):
    comment: NotRequired[bool]
    connectCase: NotRequired[bool]
    contact: NotRequired[bool]
    custom: NotRequired[bool]


class SearchAllRelatedItemsSortTypeDef(TypedDict):
    sortProperty: SearchAllRelatedItemsSortPropertyType
    sortOrder: OrderType


class SortTypeDef(TypedDict):
    fieldId: str
    sortOrder: OrderType


class SlaUpdateConfigurationTypeDef(TypedDict):
    targetSlaMinutes: int


class TagValueTypeDef(TypedDict):
    key: NotRequired[str]
    value: NotRequired[str]


class TagPropagationConfigurationTypeDef(TypedDict):
    resourceType: Literal["Cases"]
    tagMap: Mapping[str, str]


class TagResourceRequestTypeDef(TypedDict):
    arn: str
    tags: Mapping[str, str]


class UntagResourceRequestTypeDef(TypedDict):
    arn: str
    tagKeys: Sequence[str]


class AuditEventFieldTypeDef(TypedDict):
    eventFieldId: str
    newValue: AuditEventFieldValueUnionTypeDef
    oldValue: NotRequired[AuditEventFieldValueUnionTypeDef]


class AuditEventPerformedByTypeDef(TypedDict):
    iamPrincipalArn: str
    user: NotRequired[UserUnionTypeDef]


class BatchCreateRelatedItemErrorEntryTypeDef(TypedDict):
    caseIdentifier: CaseIdentifierTypeDef
    errorCode: str
    errorMessage: str


class BatchCreateRelatedItemSuccessEntryTypeDef(TypedDict):
    caseIdentifier: CaseIdentifierTypeDef
    relatedItemId: str
    relatedItemArn: str


class BatchUpdateCaseErrorEntryTypeDef(TypedDict):
    caseIdentifier: CaseIdentifierTypeDef
    errorCode: str
    errorMessage: str


class BatchUpdateCaseSuccessEntryTypeDef(TypedDict):
    caseIdentifier: CaseIdentifierTypeDef


class BatchCreateRelatedItemIdentifierTypeDef(TypedDict):
    caseIdentifier: CaseIdentifierUnionTypeDef


class BatchUpdateCaseIdentifierTypeDef(TypedDict):
    caseIdentifier: CaseIdentifierUnionTypeDef


class CreateCaseResponseTypeDef(TypedDict):
    caseId: str
    caseArn: str
    ResponseMetadata: ResponseMetadataTypeDef


class CreateCaseRuleResponseTypeDef(TypedDict):
    caseRuleId: str
    caseRuleArn: str
    ResponseMetadata: ResponseMetadataTypeDef


class CreateDomainResponseTypeDef(TypedDict):
    domainId: str
    domainArn: str
    domainStatus: DomainStatusType
    ResponseMetadata: ResponseMetadataTypeDef


class CreateFieldResponseTypeDef(TypedDict):
    fieldId: str
    fieldArn: str
    ResponseMetadata: ResponseMetadataTypeDef


class CreateLayoutResponseTypeDef(TypedDict):
    layoutId: str
    layoutArn: str
    ResponseMetadata: ResponseMetadataTypeDef


class CreateRelatedItemResponseTypeDef(TypedDict):
    relatedItemId: str
    relatedItemArn: str
    ResponseMetadata: ResponseMetadataTypeDef


class CreateTemplateResponseTypeDef(TypedDict):
    templateId: str
    templateArn: str
    ResponseMetadata: ResponseMetadataTypeDef


class EmptyResponseMetadataTypeDef(TypedDict):
    ResponseMetadata: ResponseMetadataTypeDef


class GetDomainResponseTypeDef(TypedDict):
    domainId: str
    domainArn: str
    name: str
    createdTime: datetime
    domainStatus: DomainStatusType
    tags: dict[str, str]
    ResponseMetadata: ResponseMetadataTypeDef


class GetMergeCasesStatusResponseTypeDef(TypedDict):
    status: MergeStatusType
    primaryCaseId: str
    secondaryCaseIds: list[str]
    ResponseMetadata: ResponseMetadataTypeDef


class ListTagsForResourceResponseTypeDef(TypedDict):
    tags: dict[str, str]
    ResponseMetadata: ResponseMetadataTypeDef


class BatchGetCaseRuleRequestTypeDef(TypedDict):
    domainId: str
    caseRules: Sequence[CaseRuleIdentifierTypeDef]


class BatchGetFieldRequestTypeDef(TypedDict):
    domainId: str
    fields: Sequence[FieldIdentifierTypeDef]


class CaseEventIncludedDataOutputTypeDef(TypedDict):
    fields: list[FieldIdentifierTypeDef]
    autoIncludeFields: NotRequired[AutoIncludeFieldsType]


class CaseEventIncludedDataTypeDef(TypedDict):
    fields: Sequence[FieldIdentifierTypeDef]
    autoIncludeFields: NotRequired[AutoIncludeFieldsType]


class FieldsConfigurationTypeDef(TypedDict):
    fieldIds: Sequence[FieldIdentifierTypeDef]
    sourceCaseId: str


class GetCaseRequestTypeDef(TypedDict):
    caseId: str
    domainId: str
    fields: NotRequired[Sequence[FieldIdentifierTypeDef]]
    nextToken: NotRequired[str]
    identifierType: NotRequired[IdentifierTypeType]


class BatchPutFieldOptionsRequestTypeDef(TypedDict):
    domainId: str
    fieldId: str
    options: Sequence[FieldOptionTypeDef]


class ListFieldOptionsResponseTypeDef(TypedDict):
    options: list[FieldOptionTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class BatchPutFieldOptionsResponseTypeDef(TypedDict):
    errors: list[FieldOptionErrorTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class BooleanOperandsOutputTypeDef(TypedDict):
    operandOne: OperandOneTypeDef
    operandTwo: OperandTwoOutputTypeDef
    result: bool


class BooleanOperandsTypeDef(TypedDict):
    operandOne: OperandOneTypeDef
    operandTwo: OperandTwoTypeDef
    result: bool


class ListCaseRulesResponseTypeDef(TypedDict):
    caseRules: list[CaseRuleSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class ListCasesForContactResponseTypeDef(TypedDict):
    cases: list[CaseSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class ListDomainsResponseTypeDef(TypedDict):
    domains: list[DomainSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class FieldAttributesTypeDef(TypedDict):
    text: NotRequired[TextAttributesTypeDef]


class FieldGroupOutputTypeDef(TypedDict):
    fields: list[FieldItemTypeDef]
    name: NotRequired[str]


class FieldGroupTypeDef(TypedDict):
    fields: Sequence[FieldItemTypeDef]
    name: NotRequired[str]


class FieldOptionsCaseRuleOutputTypeDef(TypedDict):
    parentChildFieldOptionsMappings: list[ParentChildFieldOptionsMappingOutputTypeDef]
    parentFieldId: NotRequired[str]
    childFieldId: NotRequired[str]


class FieldOptionsCaseRuleTypeDef(TypedDict):
    parentChildFieldOptionsMappings: Sequence[ParentChildFieldOptionsMappingTypeDef]
    parentFieldId: NotRequired[str]
    childFieldId: NotRequired[str]


FieldValueOutputTypeDef = TypedDict(
    "FieldValueOutputTypeDef",
    {
        "value": FieldValueUnionOutputTypeDef,
        "id": NotRequired[str],
        "name": NotRequired[str],
    },
)
SlaConfigurationTypeDef = TypedDict(
    "SlaConfigurationTypeDef",
    {
        "name": str,
        "type": Literal["CaseField"],
        "status": SlaStatusType,
        "targetTime": datetime,
        "fieldId": NotRequired[str],
        "targetFieldValues": NotRequired[list[FieldValueUnionOutputTypeDef]],
        "completionTime": NotRequired[datetime],
    },
)
FieldValueUnionUnionTypeDef = Union[FieldValueUnionTypeDef, FieldValueUnionOutputTypeDef]


class GetTemplateResponseTypeDef(TypedDict):
    templateId: str
    templateArn: str
    name: str
    description: str
    layoutConfiguration: LayoutConfigurationTypeDef
    requiredFields: list[RequiredFieldTypeDef]
    tags: dict[str, str]
    status: TemplateStatusType
    deleted: bool
    createdTime: datetime
    lastModifiedTime: datetime
    rules: list[TemplateRuleTypeDef]
    tagPropagationConfigurations: list[TagPropagationConfigurationOutputTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class TemplateSummaryTypeDef(TypedDict):
    templateId: str
    templateArn: str
    name: str
    status: TemplateStatusType
    tagPropagationConfigurations: NotRequired[list[TagPropagationConfigurationOutputTypeDef]]


class ListLayoutsResponseTypeDef(TypedDict):
    layouts: list[LayoutSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class ListCaseRulesRequestPaginateTypeDef(TypedDict):
    domainId: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class SlaUpdateContentTypeDef(TypedDict):
    slaUpdateConfiguration: NotRequired[SlaUpdateConfigurationTypeDef]


class TagFilterTypeDef(TypedDict):
    equalTo: NotRequired[TagValueTypeDef]


TagPropagationConfigurationUnionTypeDef = Union[
    TagPropagationConfigurationTypeDef, TagPropagationConfigurationOutputTypeDef
]
AuditEventTypeDef = TypedDict(
    "AuditEventTypeDef",
    {
        "eventId": str,
        "type": AuditEventTypeType,
        "performedTime": datetime,
        "fields": list[AuditEventFieldTypeDef],
        "relatedItemType": NotRequired[RelatedItemTypeType],
        "performedBy": NotRequired[AuditEventPerformedByTypeDef],
        "mergeMetadata": NotRequired[AuditMergeMetadataTypeDef],
    },
)


class BatchCreateRelatedItemResponseTypeDef(TypedDict):
    successfulItems: list[BatchCreateRelatedItemSuccessEntryTypeDef]
    failedItems: list[BatchCreateRelatedItemErrorEntryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class BatchUpdateCaseResponseTypeDef(TypedDict):
    successfulCases: list[BatchUpdateCaseSuccessEntryTypeDef]
    failedCases: list[BatchUpdateCaseErrorEntryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class EventIncludedDataOutputTypeDef(TypedDict):
    caseData: NotRequired[CaseEventIncludedDataOutputTypeDef]
    relatedItemData: NotRequired[RelatedItemEventIncludedDataTypeDef]


class EventIncludedDataTypeDef(TypedDict):
    caseData: NotRequired[CaseEventIncludedDataTypeDef]
    relatedItemData: NotRequired[RelatedItemEventIncludedDataTypeDef]


class StartMergeCasesRequestTypeDef(TypedDict):
    domainId: str
    caseId: str
    secondaryCaseIds: Sequence[str]
    fieldsConfiguration: NotRequired[Sequence[FieldsConfigurationTypeDef]]
    relatedItemsConfiguration: NotRequired[RelatedItemsConfigurationTypeDef]
    performedBy: NotRequired[UserUnionTypeDef]


class BooleanConditionOutputTypeDef(TypedDict):
    equalTo: NotRequired[BooleanOperandsOutputTypeDef]
    notEqualTo: NotRequired[BooleanOperandsOutputTypeDef]
    andAll: NotRequired[dict[str, Any]]
    orAll: NotRequired[CompoundConditionOutputTypeDef]


class BooleanConditionTypeDef(TypedDict):
    equalTo: NotRequired[BooleanOperandsTypeDef]
    notEqualTo: NotRequired[BooleanOperandsTypeDef]
    andAll: NotRequired[Mapping[str, Any]]
    orAll: NotRequired[CompoundConditionTypeDef]


CreateFieldRequestTypeDef = TypedDict(
    "CreateFieldRequestTypeDef",
    {
        "domainId": str,
        "name": str,
        "type": FieldTypeType,
        "description": NotRequired[str],
        "attributes": NotRequired[FieldAttributesTypeDef],
    },
)
FieldSummaryTypeDef = TypedDict(
    "FieldSummaryTypeDef",
    {
        "fieldId": str,
        "fieldArn": str,
        "name": str,
        "type": FieldTypeType,
        "namespace": FieldNamespaceType,
        "attributes": NotRequired[FieldAttributesTypeDef],
    },
)
GetFieldResponseTypeDef = TypedDict(
    "GetFieldResponseTypeDef",
    {
        "fieldId": str,
        "name": str,
        "fieldArn": str,
        "type": FieldTypeType,
        "namespace": FieldNamespaceType,
        "description": NotRequired[str],
        "tags": NotRequired[dict[str, str]],
        "deleted": NotRequired[bool],
        "createdTime": NotRequired[datetime],
        "lastModifiedTime": NotRequired[datetime],
        "attributes": NotRequired[FieldAttributesTypeDef],
    },
)


class UpdateFieldRequestTypeDef(TypedDict):
    domainId: str
    fieldId: str
    name: NotRequired[str]
    description: NotRequired[str]
    attributes: NotRequired[FieldAttributesTypeDef]
    identifierType: NotRequired[IdentifierTypeType]


class SectionOutputTypeDef(TypedDict):
    fieldGroup: NotRequired[FieldGroupOutputTypeDef]


class SectionTypeDef(TypedDict):
    fieldGroup: NotRequired[FieldGroupTypeDef]


class CustomContentTypeDef(TypedDict):
    fields: list[FieldValueOutputTypeDef]


class GetCaseResponseTypeDef(TypedDict):
    fields: list[FieldValueOutputTypeDef]
    templateId: str
    tags: dict[str, str]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class SearchCasesResponseItemTypeDef(TypedDict):
    caseId: str
    templateId: str
    fields: list[FieldValueOutputTypeDef]
    tags: NotRequired[dict[str, str]]


class SlaContentTypeDef(TypedDict):
    slaConfiguration: SlaConfigurationTypeDef


class FieldValueInputTypeDef(TypedDict):
    fieldIdentifier: FieldIdentifierUnionTypeDef
    value: FieldValueUnionUnionTypeDef


FieldValueTypeDef = TypedDict(
    "FieldValueTypeDef",
    {
        "value": FieldValueUnionUnionTypeDef,
        "id": NotRequired[str],
        "name": NotRequired[str],
    },
)
SlaInputConfigurationTypeDef = TypedDict(
    "SlaInputConfigurationTypeDef",
    {
        "name": str,
        "type": Literal["CaseField"],
        "targetSlaMinutes": int,
        "fieldId": NotRequired[str],
        "fieldName": NotRequired[str],
        "targetFieldValues": NotRequired[Sequence[FieldValueUnionUnionTypeDef]],
    },
)


class ListTemplatesResponseTypeDef(TypedDict):
    templates: list[TemplateSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class CreateTemplateRequestTypeDef(TypedDict):
    domainId: str
    name: str
    description: NotRequired[str]
    layoutConfiguration: NotRequired[LayoutConfigurationTypeDef]
    requiredFields: NotRequired[Sequence[RequiredFieldTypeDef]]
    status: NotRequired[TemplateStatusType]
    rules: NotRequired[Sequence[TemplateRuleTypeDef]]
    tagPropagationConfigurations: NotRequired[Sequence[TagPropagationConfigurationUnionTypeDef]]


class UpdateTemplateRequestTypeDef(TypedDict):
    domainId: str
    templateId: str
    name: NotRequired[str]
    description: NotRequired[str]
    layoutConfiguration: NotRequired[LayoutConfigurationTypeDef]
    requiredFields: NotRequired[Sequence[RequiredFieldTypeDef]]
    status: NotRequired[TemplateStatusType]
    rules: NotRequired[Sequence[TemplateRuleTypeDef]]
    tagPropagationConfigurations: NotRequired[Sequence[TagPropagationConfigurationUnionTypeDef]]
    identifierType: NotRequired[IdentifierTypeType]


class GetCaseAuditEventsResponseTypeDef(TypedDict):
    auditEvents: list[AuditEventTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class EventBridgeConfigurationOutputTypeDef(TypedDict):
    enabled: bool
    includedData: NotRequired[EventIncludedDataOutputTypeDef]


class EventBridgeConfigurationTypeDef(TypedDict):
    enabled: bool
    includedData: NotRequired[EventIncludedDataTypeDef]


class HiddenCaseRuleOutputTypeDef(TypedDict):
    defaultValue: bool
    conditions: list[BooleanConditionOutputTypeDef]


class RequiredCaseRuleOutputTypeDef(TypedDict):
    defaultValue: bool
    conditions: list[BooleanConditionOutputTypeDef]


class HiddenCaseRuleTypeDef(TypedDict):
    defaultValue: bool
    conditions: Sequence[BooleanConditionTypeDef]


class RequiredCaseRuleTypeDef(TypedDict):
    defaultValue: bool
    conditions: Sequence[BooleanConditionTypeDef]


class ListFieldsResponseTypeDef(TypedDict):
    fields: list[FieldSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class BatchGetFieldResponseTypeDef(TypedDict):
    fields: list[GetFieldResponseTypeDef]
    errors: list[FieldErrorTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class LayoutSectionsOutputTypeDef(TypedDict):
    sections: NotRequired[list[SectionOutputTypeDef]]


class LayoutSectionsTypeDef(TypedDict):
    sections: NotRequired[Sequence[SectionTypeDef]]


class SearchCasesResponseTypeDef(TypedDict):
    cases: list[SearchCasesResponseItemTypeDef]
    totalCount: int
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class RelatedItemContentTypeDef(TypedDict):
    contact: NotRequired[ContactContentTypeDef]
    comment: NotRequired[CommentContentTypeDef]
    file: NotRequired[FileContentTypeDef]
    sla: NotRequired[SlaContentTypeDef]
    connectCase: NotRequired[ConnectCaseContentTypeDef]
    custom: NotRequired[CustomContentTypeDef]


class BatchUpdateCaseRequestTypeDef(TypedDict):
    domainId: str
    cases: Sequence[BatchUpdateCaseIdentifierTypeDef]
    fields: Sequence[FieldValueInputTypeDef]
    performedBy: NotRequired[UserUnionTypeDef]
    title: NotRequired[str]
    status: NotRequired[str]
    customerId: NotRequired[str]
    clientToken: NotRequired[str]


FieldValueUnionExtraTypeDef = Union[FieldValueTypeDef, FieldValueOutputTypeDef]


class SlaInputContentTypeDef(TypedDict):
    slaInputConfiguration: NotRequired[SlaInputConfigurationTypeDef]


class GetCaseEventConfigurationResponseTypeDef(TypedDict):
    eventBridge: EventBridgeConfigurationOutputTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


EventBridgeConfigurationUnionTypeDef = Union[
    EventBridgeConfigurationTypeDef, EventBridgeConfigurationOutputTypeDef
]


class CaseRuleDetailsOutputTypeDef(TypedDict):
    required: NotRequired[RequiredCaseRuleOutputTypeDef]
    fieldOptions: NotRequired[FieldOptionsCaseRuleOutputTypeDef]
    hidden: NotRequired[HiddenCaseRuleOutputTypeDef]


class CaseRuleDetailsTypeDef(TypedDict):
    required: NotRequired[RequiredCaseRuleTypeDef]
    fieldOptions: NotRequired[FieldOptionsCaseRuleTypeDef]
    hidden: NotRequired[HiddenCaseRuleTypeDef]


class BasicLayoutOutputTypeDef(TypedDict):
    topPanel: NotRequired[LayoutSectionsOutputTypeDef]
    moreInfo: NotRequired[LayoutSectionsOutputTypeDef]


class BasicLayoutTypeDef(TypedDict):
    topPanel: NotRequired[LayoutSectionsTypeDef]
    moreInfo: NotRequired[LayoutSectionsTypeDef]


SearchAllRelatedItemsResponseItemTypeDef = TypedDict(
    "SearchAllRelatedItemsResponseItemTypeDef",
    {
        "relatedItemId": str,
        "caseId": str,
        "type": RelatedItemTypeType,
        "associationTime": datetime,
        "content": RelatedItemContentTypeDef,
        "performedBy": NotRequired[UserUnionTypeDef],
        "tags": NotRequired[dict[str, str]],
    },
)
SearchRelatedItemsResponseItemTypeDef = TypedDict(
    "SearchRelatedItemsResponseItemTypeDef",
    {
        "relatedItemId": str,
        "type": RelatedItemTypeType,
        "associationTime": datetime,
        "content": RelatedItemContentTypeDef,
        "tags": NotRequired[dict[str, str]],
        "performedBy": NotRequired[UserUnionTypeDef],
    },
)
UpdateRelatedItemResponseTypeDef = TypedDict(
    "UpdateRelatedItemResponseTypeDef",
    {
        "relatedItemId": str,
        "relatedItemArn": str,
        "type": RelatedItemTypeType,
        "content": RelatedItemContentTypeDef,
        "associationTime": datetime,
        "tags": dict[str, str],
        "lastUpdatedUser": UserUnionTypeDef,
        "createdBy": UserUnionTypeDef,
        "ResponseMetadata": ResponseMetadataTypeDef,
    },
)


class CreateCaseRequestTypeDef(TypedDict):
    domainId: str
    templateId: NotRequired[str]
    fields: NotRequired[Sequence[FieldValueUnionExtraTypeDef]]
    clientToken: NotRequired[str]
    performedBy: NotRequired[UserUnionTypeDef]
    tags: NotRequired[Mapping[str, str]]
    customerId: NotRequired[str]
    title: NotRequired[str]
    status: NotRequired[str]
    templateName: NotRequired[str]


class CustomInputContentTypeDef(TypedDict):
    fields: Sequence[FieldValueUnionExtraTypeDef]


class CustomUpdateContentTypeDef(TypedDict):
    fields: Sequence[FieldValueUnionExtraTypeDef]


class FieldFilterTypeDef(TypedDict):
    equalTo: NotRequired[FieldValueUnionExtraTypeDef]
    contains: NotRequired[FieldValueUnionExtraTypeDef]
    greaterThan: NotRequired[FieldValueUnionExtraTypeDef]
    greaterThanOrEqualTo: NotRequired[FieldValueUnionExtraTypeDef]
    lessThan: NotRequired[FieldValueUnionExtraTypeDef]
    lessThanOrEqualTo: NotRequired[FieldValueUnionExtraTypeDef]


class UpdateCaseRequestTypeDef(TypedDict):
    domainId: str
    caseId: str
    fields: NotRequired[Sequence[FieldValueUnionExtraTypeDef]]
    performedBy: NotRequired[UserUnionTypeDef]
    customerId: NotRequired[str]
    title: NotRequired[str]
    status: NotRequired[str]
    identifierType: NotRequired[IdentifierTypeType]


class PutCaseEventConfigurationRequestTypeDef(TypedDict):
    domainId: str
    eventBridge: EventBridgeConfigurationUnionTypeDef


class GetCaseRuleResponseTypeDef(TypedDict):
    caseRuleId: str
    name: str
    caseRuleArn: str
    rule: CaseRuleDetailsOutputTypeDef
    description: NotRequired[str]
    deleted: NotRequired[bool]
    createdTime: NotRequired[datetime]
    lastModifiedTime: NotRequired[datetime]
    tags: NotRequired[dict[str, str]]


CaseRuleDetailsUnionTypeDef = Union[CaseRuleDetailsTypeDef, CaseRuleDetailsOutputTypeDef]


class LayoutContentOutputTypeDef(TypedDict):
    basic: NotRequired[BasicLayoutOutputTypeDef]


class LayoutContentTypeDef(TypedDict):
    basic: NotRequired[BasicLayoutTypeDef]


class SearchAllRelatedItemsResponseTypeDef(TypedDict):
    relatedItems: list[SearchAllRelatedItemsResponseItemTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class SearchRelatedItemsResponseTypeDef(TypedDict):
    relatedItems: list[SearchRelatedItemsResponseItemTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class RelatedItemInputContentTypeDef(TypedDict):
    contact: NotRequired[ContactTypeDef]
    comment: NotRequired[CommentContentTypeDef]
    file: NotRequired[FileContentTypeDef]
    sla: NotRequired[SlaInputContentTypeDef]
    connectCase: NotRequired[ConnectCaseInputContentTypeDef]
    custom: NotRequired[CustomInputContentTypeDef]


class RelatedItemUpdateContentTypeDef(TypedDict):
    comment: NotRequired[CommentUpdateContentTypeDef]
    custom: NotRequired[CustomUpdateContentTypeDef]
    sla: NotRequired[SlaUpdateContentTypeDef]


CaseFilterPaginatorTypeDef = TypedDict(
    "CaseFilterPaginatorTypeDef",
    {
        "field": NotRequired[FieldFilterTypeDef],
        "not": NotRequired[Mapping[str, Any]],
        "tag": NotRequired[TagFilterTypeDef],
        "andAll": NotRequired[Sequence[Mapping[str, Any]]],
        "orAll": NotRequired[Sequence[Mapping[str, Any]]],
    },
)
CaseFilterTypeDef = TypedDict(
    "CaseFilterTypeDef",
    {
        "field": NotRequired[FieldFilterTypeDef],
        "not": NotRequired[Mapping[str, Any]],
        "tag": NotRequired[TagFilterTypeDef],
        "andAll": NotRequired[Sequence[Mapping[str, Any]]],
        "orAll": NotRequired[Sequence[Mapping[str, Any]]],
    },
)
CustomFieldsFilterPaginatorTypeDef = TypedDict(
    "CustomFieldsFilterPaginatorTypeDef",
    {
        "field": NotRequired[FieldFilterTypeDef],
        "not": NotRequired[Mapping[str, Any]],
        "andAll": NotRequired[Sequence[Mapping[str, Any]]],
        "orAll": NotRequired[Sequence[Mapping[str, Any]]],
    },
)
CustomFieldsFilterTypeDef = TypedDict(
    "CustomFieldsFilterTypeDef",
    {
        "field": NotRequired[FieldFilterTypeDef],
        "not": NotRequired[Mapping[str, Any]],
        "andAll": NotRequired[Sequence[Mapping[str, Any]]],
        "orAll": NotRequired[Sequence[Mapping[str, Any]]],
    },
)


class BatchGetCaseRuleResponseTypeDef(TypedDict):
    caseRules: list[GetCaseRuleResponseTypeDef]
    errors: list[CaseRuleErrorTypeDef]
    unprocessedCaseRules: list[str]
    ResponseMetadata: ResponseMetadataTypeDef


class CreateCaseRuleRequestTypeDef(TypedDict):
    domainId: str
    name: str
    rule: CaseRuleDetailsUnionTypeDef
    description: NotRequired[str]


class UpdateCaseRuleRequestTypeDef(TypedDict):
    domainId: str
    caseRuleId: str
    name: NotRequired[str]
    description: NotRequired[str]
    rule: NotRequired[CaseRuleDetailsUnionTypeDef]
    identifierType: NotRequired[IdentifierTypeType]


class GetLayoutResponseTypeDef(TypedDict):
    layoutId: str
    layoutArn: str
    name: str
    content: LayoutContentOutputTypeDef
    tags: dict[str, str]
    deleted: bool
    createdTime: datetime
    lastModifiedTime: datetime
    ResponseMetadata: ResponseMetadataTypeDef


LayoutContentUnionTypeDef = Union[LayoutContentTypeDef, LayoutContentOutputTypeDef]


class BatchCreateRelatedItemRequestTypeDef(TypedDict):
    domainId: str
    content: RelatedItemInputContentTypeDef
    cases: Sequence[BatchCreateRelatedItemIdentifierTypeDef]
    performedBy: NotRequired[UserUnionTypeDef]
    clientToken: NotRequired[str]


CreateRelatedItemRequestTypeDef = TypedDict(
    "CreateRelatedItemRequestTypeDef",
    {
        "domainId": str,
        "caseId": str,
        "type": RelatedItemTypeType,
        "content": RelatedItemInputContentTypeDef,
        "performedBy": NotRequired[UserUnionTypeDef],
        "identifierType": NotRequired[IdentifierTypeType],
    },
)


class UpdateRelatedItemRequestTypeDef(TypedDict):
    domainId: str
    caseId: str
    relatedItemId: str
    content: RelatedItemUpdateContentTypeDef
    performedBy: NotRequired[UserUnionTypeDef]
    identifierType: NotRequired[IdentifierTypeType]


SearchCasesRequestPaginateTypeDef = TypedDict(
    "SearchCasesRequestPaginateTypeDef",
    {
        "domainId": str,
        "searchTerm": NotRequired[str],
        "filter": NotRequired[CaseFilterPaginatorTypeDef],
        "sorts": NotRequired[Sequence[SortTypeDef]],
        "fields": NotRequired[Sequence[FieldIdentifierTypeDef]],
        "PaginationConfig": NotRequired[PaginatorConfigTypeDef],
    },
)
SearchCasesRequestTypeDef = TypedDict(
    "SearchCasesRequestTypeDef",
    {
        "domainId": str,
        "maxResults": NotRequired[int],
        "nextToken": NotRequired[str],
        "searchTerm": NotRequired[str],
        "filter": NotRequired[CaseFilterTypeDef],
        "sorts": NotRequired[Sequence[SortTypeDef]],
        "fields": NotRequired[Sequence[FieldIdentifierTypeDef]],
    },
)


class CustomFilterPaginatorTypeDef(TypedDict):
    fields: NotRequired[CustomFieldsFilterPaginatorTypeDef]


class CustomFilterTypeDef(TypedDict):
    fields: NotRequired[CustomFieldsFilterTypeDef]


class CreateLayoutRequestTypeDef(TypedDict):
    domainId: str
    name: str
    content: LayoutContentUnionTypeDef


class UpdateLayoutRequestTypeDef(TypedDict):
    domainId: str
    layoutId: str
    name: NotRequired[str]
    content: NotRequired[LayoutContentUnionTypeDef]
    identifierType: NotRequired[IdentifierTypeType]


class RelatedItemTypeFilterPaginatorTypeDef(TypedDict):
    contact: NotRequired[ContactFilterTypeDef]
    comment: NotRequired[Mapping[str, Any]]
    file: NotRequired[FileFilterTypeDef]
    sla: NotRequired[SlaFilterTypeDef]
    connectCase: NotRequired[ConnectCaseFilterTypeDef]
    custom: NotRequired[CustomFilterPaginatorTypeDef]


class RelatedItemTypeFilterTypeDef(TypedDict):
    contact: NotRequired[ContactFilterTypeDef]
    comment: NotRequired[Mapping[str, Any]]
    file: NotRequired[FileFilterTypeDef]
    sla: NotRequired[SlaFilterTypeDef]
    connectCase: NotRequired[ConnectCaseFilterTypeDef]
    custom: NotRequired[CustomFilterTypeDef]


class SearchAllRelatedItemsRequestPaginateTypeDef(TypedDict):
    domainId: str
    filters: NotRequired[Sequence[RelatedItemTypeFilterPaginatorTypeDef]]
    sorts: NotRequired[Sequence[SearchAllRelatedItemsSortTypeDef]]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class SearchRelatedItemsRequestPaginateTypeDef(TypedDict):
    domainId: str
    caseId: str
    filters: NotRequired[Sequence[RelatedItemTypeFilterPaginatorTypeDef]]
    identifierType: NotRequired[IdentifierTypeType]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class SearchAllRelatedItemsRequestTypeDef(TypedDict):
    domainId: str
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]
    filters: NotRequired[Sequence[RelatedItemTypeFilterTypeDef]]
    sorts: NotRequired[Sequence[SearchAllRelatedItemsSortTypeDef]]


class SearchRelatedItemsRequestTypeDef(TypedDict):
    domainId: str
    caseId: str
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]
    filters: NotRequired[Sequence[RelatedItemTypeFilterTypeDef]]
    identifierType: NotRequired[IdentifierTypeType]
