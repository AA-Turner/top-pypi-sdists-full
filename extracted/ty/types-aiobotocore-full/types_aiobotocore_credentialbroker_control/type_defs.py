"""
Type annotations for credentialbroker-control service type definitions.

[Documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_credentialbroker_control/type_defs/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from types_aiobotocore_credentialbroker_control.type_defs import ApiKeySecretOutputTypeDef

    data: ApiKeySecretOutputTypeDef = ...
    ```
"""

from __future__ import annotations

import sys
from collections.abc import Mapping, Sequence
from datetime import datetime
from typing import Any, Union

from .literals import (
    ActorTokenContentType,
    ClientAuthenticationMethodType,
    ClientSecretSourceType,
    EncryptionSourceType,
    GrantTypeType,
    ProviderStatusType,
    ProviderTypeType,
    SecretSourceType,
    StatusType,
)

if sys.version_info >= (3, 12):
    from typing import NotRequired, TypedDict
else:
    from typing_extensions import NotRequired, TypedDict


__all__ = (
    "ApiKeyCredentialProviderConfigurationInputTypeDef",
    "ApiKeyCredentialProviderConfigurationOutputTypeDef",
    "ApiKeySecretInputTypeDef",
    "ApiKeySecretOutputTypeDef",
    "AtlassianOAuthConfigurationInputTypeDef",
    "AtlassianOAuthConfigurationOutputTypeDef",
    "AuthorizationServerMetadataTypeDef",
    "ClientAuthenticationConfigurationInputTypeDef",
    "ClientAuthenticationConfigurationOutputTypeDef",
    "ClientSecretInputTypeDef",
    "CognitoOAuthConfigurationInputTypeDef",
    "CognitoOAuthConfigurationOutputTypeDef",
    "CreateCredentialProviderPoolRequestTypeDef",
    "CreateCredentialProviderPoolResponseTypeDef",
    "CreateCredentialProviderRequestTypeDef",
    "CreateCredentialProviderResponseTypeDef",
    "CredentialProviderConfigurationInputTypeDef",
    "CredentialProviderConfigurationOutputTypeDef",
    "CredentialProviderPoolSummaryTypeDef",
    "CredentialProviderSummaryTypeDef",
    "CustomOAuthConfigurationInputTypeDef",
    "CustomOAuthConfigurationOutputTypeDef",
    "CustomerManagedEncryptionTypeDef",
    "DeleteCredentialProviderPoolRequestTypeDef",
    "DeleteCredentialProviderPoolResponseTypeDef",
    "DeleteCredentialProviderRequestTypeDef",
    "DeleteCredentialProviderResponseTypeDef",
    "EncryptionConfigurationOutputTypeDef",
    "EncryptionConfigurationTypeDef",
    "EncryptionConfigurationUnionTypeDef",
    "GetCredentialProviderPoolRequestTypeDef",
    "GetCredentialProviderPoolRequestWaitExtraTypeDef",
    "GetCredentialProviderPoolRequestWaitTypeDef",
    "GetCredentialProviderPoolResponseTypeDef",
    "GetCredentialProviderRequestTypeDef",
    "GetCredentialProviderRequestWaitExtraTypeDef",
    "GetCredentialProviderRequestWaitTypeDef",
    "GetCredentialProviderResponseTypeDef",
    "GithubOAuthConfigurationInputTypeDef",
    "GithubOAuthConfigurationOutputTypeDef",
    "GoogleOAuthConfigurationInputTypeDef",
    "GoogleOAuthConfigurationOutputTypeDef",
    "IdentityCenterConfigurationTypeDef",
    "IdentityCenterUpdateTypeDef",
    "LinkedinOAuthConfigurationInputTypeDef",
    "LinkedinOAuthConfigurationOutputTypeDef",
    "ListCredentialProviderPoolsRequestPaginateTypeDef",
    "ListCredentialProviderPoolsRequestTypeDef",
    "ListCredentialProviderPoolsResponseTypeDef",
    "ListCredentialProvidersRequestPaginateTypeDef",
    "ListCredentialProvidersRequestTypeDef",
    "ListCredentialProvidersResponseTypeDef",
    "ListTagsForResourceRequestTypeDef",
    "ListTagsForResourceResponseTypeDef",
    "MicrosoftOAuthConfigurationInputTypeDef",
    "MicrosoftOAuthConfigurationOutputTypeDef",
    "OAuthCredentialProviderConfigurationInputTypeDef",
    "OAuthCredentialProviderConfigurationOutputTypeDef",
    "OAuthDiscoveryTypeDef",
    "OAuthVendorConfigurationInputTypeDef",
    "OAuthVendorConfigurationOutputTypeDef",
    "OktaOAuthConfigurationInputTypeDef",
    "OktaOAuthConfigurationOutputTypeDef",
    "OnBehalfOfTokenExchangeConfigurationInputTypeDef",
    "OnBehalfOfTokenExchangeConfigurationOutputTypeDef",
    "PaginatorConfigTypeDef",
    "ProviderEncryptionConfigurationTypeDef",
    "ResponseMetadataTypeDef",
    "SalesforceOAuthConfigurationInputTypeDef",
    "SalesforceOAuthConfigurationOutputTypeDef",
    "SecretReferenceTypeDef",
    "SlackOAuthConfigurationInputTypeDef",
    "SlackOAuthConfigurationOutputTypeDef",
    "SubjectTokenSourceConfigurationOutputTypeDef",
    "SubjectTokenSourceConfigurationTypeDef",
    "SubjectTokenSourceConfigurationUnionTypeDef",
    "TagResourceRequestTypeDef",
    "TokenExchangeActorConfigurationInputTypeDef",
    "TokenExchangeActorConfigurationOutputTypeDef",
    "TokenExchangeRequesterConfigurationInputTypeDef",
    "TokenExchangeRequesterConfigurationOutputTypeDef",
    "UntagResourceRequestTypeDef",
    "UpdateCredentialProviderPoolRequestTypeDef",
    "UpdateCredentialProviderPoolResponseTypeDef",
    "UpdateCredentialProviderRequestTypeDef",
    "UpdateCredentialProviderResponseTypeDef",
    "WaiterConfigTypeDef",
)


