"""A connection the hub opens to a nearby machine, carrying the machine's calls.

Why (tasks/plan-machine-hub-dials.md, measured 2026-11-22): on macOS 26.7.3 a
background program without a code signature may not open connections to
other computers on the local network, but it may accept them and answer. So
for a machine joined through Nearby the HUB opens the connection, and the
machine sends its usual calls (hello, poll, output, finish) over it. The
conversation is unchanged; only the socket is turned around.

Pieces:

- **Identity** — each side has a self-signed certificate made once
  (``ChannelIdentity``); the key lives in the encrypted credential store
  (Rule 7). The two certificates are exchanged during Nearby pairing, inside
  the messages sealed by the code both people compared, and each side pins
  the other's by SHA-256 fingerprint. Nothing else can open or answer a
  channel.
- **Frames** — 4-byte big-endian length, then UTF-8 JSON. ``req`` (machine →
  hub: ``id``, ``path``, ``token``, ``body``), ``res`` (hub → machine: ``id``,
  ``status``, ``body``), ``ping`` / ``pong``.
- **Machine side** — ``MachineChannelServer`` listens, accepts only the hub's
  certificate, and hands out a ``ChannelClient`` with the ``post`` interface
  ``MachineAgent`` already uses for HTTPS. A request whose connection drops is
  sent again, with the same id, on the next connection.
- **Hub side** — ``HubChannelLink`` (one connection) answers requests through
  ``machines/agent_api.handle``, the same code the HTTPS routes call, and
  remembers answers by request id so a resent request is answered once.
  ``ChannelDialler`` keeps one link per channel machine open, reconnects with
  back-off, and finds a machine again by its install id when its address
  changes.
"""

from __future__ import annotations

import asyncio
import collections
import contextlib
import datetime as _dt
import hashlib
import json
import logging
import os
import ssl
import struct
import tempfile
import time
import uuid
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Any
from urllib.parse import urlsplit

log = logging.getLogger(__name__)

CHANNEL_VERSION = 1
DEFAULT_PORT = 48732  # arch:deterministic — next to the discovery port; fixed so it survives restarts without rediscovery
MAX_FRAME = 4 * 1024 * 1024  # arch:deterministic — protocol bound; output posts are ≤ 1 MB of text
PING_SECONDS = 15.0  # arch:deterministic — hub keep-alive interval
IDLE_SECONDS = 50.0  # arch:deterministic — a side that hears nothing this long drops the connection
HANDSHAKE_SECONDS = 15.0  # arch:deterministic — TLS + first-frame bound
RESPONSE_CACHE = 512  # arch:deterministic — answers kept per machine for resent requests
REFUSALS_PER_MINUTE = 10  # arch:deterministic — handshake refusals from one address before it is ignored for a minute
_HUB_CREDENTIAL = "machine-channel:hub"
_MACHINE_CREDENTIAL = "machine-channel:machine"
_AGENT_PREFIX = "/api/machine-agent/"


class ChannelError(Exception):
    """A channel could not be set up or used; the message says why.

    ``code`` is the reason the Machines page explains through the failure
    catalog (``machine_channel:<code>``): ``unreachable``, ``certificate``,
    ``closed``, or ``error``."""

    def __init__(self, message: str, code: str = "error") -> None:
        super().__init__(message)
        self.code = code


class ConnectionLost(ChannelError):
    """The connection closed before the answer arrived."""


# ── identity ─────────────────────────────────────────────────────────


def fingerprint(cert_pem: str | bytes) -> str:
    """SHA-256 over the certificate's DER, upper-case hex pairs with colons."""
    from cryptography import x509
    from cryptography.hazmat.primitives import serialization

    data = cert_pem.encode("ascii") if isinstance(cert_pem, str) else cert_pem
    der = x509.load_pem_x509_certificate(data).public_bytes(serialization.Encoding.DER)
    return _fp_of_der(der)


def _fp_of_der(der: bytes) -> str:
    digest = hashlib.sha256(der).hexdigest().upper()
    return ":".join(digest[i : i + 2] for i in range(0, len(digest), 2))


