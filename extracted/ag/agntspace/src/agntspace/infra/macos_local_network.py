"""Can this Mac's AgntSpace reach other computers on its network? (2026-11-21)

macOS Local Network privacy decides, per program, whether a background
process may connect to other computers on the local network. The node
preflight, the pairing error and ``install-daemon`` all ask through this one
module, so all three describe the same thing in the same words. The wording
lives in ``_meta/node-preflight/config/preflight.yaml`` (Rule 12).

Measured on an Intel Mac, macOS 26.7.3, from a per-user launch agent (the
context ``install-daemon`` runs AgntSpace in):

- macOS keys its verdict on the connecting program's code-signing
  identifier. Homebrew's Intel Python is not signed at all, so its
  connections were refused although the user's "Python" switch in System
  Settings was on. An ad-hoc-signed copy of the same files connected.
- A refused connection fails at once (0-1 ms) with EHOSTUNREACH. The same
  address seen from an SSH session, where nothing is refused, times out.
- The default gateway and this computer's own address are exempt: both
  connect from the launch agent while everything else on the subnet is
  refused. A probe must therefore aim at some other address on the subnet.

Every function takes its system calls as parameters, so tests run on any
platform and none of them touches the network.
"""

from __future__ import annotations

import errno
import ipaddress
import logging
import os
import plistlib
import socket
import subprocess
import sys
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

from agntspace.infra.process_flags import no_window_kwargs

log = logging.getLogger(__name__)

__all__ = [
    "applies",
    "running_executable",
    "code_signature",
    "subnet_probe_target",
    "probe",
    "measure",
    "signature_of_this_process",
]

# The probe's mechanics. The strategy (port, how long to wait, how fast a
# refusal has to be) is read from the preflight YAML; these are only the
# fallbacks for a caller without it.
_DEFAULT_PORT = 9  # arch:deterministic — the TCP discard port; nothing is sent
_DEFAULT_TIMEOUT_S = 1.0  # arch:deterministic — fallback when the YAML is missing
_DEFAULT_REFUSED_WITHIN_MS = 200.0  # arch:deterministic — fallback when the YAML is missing

Runner = Callable[..., subprocess.CompletedProcess]


def applies(platform: str | None = None) -> bool:
    """Local Network privacy exists only on macOS."""
    return (platform or sys.platform) == "darwin"


def running_executable() -> str:
    """The binary this process actually runs, symlinks resolved.

    A venv's ``bin/python`` is a link to a launcher that execs the framework's
    ``Python.app``; macOS judges that final binary, so ``sys.executable`` is
    the wrong file to ask about.
    """
    if applies():
        try:
            import ctypes

            libc = ctypes.CDLL(None)
            size = ctypes.c_uint32(0)
            libc._NSGetExecutablePath(None, ctypes.byref(size))
            buf = ctypes.create_string_buffer(size.value)
            if libc._NSGetExecutablePath(buf, ctypes.byref(size)) == 0:
                return os.path.realpath(buf.value.decode("utf-8", "replace"))
        except (OSError, AttributeError, ValueError):
            log.debug("_NSGetExecutablePath unavailable", exc_info=True)
    return os.path.realpath(sys.executable)


def _bundle_name(executable: str) -> str:
    """The app name System Settings lists the program under (``CFBundleName``),
    or "" when the binary is not inside an app bundle."""
    path = Path(executable)
    if path.parent.name != "MacOS" or path.parent.parent.name != "Contents":
        return ""
    info = path.parent.parent / "Info.plist"
    try:
        with info.open("rb") as fh:
            data = plistlib.load(fh)
    except (OSError, plistlib.InvalidFileException, ValueError):
        return ""
    return str(data.get("CFBundleDisplayName") or data.get("CFBundleName") or "")


