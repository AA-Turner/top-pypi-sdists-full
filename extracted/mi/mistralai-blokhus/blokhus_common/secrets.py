import ipaddress
import posixpath
import re
from collections.abc import Mapping, Sequence
from typing import Annotated, Literal, Self

from pydantic import AfterValidator, ConfigDict, Field, model_validator

from blokhus_common.wire import WireModel, strict

SECRET_TRUST_ENVIRONMENT = (
    "SSL_CERT_FILE",
    "REQUESTS_CA_BUNDLE",
    "NODE_EXTRA_CA_CERTS",
)
_GIT_SIGNING_ENVIRONMENT = re.compile(
    r"GIT_CONFIG_(?:COUNT|KEY_[0-9]+|VALUE_[0-9]+)|GIT_COMMITTER_(?:NAME|EMAIL)"
)
_RESERVED_HEADERS = frozenset({
    "host",
    "connection",
    "content-length",
    "transfer-encoding",
    "upgrade",
    "proxy-authorization",
    "proxy-authenticate",
    "trailer",
    "te",
    "cookie",
    "set-cookie",
    "proxy-connection",
    "forwarded",
    "expect",
})
_DOCKER_HUB = "docker.io"
_DOCKER_HUB_ALIASES = frozenset({
    _DOCKER_HUB,
    "index.docker.io",
    "registry-1.docker.io",
})


# WARNING: The API returns its message verbatim: never put a secret value in it.
class SecretBindingError(ValueError):
    pass


def image_registry_host(image: str) -> str:
    first, separator, _ = image.removeprefix("docker://").partition("/")
    if not separator or (
        "." not in first and ":" not in first and first != "localhost"
    ):
        return _DOCKER_HUB
    host = first.lower()
    return _DOCKER_HUB if host in _DOCKER_HUB_ALIASES else host


def _exact_host(value: str) -> str:
    hostname = value.lower().removesuffix(".")
    if (
        len(hostname) > 253
        or "." not in hostname
        or any(
            re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", label) is None
            for label in hostname.split(".")
        )
    ):
        raise ValueError("secret hosts must be exact DNS names without ports or paths")
    try:
        ipaddress.ip_address(hostname)
    except ValueError:
        return hostname
    raise ValueError("secret hosts must not be IP literals")


_UNBINDABLE_REGISTRY = (
    "registry hosts with ports, IP addresses, or localhost are not supported for "
    "image-scoped bindings"
)


def bindable_registry_host(image: str) -> str:
    host = image_registry_host(image)
    try:
        return _exact_host(host)
    except ValueError:
        raise SecretBindingError(
            f"{_UNBINDABLE_REGISTRY}: {host} serves {image}"
        ) from None


def missing_image_credentials(
    image: str, bindings: Sequence["SecretBinding"], *, accepted: bool
) -> str:
    problem = f"{image} was not found or needs registry credentials"
    if not accepted:
        return f"{problem}, which this deployment does not accept for VM images"
    try:
        registry = bindable_registry_host(image)
    except SecretBindingError:
        return f"{problem}, but {_UNBINDABLE_REGISTRY}"
    if any(
        binding.type == "docker_registry" and binding.host == registry
        for binding in bindings
    ):
        return (
            f"{problem}: set scope='both' on the registry secret for {registry} "
            "to also pull the image"
        )
    return (
        f"{problem}: pass DockerRegistrySecret(host={registry!r}, username=..., "
        "reference='secret:workspace:NAME', scope='image') in secrets"
    )


def _reference(value: str) -> str:
    if value.startswith("blokhus:") and strict():
        raise ValueError("blokhus: references are internal to stored requests")
    version = value.partition("@v")[2]
    if version and int(version) > 4_294_967_295:
        raise ValueError("secret version must be at most 4294967295")
    return value.lower()


def _environment(value: str) -> str:
    if value in SECRET_TRUST_ENVIRONMENT:
        raise ValueError("secret environment conflicts with gateway CA trust")
    return value


def secret_env_name(value: str) -> str:
    if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]{0,127}", value) is None:
        raise ValueError("env names with secret values must be variable names")
    return _environment(value)


def _header(value: str) -> str:
    value = value.lower()
    if value in _RESERVED_HEADERS or value.startswith("x-forwarded-"):
        raise ValueError("secret header must be an upstream authentication header")
    return value


