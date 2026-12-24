"""
Type annotations for cognito-idp service type definitions.

[Documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cognito_idp/type_defs/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from types_boto3_cognito_idp.type_defs import RecoveryOptionTypeTypeDef

    data: RecoveryOptionTypeTypeDef = ...
    ```
"""

from __future__ import annotations

import sys
from collections.abc import Mapping, Sequence
from datetime import datetime
from typing import IO, Any, Union

from botocore.response import StreamingBody

from .literals import (
    AccountTakeoverEventActionTypeType,
    AdminResetUserPasswordMessageActionTypeType,
    AdvancedSecurityEnabledModeTypeType,
    AdvancedSecurityModeTypeType,
    AliasAttributeTypeType,
    AssetCategoryTypeType,
    AssetExtensionTypeType,
    AttributeDataTypeType,
    AuthFactorTypeType,
    AuthFlowTypeType,
    ChallengeNameType,
    ChallengeNameTypeType,
    ChallengeResponseType,
    CIMDCacheActionTypeType,
    ClientTypeTypeType,
    ColorSchemeModeTypeType,
    CompromisedCredentialsEventActionTypeType,
    DefaultEmailOptionTypeType,
    DeletionProtectionTypeType,
    DeliveryMediumTypeType,
    DeviceRememberedStatusTypeType,
    DomainStatusTypeType,
    EmailSendingAccountTypeType,
    EncryptionKeyTypeType,
    EventFilterTypeType,
    EventResponseTypeType,
    EventSourceNameType,
    EventTypeType,
    ExplicitAuthFlowsTypeType,
    FeatureTypeType,
    FeedbackValueTypeType,
    IdentityProviderTypeTypeType,
    IssuedTokenTypeIdentifierTypeType,
    IssuerTypeType,
    LogLevelType,
    MessageActionTypeType,
    OAuthFlowTypeType,
    OAuthTokenTypeTypeType,
    PasswordHashingAlgorithmTypeType,
    PreTokenGenerationLambdaVersionTypeType,
    PreventUserExistenceErrorTypesType,
    RecoveryOptionNameTypeType,
    ReplicaRoleTypeType,
    ReplicaStatusTypeType,
    RestoreStatusTypeType,
    RevokeAssociatedSessionsTypeType,
    RiskDecisionTypeType,
    RiskLevelTypeType,
    SecurityPolicyTypeType,
    SessionTypeTypeType,
    StatusTypeType,
    TimeUnitsTypeType,
    TokenTypeIdentifierTypeType,
    UpdateReplicaStatusTypeType,
    UserImportJobStatusTypeType,
    UsernameAttributeTypeType,
    UserPoolMfaTypeType,
    UserPoolTierTypeType,
    UserSessionTrackingTypeType,
    UserStatusTypeType,
    UserVerificationTypeType,
    VerifiedAttributeTypeType,
    VerifySoftwareTokenResponseTypeType,
    WebAuthnFactorConfigurationTypeType,
)

if sys.version_info >= (3, 12):
    from typing import Literal, NotRequired, TypedDict
else:
    from typing_extensions import Literal, NotRequired, TypedDict


__all__ = (
    "AccountRecoverySettingTypeOutputTypeDef",
    "AccountRecoverySettingTypeTypeDef",
    "AccountRecoverySettingTypeUnionTypeDef",
    "AccountTakeoverActionTypeTypeDef",
    "AccountTakeoverActionsTypeTypeDef",
    "AccountTakeoverRiskConfigurationTypeTypeDef",
    "AcrLevelConfigTypeTypeDef",
    "AddCustomAttributesRequestTypeDef",
    "AddUserPoolClientSecretRequestTypeDef",
    "AddUserPoolClientSecretResponseTypeDef",
    "AdminAddUserToGroupRequestTypeDef",
    "AdminConfirmSignUpRequestTypeDef",
    "AdminCreateUserConfigTypeTypeDef",
    "AdminCreateUserRequestTypeDef",
    "AdminCreateUserResponseTypeDef",
    "AdminDeleteSoftwareTokenRequestTypeDef",
    "AdminDeleteUserAttributesRequestTypeDef",
    "AdminDeleteUserRequestTypeDef",
    "AdminDisableProviderForUserRequestTypeDef",
    "AdminDisableUserRequestTypeDef",
    "AdminEnableUserRequestTypeDef",
    "AdminForgetDeviceRequestTypeDef",
    "AdminGetDeviceRequestTypeDef",
    "AdminGetDeviceResponseTypeDef",
    "AdminGetUserAuthFactorsRequestTypeDef",
    "AdminGetUserAuthFactorsResponseTypeDef",
    "AdminGetUserRequestTypeDef",
    "AdminGetUserResponseTypeDef",
    "AdminInitiateAuthRequestTypeDef",
    "AdminInitiateAuthResponseTypeDef",
    "AdminLinkProviderForUserRequestTypeDef",
    "AdminListDevicesRequestTypeDef",
    "AdminListDevicesResponseTypeDef",
    "AdminListGroupsForUserRequestPaginateTypeDef",
    "AdminListGroupsForUserRequestTypeDef",
    "AdminListGroupsForUserResponseTypeDef",
    "AdminListUserAuthEventsRequestPaginateTypeDef",
    "AdminListUserAuthEventsRequestTypeDef",
    "AdminListUserAuthEventsResponseTypeDef",
    "AdminListUserSessionsRequestTypeDef",
    "AdminListUserSessionsResponseTypeDef",
    "AdminRemoveUserFromGroupRequestTypeDef",
    "AdminResetUserPasswordRequestTypeDef",
    "AdminRespondToAuthChallengeRequestTypeDef",
    "AdminRespondToAuthChallengeResponseTypeDef",
    "AdminRevokeUserSessionRequestTypeDef",
    "AdminSetUserMFAPreferenceRequestTypeDef",
    "AdminSetUserPasswordRequestTypeDef",
    "AdminSetUserSettingsRequestTypeDef",
    "AdminUpdateAuthEventFeedbackRequestTypeDef",
    "AdminUpdateDeviceStatusRequestTypeDef",
    "AdminUpdateUserAttributesRequestTypeDef",
    "AdminUserGlobalSignOutRequestTypeDef",
    "AdvancedSecurityAdditionalFlowsTypeTypeDef",
    "AnalyticsConfigurationTypeTypeDef",
    "AnalyticsMetadataTypeTypeDef",
    "AssetTypeOutputTypeDef",
    "AssetTypeTypeDef",
    "AssetTypeUnionTypeDef",
    "AssociateManagedLoginBrandingRequestTypeDef",
    "AssociateManagedLoginBrandingResponseTypeDef",
    "AssociateSoftwareTokenRequestTypeDef",
    "AssociateSoftwareTokenResponseTypeDef",
    "AssociateTermsRequestTypeDef",
    "AssociateTermsResponseTypeDef",
    "AttributeTypeTypeDef",
    "AuthEventTypeTypeDef",
    "AuthenticationResultTypeTypeDef",
    "BlobTypeDef",
    "CIMDPolicySummaryTypeTypeDef",
    "CIMDPolicyTypeTypeDef",
    "CancelPointInTimeRecoveryRequestTypeDef",
    "CancelPointInTimeRecoveryResponseTypeDef",
    "ChallengeResponseTypeTypeDef",
    "ChangePasswordRequestTypeDef",
    "ClientAuthenticationResultTypeTypeDef",
    "ClientMetadataURLTypeTypeDef",
    "ClientSSOSessionConfigTypeTypeDef",
    "ClientSecretDescriptorTypeTypeDef",
    "CloudWatchLogsConfigurationTypeTypeDef",
    "CodeDeliveryDetailsTypeTypeDef",
    "CompleteWebAuthnRegistrationRequestTypeDef",
    "CompromisedCredentialsActionsTypeTypeDef",
    "CompromisedCredentialsRiskConfigurationTypeOutputTypeDef",
    "CompromisedCredentialsRiskConfigurationTypeTypeDef",
    "CompromisedCredentialsRiskConfigurationTypeUnionTypeDef",
    "ConfirmDeviceRequestTypeDef",
    "ConfirmDeviceResponseTypeDef",
    "ConfirmForgotPasswordRequestTypeDef",
    "ConfirmSignUpRequestTypeDef",
    "ConfirmSignUpResponseTypeDef",
    "ContextDataTypeTypeDef",
    "CreateCIMDPolicyRequestTypeDef",
    "CreateCIMDPolicyResponseTypeDef",
    "CreateGroupRequestTypeDef",
    "CreateGroupResponseTypeDef",
    "CreateIdentityProviderRequestTypeDef",
    "CreateIdentityProviderResponseTypeDef",
    "CreateManagedLoginBrandingRequestTypeDef",
    "CreateManagedLoginBrandingResponseTypeDef",
    "CreateResourceServerRequestTypeDef",
    "CreateResourceServerResponseTypeDef",
    "CreateTermsRequestTypeDef",
    "CreateTermsResponseTypeDef",
    "CreateUserImportJobRequestTypeDef",
    "CreateUserImportJobResponseTypeDef",
    "CreateUserPoolClientRequestTypeDef",
    "CreateUserPoolClientResponseTypeDef",
    "CreateUserPoolDomainRequestTypeDef",
    "CreateUserPoolDomainResponseTypeDef",
    "CreateUserPoolReplicaRequestTypeDef",
    "CreateUserPoolReplicaResponseTypeDef",
    "CreateUserPoolRequestTypeDef",
    "CreateUserPoolResponseTypeDef",
    "CustomDomainConfigTypeTypeDef",
    "CustomEmailLambdaVersionConfigTypeTypeDef",
    "CustomSMSLambdaVersionConfigTypeTypeDef",
    "DcrConfigurationTypeOutputTypeDef",
    "DcrConfigurationTypeTypeDef",
    "DcrConfigurationTypeUnionTypeDef",
    "DeleteCIMDPolicyRequestTypeDef",
    "DeleteGroupRequestTypeDef",
    "DeleteIdentityProviderRequestTypeDef",
    "DeleteManagedLoginBrandingRequestTypeDef",
    "DeleteResourceServerRequestTypeDef",
    "DeleteTermsRequestTypeDef",
    "DeleteUserAttributesRequestTypeDef",
    "DeleteUserPoolClientRequestTypeDef",
    "DeleteUserPoolClientSecretRequestTypeDef",
    "DeleteUserPoolDomainRequestTypeDef",
    "DeleteUserPoolReplicaRequestTypeDef",
    "DeleteUserPoolReplicaResponseTypeDef",
    "DeleteUserPoolRequestTypeDef",
    "DeleteUserRequestTypeDef",
    "DeleteWebAuthnCredentialRequestTypeDef",
    "DescribeCIMDPolicyRequestTypeDef",
    "DescribeCIMDPolicyResponseTypeDef",
    "DescribeIdentityProviderRequestTypeDef",
    "DescribeIdentityProviderResponseTypeDef",
    "DescribeManagedLoginBrandingByClientRequestTypeDef",
    "DescribeManagedLoginBrandingByClientResponseTypeDef",
    "DescribeManagedLoginBrandingRequestTypeDef",
    "DescribeManagedLoginBrandingResponseTypeDef",
    "DescribePointInTimeRecoveryRequestTypeDef",
    "DescribePointInTimeRecoveryResponseTypeDef",
    "DescribeResourceServerRequestTypeDef",
    "DescribeResourceServerResponseTypeDef",
    "DescribeRiskConfigurationRequestTypeDef",
    "DescribeRiskConfigurationResponseTypeDef",
    "DescribeTermsByClientRequestTypeDef",
    "DescribeTermsByClientResponseTypeDef",
    "DescribeTermsRequestTypeDef",
    "DescribeTermsResponseTypeDef",
    "DescribeUserImportJobRequestTypeDef",
    "DescribeUserImportJobResponseTypeDef",
    "DescribeUserPoolClientRequestTypeDef",
    "DescribeUserPoolClientResponseTypeDef",
    "DescribeUserPoolDomainRequestTypeDef",
    "DescribeUserPoolDomainResponseTypeDef",
    "DescribeUserPoolRequestTypeDef",
    "DescribeUserPoolResponseTypeDef",
    "DeviceConfigurationTypeTypeDef",
    "DeviceSecretVerifierConfigTypeTypeDef",
    "DeviceTypeTypeDef",
    "DisassociateManagedLoginBrandingRequestTypeDef",
    "DisassociateTermsRequestTypeDef",
    "DomainDescriptionTypeTypeDef",
    "EmailConfigurationTypeTypeDef",
    "EmailMfaConfigTypeTypeDef",
    "EmailMfaSettingsTypeTypeDef",
    "EmptyResponseMetadataTypeDef",
    "EumsSmsConfigurationTypeTypeDef",
    "EventContextDataTypeTypeDef",
    "EventFeedbackTypeTypeDef",
    "EventRiskTypeTypeDef",
    "FailoverTypeTypeDef",
    "FirehoseConfigurationTypeTypeDef",
    "ForgetDeviceRequestTypeDef",
    "ForgotPasswordRequestTypeDef",
    "ForgotPasswordResponseTypeDef",
    "GetCSVHeaderRequestTypeDef",
    "GetCSVHeaderResponseTypeDef",
    "GetClientTokenRequestTypeDef",
    "GetClientTokenResponseTypeDef",
    "GetDerivedTokenRequestTypeDef",
    "GetDerivedTokenResponseTypeDef",
    "GetDeviceRequestTypeDef",
    "GetDeviceResponseTypeDef",
    "GetGroupRequestTypeDef",
    "GetGroupResponseTypeDef",
    "GetIdentityProviderByIdentifierRequestTypeDef",
    "GetIdentityProviderByIdentifierResponseTypeDef",
    "GetLogDeliveryConfigurationRequestTypeDef",
    "GetLogDeliveryConfigurationResponseTypeDef",
    "GetProvisionedLimitRequestTypeDef",
    "GetProvisionedLimitResponseTypeDef",
    "GetSigningCertificateRequestTypeDef",
    "GetSigningCertificateResponseTypeDef",
    "GetTokensFromRefreshTokenRequestTypeDef",
    "GetTokensFromRefreshTokenResponseTypeDef",
    "GetUICustomizationRequestTypeDef",
    "GetUICustomizationResponseTypeDef",
    "GetUserAttributeVerificationCodeRequestTypeDef",
    "GetUserAttributeVerificationCodeResponseTypeDef",
    "GetUserAuthFactorsRequestTypeDef",
    "GetUserAuthFactorsResponseTypeDef",
    "GetUserPoolClientSessionConfigurationRequestTypeDef",
    "GetUserPoolClientSessionConfigurationResponseTypeDef",
    "GetUserPoolMfaConfigRequestTypeDef",
    "GetUserPoolMfaConfigResponseTypeDef",
    "GetUserPoolSessionConfigurationRequestTypeDef",
    "GetUserPoolSessionConfigurationResponseTypeDef",
    "GetUserRequestTypeDef",
    "GetUserResponseTypeDef",
    "GlobalSignOutRequestTypeDef",
    "GroupTypeTypeDef",
    "HttpHeaderTypeDef",
    "IdentityProviderTypeTypeDef",
    "InboundFederationLambdaTypeTypeDef",
    "InitiateAuthRequestTypeDef",
    "InitiateAuthResponseTypeDef",
    "InitiatePointInTimeRecoveryRequestTypeDef",
    "InitiatePointInTimeRecoveryResponseTypeDef",
    "IssuerConfigurationTypeTypeDef",
    "KeyConfigurationTypeTypeDef",
    "LambdaConfigTypeTypeDef",
    "LimitDefinitionTypeOutputTypeDef",
    "LimitDefinitionTypeTypeDef",
    "LimitDefinitionTypeUnionTypeDef",
    "LimitTypeTypeDef",
    "ListCIMDPoliciesRequestPaginateTypeDef",
    "ListCIMDPoliciesRequestTypeDef",
    "ListCIMDPoliciesResponseTypeDef",
    "ListClientMetadataURLsRequestPaginateTypeDef",
    "ListClientMetadataURLsRequestTypeDef",
    "ListClientMetadataURLsResponseTypeDef",
    "ListDevicesRequestTypeDef",
    "ListDevicesResponseTypeDef",
    "ListGroupsRequestPaginateTypeDef",
    "ListGroupsRequestTypeDef",
    "ListGroupsResponseTypeDef",
    "ListIdentityProvidersRequestPaginateTypeDef",
    "ListIdentityProvidersRequestTypeDef",
    "ListIdentityProvidersResponseTypeDef",
    "ListManagedLoginBrandingAssociationsRequestTypeDef",
    "ListManagedLoginBrandingAssociationsResponseTypeDef",
    "ListManagedLoginBrandingsRequestTypeDef",
    "ListManagedLoginBrandingsResponseTypeDef",
    "ListPointInTimeRecoveriesRequestTypeDef",
    "ListPointInTimeRecoveriesResponseTypeDef",
    "ListResourceServersRequestPaginateTypeDef",
    "ListResourceServersRequestTypeDef",
    "ListResourceServersResponseTypeDef",
    "ListTagsForResourceRequestTypeDef",
    "ListTagsForResourceResponseTypeDef",
    "ListTermsAssociationsRequestTypeDef",
    "ListTermsAssociationsResponseTypeDef",
    "ListTermsRequestTypeDef",
    "ListTermsResponseTypeDef",
    "ListUserImportJobsRequestTypeDef",
    "ListUserImportJobsResponseTypeDef",
    "ListUserPoolClientSecretsRequestTypeDef",
    "ListUserPoolClientSecretsResponseTypeDef",
    "ListUserPoolClientsRequestPaginateTypeDef",
    "ListUserPoolClientsRequestTypeDef",
    "ListUserPoolClientsResponseTypeDef",
    "ListUserPoolReplicasRequestTypeDef",
    "ListUserPoolReplicasResponseTypeDef",
    "ListUserPoolsRequestPaginateTypeDef",
    "ListUserPoolsRequestTypeDef",
    "ListUserPoolsResponseTypeDef",
    "ListUserSessionsRequestTypeDef",
    "ListUserSessionsResponseTypeDef",
    "ListUsersInGroupRequestPaginateTypeDef",
    "ListUsersInGroupRequestTypeDef",
    "ListUsersInGroupResponseTypeDef",
    "ListUsersRequestPaginateTypeDef",
    "ListUsersRequestTypeDef",
    "ListUsersResponseTypeDef",
    "ListWebAuthnCredentialsRequestTypeDef",
    "ListWebAuthnCredentialsResponseTypeDef",
    "LogConfigurationTypeTypeDef",
    "LogDeliveryConfigurationTypeTypeDef",
    "MFAOptionTypeTypeDef",
    "ManagedLoginBrandingAssociationTypeTypeDef",
    "ManagedLoginBrandingTypeTypeDef",
    "ManagedLoginBrandingsDescriptionTypeTypeDef",
    "MessageTemplateTypeTypeDef",
    "NewDeviceMetadataTypeTypeDef",
    "NotifyConfigurationTypeTypeDef",
    "NotifyEmailTypeTypeDef",
    "NumberAttributeConstraintsTypeTypeDef",
    "PaginatorConfigTypeDef",
    "PasswordPolicyTypeTypeDef",
    "PreTokenGenerationVersionConfigTypeTypeDef",
    "ProviderDescriptionTypeDef",
    "ProviderUserIdentifierTypeTypeDef",
    "RecoveryOptionTypeTypeDef",
    "RefreshTokenRotationTypeTypeDef",
    "ResendConfirmationCodeRequestTypeDef",
    "ResendConfirmationCodeResponseTypeDef",
    "ResourceServerScopeTypeTypeDef",
    "ResourceServerTypeTypeDef",
    "RespondToAuthChallengeRequestTypeDef",
    "RespondToAuthChallengeResponseTypeDef",
    "ResponseMetadataTypeDef",
    "RestorationDescriptionTypeTypeDef",
    "RestorationTypeTypeDef",
    "RestorePreviewTypeTypeDef",
    "RevokeTokenRequestTypeDef",
    "RevokeUserSessionRequestTypeDef",
    "RiskConfigurationTypeTypeDef",
    "RiskExceptionConfigurationTypeOutputTypeDef",
    "RiskExceptionConfigurationTypeTypeDef",
    "RiskExceptionConfigurationTypeUnionTypeDef",
    "RoutingTypeTypeDef",
    "S3ConfigurationTypeTypeDef",
    "SMSMfaSettingsTypeTypeDef",
    "SchemaAttributeTypeTypeDef",
    "SessionDescriptionTypeTypeDef",
    "SessionLocationTypeTypeDef",
    "SetLogDeliveryConfigurationRequestTypeDef",
    "SetLogDeliveryConfigurationResponseTypeDef",
    "SetRiskConfigurationRequestTypeDef",
    "SetRiskConfigurationResponseTypeDef",
    "SetUICustomizationRequestTypeDef",
    "SetUICustomizationResponseTypeDef",
    "SetUserMFAPreferenceRequestTypeDef",
    "SetUserPoolClientSessionConfigurationRequestTypeDef",
    "SetUserPoolClientSessionConfigurationResponseTypeDef",
    "SetUserPoolMfaConfigRequestTypeDef",
    "SetUserPoolMfaConfigResponseTypeDef",
    "SetUserPoolSessionConfigurationRequestTypeDef",
    "SetUserPoolSessionConfigurationResponseTypeDef",
    "SetUserSettingsRequestTypeDef",
    "SignInPolicyTypeOutputTypeDef",
    "SignInPolicyTypeTypeDef",
    "SignUpRequestTypeDef",
    "SignUpResponseTypeDef",
    "SmsConfigurationTypeTypeDef",
    "SmsMfaConfigTypeTypeDef",
    "SoftwareTokenMfaConfigTypeTypeDef",
    "SoftwareTokenMfaSettingsTypeTypeDef",
    "StartPointInTimeRecoveryRequestTypeDef",
    "StartPointInTimeRecoveryResponseTypeDef",
    "StartUserImportJobRequestTypeDef",
    "StartUserImportJobResponseTypeDef",
    "StartWebAuthnRegistrationRequestTypeDef",
    "StartWebAuthnRegistrationResponseTypeDef",
    "StopUserImportJobRequestTypeDef",
    "StopUserImportJobResponseTypeDef",
    "StringAttributeConstraintsTypeTypeDef",
    "TagResourceRequestTypeDef",
    "TermsAssociationTypeTypeDef",
    "TermsDescriptionTypeTypeDef",
    "TermsTypeTypeDef",
    "TimestampTypeDef",
    "TokenValidityUnitsTypeTypeDef",
    "UICustomizationTypeTypeDef",
    "UntagResourceRequestTypeDef",
    "UpdateAuthEventFeedbackRequestTypeDef",
    "UpdateCIMDPolicyRequestTypeDef",
    "UpdateCIMDPolicyResponseTypeDef",
    "UpdateClientMetadataURLStateRequestTypeDef",
    "UpdateDeviceStatusRequestTypeDef",
    "UpdateGroupRequestTypeDef",
    "UpdateGroupResponseTypeDef",
    "UpdateIdentityProviderRequestTypeDef",
    "UpdateIdentityProviderResponseTypeDef",
    "UpdateManagedLoginBrandingRequestTypeDef",
    "UpdateManagedLoginBrandingResponseTypeDef",
    "UpdateProvisionedLimitRequestTypeDef",
    "UpdateProvisionedLimitResponseTypeDef",
    "UpdateResourceServerRequestTypeDef",
    "UpdateResourceServerResponseTypeDef",
    "UpdateTermsRequestTypeDef",
    "UpdateTermsResponseTypeDef",
    "UpdateUserAttributesRequestTypeDef",
    "UpdateUserAttributesResponseTypeDef",
    "UpdateUserPoolClientRequestTypeDef",
    "UpdateUserPoolClientResponseTypeDef",
    "UpdateUserPoolDomainRequestTypeDef",
    "UpdateUserPoolDomainResponseTypeDef",
    "UpdateUserPoolReplicaRequestTypeDef",
    "UpdateUserPoolReplicaResponseTypeDef",
    "UpdateUserPoolRequestTypeDef",
    "UserAttributeUpdateSettingsTypeOutputTypeDef",
    "UserAttributeUpdateSettingsTypeTypeDef",
    "UserAttributeUpdateSettingsTypeUnionTypeDef",
    "UserContextDataTypeTypeDef",
    "UserImportJobTypeTypeDef",
    "UserPoolAddOnsTypeTypeDef",
    "UserPoolClientDescriptionTypeDef",
    "UserPoolClientTypeTypeDef",
    "UserPoolDescriptionTypeTypeDef",
    "UserPoolPolicyTypeOutputTypeDef",
    "UserPoolPolicyTypeTypeDef",
    "UserPoolPolicyTypeUnionTypeDef",
    "UserPoolReplicaTypeTypeDef",
    "UserPoolTokenSessionConfigTypeTypeDef",
    "UserPoolTypeTypeDef",
    "UserTypeTypeDef",
    "UsernameConfigurationTypeTypeDef",
    "VerificationMessageTemplateTypeTypeDef",
    "VerifySoftwareTokenRequestTypeDef",
    "VerifySoftwareTokenResponseTypeDef",
    "VerifyUserAttributeRequestTypeDef",
    "WebAuthnConfigurationTypeTypeDef",
    "WebAuthnCredentialDescriptionTypeDef",
    "WebAuthnMfaSettingsTypeTypeDef",
)


