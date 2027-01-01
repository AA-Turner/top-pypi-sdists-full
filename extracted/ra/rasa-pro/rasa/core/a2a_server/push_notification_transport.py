"""A2A push notifications: callback URL policy, config store, and HTTP transport.

The orchestrator supplies ``pushNotificationConfig.url`` inline on
``message/send`` / ``message/stream`` or via ``tasks/pushNotificationConfig/set``.
Rasa stores it in-memory per ``task_id`` and POSTs task updates to each
registered URL. Callback URLs are client-controlled, so registration and
send paths enforce :class:`PushNotificationUrlPolicy` SSRF safeguards,
including DNS resolution to block hostnames that resolve to private or
loopback addresses. HTTP POSTs use ``follow_redirects=False`` so a
registered public callback cannot redirect into a blocked target.
A callback that sets ``token`` or ``authentication`` must use HTTPS.
``http`` callbacks stay allowed when they carry no credentials, and secret
headers are left off if an ``http`` config is already stored.

**Residual risk (DNS rebinding):** ``validate_url`` resolves hostnames via
``socket.getaddrinfo``, but ``httpx`` performs a separate lookup when opening
the TCP connection. Validation and connect are therefore not atomic; an
orchestrator-controlled hostname with attacker-controlled DNS could pass
policy checks yet rebind to a different address at POST time. Dual validation
(at registration and send) does not close this TOCTOU gap. Operators should
keep push notifications disabled unless required, set
``push_notification_allowed_hosts``, prefer HTTPS callbacks (TLS certificate
verification limits rebinding to internal/metadata targets), and treat
callback registration as a trusted orchestrator action. A future hardening
path is single-resolve IP-pinned POST (connect to the validated IP with the
original hostname in the ``Host`` header and TLS SNI).
"""

from __future__ import annotations

import asyncio
import ipaddress
import json
import socket
from collections.abc import Awaitable, Callable
from typing import TYPE_CHECKING
from urllib.parse import urlparse

import httpx
import structlog
from a2a.server.tasks import (
    BasePushNotificationSender,
    InMemoryPushNotificationConfigStore,
    PushNotificationConfigStore,
    PushNotificationEvent,
    PushNotificationSender,
)
from a2a.types import TaskPushNotificationConfig
from a2a.utils.proto_utils import to_stream_response
from google.protobuf.json_format import MessageToDict

from rasa.core.a2a_server.errors import A2APushNotificationUrlRejected
from rasa.utils.url_tools import UrlSchema, get_url_schema, hostname_is_allowlisted

if TYPE_CHECKING:
    from rasa.core.a2a_server.config import A2AServerSettings

structlogger = structlog.get_logger()

_ALLOWED_SCHEMES = frozenset({UrlSchema.HTTP, UrlSchema.HTTPS})
_HTTPS_REQUIRED_FOR_SECRETS = (
    "Push notification callbacks that set a token or authentication must use https."
)
_LOCALHOST_NAMES = frozenset({"localhost", "localhost.localdomain"})
_BLOCKED_NETWORK_TARGET_MESSAGE = (
    "Push notification callback URLs must not target loopback, "
    "link-local, or private network addresses."
)
_UNRESOLVABLE_HOSTNAME_MESSAGE = (
    "Push notification callback hostname could not be resolved."
)
_DNS_RESOLVE_TIMEOUT_SECONDS = 5.0
_DNS_RESOLVE_TIMEOUT_MESSAGE = (
    "Push notification callback hostname resolution timed out."
)
# Bounded connect (DNS + TCP) and overall POST time for orchestrator callbacks.
_PUSH_NOTIFICATION_HTTP_TIMEOUT = httpx.Timeout(30.0, connect=5.0)


