"""Rules on single settings that an agent's settings and the ``Agent(...)`` that declares them both enforce.

The authoring classes and ``AgentSettings`` call the same rule, so both refuse such a value with the same
words. The rules that span the agent's arguments run where settings become an agent: ``to_authoring`` calls
the checks of ``Agent(...)``. The rules import nothing from the SDK: the Agent Controller, which reads the
settings, does not load it.
"""

import ipaddress
import re
from collections import Counter
from collections.abc import Sequence
from typing import Literal, Protocol
from urllib.parse import unquote, urlsplit

from pydantic import AnyHttpUrl, TypeAdapter, ValidationError

from mistralai.vibe.harness.core import validate_permission_pattern

type NetworkMode = Literal["none", "all", "allow"]
type SandboxAccess = Literal["none", "files", "full"]
type EgressMode = Literal["block_all", "allow_all", "custom"]

MISTRAL_SANDBOX_NETWORK_MODES: tuple[NetworkMode, ...] = ("none", "all")
"""Mistral Cloud filters outbound traffic by IP address, so a Mistral sandbox cannot allow a list of hosts."""

_GLOB_METACHARACTERS = frozenset("*?[")
_HOST_LABEL = re.compile(r"(?!-)[a-z0-9-]{1,63}(?<!-)")
_HTTP_URL = TypeAdapter(AnyHttpUrl)


def normalize_host(entry: str) -> str:
    """Return ``entry`` as a lowercase ``host[:port]``, or raise ``ValueError``."""

    host = entry.strip().lower()
    invalid = ValueError(f"Invalid host {entry!r}: expected a host name or IP address, with an optional :port")
    if not host or any(character in host for character in "/?#@*\\ "):
        raise invalid
    try:
        parts = urlsplit(f"//{host}")
        hostname, port = parts.hostname, parts.port
    except ValueError:
        raise invalid from None
    if hostname is None or port == 0 or host.endswith(":"):
        raise invalid
    try:
        ipaddress.ip_address(hostname)
    except ValueError:
        if len(hostname) > 253 or not all(_HOST_LABEL.fullmatch(label) for label in hostname.split(".")):
            raise invalid from None
    return host


def normalize_network_hosts(hosts: Sequence[str]) -> tuple[str, ...]:
    """The hosts of a network, normalized and without duplicates."""

    return tuple(dict.fromkeys(normalize_host(host) for host in hosts))


def check_network(mode: NetworkMode, hosts: Sequence[str]) -> None:
    """Refuse hosts that the network mode does not take."""

    if mode == "allow" and not hosts:
        raise ValueError("Network.allow needs at least one host; use Network.none() instead")
    if mode != "allow" and hosts:
        raise ValueError(f"hosts is only valid with Network.allow, not Network.{mode}()")


def normalize_allow_cidrs(entries: Sequence[str]) -> tuple[str, ...]:
    """The CIDR entries of an egress policy, stripped, or raise ``ValueError``."""

    stripped = tuple(entry.strip() for entry in entries)
    for entry in stripped:
        # ip_network accepts IPv6 zone IDs, which Koyeb cannot route.
        if "%" in entry:
            raise ValueError(f"Invalid allow_cidrs entry {entry!r}: zone-ID addresses are not allowed")
        try:
            ipaddress.ip_network(entry, strict=False)
        except ValueError:
            raise ValueError(f"Invalid allow_cidrs entry {entry!r}: expected an IP address or CIDR") from None
    return stripped


def check_egress(mode: EgressMode, allow_cidrs: Sequence[str]) -> None:
    """Refuse CIDRs that the egress mode does not take."""

    if mode == "custom" and not allow_cidrs:
        raise ValueError("EgressPolicy.custom needs at least one CIDR; use Network.none() instead")
    if mode != "custom" and allow_cidrs:
        raise ValueError(f"allow_cidrs is only valid with mode 'custom', not {mode!r}")


