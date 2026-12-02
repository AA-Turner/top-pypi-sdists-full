"""Join a nearby machine with one click: discovery, a code both people compare,
and an encrypted hand-over of the ordinary join link.

Plan: tasks/plan-machine-nearby-join.md. No LLM, no new dependency.

**Discovery.** A machine that offers itself answers UDP queries on
``DISCOVERY_PORT`` on the local network. The hub broadcasts one query and
collects the answers for a moment. An answer carries only a display name, the
operating system, the protocol version and the TCP port of the pairing
listener. Nothing else about the machine or its user leaves it.

**Pairing (short authentication string).** Over one TCP connection, JSON
lines:

1. hub → machine ``hello``: ``commit = SHA-256(hub_pub || hub_nonce)`` and the
   hub's name;
2. machine → hub ``share``: ``machine_pub``, ``machine_nonce`` and a pairing id;
3. hub → machine ``reveal``: ``hub_pub``, ``hub_nonce``. The machine checks
   them against the commitment, so the hub could not choose them after seeing
   the machine's.

Both sides then hold the same X25519 secret and derive, from the secret and
the whole transcript, a 6-digit code and a 32-byte key. Both people see the
code. Someone relaying between the two computers ends up with two different
secrets and therefore two different codes, and gets one guess per attempt
(one in a million) because the hub committed first.

4. Only after the person at the hub confirms the match does the hub send
   ``finish``: the ordinary machine join link (``https://…/pair#code&fp=…``),
   sealed with AES-GCM under the derived key. The machine opens it only if the
   person at the machine allowed the same code, then joins exactly as
   ``agntspace machine join <link>`` does: the hub's certificate authority is
   checked against the fingerprint inside the link and pinned for every later
   connection, and the token it gets has the ``machine`` scope.

The pairing listener exists only while the machine offers itself, for at most
``OFFER_SECONDS``, accepts at most ``MAX_PENDING`` pending requests, and pauses
itself after ``MAX_DENIED`` refused or timed-out requests.
"""

from __future__ import annotations

import asyncio
import base64
import contextlib
import hashlib
import ipaddress
import json
import logging
import os
import platform
import secrets
import socket
import time
import uuid
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from typing import Any

from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric.x25519 import X25519PrivateKey, X25519PublicKey
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

log = logging.getLogger(__name__)

PROTOCOL = 1
DISCOVERY_PORT = 48731  # arch:deterministic — fixed so a hub can find offers without configuration
DISCOVERY_MAGIC = "agntspace-machine-discover"
OFFER_SECONDS = 600  # arch:deterministic — an offer ends by itself after 10 minutes
MAX_PENDING = 3
MAX_DENIED = 5
ALLOW_TIMEOUT_S = 120.0
_LINE_LIMIT = 16384


def install_id() -> str:
    """A stable id for this AgntSpace install on this computer.

    An offer puts it in its answer, so the hub can drop the answer from its own
    computer: a broadcast also reaches the computer that sends it, and an offer
    running here answered its own hub's query (2026-11-21, "it sees itself").
    Two installs on one computer (separate app homes) have different ids.
    """
    from agntspace.infra.config import app_home

    seed = f"{platform.node()}|{uuid.getnode()}|{app_home()}"
    return hashlib.sha256(seed.encode("utf-8")).hexdigest()[:16]


