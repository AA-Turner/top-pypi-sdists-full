"""Pure-FASM compiled `socket` stdlib module (IPv4 TCP server sockets over OS syscalls)."""

from __future__ import annotations

from _pyfasmc_native import (
    bytes_from_list,
    os_getenv,
    tcp_accept,
    tcp_close,
    tcp_connect,
    tcp_listen,
    tcp_recv,
    tcp_recv_bytes,
    tcp_send,
    tcp_send_bytes,
)

AF_UNSPEC: int = 0
AF_INET: int = 2
AF_INET6: int = 23
SOCK_STREAM: int = 1
SOCK_DGRAM: int = 2
IPPROTO_IP: int = 0
IPPROTO_TCP: int = 6
IPPROTO_UDP: int = 17
IPPROTO_IPV6: int = 41
TCP_NODELAY: int = 1
SHUT_RDWR: int = 2
SOL_SOCKET: int = 65535
SO_REUSEADDR: int = 4


class socket:
    """IPv4 TCP server socket backed by Winsock2 (Win64) or raw POSIX syscalls (Linux64)."""

    family: int
    type: int
    fd: int
    bound_host: str
    bound_port: int
    _listening: bool

    def __init__(self, family: int = 2, type: int = 1, proto: int = 0) -> None:
        _p: int = proto
        self.family = family
        self.type = type
        self.fd = -1
        self.bound_host = ""
        self.bound_port = 0
        self._listening = False

    def setsockopt(self, level: int, optname: int, value: int) -> None:
        _lv: int = level
        _on: int = optname
        _v: int = value
        return

    def fileno(self) -> int:
        return self.fd

    def settimeout(self, value: float) -> None:
        _v: float = value
        return

    def bind(self, address: tuple[str, int]) -> None:
        self.bound_host = address[0]
        self.bound_port = address[1]

    def listen(self, backlog: int = 16) -> None:
        _bl: int = backlog
        fd: int = tcp_listen(self.bound_host, self.bound_port)
        if fd < 0:
            raise OSError("socket.listen failed")
        self.fd = fd
        self._listening = True

    def connect(self, address: tuple[str, int]) -> None:
        host: str = address[0]
        port: int = address[1]
        fd: int = tcp_connect(host, port)
        if fd < 0:
            raise OSError("socket.connect failed")
        self.fd = fd
        self.bound_host = host
        self.bound_port = port
        self._listening = False

    def connect_ex(self, address: tuple[str, int]) -> int:
        host: str = address[0]
        port: int = address[1]
        fd: int = tcp_connect(host, port)
        if fd < 0:
            return -1
        self.fd = fd
        self.bound_host = host
        self.bound_port = port
        self._listening = False
        return 0

    def accept(self) -> tuple[socket, tuple[str, int]]:
        if self.fd < 0 or not self._listening:
            raise OSError("socket is not listening")
        cfd: int = tcp_accept(self.fd)
        if cfd < 0:
            raise OSError("socket.accept failed")
        client: socket = socket(self.family, self.type, 0)
        client.fd = cfd
        return client, ("", 0)

    def recv_str(self, bufsize: int = 65536) -> str:
        if self.fd < 0:
            return ""
        return tcp_recv(self.fd, bufsize)

    def recv(self, bufsize: int = 65536) -> bytes:
        if self.fd < 0:
            return b""
        return tcp_recv_bytes(self.fd, bufsize)

    def send_str(self, data: str) -> int:
        if self.fd < 0:
            return -1
        return tcp_send(self.fd, data)

    def send(self, data: bytes) -> int:
        if self.fd < 0:
            return -1
        return tcp_send_bytes(self.fd, data)

    def sendall(self, data: bytes) -> None:
        sent: int = self.send(data)
        if sent < 0:
            raise OSError("socket.sendall failed")

    def close(self) -> None:
        if self.fd >= 0:
            tcp_close(self.fd)
            self.fd = -1
            self._listening = False


def create_connection(address: tuple[str, int], timeout_sec: float = 0.0) -> socket:
    """Open a TCP client connection matching `socket.create_connection`."""
    _t: float = timeout_sec
    sock: socket = socket(AF_INET, SOCK_STREAM, IPPROTO_TCP)
    sock.connect(address)
    return sock