def check_mistral_sandbox_network(network_mode: NetworkMode, egress: tuple[EgressMode, Sequence[str]] | None) -> None:
    """Refuse a network or an egress policy that a Mistral sandbox cannot enforce."""

    if network_mode not in MISTRAL_SANDBOX_NETWORK_MODES:
        supported = " or ".join(f"network=Network.{mode}()" for mode in MISTRAL_SANDBOX_NETWORK_MODES)
        raise ValueError(f"MistralSandbox does not support Network.{network_mode}(); pass {supported}")
    if egress is None:
        return
    egress_mode, allow_cidrs = egress
    if egress_mode != "custom":
        raise ValueError(
            "MistralSandbox(egress=...) takes only EgressPolicy.custom(allow_cidrs=...); "
            "pass network=Network.none() or network=Network.all() instead"
        )
    if network_mode != "none":
        raise ValueError(
            "MistralSandbox(egress=EgressPolicy.custom(...)) opens the listed addresses on top of "
            f"Network.none(); it cannot be combined with Network.{network_mode}()"
        )
    # A default route opens everything while network still reads none().
    if any(ipaddress.ip_network(cidr, strict=False).prefixlen == 0 for cidr in allow_cidrs):
        raise ValueError(
            "MistralSandbox(egress=EgressPolicy.custom(...)) cannot open every address; "
            "pass network=Network.all() instead"
        )


def check_permissions(permission_mode: str, *, has_policy: bool) -> None:
    """Refuse a permission policy next to a mode that ignores it."""

    if has_policy and permission_mode != "auto":
        raise ValueError("A custom permission policy cannot be combined with permission_mode='ask' or 'deny'")


def _check_permission_pattern(rule: str, field: str, pattern: str, *, arguments: bool) -> None:
    try:
        validate_permission_pattern(pattern, arguments=arguments)
    except ValueError as error:
        raise ValueError(f"{rule}: {field} pattern {pattern!r} {error}") from None


def check_permission_rule(
    tools: Sequence[str], *, allowlist: Sequence[str], denylist: Sequence[str], sensitive: Sequence[str]
) -> None:
    """Refuse a permission rule with a pattern that cannot match."""

    rule = f"PermissionRule for tools {list(tools)!r}"
    if not tools:
        raise ValueError(f"{rule}: tools is empty, so the rule matches no tool call")
    for pattern in tools:
        _check_permission_pattern(rule, "tools", pattern, arguments=False)
        if "." not in pattern and _GLOB_METACHARACTERS.isdisjoint(pattern):
            raise ValueError(
                f"{rule}: tools pattern {pattern!r} matches no tool. Rules match the stable tool ID "
                f"'<namespace>.<name>', not the name the model sees; for an SDK tool use "
                f"'client.{pattern}', or its own namespace if it declares one"
            )
    for field, patterns in (("allowlist", allowlist), ("denylist", denylist), ("sensitive", sensitive)):
        for pattern in patterns:
            _check_permission_pattern(rule, field, pattern, arguments=True)


def http_url(value: str) -> str:
    """``value`` stripped, or raise ``ValueError`` if it is not an ``http://`` or ``https://`` URL with a host."""

    # The Host checks the endpoint with the same rule when it connects; failing at declaration is better
    # than a source silently dropped from the model's tools.
    url = value.strip()
    try:
        _HTTP_URL.validate_python(url)
    except ValidationError:
        raise ValueError(f"{value!r} is not an http:// or https:// URL with a host") from None
    return url


# RFC 9110 field-name token.
_HEADER_NAME = re.compile(r"[!#$%&'*+\-.^_`|~0-9A-Za-z]+")
# Sandbox Proxy enforces the same header, affix and path rules on the rules it stores
# (sandbox-proxy/sandbox_proxy/secret_injection/domain.py): a binding it would refuse is refused here.
_FORBIDDEN_HEADERS = frozenset(
    {
        "connection",
        "content-length",
        "host",
        "keep-alive",
        "proxy-authenticate",
        "proxy-authorization",
        "proxy-connection",
        "te",
        "trailer",
        "transfer-encoding",
        "upgrade",
    }
)


def check_secret_header(header: str) -> str:
    """``header``, or raise ``ValueError`` if a header binding cannot set it."""

    if _HEADER_NAME.fullmatch(header) is None:
        raise ValueError(f"Invalid header name {header!r}")
    if header.lower() in _FORBIDDEN_HEADERS:
        raise ValueError(f"Header {header!r} frames the request or is hop-by-hop; it cannot carry a secret")
    return header


