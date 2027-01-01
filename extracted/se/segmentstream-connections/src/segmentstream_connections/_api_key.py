"""Static API-key declarations; the backend attaches the configured values."""

import hashlib
import re
from collections.abc import Mapping
from typing import ClassVar, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from segmentstream_connections._mcp import HttpApis
from segmentstream_connections._oauth2 import Secret, SecretReference
from segmentstream_connections._verification import (
    VerificationValue,
    check_verification_fields,
    validate_verification,
)
from segmentstream_connections.signing import Signing

_CONNECTION_KEY = re.compile(r"^[a-z][a-z0-9_]{0,63}$")
_PROVIDER_KEY = re.compile(r"^[a-z][a-z0-9-]{0,63}$")
# Owned secret names embed the field key and must stay within 80 characters.
_FIELD_KEY = re.compile(r"^[a-z][a-z0-9_]{0,31}$")
_HEADER_NAME = re.compile(r"^[!#$%&'*+.^_`|~0-9A-Za-z-]{1,128}$")
_PARAMETER_NAME = re.compile(r"^[A-Za-z][A-Za-z0-9._~-]{0,127}$")
# The literal start of a path segment, such as Telegram's ``bot``; the value follows it.
_PATH_PREFIX = re.compile(r"^[A-Za-z][A-Za-z0-9._~-]{0,31}$")
# One HTTP authentication scheme token, as the backend accepts it (`isHttpAuthScheme`).
_AUTH_SCHEME = re.compile(r"^[A-Za-z][A-Za-z0-9!#$%&'*+.^_`|~-]{0,31}$")
_MAXIMUM_CREDENTIALS = 8
# Transport and proxy headers SegmentStream controls; `Authorization` stays declarable.
_RESERVED_HEADERS = {
    "accept-encoding",
    "connection",
    "content-length",
    "cookie",
    "forwarded",
    "host",
    "keep-alive",
    "proxy-authenticate",
    "proxy-authorization",
    "set-cookie",
    "te",
    "trailer",
    "transfer-encoding",
    "upgrade",
}
_RESERVED_HEADER_PREFIXES = ("proxy-", "x-forwarded-", "x-segmentstream-")


def token_header_name(value: str) -> str:
    """A header a token-issuing declaration sends its bare token on, instead of `Authorization`."""
    lower = value.lower()
    if lower == "authorization":
        raise ValueError("omit token_header to send the token on Authorization")
    if (
        _HEADER_NAME.fullmatch(value) is None
        or lower in _RESERVED_HEADERS
        or lower.startswith(_RESERVED_HEADER_PREFIXES)
        or "method" in lower
    ):
        raise ValueError(f"header {value!r} cannot carry the access token")
    return value