class ApiKeySecretOutputTypeDef(TypedDict):
    apiKeySecretArn: str
    apiKeySecretSource: SecretSourceType
    apiKeySecretJsonKey: NotRequired[str]


class SecretReferenceTypeDef(TypedDict):
    secretId: str
    jsonKey: str


class ClientAuthenticationConfigurationOutputTypeDef(TypedDict):
    clientAuthenticationMethod: NotRequired[ClientAuthenticationMethodType]
    clientId: NotRequired[str]
    clientSecretArn: NotRequired[str]
    clientSecretJsonKey: NotRequired[str]
    clientSecretSource: NotRequired[ClientSecretSourceType]


class AuthorizationServerMetadataTypeDef(TypedDict):
    issuer: str
    tokenEndpoint: str
    authorizationEndpoint: NotRequired[str]


class IdentityCenterConfigurationTypeDef(TypedDict):
    idcInstanceArn: str


class ResponseMetadataTypeDef(TypedDict):
    RequestId: str
    HTTPStatusCode: int
    HTTPHeaders: dict[str, str]
    RetryAttempts: int
    HostId: NotRequired[str]


class CredentialProviderPoolSummaryTypeDef(TypedDict):
    credentialProviderPoolArn: str
    credentialProviderPoolId: str
    name: str
    status: StatusType
    createdAt: NotRequired[datetime]
    updatedAt: NotRequired[datetime]


class CredentialProviderSummaryTypeDef(TypedDict):
    credentialProviderArn: str
    credentialProviderId: str
    credentialProviderPoolId: str
    name: str
    providerType: ProviderTypeType
    status: ProviderStatusType
    statusReason: NotRequired[str]
    createdAt: NotRequired[datetime]
    updatedAt: NotRequired[datetime]


class CustomerManagedEncryptionTypeDef(TypedDict):
    kmsKeyIdentifier: str


class DeleteCredentialProviderPoolRequestTypeDef(TypedDict):
    credentialProviderPoolIdentifier: str


class DeleteCredentialProviderRequestTypeDef(TypedDict):
    credentialProviderPoolIdentifier: str
    credentialProviderIdentifier: str


class GetCredentialProviderPoolRequestTypeDef(TypedDict):
    credentialProviderPoolIdentifier: str


class WaiterConfigTypeDef(TypedDict):
    Delay: NotRequired[int]
    MaxAttempts: NotRequired[int]


class GetCredentialProviderRequestTypeDef(TypedDict):
    credentialProviderPoolIdentifier: str
    credentialProviderIdentifier: str