class PairingError(Exception):
    """A pairing step failed. ``code`` is stable for the page and the CLI."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


# ── crypto (pure, unit-tested) ──────────────────────────────────────────


def _b64(data: bytes) -> str:
    return base64.b64encode(data).decode("ascii")


def _unb64(text: Any, size: int | None = None) -> bytes:
    try:
        raw = base64.b64decode(str(text), validate=True)
    except Exception as exc:  # noqa: BLE001
        raise PairingError("bad_message", "A pairing message carried invalid data.") from exc
    if size is not None and len(raw) != size:
        raise PairingError("bad_message", "A pairing message carried a value of the wrong size.")
    return raw


def new_keypair() -> tuple[X25519PrivateKey, bytes]:
    key = X25519PrivateKey.generate()
    pub = key.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)
    return key, pub


def commitment(pub: bytes, nonce: bytes) -> bytes:
    return hashlib.sha256(b"agntspace-machine-commit|" + pub + nonce).digest()


def derive(private: X25519PrivateKey, peer_pub: bytes, transcript: bytes) -> tuple[str, bytes]:
    """The 6-digit code both people compare, and the key that seals the join link."""
    try:
        shared = private.exchange(X25519PublicKey.from_public_bytes(peer_pub))
    except Exception as exc:  # noqa: BLE001
        raise PairingError("bad_message", "The other computer sent an invalid key.") from exc
    if shared == bytes(32):
        raise PairingError("bad_message", "The other computer sent an invalid key.")
    okm = HKDF(algorithm=hashes.SHA256(), length=36, salt=hashlib.sha256(transcript).digest(),
               info=b"agntspace-machine-pairing-v1").derive(shared)
    code = f"{int.from_bytes(okm[:4], 'big') % 1_000_000:06d}"
    return code, okm[4:]


def transcript_of(commit: bytes, machine_pub: bytes, machine_nonce: bytes, hub_pub: bytes, hub_nonce: bytes) -> bytes:
    return b"|".join([b"agntspace-machine-v1", commit, machine_pub, machine_nonce, hub_pub, hub_nonce])


def seal(key: bytes, plaintext: str, pairing_id: str) -> dict[str, str]:
    nonce = os.urandom(12)
    box = AESGCM(key).encrypt(nonce, plaintext.encode("utf-8"), pairing_id.encode("utf-8"))
    return {"nonce": _b64(nonce), "box": _b64(box)}


def unseal(key: bytes, sealed: dict[str, Any], pairing_id: str) -> str:
    try:
        return AESGCM(key).decrypt(_unb64(sealed.get("nonce"), 12), _unb64(sealed.get("box")), pairing_id.encode("utf-8")).decode("utf-8")
    except PairingError:
        raise
    except Exception as exc:  # noqa: BLE001
        raise PairingError("bad_seal", "The join details could not be opened: the codes did not match.") from exc


def format_code(code: str) -> str:
    return f"{code[:3]} {code[3:]}"


# ── JSON lines over a stream ────────────────────────────────────────────


async def _send(writer: asyncio.StreamWriter, message: dict[str, Any]) -> None:
    writer.write(json.dumps(message, separators=(",", ":")).encode("utf-8") + b"\n")
    await writer.drain()


async def _recv(reader: asyncio.StreamReader, timeout: float) -> dict[str, Any]:
    try:
        line = await asyncio.wait_for(reader.readline(), timeout)
    except TimeoutError as exc:
        raise PairingError("timeout", "The other computer did not answer in time.") from exc
    if not line or len(line) > _LINE_LIMIT:
        raise PairingError("closed", "The other computer closed the pairing.")
    try:
        data = json.loads(line)
    except ValueError as exc:
        raise PairingError("bad_message", "The other computer sent something that is not a pairing message.") from exc
    if not isinstance(data, dict):
        raise PairingError("bad_message", "The other computer sent something that is not a pairing message.")
    if data.get("type") == "error":
        raise PairingError(str(data.get("code") or "refused"), str(data.get("message") or "The other computer refused."))
    return data


# ── the machine: offer, answer discovery, pair ──────────────────────────


def _channel_version() -> int:
    from agntspace.machines.channel import CHANNEL_VERSION

    return CHANNEL_VERSION


def _channel_join(sealed: str) -> dict[str, Any] | None:
    """The sealed finish is either a join link (text) or a channel join (JSON)."""
    if not sealed.lstrip().startswith("{"):
        return None
    try:
        data = json.loads(sealed)
    except ValueError:
        return None
    if isinstance(data, dict) and data.get("kind") == CHANNEL_JOIN and data.get("token") and data.get("hub_cert"):
        return data
    return None


@dataclass
class PendingPairing:
    pairing_id: str
    hub_name: str
    hub_address: str
    code: str
    key: bytes
    decided: asyncio.Event = field(default_factory=asyncio.Event)
    allowed: bool = False


Decide = Callable[[PendingPairing], Awaitable[bool]]
Join = Callable[[str], Awaitable[dict[str, Any]]]
JoinChannel = Callable[[dict[str, Any], str], Awaitable[dict[str, Any]]]
"""``(sealed channel join, hub address) → what to tell the hub``: the machine
stores the token and the hub's certificate and answers with its own
certificate and the port it listens on (``joining.join_hub_channel``)."""

CHANNEL_JOIN = "channel"


class MachineOffer:
    """While running, this computer can be found and joined by a hub nearby.

    ``decide`` asks the person at this computer to compare the code and allow
    (it returns their answer); ``join`` redeems the join link exactly as
    ``agntspace machine join`` does and returns what to tell the hub.
    ``join_channel``, when given, lets the hub join over a connection the
    HUB opens (machines/channel.py); the offer then says so in its advert and
    share, and a hub that understands it sends a channel join instead of a link.
    """

    def __init__(self, *, name: str, decide: Decide, join: Join, seconds: float = OFFER_SECONDS,
                 discovery_port: int = DISCOVERY_PORT, host: str = "0.0.0.0",  # noqa: S104 — the local network is the point
                 install: str | None = None, join_channel: JoinChannel | None = None) -> None:
        self.name = name[:60]
        self.install = install or install_id()
        self._decide = decide
        self._join = join
        self._join_channel = join_channel
        self.seconds = seconds
        self._discovery_port = discovery_port
        self._host = host
        self.pending: dict[str, PendingPairing] = {}
        self.denied = 0
        self.joined: dict[str, Any] | None = None
        self.port = 0
        self._server: asyncio.base_events.Server | None = None
        self._udp: asyncio.DatagramTransport | None = None
        self._done = asyncio.Event()
        self.ends_at = 0.0

    def advert(self) -> dict[str, Any]:
        return {"magic": DISCOVERY_MAGIC, "type": "offer", "protocol": PROTOCOL, "name": self.name,
                "os": f"{platform.system()} {platform.release()}".strip(), "port": self.port,
                "install": self.install, "ends_in": max(0, round(self.ends_at - time.monotonic())),
                **({"channel": _channel_version()} if self._join_channel is not None else {})}

    @property
    def paused(self) -> bool:
        return self.denied >= MAX_DENIED

    async def start(self) -> None:
        self._server = await asyncio.start_server(self._handle, self._host, 0)
        self.port = self._server.sockets[0].getsockname()[1]
        loop = asyncio.get_running_loop()
        offer = self

        class _Discovery(asyncio.DatagramProtocol):
            def connection_made(self, transport: asyncio.BaseTransport) -> None:
                self.transport = transport

            def datagram_received(self, data: bytes, addr: tuple[str, int]) -> None:
                try:
                    query = json.loads(data[:2048])
                except ValueError:
                    return
                if not isinstance(query, dict) or query.get("magic") != DISCOVERY_MAGIC or query.get("type") != "query":
                    return
                if offer.paused or offer.joined is not None:
                    return
                self.transport.sendto(json.dumps(offer.advert()).encode("utf-8"), addr)  # type: ignore[attr-defined]

        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        sock.bind((self._host, self._discovery_port))
        self._udp, _ = await loop.create_datagram_endpoint(_Discovery, sock=sock)
        self.ends_at = time.monotonic() + self.seconds

    async def serve(self) -> dict[str, Any] | None:
        """Offer until joined, paused or the time is up; returns the join result or None."""
        if self._server is None:
            await self.start()
        with contextlib.suppress(TimeoutError):
            await asyncio.wait_for(self._done.wait(), max(0.0, self.ends_at - time.monotonic()))
        await self.stop()
        return self.joined

    async def stop(self) -> None:
        if self._udp is not None:
            self._udp.close()
            self._udp = None
        if self._server is not None:
            self._server.close()
            with contextlib.suppress(Exception):
                await self._server.wait_closed()
            self._server = None

    def _refuse(self) -> None:
        self.denied += 1
        if self.paused:
            log.warning("machine offer paused after %d refused or timed-out requests", self.denied)
            self._done.set()

    async def _handle(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        peer = writer.get_extra_info("peername") or ("?", 0)
        try:
            await self._pair(reader, writer, str(peer[0]))
        except PairingError as exc:
            with contextlib.suppress(Exception):
                await _send(writer, {"type": "error", "code": exc.code, "message": str(exc)})
        except Exception:  # noqa: BLE001
            log.debug("pairing connection failed", exc_info=True)
        finally:
            writer.close()
            with contextlib.suppress(Exception):
                await writer.wait_closed()

    async def _pair(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter, peer: str) -> None:
        if self.paused or self.joined is not None:
            raise PairingError("not_offering", "This computer is no longer offering itself.")
        if len(self.pending) >= MAX_PENDING:
            raise PairingError("busy", "This computer already has requests waiting for an answer.")
        hello = await _recv(reader, 15)
        if hello.get("type") != "hello" or hello.get("protocol") != PROTOCOL:
            raise PairingError("protocol", "The hub speaks a different pairing version; update AgntSpace on both computers.")
        commit = _unb64(hello.get("commit"), 32)
        hub_name = str(hello.get("hub_name") or "a computer")[:60]
        key, machine_pub = new_keypair()
        machine_nonce = secrets.token_bytes(32)
        pairing_id = secrets.token_hex(8)
        await _send(writer, {"type": "share", "pairing_id": pairing_id, "machine_pub": _b64(machine_pub),
                             "machine_nonce": _b64(machine_nonce), "name": self.name, "install": self.install,
                             **({"channel": _channel_version()} if self._join_channel is not None else {})})
        reveal = await _recv(reader, 15)
        hub_pub = _unb64(reveal.get("hub_pub"), 32)
        hub_nonce = _unb64(reveal.get("hub_nonce"), 32)
        if reveal.get("type") != "reveal" or not secrets.compare_digest(commitment(hub_pub, hub_nonce), commit):
            self._refuse()
            raise PairingError("commitment", "The hub's key did not match what it committed to. Pairing stopped.")
        code, sealing_key = derive(key, hub_pub, transcript_of(commit, machine_pub, machine_nonce, hub_pub, hub_nonce))
        pending = PendingPairing(pairing_id, hub_name, peer, code, sealing_key)
        self.pending[pairing_id] = pending
        try:
            decision = asyncio.create_task(self._decide(pending))
            finish = await _recv(reader, ALLOW_TIMEOUT_S + 15)
            if finish.get("type") != "finish":
                raise PairingError("bad_message", "The hub sent an unexpected message.")
            try:
                allowed = await asyncio.wait_for(decision, ALLOW_TIMEOUT_S)
            except TimeoutError:
                allowed = False
            if not allowed:
                self._refuse()
                raise PairingError("denied", "The person at the machine did not allow it.")
            sealed = unseal(sealing_key, finish.get("sealed") or {}, pairing_id)
            channel_join = _channel_join(sealed)
            if channel_join is not None and self._join_channel is not None:
                result = await self._join_channel(channel_join, peer)
                # The certificate rides sealed: only the hub that showed the
                # code can learn which certificate to accept from this machine.
                answer = {k: v for k, v in result.items() if k in ("name", "machine_id", "channel_port", "install")}
                answer["sealed"] = seal(sealing_key, json.dumps({"channel_cert": result.get("channel_cert", "")}), pairing_id)
            else:
                result = await self._join(sealed)
                answer = {k: v for k, v in result.items() if k in ("name", "machine_id")}
            self.joined = result
            await _send(writer, {"type": "joined", **answer})
            self._done.set()
        finally:
            self.pending.pop(pairing_id, None)


# ── the hub: find offers, pair, hand over the link ──────────────────────


@dataclass
class NearbyMachine:
    id: str
    name: str
    os: str
    address: str
    port: int
    ends_in: int
    channel: bool = False
    """The offer announced a channel join: the hub opens every connection."""


def _usable(ip: ipaddress.IPv4Address) -> bool:
    return not (ip.is_loopback or ip.is_link_local or ip.is_multicast or ip.is_unspecified)


def discovery_targets(addresses: list[tuple[str, str | None]]) -> list[str]:
    """Where the hub sends its query, for this computer's ``(address, netmask)`` pairs.

    With a known mask, the query goes to that network's real broadcast address.
    Measured on the owner's mesh Wi-Fi (a /22, 2026-11-21): ``255.255.255.255``
    never reached the Mac, nor did ``192.168.68.255`` (the old /24 guess, an
    ordinary host address on a /22), while the real broadcast address
    ``192.168.71.255`` was answered at once.

    Without a mask (the operating system could not say), the broadcast address
    is unknown, so the query also goes to every host of the /24 around the
    address. That is the fallback only: each query to an empty address makes
    the router ask the whole network who has it, so a known mask never sweeps.
    """
    targets: set[str] = {"255.255.255.255"}
    for address, netmask in addresses:
        try:
            ip = ipaddress.IPv4Address(address)
        except ValueError:
            continue
        if not _usable(ip):
            continue
        net = None
        if netmask:
            with contextlib.suppress(ValueError):
                net = ipaddress.IPv4Network(f"{ip}/{netmask}", strict=False)
        if net is not None:
            if net.prefixlen < 31:
                targets.add(str(net.broadcast_address))
            continue
        guess = ipaddress.IPv4Network(f"{ip}/24", strict=False)
        targets.add(str(guess.broadcast_address))
        targets.update(str(h) for h in guess.hosts() if h != ip)
    return sorted(targets, key=lambda t: (t != "255.255.255.255", tuple(int(p) for p in t.split("."))))


def _local_addresses() -> list[tuple[str, str | None]]:
    """This computer's IPv4 addresses, with their netmasks from the operating system.

    The default-route and host-name lookups only add an address the interface
    list missed, so an address with a known mask is never downgraded to None.
    """
    from agntspace.infra.ipv4_interfaces import ipv4_interfaces

    found: dict[str, str | None] = dict(ipv4_interfaces())
    with contextlib.suppress(OSError):
        # The address on the network the default route uses; no packet is sent.
        found.setdefault(local_ipv4_for("192.0.2.1"), None)
    with contextlib.suppress(OSError):
        for info in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET):
            found.setdefault(str(info[4][0]), None)
    return list(found.items())


async def discover(*, wait: float = 1.5, port: int = DISCOVERY_PORT, targets: list[str] | None = None,
                   skip_install: str | None = None) -> list[NearbyMachine]:
    """Ask the local network for offers and collect the answers.

    An answer from an offer of this install (``skip_install``, by default
    ``install_id()``) is dropped: this computer is not nearby to itself.
    """
    loop = asyncio.get_running_loop()
    own = skip_install if skip_install is not None else install_id()
    found: dict[str, NearbyMachine] = {}

    class _Collect(asyncio.DatagramProtocol):
        def datagram_received(self, data: bytes, addr: tuple[str, int]) -> None:
            try:
                offer = json.loads(data[:2048])
            except ValueError:
                return
            if not isinstance(offer, dict) or offer.get("magic") != DISCOVERY_MAGIC or offer.get("type") != "offer":
                return
            if offer.get("protocol") != PROTOCOL or not isinstance(offer.get("port"), int):
                return
            if own and offer.get("install") == own:
                return
            mid = f"{addr[0]}:{offer['port']}"
            found[mid] = NearbyMachine(mid, str(offer.get("name") or addr[0])[:60], str(offer.get("os") or "")[:60],
                                       addr[0], int(offer["port"]), int(offer.get("ends_in") or 0),
                                       channel=isinstance(offer.get("channel"), int) and offer["channel"] >= 1)

    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
    sock.bind(("0.0.0.0", 0))  # noqa: S104
    transport, _ = await loop.create_datagram_endpoint(_Collect, sock=sock)
    try:
        query = json.dumps({"magic": DISCOVERY_MAGIC, "type": "query", "protocol": PROTOCOL}).encode("utf-8")
        to_ask = targets or discovery_targets(_local_addresses())
        for _ in range(2):
            for target in to_ask:
                with contextlib.suppress(OSError):
                    transport.sendto(query, (target, port))
            await asyncio.sleep(wait / 2)
    finally:
        transport.close()
    return sorted(found.values(), key=lambda m: m.name.lower())


# ── finding a joined machine again after its address changed ───────────
# A machine joined on a channel listens where the hub last saw it. When the
# network hands it another address (the owner's Mac moved from .57 to .73
# between two days, 2026-11-22), the hub asks the network for the install id
# the machine joined with, and the machine answers from its new address.


async def locate(install: str, *, wait: float = 1.5, port: int = DISCOVERY_PORT,
                 targets: list[str] | None = None) -> str | None:
    """The address a joined machine with this install id answers from, or None."""
    loop = asyncio.get_running_loop()
    found: list[str] = []

    class _Collect(asyncio.DatagramProtocol):
        def datagram_received(self, data: bytes, addr: tuple[str, int]) -> None:
            try:
                answer = json.loads(data[:2048])
            except ValueError:
                return
            if (isinstance(answer, dict) and answer.get("magic") == DISCOVERY_MAGIC and answer.get("type") == "located"
                    and answer.get("install") == install):
                found.append(addr[0])

    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
    sock.bind(("0.0.0.0", 0))  # noqa: S104
    transport, _ = await loop.create_datagram_endpoint(_Collect, sock=sock)
    try:
        query = json.dumps({"magic": DISCOVERY_MAGIC, "type": "locate", "protocol": PROTOCOL, "install": install}).encode("utf-8")
        for _ in range(2):
            for target in targets or discovery_targets(_local_addresses()):
                with contextlib.suppress(OSError):
                    transport.sendto(query, (target, port))
            await asyncio.sleep(wait / 2)
            if found:
                break
    finally:
        transport.close()
    return found[0] if found else None


class LocateResponder:
    """On a joined machine: answer the hub's ``locate`` query for this install."""

    def __init__(self, install: str, *, port: int = DISCOVERY_PORT, host: str = "0.0.0.0") -> None:  # noqa: S104
        self.install = install
        self._port = port
        self._host = host
        self._transport: asyncio.DatagramTransport | None = None

    async def start(self) -> None:
        loop = asyncio.get_running_loop()
        install = self.install

        class _Answer(asyncio.DatagramProtocol):
            def connection_made(self, transport: asyncio.BaseTransport) -> None:
                self.transport = transport

            def datagram_received(self, data: bytes, addr: tuple[str, int]) -> None:
                try:
                    query = json.loads(data[:2048])
                except ValueError:
                    return
                if (isinstance(query, dict) and query.get("magic") == DISCOVERY_MAGIC and query.get("type") == "locate"
                        and query.get("install") == install):
                    self.transport.sendto(json.dumps({"magic": DISCOVERY_MAGIC, "type": "located", "install": install}).encode("utf-8"), addr)  # type: ignore[attr-defined]

        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        sock.bind((self._host, self._port))
        self._transport, _ = await loop.create_datagram_endpoint(_Answer, sock=sock)

    def stop(self) -> None:
        if self._transport is not None:
            self._transport.close()
            self._transport = None