class ApiKeyCredential(BaseModel):
    """One configured value the backend sends as a header, query parameter or path segment."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    field: str
    location: Literal["header", "query", "path", "signing"]
    name: str
    scheme: str | None = None
    secret: SecretReference
    sensitive: bool = True


class Value(Secret):
    """A configured input that is not secret, such as an account id.

    Members set it after deployment, like a `Secret(...)`. The backend sends it as configured
    and responses may contain it, while every secret a response contains is replaced with
    ``***``. Use it for a header or query parameter, never for `Authorization`.
    """


class Bearer(BaseModel):
    """A header value the backend sends as ``Bearer <value>``.

    Wrap the `Secret(...)` or `secret_ref(...)` of an `Authorization` header so users
    configure only the token, for example ``{"Authorization": Bearer(Secret())}``.
    """

    model_config = ConfigDict(extra="forbid", frozen=True)

    scheme: ClassVar[str] = "Bearer"
    secret: SecretReference

    def __init__(self, secret: SecretReference, /) -> None:
        super().__init__(secret=secret)


class Scheme(BaseModel):
    """A header value the backend sends as ``<scheme> <value>``.

    Wrap the `Secret(...)` or `secret_ref(...)` of a header whose provider expects an
    authentication scheme other than Bearer, for example
    ``{"Authorization": Scheme("Token", Secret())}`` sends ``Authorization: Token <value>``.
    Users configure only the value; a value pasted with the scheme keeps a single scheme.
    """

    model_config = ConfigDict(extra="forbid", frozen=True)

    scheme: str
    secret: SecretReference

    def __init__(self, scheme: str, secret: SecretReference, /) -> None:
        super().__init__(scheme=scheme, secret=secret)

    @field_validator("scheme")
    @classmethod
    def validate_scheme(cls, value: str) -> str:
        if _AUTH_SCHEME.fullmatch(value) is None:
            raise ValueError(
                "scheme must be one HTTP authentication scheme of at most 32 characters, "
                "such as Token, without spaces or a value"
            )
        return value


class ApiKeyConnection(HttpApis):
    """HTTP access authenticated by static values, such as API keys or tokens.

    Each entry in `headers` or `query` maps the name the provider expects to a
    `Secret(...)` configured after deployment, or to `secret_ref(...)` for a shared
    workspace secret. A value that is not secret, such as an account id, is a `Value(...)`:
    it is configured the same way, and responses may contain it. The value is sent
    unchanged; wrap a header's secret in `Bearer(...)` to send ``Bearer <value>``, or in
    `Scheme("Token", ...)` for another scheme. For
    providers that read the value from the URL path, `path` maps one segment prefix to its
    secret: ``path={"bot": Secret()}`` sends ``<api>/bot<value>/<request path>``. The field
    key is the name in lowercase with hyphens and dots replaced by underscores, for example
    `Client-Id` -> `client_id`.

    Set `public=True` for an API with no authentication. Public connections must
    have no header, query or path credentials and are ready immediately after deployment.

    A value of `apis` may be an `McpApi` instead of a URL: a remote MCP server reached with the
    same credentials, limited to the tools it declares.

    For a provider that signs each request, such as Binance Pay, `signing` declares the headers
    and query parameters the backend computes for every request; see
    `segmentstream_connections.signing`.

    `verification` declares values the provider gives for checking what it sends, such as a
    webhook signing secret (``whsec_…``) or a registration verify token, named in lowercase with
    underscores: ``verification={"webhook_signing_secret": Secret(label="Webhook signing
    secret")}``, or ``uses("api_secret")`` for a secret the connection already holds. Members set
    them on the connection like its other values, and a webhook that names the connection checks
    its deliveries against one with ``input``. Only the platform's checks read them: requests
    never carry them and workspace code never receives them. A connection whose verification
    values are unset still makes requests. A provider that only sends, such as one whose
    webhooks have no API behind them, declares verification values alone: no headers, no
    ``apis``. Such a connection cannot be called, and it is configured once its values are set.
    """

    model_config = ConfigDict(extra="forbid", frozen=True)

    type: ClassVar[Literal["api_key"]] = "api_key"
    key: str
    name: str
    provider: str
    public: bool = Field(default=False, strict=True)
    read_only: bool = Field(default=False, strict=True)
    headers: Mapping[str, SecretReference | Bearer | Scheme] = Field(default_factory=dict)
    query: Mapping[str, SecretReference] = Field(default_factory=dict)
    path: Mapping[str, SecretReference] = Field(default_factory=dict)
    apis: dict[str, str]
    default_api: str | None = None
    signing: Signing | None = None
    verification: Mapping[str, VerificationValue] = Field(default_factory=dict)

    @field_validator("key")
    @classmethod
    def validate_key(cls, value: str) -> str:
        key = value.strip()
        if _CONNECTION_KEY.fullmatch(key) is None:
            raise ValueError(
                "connection key must be a lowercase identifier containing only "
                "letters, numbers, and underscores"
            )
        return key

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        name = " ".join(value.split())
        if not 2 <= len(name) <= 80:
            raise ValueError("connection name must contain 2 to 80 characters")
        return name

    @field_validator("provider")
    @classmethod
    def validate_provider(cls, value: str) -> str:
        provider = value.strip()
        if _PROVIDER_KEY.fullmatch(provider) is None:
            raise ValueError(
                "provider must be a lowercase identifier containing only "
                "letters, numbers, and hyphens"
            )
        return provider

    @field_validator("headers")
    @classmethod
    def validate_headers(
        cls, value: Mapping[str, SecretReference | Bearer | Scheme]
    ) -> dict[str, SecretReference | Bearer | Scheme]:
        for name in value:
            lower = name.lower()
            if (
                _HEADER_NAME.fullmatch(name) is None
                or lower in _RESERVED_HEADERS
                or lower.startswith(_RESERVED_HEADER_PREFIXES)
            ):
                raise ValueError(f"header {name!r} cannot carry an API credential")
            entry = value[name]
            if (lower == "authorization" and isinstance(entry, Value)) or (
                isinstance(entry, Bearer | Scheme) and isinstance(entry.secret, Value)
            ):
                raise ValueError("an Authorization header must be a Secret(...), not a Value(...)")
        lowered = [name.lower() for name in value]
        if len(set(lowered)) != len(lowered):
            raise ValueError("credential header names must be unique regardless of case")
        return dict(value)

    @field_validator("query")
    @classmethod
    def validate_query(cls, value: Mapping[str, SecretReference]) -> dict[str, SecretReference]:
        for name in value:
            if _PARAMETER_NAME.fullmatch(name) is None:
                raise ValueError(f"query parameter {name!r} is invalid")
        return dict(value)

    @field_validator("path")
    @classmethod
    def validate_path(cls, value: Mapping[str, SecretReference]) -> dict[str, SecretReference]:
        if len(value) > 1:
            raise ValueError("an API-key connection may send at most one path value")
        for name, reference in value.items():
            if _PATH_PREFIX.fullmatch(name) is None:
                raise ValueError(f"path prefix {name!r} is invalid")
            if isinstance(reference, Value):
                raise ValueError("a path value must be a Secret(...), not a Value(...)")
        return dict(value)

    @field_validator("verification")
    @classmethod
    def validate_verification(
        cls, value: Mapping[str, VerificationValue]
    ) -> dict[str, VerificationValue]:
        return validate_verification(value)

    @field_validator("apis")
    @classmethod
    def validate_apis(cls, value: dict[str, str]) -> dict[str, str]:
        from segmentstream_connections._http_configuration import validate_http_apis

        return validate_http_apis(value) if value else {}

    @model_validator(mode="after")
    def validate_connection(self) -> Self:
        if self.default_api is not None and self.default_api not in self.apis:
            raise ValueError("default_api must name a declared HTTP API")
        credentials = self.credentials
        self._validate_access(credentials)
        if len(credentials) > _MAXIMUM_CREDENTIALS:
            raise ValueError(
                f"API-key connections may declare at most {_MAXIMUM_CREDENTIALS} values"
            )
        fields = [credential.field for credential in credentials]
        duplicates = sorted({field for field in fields if fields.count(field) > 1})
        if duplicates:
            raise ValueError(
                "credential names must map to distinct field keys: " + ", ".join(duplicates)
            )
        references = [(item.secret.type, item.secret.name) for item in credentials]
        if len(set(references)) != len(references):
            raise ValueError("credential values must use different secret references")
        if self.signing is not None:
            self._validate_signing(self.signing, set(fields))
        check_verification_fields(
            self.verification,
            set(fields),
            {item.field for item in credentials if item.sensitive},
        )
        return self

    def _validate_access(self, credentials: tuple[ApiKeyCredential, ...]) -> None:
        if self.public and (credentials or self.verification):
            raise ValueError("public connections cannot declare credentials")
        if self.public or credentials:
            if not self.apis:
                raise ValueError("API-key connections must declare at least one HTTP API")
            return
        # A provider that only sends declares verification values alone, and nothing to call.
        if not self.verification:
            raise ValueError(
                "API-key connections must declare at least one header, query or path value"
            )
        if self.apis:
            raise ValueError(
                "a connection with verification values alone has no apis: it cannot be called"
            )

    def _validate_signing(self, signing: Signing, fields: set[str]) -> None:
        if self.public:
            raise ValueError("public connections cannot sign requests")
        for name in signing.headers:
            lower = name.lower()
            if (
                _HEADER_NAME.fullmatch(name) is None
                or lower in _RESERVED_HEADERS
                or lower.startswith(_RESERVED_HEADER_PREFIXES)
            ):
                raise ValueError(f"header {name!r} cannot carry a signing value")
            if lower in {header.lower() for header in self.headers}:
                raise ValueError(f"header {name!r} already carries a configured value")
        for name in signing.query:
            if _PARAMETER_NAME.fullmatch(name) is None:
                raise ValueError(f"query parameter {name!r} is invalid")
            if name in self.query:
                raise ValueError(f"query parameter {name!r} already carries a configured value")
        unknown = sorted(signing.fields - fields)
        if unknown:
            raise ValueError(
                "signing reads values the connection does not declare: " + ", ".join(unknown)
            )

    @property
    def credentials(self) -> tuple[ApiKeyCredential, ...]:
        """Declared values in manifest order, with owned secrets bound to their fields."""

        identity = hashlib.sha256(self.key.encode()).hexdigest()[:32]
        entries: list[
            tuple[Literal["header", "query", "path", "signing"], str, SecretReference, str | None]
        ] = [
            *(
                ("header", name, value.secret, value.scheme)
                if isinstance(value, Bearer | Scheme)
                else ("header", name, value, None)
                for name, value in self.headers.items()
            ),
            *(("query", name, reference, None) for name, reference in self.query.items()),
            *(("path", name, reference, None) for name, reference in self.path.items()),
            *(
                ("signing", name, reference, None)
                for name, reference in (self.signing.secrets if self.signing else {}).items()
            ),
        ]
        result: list[ApiKeyCredential] = []
        for location, name, reference, scheme in entries:
            field = _field_key(name)
            secret = (
                SecretReference(
                    type="owned_secret",
                    name=f"connection-{identity}-{field.replace('_', '-')}",
                    label=reference.label or name,
                    description=reference.description,
                )
                if isinstance(reference, Secret)
                else reference
            )
            result.append(
                ApiKeyCredential(
                    field=field,
                    location=location,
                    name=name,
                    scheme=scheme,
                    secret=secret,
                    sensitive=not isinstance(reference, Value),
                )
            )
        return tuple(result)


def _field_key(name: str) -> str:
    field = re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")
    if _FIELD_KEY.fullmatch(field) is None:
        raise ValueError(f"credential name {name!r} does not form a valid field key")
    return field
