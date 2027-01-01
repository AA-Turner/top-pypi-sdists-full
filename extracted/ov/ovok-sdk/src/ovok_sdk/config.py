"""Client options, checked once when the client is constructed."""

from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass, field

from ovok_sdk.errors import OvokConfigError, OvokErrorDetails
from ovok_sdk.http.transport import Transport, UrllibTransport
from ovok_sdk.outbox.store import MemoryOutboxStore, OutboxStore
from ovok_sdk.outbox.triggers import OutboxConnectivity, OutboxLifecycle
from ovok_sdk.storage import MemoryStorage, OvokStorage
from ovok_sdk.values import finite_number

DEFAULT_FHIR_PATH = "fhir"
DEFAULT_TIMEOUT_SECONDS = 30.0
DEFAULT_MAX_NETWORK_RETRIES = 2
DEFAULT_OUTBOX_REQUEST_BUDGET = 40
ABSOLUTE_HTTP_URL = re.compile(r"https?://[^/\s]+", re.IGNORECASE)
PATH_SEPARATOR = "/"
REFRESH_REJECTED = "refresh-rejected"


@dataclass(frozen=True)
class MachineClient:
    """A machine client's OAuth credentials.

    Attributes:
        client_id: The client's ID.
        client_secret: The client's secret; never shown in `repr`.
    """

    client_id: str
    client_secret: str = field(repr=False)


@dataclass(frozen=True)
class UnauthenticatedReason:
    """Why the user was signed out; passed to the `on_unauthenticated` callback.

    Attributes:
        status: HTTP status of the refused token refresh.
        type: Kind of sign-out; always `"refresh-rejected"` today.
    """

    status: int
    type: str = REFRESH_REJECTED


OnUnauthenticated = Callable[[UnauthenticatedReason], None]


@dataclass(frozen=True)
class OvokSettings:
    """The client's checked options; see `Ovok` for what each one means.

    Attributes:
        base_url: API base URL, ending in `/`.
        tenant_code: Tenant every request is scoped to.
        fhir_path: Path of the FHIR API under `base_url`, without slashes at either end.
        storage: Where the session is kept.
        transport: Sends the HTTP requests.
        timeout: Request timeout in seconds.
        max_network_retries: Retries for safe requests that fail on the network.
        client_id: App client ID, if one was given.
        machine_client: Machine credentials, when a client secret was given.
        on_unauthenticated: Called when the user is signed out.
        outbox_store: Where the outbox keeps its items.
        connectivity: Tells the outbox when the network returns.
        lifecycle: Tells the outbox when the app comes to the foreground.
        outbox_request_budget: Requests the outbox may make in 30 seconds.
        cms_api_key: The tenant's CMS public API key, if one was given; never shown in `repr`.
    """

    base_url: str
    tenant_code: str
    fhir_path: str
    storage: OvokStorage = field(repr=False)
    transport: Transport = field(repr=False)
    timeout: float
    max_network_retries: int
    client_id: str | None
    machine_client: MachineClient | None
    on_unauthenticated: OnUnauthenticated = field(repr=False)
    outbox_store: OutboxStore = field(repr=False)
    connectivity: OutboxConnectivity = field(repr=False)
    lifecycle: OutboxLifecycle = field(repr=False)
    outbox_request_budget: int
    cms_api_key: str | None = field(default=None, repr=False)


def read_settings(
    base_url: str,
    tenant_code: str,
    *,
    fhir_path: str = DEFAULT_FHIR_PATH,
    storage: OvokStorage | None = None,
    client_id: str | None = None,
    client_secret: str | None = None,
    transport: Transport | None = None,
    timeout: float = DEFAULT_TIMEOUT_SECONDS,
    max_network_retries: int = DEFAULT_MAX_NETWORK_RETRIES,
    on_unauthenticated: OnUnauthenticated | None = None,
    cms_api_key: str | None = None,
    outbox_store: OutboxStore | None = None,
    connectivity: OutboxConnectivity | None = None,
    lifecycle: OutboxLifecycle | None = None,
    outbox_request_budget: int = DEFAULT_OUTBOX_REQUEST_BUDGET,
) -> OvokSettings:
    """Checks every option up front, so a bad one fails at construction, not on the first request.

    Takes the same arguments as `Ovok`.

    Returns:
        The checked settings, with defaults filled in.

    Raises:
        OvokConfigError: An option is missing or invalid.
    """
    return OvokSettings(
        base_url=_read_base_url(base_url),
        tenant_code=_require_text(tenant_code, "tenant_code"),
        fhir_path=fhir_path.strip(PATH_SEPARATOR),
        storage=storage or MemoryStorage(),
        transport=transport or UrllibTransport(),
        timeout=_require_positive(timeout, "timeout"),
        max_network_retries=_require_count(max_network_retries, "max_network_retries"),
        client_id=_optional_text(client_id, "client_id"),
        machine_client=_read_machine_client(client_id, client_secret),
        on_unauthenticated=on_unauthenticated or _ignore,
        outbox_store=outbox_store or MemoryOutboxStore(),
        connectivity=connectivity or _NoSendNowSignal(),
        lifecycle=lifecycle or _NoSendNowSignal(),
        outbox_request_budget=_require_at_least_one(outbox_request_budget, "outbox_request_budget"),
        cms_api_key=_optional_text(cms_api_key, "cms_api_key"),
    )


class _NoSendNowSignal:
    """Connectivity and lifecycle that never tell the outbox to send at once; the outbox still retries."""

    def subscribe(self, _send_now: Callable[[], None]) -> Callable[[], None]:
        return _stay_unsubscribed


def _stay_unsubscribed() -> None:
    return None


def _ignore(_reason: UnauthenticatedReason) -> None:
    return None


def _config_error(message: str) -> OvokConfigError:
    return OvokConfigError(OvokErrorDetails(message))


def _read_base_url(base_url: str) -> str:
    if isinstance(base_url, str) and ABSOLUTE_HTTP_URL.match(base_url):
        return base_url if base_url.endswith(PATH_SEPARATOR) else f"{base_url}{PATH_SEPARATOR}"
    raise _config_error("base_url must be an absolute http(s) URL.")


def _read_machine_client(client_id: str | None, client_secret: str | None) -> MachineClient | None:
    if client_secret is None:
        return None
    return MachineClient(_require_text(client_id, "client_id"), _require_text(client_secret, "client_secret"))


def _optional_text(value: str | None, name: str) -> str | None:
    return None if value is None else _require_text(value, name)


def _require_text(value: str | None, name: str) -> str:
    text = value.strip() if isinstance(value, str) else ""
    if text:
        return text
    raise _config_error(f"{name} is required.")


def _require_positive(value: float, name: str) -> float:
    number = finite_number(value)
    if number is not None and number > 0:
        return float(number)
    raise _config_error(f"{name} must be a positive number.")


def _require_at_least_one(value: int, name: str) -> int:
    if isinstance(value, int) and not isinstance(value, bool) and value >= 1:
        return value
    raise _config_error(f"{name} must be a whole number of at least 1.")


def _require_count(value: int, name: str) -> int:
    if isinstance(value, int) and not isinstance(value, bool) and value >= 0:
        return value
    raise _config_error(f"{name} must be a whole number of at least 0.")
