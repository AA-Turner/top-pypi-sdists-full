"""Client configuration (spec §10.6): which credential a client uses, as whom
(org), and where its calls go (environment, region, origins). The
TypeScript SDK's `core/config.ts`, with the same rules, files and messages.

Every setting is taken from the first place that has it: the client's
arguments, then `OLYZON_*` environment variables, then the profile of the config
and credentials files (`~/.config/olyzon/config`, `credentials`), then built-in
defaults. Environment variables and files are read once, when the client is
created.

Environments and regions are named as in the hosts:
`<service>.<region>.<environment>.api.olyzon.ai` (`sts.us.stg.api.olyzon.ai`).
Nothing here knows any service: the generated code gives their names.
"""

from __future__ import annotations

import inspect
import os
import re
from collections.abc import Awaitable, Callable, Generator, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any, Literal, Protocol, cast, get_args
from urllib.parse import urlsplit

from .errors import ConfigurationError
from .handed_sessions import HandedSessions, parse_handed_sessions

Environment = Literal["local", "stg", "prod"]
Region = Literal["us", "eu"]
ENVIRONMENTS: tuple[Environment, ...] = get_args(Environment)
REGIONS: tuple[Region, ...] = get_args(Region)

#: `user` (an existing `UserClient`), `api_key`, `m2m_token`, `get_clerk_token`,
#: `sessions` (a grant's, handed by the service that started the process) or
#: `login` (a profile signed in with `olyzon login`).
CredentialKind = Literal["user", "api_key", "m2m_token", "get_clerk_token", "sessions", "login"]


class M2mTokenSource(Protocol):
    """Gives a machine its M2M token (`mt_…`), for a token that rotates: called
    with `refresh=False` at every exchange (return a cached token, renewed
    shortly before it expires), and once with `refresh=True` when the STS
    refuses the token (fetch the current one). The exchange is tried again only
    with a different token: the same one would be refused again. A coroutine
    function for `AsyncClient`, which also takes a plain function."""

    def __call__(self, *, refresh: bool) -> str | Awaitable[str]: ...


def deployed_origin(service: str, environment: str, region: str) -> str:
    """`https://sts.us.stg.api.olyzon.ai`"""
    return f"https://{service}.{region}.{environment}.api.olyzon.ai"


@dataclass(frozen=True)
class Credential:
    kind: CredentialKind
    value: Any = field(repr=False)


@dataclass(frozen=True)
class LoginToken:
    """A profile signed in with `olyzon login` (ADR 0009): its Clerk OAuth access
    token, exchanged as it is until it expires. Only the CLI renews it."""

    access_token: str = field(repr=False)
    #: `oauth_expires_at`, when the profile names it.
    expires_at: datetime | None


@dataclass(frozen=True)
class ClientSettings:
    """The resolved configuration, without the credential itself: `client.config`."""

    credential: CredentialKind
    org_id: str | None
    environment: Environment
    region: Region | None
    #: The profile read in the files, when one was.
    profile: str | None
    #: Every API's origin, `sts` and `sync` included.
    origins: dict[str, str]
    #: Where each setting came from: `api_key` (an argument), `OLYZON_API_KEY`,
    #: `config [default]`, `credentials [default]`, `built-in`. Keys:
    #: `credential`, `org_id`, `grant_id`, `environment`, `region`, and each
    #: API's name for its origin.
    sources: dict[str, str]
    #: The grant the client's APIs are called as, in `org_id`, when one is set.
    grant_id: str | None = None


@dataclass(frozen=True)
class ClientConfig(ClientSettings):
    """The resolved configuration, with the credential: keep it private."""

    secret: Credential = field(default=Credential("api_key", None), repr=False)

    def settings(self) -> ClientSettings:
        return ClientSettings(
            credential=self.credential,
            org_id=self.org_id,
            environment=self.environment,
            region=self.region,
            profile=self.profile,
            origins=dict(self.origins),
            sources=dict(self.sources),
            grant_id=self.grant_id,
        )