class RecoveryOptionTypeTypeDef(TypedDict):
    Priority: int
    Name: RecoveryOptionNameTypeType


class AccountTakeoverActionTypeTypeDef(TypedDict):
    Notify: bool
    EventAction: AccountTakeoverEventActionTypeType


class AcrLevelConfigTypeTypeDef(TypedDict):
    AcrValue: str


class AddUserPoolClientSecretRequestTypeDef(TypedDict):
    UserPoolId: str
    ClientId: str
    ClientSecret: NotRequired[str]


class ClientSecretDescriptorTypeTypeDef(TypedDict):
    ClientSecretId: NotRequired[str]
    ClientSecretValue: NotRequired[str]
    ClientSecretCreateDate: NotRequired[datetime]


class ResponseMetadataTypeDef(TypedDict):
    RequestId: str
    HTTPStatusCode: int
    HTTPHeaders: dict[str, str]
    RetryAttempts: int
    HostId: NotRequired[str]


class AdminAddUserToGroupRequestTypeDef(TypedDict):
    UserPoolId: str
    Username: str
    GroupName: str


class AdminConfirmSignUpRequestTypeDef(TypedDict):
    UserPoolId: str
    Username: str
    ClientMetadata: NotRequired[Mapping[str, str]]


class MessageTemplateTypeTypeDef(TypedDict):
    SMSMessage: NotRequired[str]
    EmailMessage: NotRequired[str]
    EmailSubject: NotRequired[str]


class AttributeTypeTypeDef(TypedDict):
    Name: str
    Value: NotRequired[str]


class AdminDeleteSoftwareTokenRequestTypeDef(TypedDict):
    UserPoolId: str
    Username: str


class AdminDeleteUserAttributesRequestTypeDef(TypedDict):
    UserPoolId: str
    Username: str
    UserAttributeNames: Sequence[str]


class AdminDeleteUserRequestTypeDef(TypedDict):
    UserPoolId: str
    Username: str


class ProviderUserIdentifierTypeTypeDef(TypedDict):
    ProviderName: NotRequired[str]
    ProviderAttributeName: NotRequired[str]
    ProviderAttributeValue: NotRequired[str]


class AdminDisableUserRequestTypeDef(TypedDict):
    UserPoolId: str
    Username: str


class AdminEnableUserRequestTypeDef(TypedDict):
    UserPoolId: str
    Username: str


class AdminForgetDeviceRequestTypeDef(TypedDict):
    UserPoolId: str
    Username: str
    DeviceKey: str


class AdminGetDeviceRequestTypeDef(TypedDict):
    DeviceKey: str
    UserPoolId: str
    Username: str


class AdminGetUserAuthFactorsRequestTypeDef(TypedDict):
    UserPoolId: str
    Username: str


class AdminGetUserRequestTypeDef(TypedDict):
    UserPoolId: str
    Username: str


class MFAOptionTypeTypeDef(TypedDict):
    DeliveryMedium: NotRequired[DeliveryMediumTypeType]
    AttributeName: NotRequired[str]


class AnalyticsMetadataTypeTypeDef(TypedDict):
    AnalyticsEndpointId: NotRequired[str]


class AdminListDevicesRequestTypeDef(TypedDict):
    UserPoolId: str
    Username: str
    Limit: NotRequired[int]
    PaginationToken: NotRequired[str]


class PaginatorConfigTypeDef(TypedDict):
    MaxItems: NotRequired[int]
    PageSize: NotRequired[int]
    StartingToken: NotRequired[str]


class AdminListGroupsForUserRequestTypeDef(TypedDict):
    Username: str
    UserPoolId: str
    Limit: NotRequired[int]
    NextToken: NotRequired[str]