def _path_prefix(value: str) -> str:
    if re.fullmatch(r"/[A-Za-z0-9._~!$&'()*+,;=:@/-]*", value) is None or {
        ".",
        "..",
    } & set(value.split("/")):
        raise ValueError(
            "secret paths must be absolute URL path prefixes without percent "
            "encoding or dot segments"
        )
    return value


def _printable(value: str) -> str:
    if any(ord(character) < 32 or ord(character) > 126 for character in value):
        raise ValueError("secret header prefix must contain printable ASCII only")
    return value


def _config_path(path: str) -> str:
    if not path.startswith("/") or posixpath.normpath(path) != path or path == "/":
        raise ValueError(f"config path {path!r} must be absolute and normalized")
    return path


_ExactHost = Annotated[str, AfterValidator(_exact_host)]
_SecretValue = Annotated[str, Field(min_length=1, max_length=8192, pattern=r"^[ -~]+$")]
_UniqueSorted = AfterValidator(lambda hosts: tuple(sorted(set(hosts))))


_SECRET_REFERENCE = (
    r"secret:workspace:[a-zA-Z0-9_-]{1,128}(?:@v[1-9][0-9]*)?"
    r"|cluster:[a-z0-9_-]{1,128}|blokhus:[0-9a-f]{32}"
)
CONNECTOR_PREFIX = "connector:"
type SecretReference = Annotated[
    str,
    Field(max_length=256, pattern=f"^(?:{_SECRET_REFERENCE})$"),
    AfterValidator(_reference),
]
type BindingReference = Annotated[
    str,
    Field(
        max_length=256,
        pattern=f"^(?:{_SECRET_REFERENCE}|{CONNECTOR_PREFIX}[a-z0-9_-]{{1,128}})$",
    ),
    AfterValidator(_reference),
]


