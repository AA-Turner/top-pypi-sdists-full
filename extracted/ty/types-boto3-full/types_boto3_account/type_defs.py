"""
Type annotations for account service type definitions.

[Documentation](https://youtype.github.io/types_boto3_docs/types_boto3_account/type_defs/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from types_boto3_account.type_defs import AcceptPrimaryEmailUpdateRequestTypeDef

    data: AcceptPrimaryEmailUpdateRequestTypeDef = ...
    ```
"""

from __future__ import annotations

import sys
from collections.abc import Sequence
from datetime import datetime

from .literals import (
    AccountStateType,
    AlternateContactTypeType,
    AwsAccountStateType,
    OperationType,
    PhoneNumberVerificationStatusType,
    PrimaryEmailMpaSessionStatusType,
    PrimaryEmailUpdateStatusType,
    RegionOptStatusType,
    RequestStatusType,
)

if sys.version_info >= (3, 12):
    from typing import Literal, NotRequired, TypedDict
else:
    from typing_extensions import Literal, NotRequired, TypedDict


__all__ = (
    "AcceptPrimaryEmailUpdateRequestTypeDef",
    "AcceptPrimaryEmailUpdateResponseTypeDef",
    "AlternateContactTypeDef",
    "ConfigurationRequestDetailsTypeDef",
    "ContactInformationTypeDef",
    "DeleteAlternateContactRequestTypeDef",
    "DeleteMpaConfigurationRequestTypeDef",
    "DeleteMpaConfigurationResponseTypeDef",
    "DisableRegionRequestTypeDef",
    "EmptyResponseMetadataTypeDef",
    "EnableRegionRequestTypeDef",
    "GetAccountInformationRequestTypeDef",
    "GetAccountInformationResponseTypeDef",
    "GetAlternateContactRequestTypeDef",
    "GetAlternateContactResponseTypeDef",
    "GetContactInformationRequestTypeDef",
    "GetContactInformationResponseTypeDef",
    "GetGovCloudAccountInformationRequestTypeDef",
    "GetGovCloudAccountInformationResponseTypeDef",
    "GetMpaConfigurationResponseTypeDef",
    "GetPrimaryEmailRequestTypeDef",
    "GetPrimaryEmailResponseTypeDef",
    "GetPrimaryEmailUpdateStatusRequestTypeDef",
    "GetPrimaryEmailUpdateStatusResponseTypeDef",
    "GetRegionOptStatusRequestTypeDef",
    "GetRegionOptStatusResponseTypeDef",
    "ListRegionsRequestPaginateTypeDef",
    "ListRegionsRequestTypeDef",
    "ListRegionsResponseTypeDef",
    "PaginatorConfigTypeDef",
    "PrimaryEmailMpaStatusTypeDef",
    "PutAccountNameRequestTypeDef",
    "PutAlternateContactRequestTypeDef",
    "PutContactInformationRequestTypeDef",
    "PutMpaConfigurationRequestTypeDef",
    "PutMpaConfigurationResponseTypeDef",
    "RegionTypeDef",
    "ResponseMetadataTypeDef",
    "SendPhoneNumberVerificationRequestTypeDef",
    "SendPhoneNumberVerificationResponseTypeDef",
    "StartPrimaryEmailUpdateRequestTypeDef",
    "StartPrimaryEmailUpdateResponseTypeDef",
    "VerifyPhoneNumberRequestTypeDef",
    "VerifyPhoneNumberResponseTypeDef",
)


class AcceptPrimaryEmailUpdateRequestTypeDef(TypedDict):
    PrimaryEmail: str
    Otp: str
    AccountId: NotRequired[str]
    RequesterComment: NotRequired[str]


class ResponseMetadataTypeDef(TypedDict):
    RequestId: str
    HTTPStatusCode: int
    HTTPHeaders: dict[str, str]
    RetryAttempts: int
    HostId: NotRequired[str]


class AlternateContactTypeDef(TypedDict):
    Name: NotRequired[str]
    Title: NotRequired[str]
    EmailAddress: NotRequired[str]
    PhoneNumber: NotRequired[str]
    AlternateContactType: NotRequired[AlternateContactTypeType]


class ConfigurationRequestDetailsTypeDef(TypedDict):
    CurrentTeamSessionArn: NotRequired[str]
    NewTeamSessionArn: NotRequired[str]
    Operation: NotRequired[OperationType]
    Status: NotRequired[RequestStatusType]
    RequestedTeamArn: NotRequired[str]
    RequestedProtectedActionsVersion: NotRequired[Literal["V1"]]
    StartedAt: NotRequired[datetime]
    CompletedAt: NotRequired[datetime]


class ContactInformationTypeDef(TypedDict):
    FullName: str
    AddressLine1: str
    City: str
    PostalCode: str
    CountryCode: str
    PhoneNumber: str
    AddressLine2: NotRequired[str]
    AddressLine3: NotRequired[str]
    StateOrRegion: NotRequired[str]
    DistrictOrCounty: NotRequired[str]
    CompanyName: NotRequired[str]
    WebsiteUrl: NotRequired[str]


class DeleteAlternateContactRequestTypeDef(TypedDict):
    AlternateContactType: AlternateContactTypeType
    AccountId: NotRequired[str]


class DeleteMpaConfigurationRequestTypeDef(TypedDict):
    ClientToken: NotRequired[str]
    RequesterComment: NotRequired[str]


class DisableRegionRequestTypeDef(TypedDict):
    RegionName: str
    AccountId: NotRequired[str]


class EnableRegionRequestTypeDef(TypedDict):
    RegionName: str
    AccountId: NotRequired[str]


class GetAccountInformationRequestTypeDef(TypedDict):
    AccountId: NotRequired[str]