class PaginatorConfigTypeDef(TypedDict):
    MaxItems: NotRequired[int]
    PageSize: NotRequired[int]
    StartingToken: NotRequired[str]


class ListCredentialProviderPoolsRequestTypeDef(TypedDict):
    nameContains: NotRequired[str]
    nextToken: NotRequired[str]
    maxResults: NotRequired[int]


class ListCredentialProvidersRequestTypeDef(TypedDict):
    credentialProviderPoolIdentifier: str
    nameContains: NotRequired[str]
    providerTypes: NotRequired[Sequence[ProviderTypeType]]
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class ListTagsForResourceRequestTypeDef(TypedDict):
    resourceArn: str


class TokenExchangeActorConfigurationInputTypeDef(TypedDict):
    actorTokenContent: ActorTokenContentType
    actorTokenScopes: NotRequired[Sequence[str]]


class SubjectTokenSourceConfigurationOutputTypeDef(TypedDict):
    iamIdentityCenter: NotRequired[dict[str, Any]]
    credentialProvider: NotRequired[str]
    credentialProviderSelf: NotRequired[dict[str, Any]]


class TokenExchangeActorConfigurationOutputTypeDef(TypedDict):
    actorTokenContent: ActorTokenContentType
    actorTokenScopes: NotRequired[list[str]]


class SubjectTokenSourceConfigurationTypeDef(TypedDict):
    iamIdentityCenter: NotRequired[Mapping[str, Any]]
    credentialProvider: NotRequired[str]
    credentialProviderSelf: NotRequired[Mapping[str, Any]]


class TagResourceRequestTypeDef(TypedDict):
    resourceArn: str
    tags: Mapping[str, str]


class UntagResourceRequestTypeDef(TypedDict):
    resourceArn: str
    tagKeys: Sequence[str]


class ApiKeyCredentialProviderConfigurationOutputTypeDef(TypedDict):
    apiKeySecretOutput: NotRequired[ApiKeySecretOutputTypeDef]


class ApiKeySecretInputTypeDef(TypedDict):
    apiKey: NotRequired[str]
    apiKeySecretReference: NotRequired[SecretReferenceTypeDef]


class ClientSecretInputTypeDef(TypedDict):
    clientSecret: NotRequired[str]
    clientSecretReference: NotRequired[SecretReferenceTypeDef]


class TokenExchangeRequesterConfigurationOutputTypeDef(TypedDict):
    requesterClientAuthenticationConfiguration: NotRequired[
        ClientAuthenticationConfigurationOutputTypeDef
    ]
    noClient: NotRequired[dict[str, Any]]


class OAuthDiscoveryTypeDef(TypedDict):
    discoveryUrl: NotRequired[str]
    authorizationServerMetadata: NotRequired[AuthorizationServerMetadataTypeDef]


class IdentityCenterUpdateTypeDef(TypedDict):
    associate: NotRequired[IdentityCenterConfigurationTypeDef]
    disassociate: NotRequired[Mapping[str, Any]]


class DeleteCredentialProviderPoolResponseTypeDef(TypedDict):
    credentialProviderPoolArn: str
    credentialProviderPoolId: str
    status: StatusType
    ResponseMetadata: ResponseMetadataTypeDef


class DeleteCredentialProviderResponseTypeDef(TypedDict):
    credentialProviderArn: str
    credentialProviderId: str
    credentialProviderPoolId: str
    providerType: ProviderTypeType
    status: ProviderStatusType
    ResponseMetadata: ResponseMetadataTypeDef


class ListTagsForResourceResponseTypeDef(TypedDict):
    tags: dict[str, str]
    ResponseMetadata: ResponseMetadataTypeDef