class GroupTypeTypeDef(TypedDict):
    GroupName: NotRequired[str]
    UserPoolId: NotRequired[str]
    Description: NotRequired[str]
    RoleArn: NotRequired[str]
    Precedence: NotRequired[int]
    LastModifiedDate: NotRequired[datetime]
    CreationDate: NotRequired[datetime]


class AdminListUserAuthEventsRequestTypeDef(TypedDict):
    UserPoolId: str
    Username: str
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class AdminListUserSessionsRequestTypeDef(TypedDict):
    UserPoolId: str
    Username: str
    NextToken: NotRequired[str]


class AdminRemoveUserFromGroupRequestTypeDef(TypedDict):
    UserPoolId: str
    Username: str
    GroupName: str


class AdminResetUserPasswordRequestTypeDef(TypedDict):
    UserPoolId: str
    Username: str
    ClientMetadata: NotRequired[Mapping[str, str]]
    MessageAction: NotRequired[AdminResetUserPasswordMessageActionTypeType]


class AdminRevokeUserSessionRequestTypeDef(TypedDict):
    UserPoolId: str
    Username: str
    SessionId: str
    RevokeAssociatedSessions: NotRequired[RevokeAssociatedSessionsTypeType]


class EmailMfaSettingsTypeTypeDef(TypedDict):
    Enabled: NotRequired[bool]
    PreferredMfa: NotRequired[bool]


class SMSMfaSettingsTypeTypeDef(TypedDict):
    Enabled: NotRequired[bool]
    PreferredMfa: NotRequired[bool]


class SoftwareTokenMfaSettingsTypeTypeDef(TypedDict):
    Enabled: NotRequired[bool]
    PreferredMfa: NotRequired[bool]


class WebAuthnMfaSettingsTypeTypeDef(TypedDict):
    Enabled: NotRequired[bool]


class AdminSetUserPasswordRequestTypeDef(TypedDict):
    UserPoolId: str
    Username: str
    Password: str
    Permanent: NotRequired[bool]


class AdminUpdateAuthEventFeedbackRequestTypeDef(TypedDict):
    UserPoolId: str
    Username: str
    EventId: str
    FeedbackValue: FeedbackValueTypeType


class AdminUpdateDeviceStatusRequestTypeDef(TypedDict):
    UserPoolId: str
    Username: str
    DeviceKey: str
    DeviceRememberedStatus: NotRequired[DeviceRememberedStatusTypeType]


class AdminUserGlobalSignOutRequestTypeDef(TypedDict):
    UserPoolId: str
    Username: str


class AdvancedSecurityAdditionalFlowsTypeTypeDef(TypedDict):
    CustomAuthMode: NotRequired[AdvancedSecurityEnabledModeTypeType]


class AnalyticsConfigurationTypeTypeDef(TypedDict):
    ApplicationId: NotRequired[str]
    ApplicationArn: NotRequired[str]
    RoleArn: NotRequired[str]
    ExternalId: NotRequired[str]
    UserDataShared: NotRequired[bool]


class AssetTypeOutputTypeDef(TypedDict):
    Category: AssetCategoryTypeType
    ColorMode: ColorSchemeModeTypeType
    Extension: AssetExtensionTypeType
    Bytes: NotRequired[bytes]
    ResourceId: NotRequired[str]


BlobTypeDef = Union[str, bytes, IO[Any], StreamingBody]


class AssociateManagedLoginBrandingRequestTypeDef(TypedDict):
    UserPoolId: str
    ManagedLoginBrandingId: str
    ClientId: str


class ManagedLoginBrandingAssociationTypeTypeDef(TypedDict):
    UserPoolId: str
    ManagedLoginBrandingId: str
    ClientId: str
    CreationDate: datetime


class AssociateSoftwareTokenRequestTypeDef(TypedDict):
    AccessToken: NotRequired[str]
    Session: NotRequired[str]


class AssociateTermsRequestTypeDef(TypedDict):
    UserPoolId: str
    TermsId: str
    ClientId: str


class TermsAssociationTypeTypeDef(TypedDict):
    UserPoolId: str
    TermsId: str
    ClientId: str
    CreationDate: datetime


class ChallengeResponseTypeTypeDef(TypedDict):
    ChallengeName: NotRequired[ChallengeNameType]
    ChallengeResponse: NotRequired[ChallengeResponseType]


class EventContextDataTypeTypeDef(TypedDict):
    IpAddress: NotRequired[str]
    DeviceName: NotRequired[str]
    Timezone: NotRequired[str]
    City: NotRequired[str]
    Country: NotRequired[str]


class EventFeedbackTypeTypeDef(TypedDict):
    FeedbackValue: FeedbackValueTypeType
    Provider: str
    FeedbackDate: NotRequired[datetime]


class EventRiskTypeTypeDef(TypedDict):
    RiskDecision: NotRequired[RiskDecisionTypeType]
    RiskLevel: NotRequired[RiskLevelTypeType]
    CompromisedCredentialsDetected: NotRequired[bool]


class NewDeviceMetadataTypeTypeDef(TypedDict):
    DeviceKey: NotRequired[str]
    DeviceGroupKey: NotRequired[str]


class CIMDPolicySummaryTypeTypeDef(TypedDict):
    CIMDPolicyId: str
    PolicyName: str
    ClientId: NotRequired[str]
    CacheDuration: NotRequired[int]
    CreationDate: NotRequired[datetime]
    LastModifiedDate: NotRequired[datetime]


class CIMDPolicyTypeTypeDef(TypedDict):
    UserPoolId: str
    CIMDPolicyId: str
    PolicyName: str
    ClientId: NotRequired[str]
    CacheDuration: NotRequired[int]
    URLPatterns: NotRequired[list[str]]
    CreationDate: NotRequired[datetime]
    LastModifiedDate: NotRequired[datetime]


class CancelPointInTimeRecoveryRequestTypeDef(TypedDict):
    UserPoolId: str
    RestoreId: str


class ChangePasswordRequestTypeDef(TypedDict):
    ProposedPassword: str
    AccessToken: str
    PreviousPassword: NotRequired[str]


class ClientAuthenticationResultTypeTypeDef(TypedDict):
    AccessToken: NotRequired[str]
    ExpiresIn: NotRequired[int]
    TokenType: NotRequired[str]


class ClientMetadataURLTypeTypeDef(TypedDict):
    URL: str
    CachedDate: NotRequired[datetime]
    ExpirationDate: NotRequired[datetime]


class ClientSSOSessionConfigTypeTypeDef(TypedDict):
    MaxValidityMinutes: int


class CloudWatchLogsConfigurationTypeTypeDef(TypedDict):
    LogGroupArn: NotRequired[str]


class CodeDeliveryDetailsTypeTypeDef(TypedDict):
    Destination: NotRequired[str]
    DeliveryMedium: NotRequired[DeliveryMediumTypeType]
    AttributeName: NotRequired[str]


class CompleteWebAuthnRegistrationRequestTypeDef(TypedDict):
    AccessToken: str
    Credential: Mapping[str, Any]


class CompromisedCredentialsActionsTypeTypeDef(TypedDict):
    EventAction: CompromisedCredentialsEventActionTypeType


class DeviceSecretVerifierConfigTypeTypeDef(TypedDict):
    PasswordVerifier: NotRequired[str]
    Salt: NotRequired[str]


class UserContextDataTypeTypeDef(TypedDict):
    IpAddress: NotRequired[str]
    EncodedData: NotRequired[str]


class HttpHeaderTypeDef(TypedDict):
    headerName: NotRequired[str]
    headerValue: NotRequired[str]


class CreateCIMDPolicyRequestTypeDef(TypedDict):
    UserPoolId: str
    ClientId: str
    PolicyName: str
    URLPatterns: Sequence[str]
    CacheDuration: NotRequired[int]


class CreateGroupRequestTypeDef(TypedDict):
    GroupName: str
    UserPoolId: str
    Description: NotRequired[str]
    RoleArn: NotRequired[str]
    Precedence: NotRequired[int]


class CreateIdentityProviderRequestTypeDef(TypedDict):
    UserPoolId: str
    ProviderName: str
    ProviderType: IdentityProviderTypeTypeType
    ProviderDetails: Mapping[str, str]
    AttributeMapping: NotRequired[Mapping[str, str]]
    IdpIdentifiers: NotRequired[Sequence[str]]
    AcrMapping: NotRequired[Mapping[str, str]]


class IdentityProviderTypeTypeDef(TypedDict):
    UserPoolId: NotRequired[str]
    ProviderName: NotRequired[str]
    ProviderType: NotRequired[IdentityProviderTypeTypeType]
    ProviderDetails: NotRequired[dict[str, str]]
    AttributeMapping: NotRequired[dict[str, str]]
    IdpIdentifiers: NotRequired[list[str]]
    AcrMapping: NotRequired[dict[str, str]]
    LastModifiedDate: NotRequired[datetime]
    CreationDate: NotRequired[datetime]


class ResourceServerScopeTypeTypeDef(TypedDict):
    ScopeName: str
    ScopeDescription: str


class CreateTermsRequestTypeDef(TypedDict):
    UserPoolId: str
    TermsName: str
    TermsSource: Literal["LINK"]
    Enforcement: Literal["NONE"]
    ClientId: NotRequired[str]
    Links: NotRequired[Mapping[str, str]]


class TermsTypeTypeDef(TypedDict):
    TermsId: str
    UserPoolId: str
    TermsName: str
    TermsSource: Literal["LINK"]
    Enforcement: Literal["NONE"]
    Links: dict[str, str]
    CreationDate: datetime
    LastModifiedDate: datetime
    ClientId: NotRequired[str]


class CreateUserImportJobRequestTypeDef(TypedDict):
    JobName: str
    UserPoolId: str
    CloudWatchLogsRoleArn: str
    PasswordHashingAlgorithm: NotRequired[PasswordHashingAlgorithmTypeType]


class UserImportJobTypeTypeDef(TypedDict):
    JobName: NotRequired[str]
    JobId: NotRequired[str]
    UserPoolId: NotRequired[str]
    PreSignedUrl: NotRequired[str]
    CreationDate: NotRequired[datetime]
    StartDate: NotRequired[datetime]
    CompletionDate: NotRequired[datetime]
    Status: NotRequired[UserImportJobStatusTypeType]
    CloudWatchLogsRoleArn: NotRequired[str]
    ImportedUsers: NotRequired[int]
    SkippedUsers: NotRequired[int]
    FailedUsers: NotRequired[int]
    CompletionMessage: NotRequired[str]
    PasswordHashingAlgorithm: NotRequired[PasswordHashingAlgorithmTypeType]


class RefreshTokenRotationTypeTypeDef(TypedDict):
    Feature: FeatureTypeType
    RetryGracePeriodSeconds: NotRequired[int]


class TokenValidityUnitsTypeTypeDef(TypedDict):
    AccessToken: NotRequired[TimeUnitsTypeType]
    IdToken: NotRequired[TimeUnitsTypeType]
    RefreshToken: NotRequired[TimeUnitsTypeType]


class CustomDomainConfigTypeTypeDef(TypedDict):
    CertificateArn: str
    SecurityPolicy: NotRequired[SecurityPolicyTypeType]


CreateUserPoolReplicaRequestTypeDef = TypedDict(
    "CreateUserPoolReplicaRequestTypeDef",
    {
        "UserPoolId": str,
        "RegionName": str,
        "UserPoolTags": NotRequired[Mapping[str, str]],
    },
)
UserPoolReplicaTypeTypeDef = TypedDict(
    "UserPoolReplicaTypeTypeDef",
    {
        "RegionName": NotRequired[str],
        "Status": NotRequired[ReplicaStatusTypeType],
        "Role": NotRequired[ReplicaRoleTypeType],
        "UserPoolArn": NotRequired[str],
    },
)


class DeviceConfigurationTypeTypeDef(TypedDict):
    ChallengeRequiredOnNewDevice: NotRequired[bool]
    DeviceOnlyRememberedOnUserPrompt: NotRequired[bool]


class EmailConfigurationTypeTypeDef(TypedDict):
    SourceArn: NotRequired[str]
    ReplyToEmailAddress: NotRequired[str]
    EmailSendingAccount: NotRequired[EmailSendingAccountTypeType]
    From: NotRequired[str]
    ConfigurationSet: NotRequired[str]


IssuerConfigurationTypeTypeDef = TypedDict(
    "IssuerConfigurationTypeTypeDef",
    {
        "Type": NotRequired[IssuerTypeType],
    },
)


class KeyConfigurationTypeTypeDef(TypedDict):
    KeyType: NotRequired[EncryptionKeyTypeType]
    KmsKeyArn: NotRequired[str]


class UsernameConfigurationTypeTypeDef(TypedDict):
    CaseSensitive: bool


class VerificationMessageTemplateTypeTypeDef(TypedDict):
    SmsMessage: NotRequired[str]
    EmailMessage: NotRequired[str]
    EmailSubject: NotRequired[str]
    EmailMessageByLink: NotRequired[str]
    EmailSubjectByLink: NotRequired[str]
    DefaultEmailOption: NotRequired[DefaultEmailOptionTypeType]


class CustomEmailLambdaVersionConfigTypeTypeDef(TypedDict):
    LambdaVersion: Literal["V1_0"]
    LambdaArn: str


class CustomSMSLambdaVersionConfigTypeTypeDef(TypedDict):
    LambdaVersion: Literal["V1_0"]
    LambdaArn: str


class DcrConfigurationTypeOutputTypeDef(TypedDict):
    EnableStatus: NotRequired[StatusTypeType]
    OpenDcrEnabled: NotRequired[bool]
    AuthenticatedGrantTypes: NotRequired[list[OAuthFlowTypeType]]
    OpenDcrGrantTypes: NotRequired[list[OAuthFlowTypeType]]
    AllowedScopes: NotRequired[list[str]]


class DcrConfigurationTypeTypeDef(TypedDict):
    EnableStatus: NotRequired[StatusTypeType]
    OpenDcrEnabled: NotRequired[bool]
    AuthenticatedGrantTypes: NotRequired[Sequence[OAuthFlowTypeType]]
    OpenDcrGrantTypes: NotRequired[Sequence[OAuthFlowTypeType]]
    AllowedScopes: NotRequired[Sequence[str]]


class DeleteCIMDPolicyRequestTypeDef(TypedDict):
    UserPoolId: str
    CIMDPolicyId: str


class DeleteGroupRequestTypeDef(TypedDict):
    GroupName: str
    UserPoolId: str


class DeleteIdentityProviderRequestTypeDef(TypedDict):
    UserPoolId: str
    ProviderName: str