def code_signature(executable: str, *, run: Runner = subprocess.run) -> dict[str, Any]:
    """What ``codesign`` says about ``executable``.

    ``state`` is ``unsigned``, ``adhoc``, ``signed`` (an Apple or Developer ID
    certificate) or ``unknown`` when ``codesign`` could not be run.
    """
    result: dict[str, Any] = {
        "path": executable, "state": "unknown", "identifier": "", "team": "",
        "authority": "", "name": _bundle_name(executable),
    }
    try:
        done = run(
            ["/usr/bin/codesign", "-dv", "--verbose=2", executable],
            capture_output=True, text=True, timeout=10, **no_window_kwargs(),
        )
    except (OSError, subprocess.SubprocessError):
        log.debug("codesign could not run", exc_info=True)
        return result
    text = f"{done.stdout or ''}\n{done.stderr or ''}"
    if "not signed at all" in text:
        result["state"] = "unsigned"
        return result
    fields: dict[str, str] = {}
    authorities: list[str] = []
    for line in text.splitlines():
        key, sep, value = line.partition("=")
        if not sep:
            continue
        key, value = key.strip(), value.strip()
        if key == "Authority":
            authorities.append(value)
        else:
            fields.setdefault(key, value)
    if not fields.get("Identifier"):
        return result
    result["identifier"] = fields["Identifier"]
    team = fields.get("TeamIdentifier", "")
    result["team"] = "" if team == "not set" else team
    result["authority"] = authorities[0] if authorities else ""
    result["state"] = "adhoc" if fields.get("Signature") == "adhoc" or not authorities else "signed"
    if not result["name"]:
        result["name"] = result["identifier"]
    return result


def _default_route(run: Runner) -> tuple[str, str]:
    """(gateway, interface) of the default route, or ("", "")."""
    try:
        done = run(["/sbin/route", "-n", "get", "default"], capture_output=True, text=True, timeout=5, **no_window_kwargs())
    except (OSError, subprocess.SubprocessError):
        return "", ""
    gateway = interface = ""
    for line in (done.stdout or "").splitlines():
        key, _, value = line.strip().partition(":")
        if key == "gateway":
            gateway = value.strip()
        elif key == "interface":
            interface = value.strip()
    return gateway, interface


def _ipconfig(run: Runner, *args: str) -> str:
    try:
        done = run(["/usr/sbin/ipconfig", *args], capture_output=True, text=True, timeout=5, **no_window_kwargs())
    except (OSError, subprocess.SubprocessError):
        return ""
    return (done.stdout or "").strip()


def subnet_probe_target(*, run: Runner = subprocess.run) -> dict[str, Any]:
    """An address on this computer's subnet that is neither this computer nor
    the gateway, which macOS exempts. Empty ``host`` with a ``reason`` when the
    computer has no IPv4 network."""
    gateway, interface = _default_route(run)
    if not interface:
        return {"host": "", "reason": "no_network"}
    own = _ipconfig(run, "getifaddr", interface)
    mask = _ipconfig(run, "getoption", interface, "subnet_mask")
    try:
        network = ipaddress.ip_network(f"{own}/{mask}", strict=False)
    except ValueError:
        return {"host": "", "reason": "no_ipv4", "interface": interface}
    if network.version != 4 or network.num_addresses < 4:
        return {"host": "", "reason": "subnet_too_small", "interface": interface}
    skip = {own, gateway}
    last = int(network.broadcast_address)
    for offset in range(1, 5):
        candidate = str(ipaddress.IPv4Address(last - offset))
        if candidate not in skip:
            return {"host": candidate, "interface": interface, "own": own, "gateway": gateway, "network": str(network)}
    return {"host": "", "reason": "no_candidate", "interface": interface}


