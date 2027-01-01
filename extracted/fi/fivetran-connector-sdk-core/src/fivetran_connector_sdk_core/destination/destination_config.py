"""The settings of an Iceberg destination: read from `destination.json`, validated, with `${NAME}` taken from the environment.

The file is one flat object that uses the names Iceberg clients (PyIceberg, Spark) give the properties of a REST catalog and of its
S3 storage, so the configuration of a catalog that is already in use works here with little change. The OAuth2 client is given as
`client_id` and `client_secret`, the names of the grant itself. `namespace` is the only setting of our own: it is where the tables of
a sync go.

Everything that selects where data goes is required: nothing defaults to a catalog. A message names the setting it is about, never
its value, because some of them are credentials.
"""
import ipaddress
import os
import re
from dataclasses import dataclass, field
from typing import Optional
from urllib.parse import urlsplit

from fivetran_connector_sdk_core.constants import UNENCRYPTED_ADDRESS
from fivetran_connector_sdk_core.errors import SdkException

FILE = "destination.json"

DELEGATION = "header.X-Iceberg-Access-Delegation"
# What the header says, and what DuckDB's ACCESS_DELEGATION_MODE calls it
ACCESS_DELEGATION_MODES = {"vended-credentials": "vended_credentials", "none": "none"}

S3_REGION = "s3.region"
S3_SESSION_TOKEN = "s3.session-token"
S3_PROFILE_NAME = "s3.profile-name"
S3_ENDPOINT = "s3.endpoint"
S3_ACCESS_KEY_ID = "s3.access-key-id"
S3_SECRET_ACCESS_KEY = "s3.secret-access-key"
S3_FORCE_VIRTUAL_ADDRESSING = "s3.force-virtual-addressing"

_CATALOG_KEYS = ("uri", "warehouse", "namespace", "token", "client_id", "client_secret", "scope", "oauth2-server-uri", DELEGATION)
_STORAGE_KEYS = (S3_REGION, S3_ENDPOINT, S3_ACCESS_KEY_ID, S3_SECRET_ACCESS_KEY, S3_SESSION_TOKEN, S3_PROFILE_NAME,
                 S3_FORCE_VIRTUAL_ADDRESSING)
_PLACEHOLDER = re.compile(r"\$\{([A-Za-z_]\w*)\}", re.ASCII)


@dataclass(frozen=True)
class CatalogSettings:
    uri: str
    warehouse: str
    namespace: str
    access_delegation_mode: str
    token: Optional[str] = field(default=None, repr=False)
    client_id: Optional[str] = None
    client_secret: Optional[str] = field(default=None, repr=False)
    scope: Optional[str] = None
    oauth2_server_uri: Optional[str] = None
    default_region: Optional[str] = None  # of the storage, for a catalog whose vended credentials do not carry it

    @property
    def token_url(self) -> str:
        """Where client credentials are exchanged for a token: the one given, or the one the Iceberg REST specification names."""
        return self.oauth2_server_uri or f"{self.uri}/v1/oauth/tokens"


@dataclass(frozen=True)
class StorageSettings:
    provider: str
    region: str
    endpoint: Optional[str] = None
    url_style: str = "vhost"
    use_ssl: bool = True
    access_key_id: Optional[str] = None
    secret_access_key: Optional[str] = field(default=None, repr=False)
    session_token: Optional[str] = field(default=None, repr=False)
    profile: Optional[str] = None


@dataclass(frozen=True)
class IcebergSettings:
    catalog: CatalogSettings
    storage: Optional[StorageSettings]

    def secrets(self) -> list:
        """The values that must never reach a log."""
        values = [self.catalog.token, self.catalog.client_secret]
        if self.storage is not None:
            values += [self.storage.secret_access_key, self.storage.session_token]
        return [v for v in values if v]


def parse(raw) -> IcebergSettings:
    """The destination `raw` (the content of destination.json) describes. Raises `SdkException` saying what is wrong."""
    if not isinstance(raw, dict):
        raise _error(None, "must be a JSON object")
    unknown = sorted(set(raw) - set(_CATALOG_KEYS) - set(_STORAGE_KEYS))
    if unknown:
        raise _error(None, f"has {', '.join(repr(k) for k in unknown)}, which is not a setting. The settings are: "
                           f"{', '.join(_CATALOG_KEYS + _STORAGE_KEYS)}")

    uri = _required(raw, "uri")
    _require_encrypted(uri, "uri")
    mode = ACCESS_DELEGATION_MODES[_choice(raw, DELEGATION, tuple(ACCESS_DELEGATION_MODES), "none")]
    token, scope, oauth2_server_uri = _text(raw, "token"), _text(raw, "scope"), _text(raw, "oauth2-server-uri")
    client_id, client_secret = _text(raw, "client_id"), _text(raw, "client_secret")
    _check_authentication(token, client_id, client_secret, scope, oauth2_server_uri)
    if oauth2_server_uri is not None:
        _require_encrypted(oauth2_server_uri, "oauth2-server-uri")

    storage = {key: raw[key] for key in _STORAGE_KEYS if raw.get(key) is not None}
    region = None
    if mode == "vended_credentials":
        if set(storage) - {S3_REGION}:
            raise _error(None, f"takes only \"{S3_REGION}\" of the storage when the catalog vends credentials, because the catalog "
                               f"gives out the rest (set \"{DELEGATION}\" to \"none\" to give the storage settings yourself)")
        region = _text(raw, S3_REGION)
    settings = CatalogSettings(uri.rstrip("/"), _required(raw, "warehouse"), _required(raw, "namespace"), mode, token, client_id,
                               client_secret, scope, oauth2_server_uri, region)
    if mode == "vended_credentials":
        return IcebergSettings(settings, None)
    return IcebergSettings(settings, _storage(raw))