@dataclass(frozen=True)
class ChannelIdentity:
    cert_pem: str
    key_pem: str

    @property
    def fingerprint(self) -> str:
        return fingerprint(self.cert_pem)

    @classmethod
    def generate(cls, name: str) -> ChannelIdentity:
        from cryptography import x509
        from cryptography.hazmat.primitives import hashes, serialization
        from cryptography.hazmat.primitives.asymmetric import ec
        from cryptography.x509.oid import NameOID

        key = ec.generate_private_key(ec.SECP256R1())
        subject = x509.Name([
            x509.NameAttribute(NameOID.COMMON_NAME, (name or "agntspace")[:60]),
            x509.NameAttribute(NameOID.ORGANIZATION_NAME, "AgntSpace machine channel"),
        ])
        now = _dt.datetime.now(_dt.UTC)
        cert = (
            x509.CertificateBuilder()
            .subject_name(subject)
            .issuer_name(subject)
            .public_key(key.public_key())
            .serial_number(x509.random_serial_number())
            .not_valid_before(now - _dt.timedelta(minutes=5))
            .not_valid_after(now + _dt.timedelta(days=3650))
            # Self-signed and pinned by fingerprint: it is its own trust anchor,
            # so it carries the CA flag and key identifiers that OpenSSL and
            # Python 3.13's strict verification expect of an anchor.
            .add_extension(x509.BasicConstraints(ca=True, path_length=0), critical=True)
            .add_extension(x509.SubjectKeyIdentifier.from_public_key(key.public_key()), critical=False)
            .add_extension(x509.AuthorityKeyIdentifier.from_issuer_public_key(key.public_key()), critical=False)
            .add_extension(
                x509.KeyUsage(digital_signature=True, key_cert_sign=True, crl_sign=False, content_commitment=False,
                              key_encipherment=False, data_encipherment=False, key_agreement=True,
                              encipher_only=False, decipher_only=False),
                critical=True,
            )
            .add_extension(x509.ExtendedKeyUsage([x509.ObjectIdentifier("1.3.6.1.5.5.7.3.1"),
                                                  x509.ObjectIdentifier("1.3.6.1.5.5.7.3.2")]), critical=False)
            .sign(key, hashes.SHA256())
        )
        return cls(
            cert_pem=cert.public_bytes(serialization.Encoding.PEM).decode("ascii"),
            key_pem=key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                                      serialization.NoEncryption()).decode("ascii"),
        )


def _load_or_create(service: str, name: str, store: Any = None) -> ChannelIdentity:
    if store is None:
        from agntspace.infra.credentials import CredentialStore

        store = CredentialStore.default()
    rec = store.get(service) or {}
    if rec.get("cert_pem") and rec.get("key_pem"):
        return ChannelIdentity(str(rec["cert_pem"]), str(rec["key_pem"]))
    ident = ChannelIdentity.generate(name)
    store.set(service, {"cert_pem": ident.cert_pem, "key_pem": ident.key_pem})
    return ident


def hub_identity(name: str = "agntspace hub", store: Any = None) -> ChannelIdentity:
    return _load_or_create(_HUB_CREDENTIAL, name, store)


def machine_identity(name: str = "agntspace machine", store: Any = None) -> ChannelIdentity:
    return _load_or_create(_MACHINE_CREDENTIAL, name, store)


def forget_machine_identity(store: Any = None) -> None:
    if store is None:
        from agntspace.infra.credentials import CredentialStore

        store = CredentialStore.default()
    with contextlib.suppress(Exception):
        store.delete(_MACHINE_CREDENTIAL)


def _load_chain(ctx: ssl.SSLContext, ident: ChannelIdentity) -> None:
    """``load_cert_chain`` reads files, so the decrypted key exists on disk only
    for the instant it takes to load it, owner-readable, then it is removed."""
    fd, path = tempfile.mkstemp(prefix="agnt-ch-", suffix=".pem")
    try:
        with os.fdopen(fd, "w", encoding="ascii") as fh:
            fh.write(ident.key_pem)
            fh.write(ident.cert_pem)
        with contextlib.suppress(OSError):
            os.chmod(path, 0o600)
        ctx.load_cert_chain(path)
    finally:
        with contextlib.suppress(OSError):
            os.unlink(path)