@dataclass
class HubPairing:
    """One pairing the hub started: the code to show, then ``finish`` once the person confirms."""

    machine: NearbyMachine
    pairing_id: str
    code: str
    key: bytes
    reader: asyncio.StreamReader
    writer: asyncio.StreamWriter
    started: float = field(default_factory=time.monotonic)
    channel: int = 0
    """The machine accepts a channel join (the hub opens every connection).
    Not covered by the code: a party on the path could only remove it, which
    falls back to the join link, never to anything less protected."""
    install: str = ""

    async def finish(self, link: str) -> dict[str, Any]:
        """Send the sealed join link and wait for the machine to join (or refuse)."""
        try:
            await _send(self.writer, {"type": "finish", "sealed": seal(self.key, link, self.pairing_id)})
            reply = await _recv(self.reader, ALLOW_TIMEOUT_S + 60)
            if reply.get("type") != "joined":
                raise PairingError("bad_message", "The machine answered something unexpected.")
            return reply
        finally:
            await self.close()

    async def finish_channel(self, *, token: str, hub_cert: str, hub_url: str, hub_name: str) -> dict[str, Any]:
        """Hand the machine its token and the hub's channel certificate, sealed
        by the compared code, and get back the certificate and port the hub
        will connect to. Raises when the machine refuses or answers wrongly."""
        payload = json.dumps({"kind": CHANNEL_JOIN, "token": token, "hub_cert": hub_cert, "hub_url": hub_url,
                              "hub_name": hub_name[:60]})
        reply = await self.finish(payload)
        try:
            inner = json.loads(unseal(self.key, reply.get("sealed") or {}, self.pairing_id))
        except (ValueError, PairingError):
            raise PairingError("bad_message", "The machine did not send its certificate.") from None
        cert = str(inner.get("channel_cert") or "") if isinstance(inner, dict) else ""
        port = reply.get("channel_port")
        if "BEGIN CERTIFICATE" not in cert or not isinstance(port, int) or not 1 <= port <= 65535:
            raise PairingError("bad_message", "The machine did not send its certificate and port.")
        return {**reply, "channel_cert": cert}

    async def close(self) -> None:
        self.writer.close()
        with contextlib.suppress(Exception):
            await self.writer.wait_closed()