class DeleteManagedLoginBrandingRequestTypeDef(TypedDict):
    ManagedLoginBrandingId: str
    UserPoolId: str


class DeleteResourceServerRequestTypeDef(TypedDict):
    UserPoolId: str
    Identifier: str


class DeleteTermsRequestTypeDef(TypedDict):
    TermsId: str
    UserPoolId: str


class DeleteUserAttributesRequestTypeDef(TypedDict):
    UserAttributeNames: Sequence[str]
    AccessToken: str


class DeleteUserPoolClientRequestTypeDef(TypedDict):
    UserPoolId: str
    ClientId: str


class DeleteUserPoolClientSecretRequestTypeDef(TypedDict):
    UserPoolId: str
    ClientId: str
    ClientSecretId: str


class DeleteUserPoolDomainRequestTypeDef(TypedDict):
    Domain: str
    UserPoolId: str


DeleteUserPoolReplicaRequestTypeDef = TypedDict(
    "DeleteUserPoolReplicaRequestTypeDef",
    {
        "UserPoolId": str,
        "RegionName": str,
    },
)


class DeleteUserPoolRequestTypeDef(TypedDict):
    UserPoolId: str


class DeleteUserRequestTypeDef(TypedDict):
    AccessToken: str


class DeleteWebAuthnCredentialRequestTypeDef(TypedDict):
    AccessToken: str
    CredentialId: str


class DescribeCIMDPolicyRequestTypeDef(TypedDict):
    UserPoolId: str
    CIMDPolicyId: str


class DescribeIdentityProviderRequestTypeDef(TypedDict):
    UserPoolId: str
    ProviderName: str


class DescribeManagedLoginBrandingByClientRequestTypeDef(TypedDict):
    UserPoolId: str
    ClientId: str
    ReturnMergedResources: NotRequired[bool]


class DescribeManagedLoginBrandingRequestTypeDef(TypedDict):
    UserPoolId: str
    ManagedLoginBrandingId: str
    ReturnMergedResources: NotRequired[bool]


class DescribePointInTimeRecoveryRequestTypeDef(TypedDict):
    UserPoolId: str
    RestoreId: str


class DescribeResourceServerRequestTypeDef(TypedDict):
    UserPoolId: str
    Identifier: str


class DescribeRiskConfigurationRequestTypeDef(TypedDict):
    UserPoolId: str
    ClientId: NotRequired[str]


class DescribeTermsByClientRequestTypeDef(TypedDict):
    ClientId: str
    UserPoolId: str
    TermsName: str


class DescribeTermsRequestTypeDef(TypedDict):
    TermsId: str
    UserPoolId: str


class DescribeUserImportJobRequestTypeDef(TypedDict):
    UserPoolId: str
    JobId: str


class DescribeUserPoolClientRequestTypeDef(TypedDict):
    UserPoolId: str
    ClientId: str


class DescribeUserPoolDomainRequestTypeDef(TypedDict):
    Domain: str


class DescribeUserPoolRequestTypeDef(TypedDict):
    UserPoolId: str


class DisassociateManagedLoginBrandingRequestTypeDef(TypedDict):
    UserPoolId: str
    ManagedLoginBrandingId: str
    ClientId: str


class DisassociateTermsRequestTypeDef(TypedDict):
    UserPoolId: str
    TermsId: str
    ClientId: str


class EmailMfaConfigTypeTypeDef(TypedDict):
    Message: NotRequired[str]
    Subject: NotRequired[str]


class EumsSmsConfigurationTypeTypeDef(TypedDict):
    CallerArn: str
    ExternalId: NotRequired[str]
    OriginationIdentity: NotRequired[str]
    ConfigurationSetName: NotRequired[str]
    InEntityId: NotRequired[str]
    InTemplateId: NotRequired[str]
    Region: NotRequired[str]


class FailoverTypeTypeDef(TypedDict):
    SecondaryRegion: str
    PrimaryRoute53HealthCheckId: str


class FirehoseConfigurationTypeTypeDef(TypedDict):
    StreamArn: NotRequired[str]


class ForgetDeviceRequestTypeDef(TypedDict):
    DeviceKey: str
    AccessToken: NotRequired[str]


class GetCSVHeaderRequestTypeDef(TypedDict):
    UserPoolId: str


class GetClientTokenRequestTypeDef(TypedDict):
    ClientId: str
    Secret: str
    Scopes: NotRequired[Sequence[str]]
    ClientMetadata: NotRequired[Mapping[str, str]]


class GetDerivedTokenRequestTypeDef(TypedDict):
    ClientId: str
    SubjectToken: str
    SubjectTokenType: TokenTypeIdentifierTypeType
    ClientSecret: NotRequired[str]
    SubjectTokenProviderName: NotRequired[str]
    ActorToken: NotRequired[str]
    ActorTokenType: NotRequired[TokenTypeIdentifierTypeType]
    ActorTokenProviderName: NotRequired[str]
    Scopes: NotRequired[Sequence[str]]
    Audiences: NotRequired[Sequence[str]]
    Resources: NotRequired[Sequence[str]]
    RequestedTokenType: NotRequired[IssuedTokenTypeIdentifierTypeType]


class GetDeviceRequestTypeDef(TypedDict):
    DeviceKey: str
    AccessToken: NotRequired[str]


class GetGroupRequestTypeDef(TypedDict):
    GroupName: str
    UserPoolId: str


class GetIdentityProviderByIdentifierRequestTypeDef(TypedDict):
    UserPoolId: str
    IdpIdentifier: str


class GetLogDeliveryConfigurationRequestTypeDef(TypedDict):
    UserPoolId: str


class GetSigningCertificateRequestTypeDef(TypedDict):
    UserPoolId: str


class GetTokensFromRefreshTokenRequestTypeDef(TypedDict):
    RefreshToken: str
    ClientId: str
    ClientSecret: NotRequired[str]
    DeviceKey: NotRequired[str]
    ClientMetadata: NotRequired[Mapping[str, str]]


class GetUICustomizationRequestTypeDef(TypedDict):
    UserPoolId: str
    ClientId: NotRequired[str]


class UICustomizationTypeTypeDef(TypedDict):
    UserPoolId: NotRequired[str]
    ClientId: NotRequired[str]
    ImageUrl: NotRequired[str]
    CSS: NotRequired[str]
    CSSVersion: NotRequired[str]
    LastModifiedDate: NotRequired[datetime]
    CreationDate: NotRequired[datetime]


class GetUserAttributeVerificationCodeRequestTypeDef(TypedDict):
    AccessToken: str
    AttributeName: str
    ClientMetadata: NotRequired[Mapping[str, str]]


class GetUserAuthFactorsRequestTypeDef(TypedDict):
    AccessToken: str


class GetUserPoolClientSessionConfigurationRequestTypeDef(TypedDict):
    UserPoolId: str
    ClientId: str


class GetUserPoolMfaConfigRequestTypeDef(TypedDict):
    UserPoolId: str


class SoftwareTokenMfaConfigTypeTypeDef(TypedDict):
    Enabled: NotRequired[bool]


class WebAuthnConfigurationTypeTypeDef(TypedDict):
    RelyingPartyId: NotRequired[str]
    UserVerification: NotRequired[UserVerificationTypeType]
    FactorConfiguration: NotRequired[WebAuthnFactorConfigurationTypeType]


class GetUserPoolSessionConfigurationRequestTypeDef(TypedDict):
    UserPoolId: str


class UserPoolTokenSessionConfigTypeTypeDef(TypedDict):
    MaxPerUser: int


class GetUserRequestTypeDef(TypedDict):
    AccessToken: str


class GlobalSignOutRequestTypeDef(TypedDict):
    AccessToken: str


class InboundFederationLambdaTypeTypeDef(TypedDict):
    LambdaVersion: Literal["V1_0"]
    LambdaArn: str


TimestampTypeDef = Union[datetime, str]


class PreTokenGenerationVersionConfigTypeTypeDef(TypedDict):
    LambdaVersion: PreTokenGenerationLambdaVersionTypeType
    LambdaArn: str


class LimitDefinitionTypeOutputTypeDef(TypedDict):
    LimitClass: Literal["API_CATEGORY"]
    Attributes: dict[str, str]


class LimitDefinitionTypeTypeDef(TypedDict):
    LimitClass: Literal["API_CATEGORY"]
    Attributes: Mapping[str, str]


class ListCIMDPoliciesRequestTypeDef(TypedDict):
    UserPoolId: str
    NextToken: NotRequired[str]
    MaxResults: NotRequired[int]


class ListClientMetadataURLsRequestTypeDef(TypedDict):
    UserPoolId: str
    CIMDPolicyId: str
    NextToken: NotRequired[str]
    MaxResults: NotRequired[int]


class ListDevicesRequestTypeDef(TypedDict):
    AccessToken: str
    Limit: NotRequired[int]
    PaginationToken: NotRequired[str]


class ListGroupsRequestTypeDef(TypedDict):
    UserPoolId: str
    Limit: NotRequired[int]
    NextToken: NotRequired[str]


class ListIdentityProvidersRequestTypeDef(TypedDict):
    UserPoolId: str
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class ProviderDescriptionTypeDef(TypedDict):
    ProviderName: NotRequired[str]
    ProviderType: NotRequired[IdentityProviderTypeTypeType]
    LastModifiedDate: NotRequired[datetime]
    CreationDate: NotRequired[datetime]


class ListManagedLoginBrandingAssociationsRequestTypeDef(TypedDict):
    UserPoolId: str
    ManagedLoginBrandingId: str
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class ListManagedLoginBrandingsRequestTypeDef(TypedDict):
    UserPoolId: str
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class ManagedLoginBrandingsDescriptionTypeTypeDef(TypedDict):
    ManagedLoginBrandingId: NotRequired[str]
    ManagedLoginBrandingName: NotRequired[str]
    UserPoolId: NotRequired[str]
    UseCognitoProvidedValues: NotRequired[bool]
    CreationDate: NotRequired[datetime]
    LastModifiedDate: NotRequired[datetime]


class ListPointInTimeRecoveriesRequestTypeDef(TypedDict):
    UserPoolId: str
    NextToken: NotRequired[str]
    MaxResults: NotRequired[int]


class RestorationDescriptionTypeTypeDef(TypedDict):
    RestoreId: NotRequired[str]
    RestoreStatus: NotRequired[RestoreStatusTypeType]
    RestoreTimestamp: NotRequired[datetime]


class ListResourceServersRequestTypeDef(TypedDict):
    UserPoolId: str
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class ListTagsForResourceRequestTypeDef(TypedDict):
    ResourceArn: str


class ListTermsAssociationsRequestTypeDef(TypedDict):
    UserPoolId: str
    TermsId: str
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class ListTermsRequestTypeDef(TypedDict):
    UserPoolId: str
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class TermsDescriptionTypeTypeDef(TypedDict):
    TermsId: str
    TermsName: str
    Enforcement: Literal["NONE"]
    CreationDate: datetime
    LastModifiedDate: datetime


class ListUserImportJobsRequestTypeDef(TypedDict):
    UserPoolId: str
    MaxResults: int
    PaginationToken: NotRequired[str]


class ListUserPoolClientSecretsRequestTypeDef(TypedDict):
    UserPoolId: str
    ClientId: str
    NextToken: NotRequired[str]


class ListUserPoolClientsRequestTypeDef(TypedDict):
    UserPoolId: str
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]
    ClientType: NotRequired[ClientTypeTypeType]


class UserPoolClientDescriptionTypeDef(TypedDict):
    ClientId: NotRequired[str]
    UserPoolId: NotRequired[str]
    ClientName: NotRequired[str]


class ListUserPoolReplicasRequestTypeDef(TypedDict):
    UserPoolId: str
    NextToken: NotRequired[str]


class ListUserPoolsRequestTypeDef(TypedDict):
    MaxResults: int
    NextToken: NotRequired[str]


class ListUserSessionsRequestTypeDef(TypedDict):
    AccessToken: str
    NextToken: NotRequired[str]


class ListUsersInGroupRequestTypeDef(TypedDict):
    UserPoolId: str
    GroupName: str
    Limit: NotRequired[int]
    NextToken: NotRequired[str]


class ListUsersRequestTypeDef(TypedDict):
    UserPoolId: str
    AttributesToGet: NotRequired[Sequence[str]]
    Limit: NotRequired[int]
    PaginationToken: NotRequired[str]
    Filter: NotRequired[str]


class ListWebAuthnCredentialsRequestTypeDef(TypedDict):
    AccessToken: str
    NextToken: NotRequired[str]
    MaxResults: NotRequired[int]


class WebAuthnCredentialDescriptionTypeDef(TypedDict):
    CredentialId: str
    FriendlyCredentialName: str
    RelyingPartyId: str
    AuthenticatorTransports: list[str]
    CreatedAt: datetime
    AuthenticatorAttachment: NotRequired[str]


class S3ConfigurationTypeTypeDef(TypedDict):
    BucketArn: NotRequired[str]


class NotifyEmailTypeTypeDef(TypedDict):
    Subject: str
    HtmlBody: NotRequired[str]
    TextBody: NotRequired[str]


class NumberAttributeConstraintsTypeTypeDef(TypedDict):
    MinValue: NotRequired[str]
    MaxValue: NotRequired[str]


class PasswordPolicyTypeTypeDef(TypedDict):
    MinimumLength: NotRequired[int]
    RequireUppercase: NotRequired[bool]
    RequireLowercase: NotRequired[bool]
    RequireNumbers: NotRequired[bool]
    RequireSymbols: NotRequired[bool]
    PasswordHistorySize: NotRequired[int]
    TemporaryPasswordValidityDays: NotRequired[int]


class RestorePreviewTypeTypeDef(TypedDict):
    Entity: NotRequired[str]
    CreateCount: NotRequired[int]
    UpdateCount: NotRequired[int]
    DeleteCount: NotRequired[int]


class RevokeTokenRequestTypeDef(TypedDict):
    Token: str
    ClientId: str
    ClientSecret: NotRequired[str]
    RevokeAssociatedSessions: NotRequired[RevokeAssociatedSessionsTypeType]


class RevokeUserSessionRequestTypeDef(TypedDict):
    AccessToken: str
    SessionId: str
    RevokeAssociatedSessions: NotRequired[RevokeAssociatedSessionsTypeType]


class RiskExceptionConfigurationTypeOutputTypeDef(TypedDict):
    BlockedIPRangeList: NotRequired[list[str]]
    SkippedIPRangeList: NotRequired[list[str]]