#: Settings a profile in the config file may hold, besides one origin per API.
CONFIG_KEYS = frozenset({"environment", "region", "org_id"})
#: Settings a profile in the credentials file may hold: one of them.
CREDENTIAL_KEYS: dict[str, CredentialKind] = {
    "api_key": "api_key",
    "m2m_token": "m2m_token",
    "oauth_access_token": "login",
}
#: A sign-in's settings in the credentials file (`olyzon login`, ADR 0009): its
#: access token (the credential), when it expires, and what the CLI renews it
#: with. Only the CLI writes them.
LOGIN_KEYS = frozenset(
    {
        "oauth_access_token",
        "oauth_expires_at",
        "oauth_refresh_token",
        "oauth_issuer",
        "oauth_client_id",
    }
)
#: `oauth_expires_at`: a UTC time, as JavaScript's `Date.prototype.toISOString` writes it.
_EXPIRES_AT = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?Z")
_ENV_CREDENTIALS: dict[str, CredentialKind] = {
    "OLYZON_API_KEY": "api_key",
    "OLYZON_M2M_TOKEN": "m2m_token",
    "OLYZON_SESSIONS": "sessions",
}
_ARGUMENT_CREDENTIALS: tuple[CredentialKind, ...] = (
    "user",
    "api_key",
    "m2m_token",
    "get_clerk_token",
    "sessions",
)
#: The credentials a grant's actor never has: a person's sign-ins (an app's Clerk
#: token, `olyzon login`'s) and API keys (a person's or an org's). Its actor is a
#: registered service or agent, which signs in with its machine's M2M token. A
#: user client given (`user`) is let through: a service shares its own.
_NOT_AN_ACTOR: frozenset[CredentialKind] = frozenset(
    {"api_key", "get_clerk_token", "sessions", "login"}
)


#: The platform's components whose origins every client resolves, besides its
#: build's services: the STS, and `sync`, live updates' Event API (shady-sync),
#: which serves no API of its own (the TypeScript SDK watches through it).
PLATFORM_COMPONENTS = ("sts", "sync")

#: The local ports of the components the build's services do not list:
#: `sync`'s stand-in (shady-sync's `just dev`).
COMPONENT_PORTS: Mapping[str, int] = {"sync": 4007}


def origin_variable(service: str) -> str:
    """`OLYZON_STS_URL` for `sts`, `OLYZON_AD_REPORTS_URL` for `ad-reports`."""
    return f"OLYZON_{service.upper().replace('-', '_')}_URL"


def config_files(env: Mapping[str, str], home: str | None) -> tuple[str, str]:
    """The config and credentials files: `OLYZON_CONFIG_FILE` and
    `OLYZON_CREDENTIALS_FILE`, else `$XDG_CONFIG_HOME/olyzon/{config,credentials}`,
    by default under `~/.config`; `""` without a home directory."""
    xdg = env.get("XDG_CONFIG_HOME")
    base = xdg if xdg is not None else (f"{home}/.config" if home else None)
    config = env.get("OLYZON_CONFIG_FILE")
    credentials = env.get("OLYZON_CREDENTIALS_FILE")
    return (
        config if config is not None else (f"{base}/olyzon/config" if base else ""),
        credentials if credentials is not None else (f"{base}/olyzon/credentials" if base else ""),
    )


_HEADER = re.compile(r"^\[(.+)\]$")


def parse_ini(text: str, file: str) -> dict[str, dict[str, str]]:
    """An INI file: `[profile]` sections of `key = value` lines; `#` and `;`
    start a comment line. Keys are lowercased. Strict, as the TypeScript SDK's
    `parseIni`: a repeated section or key, a line outside a section or without
    `=`, or a continuation line is an error."""
    sections: dict[str, dict[str, str]] = {}
    current: dict[str, str] | None = None
    for index, raw in enumerate(re.split(r"\r?\n", text)):
        where = f"{file}:{index + 1}"
        line = raw.strip()
        if line == "" or line.startswith(("#", ";")):
            continue
        if raw[:1].isspace():
            raise ConfigurationError(
                f"{where}: indented line (continuation lines are not supported)"
            )
        header = _HEADER.match(line)
        if header:
            name = header.group(1).strip()
            if name in sections:
                raise ConfigurationError(f"{where}: [{name}] is repeated")
            current = sections[name] = {}
            continue
        equals = line.find("=")
        if equals < 1:
            raise ConfigurationError(f"{where}: expected key = value")
        if current is None:
            raise ConfigurationError(f"{where}: setting outside a [profile]")
        key = line[:equals].strip().lower()
        if key in current:
            raise ConfigurationError(f"{where}: {key} is repeated")
        current[key] = line[equals + 1 :].strip()
    return sections