def _context(server: bool, ident: ChannelIdentity, peer_cert_pem: str) -> ssl.SSLContext:
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER if server else ssl.PROTOCOL_TLS_CLIENT)
    ctx.minimum_version = ssl.TLSVersion.TLSv1_2
    if not server:
        ctx.check_hostname = False  # the peer is identified by its pinned certificate, not a name
    ctx.verify_mode = ssl.CERT_REQUIRED
    ctx.load_verify_locations(cadata=peer_cert_pem)
    _load_chain(ctx, ident)
    return ctx


def server_context(ident: ChannelIdentity, hub_cert_pem: str) -> ssl.SSLContext:
    """The machine's listener: presents the machine's certificate, requires the hub's."""
    return _context(True, ident, hub_cert_pem)


def client_context(ident: ChannelIdentity, machine_cert_pem: str) -> ssl.SSLContext:
    """The hub's dialler: presents the hub's certificate, requires the machine's."""
    return _context(False, ident, machine_cert_pem)


def peer_fingerprint(writer: asyncio.StreamWriter) -> str:
    sslobj = writer.get_extra_info("ssl_object")
    der = sslobj.getpeercert(binary_form=True) if sslobj is not None else None
    return _fp_of_der(der) if der else ""


# ── frames ───────────────────────────────────────────────────────────


async def write_frame(writer: asyncio.StreamWriter, message: dict[str, Any], lock: asyncio.Lock | None = None) -> None:
    data = json.dumps(message, separators=(",", ":")).encode("utf-8")
    if len(data) > MAX_FRAME:
        raise ChannelError(f"message too large ({len(data)} bytes)")
    if lock is None:
        writer.write(struct.pack(">I", len(data)) + data)
        await writer.drain()
        return
    async with lock:
        writer.write(struct.pack(">I", len(data)) + data)
        await writer.drain()


async def read_frame(reader: asyncio.StreamReader, timeout: float | None = None) -> dict[str, Any]:
    async def _read() -> dict[str, Any]:
        head = await reader.readexactly(4)
        (size,) = struct.unpack(">I", head)
        if size > MAX_FRAME:
            raise ChannelError(f"frame too large ({size} bytes)")
        message = json.loads((await reader.readexactly(size)).decode("utf-8"))
        if not isinstance(message, dict):
            raise ChannelError("frame is not an object")
        return message

    return await (asyncio.wait_for(_read(), timeout) if timeout else _read())


async def _close(writer: asyncio.StreamWriter) -> None:
    writer.close()
    with contextlib.suppress(Exception):
        await asyncio.wait_for(writer.wait_closed(), 2)


# ── machine side ─────────────────────────────────────────────────────