def gethostname() -> str:
    """Return local hostname from environment (`COMPUTERNAME`/`HOSTNAME`)."""
    name: str = os_getenv("COMPUTERNAME", "")
    if len(name) == 0:
        name = os_getenv("HOSTNAME", "localhost")
    return name


class timeout:
    """Socket timeout exception marker matching `socket.timeout`."""

    msg: str

    def __init__(self, msg: str = "timed out") -> None:
        self.msg = msg


def _parse_ipv4_octets(ip_string: str) -> list[int]:
    parts: list[str] = ip_string.split(".")
    if len(parts) != 4:
        raise OSError("illegal IP address string passed to inet_pton")
    out: list[int] = []
    i: int = 0
    while i < 4:
        seg: str = parts[i]
        if len(seg) == 0 or len(seg) > 3:
            raise OSError("illegal IP address string passed to inet_pton")
        if len(seg) > 1 and seg[0] == "0":
            raise OSError("illegal IP address string passed to inet_pton")
        val: int = 0
        j: int = 0
        while j < len(seg):
            d: int = "0123456789".find(seg[j])
            if d < 0:
                raise OSError("illegal IP address string passed to inet_pton")
            val = val * 10 + d
            j += 1
        if val > 255:
            raise OSError("illegal IP address string passed to inet_pton")
        out.append(val)
        i += 1
    return out


def _hex_u16(val: int) -> str:
    if val == 0:
        return "0"
    digits: str = "0123456789abcdef"
    out: str = ""
    v: int = val & 65535
    while v > 0:
        out = digits[v & 15] + out
        v = v >> 4
    return out


def _parse_hex_u16(seg: str) -> int:
    if len(seg) == 0 or len(seg) > 4:
        raise OSError("illegal IP address string passed to inet_pton")
    digits: str = "0123456789abcdef"
    low: str = seg.lower()
    val: int = 0
    i: int = 0
    while i < len(low):
        d: int = digits.find(low[i])
        if d < 0:
            raise OSError("illegal IP address string passed to inet_pton")
        val = (val << 4) | d
        i += 1
    return val


def _parse_ipv6_side(side: str, allow_ipv4_tail: bool) -> list[int]:
    if len(side) == 0:
        return []
    parts: list[str] = side.split(":")
    out: list[int] = []
    n: int = len(parts)
    i: int = 0
    while i < n:
        seg: str = parts[i]
        if len(seg) == 0:
            raise OSError("illegal IP address string passed to inet_pton")
        if allow_ipv4_tail and i == n - 1 and "." in seg:
            octets: list[int] = _parse_ipv4_octets(seg)
            out.append((octets[0] << 8) | octets[1])
            out.append((octets[2] << 8) | octets[3])
        else:
            out.append(_parse_hex_u16(seg))
        i += 1
    return out


def inet_ntop(address_family: int, packed_ip: bytes) -> str:
    """Convert a packed IPv4/IPv6 address (RFC 4291 / RFC 5952) to text form."""
    if address_family == AF_INET:
        if len(packed_ip) != 4:
            raise ValueError("invalid length of packed IP address string")
        return (
            str(packed_ip[0])
            + "."
            + str(packed_ip[1])
            + "."
            + str(packed_ip[2])
            + "."
            + str(packed_ip[3])
        )
    if address_family != AF_INET6:
        raise ValueError("unknown address family")
    if len(packed_ip) != 16:
        raise ValueError("invalid length of packed IP address string")
    words: list[int] = []
    i: int = 0
    while i < 8:
        words.append((packed_ip[i * 2] << 8) | packed_ip[i * 2 + 1])
        i += 1
    # IPv4-mapped IPv6 address (::ffff:a.b.c.d)
    if (
        words[0] == 0
        and words[1] == 0
        and words[2] == 0
        and words[3] == 0
        and words[4] == 0
        and words[5] == 65535
    ):
        return (
            "::ffff:"
            + str(packed_ip[12])
            + "."
            + str(packed_ip[13])
            + "."
            + str(packed_ip[14])
            + "."
            + str(packed_ip[15])
        )
    # RFC 5952: compress the longest contiguous run of >=2 zero hextets (leftmost tie).
    best_start: int = -1
    best_len: int = 0
    cur_start: int = -1
    cur_len: int = 0
    i = 0
    while i < 8:
        if words[i] == 0:
            if cur_start < 0:
                cur_start = i
                cur_len = 1
            else:
                cur_len += 1
            if cur_len > best_len:
                best_start = cur_start
                best_len = cur_len
        else:
            cur_start = -1
            cur_len = 0
        i += 1
    if best_len < 2:
        best_start = -1
        best_len = 0
    parts: list[str] = []
    i = 0
    while i < 8:
        if i == best_start:
            parts.append("")
            if i == 0:
                parts.append("")
            i += best_len
            if i == 8:
                parts.append("")
            continue
        parts.append(_hex_u16(words[i]))
        i += 1
    return ":".join(parts)