class ListCredentialProviderPoolsResponseTypeDef(TypedDict):
    items: list[CredentialProviderPoolSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class ListCredentialProvidersResponseTypeDef(TypedDict):
    items: list[CredentialProviderSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class EncryptionConfigurationOutputTypeDef(TypedDict):
    customerManaged: NotRequired[CustomerManagedEncryptionTypeDef]
    serviceManaged: NotRequired[dict[str, Any]]


class EncryptionConfigurationTypeDef(TypedDict):
    customerManaged: NotRequired[CustomerManagedEncryptionTypeDef]
    serviceManaged: NotRequired[Mapping[str, Any]]


class ProviderEncryptionConfigurationTypeDef(TypedDict):
    customerManaged: NotRequired[CustomerManagedEncryptionTypeDef]
    inheritFromPool: NotRequired[Mapping[str, Any]]


class GetCredentialProviderPoolRequestWaitExtraTypeDef(TypedDict):
    credentialProviderPoolIdentifier: str
    WaiterConfig: NotRequired[WaiterConfigTypeDef]


class GetCredentialProviderPoolRequestWaitTypeDef(TypedDict):
    credentialProviderPoolIdentifier: str
    WaiterConfig: NotRequired[WaiterConfigTypeDef]


class GetCredentialProviderRequestWaitExtraTypeDef(TypedDict):
    credentialProviderPoolIdentifier: str
    credentialProviderIdentifier: str
    WaiterConfig: NotRequired[WaiterConfigTypeDef]


class GetCredentialProviderRequestWaitTypeDef(TypedDict):
    credentialProviderPoolIdentifier: str
    credentialProviderIdentifier: str
    WaiterConfig: NotRequired[WaiterConfigTypeDef]


class ListCredentialProviderPoolsRequestPaginateTypeDef(TypedDict):
    nameContains: NotRequired[str]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListCredentialProvidersRequestPaginateTypeDef(TypedDict):
    credentialProviderPoolIdentifier: str
    nameContains: NotRequired[str]
    providerTypes: NotRequired[Sequence[ProviderTypeType]]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


SubjectTokenSourceConfigurationUnionTypeDef = Union[
    SubjectTokenSourceConfigurationTypeDef, SubjectTokenSourceConfigurationOutputTypeDef
]


class ApiKeyCredentialProviderConfigurationInputTypeDef(TypedDict):
    apiKeySecretInput: NotRequired[ApiKeySecretInputTypeDef]


class ClientAuthenticationConfigurationInputTypeDef(TypedDict):
    clientId: str
    clientAuthenticationMethod: NotRequired[ClientAuthenticationMethodType]
    clientSecret: NotRequired[ClientSecretInputTypeDef]


class OnBehalfOfTokenExchangeConfigurationOutputTypeDef(TypedDict):
    subjectTokenSource: SubjectTokenSourceConfigurationOutputTypeDef
    tokenExchangeActorConfiguration: NotRequired[TokenExchangeActorConfigurationOutputTypeDef]
    tokenExchangeRequesterConfiguration: NotRequired[
        TokenExchangeRequesterConfigurationOutputTypeDef
    ]


class AtlassianOAuthConfigurationOutputTypeDef(TypedDict):
    oauthDiscovery: NotRequired[OAuthDiscoveryTypeDef]
    clientAuthenticationConfiguration: NotRequired[ClientAuthenticationConfigurationOutputTypeDef]


class GithubOAuthConfigurationOutputTypeDef(TypedDict):
    oauthDiscovery: NotRequired[OAuthDiscoveryTypeDef]
    clientAuthenticationConfiguration: NotRequired[ClientAuthenticationConfigurationOutputTypeDef]


class GoogleOAuthConfigurationOutputTypeDef(TypedDict):
    oauthDiscovery: NotRequired[OAuthDiscoveryTypeDef]
    clientAuthenticationConfiguration: NotRequired[ClientAuthenticationConfigurationOutputTypeDef]


class LinkedinOAuthConfigurationOutputTypeDef(TypedDict):
    oauthDiscovery: NotRequired[OAuthDiscoveryTypeDef]
    clientAuthenticationConfiguration: NotRequired[ClientAuthenticationConfigurationOutputTypeDef]


class SlackOAuthConfigurationOutputTypeDef(TypedDict):
    oauthDiscovery: NotRequired[OAuthDiscoveryTypeDef]
    clientAuthenticationConfiguration: NotRequired[ClientAuthenticationConfigurationOutputTypeDef]


class CreateCredentialProviderPoolResponseTypeDef(TypedDict):
    credentialProviderPoolArn: str
    credentialProviderPoolId: str
    name: str
    status: StatusType
    encryptionConfiguration: EncryptionConfigurationOutputTypeDef
    identityCenterConfiguration: IdentityCenterConfigurationTypeDef
    identityCenterApplicationArn: str
    createdAt: datetime
    updatedAt: datetime
    ResponseMetadata: ResponseMetadataTypeDef


class GetCredentialProviderPoolResponseTypeDef(TypedDict):
    credentialProviderPoolArn: str
    credentialProviderPoolId: str
    name: str
    status: StatusType
    encryptionConfiguration: EncryptionConfigurationOutputTypeDef
    identityCenterConfiguration: IdentityCenterConfigurationTypeDef
    identityCenterApplicationArn: str
    statusReason: str
    createdAt: datetime
    updatedAt: datetime
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateCredentialProviderPoolResponseTypeDef(TypedDict):
    credentialProviderPoolArn: str
    credentialProviderPoolId: str
    name: str
    status: StatusType
    encryptionConfiguration: EncryptionConfigurationOutputTypeDef
    identityCenterConfiguration: IdentityCenterConfigurationTypeDef
    identityCenterApplicationArn: str
    createdAt: datetime
    updatedAt: datetime
    ResponseMetadata: ResponseMetadataTypeDef


EncryptionConfigurationUnionTypeDef = Union[
    EncryptionConfigurationTypeDef, EncryptionConfigurationOutputTypeDef
]


class AtlassianOAuthConfigurationInputTypeDef(TypedDict):
    clientAuthenticationConfiguration: NotRequired[ClientAuthenticationConfigurationInputTypeDef]


class GithubOAuthConfigurationInputTypeDef(TypedDict):
    clientAuthenticationConfiguration: NotRequired[ClientAuthenticationConfigurationInputTypeDef]


class GoogleOAuthConfigurationInputTypeDef(TypedDict):
    clientAuthenticationConfiguration: NotRequired[ClientAuthenticationConfigurationInputTypeDef]


class LinkedinOAuthConfigurationInputTypeDef(TypedDict):
    clientAuthenticationConfiguration: NotRequired[ClientAuthenticationConfigurationInputTypeDef]


class SlackOAuthConfigurationInputTypeDef(TypedDict):
    clientAuthenticationConfiguration: NotRequired[ClientAuthenticationConfigurationInputTypeDef]


class TokenExchangeRequesterConfigurationInputTypeDef(TypedDict):
    requesterClientAuthenticationConfiguration: NotRequired[
        ClientAuthenticationConfigurationInputTypeDef
    ]
    noClient: NotRequired[Mapping[str, Any]]


class CognitoOAuthConfigurationOutputTypeDef(TypedDict):
    oauthDiscovery: NotRequired[OAuthDiscoveryTypeDef]
    clientAuthenticationConfiguration: NotRequired[ClientAuthenticationConfigurationOutputTypeDef]
    onBehalfOfTokenExchangeConfiguration: NotRequired[
        OnBehalfOfTokenExchangeConfigurationOutputTypeDef
    ]


class CustomOAuthConfigurationOutputTypeDef(TypedDict):
    oauthDiscovery: NotRequired[OAuthDiscoveryTypeDef]
    clientAuthenticationConfiguration: NotRequired[ClientAuthenticationConfigurationOutputTypeDef]
    onBehalfOfTokenExchangeConfiguration: NotRequired[
        OnBehalfOfTokenExchangeConfigurationOutputTypeDef
    ]


class MicrosoftOAuthConfigurationOutputTypeDef(TypedDict):
    oauthDiscovery: NotRequired[OAuthDiscoveryTypeDef]
    clientAuthenticationConfiguration: NotRequired[ClientAuthenticationConfigurationOutputTypeDef]
    onBehalfOfTokenExchangeConfiguration: NotRequired[
        OnBehalfOfTokenExchangeConfigurationOutputTypeDef
    ]


class OktaOAuthConfigurationOutputTypeDef(TypedDict):
    oauthDiscovery: NotRequired[OAuthDiscoveryTypeDef]
    clientAuthenticationConfiguration: NotRequired[ClientAuthenticationConfigurationOutputTypeDef]
    onBehalfOfTokenExchangeConfiguration: NotRequired[
        OnBehalfOfTokenExchangeConfigurationOutputTypeDef
    ]


class SalesforceOAuthConfigurationOutputTypeDef(TypedDict):
    oauthDiscovery: NotRequired[OAuthDiscoveryTypeDef]
    clientAuthenticationConfiguration: NotRequired[ClientAuthenticationConfigurationOutputTypeDef]
    onBehalfOfTokenExchangeConfiguration: NotRequired[
        OnBehalfOfTokenExchangeConfigurationOutputTypeDef
    ]


class CreateCredentialProviderPoolRequestTypeDef(TypedDict):
    name: str
    clientToken: NotRequired[str]
    encryptionConfiguration: NotRequired[EncryptionConfigurationUnionTypeDef]
    identityCenterConfiguration: NotRequired[IdentityCenterConfigurationTypeDef]
    tags: NotRequired[Mapping[str, str]]


class UpdateCredentialProviderPoolRequestTypeDef(TypedDict):
    credentialProviderPoolIdentifier: str
    name: NotRequired[str]
    encryptionConfiguration: NotRequired[EncryptionConfigurationUnionTypeDef]
    identityCenterUpdate: NotRequired[IdentityCenterUpdateTypeDef]


class OnBehalfOfTokenExchangeConfigurationInputTypeDef(TypedDict):
    subjectTokenSource: SubjectTokenSourceConfigurationUnionTypeDef
    tokenExchangeActorConfiguration: NotRequired[TokenExchangeActorConfigurationInputTypeDef]
    tokenExchangeRequesterConfiguration: NotRequired[
        TokenExchangeRequesterConfigurationInputTypeDef
    ]


class OAuthVendorConfigurationOutputTypeDef(TypedDict):
    githubConfiguration: NotRequired[GithubOAuthConfigurationOutputTypeDef]
    googleConfiguration: NotRequired[GoogleOAuthConfigurationOutputTypeDef]
    cognitoConfiguration: NotRequired[CognitoOAuthConfigurationOutputTypeDef]
    microsoftConfiguration: NotRequired[MicrosoftOAuthConfigurationOutputTypeDef]
    atlassianConfiguration: NotRequired[AtlassianOAuthConfigurationOutputTypeDef]
    oktaConfiguration: NotRequired[OktaOAuthConfigurationOutputTypeDef]
    slackConfiguration: NotRequired[SlackOAuthConfigurationOutputTypeDef]
    salesforceConfiguration: NotRequired[SalesforceOAuthConfigurationOutputTypeDef]
    linkedinConfiguration: NotRequired[LinkedinOAuthConfigurationOutputTypeDef]
    customConfiguration: NotRequired[CustomOAuthConfigurationOutputTypeDef]


class CognitoOAuthConfigurationInputTypeDef(TypedDict):
    userPoolId: str
    clientAuthenticationConfiguration: NotRequired[ClientAuthenticationConfigurationInputTypeDef]
    cognitoRegion: NotRequired[str]
    onBehalfOfTokenExchangeConfiguration: NotRequired[
        OnBehalfOfTokenExchangeConfigurationInputTypeDef
    ]


class CustomOAuthConfigurationInputTypeDef(TypedDict):
    oauthDiscovery: OAuthDiscoveryTypeDef
    clientAuthenticationConfiguration: NotRequired[ClientAuthenticationConfigurationInputTypeDef]
    onBehalfOfTokenExchangeConfiguration: NotRequired[
        OnBehalfOfTokenExchangeConfigurationInputTypeDef
    ]


class MicrosoftOAuthConfigurationInputTypeDef(TypedDict):
    clientAuthenticationConfiguration: NotRequired[ClientAuthenticationConfigurationInputTypeDef]
    tenantId: NotRequired[str]
    onBehalfOfTokenExchangeConfiguration: NotRequired[
        OnBehalfOfTokenExchangeConfigurationInputTypeDef
    ]


class OktaOAuthConfigurationInputTypeDef(TypedDict):
    oktaDomain: str
    clientAuthenticationConfiguration: NotRequired[ClientAuthenticationConfigurationInputTypeDef]
    onBehalfOfTokenExchangeConfiguration: NotRequired[
        OnBehalfOfTokenExchangeConfigurationInputTypeDef
    ]


class SalesforceOAuthConfigurationInputTypeDef(TypedDict):
    instanceUrl: str
    clientAuthenticationConfiguration: NotRequired[ClientAuthenticationConfigurationInputTypeDef]
    onBehalfOfTokenExchangeConfiguration: NotRequired[
        OnBehalfOfTokenExchangeConfigurationInputTypeDef
    ]


class OAuthCredentialProviderConfigurationOutputTypeDef(TypedDict):
    allowedGrantTypes: list[GrantTypeType]
    vendorConfigurationOutput: NotRequired[OAuthVendorConfigurationOutputTypeDef]
    encryptionConfiguration: NotRequired[EncryptionConfigurationOutputTypeDef]
    encryptionSource: NotRequired[EncryptionSourceType]
    identityCenterApplicationArn: NotRequired[str]
    idcInstanceArn: NotRequired[str]
    allowedSessionBindingUrls: NotRequired[list[str]]
    callbackUrls: NotRequired[list[str]]


class OAuthVendorConfigurationInputTypeDef(TypedDict):
    githubConfiguration: NotRequired[GithubOAuthConfigurationInputTypeDef]
    googleConfiguration: NotRequired[GoogleOAuthConfigurationInputTypeDef]
    cognitoConfiguration: NotRequired[CognitoOAuthConfigurationInputTypeDef]
    microsoftConfiguration: NotRequired[MicrosoftOAuthConfigurationInputTypeDef]
    atlassianConfiguration: NotRequired[AtlassianOAuthConfigurationInputTypeDef]
    oktaConfiguration: NotRequired[OktaOAuthConfigurationInputTypeDef]
    slackConfiguration: NotRequired[SlackOAuthConfigurationInputTypeDef]
    salesforceConfiguration: NotRequired[SalesforceOAuthConfigurationInputTypeDef]
    linkedinConfiguration: NotRequired[LinkedinOAuthConfigurationInputTypeDef]
    customConfiguration: NotRequired[CustomOAuthConfigurationInputTypeDef]


class CredentialProviderConfigurationOutputTypeDef(TypedDict):
    oauthConfiguration: NotRequired[OAuthCredentialProviderConfigurationOutputTypeDef]
    apiKeyConfiguration: NotRequired[ApiKeyCredentialProviderConfigurationOutputTypeDef]


class OAuthCredentialProviderConfigurationInputTypeDef(TypedDict):
    allowedGrantTypes: NotRequired[Sequence[GrantTypeType]]
    vendorConfigurationInput: NotRequired[OAuthVendorConfigurationInputTypeDef]
    allowedSessionBindingUrls: NotRequired[Sequence[str]]
    providerEncryptionConfiguration: NotRequired[ProviderEncryptionConfigurationTypeDef]


class CreateCredentialProviderResponseTypeDef(TypedDict):
    credentialProviderArn: str
    credentialProviderId: str
    credentialProviderPoolId: str
    name: str
    providerType: ProviderTypeType
    status: ProviderStatusType
    providerConfiguration: CredentialProviderConfigurationOutputTypeDef
    statusReason: str
    createdAt: datetime
    updatedAt: datetime
    tags: dict[str, str]
    ResponseMetadata: ResponseMetadataTypeDef


class GetCredentialProviderResponseTypeDef(TypedDict):
    credentialProviderArn: str
    credentialProviderId: str
    credentialProviderPoolId: str
    name: str
    providerType: ProviderTypeType
    status: ProviderStatusType
    providerConfiguration: CredentialProviderConfigurationOutputTypeDef
    statusReason: str
    createdAt: datetime
    updatedAt: datetime
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateCredentialProviderResponseTypeDef(TypedDict):
    credentialProviderArn: str
    credentialProviderId: str
    credentialProviderPoolId: str
    name: str
    providerType: ProviderTypeType
    status: ProviderStatusType
    providerConfiguration: CredentialProviderConfigurationOutputTypeDef
    statusReason: str
    createdAt: datetime
    updatedAt: datetime
    ResponseMetadata: ResponseMetadataTypeDef


class CredentialProviderConfigurationInputTypeDef(TypedDict):
    oauthConfiguration: NotRequired[OAuthCredentialProviderConfigurationInputTypeDef]
    apiKeyConfiguration: NotRequired[ApiKeyCredentialProviderConfigurationInputTypeDef]


class CreateCredentialProviderRequestTypeDef(TypedDict):
    credentialProviderPoolIdentifier: str
    name: str
    providerConfigurationInput: CredentialProviderConfigurationInputTypeDef
    clientToken: NotRequired[str]
    tags: NotRequired[Mapping[str, str]]


class UpdateCredentialProviderRequestTypeDef(TypedDict):
    credentialProviderPoolIdentifier: str
    credentialProviderIdentifier: str
    name: NotRequired[str]
    providerConfigurationInput: NotRequired[CredentialProviderConfigurationInputTypeDef]