class PushNotificationUrlPolicy:
    """Validate push callback URLs before registration and before HTTP POST.

    ``http`` callbacks are allowed only when they carry no token and no
    authentication scheme. Credentials on a cleartext callback are rejected
    at registration.
    """

    def __init__(
        self,
        *,
        enabled: bool,
        allowed_hosts: list[str] | None = None,
    ) -> None:
        self._enabled = enabled
        self._allowed_hosts = (
            [host.lower().strip().strip(".") for host in allowed_hosts]
            if allowed_hosts is not None
            else None
        )

    @classmethod
    def from_config(cls, config: A2AServerSettings) -> PushNotificationUrlPolicy:
        """Build a policy from ``A2AServerSettings`` push-notification settings."""
        return cls(
            enabled=config.push_notifications_enabled,
            allowed_hosts=config.push_notification_allowed_hosts,
        )

    @property
    def enabled(self) -> bool:
        return self._enabled

    async def validate_url(self, url: str) -> None:
        """Reject unsafe callback URLs.

        Raises:
            A2APushNotificationUrlRejected: When the URL is not permitted.
        """
        if not self._enabled:
            raise A2APushNotificationUrlRejected(
                "Push notifications are disabled on this server."
            )

        parsed = urlparse(url)
        if get_url_schema(url) not in _ALLOWED_SCHEMES:
            raise A2APushNotificationUrlRejected(
                "Push notification callback URLs must use http or https."
            )
        if not parsed.hostname:
            raise A2APushNotificationUrlRejected(
                "Push notification callback URLs must include a hostname."
            )
        if parsed.username or parsed.password:
            raise A2APushNotificationUrlRejected(
                "Push notification callback URLs must not include credentials."
            )

        hostname = parsed.hostname.lower().rstrip(".")
        if hostname in _LOCALHOST_NAMES or hostname.endswith(".localhost"):
            raise A2APushNotificationUrlRejected(_BLOCKED_NETWORK_TARGET_MESSAGE)
        if self._allowed_hosts is not None and not hostname_is_allowlisted(
            hostname, self._allowed_hosts
        ):
            raise A2APushNotificationUrlRejected(
                "Push notification callback hostname is not in "
                "push_notification_allowed_hosts."
            )

        try:
            literal_ip = ipaddress.ip_address(hostname)
        except ValueError:
            await self._reject_if_resolved_ips_blocked(hostname)
        else:
            if self._is_blocked_ip(literal_ip):
                raise A2APushNotificationUrlRejected(_BLOCKED_NETWORK_TARGET_MESSAGE)

    async def validate_for_sdk(self, url: str) -> bool:
        """Adapt :meth:`validate_url` to the SDK's ``push_url_validator`` shape.

        Rejection raises instead of returning ``False``: the SDK would turn a
        ``False`` into a generic "Invalid push notification URL" error, hiding
        which rule the callback URL broke.
        """
        await self.validate_url(url)
        return True

    async def validate_config(self, config: TaskPushNotificationConfig) -> None:
        """Reject unsafe callback URLs and credentials sent over HTTP.

        Raises:
            A2APushNotificationUrlRejected: When the URL is not permitted, or
                it is ``http`` and sets a token or authentication scheme.
        """
        await self.validate_url(config.url)
        if get_url_schema(config.url) == UrlSchema.HTTP and _config_carries_secrets(
            config
        ):
            raise A2APushNotificationUrlRejected(_HTTPS_REQUIRED_FOR_SECRETS)

    async def _reject_if_resolved_ips_blocked(self, hostname: str) -> None:
        """Reject hostnames whose DNS records point at blocked address ranges."""
        for ip in await self._resolve_host_ips(hostname):
            if self._is_blocked_ip(ip):
                raise A2APushNotificationUrlRejected(_BLOCKED_NETWORK_TARGET_MESSAGE)

    @staticmethod
    async def _resolve_host_ips(
        hostname: str,
    ) -> list[ipaddress.IPv4Address | ipaddress.IPv6Address]:
        try:
            addr_infos = await asyncio.wait_for(
                asyncio.to_thread(
                    socket.getaddrinfo,
                    hostname,
                    None,
                    family=socket.AF_UNSPEC,
                    type=socket.SOCK_STREAM,
                ),
                timeout=_DNS_RESOLVE_TIMEOUT_SECONDS,
            )
        except asyncio.TimeoutError as exc:
            # wait_for cancels the await only; the resolver thread may still run
            # until the OS gives up.
            raise A2APushNotificationUrlRejected(_DNS_RESOLVE_TIMEOUT_MESSAGE) from exc
        except socket.gaierror as exc:
            raise A2APushNotificationUrlRejected(
                _UNRESOLVABLE_HOSTNAME_MESSAGE
            ) from exc

        resolved: list[ipaddress.IPv4Address | ipaddress.IPv6Address] = []
        seen: set[str] = set()
        for _family, _socktype, _proto, _canonname, sockaddr in addr_infos:
            ip_text = sockaddr[0]
            if ip_text in seen:
                continue
            seen.add(ip_text)
            resolved.append(ipaddress.ip_address(ip_text))

        if not resolved:
            raise A2APushNotificationUrlRejected(_UNRESOLVABLE_HOSTNAME_MESSAGE)
        return resolved

    @staticmethod
    def _is_blocked_ip(ip: ipaddress.IPv4Address | ipaddress.IPv6Address) -> bool:
        # Block anything that is not globally routable (covers private, loopback,
        # link-local, reserved, multicast, unspecified, etc.).
        # IPv4-mapped IPv6 (``::ffff:x.x.x.x``) reports ``is_global`` for the
        # IPv6 form; classify the embedded IPv4 address instead.
        mapped = getattr(ip, "ipv4_mapped", None)
        if mapped is not None:
            ip = mapped
        return not ip.is_global or ip.is_multicast