class _MachineConnection:
    def __init__(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        self.reader = reader
        self.writer = writer
        self.lock = asyncio.Lock()
        self.pending: dict[str, asyncio.Future[dict[str, Any]]] = {}
        self.closed = asyncio.Event()
        self.peer = str((writer.get_extra_info("peername") or ("?",))[0])

    def fail_pending(self) -> None:
        for fut in self.pending.values():
            if not fut.done():
                fut.set_exception(ConnectionLost("the hub's connection closed"))
        self.pending.clear()


class ChannelResponse:
    """What ``MachineAgent._post`` reads from an ``httpx`` response."""

    def __init__(self, status_code: int, body: Any) -> None:
        self.status_code = status_code
        self._body = body
        self.content = json.dumps(body).encode("utf-8") if body is not None else b""
        self.text = self.content.decode("utf-8")

    def json(self) -> Any:
        return self._body


class MachineChannelServer:
    """The machine's listener for its hub's connection.

    One connection is current at a time; a new one from the hub replaces it.
    ``on_event(action, details)`` reports connects, drops and refusals.
    """

    def __init__(self, *, identity: ChannelIdentity, hub_cert_pem: str, host: str = "0.0.0.0",  # noqa: S104 — the hub is on the local network
                 port: int = DEFAULT_PORT, on_event: Callable[[str, dict[str, Any]], None] | None = None) -> None:
        self.identity = identity
        self.hub_cert_pem = hub_cert_pem
        self.hub_fp = fingerprint(hub_cert_pem)
        self.host = host
        self.port = port
        self._on_event = on_event or (lambda *_a: None)
        self._ctx = server_context(identity, hub_cert_pem)
        self._server: asyncio.base_events.Server | None = None
        self._conn: _MachineConnection | None = None
        self._changed = asyncio.Event()
        self._refusals: dict[str, collections.deque[float]] = {}
        self.last_connected_at = 0.0

    @property
    def connected(self) -> bool:
        return self._conn is not None and not self._conn.closed.is_set()

    async def start(self) -> None:
        self._server = await asyncio.start_server(self._accept, self.host, self.port)
        self.port = self._server.sockets[0].getsockname()[1]

    async def stop(self) -> None:
        if self._server is not None:
            self._server.close()
            with contextlib.suppress(Exception):
                await self._server.wait_closed()
            self._server = None
        conn = self._conn
        if conn is not None:
            conn.closed.set()
            conn.fail_pending()
            await _close(conn.writer)

    def _limited(self, peer: str) -> bool:
        now = time.monotonic()
        recent = self._refusals.setdefault(peer, collections.deque())
        while recent and now - recent[0] > 60:
            recent.popleft()
        return len(recent) >= REFUSALS_PER_MINUTE

    def _refuse(self, peer: str, reason: str) -> None:
        self._refusals.setdefault(peer, collections.deque()).append(time.monotonic())
        log.warning("machine channel: refused a connection from %s (%s)", peer, reason)
        self._on_event("machine_channel_refused", {"peer": peer, "reason": reason})

    async def _accept(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        peer = str((writer.get_extra_info("peername") or ("?",))[0])
        if self._limited(peer):
            await _close(writer)
            return
        try:
            await asyncio.wait_for(writer.start_tls(self._ctx), HANDSHAKE_SECONDS)
        except (ssl.SSLError, OSError, TimeoutError, ConnectionError) as exc:
            self._refuse(peer, f"handshake: {exc.__class__.__name__}")
            await _close(writer)
            return
        if peer_fingerprint(writer) != self.hub_fp:
            self._refuse(peer, "not the hub's certificate")
            await _close(writer)
            return
        conn = _MachineConnection(reader, writer)
        old, self._conn = self._conn, conn
        if old is not None:
            old.closed.set()
            old.fail_pending()
            await _close(old.writer)
        self.last_connected_at = time.time()
        self._changed.set()
        self._changed = asyncio.Event()
        self._on_event("machine_channel_connected", {"peer": peer})
        try:
            await self._read_loop(conn)
        finally:
            conn.closed.set()
            conn.fail_pending()
            await _close(writer)
            if self._conn is conn:
                self._conn = None
                self._on_event("machine_channel_dropped", {"peer": peer})

    async def _read_loop(self, conn: _MachineConnection) -> None:
        while True:
            try:
                message = await read_frame(conn.reader, IDLE_SECONDS)
            except (TimeoutError, asyncio.IncompleteReadError, ConnectionError, OSError, ValueError, ChannelError):
                return
            kind = message.get("t")
            if kind == "ping":
                with contextlib.suppress(Exception):
                    await write_frame(conn.writer, {"t": "pong"}, conn.lock)
            elif kind == "res":
                fut = conn.pending.pop(str(message.get("id") or ""), None)
                if fut is not None and not fut.done():
                    fut.set_result(message)

    async def wait_connection(self, timeout: float) -> _MachineConnection:
        deadline = time.monotonic() + timeout
        while True:
            conn = self._conn
            if conn is not None and not conn.closed.is_set():
                return conn
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise ChannelError("the hub has not connected to this machine")
            changed = self._changed
            with contextlib.suppress(TimeoutError):
                await asyncio.wait_for(changed.wait(), min(remaining, 5.0))

    async def request(self, path: str, body: Any, token: str, *, wait: float = 90.0, total: float = 600.0) -> ChannelResponse:
        """Send one call and wait for its answer, re-sending it with the same id
        on the next connection if this one drops first."""
        rid = uuid.uuid4().hex
        message = {"t": "req", "id": rid, "path": path, "token": token, "body": body}
        deadline = time.monotonic() + total
        while True:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise ChannelError(f"no answer from the hub for {path} within {int(total)} s")
            conn = await self.wait_connection(min(wait, remaining))
            fut: asyncio.Future[dict[str, Any]] = asyncio.get_running_loop().create_future()
            conn.pending[rid] = fut
            try:
                await write_frame(conn.writer, message, conn.lock)
                reply = await asyncio.wait_for(fut, max(1.0, deadline - time.monotonic()))
            except (ConnectionLost, ConnectionError, OSError):
                conn.pending.pop(rid, None)
                continue
            except TimeoutError:
                conn.pending.pop(rid, None)
                raise ChannelError(f"no answer from the hub for {path} within {int(total)} s") from None
            return ChannelResponse(int(reply.get("status") or 500), reply.get("body"))

    def client(self) -> ChannelClient:
        return ChannelClient(self)


class ChannelClient:
    """Drop-in for the ``httpx.AsyncClient`` that ``MachineAgent`` uses."""

    def __init__(self, server: MachineChannelServer) -> None:
        self._server = server

    async def __aenter__(self) -> ChannelClient:
        return self

    async def __aexit__(self, *_exc: object) -> None:
        return None

    async def post(self, url: str, *, json: Any = None, headers: dict[str, str] | None = None) -> ChannelResponse:
        path = urlsplit(url).path
        if _AGENT_PREFIX not in path:
            raise ChannelError(f"not a machine call: {url}")
        path = path.split(_AGENT_PREFIX, 1)[1]
        auth = (headers or {}).get("Authorization", "")
        token = auth[7:] if auth.lower().startswith("bearer ") else ""
        return await self._server.request(path, json, token)


async def run_machine_over_channel(state: Any, token: str, *, info: dict[str, Any],
                                   still_joined: Callable[[], bool] | None = None,
                                   host: str = "0.0.0.0") -> None:  # noqa: S104 — the hub is on the local network
    """``agntspace machine run`` for a machine joined on a channel: listen for
    the hub, answer its locate query, and run the usual agent loop with the
    channel as its client."""
    from agntspace.machines import local
    from agntspace.machines.agent import MachineAgent
    from agntspace.machines.nearby import LocateResponder

    server = MachineChannelServer(identity=machine_identity(state.name), hub_cert_pem=state.hub_cert, host=host,
                                  port=int(state.channel_port or DEFAULT_PORT),
                                  on_event=lambda action, details: log.info("machine channel: %s %s", action, details))
    await server.start()
    responder = LocateResponder(state.install) if state.install else None
    if responder is not None:
        try:
            await responder.start()
        except OSError:
            log.warning("machine channel: cannot answer locate queries (port in use); the hub finds this machine only at its last address")
            responder = None
    agent = MachineAgent(hub_url=state.hub_url or "channel", token=token, info=info, work_dir=local.work_dir(),
                         runners_dir=local.runners_dir(), client_factory=server.client, still_joined=still_joined,
                         over_channel=True)
    try:
        await agent.run_forever()
    finally:
        if responder is not None:
            responder.stop()
        await server.stop()


# ── hub side ─────────────────────────────────────────────────────────


Handler = Callable[[str, str, Any], Awaitable[tuple[int, Any]]]
"""``(token, path, body) → (status, body)``; see ``make_handler``."""


def make_handler(svc: Any, access: Any, *, token_id: str) -> Handler:
    """Answer a machine's call through the same code the HTTPS routes use.
    The token must be valid AND be the token of the machine this link is
    for: a machine speaks only as itself."""
    from agntspace.machines import agent_api

    async def handle(token: str, path: str, body: Any) -> tuple[int, Any]:
        try:
            verified = await agent_api.token_id_for(access, token)
            if verified != token_id:
                raise agent_api.AgentApiError(403, "This connection belongs to another machine.")
            return 200, await agent_api.handle(svc, verified, path, body)
        except agent_api.AgentApiError as exc:
            return exc.status, {"detail": exc.detail}
        except Exception as exc:  # noqa: BLE001 — one failed call is answered, never fatal to the link
            log.exception("machine channel call %s failed", path)
            return 500, {"detail": f"The hub failed to handle {path}: {exc.__class__.__name__}"}

    return handle


class ResponseCache:
    """Answers by request id, so a request re-sent after a dropped connection is
    answered once (a poll that already handed out a job must not hand it out
    again, and output must not be appended twice)."""

    def __init__(self, size: int = RESPONSE_CACHE) -> None:
        self._size = size
        self._items: collections.OrderedDict[str, asyncio.Future[tuple[int, Any]]] = collections.OrderedDict()

    def get_or_start(self, rid: str, start: Callable[[], Awaitable[tuple[int, Any]]]) -> asyncio.Future[tuple[int, Any]]:
        fut = self._items.get(rid)
        if fut is None:
            fut = asyncio.ensure_future(start())
            self._items[rid] = fut
            while len(self._items) > self._size:
                self._items.popitem(last=False)
        return fut


class HubChannelLink:
    """One open connection from the hub to one machine."""

    def __init__(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter, handler: Handler, cache: ResponseCache) -> None:
        self.reader = reader
        self.writer = writer
        self._handler = handler
        self._cache = cache
        self._lock = asyncio.Lock()
        self._tasks: set[asyncio.Task[None]] = set()

    @classmethod
    async def open(cls, host: str, port: int, *, identity: ChannelIdentity, machine_cert_pem: str,
                   handler: Handler, cache: ResponseCache, timeout: float = HANDSHAKE_SECONDS) -> HubChannelLink:
        ctx = client_context(identity, machine_cert_pem)
        try:
            reader, writer = await asyncio.wait_for(asyncio.open_connection(host, port, ssl=ctx, server_hostname=None), timeout)
        except ssl.SSLError as exc:
            raise ChannelError(f"the machine at {host}:{port} did not present the certificate it joined with ({exc.reason or exc})",
                               "certificate") from None
        except (OSError, TimeoutError) as exc:
            raise ChannelError(f"cannot reach {host}:{port}: {exc or exc.__class__.__name__}", "unreachable") from None
        if peer_fingerprint(writer) != fingerprint(machine_cert_pem):
            await _close(writer)
            raise ChannelError(f"the machine at {host}:{port} did not present the certificate it joined with", "certificate")
        return cls(reader, writer, handler, cache)

    async def run(self) -> None:
        """Answer requests until the connection closes; pings keep it alive."""
        pinger = asyncio.create_task(self._ping())
        try:
            while True:
                try:
                    message = await read_frame(self.reader, IDLE_SECONDS)
                except (TimeoutError, asyncio.IncompleteReadError, ConnectionError, OSError, ValueError, ChannelError):
                    return
                if message.get("t") == "req":
                    task = asyncio.create_task(self._answer(message))
                    self._tasks.add(task)
                    task.add_done_callback(self._tasks.discard)
        finally:
            pinger.cancel()
            for task in list(self._tasks):
                task.cancel()
            await _close(self.writer)

    async def _ping(self) -> None:
        while True:
            await asyncio.sleep(PING_SECONDS)
            try:
                await write_frame(self.writer, {"t": "ping"}, self._lock)
            except Exception:  # noqa: BLE001 — the read loop sees the close
                return

    async def _answer(self, message: dict[str, Any]) -> None:
        rid = str(message.get("id") or "")
        path = str(message.get("path") or "")
        token = str(message.get("token") or "")
        body = message.get("body")
        if not rid:
            return
        fut = self._cache.get_or_start(rid, lambda: self._handler(token, path, body))
        status, reply = await asyncio.shield(fut)
        with contextlib.suppress(Exception):
            await write_frame(self.writer, {"t": "res", "id": rid, "status": status, "body": reply}, self._lock)

    async def close(self) -> None:
        await _close(self.writer)


_BACKOFF = (2, 5, 10, 30, 60)  # arch:deterministic — seconds between reconnect attempts to one machine


class ChannelDialler:
    """Keeps one connection open to every machine joined over a channel.

    ``endpoints()`` lists the machines (``token_id``, ``address``, ``port``,
    ``cert_pem``, ``install_id``); ``locate(install_id)`` returns the address a
    machine answers from now, or None; ``note(token_id, **fields)`` records
    connected / error / new address. All three are the machine service's.
    """

    def __init__(self, *, svc: Any, access: Any, identity: ChannelIdentity,
                 locate: Callable[[str], Awaitable[str | None]] | None = None,
                 scan_seconds: float = 5.0) -> None:
        self._svc = svc
        self._access = access
        self._identity = identity
        self._locate = locate
        self._scan = scan_seconds
        self._links: dict[str, HubChannelLink] = {}
        self._tasks: dict[str, asyncio.Task[None]] = {}
        self._caches: dict[str, ResponseCache] = {}
        self._stop = asyncio.Event()
        self._wake = asyncio.Event()
        self._runner: asyncio.Task[None] | None = None

    def connected(self, token_id: str) -> bool:
        return token_id in self._links

    def kick(self) -> None:
        """Look at the endpoints now (a machine just joined), not at the next scan."""
        self._wake.set()

    def start(self) -> None:
        if self._runner is None:
            self._runner = asyncio.create_task(self._run())

    async def stop(self) -> None:
        self._stop.set()
        self._wake.set()
        tasks = [t for t in (self._runner, *self._tasks.values()) if t is not None]
        for task in tasks:
            task.cancel()
        for task in tasks:
            with contextlib.suppress(BaseException):
                await task

    async def _run(self) -> None:
        while not self._stop.is_set():
            try:
                endpoints = await self._svc.channel_endpoints()
            except Exception:  # noqa: BLE001 — the database may be busy; try again next scan
                log.debug("machine channel: could not list endpoints", exc_info=True)
                endpoints = []
            wanted = {e["token_id"] for e in endpoints}
            for token_id, task in list(self._tasks.items()):
                if token_id not in wanted:
                    task.cancel()
                    self._tasks.pop(token_id, None)
            for endpoint in endpoints:
                task = self._tasks.get(endpoint["token_id"])
                if task is None or task.done():
                    self._tasks[endpoint["token_id"]] = asyncio.create_task(self._keep(endpoint["token_id"]))
            self._wake.clear()
            with contextlib.suppress(TimeoutError):
                await asyncio.wait_for(self._wake.wait(), self._scan)

    async def _endpoint(self, token_id: str) -> dict[str, Any] | None:
        for endpoint in await self._svc.channel_endpoints():
            if endpoint["token_id"] == token_id:
                return endpoint
        return None

    async def _keep(self, token_id: str) -> None:
        attempt = 0
        cache = self._caches.setdefault(token_id, ResponseCache())
        while not self._stop.is_set():
            endpoint = await self._endpoint(token_id)
            if endpoint is None:
                return
            handler = make_handler(self._svc, self._access, token_id=token_id)
            try:
                link = await HubChannelLink.open(endpoint["address"], int(endpoint["port"]), identity=self._identity,
                                                 machine_cert_pem=endpoint["cert_pem"], handler=handler, cache=cache)
            except ChannelError as exc:
                attempt += 1
                await self._svc.note_channel(token_id, error=str(exc), reason=exc.code)
                if attempt >= 2 and self._locate is not None and endpoint.get("install_id"):
                    moved = await self._locate(endpoint["install_id"])
                    if moved and moved != endpoint["address"]:
                        log.info("machine channel: %s moved to %s", endpoint["address"], moved)
                        await self._svc.note_channel(token_id, address=moved)
                        continue
                delay = _BACKOFF[min(attempt - 1, len(_BACKOFF) - 1)]
                with contextlib.suppress(TimeoutError):
                    await asyncio.wait_for(self._stop.wait(), delay)
                continue
            attempt = 0
            self._links[token_id] = link
            await self._svc.note_channel(token_id, connected=True)
            try:
                await link.run()
            finally:
                self._links.pop(token_id, None)
                await self._svc.note_channel(token_id, error="the connection closed", reason="closed")