def check_header_affix(affix: str) -> str:
    """``affix``, the text around a secret in a header, or raise ``ValueError``."""

    # A control character such as CRLF would end the header and start another.
    if any(ord(character) < 32 or ord(character) == 127 for character in affix):
        raise ValueError("prefix and suffix must not contain control characters")
    return affix


# The dot-segment check decodes the path once for each level of percent-encoding, so its time grows with the square
# of the length: a control plane runs it on each request, so a long value is refused first.
_MAX_PATH_PREFIX_LENGTH = 1024


def check_path_prefix(path_prefix: str) -> str:
    """``path_prefix``, the start of the request paths that get a header, or raise ``ValueError``."""

    if len(path_prefix) > _MAX_PATH_PREFIX_LENGTH:
        raise ValueError(f"Invalid path_prefix: it must be at most {_MAX_PATH_PREFIX_LENGTH} characters")
    if not path_prefix.startswith("/") or any(character in path_prefix for character in "?#"):
        raise ValueError(f"Invalid path_prefix {path_prefix!r}: it must start with / and have no query")
    if _has_dot_segments(path_prefix):
        raise ValueError(f"Invalid path_prefix {path_prefix!r}: it must not contain . or .. segments")
    return path_prefix


def _has_dot_segments(path: str) -> bool:
    # Decode until stable, so a percent-encoded `..` cannot pass either.
    seen: set[str] = set()
    while path not in seen:
        if any(segment in {".", ".."} for segment in path.split("/")):
            return True
        seen.add(path)
        path = unquote(path)
    return False


# Sandbox Proxy enforces the same limits on session rules; a test on its side pins these values.
MISTRAL_SANDBOX_MAX_HEADER_BINDINGS = 32
"""The most header bindings a Mistral sandbox takes."""
_MISTRAL_SANDBOX_SECRET_NAME = r"[a-z0-9_][a-z0-9_-]*"  # noqa: S105 - a grammar, not a secret
MISTRAL_SANDBOX_SECRET_NAME = re.compile(_MISTRAL_SANDBOX_SECRET_NAME)
"""The names of the workspace secrets that a Mistral sandbox's header bindings can reference."""
MISTRAL_SANDBOX_SECRET_REFERENCE_PATTERN = rf"^secret:workspace:{_MISTRAL_SANDBOX_SECRET_NAME}$"  # noqa: S105 - a grammar
"""A reference to a workspace secret that a Mistral sandbox's header binding can send."""


class HeaderBindingFields(Protocol):
    """What the Mistral sandbox rules read from one header binding."""

    @property
    def host(self) -> str: ...
    @property
    def header(self) -> str: ...
    @property
    def path_prefix(self) -> str: ...


def mistral_sandbox_header_bindings_error(
    sandbox: str, bindings: Sequence[HeaderBindingFields], *, with_workspace_rules: bool
) -> str | None:
    """Why a Mistral sandbox cannot add these header bindings, or None when it can.

    ``with_workspace_rules`` says whether the sandbox also applies the rules a workspace admin stored.
    """

    if not bindings:
        return None
    if with_workspace_rules:
        return f"{sandbox} takes agents.HeaderBinding or agents.WorkspaceHeaderBindings, not both"
    if len(bindings) > MISTRAL_SANDBOX_MAX_HEADER_BINDINGS:
        return f"{sandbox} takes at most {MISTRAL_SANDBOX_MAX_HEADER_BINDINGS} agents.HeaderBinding"
    destinations: set[tuple[str, str, str]] = set()
    for binding in bindings:
        if binding.host.startswith("["):
            return (
                f"{sandbox}: agents.HeaderBinding host {binding.host!r} is an IPv6 address; {sandbox} adds headers "
                "only for a host name or an IPv4 address"
            )
        if ":" in binding.host:
            return (
                f"{sandbox}: agents.HeaderBinding host {binding.host!r} names a port; {sandbox} adds headers only "
                "on the default HTTPS port, so pass the host alone"
            )
        destination = (binding.host, binding.path_prefix, binding.header.lower())
        if destination in destinations:
            return (
                f"{sandbox}: two agents.HeaderBinding set header {binding.header!r} on "
                f"{binding.host}{binding.path_prefix}; keep one"
            )
        destinations.add(destination)
    return None