def probe(
    host: str,
    *,
    port: int = _DEFAULT_PORT,
    timeout_s: float = _DEFAULT_TIMEOUT_S,
    refused_within_ms: float = _DEFAULT_REFUSED_WITHIN_MS,
    connect: Callable[[str, int, float], None] | None = None,
    clock: Callable[[], float] = time.monotonic,
) -> dict[str, Any]:
    """One TCP connect to ``host``: ``refused`` only for an immediate
    EHOSTUNREACH, the signature of a Local Network refusal; ``allowed`` for a
    connection, a reset or a timeout (nothing stopped the packet leaving);
    ``unknown`` for anything else."""

    def _connect(h: str, p: int, t: float) -> None:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.settimeout(t)
            s.connect((h, p))

    started = clock()
    try:
        (connect or _connect)(host, port, timeout_s)
        outcome, code = "allowed", 0
    except TimeoutError:
        outcome, code = "allowed", 0
    except OSError as exc:
        code = exc.errno or 0
        elapsed = (clock() - started) * 1000
        if code == errno.EHOSTUNREACH and elapsed <= refused_within_ms:
            outcome = "refused"
        elif code in (errno.ECONNREFUSED, errno.ECONNRESET):
            outcome = "allowed"
        else:
            outcome = "unknown"
    elapsed_ms = round((clock() - started) * 1000, 1)
    return {"state": outcome, "host": host, "port": port, "errno": code, "elapsed_ms": elapsed_ms}


_signature_cache: dict[str, dict[str, Any]] = {}


def signature_of_this_process(*, run: Runner = subprocess.run) -> dict[str, Any]:
    """``code_signature`` of the running binary, asked once per process."""
    exe = running_executable()
    cached = _signature_cache.get(exe)
    if cached is None:
        cached = code_signature(exe, run=run)
        _signature_cache[exe] = cached
    return dict(cached)


def message(key: str, cfg: dict[str, Any] | None = None, **values: Any) -> str:
    """A sentence from the preflight YAML's ``local_network`` block, e.g.
    ``pairing.unsigned`` or ``install_unsigned``, filled with ``values``.
    "" when the YAML has no such entry: the engine never writes its own."""
    if cfg is None:
        from agntspace.infra.node_preflight import load_preflight_config

        cfg = load_preflight_config(None)
    node: Any = (cfg or {}).get("local_network") or {}
    for part in key.split("."):
        node = node.get(part) if isinstance(node, dict) else None
    if not isinstance(node, str) or not node:
        return ""

    class _Keep(dict):
        def __missing__(self, k: str) -> str:
            return "{" + k + "}"

    return node.format_map(_Keep(values))


def unsigned_python_note(*, platform: str | None = None, signature: dict[str, Any] | None = None) -> str:
    """The install-time note for an unsigned interpreter on macOS, else ""."""
    if not applies(platform):
        return ""
    sig = signature if signature is not None else signature_of_this_process()
    if sig.get("state") != "unsigned":
        return ""
    return message("install_unsigned", python=sig.get("path") or "")


def measure(
    cfg: dict[str, Any] | None = None,
    *,
    platform: str | None = None,
    run: Runner = subprocess.run,
    connect: Callable[[str, int, float], None] | None = None,
) -> dict[str, Any]:
    """The preflight block: does macOS let this process reach the network, and
    what is this process signed as. ``{"applies": False}`` off macOS."""
    if not applies(platform):
        return {"applies": False}
    opts = dict((cfg or {}).get("local_network") or {})
    signature = signature_of_this_process(run=run)
    target = subnet_probe_target(run=run)
    if not target.get("host"):
        return {"applies": True, "signature": signature, "target": target,
                "probe": {"state": "unknown", "reason": target.get("reason", "")}}
    result = probe(
        target["host"],
        port=int(opts.get("probe_port") or _DEFAULT_PORT),
        timeout_s=float(opts.get("timeout_seconds") or _DEFAULT_TIMEOUT_S),
        refused_within_ms=float(opts.get("refused_within_ms") or _DEFAULT_REFUSED_WITHIN_MS),
        connect=connect,
    )
    return {"applies": True, "signature": signature, "target": target, "probe": result}
