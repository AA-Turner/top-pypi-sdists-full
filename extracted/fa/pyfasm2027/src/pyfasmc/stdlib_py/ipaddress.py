"""Pure-FASM compiled `ipaddress` stdlib module (IPv4 addresses and networks)."""

from __future__ import annotations


def _parse_octet(seg: str) -> int:
    if len(seg) == 0 or len(seg) > 3:
        raise ValueError("Invalid IPv4 octet")
    if len(seg) > 1 and seg[0] == "0":
        raise ValueError("Leading zeros are not permitted in IPv4 octets")
    val: int = 0
    i: int = 0
    while i < len(seg):
        d: int = "0123456789".find(seg[i])
        if d < 0:
            raise ValueError("Invalid digit in IPv4 octet")
        val = val * 10 + d
        i += 1
    if val < 0 or val > 255:
        raise ValueError("IPv4 octet out of range")
    return val


def _parse_ipv4_int(address: str) -> int:
    parts: list[str] = address.split(".")
    if len(parts) != 4:
        raise ValueError("IPv4 address must have exactly 4 octets")
    a: int = _parse_octet(parts[0])
    b: int = _parse_octet(parts[1])
    c: int = _parse_octet(parts[2])
    d: int = _parse_octet(parts[3])
    return (a << 24) | (b << 16) | (c << 8) | d


def _format_ipv4_int(val: int) -> str:
    a: int = (val >> 24) & 255
    b: int = (val >> 16) & 255
    c: int = (val >> 8) & 255
    d: int = val & 255
    return str(a) + "." + str(b) + "." + str(c) + "." + str(d)


def _parse_prefix(seg: str) -> int:
    if len(seg) == 0 or len(seg) > 2:
        raise ValueError("Invalid IPv4 prefix length")
    val: int = 0
    i: int = 0
    while i < len(seg):
        d: int = "0123456789".find(seg[i])
        if d < 0:
            raise ValueError("Invalid digit in IPv4 prefix length")
        val = val * 10 + d
        i += 1
    if val < 0 or val > 32:
        raise ValueError("IPv4 prefix length out of range")
    return val


def _prefix_mask(prefixlen: int) -> int:
    if prefixlen <= 0:
        return 0
    if prefixlen >= 32:
        return 4294967295
    return (4294967295 << (32 - prefixlen)) & 4294967295


class _BaseAddress:
    """Common base class for IPv4/IPv6 addresses."""

    _ip: int
    version: int
    max_prefixlen: int

    def __init__(self, version: int = 4, max_prefixlen: int = 32) -> None:
        self._ip = 0
        self.version = version
        self.max_prefixlen = max_prefixlen


class IPv4Address(_BaseAddress):
    """IPv4 address supporting validation, bit flags, and integer/string conversion."""

    def __init__(self, address: str) -> None:
        super().__init__(4, 32)
        self._ip = _parse_ipv4_int(address)

    def __str__(self) -> str:
        return _format_ipv4_int(self._ip)

    def __int__(self) -> int:
        return self._ip

    def __eq__(self, other: IPv4Address) -> bool:  # type: ignore[override]
        return self._ip == other._ip

    @property
    def packed(self) -> bytes:
        return bytes(
            [
                (self._ip >> 24) & 255,
                (self._ip >> 16) & 255,
                (self._ip >> 8) & 255,
                self._ip & 255,
            ]
        )

    @property
    def is_loopback(self) -> bool:
        return (self._ip & 4278190080) == 2130706432  # 127.0.0.0/8

    @property
    def is_private(self) -> bool:
        if (self._ip & 4278190080) == 167772160:  # 10.0.0.0/8
            return True
        if (self._ip & 4293918720) == 2886729728:  # 172.16.0.0/12
            return True
        if (self._ip & 4294901760) == 3232235520:  # 192.168.0.0/16
            return True
        if self.is_loopback:
            return True
        return (self._ip & 4294901760) == 2851995648  # 169.254.0.0/16

    @property
    def is_multicast(self) -> bool:
        return (self._ip & 4026531840) == 3758096384  # 224.0.0.0/4

    @property
    def is_unspecified(self) -> bool:
        return self._ip == 0

    @property
    def is_reserved(self) -> bool:
        return (self._ip & 4026531840) == 4026531840  # 240.0.0.0/4

    @property
    def is_global(self) -> bool:
        return (
            not self.is_private
            and not self.is_multicast
            and not self.is_reserved
            and not self.is_unspecified
        )


class IPv4Network:
    """IPv4 CIDR network supporting membership tests and mask/broadcast helpers."""

    _net: int
    prefixlen: int
    _mask: int
    version: int

    def __init__(self, address: str, strict: bool = True) -> None:
        slash: int = address.find("/")
        if slash >= 0:
            ip_part: str = address[:slash]
            self.prefixlen = _parse_prefix(address[slash + 1 :])
        else:
            ip_part = address
            self.prefixlen = 32
        raw_ip: int = _parse_ipv4_int(ip_part)
        self._mask = _prefix_mask(self.prefixlen)
        masked: int = raw_ip & self._mask
        if strict and masked != raw_ip:
            raise ValueError("IPv4 network has host bits set")
        self._net = masked
        self.version = 4

    @property
    def network_address(self) -> IPv4Address:
        return IPv4Address(_format_ipv4_int(self._net))

    @property
    def netmask(self) -> IPv4Address:
        return IPv4Address(_format_ipv4_int(self._mask))

    @property
    def broadcast_address(self) -> IPv4Address:
        inv: int = (~self._mask) & 4294967295
        return IPv4Address(_format_ipv4_int(self._net | inv))

    @property
    def num_addresses(self) -> int:
        return 1 << (32 - self.prefixlen)

    def contains(self, addr: IPv4Address) -> bool:
        return (addr._ip & self._mask) == self._net

    def __str__(self) -> str:
        return _format_ipv4_int(self._net) + "/" + str(self.prefixlen)


def ip_address(address: str) -> IPv4Address:
    return IPv4Address(address)


def ip_network(address: str, strict: bool = True) -> IPv4Network:
    return IPv4Network(address, strict)