class ConnectorFields(Protocol):
    """What the connector rules read from one named connector."""

    @property
    def connector_name(self) -> str: ...
    @property
    def run_as(self) -> str: ...
    @property
    def auto_auth(self) -> bool: ...


class ConnectorSelectionFields(Protocol):
    """What the connector rules read from an ``all_connectors()`` selection."""

    @property
    def auto_auth(self) -> bool: ...


def _connector_labels(connectors: Sequence[ConnectorFields]) -> str:
    return ", ".join(f"connector({connector.connector_name!r})" for connector in connectors)


# The one place the connector rules are written down. The SDK checks an agent against them when it is
# defined, and the control plane can check a request against them, so a declaration a Session cannot
# hold is refused with the same words on either side. A Session has one connector set, with one
# auto_auth and one run_as for all its connectors, and binds each connector by name.
def connector_declaration_error(
    connectors: Sequence[ConnectorFields],
    selection: ConnectorSelectionFields | None,
    *,
    owner: str = "Agent",
) -> str | None:
    """Why one Session cannot hold these connectors, or ``None`` if it can."""

    counts = Counter(connector.connector_name for connector in connectors)
    duplicates = sorted(name for name, count in counts.items() if count > 1)
    if duplicates:
        return (
            f"{owner} connectors declare {', '.join(map(repr, duplicates))} more than once; declare each connector once"
        )
    # A connector reached through the connectors gateway, such as WebSearch(), needs no sign-in and runs as
    # the session user.
    via_gateway = [connector for connector in connectors if getattr(connector, "gateway", False) is True]
    connectors = [connector for connector in connectors if getattr(connector, "gateway", False) is not True]
    asking = [connector for connector in connectors if connector.auto_auth]
    if selection is not None and asking and not selection.auto_auth:
        return (
            f"{owner} connectors must all use the same auto_auth, and all_connectors(auto_auth=False) cannot be "
            f"overridden by a named connector; pass auto_auth=False to {_connector_labels(asking)} too"
        )
    not_asking = [connector for connector in connectors if not connector.auto_auth]
    if not_asking and (asking or (selection is not None and selection.auto_auth)):
        return (
            f"{owner} connectors must all use the same auto_auth, but {_connector_labels(not_asking)} set "
            "auto_auth=False and the others leave it True; set the same value on every connector"
        )
    as_deployment = [connector for connector in connectors if connector.run_as == "deployment"]
    if not as_deployment:
        return None
    if via_gateway:
        return (
            f"{owner} connectors cannot combine {', '.join(map(repr, via_gateway))} with run_as='deployment' "
            f"{_connector_labels(as_deployment)}: it runs as the session user"
        )
    if selection is not None:
        return (
            f"{owner} connectors cannot combine all_connectors() with run_as='deployment' "
            f"{_connector_labels(as_deployment)}: all_connectors() runs every connector as the session user. "
            "Drop run_as='deployment', or replace all_connectors() with the connectors you need, each with "
            "run_as='deployment'"
        )
    as_user = [connector for connector in connectors if connector.run_as != "deployment"]
    if as_user:
        return (
            f"{owner} connectors must all use the same run_as, but {_connector_labels(as_deployment)} set "
            f"run_as='deployment' and {_connector_labels(as_user)} do not; set the same value on every connector"
        )
    return None


__all__ = [
    "MISTRAL_SANDBOX_NETWORK_MODES",
    "MISTRAL_SANDBOX_MAX_HEADER_BINDINGS",
    "MISTRAL_SANDBOX_SECRET_NAME",
    "MISTRAL_SANDBOX_SECRET_REFERENCE_PATTERN",
    "HeaderBindingFields",
    "mistral_sandbox_header_bindings_error",
    "ConnectorFields",
    "ConnectorSelectionFields",
    "EgressMode",
    "NetworkMode",
    "check_egress",
    "check_header_affix",
    "check_mistral_sandbox_network",
    "check_network",
    "check_path_prefix",
    "check_permission_rule",
    "check_permissions",
    "check_secret_header",
    "connector_declaration_error",
    "http_url",
    "normalize_allow_cidrs",
    "normalize_host",
    "normalize_network_hosts",
]