def _read_file(path: str) -> str | None:
    try:
        with open(path, encoding="utf-8") as handle:
            return handle.read()
    except FileNotFoundError:
        return None


def _origin(value: str, source: str) -> str:
    """`https://host/` → `https://host`; anything but an http(s) origin is refused."""
    parts = urlsplit(value)
    if not parts.scheme or not parts.netloc:
        raise ConfigurationError(f"{source}: {value} is not a URL")
    if (
        parts.scheme not in ("http", "https")
        or parts.path not in ("", "/")
        or parts.query
        or parts.fragment
        or parts.username
    ):
        raise ConfigurationError(f"{source}: {value} must be an origin (http(s)://host[:port])")
    return f"{parts.scheme}://{parts.netloc.lower()}"


def _first(*candidates: tuple[Any, str]) -> tuple[Any, str] | None:
    """The first value set (an empty string is unset), with where it came from."""
    for value, source in candidates:
        if value is not None and value != "":
            return value, source
    return None


def resolve_client_config(
    *,
    services: Sequence[str],
    local_ports: Mapping[str, int],
    default_environment: Environment,
    user: Any = None,
    api_key: str | None = None,
    m2m_token: str | M2mTokenSource | None = None,
    get_clerk_token: Callable[[], Any] | None = None,
    sessions: str | None = None,
    org_id: str | None = None,
    grant_id: str | None = None,
    environment: str | None = None,
    region: str | None = None,
    profile: str | None = None,
    endpoints: Mapping[str, str | None] | None = None,
    from_environment: bool = True,
    env: Mapping[str, str] | None = None,
    read_file: Callable[[str], str | None] = _read_file,
    home: str | None = None,
) -> ClientConfig:
    """Resolves a client's configuration (spec §10.6). Raises `ConfigurationError`.

    `services` are the build's (`sts` and `sync` are added when missing), `local_ports` each
    one's port on this machine, `default_environment` the build's environment;
    `env`, `read_file` and `home` replace `os.environ`, the files and `~` (tests).
    """
    apis = [*(name for name in PLATFORM_COMPONENTS if name not in services), *services]
    variables: Mapping[str, str] = (os.environ if env is None else env) if from_environment else {}
    sources: dict[str, str] = {}

    # The profile: its config and credentials sections.
    explicit_profile = _first(
        (profile, "profile"), (variables.get("OLYZON_PROFILE"), "OLYZON_PROFILE")
    )
    if explicit_profile and not from_environment:
        raise ConfigurationError(
            f"{explicit_profile[1]}: profiles live in files, which from_environment=False turns off"
        )
    profile_name: str = explicit_profile[0] if explicit_profile else "default"
    if profile_name in ENVIRONMENTS:
        raise ConfigurationError(
            f'{explicit_profile[1] if explicit_profile else "profile"}: "{profile_name}" is an '
            f'environment, not a profile: set environment "{profile_name}" '
            f"(OLYZON_ENVIRONMENT={profile_name})"
        )
    config_file, credentials_file = config_files(
        variables, home if home is not None else os.path.expanduser("~")
    )
    config: dict[str, str] | None = None
    credentials: dict[str, str] | None = None
    if from_environment:

        def load(file: str, allowed: Callable[[str], bool]) -> dict[str, str] | None:
            text = read_file(file) if file else None
            if text is None:
                return None
            sections = parse_ini(text, file)
            for name, settings in sections.items():
                if name in ENVIRONMENTS:
                    raise ConfigurationError(
                        f"{file}: [{name}] is an environment and cannot be a profile: "
                        f"name it otherwise and set environment = {name} in it"
                    )
                for key in settings:
                    if not allowed(key):
                        raise ConfigurationError(f"{file}: [{name}] {key} is not a setting")
            return sections.get(profile_name)

        config = load(config_file, lambda key: key in CONFIG_KEYS or key in apis)
        credentials = load(
            credentials_file, lambda key: key in CREDENTIAL_KEYS or key in LOGIN_KEYS
        )
        if explicit_profile and config is None and credentials is None:
            raise ConfigurationError(
                f"{explicit_profile[1]}: no profile [{profile_name}] in {config_file} or "
                f"{credentials_file}"
            )
    in_config = f"config [{profile_name}]"
    in_credentials = f"credentials [{profile_name}]"

    # The credential: the first place that has one, which must have only one.
    arguments: dict[CredentialKind, Any] = {
        "user": user,
        "api_key": api_key,
        "m2m_token": m2m_token,
        "get_clerk_token": get_clerk_token,
        "sessions": sessions,
    }
    given = [kind for kind in _ARGUMENT_CREDENTIALS if arguments[kind] not in (None, "")]
    env_given = [name for name in _ENV_CREDENTIALS if variables.get(name)]
    file_given = [key for key in CREDENTIAL_KEYS if (credentials or {}).get(key)]
    if len(given) > 1:
        raise ConfigurationError(f"give one credential, not {' and '.join(given)}")
    if given:
        credential = Credential(given[0], arguments[given[0]])
        sources["credential"] = given[0]
    elif len(env_given) > 1:
        raise ConfigurationError(f"set one credential, not {' and '.join(env_given)}")
    elif env_given:
        credential = Credential(_ENV_CREDENTIALS[env_given[0]], variables[env_given[0]])
        sources["credential"] = env_given[0]
    elif len(file_given) > 1:
        raise ConfigurationError(
            f"{credentials_file}: [{profile_name}] has {' and '.join(file_given)}: keep one"
        )
    elif file_given:
        key = file_given[0]
        sources["credential"] = f"{in_credentials} {key}"
        if key == "oauth_access_token":
            expires_at = (credentials or {}).get("oauth_expires_at")
            if expires_at and not _EXPIRES_AT.fullmatch(expires_at):
                raise ConfigurationError(
                    f'{in_credentials} oauth_expires_at: "{expires_at}" is not a UTC time '
                    "(2026-12-03T16:20:00Z)"
                )
            credential = Credential(
                "login",
                LoginToken(
                    (credentials or {})[key],
                    datetime.fromisoformat(expires_at) if expires_at else None,
                ),
            )
        else:
            credential = Credential(CREDENTIAL_KEYS[key], (credentials or {})[key])
    else:
        raise ConfigurationError(
            "\n".join(
                [
                    "no credential found. Looked in:",
                    f"- arguments: {', '.join(_ARGUMENT_CREDENTIALS)}",
                    f"- environment: {', '.join(_ENV_CREDENTIALS)}"
                    if from_environment
                    else "- environment: not read (from_environment=False)",
                    f"- {credentials_file or 'credentials file'} [{profile_name}]: "
                    f"{', '.join(CREDENTIAL_KEYS)}"
                    if from_environment
                    else "- files: not read (from_environment=False)",
                ]
            )
        )

    # As whom.
    org_setting = _first(
        (org_id, "org_id"),
        (variables.get("OLYZON_ORG_ID"), "OLYZON_ORG_ID"),
        ((config or {}).get("org_id"), f"{in_config} org_id"),
    )
    resolved_org: str | None = None
    if org_setting:
        value, source = org_setting
        # Clerk's org IDs all start with org_: anything else (an API key pasted
        # in the wrong place) is refused here, before it reaches the STS.
        if not str(value).startswith("org_"):
            raise ConfigurationError(
                f'{source}: "{str(value)[:6]}…" is not an org ID: Clerk\'s org IDs start with org_'
            )
        resolved_org = str(value)
        sources["org_id"] = source
    # Machines hold short-lived tokens only, never the secret that mints them:
    # a secret given here would reach the STS, which refuses it. A callable's
    # tokens are checked at every call (clerk_token_source). A machine's org
    # can come later, from the caller it forwards (`own_scope`).
    if (
        credential.kind == "m2m_token"
        and not callable(credential.value)
        and not str(credential.value).startswith("mt_")
    ):
        raise ConfigurationError(
            f"{sources['credential']} is not an M2M token (mt_…): machines hold M2M tokens "
            "minted with an expiry, never their Clerk machine secret"
        )

    # As a grant's subject: a setting of the process (arguments and the
    # environment), never of a profile, whose credential is a person's or a
    # key's; in the org the client acts in, which is the grant's.
    resolved_grant: str | None = None
    grant_setting = _first(
        (grant_id, "grant_id"), (variables.get("OLYZON_GRANT_ID"), "OLYZON_GRANT_ID")
    )
    if grant_setting:
        grant_value, grant_source = str(grant_setting[0]), grant_setting[1]
        if not grant_value.startswith("grt_"):
            raise ConfigurationError(
                f'{grant_source}: "{grant_value[:6]}…" is not a grant ID: grant IDs start with grt_'
            )
        if credential.kind in _NOT_AN_ACTOR:
            raise ConfigurationError(
                f"{grant_source}: only the grant's actor exchanges it, a registered service or "
                f"agent signed in with its M2M token, not {sources['credential']}"
            )
        if resolved_org is None:
            raise ConfigurationError(f"{grant_source} needs the grant's org (OLYZON_ORG_ID)")
        resolved_grant = grant_value
        sources["grant_id"] = grant_source
    if credential.kind == "sessions":
        source = sources["credential"]
        handed: HandedSessions = parse_handed_sessions(credential.value, source)
        credential = Credential("sessions", handed)
        resolved_org, resolved_grant = handed.grant.org, handed.grant.id
        sources["org_id"] = sources["grant_id"] = source

    # Where.
    environment_setting = _first(
        (environment, "environment"),
        (variables.get("OLYZON_ENVIRONMENT"), "OLYZON_ENVIRONMENT"),
        ((config or {}).get("environment"), f"{in_config} environment"),
    ) or (default_environment, "built-in")
    environment_value, sources["environment"] = environment_setting
    if environment_value not in ENVIRONMENTS:
        raise ConfigurationError(
            f'{sources["environment"]}: "{environment_value}" is not {", ".join(ENVIRONMENTS)}'
        )
    resolved_environment = cast(Environment, environment_value)
    region_setting = _first(
        (region, "region"),
        (variables.get("OLYZON_REGION"), "OLYZON_REGION"),
        ((config or {}).get("region"), f"{in_config} region"),
    )
    if region_setting and region_setting[0] not in REGIONS:
        raise ConfigurationError(
            f'{region_setting[1]}: "{region_setting[0]}" is not {" or ".join(REGIONS)}'
        )
    resolved_region = cast(Region | None, region_setting[0] if region_setting else None)
    if region_setting:
        sources["region"] = region_setting[1]

    for name in endpoints or {}:
        if name not in apis:
            raise ConfigurationError(f"endpoints[{name!r}]: no such API ({', '.join(apis)})")
    origins: dict[str, str] = {}
    for service in apis:
        variable = origin_variable(service)
        setting = _first(
            ((endpoints or {}).get(service), f"endpoints[{service!r}]"),
            (variables.get(variable), variable),
            ((config or {}).get(service), f"{in_config} {service}"),
        )
        if setting:
            origins[service] = _origin(setting[0], setting[1])
            sources[service] = setting[1]
        elif resolved_environment == "local":
            port = local_ports.get(service, COMPONENT_PORTS.get(service))
            if port is None:
                raise ConfigurationError(
                    f"no local port for {service}: set {variable} or endpoints[{service!r}]"
                )
            origins[service] = f"http://localhost:{port}"
            sources[service] = "built-in"
        else:
            if resolved_region is None:
                raise ConfigurationError(
                    f"{resolved_environment} hosts depend on the region, and none is set: set "
                    "region (argument), OLYZON_REGION or region in your profile: "
                    f"{' or '.join(REGIONS)}"
                )
            origins[service] = deployed_origin(service, resolved_environment, resolved_region)
            sources[service] = "built-in"

    return ClientConfig(
        credential=credential.kind,
        org_id=resolved_org,
        environment=resolved_environment,
        region=resolved_region,
        profile=profile_name if config is not None or credentials is not None else None,
        origins=origins,
        sources=sources,
        grant_id=resolved_grant,
        secret=credential,
    )