class RiskExceptionConfigurationTypeTypeDef(TypedDict):
    BlockedIPRangeList: NotRequired[Sequence[str]]
    SkippedIPRangeList: NotRequired[Sequence[str]]


class StringAttributeConstraintsTypeTypeDef(TypedDict):
    MinLength: NotRequired[str]
    MaxLength: NotRequired[str]


class SessionLocationTypeTypeDef(TypedDict):
    City: NotRequired[str]
    Country: NotRequired[str]


class SignInPolicyTypeOutputTypeDef(TypedDict):
    AllowedFirstAuthFactors: NotRequired[list[AuthFactorTypeType]]


class SignInPolicyTypeTypeDef(TypedDict):
    AllowedFirstAuthFactors: NotRequired[Sequence[AuthFactorTypeType]]


class StartPointInTimeRecoveryRequestTypeDef(TypedDict):
    UserPoolId: str
    RestoreId: str


class StartUserImportJobRequestTypeDef(TypedDict):
    UserPoolId: str
    JobId: str


class StartWebAuthnRegistrationRequestTypeDef(TypedDict):
    AccessToken: str


class StopUserImportJobRequestTypeDef(TypedDict):
    UserPoolId: str
    JobId: str


class TagResourceRequestTypeDef(TypedDict):
    ResourceArn: str
    Tags: Mapping[str, str]


class UntagResourceRequestTypeDef(TypedDict):
    ResourceArn: str
    TagKeys: Sequence[str]


class UpdateAuthEventFeedbackRequestTypeDef(TypedDict):
    UserPoolId: str
    Username: str
    EventId: str
    FeedbackToken: str
    FeedbackValue: FeedbackValueTypeType


class UpdateCIMDPolicyRequestTypeDef(TypedDict):
    UserPoolId: str
    CIMDPolicyId: str
    ClientId: str
    URLPatterns: Sequence[str]
    PolicyName: NotRequired[str]
    CacheDuration: NotRequired[int]


class UpdateClientMetadataURLStateRequestTypeDef(TypedDict):
    UserPoolId: str
    CIMDPolicyId: str
    URL: str
    Action: CIMDCacheActionTypeType


class UpdateDeviceStatusRequestTypeDef(TypedDict):
    AccessToken: str
    DeviceKey: str
    DeviceRememberedStatus: NotRequired[DeviceRememberedStatusTypeType]


class UpdateGroupRequestTypeDef(TypedDict):
    GroupName: str
    UserPoolId: str
    Description: NotRequired[str]
    RoleArn: NotRequired[str]
    Precedence: NotRequired[int]


class UpdateIdentityProviderRequestTypeDef(TypedDict):
    UserPoolId: str
    ProviderName: str
    ProviderDetails: NotRequired[Mapping[str, str]]
    AttributeMapping: NotRequired[Mapping[str, str]]
    IdpIdentifiers: NotRequired[Sequence[str]]
    AcrMapping: NotRequired[Mapping[str, str]]


class UpdateTermsRequestTypeDef(TypedDict):
    TermsId: str
    UserPoolId: str
    TermsName: NotRequired[str]
    TermsSource: NotRequired[Literal["LINK"]]
    Enforcement: NotRequired[Literal["NONE"]]
    Links: NotRequired[Mapping[str, str]]


UpdateUserPoolReplicaRequestTypeDef = TypedDict(
    "UpdateUserPoolReplicaRequestTypeDef",
    {
        "UserPoolId": str,
        "RegionName": str,
        "Status": UpdateReplicaStatusTypeType,
    },
)


class UserAttributeUpdateSettingsTypeOutputTypeDef(TypedDict):
    AttributesRequireVerificationBeforeUpdate: NotRequired[list[VerifiedAttributeTypeType]]


class UserAttributeUpdateSettingsTypeTypeDef(TypedDict):
    AttributesRequireVerificationBeforeUpdate: NotRequired[Sequence[VerifiedAttributeTypeType]]


class VerifySoftwareTokenRequestTypeDef(TypedDict):
    UserCode: str
    AccessToken: NotRequired[str]
    Session: NotRequired[str]
    FriendlyDeviceName: NotRequired[str]


class VerifyUserAttributeRequestTypeDef(TypedDict):
    AccessToken: str
    AttributeName: str
    Code: str


class AccountRecoverySettingTypeOutputTypeDef(TypedDict):
    RecoveryMechanisms: NotRequired[list[RecoveryOptionTypeTypeDef]]


class AccountRecoverySettingTypeTypeDef(TypedDict):
    RecoveryMechanisms: NotRequired[Sequence[RecoveryOptionTypeTypeDef]]


class AccountTakeoverActionsTypeTypeDef(TypedDict):
    LowAction: NotRequired[AccountTakeoverActionTypeTypeDef]
    MediumAction: NotRequired[AccountTakeoverActionTypeTypeDef]
    HighAction: NotRequired[AccountTakeoverActionTypeTypeDef]


class AddUserPoolClientSecretResponseTypeDef(TypedDict):
    ClientSecretDescriptor: ClientSecretDescriptorTypeTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class AdminGetUserAuthFactorsResponseTypeDef(TypedDict):
    Username: str
    PreferredMfaSetting: str
    UserMFASettingList: list[str]
    ConfiguredUserAuthFactors: list[AuthFactorTypeType]
    ResponseMetadata: ResponseMetadataTypeDef


class AssociateSoftwareTokenResponseTypeDef(TypedDict):
    SecretCode: str
    Session: str
    ResponseMetadata: ResponseMetadataTypeDef


class ConfirmDeviceResponseTypeDef(TypedDict):
    UserConfirmationNecessary: bool
    ResponseMetadata: ResponseMetadataTypeDef


class ConfirmSignUpResponseTypeDef(TypedDict):
    Session: str
    ResponseMetadata: ResponseMetadataTypeDef


class EmptyResponseMetadataTypeDef(TypedDict):
    ResponseMetadata: ResponseMetadataTypeDef


class GetCSVHeaderResponseTypeDef(TypedDict):
    UserPoolId: str
    CSVHeader: list[str]
    ResponseMetadata: ResponseMetadataTypeDef


class GetDerivedTokenResponseTypeDef(TypedDict):
    IssuedToken: str
    IssuedTokenType: IssuedTokenTypeIdentifierTypeType
    TokenType: OAuthTokenTypeTypeType
    ExpiresIn: int
    Scopes: list[str]
    ResponseMetadata: ResponseMetadataTypeDef


class GetSigningCertificateResponseTypeDef(TypedDict):
    Certificate: str
    ResponseMetadata: ResponseMetadataTypeDef


class GetUserAuthFactorsResponseTypeDef(TypedDict):
    Username: str
    PreferredMfaSetting: str
    UserMFASettingList: list[str]
    ConfiguredUserAuthFactors: list[AuthFactorTypeType]
    ResponseMetadata: ResponseMetadataTypeDef


class ListTagsForResourceResponseTypeDef(TypedDict):
    Tags: dict[str, str]
    ResponseMetadata: ResponseMetadataTypeDef


