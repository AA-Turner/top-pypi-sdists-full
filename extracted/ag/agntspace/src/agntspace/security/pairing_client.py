"""The verifying pairing client, in Python (remote-node program N1/N2,
2026-09-08). ONE implementation for `agntspace remote pair` and for the
vault move (a moving machine pairs itself with the node before it may
upload anything).

The ORDER is the control and mirrors the desktop's `pairing.ts`:

  1. the node's CA is fetched over the ONE unverified request — nothing
     secret rides on it;
  2. it is checked against the fingerprint prefix the pairing link carries;
     a mismatch stops here, with the code STILL UNUSED — nothing was sent;
  3. only then is the code redeemed, over a connection that CA verifies, so
     the token never crosses an unverified channel.

Pure apart from HTTP, which is injectable: `client_factory(verify)` returns
an ``httpx.AsyncClient``-shaped object; the default builds a real one, tests
bind one to an ASGI app.
"""

from __future__ import annotations

import errno
import ipaddress
import ssl
import sys
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any
from urllib.parse import urlsplit

from agntspace.security.pairing_devices import PairLink, fingerprint_matches, parse_pair_link

__all__ = ["PairOutcome", "PairRefused", "pair_with_node", "ssl_context_for_ca"]


class PairRefused(Exception):
    """Pairing did not complete. ``code`` is one of ``bad_link``, ``needs_node``,
    ``ca_unreachable``, ``not_a_certificate``, ``ca_mismatch``, ``refused``,
    ``unreachable``, ``no_token``; ``detail`` carries e.g. the presented
    fingerprint so the caller can show it."""

    def __init__(self, code: str, message: str, detail: dict[str, Any] | None = None) -> None:
        super().__init__(message)
        self.code = code
        self.detail = dict(detail or {})


@dataclass(frozen=True)
class PairOutcome:
    url: str
    label: str
    scope: str
    token_id: str
    token: str
    ca_pem: str
    ca_fingerprint: str  # AB:CD:… ("" over plain http)
    trusted_on_first_use: bool


def _errnos(exc: BaseException) -> set[int]:
    """Every OSError errno in an exception, its causes and (for groups) its members."""
    found: set[int] = set()
    seen: set[int] = set()
    stack: list[BaseException] = [exc]
    while stack:
        current = stack.pop()
        if id(current) in seen:
            continue
        seen.add(id(current))
        if isinstance(current, OSError) and current.errno is not None:
            found.add(current.errno)
        stack.extend(e for e in (current.__cause__, current.__context__) if e is not None)
        stack.extend(getattr(current, "exceptions", ()) or ())
    return found


def os_reason(exc: BaseException) -> str:
    """The operating system's own words for a failed connection, e.g. "[Errno 65] No route to host".

    httpx reports only "All connection attempts failed"; the errno that says
    why sits two causes down, and without it a refusal cannot be told apart
    from a timeout or a firewall (2026-11-21).
    """
    seen: set[int] = set()
    stack: list[BaseException] = [exc]
    while stack:
        current = stack.pop()
        if id(current) in seen:
            continue
        seen.add(id(current))
        if isinstance(current, OSError) and current.errno is not None:
            return f"[Errno {current.errno}] {current.strerror or ''}".strip()
        stack.extend(e for e in (current.__cause__, current.__context__) if e is not None)
        stack.extend(getattr(current, "exceptions", ()) or ())
    return ""


def _with_reason(exc: BaseException) -> str:
    reason = os_reason(exc)
    return f"{exc} ({reason})" if reason and reason not in str(exc) else str(exc)


def _on_local_network(host: str) -> bool:
    if host.endswith(".local"):
        return True
    try:
        ip = ipaddress.ip_address(host)
    except ValueError:
        return False
    return ip.is_private and not ip.is_loopback


def macos_local_network_denied(
    exc: BaseException,
    address: str,
    *,
    platform: str | None = None,
    signature: dict | None = None,
) -> str | None:
    """The explanation when macOS Local Network privacy refused a connection, else None.

    Since macOS 15 a background program (a launch agent, which is how
    ``install-daemon`` runs AgntSpace) needs Local Network access to open a
    connection to another computer on the network; without it the connection
    fails at once with EHOSTUNREACH. Answering connections from outside is not
    limited, so discovery and the code step can work while this computer's own
    call back fails. Measured 2026-11-21 on macOS 26.7.3: macOS matches the
    permission by the program's code-signing identifier, so Homebrew's
    unsigned Intel Python was refused although its "Python" switch was on.
    The sentence differs for that case, because the switch cannot fix it. The
    words are the node preflight's (``infra/macos_local_network.py``).
    """
    if (platform or sys.platform) != "darwin":
        return None
    host = urlsplit(address if "://" in address else f"//{address}").hostname or ""
    if not _on_local_network(host) or errno.EHOSTUNREACH not in _errnos(exc):
        return None
    from agntspace.infra import macos_local_network

    sig = signature if signature is not None else macos_local_network.signature_of_this_process()
    key = "pairing.unsigned" if sig.get("state") == "unsigned" else "pairing.refused"
    text = macos_local_network.message(key, host=host, python=sig.get("path") or "", name=sig.get("name") or "Python")
    return text or None