def missing_org(config: ClientSettings) -> ConfigurationError | None:
    """The error a client's own calls raise when it has no org to call in: a
    machine without an org only calls for the callers whose credentials it
    forwards (`on_behalf_of`), through grants (`with_grant`) or in an org it
    names (`in_org`)."""
    if config.credential == "m2m_token" and config.org_id is None:
        return ConfigurationError(
            f"a machine credential ({config.sources['credential']}) needs an org (OLYZON_ORG_ID) "
            "for calls of its own; without one, it only calls on behalf of a caller (on_behalf_of)"
        )
    return None


def clerk_token_source(credential: Credential, source: str | None = None) -> Callable[..., Any]:
    """The Clerk token the STS exchanges, for any credential but an existing user
    client: read again at every exchange. An API key or an M2M token string is
    used as given, never renewed. An `M2mTokenSource` is called with `refresh`
    (see `refreshes_refused_token`), and what it gives must be `mt_…`, checked at
    every call. `source` names the credential in errors: `sources["credential"]`."""
    if credential.kind == "m2m_token" and callable(credential.value):
        tokens: M2mTokenSource = credential.value
        name = source or "m2m_token"

        def read(*, refresh: bool = False) -> Any:
            token = tokens(refresh=refresh)
            if inspect.isawaitable(token):
                return _CheckedToken(token, name)
            return _m2m_token(token, name)

        return read
    if credential.kind in ("api_key", "m2m_token"):
        value = credential.value
        return lambda: value
    if credential.kind == "get_clerk_token":
        clerk: Callable[[], Any] = credential.value
        return clerk
    if credential.kind == "login":
        login: LoginToken = credential.value
        name = source or "login"

        def signed_in() -> str:
            # Clerk would refuse it: say how to get another one instead.
            if login.expires_at is not None and login.expires_at <= datetime.now(UTC):
                raise ConfigurationError(
                    f"{name}: the sign-in expired at {_iso(login.expires_at)}. Any olyzon "
                    "command with this profile renews it; `olyzon login` signs in again"
                )
            return login.access_token

        return signed_in
    raise ValueError(f"no Clerk token for a {credential.kind} credential")