class ListUserPoolClientSecretsResponseTypeDef(TypedDict):
    ClientSecrets: list[ClientSecretDescriptorTypeTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class StartWebAuthnRegistrationResponseTypeDef(TypedDict):
    CredentialCreationOptions: dict[str, Any]
    ResponseMetadata: ResponseMetadataTypeDef


class VerifySoftwareTokenResponseTypeDef(TypedDict):
    Status: VerifySoftwareTokenResponseTypeType
    Session: str
    ResponseMetadata: ResponseMetadataTypeDef


class AdminCreateUserConfigTypeTypeDef(TypedDict):
    AllowAdminCreateUserOnly: NotRequired[bool]
    UnusedAccountValidityDays: NotRequired[int]
    InviteMessageTemplate: NotRequired[MessageTemplateTypeTypeDef]


class AdminCreateUserRequestTypeDef(TypedDict):
    UserPoolId: str
    Username: str
    UserAttributes: NotRequired[Sequence[AttributeTypeTypeDef]]
    ValidationData: NotRequired[Sequence[AttributeTypeTypeDef]]
    TemporaryPassword: NotRequired[str]
    ForceAliasCreation: NotRequired[bool]
    MessageAction: NotRequired[MessageActionTypeType]
    DesiredDeliveryMediums: NotRequired[Sequence[DeliveryMediumTypeType]]
    ClientMetadata: NotRequired[Mapping[str, str]]


class AdminUpdateUserAttributesRequestTypeDef(TypedDict):
    UserPoolId: str
    Username: str
    UserAttributes: Sequence[AttributeTypeTypeDef]
    ClientMetadata: NotRequired[Mapping[str, str]]


class DeviceTypeTypeDef(TypedDict):
    DeviceKey: NotRequired[str]
    DeviceAttributes: NotRequired[list[AttributeTypeTypeDef]]
    DeviceCreateDate: NotRequired[datetime]
    DeviceLastModifiedDate: NotRequired[datetime]
    DeviceLastAuthenticatedDate: NotRequired[datetime]


class UpdateUserAttributesRequestTypeDef(TypedDict):
    UserAttributes: Sequence[AttributeTypeTypeDef]
    AccessToken: str
    ClientMetadata: NotRequired[Mapping[str, str]]


class AdminDisableProviderForUserRequestTypeDef(TypedDict):
    UserPoolId: str
    User: ProviderUserIdentifierTypeTypeDef


class AdminLinkProviderForUserRequestTypeDef(TypedDict):
    UserPoolId: str
    DestinationUser: ProviderUserIdentifierTypeTypeDef
    SourceUser: ProviderUserIdentifierTypeTypeDef


class AdminGetUserResponseTypeDef(TypedDict):
    Username: str
    UserAttributes: list[AttributeTypeTypeDef]
    UserCreateDate: datetime
    UserLastModifiedDate: datetime
    Enabled: bool
    UserStatus: UserStatusTypeType
    MFAOptions: list[MFAOptionTypeTypeDef]
    PreferredMfaSetting: str
    UserMFASettingList: list[str]
    ResponseMetadata: ResponseMetadataTypeDef


class AdminSetUserSettingsRequestTypeDef(TypedDict):
    UserPoolId: str
    Username: str
    MFAOptions: Sequence[MFAOptionTypeTypeDef]


class GetUserResponseTypeDef(TypedDict):
    Username: str
    UserAttributes: list[AttributeTypeTypeDef]
    MFAOptions: list[MFAOptionTypeTypeDef]
    PreferredMfaSetting: str
    UserMFASettingList: list[str]
    ResponseMetadata: ResponseMetadataTypeDef


class SetUserSettingsRequestTypeDef(TypedDict):
    AccessToken: str
    MFAOptions: Sequence[MFAOptionTypeTypeDef]


class UserTypeTypeDef(TypedDict):
    Username: NotRequired[str]
    Attributes: NotRequired[list[AttributeTypeTypeDef]]
    UserCreateDate: NotRequired[datetime]
    UserLastModifiedDate: NotRequired[datetime]
    Enabled: NotRequired[bool]
    UserStatus: NotRequired[UserStatusTypeType]
    MFAOptions: NotRequired[list[MFAOptionTypeTypeDef]]


class AdminListGroupsForUserRequestPaginateTypeDef(TypedDict):
    Username: str
    UserPoolId: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class AdminListUserAuthEventsRequestPaginateTypeDef(TypedDict):
    UserPoolId: str
    Username: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListCIMDPoliciesRequestPaginateTypeDef(TypedDict):
    UserPoolId: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListClientMetadataURLsRequestPaginateTypeDef(TypedDict):
    UserPoolId: str
    CIMDPolicyId: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListGroupsRequestPaginateTypeDef(TypedDict):
    UserPoolId: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListIdentityProvidersRequestPaginateTypeDef(TypedDict):
    UserPoolId: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListResourceServersRequestPaginateTypeDef(TypedDict):
    UserPoolId: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListUserPoolClientsRequestPaginateTypeDef(TypedDict):
    UserPoolId: str
    ClientType: NotRequired[ClientTypeTypeType]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListUserPoolsRequestPaginateTypeDef(TypedDict):
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListUsersInGroupRequestPaginateTypeDef(TypedDict):
    UserPoolId: str
    GroupName: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListUsersRequestPaginateTypeDef(TypedDict):
    UserPoolId: str
    AttributesToGet: NotRequired[Sequence[str]]
    Filter: NotRequired[str]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class AdminListGroupsForUserResponseTypeDef(TypedDict):
    Groups: list[GroupTypeTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class CreateGroupResponseTypeDef(TypedDict):
    Group: GroupTypeTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class GetGroupResponseTypeDef(TypedDict):
    Group: GroupTypeTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class ListGroupsResponseTypeDef(TypedDict):
    Groups: list[GroupTypeTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class UpdateGroupResponseTypeDef(TypedDict):
    Group: GroupTypeTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class AdminSetUserMFAPreferenceRequestTypeDef(TypedDict):
    Username: str
    UserPoolId: str
    SMSMfaSettings: NotRequired[SMSMfaSettingsTypeTypeDef]
    SoftwareTokenMfaSettings: NotRequired[SoftwareTokenMfaSettingsTypeTypeDef]
    EmailMfaSettings: NotRequired[EmailMfaSettingsTypeTypeDef]
    WebAuthnMfaSettings: NotRequired[WebAuthnMfaSettingsTypeTypeDef]


class SetUserMFAPreferenceRequestTypeDef(TypedDict):
    AccessToken: str
    SMSMfaSettings: NotRequired[SMSMfaSettingsTypeTypeDef]
    SoftwareTokenMfaSettings: NotRequired[SoftwareTokenMfaSettingsTypeTypeDef]
    EmailMfaSettings: NotRequired[EmailMfaSettingsTypeTypeDef]
    WebAuthnMfaSettings: NotRequired[WebAuthnMfaSettingsTypeTypeDef]


class UserPoolAddOnsTypeTypeDef(TypedDict):
    AdvancedSecurityMode: AdvancedSecurityModeTypeType
    AdvancedSecurityAdditionalFlows: NotRequired[AdvancedSecurityAdditionalFlowsTypeTypeDef]


class ManagedLoginBrandingTypeTypeDef(TypedDict):
    ManagedLoginBrandingId: NotRequired[str]
    ManagedLoginBrandingName: NotRequired[str]
    UserPoolId: NotRequired[str]
    UseCognitoProvidedValues: NotRequired[bool]
    Settings: NotRequired[dict[str, Any]]
    Assets: NotRequired[list[AssetTypeOutputTypeDef]]
    CreationDate: NotRequired[datetime]
    LastModifiedDate: NotRequired[datetime]


class AssetTypeTypeDef(TypedDict):
    Category: AssetCategoryTypeType
    ColorMode: ColorSchemeModeTypeType
    Extension: AssetExtensionTypeType
    Bytes: NotRequired[BlobTypeDef]
    ResourceId: NotRequired[str]


class SetUICustomizationRequestTypeDef(TypedDict):
    UserPoolId: str
    ClientId: NotRequired[str]
    CSS: NotRequired[str]
    ImageFile: NotRequired[BlobTypeDef]


class AssociateManagedLoginBrandingResponseTypeDef(TypedDict):
    ManagedLoginBrandingAssociation: ManagedLoginBrandingAssociationTypeTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class ListManagedLoginBrandingAssociationsResponseTypeDef(TypedDict):
    ManagedLoginBrandingAssociations: list[ManagedLoginBrandingAssociationTypeTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class AssociateTermsResponseTypeDef(TypedDict):
    TermsAssociation: TermsAssociationTypeTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class ListTermsAssociationsResponseTypeDef(TypedDict):
    TermsAssociations: list[TermsAssociationTypeTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class AuthEventTypeTypeDef(TypedDict):
    EventId: NotRequired[str]
    EventType: NotRequired[EventTypeType]
    CreationDate: NotRequired[datetime]
    EventResponse: NotRequired[EventResponseTypeType]
    EventRisk: NotRequired[EventRiskTypeTypeDef]
    ChallengeResponses: NotRequired[list[ChallengeResponseTypeTypeDef]]
    EventContextData: NotRequired[EventContextDataTypeTypeDef]
    EventFeedback: NotRequired[EventFeedbackTypeTypeDef]


class AuthenticationResultTypeTypeDef(TypedDict):
    AccessToken: NotRequired[str]
    ExpiresIn: NotRequired[int]
    TokenType: NotRequired[str]
    RefreshToken: NotRequired[str]
    IdToken: NotRequired[str]
    NewDeviceMetadata: NotRequired[NewDeviceMetadataTypeTypeDef]


class ListCIMDPoliciesResponseTypeDef(TypedDict):
    CIMDPolicies: list[CIMDPolicySummaryTypeTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class CreateCIMDPolicyResponseTypeDef(TypedDict):
    CIMDPolicy: CIMDPolicyTypeTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class DescribeCIMDPolicyResponseTypeDef(TypedDict):
    CIMDPolicy: CIMDPolicyTypeTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateCIMDPolicyResponseTypeDef(TypedDict):
    CIMDPolicy: CIMDPolicyTypeTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class GetClientTokenResponseTypeDef(TypedDict):
    ClientAuthenticationResult: ClientAuthenticationResultTypeTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class ListClientMetadataURLsResponseTypeDef(TypedDict):
    ClientMetadataURLs: list[ClientMetadataURLTypeTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class GetUserPoolClientSessionConfigurationResponseTypeDef(TypedDict):
    UserPoolId: str
    ClientId: str
    SSOSession: ClientSSOSessionConfigTypeTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class SetUserPoolClientSessionConfigurationRequestTypeDef(TypedDict):
    UserPoolId: str
    ClientId: str
    SSOSession: ClientSSOSessionConfigTypeTypeDef


class SetUserPoolClientSessionConfigurationResponseTypeDef(TypedDict):
    UserPoolId: str
    ClientId: str
    SSOSession: ClientSSOSessionConfigTypeTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class ForgotPasswordResponseTypeDef(TypedDict):
    CodeDeliveryDetails: CodeDeliveryDetailsTypeTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class GetUserAttributeVerificationCodeResponseTypeDef(TypedDict):
    CodeDeliveryDetails: CodeDeliveryDetailsTypeTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class ResendConfirmationCodeResponseTypeDef(TypedDict):
    CodeDeliveryDetails: CodeDeliveryDetailsTypeTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class SignUpResponseTypeDef(TypedDict):
    UserConfirmed: bool
    CodeDeliveryDetails: CodeDeliveryDetailsTypeTypeDef
    UserSub: str
    Session: str
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateUserAttributesResponseTypeDef(TypedDict):
    CodeDeliveryDetailsList: list[CodeDeliveryDetailsTypeTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class CompromisedCredentialsRiskConfigurationTypeOutputTypeDef(TypedDict):
    Actions: CompromisedCredentialsActionsTypeTypeDef
    EventFilter: NotRequired[list[EventFilterTypeType]]


class CompromisedCredentialsRiskConfigurationTypeTypeDef(TypedDict):
    Actions: CompromisedCredentialsActionsTypeTypeDef
    EventFilter: NotRequired[Sequence[EventFilterTypeType]]


class ConfirmDeviceRequestTypeDef(TypedDict):
    AccessToken: str
    DeviceKey: str
    DeviceSecretVerifierConfig: NotRequired[DeviceSecretVerifierConfigTypeTypeDef]
    DeviceName: NotRequired[str]


class ConfirmForgotPasswordRequestTypeDef(TypedDict):
    ClientId: str
    Username: str
    ConfirmationCode: str
    Password: str
    SecretHash: NotRequired[str]
    AnalyticsMetadata: NotRequired[AnalyticsMetadataTypeTypeDef]
    UserContextData: NotRequired[UserContextDataTypeTypeDef]
    ClientMetadata: NotRequired[Mapping[str, str]]


class ConfirmSignUpRequestTypeDef(TypedDict):
    ClientId: str
    Username: str
    ConfirmationCode: str
    SecretHash: NotRequired[str]
    ForceAliasCreation: NotRequired[bool]
    AnalyticsMetadata: NotRequired[AnalyticsMetadataTypeTypeDef]
    UserContextData: NotRequired[UserContextDataTypeTypeDef]
    ClientMetadata: NotRequired[Mapping[str, str]]
    Session: NotRequired[str]


class ForgotPasswordRequestTypeDef(TypedDict):
    ClientId: str
    Username: str
    SecretHash: NotRequired[str]
    UserContextData: NotRequired[UserContextDataTypeTypeDef]
    AnalyticsMetadata: NotRequired[AnalyticsMetadataTypeTypeDef]
    ClientMetadata: NotRequired[Mapping[str, str]]


class InitiateAuthRequestTypeDef(TypedDict):
    AuthFlow: AuthFlowTypeType
    ClientId: str
    AuthParameters: NotRequired[Mapping[str, str]]
    ClientMetadata: NotRequired[Mapping[str, str]]
    AnalyticsMetadata: NotRequired[AnalyticsMetadataTypeTypeDef]
    UserContextData: NotRequired[UserContextDataTypeTypeDef]
    Session: NotRequired[str]


class ResendConfirmationCodeRequestTypeDef(TypedDict):
    ClientId: str
    Username: str
    SecretHash: NotRequired[str]
    UserContextData: NotRequired[UserContextDataTypeTypeDef]
    AnalyticsMetadata: NotRequired[AnalyticsMetadataTypeTypeDef]
    ClientMetadata: NotRequired[Mapping[str, str]]


class RespondToAuthChallengeRequestTypeDef(TypedDict):
    ClientId: str
    ChallengeName: ChallengeNameTypeType
    Session: NotRequired[str]
    ChallengeResponses: NotRequired[Mapping[str, str]]
    AnalyticsMetadata: NotRequired[AnalyticsMetadataTypeTypeDef]
    UserContextData: NotRequired[UserContextDataTypeTypeDef]
    ClientMetadata: NotRequired[Mapping[str, str]]


class SignUpRequestTypeDef(TypedDict):
    ClientId: str
    Username: str
    SecretHash: NotRequired[str]
    Password: NotRequired[str]
    UserAttributes: NotRequired[Sequence[AttributeTypeTypeDef]]
    ValidationData: NotRequired[Sequence[AttributeTypeTypeDef]]
    AnalyticsMetadata: NotRequired[AnalyticsMetadataTypeTypeDef]
    UserContextData: NotRequired[UserContextDataTypeTypeDef]
    ClientMetadata: NotRequired[Mapping[str, str]]


class ContextDataTypeTypeDef(TypedDict):
    IpAddress: str
    ServerName: str
    ServerPath: str
    HttpHeaders: Sequence[HttpHeaderTypeDef]
    EncodedData: NotRequired[str]


class CreateIdentityProviderResponseTypeDef(TypedDict):
    IdentityProvider: IdentityProviderTypeTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class DescribeIdentityProviderResponseTypeDef(TypedDict):
    IdentityProvider: IdentityProviderTypeTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class GetIdentityProviderByIdentifierResponseTypeDef(TypedDict):
    IdentityProvider: IdentityProviderTypeTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateIdentityProviderResponseTypeDef(TypedDict):
    IdentityProvider: IdentityProviderTypeTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class CreateResourceServerRequestTypeDef(TypedDict):
    UserPoolId: str
    Identifier: str
    Name: str
    Scopes: NotRequired[Sequence[ResourceServerScopeTypeTypeDef]]


class ResourceServerTypeTypeDef(TypedDict):
    UserPoolId: NotRequired[str]
    Identifier: NotRequired[str]
    Name: NotRequired[str]
    Scopes: NotRequired[list[ResourceServerScopeTypeTypeDef]]
    ManagedBy: NotRequired[Literal["COGNITO"]]


class UpdateResourceServerRequestTypeDef(TypedDict):
    UserPoolId: str
    Identifier: str
    Name: str
    Scopes: NotRequired[Sequence[ResourceServerScopeTypeTypeDef]]


class CreateTermsResponseTypeDef(TypedDict):
    Terms: TermsTypeTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class DescribeTermsByClientResponseTypeDef(TypedDict):
    Terms: TermsTypeTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class DescribeTermsResponseTypeDef(TypedDict):
    Terms: TermsTypeTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateTermsResponseTypeDef(TypedDict):
    Terms: TermsTypeTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class CreateUserImportJobResponseTypeDef(TypedDict):
    UserImportJob: UserImportJobTypeTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class DescribeUserImportJobResponseTypeDef(TypedDict):
    UserImportJob: UserImportJobTypeTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class ListUserImportJobsResponseTypeDef(TypedDict):
    UserImportJobs: list[UserImportJobTypeTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    PaginationToken: NotRequired[str]


class StartUserImportJobResponseTypeDef(TypedDict):
    UserImportJob: UserImportJobTypeTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class StopUserImportJobResponseTypeDef(TypedDict):
    UserImportJob: UserImportJobTypeTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class CreateUserPoolClientRequestTypeDef(TypedDict):
    UserPoolId: str
    ClientName: str
    GenerateSecret: NotRequired[bool]
    ClientSecret: NotRequired[str]
    RefreshTokenValidity: NotRequired[int]
    AccessTokenValidity: NotRequired[int]
    IdTokenValidity: NotRequired[int]
    TokenValidityUnits: NotRequired[TokenValidityUnitsTypeTypeDef]
    ReadAttributes: NotRequired[Sequence[str]]
    WriteAttributes: NotRequired[Sequence[str]]
    ExplicitAuthFlows: NotRequired[Sequence[ExplicitAuthFlowsTypeType]]
    SupportedIdentityProviders: NotRequired[Sequence[str]]
    CallbackURLs: NotRequired[Sequence[str]]
    LogoutURLs: NotRequired[Sequence[str]]
    DefaultRedirectURI: NotRequired[str]
    AllowedOAuthFlows: NotRequired[Sequence[OAuthFlowTypeType]]
    AllowedOAuthScopes: NotRequired[Sequence[str]]
    AllowedOAuthFlowsUserPoolClient: NotRequired[bool]
    AnalyticsConfiguration: NotRequired[AnalyticsConfigurationTypeTypeDef]
    PreventUserExistenceErrors: NotRequired[PreventUserExistenceErrorTypesType]
    EnableTokenRevocation: NotRequired[bool]
    EnablePropagateAdditionalUserContextData: NotRequired[bool]
    AuthSessionValidity: NotRequired[int]
    RefreshTokenRotation: NotRequired[RefreshTokenRotationTypeTypeDef]
    PublishSecretsInAWSSecretsManager: NotRequired[bool]


class UpdateUserPoolClientRequestTypeDef(TypedDict):
    UserPoolId: str
    ClientId: str
    ClientName: NotRequired[str]
    RefreshTokenValidity: NotRequired[int]
    AccessTokenValidity: NotRequired[int]
    IdTokenValidity: NotRequired[int]
    TokenValidityUnits: NotRequired[TokenValidityUnitsTypeTypeDef]
    ReadAttributes: NotRequired[Sequence[str]]
    WriteAttributes: NotRequired[Sequence[str]]
    ExplicitAuthFlows: NotRequired[Sequence[ExplicitAuthFlowsTypeType]]
    SupportedIdentityProviders: NotRequired[Sequence[str]]
    CallbackURLs: NotRequired[Sequence[str]]
    LogoutURLs: NotRequired[Sequence[str]]
    DefaultRedirectURI: NotRequired[str]
    AllowedOAuthFlows: NotRequired[Sequence[OAuthFlowTypeType]]
    AllowedOAuthScopes: NotRequired[Sequence[str]]
    AllowedOAuthFlowsUserPoolClient: NotRequired[bool]
    AnalyticsConfiguration: NotRequired[AnalyticsConfigurationTypeTypeDef]
    PreventUserExistenceErrors: NotRequired[PreventUserExistenceErrorTypesType]
    EnableTokenRevocation: NotRequired[bool]
    EnablePropagateAdditionalUserContextData: NotRequired[bool]
    AuthSessionValidity: NotRequired[int]
    RefreshTokenRotation: NotRequired[RefreshTokenRotationTypeTypeDef]
    PublishSecretsInAWSSecretsManager: NotRequired[bool]


class UserPoolClientTypeTypeDef(TypedDict):
    UserPoolId: NotRequired[str]
    ClientName: NotRequired[str]
    ClientId: NotRequired[str]
    ClientSecret: NotRequired[str]
    ClientSecretArn: NotRequired[str]
    LastModifiedDate: NotRequired[datetime]
    CreationDate: NotRequired[datetime]
    RefreshTokenValidity: NotRequired[int]
    AccessTokenValidity: NotRequired[int]
    IdTokenValidity: NotRequired[int]
    TokenValidityUnits: NotRequired[TokenValidityUnitsTypeTypeDef]
    ReadAttributes: NotRequired[list[str]]
    WriteAttributes: NotRequired[list[str]]
    ExplicitAuthFlows: NotRequired[list[ExplicitAuthFlowsTypeType]]
    SupportedIdentityProviders: NotRequired[list[str]]
    CallbackURLs: NotRequired[list[str]]
    LogoutURLs: NotRequired[list[str]]
    DefaultRedirectURI: NotRequired[str]
    AllowedOAuthFlows: NotRequired[list[OAuthFlowTypeType]]
    AllowedOAuthScopes: NotRequired[list[str]]
    AllowedOAuthFlowsUserPoolClient: NotRequired[bool]
    AnalyticsConfiguration: NotRequired[AnalyticsConfigurationTypeTypeDef]
    PreventUserExistenceErrors: NotRequired[PreventUserExistenceErrorTypesType]
    EnableTokenRevocation: NotRequired[bool]
    EnablePropagateAdditionalUserContextData: NotRequired[bool]
    AuthSessionValidity: NotRequired[int]
    RefreshTokenRotation: NotRequired[RefreshTokenRotationTypeTypeDef]
    ClientType: NotRequired[ClientTypeTypeType]


class CreateUserPoolReplicaResponseTypeDef(TypedDict):
    UserPoolReplica: UserPoolReplicaTypeTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class DeleteUserPoolReplicaResponseTypeDef(TypedDict):
    UserPoolReplica: UserPoolReplicaTypeTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class ListUserPoolReplicasResponseTypeDef(TypedDict):
    UserPoolReplicas: list[UserPoolReplicaTypeTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class UpdateUserPoolReplicaResponseTypeDef(TypedDict):
    UserPoolReplica: UserPoolReplicaTypeTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


DcrConfigurationTypeUnionTypeDef = Union[
    DcrConfigurationTypeTypeDef, DcrConfigurationTypeOutputTypeDef
]


class SmsConfigurationTypeTypeDef(TypedDict):
    SnsCallerArn: NotRequired[str]
    ExternalId: NotRequired[str]
    SnsRegion: NotRequired[str]
    EumsSms: NotRequired[EumsSmsConfigurationTypeTypeDef]


class RoutingTypeTypeDef(TypedDict):
    Failover: NotRequired[FailoverTypeTypeDef]


class GetUICustomizationResponseTypeDef(TypedDict):
    UICustomization: UICustomizationTypeTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class SetUICustomizationResponseTypeDef(TypedDict):
    UICustomization: UICustomizationTypeTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class GetUserPoolSessionConfigurationResponseTypeDef(TypedDict):
    UserPoolId: str
    UserSessionTracking: UserSessionTrackingTypeType
    TokenSession: UserPoolTokenSessionConfigTypeTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class SetUserPoolSessionConfigurationRequestTypeDef(TypedDict):
    UserPoolId: str
    UserSessionTracking: UserSessionTrackingTypeType
    TokenSession: UserPoolTokenSessionConfigTypeTypeDef


class SetUserPoolSessionConfigurationResponseTypeDef(TypedDict):
    UserPoolId: str
    UserSessionTracking: UserSessionTrackingTypeType
    TokenSession: UserPoolTokenSessionConfigTypeTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class InitiatePointInTimeRecoveryRequestTypeDef(TypedDict):
    UserPoolId: str
    RestoreTimestamp: TimestampTypeDef


class LambdaConfigTypeTypeDef(TypedDict):
    PreSignUp: NotRequired[str]
    CustomMessage: NotRequired[str]
    PostConfirmation: NotRequired[str]
    PreAuthentication: NotRequired[str]
    PostAuthentication: NotRequired[str]
    DefineAuthChallenge: NotRequired[str]
    CreateAuthChallenge: NotRequired[str]
    VerifyAuthChallengeResponse: NotRequired[str]
    PreTokenGeneration: NotRequired[str]
    UserMigration: NotRequired[str]
    PreTokenGenerationConfig: NotRequired[PreTokenGenerationVersionConfigTypeTypeDef]
    CustomSMSSender: NotRequired[CustomSMSLambdaVersionConfigTypeTypeDef]
    CustomEmailSender: NotRequired[CustomEmailLambdaVersionConfigTypeTypeDef]
    KMSKeyID: NotRequired[str]
    InboundFederation: NotRequired[InboundFederationLambdaTypeTypeDef]


class LimitTypeTypeDef(TypedDict):
    LimitDefinition: LimitDefinitionTypeOutputTypeDef
    ProvisionedLimitValue: int
    FreeLimitValue: int


LimitDefinitionTypeUnionTypeDef = Union[
    LimitDefinitionTypeTypeDef, LimitDefinitionTypeOutputTypeDef
]


class ListIdentityProvidersResponseTypeDef(TypedDict):
    Providers: list[ProviderDescriptionTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class ListManagedLoginBrandingsResponseTypeDef(TypedDict):
    ManagedLoginBrandings: list[ManagedLoginBrandingsDescriptionTypeTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class ListPointInTimeRecoveriesResponseTypeDef(TypedDict):
    Restorations: list[RestorationDescriptionTypeTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class ListTermsResponseTypeDef(TypedDict):
    Terms: list[TermsDescriptionTypeTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class ListUserPoolClientsResponseTypeDef(TypedDict):
    UserPoolClients: list[UserPoolClientDescriptionTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class ListWebAuthnCredentialsResponseTypeDef(TypedDict):
    Credentials: list[WebAuthnCredentialDescriptionTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class LogConfigurationTypeTypeDef(TypedDict):
    LogLevel: LogLevelType
    EventSource: EventSourceNameType
    CloudWatchLogsConfiguration: NotRequired[CloudWatchLogsConfigurationTypeTypeDef]
    S3Configuration: NotRequired[S3ConfigurationTypeTypeDef]
    FirehoseConfiguration: NotRequired[FirehoseConfigurationTypeTypeDef]


class NotifyConfigurationTypeTypeDef(TypedDict):
    SourceArn: str
    From: NotRequired[str]
    ReplyTo: NotRequired[str]
    BlockEmail: NotRequired[NotifyEmailTypeTypeDef]
    NoActionEmail: NotRequired[NotifyEmailTypeTypeDef]
    MfaEmail: NotRequired[NotifyEmailTypeTypeDef]


class RestorationTypeTypeDef(TypedDict):
    RestoreId: NotRequired[str]
    RestoreStatus: NotRequired[RestoreStatusTypeType]
    RestoreTimestamp: NotRequired[datetime]
    TriggerTimestamp: NotRequired[datetime]
    RestorePreview: NotRequired[list[RestorePreviewTypeTypeDef]]


RiskExceptionConfigurationTypeUnionTypeDef = Union[
    RiskExceptionConfigurationTypeTypeDef, RiskExceptionConfigurationTypeOutputTypeDef
]
SchemaAttributeTypeTypeDef = TypedDict(
    "SchemaAttributeTypeTypeDef",
    {
        "Name": NotRequired[str],
        "AttributeDataType": NotRequired[AttributeDataTypeType],
        "DeveloperOnlyAttribute": NotRequired[bool],
        "Mutable": NotRequired[bool],
        "Required": NotRequired[bool],
        "NumberAttributeConstraints": NotRequired[NumberAttributeConstraintsTypeTypeDef],
        "StringAttributeConstraints": NotRequired[StringAttributeConstraintsTypeTypeDef],
    },
)


class SessionDescriptionTypeTypeDef(TypedDict):
    SessionId: NotRequired[str]
    SessionType: NotRequired[SessionTypeTypeType]
    ClientId: NotRequired[str]
    CreateDate: NotRequired[datetime]
    LastActiveDate: NotRequired[datetime]
    DeviceType: NotRequired[str]
    LastIPAddress: NotRequired[str]
    LastLocation: NotRequired[SessionLocationTypeTypeDef]
    OriginSessionId: NotRequired[str]
    IsCurrentSession: NotRequired[bool]


class UserPoolPolicyTypeOutputTypeDef(TypedDict):
    PasswordPolicy: NotRequired[PasswordPolicyTypeTypeDef]
    SignInPolicy: NotRequired[SignInPolicyTypeOutputTypeDef]


class UserPoolPolicyTypeTypeDef(TypedDict):
    PasswordPolicy: NotRequired[PasswordPolicyTypeTypeDef]
    SignInPolicy: NotRequired[SignInPolicyTypeTypeDef]


UserAttributeUpdateSettingsTypeUnionTypeDef = Union[
    UserAttributeUpdateSettingsTypeTypeDef, UserAttributeUpdateSettingsTypeOutputTypeDef
]
AccountRecoverySettingTypeUnionTypeDef = Union[
    AccountRecoverySettingTypeTypeDef, AccountRecoverySettingTypeOutputTypeDef
]


class AdminGetDeviceResponseTypeDef(TypedDict):
    Device: DeviceTypeTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class AdminListDevicesResponseTypeDef(TypedDict):
    Devices: list[DeviceTypeTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    PaginationToken: NotRequired[str]


class GetDeviceResponseTypeDef(TypedDict):
    Device: DeviceTypeTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class ListDevicesResponseTypeDef(TypedDict):
    Devices: list[DeviceTypeTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    PaginationToken: NotRequired[str]


class AdminCreateUserResponseTypeDef(TypedDict):
    User: UserTypeTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class ListUsersInGroupResponseTypeDef(TypedDict):
    Users: list[UserTypeTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class ListUsersResponseTypeDef(TypedDict):
    Users: list[UserTypeTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    PaginationToken: NotRequired[str]


class CreateManagedLoginBrandingResponseTypeDef(TypedDict):
    ManagedLoginBranding: ManagedLoginBrandingTypeTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class DescribeManagedLoginBrandingByClientResponseTypeDef(TypedDict):
    ManagedLoginBranding: ManagedLoginBrandingTypeTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class DescribeManagedLoginBrandingResponseTypeDef(TypedDict):
    ManagedLoginBranding: ManagedLoginBrandingTypeTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateManagedLoginBrandingResponseTypeDef(TypedDict):
    ManagedLoginBranding: ManagedLoginBrandingTypeTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


AssetTypeUnionTypeDef = Union[AssetTypeTypeDef, AssetTypeOutputTypeDef]


class AdminListUserAuthEventsResponseTypeDef(TypedDict):
    AuthEvents: list[AuthEventTypeTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class AdminInitiateAuthResponseTypeDef(TypedDict):
    ChallengeName: ChallengeNameTypeType
    Session: str
    ChallengeParameters: dict[str, str]
    AuthenticationResult: AuthenticationResultTypeTypeDef
    AvailableChallenges: list[ChallengeNameTypeType]
    ResponseMetadata: ResponseMetadataTypeDef


class AdminRespondToAuthChallengeResponseTypeDef(TypedDict):
    ChallengeName: ChallengeNameTypeType
    Session: str
    ChallengeParameters: dict[str, str]
    AuthenticationResult: AuthenticationResultTypeTypeDef
    AvailableChallenges: list[ChallengeNameTypeType]
    ResponseMetadata: ResponseMetadataTypeDef


class GetTokensFromRefreshTokenResponseTypeDef(TypedDict):
    AuthenticationResult: AuthenticationResultTypeTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class InitiateAuthResponseTypeDef(TypedDict):
    ChallengeName: ChallengeNameTypeType
    Session: str
    ChallengeParameters: dict[str, str]
    AuthenticationResult: AuthenticationResultTypeTypeDef
    AvailableChallenges: list[ChallengeNameTypeType]
    ResponseMetadata: ResponseMetadataTypeDef


class RespondToAuthChallengeResponseTypeDef(TypedDict):
    ChallengeName: ChallengeNameTypeType
    Session: str
    ChallengeParameters: dict[str, str]
    AuthenticationResult: AuthenticationResultTypeTypeDef
    AvailableChallenges: list[ChallengeNameTypeType]
    ResponseMetadata: ResponseMetadataTypeDef


CompromisedCredentialsRiskConfigurationTypeUnionTypeDef = Union[
    CompromisedCredentialsRiskConfigurationTypeTypeDef,
    CompromisedCredentialsRiskConfigurationTypeOutputTypeDef,
]


class AdminInitiateAuthRequestTypeDef(TypedDict):
    UserPoolId: str
    ClientId: str
    AuthFlow: AuthFlowTypeType
    AuthParameters: NotRequired[Mapping[str, str]]
    ClientMetadata: NotRequired[Mapping[str, str]]
    AnalyticsMetadata: NotRequired[AnalyticsMetadataTypeTypeDef]
    ContextData: NotRequired[ContextDataTypeTypeDef]
    Session: NotRequired[str]


class AdminRespondToAuthChallengeRequestTypeDef(TypedDict):
    UserPoolId: str
    ClientId: str
    ChallengeName: ChallengeNameTypeType
    ChallengeResponses: NotRequired[Mapping[str, str]]
    Session: NotRequired[str]
    AnalyticsMetadata: NotRequired[AnalyticsMetadataTypeTypeDef]
    ContextData: NotRequired[ContextDataTypeTypeDef]
    ClientMetadata: NotRequired[Mapping[str, str]]


class CreateResourceServerResponseTypeDef(TypedDict):
    ResourceServer: ResourceServerTypeTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class DescribeResourceServerResponseTypeDef(TypedDict):
    ResourceServer: ResourceServerTypeTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class ListResourceServersResponseTypeDef(TypedDict):
    ResourceServers: list[ResourceServerTypeTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class UpdateResourceServerResponseTypeDef(TypedDict):
    ResourceServer: ResourceServerTypeTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class CreateUserPoolClientResponseTypeDef(TypedDict):
    UserPoolClient: UserPoolClientTypeTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class DescribeUserPoolClientResponseTypeDef(TypedDict):
    UserPoolClient: UserPoolClientTypeTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateUserPoolClientResponseTypeDef(TypedDict):
    UserPoolClient: UserPoolClientTypeTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class SmsMfaConfigTypeTypeDef(TypedDict):
    SmsAuthenticationMessage: NotRequired[str]
    SmsConfiguration: NotRequired[SmsConfigurationTypeTypeDef]


class CreateUserPoolDomainRequestTypeDef(TypedDict):
    Domain: str
    UserPoolId: str
    ManagedLoginVersion: NotRequired[int]
    CustomDomainConfig: NotRequired[CustomDomainConfigTypeTypeDef]
    Routing: NotRequired[RoutingTypeTypeDef]


class CreateUserPoolDomainResponseTypeDef(TypedDict):
    ManagedLoginVersion: int
    CloudFrontDomain: str
    Routing: RoutingTypeTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class DomainDescriptionTypeTypeDef(TypedDict):
    UserPoolId: NotRequired[str]
    AWSAccountId: NotRequired[str]
    Domain: NotRequired[str]
    S3Bucket: NotRequired[str]
    CloudFrontDistribution: NotRequired[str]
    Version: NotRequired[str]
    Status: NotRequired[DomainStatusTypeType]
    CustomDomainConfig: NotRequired[CustomDomainConfigTypeTypeDef]
    ManagedLoginVersion: NotRequired[int]
    Routing: NotRequired[RoutingTypeTypeDef]


class UpdateUserPoolDomainRequestTypeDef(TypedDict):
    Domain: str
    UserPoolId: str
    ManagedLoginVersion: NotRequired[int]
    CustomDomainConfig: NotRequired[CustomDomainConfigTypeTypeDef]
    Routing: NotRequired[RoutingTypeTypeDef]


class UpdateUserPoolDomainResponseTypeDef(TypedDict):
    ManagedLoginVersion: int
    CloudFrontDomain: str
    Routing: RoutingTypeTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class UserPoolDescriptionTypeTypeDef(TypedDict):
    Id: NotRequired[str]
    Name: NotRequired[str]
    LambdaConfig: NotRequired[LambdaConfigTypeTypeDef]
    Status: NotRequired[StatusTypeType]
    LastModifiedDate: NotRequired[datetime]
    CreationDate: NotRequired[datetime]
    ReplicaRegions: NotRequired[list[str]]


class GetProvisionedLimitResponseTypeDef(TypedDict):
    Limit: LimitTypeTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateProvisionedLimitResponseTypeDef(TypedDict):
    Limit: LimitTypeTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class GetProvisionedLimitRequestTypeDef(TypedDict):
    LimitDefinition: LimitDefinitionTypeUnionTypeDef


class UpdateProvisionedLimitRequestTypeDef(TypedDict):
    LimitDefinition: LimitDefinitionTypeUnionTypeDef
    RequestedLimitValue: int


class LogDeliveryConfigurationTypeTypeDef(TypedDict):
    UserPoolId: str
    LogConfigurations: list[LogConfigurationTypeTypeDef]


class SetLogDeliveryConfigurationRequestTypeDef(TypedDict):
    UserPoolId: str
    LogConfigurations: Sequence[LogConfigurationTypeTypeDef]


class AccountTakeoverRiskConfigurationTypeTypeDef(TypedDict):
    Actions: AccountTakeoverActionsTypeTypeDef
    NotifyConfiguration: NotRequired[NotifyConfigurationTypeTypeDef]


class CancelPointInTimeRecoveryResponseTypeDef(TypedDict):
    Restoration: RestorationTypeTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class DescribePointInTimeRecoveryResponseTypeDef(TypedDict):
    Restoration: RestorationTypeTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class InitiatePointInTimeRecoveryResponseTypeDef(TypedDict):
    Restoration: RestorationTypeTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class StartPointInTimeRecoveryResponseTypeDef(TypedDict):
    Restoration: RestorationTypeTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class AddCustomAttributesRequestTypeDef(TypedDict):
    UserPoolId: str
    CustomAttributes: Sequence[SchemaAttributeTypeTypeDef]


class AdminListUserSessionsResponseTypeDef(TypedDict):
    Sessions: list[SessionDescriptionTypeTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class ListUserSessionsResponseTypeDef(TypedDict):
    Sessions: list[SessionDescriptionTypeTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class UserPoolTypeTypeDef(TypedDict):
    Id: NotRequired[str]
    Name: NotRequired[str]
    Policies: NotRequired[UserPoolPolicyTypeOutputTypeDef]
    DeletionProtection: NotRequired[DeletionProtectionTypeType]
    LambdaConfig: NotRequired[LambdaConfigTypeTypeDef]
    Status: NotRequired[StatusTypeType]
    LastModifiedDate: NotRequired[datetime]
    CreationDate: NotRequired[datetime]
    SchemaAttributes: NotRequired[list[SchemaAttributeTypeTypeDef]]
    AutoVerifiedAttributes: NotRequired[list[VerifiedAttributeTypeType]]
    AliasAttributes: NotRequired[list[AliasAttributeTypeType]]
    UsernameAttributes: NotRequired[list[UsernameAttributeTypeType]]
    SmsVerificationMessage: NotRequired[str]
    EmailVerificationMessage: NotRequired[str]
    EmailVerificationSubject: NotRequired[str]
    VerificationMessageTemplate: NotRequired[VerificationMessageTemplateTypeTypeDef]
    SmsAuthenticationMessage: NotRequired[str]
    UserAttributeUpdateSettings: NotRequired[UserAttributeUpdateSettingsTypeOutputTypeDef]
    MfaConfiguration: NotRequired[UserPoolMfaTypeType]
    DeviceConfiguration: NotRequired[DeviceConfigurationTypeTypeDef]
    EstimatedNumberOfUsers: NotRequired[int]
    EmailConfiguration: NotRequired[EmailConfigurationTypeTypeDef]
    SmsConfiguration: NotRequired[SmsConfigurationTypeTypeDef]
    UserPoolTags: NotRequired[dict[str, str]]
    SmsConfigurationFailure: NotRequired[str]
    EmailConfigurationFailure: NotRequired[str]
    Domain: NotRequired[str]
    CustomDomain: NotRequired[str]
    AdminCreateUserConfig: NotRequired[AdminCreateUserConfigTypeTypeDef]
    UserPoolAddOns: NotRequired[UserPoolAddOnsTypeTypeDef]
    DcrConfiguration: NotRequired[DcrConfigurationTypeOutputTypeDef]
    UsernameConfiguration: NotRequired[UsernameConfigurationTypeTypeDef]
    Arn: NotRequired[str]
    AccountRecoverySetting: NotRequired[AccountRecoverySettingTypeOutputTypeDef]
    UserPoolTier: NotRequired[UserPoolTierTypeType]
    KeyConfiguration: NotRequired[KeyConfigurationTypeTypeDef]
    IssuerConfiguration: NotRequired[IssuerConfigurationTypeTypeDef]
    AcrConfiguration: NotRequired[dict[str, AcrLevelConfigTypeTypeDef]]


UserPoolPolicyTypeUnionTypeDef = Union[UserPoolPolicyTypeTypeDef, UserPoolPolicyTypeOutputTypeDef]


class CreateManagedLoginBrandingRequestTypeDef(TypedDict):
    UserPoolId: str
    ClientId: NotRequired[str]
    ManagedLoginBrandingName: NotRequired[str]
    UseCognitoProvidedValues: NotRequired[bool]
    Settings: NotRequired[Mapping[str, Any]]
    Assets: NotRequired[Sequence[AssetTypeUnionTypeDef]]


class UpdateManagedLoginBrandingRequestTypeDef(TypedDict):
    UserPoolId: NotRequired[str]
    ManagedLoginBrandingId: NotRequired[str]
    ManagedLoginBrandingName: NotRequired[str]
    UseCognitoProvidedValues: NotRequired[bool]
    Settings: NotRequired[Mapping[str, Any]]
    Assets: NotRequired[Sequence[AssetTypeUnionTypeDef]]


class GetUserPoolMfaConfigResponseTypeDef(TypedDict):
    SmsMfaConfiguration: SmsMfaConfigTypeTypeDef
    SoftwareTokenMfaConfiguration: SoftwareTokenMfaConfigTypeTypeDef
    EmailMfaConfiguration: EmailMfaConfigTypeTypeDef
    MfaConfiguration: UserPoolMfaTypeType
    WebAuthnConfiguration: WebAuthnConfigurationTypeTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class SetUserPoolMfaConfigRequestTypeDef(TypedDict):
    UserPoolId: str
    SmsMfaConfiguration: NotRequired[SmsMfaConfigTypeTypeDef]
    SoftwareTokenMfaConfiguration: NotRequired[SoftwareTokenMfaConfigTypeTypeDef]
    EmailMfaConfiguration: NotRequired[EmailMfaConfigTypeTypeDef]
    MfaConfiguration: NotRequired[UserPoolMfaTypeType]
    WebAuthnConfiguration: NotRequired[WebAuthnConfigurationTypeTypeDef]


class SetUserPoolMfaConfigResponseTypeDef(TypedDict):
    SmsMfaConfiguration: SmsMfaConfigTypeTypeDef
    SoftwareTokenMfaConfiguration: SoftwareTokenMfaConfigTypeTypeDef
    EmailMfaConfiguration: EmailMfaConfigTypeTypeDef
    MfaConfiguration: UserPoolMfaTypeType
    WebAuthnConfiguration: WebAuthnConfigurationTypeTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class DescribeUserPoolDomainResponseTypeDef(TypedDict):
    DomainDescription: DomainDescriptionTypeTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class ListUserPoolsResponseTypeDef(TypedDict):
    UserPools: list[UserPoolDescriptionTypeTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class GetLogDeliveryConfigurationResponseTypeDef(TypedDict):
    LogDeliveryConfiguration: LogDeliveryConfigurationTypeTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class SetLogDeliveryConfigurationResponseTypeDef(TypedDict):
    LogDeliveryConfiguration: LogDeliveryConfigurationTypeTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class RiskConfigurationTypeTypeDef(TypedDict):
    UserPoolId: NotRequired[str]
    ClientId: NotRequired[str]
    CompromisedCredentialsRiskConfiguration: NotRequired[
        CompromisedCredentialsRiskConfigurationTypeOutputTypeDef
    ]
    AccountTakeoverRiskConfiguration: NotRequired[AccountTakeoverRiskConfigurationTypeTypeDef]
    RiskExceptionConfiguration: NotRequired[RiskExceptionConfigurationTypeOutputTypeDef]
    LastModifiedDate: NotRequired[datetime]


class SetRiskConfigurationRequestTypeDef(TypedDict):
    UserPoolId: str
    ClientId: NotRequired[str]
    CompromisedCredentialsRiskConfiguration: NotRequired[
        CompromisedCredentialsRiskConfigurationTypeUnionTypeDef
    ]
    AccountTakeoverRiskConfiguration: NotRequired[AccountTakeoverRiskConfigurationTypeTypeDef]
    RiskExceptionConfiguration: NotRequired[RiskExceptionConfigurationTypeUnionTypeDef]


class CreateUserPoolResponseTypeDef(TypedDict):
    UserPool: UserPoolTypeTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class DescribeUserPoolResponseTypeDef(TypedDict):
    UserPool: UserPoolTypeTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class CreateUserPoolRequestTypeDef(TypedDict):
    PoolName: str
    Policies: NotRequired[UserPoolPolicyTypeUnionTypeDef]
    DeletionProtection: NotRequired[DeletionProtectionTypeType]
    LambdaConfig: NotRequired[LambdaConfigTypeTypeDef]
    AutoVerifiedAttributes: NotRequired[Sequence[VerifiedAttributeTypeType]]
    AliasAttributes: NotRequired[Sequence[AliasAttributeTypeType]]
    UsernameAttributes: NotRequired[Sequence[UsernameAttributeTypeType]]
    SmsVerificationMessage: NotRequired[str]
    EmailVerificationMessage: NotRequired[str]
    EmailVerificationSubject: NotRequired[str]
    VerificationMessageTemplate: NotRequired[VerificationMessageTemplateTypeTypeDef]
    SmsAuthenticationMessage: NotRequired[str]
    MfaConfiguration: NotRequired[UserPoolMfaTypeType]
    UserAttributeUpdateSettings: NotRequired[UserAttributeUpdateSettingsTypeUnionTypeDef]
    DeviceConfiguration: NotRequired[DeviceConfigurationTypeTypeDef]
    EmailConfiguration: NotRequired[EmailConfigurationTypeTypeDef]
    SmsConfiguration: NotRequired[SmsConfigurationTypeTypeDef]
    UserPoolTags: NotRequired[Mapping[str, str]]
    AdminCreateUserConfig: NotRequired[AdminCreateUserConfigTypeTypeDef]
    Schema: NotRequired[Sequence[SchemaAttributeTypeTypeDef]]
    UserPoolAddOns: NotRequired[UserPoolAddOnsTypeTypeDef]
    DcrConfiguration: NotRequired[DcrConfigurationTypeUnionTypeDef]
    UsernameConfiguration: NotRequired[UsernameConfigurationTypeTypeDef]
    AccountRecoverySetting: NotRequired[AccountRecoverySettingTypeUnionTypeDef]
    UserPoolTier: NotRequired[UserPoolTierTypeType]
    KeyConfiguration: NotRequired[KeyConfigurationTypeTypeDef]
    IssuerConfiguration: NotRequired[IssuerConfigurationTypeTypeDef]
    AcrConfiguration: NotRequired[Mapping[str, AcrLevelConfigTypeTypeDef]]


class UpdateUserPoolRequestTypeDef(TypedDict):
    UserPoolId: str
    Policies: NotRequired[UserPoolPolicyTypeUnionTypeDef]
    DeletionProtection: NotRequired[DeletionProtectionTypeType]
    LambdaConfig: NotRequired[LambdaConfigTypeTypeDef]
    AutoVerifiedAttributes: NotRequired[Sequence[VerifiedAttributeTypeType]]
    SmsVerificationMessage: NotRequired[str]
    EmailVerificationMessage: NotRequired[str]
    EmailVerificationSubject: NotRequired[str]
    VerificationMessageTemplate: NotRequired[VerificationMessageTemplateTypeTypeDef]
    SmsAuthenticationMessage: NotRequired[str]
    UserAttributeUpdateSettings: NotRequired[UserAttributeUpdateSettingsTypeUnionTypeDef]
    MfaConfiguration: NotRequired[UserPoolMfaTypeType]
    DeviceConfiguration: NotRequired[DeviceConfigurationTypeTypeDef]
    EmailConfiguration: NotRequired[EmailConfigurationTypeTypeDef]
    SmsConfiguration: NotRequired[SmsConfigurationTypeTypeDef]
    UserPoolTags: NotRequired[Mapping[str, str]]
    AdminCreateUserConfig: NotRequired[AdminCreateUserConfigTypeTypeDef]
    UserPoolAddOns: NotRequired[UserPoolAddOnsTypeTypeDef]
    DcrConfiguration: NotRequired[DcrConfigurationTypeUnionTypeDef]
    AccountRecoverySetting: NotRequired[AccountRecoverySettingTypeUnionTypeDef]
    PoolName: NotRequired[str]
    UserPoolTier: NotRequired[UserPoolTierTypeType]
    KeyConfiguration: NotRequired[KeyConfigurationTypeTypeDef]
    IssuerConfiguration: NotRequired[IssuerConfigurationTypeTypeDef]
    AcrConfiguration: NotRequired[Mapping[str, AcrLevelConfigTypeTypeDef]]


class DescribeRiskConfigurationResponseTypeDef(TypedDict):
    RiskConfiguration: RiskConfigurationTypeTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class SetRiskConfigurationResponseTypeDef(TypedDict):
    RiskConfiguration: RiskConfigurationTypeTypeDef
    ResponseMetadata: ResponseMetadataTypeDef
