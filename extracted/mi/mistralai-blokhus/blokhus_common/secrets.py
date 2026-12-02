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
_GIT_SIGNING_ENVIRONMENT = re.compile(r"GIT_CONFIG_(?:COUNT|KEY_[0-9]+|VALUE_[0-9]+)")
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


class SecretBindingError(ValueError):
    """The API returns its message verbatim, so it must name no secret values."""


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


type SecretReference = Annotated[
    str,
    Field(
        max_length=256,
        pattern=(
            r"^(?:secret:workspace:[a-zA-Z0-9_-]{1,128}(?:@v[1-9][0-9]*)?"
            r"|cluster:[a-z0-9_-]{1,128}|blokhus:[0-9a-f]{32})$"
        ),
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


class _EnvironmentSecret(SecretBase):
    """The API keeps a `value` for its own sandbox and never returns it: status shows
    a `blokhus:` reference instead."""

    reference: SecretReference | None = None
    value: _SecretValue | None = Field(
        default=None, repr=False, exclude_if=lambda value: value is None
    )
    env: Annotated[
        str,
        Field(max_length=128, pattern=r"^[A-Za-z_][A-Za-z0-9_]*$"),
        AfterValidator(_environment),
    ]
    hosts: Annotated[
        tuple[_ExactHost, ...], Field(min_length=1, max_length=100), _UniqueSorted
    ]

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


class DockerRegistrySecret(SecretBase):
    """Without `username`, an image-scoped secret holds ``USERNAME:PASSWORD``."""

    reference: SecretReference
    type: Literal["docker_registry"] = "docker_registry"
    host: _ExactHost
    username: str | None = Field(
        default=None, min_length=1, max_length=256, pattern=r"^[!-9;-~]+$"
    )
    auth_hosts: Annotated[
        tuple[_ExactHost, ...], Field(max_length=100), _UniqueSorted
    ] = Field(
        default=(),
        description=(
            "Additional allowed Bearer token-service hosts; "
            "the registry host is implicitly allowed."
        ),
    )
    scope: Literal["docker", "image", "both"] = Field(
        default="docker",
        description=(
            "docker: Docker inside the VM. image: only Blokhus's pull of the VM "
            "image from `host`; the guest gets nothing. both: the two."
        ),
    )
    config_paths: Annotated[
        tuple[
            Annotated[str, Field(max_length=1024), AfterValidator(_config_path)], ...
        ],
        Field(max_length=16),
        _UniqueSorted,
    ] = Field(
        default=(),
        exclude_if=lambda paths: not paths,
        description=(
            "Files where the placeholder Docker config is also written, "
            "e.g. /run/secrets/registry/config.json."
        ),
    )

    @model_validator(mode="after")
    def validate_username(self) -> Self:
        if self.username is None and self.scope != "image":
            raise SecretBindingError(
                f"registry secrets with scope={self.scope!r} need a username"
            )
        if self.config_paths and self.scope == "image":
            raise SecretBindingError("config_paths need scope='docker' or 'both'")
        return self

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


type SecretBinding = Annotated[
    HeaderSecret | BasicSecret | DockerRegistrySecret | GitSigningSecret,
    Field(discriminator="type"),
]


def inline_value(binding: SecretBinding) -> str | None:
    match binding:
        case HeaderSecret() | BasicSecret():
            return binding.value
        case DockerRegistrySecret() | GitSigningSecret():
            return None


def secret_binding_key(binding: SecretBinding) -> str:
    if binding.type == "docker_registry":
        return f"registry:{binding.host}"
    if binding.type == "git_signing":
        return "git_signing"
    return f"env:{binding.env}"


def _distinct_sorted(bindings: list[SecretBinding]) -> list[SecretBinding]:
    keys = [secret_binding_key(binding) for binding in bindings]
    if len(keys) != len(set(keys)):
        raise ValueError(
            "secret bindings require distinct environment names and hosts, and at "
            "most one git signing secret"
        )
    return sorted(bindings, key=secret_binding_key)


# One binding per environment name or registry host, in a canonical order.
type SecretBindings = Annotated[
    list[SecretBinding], Field(max_length=100), AfterValidator(_distinct_sorted)
]


def validate_secret_bindings(
    bindings: Sequence[SecretBinding], environment: Mapping[str, str | EnvSecret] | None
) -> None:
    """Reject bindings that collide with plain ``env`` or the gateway CA trust."""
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
        isinstance(binding, _EnvironmentSecret) and binding.env in environment
        for binding in bindings
    ):
        raise ValueError("secret environment names must not also appear in env")
    if any(binding.type == "git_signing" for binding in bindings) and any(
        _GIT_SIGNING_ENVIRONMENT.fullmatch(name) for name in environment
    ):
        raise ValueError(
            "env must not set GIT_CONFIG_COUNT, GIT_CONFIG_KEY_<n>, or "
            "GIT_CONFIG_VALUE_<n> when a git signing secret is bound"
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