async def start_pairing(machine: NearbyMachine, *, hub_name: str, timeout: float = 15) -> HubPairing:
    """Connect to an offer and agree on the code. Nothing is trusted or sent yet."""
    try:
        reader, writer = await asyncio.wait_for(asyncio.open_connection(machine.address, machine.port, limit=_LINE_LIMIT * 2), timeout)
    except (OSError, TimeoutError) as exc:
        raise PairingError("unreachable", f"Cannot reach {machine.name} at {machine.address}: {exc}") from exc
    try:
        key, hub_pub = new_keypair()
        hub_nonce = secrets.token_bytes(32)
        commit = commitment(hub_pub, hub_nonce)
        await _send(writer, {"type": "hello", "protocol": PROTOCOL, "commit": _b64(commit), "hub_name": hub_name[:60]})
        share = await _recv(reader, timeout)
        if share.get("type") != "share":
            raise PairingError("bad_message", "The machine answered something unexpected.")
        machine_pub = _unb64(share.get("machine_pub"), 32)
        machine_nonce = _unb64(share.get("machine_nonce"), 32)
        pairing_id = str(share.get("pairing_id") or "")[:32]
        await _send(writer, {"type": "reveal", "hub_pub": _b64(hub_pub), "hub_nonce": _b64(hub_nonce)})
        code, sealing_key = derive(key, machine_pub, transcript_of(commit, machine_pub, machine_nonce, hub_pub, hub_nonce))
    except BaseException:
        writer.close()
        raise
    channel = share.get("channel")
    return HubPairing(machine, pairing_id, code, sealing_key, reader, writer,
                      channel=channel if isinstance(channel, int) else 0, install=str(share.get("install") or "")[:64])


def local_ipv4_for(peer: str) -> str:
    """This computer's address on the network that reaches ``peer`` (no packet is sent)."""
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        sock.connect((peer, 9))
        return sock.getsockname()[0]
    finally:
        sock.close()