class GetAlternateContactRequestTypeDef(TypedDict):
    AlternateContactType: AlternateContactTypeType
    AccountId: NotRequired[str]


class GetContactInformationRequestTypeDef(TypedDict):
    AccountId: NotRequired[str]


class GetGovCloudAccountInformationRequestTypeDef(TypedDict):
    StandardAccountId: NotRequired[str]


class GetPrimaryEmailRequestTypeDef(TypedDict):
    AccountId: NotRequired[str]


class GetPrimaryEmailUpdateStatusRequestTypeDef(TypedDict):
    AccountId: NotRequired[str]


class PrimaryEmailMpaStatusTypeDef(TypedDict):
    SessionArn: NotRequired[str]
    Status: NotRequired[PrimaryEmailMpaSessionStatusType]


class GetRegionOptStatusRequestTypeDef(TypedDict):
    RegionName: str
    AccountId: NotRequired[str]


class PaginatorConfigTypeDef(TypedDict):
    MaxItems: NotRequired[int]
    PageSize: NotRequired[int]
    StartingToken: NotRequired[str]


class ListRegionsRequestTypeDef(TypedDict):
    AccountId: NotRequired[str]
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]
    RegionOptStatusContains: NotRequired[Sequence[RegionOptStatusType]]


class RegionTypeDef(TypedDict):
    RegionName: NotRequired[str]
    RegionOptStatus: NotRequired[RegionOptStatusType]


class PutAccountNameRequestTypeDef(TypedDict):
    AccountName: str
    AccountId: NotRequired[str]


class PutAlternateContactRequestTypeDef(TypedDict):
    Name: str
    Title: str
    EmailAddress: str
    PhoneNumber: str
    AlternateContactType: AlternateContactTypeType
    AccountId: NotRequired[str]


class PutMpaConfigurationRequestTypeDef(TypedDict):
    MpaApprovalTeamArn: str
    ProtectedActionsVersion: Literal["V1"]
    ClientToken: NotRequired[str]
    RequesterComment: NotRequired[str]


class SendPhoneNumberVerificationRequestTypeDef(TypedDict):
    AccountId: NotRequired[str]


class StartPrimaryEmailUpdateRequestTypeDef(TypedDict):
    PrimaryEmail: str
    AccountId: NotRequired[str]


class VerifyPhoneNumberRequestTypeDef(TypedDict):
    Otp: str
    AccountId: NotRequired[str]


class AcceptPrimaryEmailUpdateResponseTypeDef(TypedDict):
    Status: PrimaryEmailUpdateStatusType
    MpaSessionArn: str
    ResponseMetadata: ResponseMetadataTypeDef


class DeleteMpaConfigurationResponseTypeDef(TypedDict):
    MpaSessionArn: str
    ResponseMetadata: ResponseMetadataTypeDef


class EmptyResponseMetadataTypeDef(TypedDict):
    ResponseMetadata: ResponseMetadataTypeDef


class GetAccountInformationResponseTypeDef(TypedDict):
    AccountId: str
    AccountName: str
    AccountCreatedDate: datetime
    AccountState: AccountStateType
    ResponseMetadata: ResponseMetadataTypeDef


class GetGovCloudAccountInformationResponseTypeDef(TypedDict):
    GovCloudAccountId: str
    AccountState: AwsAccountStateType
    ResponseMetadata: ResponseMetadataTypeDef


class GetPrimaryEmailResponseTypeDef(TypedDict):
    PrimaryEmail: str
    ResponseMetadata: ResponseMetadataTypeDef


class GetRegionOptStatusResponseTypeDef(TypedDict):
    RegionName: str
    RegionOptStatus: RegionOptStatusType
    ResponseMetadata: ResponseMetadataTypeDef


class PutMpaConfigurationResponseTypeDef(TypedDict):
    CurrentTeamSessionArn: str
    NewTeamSessionArn: str
    ResponseMetadata: ResponseMetadataTypeDef


class SendPhoneNumberVerificationResponseTypeDef(TypedDict):
    Status: PhoneNumberVerificationStatusType
    ResponseMetadata: ResponseMetadataTypeDef


class StartPrimaryEmailUpdateResponseTypeDef(TypedDict):
    Status: PrimaryEmailUpdateStatusType
    ResponseMetadata: ResponseMetadataTypeDef


class VerifyPhoneNumberResponseTypeDef(TypedDict):
    Status: PhoneNumberVerificationStatusType
    ResponseMetadata: ResponseMetadataTypeDef


class GetAlternateContactResponseTypeDef(TypedDict):
    AlternateContact: AlternateContactTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class GetMpaConfigurationResponseTypeDef(TypedDict):
    MpaApprovalTeamArn: str
    ProtectedActionsVersion: Literal["V1"]
    ConfigurationRequest: ConfigurationRequestDetailsTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class GetContactInformationResponseTypeDef(TypedDict):
    ContactInformation: ContactInformationTypeDef
    VerificationStatus: PhoneNumberVerificationStatusType
    ResponseMetadata: ResponseMetadataTypeDef


class PutContactInformationRequestTypeDef(TypedDict):
    ContactInformation: ContactInformationTypeDef
    AccountId: NotRequired[str]


class GetPrimaryEmailUpdateStatusResponseTypeDef(TypedDict):
    Status: PrimaryEmailUpdateStatusType
    UpdatedAt: datetime
    MpaStatus: PrimaryEmailMpaStatusTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class ListRegionsRequestPaginateTypeDef(TypedDict):
    AccountId: NotRequired[str]
    RegionOptStatusContains: NotRequired[Sequence[RegionOptStatusType]]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListRegionsResponseTypeDef(TypedDict):
    Regions: list[RegionTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]