class ValidatingPushNotificationConfigStore(InMemoryPushNotificationConfigStore):
    """In-memory store that enforces callback URL policy before ``set_info``."""

    def __init__(self, policy: PushNotificationUrlPolicy) -> None:
        super().__init__()
        self._policy = policy

    async def set_info(
        self,
        task_id: str,
        notification_config: TaskPushNotificationConfig,
        context: object,
    ) -> None:
        await self._policy.validate_config(notification_config)
        await super().set_info(task_id, notification_config, context)


def _config_carries_secrets(config: TaskPushNotificationConfig) -> bool:
    """Whether a push config would send a token or ``Authorization`` header."""
    if config.token:
        return True
    return bool(config.HasField("authentication") and config.authentication.scheme)


def _push_request_headers(push_info: TaskPushNotificationConfig) -> dict[str, str]:
    """Headers for one webhook POST.

    The body is a StreamResponse (``application/a2a+json``). ``token`` is sent
    as ``X-A2A-Notification-Token``. ``authentication`` is sent as
    ``Authorization`` when the scheme is set. Both are omitted unless the
    callback is HTTPS, so a stored ``http`` config cannot send them in
    cleartext.
    """
    headers = {"Content-Type": "application/a2a+json"}
    if get_url_schema(push_info.url) != UrlSchema.HTTPS:
        if _config_carries_secrets(push_info):
            structlogger.warning(
                "a2a_server.push_notification.credentials_omitted",
                url_scheme=get_url_schema(push_info.url).value,
            )
        return headers
    if push_info.token:
        headers["X-A2A-Notification-Token"] = push_info.token
    if push_info.HasField("authentication") and push_info.authentication.scheme:
        scheme = push_info.authentication.scheme
        credentials = push_info.authentication.credentials
        if any(char in scheme or char in credentials for char in ("\r", "\n")):
            raise ValueError("Push notification authentication contains a line break.")
        headers["Authorization"] = f"{scheme} {credentials}" if credentials else scheme
    return headers