def ssl_context_for_ca(ca_pem: str) -> ssl.SSLContext:
    """A verify context trusting exactly the node's CA (plus nothing else).

    ``VERIFY_X509_STRICT`` is cleared. Python 3.13+ turns it on by default,
    and it refuses a chain through a CA with no Subject Key Identifier, which
    is every AgntSpace CA issued before 2026-11-21 (``infra/tls.py``). Issuing
    a new CA would change the fingerprint every paired device pinned, so the
    old CA stays and the client accepts it. Trust is unchanged: the context
    still trusts only this one CA, still checks the chain, the signature,
    the expiry and the host name. Only the RFC-conformance checks are off.
    """
    ctx = ssl.create_default_context(cadata=ca_pem)
    ctx.verify_flags &= ~ssl.VERIFY_X509_STRICT
    return ctx


def _default_client_factory(verify: Any):
    import httpx

    return httpx.AsyncClient(verify=verify, timeout=httpx.Timeout(20.0, connect=15.0))


def _detail_of(response: Any) -> str:
    try:
        body = response.json()
        if isinstance(body, dict) and isinstance(body.get("detail"), str) and body["detail"]:
            return body["detail"]
    except Exception:  # noqa: BLE001
        pass
    return str(getattr(response, "text", "") or "")[:400]


async def pair_with_node(
    link_or_code: str,
    *,
    node: str | None = None,
    fingerprint: str | None = None,
    label: str,
    device_kind: str = "cli",
    client_factory: Callable[[Any], Any] | None = None,
) -> PairOutcome:
    factory = client_factory or _default_client_factory
    try:
        link: PairLink = parse_pair_link(link_or_code)
    except ValueError as exc:
        raise PairRefused("bad_link", str(exc)) from None
    address = link.address or str(node or "").strip().rstrip("/")
    if not address:
        raise PairRefused("needs_node", "A bare code needs the node's address — the one shown beside the code (or the whole link).")
    expected = (str(fingerprint or "").strip() or link.fingerprint_prefix).replace(":", "").lower()
    if "://" not in address:
        address = ("https://" if expected else "http://") + address
    address = address.rstrip("/")
    device_label = str(label or "").strip() or device_kind

    ca_pem = ""
    presented = ""
    trusted_on_first_use = False
    verify: Any = True
    if address.startswith("https://"):
        try:
            async with factory(False) as client:  # the ONE unverified request
                reply = await client.get(f"{address}/api/access/ca.crt")
        except Exception as exc:  # noqa: BLE001
            denied = macos_local_network_denied(exc, address)
            if denied:
                raise PairRefused("ca_unreachable", denied, {"cause": "macos_local_network"}) from None
            raise PairRefused("ca_unreachable", f"Could not fetch the node's certificate authority from {address}/api/access/ca.crt: {_with_reason(exc)}. Is the address the one shown beside the code, and is that machine on a network this one can reach?") from None
        if reply.status_code != 200:
            raise PairRefused("ca_unreachable", f"{address} did not hand out its certificate authority (HTTP {reply.status_code}).", {"status": reply.status_code})
        from agntspace.infra.tls import fingerprint_sha256

        try:
            presented = fingerprint_sha256(reply.content)
        except Exception as exc:  # noqa: BLE001
            raise PairRefused("not_a_certificate", f"{address} did not answer with a certificate: {exc}") from None
        if expected:
            if not fingerprint_matches(presented, expected):
                raise PairRefused(
                    "ca_mismatch",
                    f"The certificate {address} presented does not match the fingerprint the pairing link carries. Nothing was sent and the code is still unused. Either something between this machine and the node answered in its place, or the address points at a different AgntSpace.",
                    {"presented": presented},
                )
        else:
            trusted_on_first_use = True
        ca_pem = reply.content.decode("utf-8", "replace") if isinstance(reply.content, (bytes, bytearray)) else str(reply.content)
        verify = ssl_context_for_ca(ca_pem)

    try:
        async with factory(verify) as client:
            reply = await client.post(f"{address}/api/access/pair", json={"code": link.code, "device_label": device_label, "device_kind": device_kind})
    except Exception as exc:  # noqa: BLE001
        denied = macos_local_network_denied(exc, address)
        if denied:
            raise PairRefused("unreachable", denied, {"cause": "macos_local_network"}) from None
        raise PairRefused("unreachable", f"Cannot reach {address}: {_with_reason(exc)}") from None
    if reply.status_code != 200:
        raise PairRefused("refused", _detail_of(reply), {"status": reply.status_code})
    try:
        data = reply.json()
    except Exception:  # noqa: BLE001
        raise PairRefused("no_token", f"{address} accepted the code but answered with something that is not JSON.") from None
    token = str(data.get("raw_token") or "").strip() if isinstance(data, dict) else ""
    if not token:
        raise PairRefused("no_token", f"{address} accepted the code but answered without a token — an AgntSpace older than device pairing? Update it and show a new code.")
    return PairOutcome(
        url=address,
        label=str(data.get("device_label") or device_label),
        scope=str(data.get("scope") or "full"),
        token_id=str(data.get("token_id") or ""),
        token=token,
        ca_pem=ca_pem,
        ca_fingerprint=presented,
        trusted_on_first_use=trusted_on_first_use,
    )