class EnvSecret(WireModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    secret: SecretReference


def split_environment(
    environment: Mapping[str, str | EnvSecret],
) -> tuple[dict[str, str], dict[str, str]]:
    literal: dict[str, str] = {}
    references: dict[str, str] = {}
    for name, value in environment.items():
        match value:
            case EnvSecret(secret=reference):
                references[name] = reference
            case str():
                literal[name] = value
    return literal, references


class SecretBase(WireModel):
    model_config = ConfigDict(extra="forbid", frozen=True, hide_input_in_errors=True)


_Environment = Annotated[
    str,
    Field(max_length=128, pattern=r"^[A-Za-z_][A-Za-z0-9_]*$"),
    AfterValidator(_environment),
]
_Hosts = Annotated[
    tuple[_ExactHost, ...], Field(min_length=1, max_length=100), _UniqueSorted
]
_Paths = Annotated[
    tuple[Annotated[str, Field(max_length=1024), AfterValidator(_path_prefix)], ...],
    Field(max_length=32),
    _UniqueSorted,
]
_PATHS = Field(default=(), exclude_if=lambda paths: not paths)


def _uid(value: str) -> str:
    if int(value) > 0xFFFF_FFFF:
        raise ValueError(f"UID {value} is out of range")
    return str(int(value))


_Users = Annotated[
    tuple[Annotated[str, Field(pattern=r"^[0-9]{1,10}$"), AfterValidator(_uid)], ...],
    Field(max_length=16),
    _UniqueSorted,
]


class _EnvironmentSecret(SecretBase):
    """The API keeps a `value` for its own sandbox and never returns it: status shows
    a `blokhus:` reference instead."""

    reference: BindingReference | None = None
    value: _SecretValue | None = Field(
        default=None, repr=False, exclude_if=lambda value: value is None
    )
    env: _Environment
    hosts: _Hosts
    paths: _Paths = _PATHS
    """URL path prefixes, matched on segment boundaries, where the gateway injects the
    credential; empty for every path on `hosts`."""
    users: _Users = Field(default=(), exclude_if=lambda users: not users)

    @model_validator(mode="after")
    def validate_source(self) -> Self:
        if (self.reference is None) == (self.value is None):
            raise SecretBindingError(
                "secret bindings need exactly one of reference and value"
            )
        return self


class HeaderSecret(_EnvironmentSecret):
    type: Literal["header"] = "header"
    header: Annotated[
        str,
        Field(max_length=128, pattern=r"^[!#$%&'*+.^_`|~0-9A-Za-z-]+$"),
        AfterValidator(_header),
    ]
    prefix: Annotated[str, Field(max_length=128), AfterValidator(_printable)] = ""


class BasicSecret(_EnvironmentSecret):
    type: Literal["basic"] = "basic"
    username: str | None = Field(
        default=None,
        min_length=1,
        max_length=256,
        pattern=r"^[!-9;-~]+$",
        exclude_if=lambda username: username is None,
    )
    """The username git's credential helper sends with the placeholder in sandboxes with
    a git signing secret; x-access-token when unset."""

    @model_validator(mode="after")
    def validate_users(self) -> Self:
        if self.users:
            raise SecretBindingError("users limits header secrets only")
        return self


_PROJECT_ID = r"[a-z][a-z0-9-]{4,28}[a-z0-9](?:\.[a-z0-9-]{1,63}){0,4}"


class GcpTarget(SecretBase):
    """A Google Cloud service account that a workload identity pool provider lets
    the sandbox's owner impersonate."""

    cloud: Literal["gcp"] = "gcp"
    service_account: str = Field(
        max_length=128,
        pattern=r"^(?:[a-z][a-z0-9-]{4,28}[a-z0-9]@"
        + _PROJECT_ID
        + r"\.iam|[0-9]{1,20}-compute@developer|"
        + _PROJECT_ID
        + r"@appspot)\.gserviceaccount\.com$",
    )
    """The service account's email, such as
    `reader@my-project.iam.gserviceaccount.com`, a default service account
    (`NUMBER-compute@developer.gserviceaccount.com`,
    `PROJECT_ID@appspot.gserviceaccount.com`), or one of a domain-scoped project
    (`reader@my-project.example.com.iam.gserviceaccount.com`)."""
    provider: str = Field(
        max_length=256,
        pattern=r"^//iam\.googleapis\.com/projects/[0-9]{1,20}/locations/global/"
        r"workloadIdentityPools/[a-z0-9-]{4,32}/providers/[a-z0-9-]{4,32}$",
    )
    """The full resource name of the workload identity pool provider that trusts
    Blokhus:
    `//iam.googleapis.com/projects/NUMBER/locations/global/workloadIdentityPools/POOL/providers/PROVIDER`."""


GOOGLE_REGISTRY_USERNAME = "oauth2accesstoken"


class DockerRegistrySecret(SecretBase):
    """Without `username`, an image-scoped secret holds `USERNAME:PASSWORD`. With
    `identity`, Docker authenticates as that Google Cloud service account through
    workload identity federation, and only Docker gets the credential."""

    reference: SecretReference | None = None
    type: Literal["docker_registry"] = "docker_registry"
    host: _ExactHost
    username: str | None = Field(
        default=None, min_length=1, max_length=256, pattern=r"^[!-9;-~]+$"
    )
    auth_hosts: Annotated[
        tuple[_ExactHost, ...], Field(max_length=100), _UniqueSorted
    ] = ()
    """Additional allowed Bearer token-service hosts; the registry host is implicitly
    allowed."""
    scope: Literal["docker", "image", "both"] = "docker"
    """docker: Docker inside the VM. image: only Blokhus's pull of the VM image from
    `host`; the guest gets nothing. both: the two."""
    config_paths: Annotated[
        tuple[
            Annotated[str, Field(max_length=1024), AfterValidator(_config_path)], ...
        ],
        Field(max_length=16),
        _UniqueSorted,
    ] = Field(default=(), exclude_if=lambda paths: not paths)
    """Files where the placeholder Docker config is also written, e.g.
    /run/secrets/registry/config.json."""
    identity: GcpTarget | None = Field(
        default=None, exclude_if=lambda identity: identity is None
    )
    """The service account Docker pushes and pulls as, instead of a stored secret."""

    @model_validator(mode="after")
    def validate_username(self) -> Self:
        if self.identity is not None:
            return self._validate_identity()
        if self.reference is None:
            raise SecretBindingError("registry secrets need a reference or an identity")
        if self.username is None and self.scope != "image":
            raise SecretBindingError(
                f"registry secrets with scope={self.scope!r} need a username"
            )
        if self.config_paths and self.scope == "image":
            raise SecretBindingError("config_paths need scope='docker' or 'both'")
        return self

    def _validate_identity(self) -> Self:
        if self.reference is not None and not self.reference.startswith("blokhus:"):
            raise SecretBindingError(
                "registry secrets take a reference or an identity, not both"
            )
        if self.scope != "docker" or self.auth_hosts:
            raise SecretBindingError(
                "registry identities need scope='docker' and no auth_hosts"
            )
        if self.username not in (None, GOOGLE_REGISTRY_USERNAME):
            raise SecretBindingError(
                f"registry identities use the username {GOOGLE_REGISTRY_USERNAME}"
            )
        return self

    @classmethod
    def gcp(
        cls,
        host: str,
        *,
        service_account: str,
        provider: str,
        config_paths: Sequence[str] = (),
    ) -> Self:
        return cls(
            host=host,
            identity=GcpTarget(service_account=service_account, provider=provider),
            config_paths=tuple(config_paths),
        )

    @classmethod
    def for_image(
        cls,
        image: str,
        *,
        reference: str,
        username: str | None = None,
        scope: Literal["image", "both"] = "image",
    ) -> Self:
        return cls(
            host=bindable_registry_host(image),
            reference=reference,
            username=username,
            scope=scope,
        )


class GitSigningSecret(SecretBase):
    """Signs git commits as the Blokhus bot through Secrets Manager."""

    type: Literal["git_signing"] = "git_signing"


class TokenExchangeSecret(SecretBase):
    """An access token for `audience` that OAuth 2.0 Token Exchange (RFC 8693) issues
    to the sandbox's creator, with Blokhus as the actor. Blokhus renews it before it
    expires. Requests to `hosts` carry it as `Authorization: Bearer`; the guest sees a
    placeholder in `env`."""

    type: Literal["token_exchange"] = "token_exchange"
    audience: str = Field(min_length=1, max_length=256, pattern=r"^[!-~]+$")
    token_url: str | None = Field(
        default=None,
        max_length=2048,
        pattern=r"^https://[!-~]+$",
        exclude_if=lambda url: url is None,
    )
    """The RFC 8693 token endpoint that issues the token; the deployment's default when
    unset."""
    reference: SecretReference | None = None
    """Set by Blokhus: the `blokhus:` handle of the token."""
    env: _Environment
    hosts: _Hosts
    paths: _Paths = _PATHS
    """URL path prefixes, matched on segment boundaries, where the gateway injects the
    credential; empty for every path on `hosts`."""

    @model_validator(mode="after")
    def validate_reference(self) -> Self:
        if self.reference is not None and not self.reference.startswith("blokhus:"):
            raise SecretBindingError("token exchange secrets take no reference")
        return self


class S3Target(SecretBase):
    """S3 object storage as the sandbox's creator, through the workload identity
    federation of an object storage organization that trusts Blokhus. S3 clients
    in the sandbox get short-lived credentials from the AWS container credentials
    endpoint."""

    cloud: Literal["s3"] = "s3"
    organization: str = Field(pattern=r"^[a-z0-9]{1,32}$")
    """The ID of the object storage organization, such as `a1b2c3`."""


class WorkloadIdentity(SecretBase):
    """Calls a cloud as `target` through workload identity federation, with no
    long-lived key in the sandbox. The sandbox's cloud SDKs find the identity with
    no configuration. Blokhus mints the federated token and renews it before it
    expires. For Google Cloud the guest sees a placeholder; for S3 it gets
    short-lived credentials, which S3 clients need to sign requests."""

    type: Literal["workload_identity"] = "workload_identity"
    target: GcpTarget | S3Target
    reference: SecretReference | None = None
    """Set by Blokhus: the `blokhus:` handle of the federated token."""

    @classmethod
    def gcp(cls, *, service_account: str, provider: str) -> Self:
        return cls(target=GcpTarget(service_account=service_account, provider=provider))

    @classmethod
    def s3(cls, *, organization: str) -> Self:
        return cls(target=S3Target(organization=organization))

    @model_validator(mode="after")
    def validate_reference(self) -> Self:
        if self.reference is not None and not self.reference.startswith("blokhus:"):
            raise SecretBindingError("workload identities take no reference")
        return self


_MintedSecret = Annotated[
    TokenExchangeSecret | WorkloadIdentity, Field(discriminator="type")
]
type SecretBinding = Annotated[
    HeaderSecret
    | BasicSecret
    | DockerRegistrySecret
    | GitSigningSecret
    | _MintedSecret,
    Field(discriminator="type"),
]


def inline_value(binding: SecretBinding) -> str | None:
    match binding:
        case HeaderSecret() | BasicSecret():
            return binding.value
        case (
            DockerRegistrySecret()
            | GitSigningSecret()
            | TokenExchangeSecret()
            | WorkloadIdentity()
        ):
            return None


def workload_target(binding: SecretBinding) -> GcpTarget | S3Target | None:
    match binding:
        case WorkloadIdentity():
            return binding.target
        case DockerRegistrySecret():
            return binding.identity
        case (
            HeaderSecret() | BasicSecret() | GitSigningSecret() | TokenExchangeSecret()
        ):
            return None


def secret_binding_key(binding: SecretBinding) -> str:
    if binding.type == "docker_registry":
        return f"registry:{binding.host}"
    if binding.type == "git_signing":
        return binding.type
    if binding.type == "workload_identity":
        match binding.target:
            case GcpTarget():
                return "workload_identity:gcp"
            case S3Target():
                return "workload_identity:s3"
    return f"env:{binding.env}"


def _distinct_sorted(bindings: list[SecretBinding]) -> list[SecretBinding]:
    keys = [secret_binding_key(binding) for binding in bindings]
    if len(keys) != len(set(keys)):
        raise ValueError(
            "secret bindings require distinct environment names and hosts, and at "
            "most one git signing secret and one workload identity per cloud"
        )
    return sorted(bindings, key=secret_binding_key)


type SecretBindings = Annotated[
    list[SecretBinding], Field(max_length=100), AfterValidator(_distinct_sorted)
]


def validate_secret_bindings(
    bindings: Sequence[SecretBinding], environment: Mapping[str, str | EnvSecret] | None
) -> None:
    environment = environment or {}
    guest_bindings = [
        binding
        for binding in bindings
        if not (binding.type == "docker_registry" and binding.scope == "image")
    ]
    if guest_bindings and environment.keys() & set(SECRET_TRUST_ENVIRONMENT):
        raise ValueError(
            "env must not override SSL_CERT_FILE, REQUESTS_CA_BUNDLE, or "
            "NODE_EXTRA_CA_CERTS when secrets are bound"
        )
    if any(
        isinstance(binding, _EnvironmentSecret | TokenExchangeSecret)
        and binding.env in environment
        for binding in bindings
    ):
        raise ValueError("secret environment names must not also appear in env")
    names = set(environment)
    for binding in bindings:
        match binding:
            case (
                HeaderSecret(env=env)
                | BasicSecret(env=env)
                | TokenExchangeSecret(env=env)
            ):
                names.add(env)
            case DockerRegistrySecret() | GitSigningSecret() | WorkloadIdentity():
                pass
    if any(binding.type == "git_signing" for binding in bindings) and any(
        _GIT_SIGNING_ENVIRONMENT.fullmatch(name) for name in names
    ):
        raise ValueError(
            "env and secret environment names must not set GIT_CONFIG_COUNT, "
            "GIT_CONFIG_KEY_<n>, GIT_CONFIG_VALUE_<n>, GIT_COMMITTER_NAME, or "
            "GIT_COMMITTER_EMAIL when a git signing secret is bound"
        )


def image_registry_secret(
    image: str | None, bindings: Sequence[SecretBinding]
) -> DockerRegistrySecret | None:
    scoped = [
        binding
        for binding in bindings
        if binding.type == "docker_registry" and binding.scope != "docker"
    ]
    if not scoped:
        return None
    if image is None:
        raise SecretBindingError("image-scoped registry secrets need an explicit image")
    registry = bindable_registry_host(image)
    for binding in scoped:
        if binding.host != registry:
            raise SecretBindingError(
                f"image-scoped registry secret for {binding.host} does not match "
                f"the registry {registry} of image {image}"
            )
    return scoped[0]
