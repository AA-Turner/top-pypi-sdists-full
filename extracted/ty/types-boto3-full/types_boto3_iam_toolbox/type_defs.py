"""
Type annotations for iam-toolbox service type definitions.

[Documentation](https://youtype.github.io/types_boto3_docs/types_boto3_iam_toolbox/type_defs/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from types_boto3_iam_toolbox.type_defs import AttachedToTypeDef

    data: AttachedToTypeDef = ...
    ```
"""

from __future__ import annotations

import sys
from collections.abc import Mapping, Sequence
from typing import Any

from .literals import (
    CheckEffectType,
    CheckTypeType,
    EvaluatedEffectType,
    PolicyTypeType,
    StatementEffectType,
)

if sys.version_info >= (3, 12):
    from typing import NotRequired, TypedDict
else:
    from typing_extensions import NotRequired, TypedDict


__all__ = (
    "AttachedToTypeDef",
    "CheckTypeDef",
    "EvaluationTypeDef",
    "GetRequestAuthorizationDetailsInputPaginateTypeDef",
    "GetRequestAuthorizationDetailsInputTypeDef",
    "GetRequestAuthorizationDetailsOutputTypeDef",
    "GetRequestAuthorizationPolicyInputTypeDef",
    "GetRequestAuthorizationPolicyOutputTypeDef",
    "MatchedPolicyTypeDef",
    "MatchedStatementTypeDef",
    "PaginatorConfigTypeDef",
    "PolicyInfoTypeDef",
    "PolicyOverrideTypeDef",
    "ResponseMetadataTypeDef",
    "TestRequestAuthorizationPoliciesInputTypeDef",
    "TestRequestAuthorizationPoliciesOutputTypeDef",
)


class AttachedToTypeDef(TypedDict):
    arn: NotRequired[str]


class PaginatorConfigTypeDef(TypedDict):
    MaxItems: NotRequired[int]
    PageSize: NotRequired[int]
    StartingToken: NotRequired[str]


class GetRequestAuthorizationDetailsInputTypeDef(TypedDict):
    authorizationId: str
    nextToken: NotRequired[str]


class ResponseMetadataTypeDef(TypedDict):
    RequestId: str
    HTTPStatusCode: int
    HTTPHeaders: dict[str, str]
    RetryAttempts: int
    HostId: NotRequired[str]


class GetRequestAuthorizationPolicyInputTypeDef(TypedDict):
    authorizationId: str
    policyUri: str


class MatchedStatementTypeDef(TypedDict):
    sid: NotRequired[str]
    evaluatedEffect: NotRequired[StatementEffectType]


class PolicyOverrideTypeDef(TypedDict):
    policyUri: str
    policyDocument: Mapping[str, Any]


PolicyInfoTypeDef = TypedDict(
    "PolicyInfoTypeDef",
    {
        "type": NotRequired[PolicyTypeType],
        "inline": NotRequired[bool],
        "uri": NotRequired[str],
        "attachedTo": NotRequired[list[AttachedToTypeDef]],
        "policySource": NotRequired[dict[str, str]],
    },
)


class GetRequestAuthorizationDetailsInputPaginateTypeDef(TypedDict):
    authorizationId: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class GetRequestAuthorizationPolicyOutputTypeDef(TypedDict):
    policyDocument: dict[str, Any]
    ResponseMetadata: ResponseMetadataTypeDef


class MatchedPolicyTypeDef(TypedDict):
    uri: str
    matchedStatements: NotRequired[list[MatchedStatementTypeDef]]


class TestRequestAuthorizationPoliciesInputTypeDef(TypedDict):
    authorizationId: str
    policyOverrides: Sequence[PolicyOverrideTypeDef]


class CheckTypeDef(TypedDict):
    checkType: CheckTypeType
    evaluatedEffect: CheckEffectType
    targetArn: NotRequired[str]
    relevantPolicyTypes: NotRequired[list[PolicyTypeType]]
    matchedPolicies: NotRequired[list[MatchedPolicyTypeDef]]


class EvaluationTypeDef(TypedDict):
    action: str
    resource: str
    context: NotRequired[dict[str, dict[str, Any]]]
    evaluatedEffect: NotRequired[EvaluatedEffectType]
    matchedPolicies: NotRequired[list[MatchedPolicyTypeDef]]
    checks: NotRequired[list[CheckTypeDef]]


class GetRequestAuthorizationDetailsOutputTypeDef(TypedDict):
    requestContext: dict[str, dict[str, Any]]
    evaluations: list[EvaluationTypeDef]
    policies: list[PolicyInfoTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class TestRequestAuthorizationPoliciesOutputTypeDef(TypedDict):
    requestContext: dict[str, dict[str, Any]]
    evaluations: list[EvaluationTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