def inet_pton(address_family: int, ip_string: str) -> bytes:
    """Convert an IPv4/IPv6 text address to packed network-byte-order bytes."""
    if address_family == AF_INET:
        octets: list[int] = _parse_ipv4_octets(ip_string)
        return bytes_from_list(octets)
    if address_family != AF_INET6:
        raise ValueError("unknown address family")
    if len(ip_string) < 2:
        raise OSError("illegal IP address string passed to inet_pton")
    dc: int = ip_string.find("::")
    words: list[int] = []
    if dc >= 0:
        if ip_string.find("::", dc + 2) >= 0:
            raise OSError("illegal IP address string passed to inet_pton")
        left_s: str = ip_string[:dc]
        right_s: str = ip_string[dc + 2 :]
        left_w: list[int] = _parse_ipv6_side(left_s, False)
        right_w: list[int] = _parse_ipv6_side(right_s, True)
        missing: int = 8 - len(left_w) - len(right_w)
        if missing < 1:
            raise OSError("illegal IP address string passed to inet_pton")
        k: int = 0
        while k < len(left_w):
            words.append(left_w[k])
            k += 1
        k = 0
        while k < missing:
            words.append(0)
            k += 1
        k = 0
        while k < len(right_w):
            words.append(right_w[k])
            k += 1
    else:
        words = _parse_ipv6_side(ip_string, True)
        if len(words) != 8:
            raise OSError("illegal IP address string passed to inet_pton")
    out: list[int] = []
    w_idx: int = 0
    while w_idx < 8:
        w: int = words[w_idx]
        out.append((w >> 8) & 255)
        out.append(w & 255)
        w_idx += 1
    return bytes_from_list(out)


def inet_aton(ip_string: str) -> bytes:
    """Convert a dotted-quad IPv4 string to 4 packed network-byte-order bytes."""
    return inet_pton(AF_INET, ip_string)


def inet_ntoa(packed_ip: bytes) -> str:
    """Convert 4 packed network-byte-order bytes to a dotted-quad IPv4 string."""
    return inet_ntop(AF_INET, packed_ip)


def getaddrinfo(
    host: str,
    port: int = 0,
    family: int = 0,
    type_: int = 0,
) -> list[tuple[int, int, int, str, tuple[str, int]]]:
    """Resolve `localhost` and numeric IPv4/IPv6 literals to `getaddrinfo` tuples."""
    sock_t: int = type_ if type_ != 0 else SOCK_STREAM
    proto: int = IPPROTO_UDP if sock_t == SOCK_DGRAM else IPPROTO_TCP
    out: list[tuple[int, int, int, str, tuple[str, int]]] = []
    if host == "localhost":
        if family in (AF_UNSPEC, AF_INET):
            out.append((AF_INET, sock_t, proto, "", ("127.0.0.1", port)))
        if family in (AF_UNSPEC, AF_INET6):
            out.append((AF_INET6, sock_t, proto, "", ("::1", port)))
        return out
    if family in (AF_UNSPEC, AF_INET):
        try:
            _v4: bytes = inet_pton(AF_INET, host)
            _l4: int = len(_v4)
            out.append((AF_INET, sock_t, proto, "", (host, port)))
            return out
        except OSError:
            pass
    if family in (AF_UNSPEC, AF_INET6):
        try:
            _v6: bytes = inet_pton(AF_INET6, host)
            _l6: int = len(_v6)
            out.append((AF_INET6, sock_t, proto, "", (host, port)))
            return out
        except OSError:
            pass
    return out


def gethostbyname(hostname: str) -> str:
    """Resolve `localhost` or numeric IPv4 literal via `getaddrinfo` (raises OSError otherwise)."""
    infos: list[tuple[int, int, int, str, tuple[str, int]]] = getaddrinfo(hostname, 0, AF_INET)
    if len(infos) == 0:
        raise OSError("Name resolution unavailable offline: " + hostname)
    return infos[0][4][0]
