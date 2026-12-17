from chalk._gen.buf.validate import validate_pb2 as _validate_pb2
from chalk._gen.chalk.auth.v1 import audit_pb2 as _audit_pb2
from chalk._gen.chalk.auth.v1 import permissions_pb2 as _permissions_pb2
from chalk._gen.chalk.server.v1 import link_pb2 as _link_pb2
from chalk._gen.chalk.utils.v1 import sensitive_pb2 as _sensitive_pb2
from google.protobuf import duration_pb2 as _duration_pb2
from google.protobuf import timestamp_pb2 as _timestamp_pb2
from google.protobuf.internal import containers as _containers
from google.protobuf.internal import enum_type_wrapper as _enum_type_wrapper
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import (
    ClassVar as _ClassVar,
    Iterable as _Iterable,
    Mapping as _Mapping,
    Optional as _Optional,
    Union as _Union,
)

DESCRIPTOR: _descriptor.FileDescriptor

class ServiceKind(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
    __slots__ = ()
    SERVICE_KIND_UNSPECIFIED: _ClassVar[ServiceKind]
    SERVICE_KIND_DATAPLANE_API_SERVER: _ClassVar[ServiceKind]
    SERVICE_KIND_DATAPLANE_CONTROLLER: _ClassVar[ServiceKind]
    SERVICE_KIND_DATAPLANE_REVERSE_TUNNEL: _ClassVar[ServiceKind]

class TeamOnboardingBlocker(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
    __slots__ = ()
    TEAM_ONBOARDING_BLOCKER_UNSPECIFIED: _ClassVar[TeamOnboardingBlocker]
    TEAM_ONBOARDING_BLOCKER_CREDIT_CARD: _ClassVar[TeamOnboardingBlocker]

SERVICE_KIND_UNSPECIFIED: ServiceKind
SERVICE_KIND_DATAPLANE_API_SERVER: ServiceKind
SERVICE_KIND_DATAPLANE_CONTROLLER: ServiceKind
SERVICE_KIND_DATAPLANE_REVERSE_TUNNEL: ServiceKind
TEAM_ONBOARDING_BLOCKER_UNSPECIFIED: TeamOnboardingBlocker
TEAM_ONBOARDING_BLOCKER_CREDIT_CARD: TeamOnboardingBlocker

class AdapterUser(_message.Message):
    __slots__ = ("id", "email_verified", "team_id", "name", "email", "image")
    ID_FIELD_NUMBER: _ClassVar[int]
    EMAIL_VERIFIED_FIELD_NUMBER: _ClassVar[int]
    TEAM_ID_FIELD_NUMBER: _ClassVar[int]
    NAME_FIELD_NUMBER: _ClassVar[int]
    EMAIL_FIELD_NUMBER: _ClassVar[int]
    IMAGE_FIELD_NUMBER: _ClassVar[int]
    id: str
    email_verified: _timestamp_pb2.Timestamp
    team_id: str
    name: str
    email: str
    image: str
    def __init__(
        self,
        id: _Optional[str] = ...,
        email_verified: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...,
        team_id: _Optional[str] = ...,
        name: _Optional[str] = ...,
        email: _Optional[str] = ...,
        image: _Optional[str] = ...,
    ) -> None: ...

class AdapterUserNoId(_message.Message):
    __slots__ = ("email_verified", "team_id", "name", "email", "image")
    EMAIL_VERIFIED_FIELD_NUMBER: _ClassVar[int]
    TEAM_ID_FIELD_NUMBER: _ClassVar[int]
    NAME_FIELD_NUMBER: _ClassVar[int]
    EMAIL_FIELD_NUMBER: _ClassVar[int]
    IMAGE_FIELD_NUMBER: _ClassVar[int]
    email_verified: _timestamp_pb2.Timestamp
    team_id: str
    name: str
    email: str
    image: str
    def __init__(
        self,
        email_verified: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...,
        team_id: _Optional[str] = ...,
        name: _Optional[str] = ...,
        email: _Optional[str] = ...,
        image: _Optional[str] = ...,
    ) -> None: ...

class AdapterSession(_message.Message):
    __slots__ = ("id", "session_token", "user_id", "expires")
    ID_FIELD_NUMBER: _ClassVar[int]
    SESSION_TOKEN_FIELD_NUMBER: _ClassVar[int]
    USER_ID_FIELD_NUMBER: _ClassVar[int]
    EXPIRES_FIELD_NUMBER: _ClassVar[int]
    id: str
    session_token: str
    user_id: str
    expires: _timestamp_pb2.Timestamp
    def __init__(
        self,
        id: _Optional[str] = ...,
        session_token: _Optional[str] = ...,
        user_id: _Optional[str] = ...,
        expires: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...,
    ) -> None: ...

class AdapterCreateSession(_message.Message):
    __slots__ = ("session_token", "user_id", "expires")
    SESSION_TOKEN_FIELD_NUMBER: _ClassVar[int]
    USER_ID_FIELD_NUMBER: _ClassVar[int]
    EXPIRES_FIELD_NUMBER: _ClassVar[int]
    session_token: str
    user_id: str
    expires: _timestamp_pb2.Timestamp
    def __init__(
        self,
        session_token: _Optional[str] = ...,
        user_id: _Optional[str] = ...,
        expires: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...,
    ) -> None: ...

class UpdateAdapterSession(_message.Message):
    __slots__ = ("id", "session_token", "user_id", "expires")
    ID_FIELD_NUMBER: _ClassVar[int]
    SESSION_TOKEN_FIELD_NUMBER: _ClassVar[int]
    USER_ID_FIELD_NUMBER: _ClassVar[int]
    EXPIRES_FIELD_NUMBER: _ClassVar[int]
    id: str
    session_token: str
    user_id: str
    expires: _timestamp_pb2.Timestamp
    def __init__(
        self,
        id: _Optional[str] = ...,
        session_token: _Optional[str] = ...,
        user_id: _Optional[str] = ...,
        expires: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...,
    ) -> None: ...

class NextAccount(_message.Message):
    __slots__ = (
        "provider_account_id",
        "user_id",
        "provider",
        "type",
        "access_token",
        "expires_at",
        "scope",
        "token_type",
        "id_token",
        "refresh_token",
        "session_state",
        "oauth_token_secret",
        "oauth_token",
        "refresh_token_expires_in",
    )
    PROVIDER_ACCOUNT_ID_FIELD_NUMBER: _ClassVar[int]
    USER_ID_FIELD_NUMBER: _ClassVar[int]
    PROVIDER_FIELD_NUMBER: _ClassVar[int]
    TYPE_FIELD_NUMBER: _ClassVar[int]
    ACCESS_TOKEN_FIELD_NUMBER: _ClassVar[int]
    EXPIRES_AT_FIELD_NUMBER: _ClassVar[int]
    SCOPE_FIELD_NUMBER: _ClassVar[int]
    TOKEN_TYPE_FIELD_NUMBER: _ClassVar[int]
    ID_TOKEN_FIELD_NUMBER: _ClassVar[int]
    REFRESH_TOKEN_FIELD_NUMBER: _ClassVar[int]
    SESSION_STATE_FIELD_NUMBER: _ClassVar[int]
    OAUTH_TOKEN_SECRET_FIELD_NUMBER: _ClassVar[int]
    OAUTH_TOKEN_FIELD_NUMBER: _ClassVar[int]
    REFRESH_TOKEN_EXPIRES_IN_FIELD_NUMBER: _ClassVar[int]
    provider_account_id: str
    user_id: str
    provider: str
    type: str
    access_token: str
    expires_at: int
    scope: str
    token_type: str
    id_token: str
    refresh_token: str
    session_state: str
    oauth_token_secret: str
    oauth_token: str
    refresh_token_expires_in: int
    def __init__(
        self,
        provider_account_id: _Optional[str] = ...,
        user_id: _Optional[str] = ...,
        provider: _Optional[str] = ...,
        type: _Optional[str] = ...,
        access_token: _Optional[str] = ...,
        expires_at: _Optional[int] = ...,
        scope: _Optional[str] = ...,
        token_type: _Optional[str] = ...,
        id_token: _Optional[str] = ...,
        refresh_token: _Optional[str] = ...,
        session_state: _Optional[str] = ...,
        oauth_token_secret: _Optional[str] = ...,
        oauth_token: _Optional[str] = ...,
        refresh_token_expires_in: _Optional[int] = ...,
    ) -> None: ...

class VerificationToken(_message.Message):
    __slots__ = ("identifier", "expires", "token")
    IDENTIFIER_FIELD_NUMBER: _ClassVar[int]
    EXPIRES_FIELD_NUMBER: _ClassVar[int]
    TOKEN_FIELD_NUMBER: _ClassVar[int]
    identifier: str
    expires: _timestamp_pb2.Timestamp
    token: str
    def __init__(
        self,
        identifier: _Optional[str] = ...,
        expires: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...,
        token: _Optional[str] = ...,
    ) -> None: ...

class CheckTeamInvitesRequest(_message.Message):
    __slots__ = ("user_id",)
    USER_ID_FIELD_NUMBER: _ClassVar[int]
    user_id: str
    def __init__(self, user_id: _Optional[str] = ...) -> None: ...

class CheckTeamInvitesResponse(_message.Message):
    __slots__ = ("team_id",)
    TEAM_ID_FIELD_NUMBER: _ClassVar[int]
    team_id: str
    def __init__(self, team_id: _Optional[str] = ...) -> None: ...

class CreateUserRequest(_message.Message):
    __slots__ = ("user",)
    USER_FIELD_NUMBER: _ClassVar[int]
    user: AdapterUserNoId
    def __init__(self, user: _Optional[_Union[AdapterUserNoId, _Mapping]] = ...) -> None: ...

class GetUserByIdRequest(_message.Message):
    __slots__ = ("user_id",)
    USER_ID_FIELD_NUMBER: _ClassVar[int]
    user_id: str
    def __init__(self, user_id: _Optional[str] = ...) -> None: ...

class GetUserByEmailRequest(_message.Message):
    __slots__ = ("email",)
    EMAIL_FIELD_NUMBER: _ClassVar[int]
    email: str
    def __init__(self, email: _Optional[str] = ...) -> None: ...

class GetUserByAccountRequest(_message.Message):
    __slots__ = ("provider_account_id", "provider")
    PROVIDER_ACCOUNT_ID_FIELD_NUMBER: _ClassVar[int]
    PROVIDER_FIELD_NUMBER: _ClassVar[int]
    provider_account_id: str
    provider: str
    def __init__(self, provider_account_id: _Optional[str] = ..., provider: _Optional[str] = ...) -> None: ...

class UpdateUserFields(_message.Message):
    __slots__ = ("email_verified", "team_id", "name", "email", "image")
    EMAIL_VERIFIED_FIELD_NUMBER: _ClassVar[int]
    TEAM_ID_FIELD_NUMBER: _ClassVar[int]
    NAME_FIELD_NUMBER: _ClassVar[int]
    EMAIL_FIELD_NUMBER: _ClassVar[int]
    IMAGE_FIELD_NUMBER: _ClassVar[int]
    email_verified: _timestamp_pb2.Timestamp
    team_id: str
    name: str
    email: str
    image: str
    def __init__(
        self,
        email_verified: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...,
        team_id: _Optional[str] = ...,
        name: _Optional[str] = ...,
        email: _Optional[str] = ...,
        image: _Optional[str] = ...,
    ) -> None: ...

class UpdateUserRequest(_message.Message):
    __slots__ = ("id", "fields")
    ID_FIELD_NUMBER: _ClassVar[int]
    FIELDS_FIELD_NUMBER: _ClassVar[int]
    id: str
    fields: UpdateUserFields
    def __init__(
        self, id: _Optional[str] = ..., fields: _Optional[_Union[UpdateUserFields, _Mapping]] = ...
    ) -> None: ...

class LinkAccountRequest(_message.Message):
    __slots__ = ("account",)
    ACCOUNT_FIELD_NUMBER: _ClassVar[int]
    account: NextAccount
    def __init__(self, account: _Optional[_Union[NextAccount, _Mapping]] = ...) -> None: ...

class CreateSessionRequest(_message.Message):
    __slots__ = ("session",)
    SESSION_FIELD_NUMBER: _ClassVar[int]
    session: AdapterCreateSession
    def __init__(self, session: _Optional[_Union[AdapterCreateSession, _Mapping]] = ...) -> None: ...

class GetSessionAndUserRequest(_message.Message):
    __slots__ = ("session_token",)
    SESSION_TOKEN_FIELD_NUMBER: _ClassVar[int]
    session_token: str
    def __init__(self, session_token: _Optional[str] = ...) -> None: ...

class GetSessionAndUserResponse(_message.Message):
    __slots__ = ("session", "user")
    SESSION_FIELD_NUMBER: _ClassVar[int]
    USER_FIELD_NUMBER: _ClassVar[int]
    session: AdapterSession
    user: AdapterUser
    def __init__(
        self,
        session: _Optional[_Union[AdapterSession, _Mapping]] = ...,
        user: _Optional[_Union[AdapterUser, _Mapping]] = ...,
    ) -> None: ...

class UpdateSessionRequest(_message.Message):
    __slots__ = ("session",)
    SESSION_FIELD_NUMBER: _ClassVar[int]
    session: UpdateAdapterSession
    def __init__(self, session: _Optional[_Union[UpdateAdapterSession, _Mapping]] = ...) -> None: ...

class DeleteSessionRequest(_message.Message):
    __slots__ = ("session_token",)
    SESSION_TOKEN_FIELD_NUMBER: _ClassVar[int]
    session_token: str
    def __init__(self, session_token: _Optional[str] = ...) -> None: ...

class CreateVerificationTokenRequest(_message.Message):
    __slots__ = ("verification_token",)
    VERIFICATION_TOKEN_FIELD_NUMBER: _ClassVar[int]
    verification_token: VerificationToken
    def __init__(self, verification_token: _Optional[_Union[VerificationToken, _Mapping]] = ...) -> None: ...

class UseVerificationTokenRequest(_message.Message):
    __slots__ = ("identifier", "token")
    IDENTIFIER_FIELD_NUMBER: _ClassVar[int]
    TOKEN_FIELD_NUMBER: _ClassVar[int]
    identifier: str
    token: str
    def __init__(self, identifier: _Optional[str] = ..., token: _Optional[str] = ...) -> None: ...

class ReportEmailCodeSignInRefusalRequest(_message.Message):
    __slots__ = ("identifier", "status_detail")
    IDENTIFIER_FIELD_NUMBER: _ClassVar[int]
    STATUS_DETAIL_FIELD_NUMBER: _ClassVar[int]
    identifier: str
    status_detail: str
    def __init__(self, identifier: _Optional[str] = ..., status_detail: _Optional[str] = ...) -> None: ...

class UpsertUserByEmailFields(_message.Message):
    __slots__ = ("email_verified", "name", "team_id")
    EMAIL_VERIFIED_FIELD_NUMBER: _ClassVar[int]
    NAME_FIELD_NUMBER: _ClassVar[int]
    TEAM_ID_FIELD_NUMBER: _ClassVar[int]
    email_verified: _timestamp_pb2.Timestamp
    name: str
    team_id: str
    def __init__(
        self,
        email_verified: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...,
        name: _Optional[str] = ...,
        team_id: _Optional[str] = ...,
    ) -> None: ...

class UpsertUserByEmailRequest(_message.Message):
    __slots__ = ("email", "fields")
    EMAIL_FIELD_NUMBER: _ClassVar[int]
    FIELDS_FIELD_NUMBER: _ClassVar[int]
    email: str
    fields: UpsertUserByEmailFields
    def __init__(
        self, email: _Optional[str] = ..., fields: _Optional[_Union[UpsertUserByEmailFields, _Mapping]] = ...
    ) -> None: ...

class CreateUserResponse(_message.Message):
    __slots__ = ("user",)
    USER_FIELD_NUMBER: _ClassVar[int]
    user: AdapterUser
    def __init__(self, user: _Optional[_Union[AdapterUser, _Mapping]] = ...) -> None: ...

class GetUserByIdResponse(_message.Message):
    __slots__ = ("user",)
    USER_FIELD_NUMBER: _ClassVar[int]
    user: AdapterUser
    def __init__(self, user: _Optional[_Union[AdapterUser, _Mapping]] = ...) -> None: ...

class GetUserByEmailResponse(_message.Message):
    __slots__ = ("user",)
    USER_FIELD_NUMBER: _ClassVar[int]
    user: AdapterUser
    def __init__(self, user: _Optional[_Union[AdapterUser, _Mapping]] = ...) -> None: ...

class GetUserByAccountResponse(_message.Message):
    __slots__ = ("user",)
    USER_FIELD_NUMBER: _ClassVar[int]
    user: AdapterUser
    def __init__(self, user: _Optional[_Union[AdapterUser, _Mapping]] = ...) -> None: ...

class UpdateUserResponse(_message.Message):
    __slots__ = ("user",)
    USER_FIELD_NUMBER: _ClassVar[int]
    user: AdapterUser
    def __init__(self, user: _Optional[_Union[AdapterUser, _Mapping]] = ...) -> None: ...

class LinkAccountResponse(_message.Message):
    __slots__ = ("account",)
    ACCOUNT_FIELD_NUMBER: _ClassVar[int]
    account: NextAccount
    def __init__(self, account: _Optional[_Union[NextAccount, _Mapping]] = ...) -> None: ...

class CreateSessionResponse(_message.Message):
    __slots__ = ("session",)
    SESSION_FIELD_NUMBER: _ClassVar[int]
    session: AdapterSession
    def __init__(self, session: _Optional[_Union[AdapterSession, _Mapping]] = ...) -> None: ...

class UpdateSessionResponse(_message.Message):
    __slots__ = ("session",)
    SESSION_FIELD_NUMBER: _ClassVar[int]
    session: AdapterSession
    def __init__(self, session: _Optional[_Union[AdapterSession, _Mapping]] = ...) -> None: ...

class DeleteSessionResponse(_message.Message):
    __slots__ = ("session",)
    SESSION_FIELD_NUMBER: _ClassVar[int]
    session: AdapterSession
    def __init__(self, session: _Optional[_Union[AdapterSession, _Mapping]] = ...) -> None: ...

class CreateVerificationTokenResponse(_message.Message):
    __slots__ = ("verification_token",)
    VERIFICATION_TOKEN_FIELD_NUMBER: _ClassVar[int]
    verification_token: VerificationToken
    def __init__(self, verification_token: _Optional[_Union[VerificationToken, _Mapping]] = ...) -> None: ...

class UseVerificationTokenResponse(_message.Message):
    __slots__ = ("verification_token",)
    VERIFICATION_TOKEN_FIELD_NUMBER: _ClassVar[int]
    verification_token: VerificationToken
    def __init__(self, verification_token: _Optional[_Union[VerificationToken, _Mapping]] = ...) -> None: ...

class ReportEmailCodeSignInRefusalResponse(_message.Message):
    __slots__ = ()
    def __init__(self) -> None: ...

class UpsertUserByEmailResponse(_message.Message):
    __slots__ = ("user",)
    USER_FIELD_NUMBER: _ClassVar[int]
    user: AdapterUser
    def __init__(self, user: _Optional[_Union[AdapterUser, _Mapping]] = ...) -> None: ...

class SelfServiceCreateTeamRequest(_message.Message):
    __slots__ = ("user_id", "team_name", "signup_link_attempt_id", "company_name")
    USER_ID_FIELD_NUMBER: _ClassVar[int]
    TEAM_NAME_FIELD_NUMBER: _ClassVar[int]
    SIGNUP_LINK_ATTEMPT_ID_FIELD_NUMBER: _ClassVar[int]
    COMPANY_NAME_FIELD_NUMBER: _ClassVar[int]
    user_id: str
    team_name: str
    signup_link_attempt_id: str
    company_name: str
    def __init__(
        self,
        user_id: _Optional[str] = ...,
        team_name: _Optional[str] = ...,
        signup_link_attempt_id: _Optional[str] = ...,
        company_name: _Optional[str] = ...,
    ) -> None: ...

class SelfServiceCreateTeamResponse(_message.Message):
    __slots__ = ("team_id", "project_id")
    TEAM_ID_FIELD_NUMBER: _ClassVar[int]
    PROJECT_ID_FIELD_NUMBER: _ClassVar[int]
    team_id: str
    project_id: str
    def __init__(self, team_id: _Optional[str] = ..., project_id: _Optional[str] = ...) -> None: ...

class GetSelfServiceStatusRequest(_message.Message):
    __slots__ = ()
    def __init__(self) -> None: ...

class GetSelfServiceStatusResponse(_message.Message):
    __slots__ = ("enabled",)
    ENABLED_FIELD_NUMBER: _ClassVar[int]
    enabled: bool
    def __init__(self, enabled: bool = ...) -> None: ...

class GetTeamOnboardingStatusRequest(_message.Message):
    __slots__ = ("team_id",)
    TEAM_ID_FIELD_NUMBER: _ClassVar[int]
    team_id: str
    def __init__(self, team_id: _Optional[str] = ...) -> None: ...

class GetTeamOnboardingStatusResponse(_message.Message):
    __slots__ = ("has_environments", "requires_environment_onboarding", "blockers")
    HAS_ENVIRONMENTS_FIELD_NUMBER: _ClassVar[int]
    REQUIRES_ENVIRONMENT_ONBOARDING_FIELD_NUMBER: _ClassVar[int]
    BLOCKERS_FIELD_NUMBER: _ClassVar[int]
    has_environments: bool
    requires_environment_onboarding: bool
    blockers: _containers.RepeatedScalarFieldContainer[TeamOnboardingBlocker]
    def __init__(
        self,
        has_environments: bool = ...,
        requires_environment_onboarding: bool = ...,
        blockers: _Optional[_Iterable[_Union[TeamOnboardingBlocker, str]]] = ...,
    ) -> None: ...

class GetTokenRequest(_message.Message):
    __slots__ = ("client_id", "client_secret", "grant_type", "scope", "expires_at")
    CLIENT_ID_FIELD_NUMBER: _ClassVar[int]
    CLIENT_SECRET_FIELD_NUMBER: _ClassVar[int]
    GRANT_TYPE_FIELD_NUMBER: _ClassVar[int]
    SCOPE_FIELD_NUMBER: _ClassVar[int]
    EXPIRES_AT_FIELD_NUMBER: _ClassVar[int]
    client_id: str
    client_secret: str
    grant_type: str
    scope: str
    expires_at: _duration_pb2.Duration
    def __init__(
        self,
        client_id: _Optional[str] = ...,
        client_secret: _Optional[str] = ...,
        grant_type: _Optional[str] = ...,
        scope: _Optional[str] = ...,
        expires_at: _Optional[_Union[_duration_pb2.Duration, _Mapping]] = ...,
    ) -> None: ...

class GetTokenResponse(_message.Message):
    __slots__ = (
        "access_token",
        "token_type",
        "expires_in",
        "expires_at",
        "api_server",
        "primary_environment",
        "engines",
        "grpc_engines",
        "environment_id_to_name",
        "environment_id_to_authority",
        "service_prefixes",
        "cluster_id_to_authority",
        "impersonated_team_id",
    )
    class EnginesEntry(_message.Message):
        __slots__ = ("key", "value")
        KEY_FIELD_NUMBER: _ClassVar[int]
        VALUE_FIELD_NUMBER: _ClassVar[int]
        key: str
        value: str
        def __init__(self, key: _Optional[str] = ..., value: _Optional[str] = ...) -> None: ...

    class GrpcEnginesEntry(_message.Message):
        __slots__ = ("key", "value")
        KEY_FIELD_NUMBER: _ClassVar[int]
        VALUE_FIELD_NUMBER: _ClassVar[int]
        key: str
        value: str
        def __init__(self, key: _Optional[str] = ..., value: _Optional[str] = ...) -> None: ...

    class EnvironmentIdToNameEntry(_message.Message):
        __slots__ = ("key", "value")
        KEY_FIELD_NUMBER: _ClassVar[int]
        VALUE_FIELD_NUMBER: _ClassVar[int]
        key: str
        value: str
        def __init__(self, key: _Optional[str] = ..., value: _Optional[str] = ...) -> None: ...

    class EnvironmentIdToAuthorityEntry(_message.Message):
        __slots__ = ("key", "value")
        KEY_FIELD_NUMBER: _ClassVar[int]
        VALUE_FIELD_NUMBER: _ClassVar[int]
        key: str
        value: str
        def __init__(self, key: _Optional[str] = ..., value: _Optional[str] = ...) -> None: ...

    class ServicePrefixesEntry(_message.Message):
        __slots__ = ("key", "value")
        KEY_FIELD_NUMBER: _ClassVar[int]
        VALUE_FIELD_NUMBER: _ClassVar[int]
        key: int
        value: str
        def __init__(self, key: _Optional[int] = ..., value: _Optional[str] = ...) -> None: ...

    class ClusterIdToAuthorityEntry(_message.Message):
        __slots__ = ("key", "value")
        KEY_FIELD_NUMBER: _ClassVar[int]
        VALUE_FIELD_NUMBER: _ClassVar[int]
        key: str
        value: str
        def __init__(self, key: _Optional[str] = ..., value: _Optional[str] = ...) -> None: ...

    ACCESS_TOKEN_FIELD_NUMBER: _ClassVar[int]
    TOKEN_TYPE_FIELD_NUMBER: _ClassVar[int]
    EXPIRES_IN_FIELD_NUMBER: _ClassVar[int]
    EXPIRES_AT_FIELD_NUMBER: _ClassVar[int]
    API_SERVER_FIELD_NUMBER: _ClassVar[int]
    PRIMARY_ENVIRONMENT_FIELD_NUMBER: _ClassVar[int]
    ENGINES_FIELD_NUMBER: _ClassVar[int]
    GRPC_ENGINES_FIELD_NUMBER: _ClassVar[int]
    ENVIRONMENT_ID_TO_NAME_FIELD_NUMBER: _ClassVar[int]
    ENVIRONMENT_ID_TO_AUTHORITY_FIELD_NUMBER: _ClassVar[int]
    SERVICE_PREFIXES_FIELD_NUMBER: _ClassVar[int]
    CLUSTER_ID_TO_AUTHORITY_FIELD_NUMBER: _ClassVar[int]
    IMPERSONATED_TEAM_ID_FIELD_NUMBER: _ClassVar[int]
    access_token: str
    token_type: str
    expires_in: int
    expires_at: _timestamp_pb2.Timestamp
    api_server: str
    primary_environment: str
    engines: _containers.ScalarMap[str, str]
    grpc_engines: _containers.ScalarMap[str, str]
    environment_id_to_name: _containers.ScalarMap[str, str]
    environment_id_to_authority: _containers.ScalarMap[str, str]
    service_prefixes: _containers.ScalarMap[int, str]
    cluster_id_to_authority: _containers.ScalarMap[str, str]
    impersonated_team_id: str
    def __init__(
        self,
        access_token: _Optional[str] = ...,
        token_type: _Optional[str] = ...,
        expires_in: _Optional[int] = ...,
        expires_at: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...,
        api_server: _Optional[str] = ...,
        primary_environment: _Optional[str] = ...,
        engines: _Optional[_Mapping[str, str]] = ...,
        grpc_engines: _Optional[_Mapping[str, str]] = ...,
        environment_id_to_name: _Optional[_Mapping[str, str]] = ...,
        environment_id_to_authority: _Optional[_Mapping[str, str]] = ...,
        service_prefixes: _Optional[_Mapping[int, str]] = ...,
        cluster_id_to_authority: _Optional[_Mapping[str, str]] = ...,
        impersonated_team_id: _Optional[str] = ...,
    ) -> None: ...

class UpdateLinkSessionRequest(_message.Message):
    __slots__ = ("status", "user_id", "session_id")
    STATUS_FIELD_NUMBER: _ClassVar[int]
    USER_ID_FIELD_NUMBER: _ClassVar[int]
    SESSION_ID_FIELD_NUMBER: _ClassVar[int]
    status: str
    user_id: str
    session_id: str
    def __init__(
        self, status: _Optional[str] = ..., user_id: _Optional[str] = ..., session_id: _Optional[str] = ...
    ) -> None: ...

class UpdateLinkSessionResponse(_message.Message):
    __slots__ = ("id",)
    ID_FIELD_NUMBER: _ClassVar[int]
    id: str
    def __init__(self, id: _Optional[str] = ...) -> None: ...

class GetProjectInfoRequest(_message.Message):
    __slots__ = ("project_id",)
    PROJECT_ID_FIELD_NUMBER: _ClassVar[int]
    project_id: str
    def __init__(self, project_id: _Optional[str] = ...) -> None: ...

class ProjectInfo(_message.Message):
    __slots__ = ("id", "name", "team_id")
    ID_FIELD_NUMBER: _ClassVar[int]
    NAME_FIELD_NUMBER: _ClassVar[int]
    TEAM_ID_FIELD_NUMBER: _ClassVar[int]
    id: str
    name: str
    team_id: str
    def __init__(self, id: _Optional[str] = ..., name: _Optional[str] = ..., team_id: _Optional[str] = ...) -> None: ...

class GetProjectInfoResponse(_message.Message):
    __slots__ = ("project",)
    PROJECT_FIELD_NUMBER: _ClassVar[int]
    project: ProjectInfo
    def __init__(self, project: _Optional[_Union[ProjectInfo, _Mapping]] = ...) -> None: ...

class GetInternalWorkingTokenRequest(_message.Message):
    __slots__ = ("requested_permissions", "requested_lifetime")
    REQUESTED_PERMISSIONS_FIELD_NUMBER: _ClassVar[int]
    REQUESTED_LIFETIME_FIELD_NUMBER: _ClassVar[int]
    requested_permissions: _containers.RepeatedScalarFieldContainer[_permissions_pb2.Permission]
    requested_lifetime: _duration_pb2.Duration
    def __init__(
        self,
        requested_permissions: _Optional[_Iterable[_Union[_permissions_pb2.Permission, str]]] = ...,
        requested_lifetime: _Optional[_Union[_duration_pb2.Duration, _Mapping]] = ...,
    ) -> None: ...

class AgentDelegation(_message.Message):
    __slots__ = ("id", "user_id", "delegate", "created_at", "expires_at", "revoked_at", "revoked_by")
    ID_FIELD_NUMBER: _ClassVar[int]
    USER_ID_FIELD_NUMBER: _ClassVar[int]
    DELEGATE_FIELD_NUMBER: _ClassVar[int]
    CREATED_AT_FIELD_NUMBER: _ClassVar[int]
    EXPIRES_AT_FIELD_NUMBER: _ClassVar[int]
    REVOKED_AT_FIELD_NUMBER: _ClassVar[int]
    REVOKED_BY_FIELD_NUMBER: _ClassVar[int]
    id: str
    user_id: str
    delegate: str
    created_at: _timestamp_pb2.Timestamp
    expires_at: _timestamp_pb2.Timestamp
    revoked_at: _timestamp_pb2.Timestamp
    revoked_by: str
    def __init__(
        self,
        id: _Optional[str] = ...,
        user_id: _Optional[str] = ...,
        delegate: _Optional[str] = ...,
        created_at: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...,
        expires_at: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...,
        revoked_at: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...,
        revoked_by: _Optional[str] = ...,
    ) -> None: ...

class ListAgentDelegationsFilters(_message.Message):
    __slots__ = ("user_ids", "include_inactive")
    USER_IDS_FIELD_NUMBER: _ClassVar[int]
    INCLUDE_INACTIVE_FIELD_NUMBER: _ClassVar[int]
    user_ids: _containers.RepeatedScalarFieldContainer[str]
    include_inactive: bool
    def __init__(self, user_ids: _Optional[_Iterable[str]] = ..., include_inactive: bool = ...) -> None: ...

class ListAgentDelegationsRequest(_message.Message):
    __slots__ = ("filters",)
    FILTERS_FIELD_NUMBER: _ClassVar[int]
    filters: ListAgentDelegationsFilters
    def __init__(self, filters: _Optional[_Union[ListAgentDelegationsFilters, _Mapping]] = ...) -> None: ...

class ListAgentDelegationsResponse(_message.Message):
    __slots__ = ("delegations",)
    DELEGATIONS_FIELD_NUMBER: _ClassVar[int]
    delegations: _containers.RepeatedCompositeFieldContainer[AgentDelegation]
    def __init__(self, delegations: _Optional[_Iterable[_Union[AgentDelegation, _Mapping]]] = ...) -> None: ...

class RevokeAgentDelegationsRequest(_message.Message):
    __slots__ = ("id", "user_id", "all")
    ID_FIELD_NUMBER: _ClassVar[int]
    USER_ID_FIELD_NUMBER: _ClassVar[int]
    ALL_FIELD_NUMBER: _ClassVar[int]
    id: str
    user_id: str
    all: bool
    def __init__(self, id: _Optional[str] = ..., user_id: _Optional[str] = ..., all: bool = ...) -> None: ...

class RevokeAgentDelegationsResponse(_message.Message):
    __slots__ = ("revoked_ids",)
    REVOKED_IDS_FIELD_NUMBER: _ClassVar[int]
    revoked_ids: _containers.RepeatedScalarFieldContainer[str]
    def __init__(self, revoked_ids: _Optional[_Iterable[str]] = ...) -> None: ...

class GetInternalWorkingTokenResponse(_message.Message):
    __slots__ = (
        "access_token",
        "expires_at",
        "engines",
        "grpc_engines",
        "environment_id_to_name",
        "environment_id_to_authority",
        "service_prefixes",
        "impersonated_team_id",
    )
    class EnginesEntry(_message.Message):
        __slots__ = ("key", "value")
        KEY_FIELD_NUMBER: _ClassVar[int]
        VALUE_FIELD_NUMBER: _ClassVar[int]
        key: str
        value: str
        def __init__(self, key: _Optional[str] = ..., value: _Optional[str] = ...) -> None: ...

    class GrpcEnginesEntry(_message.Message):
        __slots__ = ("key", "value")
        KEY_FIELD_NUMBER: _ClassVar[int]
        VALUE_FIELD_NUMBER: _ClassVar[int]
        key: str
        value: str
        def __init__(self, key: _Optional[str] = ..., value: _Optional[str] = ...) -> None: ...

    class EnvironmentIdToNameEntry(_message.Message):
        __slots__ = ("key", "value")
        KEY_FIELD_NUMBER: _ClassVar[int]
        VALUE_FIELD_NUMBER: _ClassVar[int]
        key: str
        value: str
        def __init__(self, key: _Optional[str] = ..., value: _Optional[str] = ...) -> None: ...

    class EnvironmentIdToAuthorityEntry(_message.Message):
        __slots__ = ("key", "value")
        KEY_FIELD_NUMBER: _ClassVar[int]
        VALUE_FIELD_NUMBER: _ClassVar[int]
        key: str
        value: str
        def __init__(self, key: _Optional[str] = ..., value: _Optional[str] = ...) -> None: ...

    class ServicePrefixesEntry(_message.Message):
        __slots__ = ("key", "value")
        KEY_FIELD_NUMBER: _ClassVar[int]
        VALUE_FIELD_NUMBER: _ClassVar[int]
        key: int
        value: str
        def __init__(self, key: _Optional[int] = ..., value: _Optional[str] = ...) -> None: ...

    ACCESS_TOKEN_FIELD_NUMBER: _ClassVar[int]
    EXPIRES_AT_FIELD_NUMBER: _ClassVar[int]
    ENGINES_FIELD_NUMBER: _ClassVar[int]
    GRPC_ENGINES_FIELD_NUMBER: _ClassVar[int]
    ENVIRONMENT_ID_TO_NAME_FIELD_NUMBER: _ClassVar[int]
    ENVIRONMENT_ID_TO_AUTHORITY_FIELD_NUMBER: _ClassVar[int]
    SERVICE_PREFIXES_FIELD_NUMBER: _ClassVar[int]
    IMPERSONATED_TEAM_ID_FIELD_NUMBER: _ClassVar[int]
    access_token: str
    expires_at: _timestamp_pb2.Timestamp
    engines: _containers.ScalarMap[str, str]
    grpc_engines: _containers.ScalarMap[str, str]
    environment_id_to_name: _containers.ScalarMap[str, str]
    environment_id_to_authority: _containers.ScalarMap[str, str]
    service_prefixes: _containers.ScalarMap[int, str]
    impersonated_team_id: str
    def __init__(
        self,
        access_token: _Optional[str] = ...,
        expires_at: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...,
        engines: _Optional[_Mapping[str, str]] = ...,
        grpc_engines: _Optional[_Mapping[str, str]] = ...,
        environment_id_to_name: _Optional[_Mapping[str, str]] = ...,
        environment_id_to_authority: _Optional[_Mapping[str, str]] = ...,
        service_prefixes: _Optional[_Mapping[int, str]] = ...,
        impersonated_team_id: _Optional[str] = ...,
    ) -> None: ...

class RenewInternalExchangeTokenRequest(_message.Message):
    __slots__ = ("exchange_token",)
    EXCHANGE_TOKEN_FIELD_NUMBER: _ClassVar[int]
    exchange_token: str
    def __init__(self, exchange_token: _Optional[str] = ...) -> None: ...

class RenewInternalExchangeTokenResponse(_message.Message):
    __slots__ = ("exchange_token", "expires_at")
    EXCHANGE_TOKEN_FIELD_NUMBER: _ClassVar[int]
    EXPIRES_AT_FIELD_NUMBER: _ClassVar[int]
    exchange_token: str
    expires_at: _timestamp_pb2.Timestamp
    def __init__(
        self,
        exchange_token: _Optional[str] = ...,
        expires_at: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...,
    ) -> None: ...

class GetWorkloadIdentityTokenRequest(_message.Message):
    __slots__ = ("audience",)
    AUDIENCE_FIELD_NUMBER: _ClassVar[int]
    audience: str
    def __init__(self, audience: _Optional[str] = ...) -> None: ...

class GetWorkloadIdentityTokenResponse(_message.Message):
    __slots__ = ("token", "expires_at", "issuer", "subject")
    TOKEN_FIELD_NUMBER: _ClassVar[int]
    EXPIRES_AT_FIELD_NUMBER: _ClassVar[int]
    ISSUER_FIELD_NUMBER: _ClassVar[int]
    SUBJECT_FIELD_NUMBER: _ClassVar[int]
    token: str
    expires_at: _timestamp_pb2.Timestamp
    issuer: str
    subject: str
    def __init__(
        self,
        token: _Optional[str] = ...,
        expires_at: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...,
        issuer: _Optional[str] = ...,
        subject: _Optional[str] = ...,
    ) -> None: ...

class SelfHostedLicenseKey(_message.Message):
    __slots__ = ("id", "team_id", "name", "created_at", "expires_at", "revoked_at", "created_by")
    ID_FIELD_NUMBER: _ClassVar[int]
    TEAM_ID_FIELD_NUMBER: _ClassVar[int]
    NAME_FIELD_NUMBER: _ClassVar[int]
    CREATED_AT_FIELD_NUMBER: _ClassVar[int]
    EXPIRES_AT_FIELD_NUMBER: _ClassVar[int]
    REVOKED_AT_FIELD_NUMBER: _ClassVar[int]
    CREATED_BY_FIELD_NUMBER: _ClassVar[int]
    id: str
    team_id: str
    name: str
    created_at: _timestamp_pb2.Timestamp
    expires_at: _timestamp_pb2.Timestamp
    revoked_at: _timestamp_pb2.Timestamp
    created_by: str
    def __init__(
        self,
        id: _Optional[str] = ...,
        team_id: _Optional[str] = ...,
        name: _Optional[str] = ...,
        created_at: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...,
        expires_at: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...,
        revoked_at: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...,
        created_by: _Optional[str] = ...,
    ) -> None: ...

class CreateSelfHostedLicenseKeyRequest(_message.Message):
    __slots__ = ("team_id", "name", "expires_at")
    TEAM_ID_FIELD_NUMBER: _ClassVar[int]
    NAME_FIELD_NUMBER: _ClassVar[int]
    EXPIRES_AT_FIELD_NUMBER: _ClassVar[int]
    team_id: str
    name: str
    expires_at: _timestamp_pb2.Timestamp
    def __init__(
        self,
        team_id: _Optional[str] = ...,
        name: _Optional[str] = ...,
        expires_at: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...,
    ) -> None: ...

class CreateSelfHostedLicenseKeyResponse(_message.Message):
    __slots__ = ("key", "token")
    KEY_FIELD_NUMBER: _ClassVar[int]
    TOKEN_FIELD_NUMBER: _ClassVar[int]
    key: SelfHostedLicenseKey
    token: str
    def __init__(
        self, key: _Optional[_Union[SelfHostedLicenseKey, _Mapping]] = ..., token: _Optional[str] = ...
    ) -> None: ...

class RevokeSelfHostedLicenseKeyRequest(_message.Message):
    __slots__ = ("id",)
    ID_FIELD_NUMBER: _ClassVar[int]
    id: str
    def __init__(self, id: _Optional[str] = ...) -> None: ...

class RevokeSelfHostedLicenseKeyResponse(_message.Message):
    __slots__ = ("key",)
    KEY_FIELD_NUMBER: _ClassVar[int]
    key: SelfHostedLicenseKey
    def __init__(self, key: _Optional[_Union[SelfHostedLicenseKey, _Mapping]] = ...) -> None: ...

class ListSelfHostedLicenseKeysRequest(_message.Message):
    __slots__ = ("team_id",)
    TEAM_ID_FIELD_NUMBER: _ClassVar[int]
    team_id: str
    def __init__(self, team_id: _Optional[str] = ...) -> None: ...

class ListSelfHostedLicenseKeysResponse(_message.Message):
    __slots__ = ("keys",)
    KEYS_FIELD_NUMBER: _ClassVar[int]
    keys: _containers.RepeatedCompositeFieldContainer[SelfHostedLicenseKey]
    def __init__(self, keys: _Optional[_Iterable[_Union[SelfHostedLicenseKey, _Mapping]]] = ...) -> None: ...

class UpdateUserProfileRequest(_message.Message):
    __slots__ = ("name", "image")
    NAME_FIELD_NUMBER: _ClassVar[int]
    IMAGE_FIELD_NUMBER: _ClassVar[int]
    name: str
    image: str
    def __init__(self, name: _Optional[str] = ..., image: _Optional[str] = ...) -> None: ...

class UpdateUserProfileResponse(_message.Message):
    __slots__ = ("user",)
    USER_FIELD_NUMBER: _ClassVar[int]
    user: AdapterUser
    def __init__(self, user: _Optional[_Union[AdapterUser, _Mapping]] = ...) -> None: ...

class ApiClientInfo(_message.Message):
    __slots__ = (
        "client_id",
        "name",
        "user_id",
        "user_email",
        "created_at",
        "valid_until",
        "last_exchanged_at",
        "revoked_at",
    )
    CLIENT_ID_FIELD_NUMBER: _ClassVar[int]
    NAME_FIELD_NUMBER: _ClassVar[int]
    USER_ID_FIELD_NUMBER: _ClassVar[int]
    USER_EMAIL_FIELD_NUMBER: _ClassVar[int]
    CREATED_AT_FIELD_NUMBER: _ClassVar[int]
    VALID_UNTIL_FIELD_NUMBER: _ClassVar[int]
    LAST_EXCHANGED_AT_FIELD_NUMBER: _ClassVar[int]
    REVOKED_AT_FIELD_NUMBER: _ClassVar[int]
    client_id: str
    name: str
    user_id: str
    user_email: str
    created_at: _timestamp_pb2.Timestamp
    valid_until: _timestamp_pb2.Timestamp
    last_exchanged_at: _timestamp_pb2.Timestamp
    revoked_at: _timestamp_pb2.Timestamp
    def __init__(
        self,
        client_id: _Optional[str] = ...,
        name: _Optional[str] = ...,
        user_id: _Optional[str] = ...,
        user_email: _Optional[str] = ...,
        created_at: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...,
        valid_until: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...,
        last_exchanged_at: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...,
        revoked_at: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...,
    ) -> None: ...

class ListApiClientsFilters(_message.Message):
    __slots__ = ("user_id", "team_wide", "include_inactive")
    USER_ID_FIELD_NUMBER: _ClassVar[int]
    TEAM_WIDE_FIELD_NUMBER: _ClassVar[int]
    INCLUDE_INACTIVE_FIELD_NUMBER: _ClassVar[int]
    user_id: str
    team_wide: bool
    include_inactive: bool
    def __init__(self, user_id: _Optional[str] = ..., team_wide: bool = ..., include_inactive: bool = ...) -> None: ...

class ListApiClientsRequest(_message.Message):
    __slots__ = ("filters", "limit", "cursor")
    FILTERS_FIELD_NUMBER: _ClassVar[int]
    LIMIT_FIELD_NUMBER: _ClassVar[int]
    CURSOR_FIELD_NUMBER: _ClassVar[int]
    filters: ListApiClientsFilters
    limit: int
    cursor: str
    def __init__(
        self,
        filters: _Optional[_Union[ListApiClientsFilters, _Mapping]] = ...,
        limit: _Optional[int] = ...,
        cursor: _Optional[str] = ...,
    ) -> None: ...

class ListApiClientsResponse(_message.Message):
    __slots__ = ("clients", "next_cursor")
    CLIENTS_FIELD_NUMBER: _ClassVar[int]
    NEXT_CURSOR_FIELD_NUMBER: _ClassVar[int]
    clients: _containers.RepeatedCompositeFieldContainer[ApiClientInfo]
    next_cursor: str
    def __init__(
        self, clients: _Optional[_Iterable[_Union[ApiClientInfo, _Mapping]]] = ..., next_cursor: _Optional[str] = ...
    ) -> None: ...

class RevokeApiClientRequest(_message.Message):
    __slots__ = ("client_id",)
    CLIENT_ID_FIELD_NUMBER: _ClassVar[int]
    client_id: str
    def __init__(self, client_id: _Optional[str] = ...) -> None: ...

class RevokeApiClientResponse(_message.Message):
    __slots__ = ("client",)
    CLIENT_FIELD_NUMBER: _ClassVar[int]
    client: ApiClientInfo
    def __init__(self, client: _Optional[_Union[ApiClientInfo, _Mapping]] = ...) -> None: ...

class McpOAuthGrantInfo(_message.Message):
    __slots__ = (
        "grant_id",
        "client_name",
        "user_id",
        "user_email",
        "resource",
        "environment_id",
        "scopes",
        "consented_at",
        "expires_at",
        "last_refreshed_at",
    )
    GRANT_ID_FIELD_NUMBER: _ClassVar[int]
    CLIENT_NAME_FIELD_NUMBER: _ClassVar[int]
    USER_ID_FIELD_NUMBER: _ClassVar[int]
    USER_EMAIL_FIELD_NUMBER: _ClassVar[int]
    RESOURCE_FIELD_NUMBER: _ClassVar[int]
    ENVIRONMENT_ID_FIELD_NUMBER: _ClassVar[int]
    SCOPES_FIELD_NUMBER: _ClassVar[int]
    CONSENTED_AT_FIELD_NUMBER: _ClassVar[int]
    EXPIRES_AT_FIELD_NUMBER: _ClassVar[int]
    LAST_REFRESHED_AT_FIELD_NUMBER: _ClassVar[int]
    grant_id: str
    client_name: str
    user_id: str
    user_email: str
    resource: str
    environment_id: str
    scopes: _containers.RepeatedScalarFieldContainer[str]
    consented_at: _timestamp_pb2.Timestamp
    expires_at: _timestamp_pb2.Timestamp
    last_refreshed_at: _timestamp_pb2.Timestamp
    def __init__(
        self,
        grant_id: _Optional[str] = ...,
        client_name: _Optional[str] = ...,
        user_id: _Optional[str] = ...,
        user_email: _Optional[str] = ...,
        resource: _Optional[str] = ...,
        environment_id: _Optional[str] = ...,
        scopes: _Optional[_Iterable[str]] = ...,
        consented_at: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...,
        expires_at: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...,
        last_refreshed_at: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...,
    ) -> None: ...

class ListMcpOAuthGrantsFilters(_message.Message):
    __slots__ = ("user_id", "team_wide", "environment_id")
    USER_ID_FIELD_NUMBER: _ClassVar[int]
    TEAM_WIDE_FIELD_NUMBER: _ClassVar[int]
    ENVIRONMENT_ID_FIELD_NUMBER: _ClassVar[int]
    user_id: str
    team_wide: bool
    environment_id: str
    def __init__(
        self, user_id: _Optional[str] = ..., team_wide: bool = ..., environment_id: _Optional[str] = ...
    ) -> None: ...

class ListMcpOAuthGrantsRequest(_message.Message):
    __slots__ = ("filters", "limit", "cursor")
    FILTERS_FIELD_NUMBER: _ClassVar[int]
    LIMIT_FIELD_NUMBER: _ClassVar[int]
    CURSOR_FIELD_NUMBER: _ClassVar[int]
    filters: ListMcpOAuthGrantsFilters
    limit: int
    cursor: str
    def __init__(
        self,
        filters: _Optional[_Union[ListMcpOAuthGrantsFilters, _Mapping]] = ...,
        limit: _Optional[int] = ...,
        cursor: _Optional[str] = ...,
    ) -> None: ...

class ListMcpOAuthGrantsResponse(_message.Message):
    __slots__ = ("grants", "next_cursor")
    GRANTS_FIELD_NUMBER: _ClassVar[int]
    NEXT_CURSOR_FIELD_NUMBER: _ClassVar[int]
    grants: _containers.RepeatedCompositeFieldContainer[McpOAuthGrantInfo]
    next_cursor: str
    def __init__(
        self, grants: _Optional[_Iterable[_Union[McpOAuthGrantInfo, _Mapping]]] = ..., next_cursor: _Optional[str] = ...
    ) -> None: ...

class RevokeMcpOAuthGrantRequest(_message.Message):
    __slots__ = ("grant_id",)
    GRANT_ID_FIELD_NUMBER: _ClassVar[int]
    grant_id: str
    def __init__(self, grant_id: _Optional[str] = ...) -> None: ...

class RevokeMcpOAuthGrantResponse(_message.Message):
    __slots__ = ()
    def __init__(self) -> None: ...
