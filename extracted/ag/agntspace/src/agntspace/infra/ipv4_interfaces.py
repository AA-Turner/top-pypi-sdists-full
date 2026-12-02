"""This computer's IPv4 addresses with their netmasks, from the operating system.

Python's standard library can list a host's addresses but not their masks, and
without the mask a network's broadcast address is a guess. The guess "/24" was
wrong on the owner's mesh Wi-Fi (a /22, 2026-11-21): the hub sent its nearby
query to 192.168.68.255, an ordinary host address there, and the Mac never
heard it, while the real broadcast address 192.168.71.255 reached it at once.

Two explicit branches, no dependency:

* Windows: ``GetIpAddrTable`` (iphlpapi) returns every address with its mask.
* macOS and Linux: ``getifaddrs`` (libc) returns every interface's addresses
  and masks. The ``sockaddr`` layout differs: BSD starts with a one-byte length
  and a one-byte family, Linux with a two-byte family. The IPv4 address sits at
  offset 4 in both.

Loopback, down and disconnected interfaces are left out. Any failure returns an
empty list, and callers fall back to what they did without masks.
"""

from __future__ import annotations

import ctypes
import ctypes.util
import logging
import socket
import struct
import sys

logger = logging.getLogger(__name__)

_AF_INET = 2
_IFF_UP = 0x1
_IFF_LOOPBACK = 0x8
_MIB_IPADDR_DISCONNECTED = 0x0008
_MIB_IPADDR_DELETED = 0x0040
_ERROR_INSUFFICIENT_BUFFER = 122


def ipv4_interfaces() -> list[tuple[str, str]]:
    """``(address, netmask)`` for every up, non-loopback IPv4 address on this computer."""
    try:
        if sys.platform == "win32":
            return _windows()
        if sys.platform == "darwin" or sys.platform.startswith(("linux", "freebsd")):
            return _getifaddrs()
    except (OSError, AttributeError, ValueError, struct.error) as exc:
        logger.debug("could not read the IPv4 netmasks: %s", exc)
        return []
    return []


def _windows() -> list[tuple[str, str]]:
    from ctypes import wintypes

    class MIB_IPADDRROW(ctypes.Structure):  # noqa: N801 — the Windows name
        _fields_ = [
            ("dwAddr", wintypes.DWORD),
            ("dwIndex", wintypes.DWORD),
            ("dwMask", wintypes.DWORD),
            ("dwBCastAddr", wintypes.DWORD),
            ("dwReasmSize", wintypes.DWORD),
            ("unused1", wintypes.USHORT),
            ("wType", wintypes.USHORT),
        ]

    get_table = ctypes.windll.iphlpapi.GetIpAddrTable  # type: ignore[attr-defined]
    size = wintypes.ULONG(0)
    result = get_table(None, ctypes.byref(size), False)
    if result != _ERROR_INSUFFICIENT_BUFFER or not size.value:
        raise OSError(f"GetIpAddrTable size query returned {result}")
    buf = ctypes.create_string_buffer(size.value)
    result = get_table(buf, ctypes.byref(size), False)
    if result != 0:
        raise OSError(f"GetIpAddrTable returned {result}")
    count = wintypes.DWORD.from_buffer(buf).value
    rows = (MIB_IPADDRROW * count).from_buffer(buf, ctypes.sizeof(wintypes.DWORD))
    found: list[tuple[str, str]] = []
    for row in rows:
        if row.wType & (_MIB_IPADDR_DISCONNECTED | _MIB_IPADDR_DELETED):
            continue
        # Both values are stored in network byte order; "=I" keeps the bytes as they are.
        address = socket.inet_ntoa(struct.pack("=I", row.dwAddr))
        mask = socket.inet_ntoa(struct.pack("=I", row.dwMask))
        if address.startswith("127.") or address == "0.0.0.0":
            continue
        found.append((address, mask))
    return found


def _getifaddrs() -> list[tuple[str, str]]:
    class Ifaddrs(ctypes.Structure):
        pass

    Ifaddrs._fields_ = [
        ("ifa_next", ctypes.POINTER(Ifaddrs)),
        ("ifa_name", ctypes.c_char_p),
        ("ifa_flags", ctypes.c_uint),
        ("ifa_addr", ctypes.c_void_p),
        ("ifa_netmask", ctypes.c_void_p),
        ("ifa_ifu", ctypes.c_void_p),
        ("ifa_data", ctypes.c_void_p),
    ]

    libc = ctypes.CDLL(ctypes.util.find_library("c"), use_errno=True)
    libc.getifaddrs.argtypes = [ctypes.POINTER(ctypes.POINTER(Ifaddrs))]
    libc.getifaddrs.restype = ctypes.c_int
    libc.freeifaddrs.argtypes = [ctypes.POINTER(Ifaddrs)]
    libc.freeifaddrs.restype = None

    head = ctypes.POINTER(Ifaddrs)()
    if libc.getifaddrs(ctypes.byref(head)) != 0:
        raise OSError(ctypes.get_errno(), "getifaddrs failed")
    found: list[tuple[str, str]] = []
    try:
        node = head
        while node:
            entry = node.contents
            flags = entry.ifa_flags
            if entry.ifa_addr and entry.ifa_netmask and flags & _IFF_UP and not flags & _IFF_LOOPBACK:
                address = _sockaddr_ipv4(entry.ifa_addr, require_family=True)
                mask = _sockaddr_ipv4(entry.ifa_netmask, require_family=False)
                if address and mask:
                    found.append((address, mask))
            node = entry.ifa_next
    finally:
        libc.freeifaddrs(head)
    return found


def _sockaddr_ipv4(pointer: int, *, require_family: bool) -> str | None:
    """The IPv4 address in a ``sockaddr``, or None when it is not an IPv4 one.

    A BSD netmask ``sockaddr`` may be shortened (its length byte below 8, the
    family left at 0), so for a mask only the bytes inside its length are read
    and the rest count as zero.
    """
    raw = ctypes.string_at(pointer, 8)
    return sockaddr_ipv4_bytes(raw, bsd=not sys.platform.startswith("linux"), require_family=require_family)


def sockaddr_ipv4_bytes(raw: bytes, *, bsd: bool, require_family: bool) -> str | None:
    """Decode the first 8 bytes of a ``sockaddr`` (split out so both layouts can be tested anywhere)."""
    if len(raw) < 8:
        return None
    if bsd:
        length, family = raw[0], raw[1]
        if require_family and family != _AF_INET:
            return None
        body = raw[4:max(4, min(8, length))] if length else raw[4:8]
        body = body.ljust(4, b"\x00")
    else:
        family = int.from_bytes(raw[0:2], sys.byteorder)
        if require_family and family != _AF_INET:
            return None
        body = raw[4:8]
    return socket.inet_ntoa(body)