def _check_authentication(token, client_id, client_secret, scope, oauth2_server_uri) -> None:
    if token is not None and (client_id is not None or client_secret is not None):
        raise _error(None, "takes either \"token\" or \"client_id\" and \"client_secret\", not both")
    if token is None and (client_id is None or client_secret is None):
        raise _error(None, "needs a \"token\", or both \"client_id\" and \"client_secret\"")
    if token is not None and (scope is not None or oauth2_server_uri is not None):
        raise _error(None, "takes \"scope\" and \"oauth2-server-uri\" only with \"client_id\" and \"client_secret\"")


def _storage(raw: dict) -> StorageSettings:
    region = _text(raw, S3_REGION)
    if region is None:
        raise _error(S3_REGION, f"is required when \"{DELEGATION}\" is \"none\": the catalog then gives out no storage credentials")
    key_id, secret = _text(raw, S3_ACCESS_KEY_ID), _text(raw, S3_SECRET_ACCESS_KEY)
    session_token, profile = _text(raw, S3_SESSION_TOKEN), _text(raw, S3_PROFILE_NAME)
    if (key_id is None) != (secret is None):
        raise _error(None, f"takes \"{S3_ACCESS_KEY_ID}\" and \"{S3_SECRET_ACCESS_KEY}\" together")
    static = key_id is not None
    if not static and session_token is not None:
        raise _error(S3_SESSION_TOKEN, f"goes with \"{S3_ACCESS_KEY_ID}\" and \"{S3_SECRET_ACCESS_KEY}\"")
    if static and profile is not None:
        raise _error(S3_PROFILE_NAME, "is for the credential chain of the machine, so it cannot be given with an access key")
    endpoint, use_ssl = _endpoint(_text(raw, S3_ENDPOINT))
    virtual = _boolean(raw, S3_FORCE_VIRTUAL_ADDRESSING, True)
    return StorageSettings("static" if static else "credential_chain", region, endpoint, "vhost" if virtual else "path", use_ssl,
                           key_id, secret, session_token, profile)


def _is_this_machine(host: Optional[str]) -> bool:
    if host is None:
        return False
    if host.lower() == "localhost":
        return True
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return False


def _require_encrypted(address: str, setting: str):
    """The address is https, or plain http to this machine: what is sent over plain http to another one can be read on the way.
    Returns the address as `urlsplit` reads it, so that what is decided from it is what was checked."""
    # urlsplit drops tabs and newlines, and requests reads a backslash as the end of the host, so the text would differ
    if "\\" in address or any(ch.isspace() or ord(ch) < 32 or ord(ch) == 127 for ch in address):
        raise _error(setting, "must not contain spaces, control characters or backslashes")
    try:
        parts = urlsplit(address)
        parts.port  # a port that is not a number is an error here, not later
    except ValueError:
        raise _error(setting, "is not an address") from None
    if parts.scheme != "https" and not (parts.scheme == "http" and _is_this_machine(parts.hostname)):
        raise _error(setting, UNENCRYPTED_ADDRESS)
    return parts


def _endpoint(text: Optional[str]) -> tuple:
    """The host of the storage endpoint, and whether it is reached over SSL, which its scheme says (https if there is none)."""
    if text is None:
        return None, True
    if "://" not in text:
        return text.rstrip("/"), True
    parts = _require_encrypted(text, S3_ENDPOINT)
    return text.partition("://")[2].rstrip("/"), parts.scheme == "https"


def _text(raw: dict, key: str) -> Optional[str]:
    """A string setting with its `${NAME}`s replaced; None when it is absent. An empty one is an error: it is a setting that was
    started and not finished."""
    if key not in raw or raw[key] is None:
        return None
    value = raw[key]
    if not isinstance(value, str):
        raise _error(key, "must be a string")
    value = _PLACEHOLDER.sub(lambda m: _variable(m.group(1), key), value)
    if not value.strip():
        raise _error(key, "must not be empty")
    return value


def _variable(variable: str, setting: str) -> str:
    value = os.environ.get(variable)
    if not value:
        raise _error(setting, f"refers to ${{{variable}}}, and the environment variable {variable} is not set")
    return value


def _required(raw: dict, key: str) -> str:
    value = _text(raw, key)
    if value is None:
        raise _error(key, "is required")
    return value


def _choice(raw: dict, key: str, choices: tuple, default: str) -> str:
    value = _text(raw, key)
    if value is None:
        return default
    if value not in choices:
        raise _error(key, f"must be one of {', '.join(choices)}")
    return value


def _boolean(raw: dict, key: str, default: bool) -> bool:
    if key not in raw or raw[key] is None:
        return default
    if isinstance(raw[key], bool):
        return raw[key]
    text = _text(raw, key)
    if text is None or text.strip().lower() not in ("true", "false"):
        raise _error(key, "must be true or false")
    return text.strip().lower() == "true"


def _error(setting: Optional[str], problem: str) -> SdkException:
    subject = f'"{setting}" ' if setting else ""
    return SdkException(f"{FILE}: {subject}{problem}")