class PolicyEnforcingPushNotificationSender(BasePushNotificationSender):
    """HTTP sender that re-validates each callback URL before POST.

    Redirects are disabled on every POST so a policy-approved callback URL
    cannot be used to reach a different, unvalidated target via ``Location``.
    """

    def __init__(
        self,
        httpx_client: httpx.AsyncClient,
        config_store: PushNotificationConfigStore,
        *,
        policy: PushNotificationUrlPolicy,
    ) -> None:
        super().__init__(httpx_client, config_store)
        self._policy = policy

    async def _dispatch_notification(
        self,
        event: PushNotificationEvent,
        push_info: TaskPushNotificationConfig,
        task_id: str,
    ) -> bool:
        del task_id
        await self._policy.validate_url(push_info.url)
        url = push_info.url
        try:
            headers = _push_request_headers(push_info)
            payload = MessageToDict(
                to_stream_response(event), preserving_proto_field_name=False
            )
            response = await self._client.post(
                url,
                content=json.dumps(payload).encode(),
                headers=headers,
                follow_redirects=False,
            )
            response.raise_for_status()
            return True
        except Exception:
            return False


class A2APushNotificationTransport:
    """Bundles push config storage and HTTP POST delivery for A2A tasks.

    Policy-enforced transports POST a 1.0 StreamResponse
    (``application/a2a+json``) to each registered callback whenever the
    request handler observes a task event.
    """

    def __init__(
        self,
        *,
        httpx_client: httpx.AsyncClient | None = None,
        config_store: PushNotificationConfigStore | None = None,
        notifier: PushNotificationSender | None = None,
        url_policy: PushNotificationUrlPolicy | None = None,
    ) -> None:
        self._owns_client = httpx_client is None
        self._url_policy = url_policy
        self._httpx_client = httpx_client or httpx.AsyncClient(
            follow_redirects=False,
            timeout=_PUSH_NOTIFICATION_HTTP_TIMEOUT,
        )
        if url_policy is not None:
            self._config_store: PushNotificationConfigStore = (
                ValidatingPushNotificationConfigStore(url_policy)
            )
            self._notifier: PushNotificationSender = (
                PolicyEnforcingPushNotificationSender(
                    self._httpx_client,
                    self._config_store,
                    policy=url_policy,
                )
            )
        else:
            self._config_store = config_store or InMemoryPushNotificationConfigStore()
            self._notifier = notifier or BasePushNotificationSender(
                self._httpx_client,
                self._config_store,
            )

    @property
    def config_store(self) -> PushNotificationConfigStore:
        """Store for per-task ``pushNotificationConfig`` registrations."""
        return self._config_store

    @property
    def notifier(self) -> PushNotificationSender:
        """POSTs task state updates to orchestrator callback URLs."""
        return self._notifier

    @property
    def url_validator(self) -> Callable[[str], Awaitable[bool]] | None:
        """SDK ``push_url_validator`` for the request handler, if a policy is set."""
        if self._url_policy is None:
            return None
        return self._url_policy.validate_for_sdk

    async def close(self) -> None:
        """Close the HTTP client when this transport owns it."""
        if self._owns_client:
            await self._httpx_client.aclose()


def create_push_notification_transport(
    config: A2AServerSettings,
) -> A2APushNotificationTransport | None:
    """Build a policy-enforced push transport when ``push_notifications_enabled``.

    Shared by both engines: the same ``push_notifications_enabled`` and
    ``push_notification_allowed_hosts`` keys are accepted in ``endpoints.yml``
    (CALM) and ``integrations.yml`` (Mantle). Logs the HTTPS requirement for
    callbacks that carry a token or authentication. The server still starts.
    """
    if not config.push_notifications_enabled:
        return None
    structlogger.info(
        "a2a_server.push_notifications.enabled",
        event_info=(
            "Push notifications are enabled. A callback that sets a token or "
            "authentication must use https. An http callback is accepted only "
            "when it carries neither."
        ),
    )
    policy = PushNotificationUrlPolicy.from_config(config)
    return A2APushNotificationTransport(url_policy=policy)