def _iso(moment: datetime) -> str:
    """As JavaScript's `Date.prototype.toISOString`: `2026-12-03T16:20:00.000Z`."""
    return moment.astimezone(UTC).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def refreshes_refused_token(credential: Credential) -> bool:
    """Whether a refused token is worth reading again: only an `M2mTokenSource`
    can give another one (a string is the same every time). Its source then
    takes `refresh` (`UserClient`'s `refresh_refused_token`)."""
    return credential.kind == "m2m_token" and callable(credential.value)


def _m2m_token(token: object, source: str) -> str:
    if not isinstance(token, str) or not token.startswith("mt_"):
        raise ConfigurationError(
            f"{source} gave no M2M token (mt_…): machines hold M2M tokens minted with an "
            "expiry, never their Clerk machine secret"
        )
    return token


class _CheckedToken:
    """A coroutine function's token, checked once awaited. `close` closes the
    coroutine it wraps, for a sync `Client` that refuses it unawaited."""

    def __init__(self, token: Awaitable[object], source: str) -> None:
        self._token = token
        self._source = source

    def __await__(self) -> Generator[Any, None, str]:
        token = yield from self._token.__await__()
        return _m2m_token(token, self._source)

    def close(self) -> None:
        close = getattr(self._token, "close", None)
        if close is not None:
            close()
