"""Pure-FASM compiled RFC 959 `ftplib` client over native `tcp_connect` / binary TCP I/O.

Zero CPython VM, zero CRT, zero sidecar DLLs. Supports plain FTP over IPv4/DNS (Win64)
and dotted IPv4 (Linux64) in PASV mode. `FTP_TLS` fails honestly because TLS is not
bundled in pure-FASM zero-DLL builds.
"""

from __future__ import annotations

from _pyfasmc_native import tcp_close, tcp_connect, tcp_recv_bytes, tcp_send_bytes

FTP_PORT: int = 21
CRLF: str = "\r\n"


class error_reply:
    """Unexpected RFC 959 FTP reply marker."""

    msg: str

    def __init__(self, msg: str = "") -> None:
        self.msg = msg


class error_temp:
    """Temporary RFC 959 4xx FTP reply marker."""

    msg: str

    def __init__(self, msg: str = "") -> None:
        self.msg = msg


class error_perm:
    """Permanent RFC 959 5xx FTP reply marker."""

    msg: str

    def __init__(self, msg: str = "") -> None:
        self.msg = msg


class error_proto:
    """RFC 959 protocol violation marker."""

    msg: str

    def __init__(self, msg: str = "") -> None:
        self.msg = msg


def parse227(resp: str) -> tuple[str, int]:
    """Parse RFC 959 `227 Entering Passive Mode (h1,h2,h3,h4,p1,p2)` reply."""
    if not resp.startswith("227"):
        raise OSError("Unexpected PASV reply: " + resp)
    lpar: int = resp.find("(")
    rpar: int = resp.find(")")
    if lpar < 0 or rpar <= lpar:
        raise OSError("Malformed PASV reply: " + resp)
    inner: str = resp[lpar + 1 : rpar]
    parts: list[str] = inner.split(",")
    if len(parts) != 6:
        raise OSError("Malformed PASV tuple: " + inner)
    host: str = (
        parts[0].strip()
        + "."
        + parts[1].strip()
        + "."
        + parts[2].strip()
        + "."
        + parts[3].strip()
    )
    p1: int = int(parts[4].strip())
    p2: int = int(parts[5].strip())
    if p1 < 0 or p1 > 255 or p2 < 0 or p2 > 255:
        raise OSError("Invalid PASV port: " + inner)
    return host, p1 * 256 + p2


def parse257(resp: str) -> str:
    """Extract quoted directory pathname from RFC 959 257 response."""
    if not resp.startswith("257"):
        return ""
    i: int = resp.find('"')
    if i < 0:
        return ""
    out: str = ""
    j: int = i + 1
    n: int = len(resp)
    while j < n:
        ch: str = resp[j]
        if ch == '"':
            if j + 1 < n and resp[j + 1] == '"':
                out = out + '"'
                j += 2
                continue
            break
        out = out + ch
        j += 1
    return out


class FTP:
    """RFC 959 FTP client over real OS TCP sockets (PASV mode)."""

    host: str
    port: int
    timeout: float
    encoding: str
    passiveserver: bool
    welcome: str
    lastresp: str
    fd: int
    _rbuf: bytes

    def __init__(self, host: str = "", user: str = "", passwd: str = "") -> None:
        self.host = ""
        self.port = FTP_PORT
        self.timeout = 15.0
        self.encoding = "utf-8"
        self.passiveserver = True
        self.welcome = ""
        self.lastresp = ""
        self.fd = -1
        self._rbuf = b""
        if len(host) > 0:
            self.connect(host, FTP_PORT, 15.0)
            if len(user) > 0:
                self.login(user, passwd)

    def set_pasv(self, val: bool) -> None:
        self.passiveserver = val

    def connect(self, host: str = "", port: int = 0, timeout: float = 15.0) -> str:
        eff_host: str = host if len(host) > 0 else self.host
        eff_port: int = port if port > 0 else self.port
        self.host = eff_host
        self.port = eff_port
        self.timeout = timeout
        self._rbuf = b""
        fd: int = tcp_connect(eff_host, eff_port)
        if fd < 0:
            raise OSError("FTP connect failed: " + eff_host)
        self.fd = fd
        self.welcome = self.getresp()
        return self.welcome

    def getwelcome(self) -> str:
        return self.welcome

    def _getline(self) -> str:
        reading: bool = True
        while reading:
            nl: int = self._rbuf.find(b"\n")
            if nl >= 0:
                raw: bytes = self._rbuf[: nl + 1]
                self._rbuf = self._rbuf[nl + 1 :]
                line: str = raw.decode("utf-8")
                if line.endswith("\r\n"):
                    return line[: len(line) - 2]
                if line.endswith("\n"):
                    return line[: len(line) - 1]
                return line
            chunk: bytes = tcp_recv_bytes(self.fd, 4096)
            if len(chunk) == 0:
                if len(self._rbuf) == 0:
                    raise OSError("EOF reading FTP response")
                tail: str = self._rbuf.decode("utf-8")
                self._rbuf = b""
                return tail.rstrip("\r\n")
            self._rbuf = self._rbuf + chunk
        return ""

    def _getmultiline(self) -> str:
        line: str = self._getline()
        if len(line) >= 4 and line[3] == "-":
            code: str = line[:3]
            resp: str = line
            while True:
                nxt: str = self._getline()
                resp = resp + "\n" + nxt
                if len(nxt) >= 4 and nxt[:3] == code and nxt[3] == " ":
                    break
            return resp
        return line

    def getresp(self) -> str:
        resp: str = self._getmultiline()
        self.lastresp = resp[:3] if len(resp) >= 3 else resp
        c: str = resp[:1]
        if c == "1" or c == "2" or c == "3":
            return resp
        raise OSError(resp)

    def putcmd(self, line: str) -> None:
        if self.fd < 0:
            raise OSError("FTP socket is closed")
        payload: bytes = (line + CRLF).encode("utf-8")
        sent: int = tcp_send_bytes(self.fd, payload)
        if sent < 0:
            raise OSError("FTP send failed")

    def sendcmd(self, cmd: str) -> str:
        self.putcmd(cmd)
        return self.getresp()

    def voidcmd(self, cmd: str) -> str:
        self.putcmd(cmd)
        resp: str = self.getresp()
        if not resp.startswith("2"):
            raise OSError(resp)
        return resp

    def login(self, user: str = "anonymous", passwd: str = "") -> str:
        eff_user: str = user if len(user) > 0 else "anonymous"
        eff_pw: str = passwd
        if eff_user == "anonymous" and len(eff_pw) == 0:
            eff_pw = "anonymous@"
        resp: str = self.sendcmd("USER " + eff_user)
        if resp.startswith("3"):
            resp = self.sendcmd("PASS " + eff_pw)
        if not resp.startswith("2"):
            raise OSError(resp)
        return resp

    def _open_pasv(self) -> int:
        if not self.passiveserver:
            raise OSError("Active FTP PORT mode is not supported; use PASV")
        resp: str = self.sendcmd("PASV")
        phost, pport = parse227(resp)
        dfd: int = tcp_connect(phost, pport)
        if dfd < 0:
            raise OSError("FTP PASV data connect failed: " + phost)
        return dfd

    def retrbinary_bytes(self, cmd: str, blocksize: int = 32768) -> bytes:
        bs: int = blocksize if blocksize > 0 else 32768
        self.voidcmd("TYPE I")
        dfd: int = self._open_pasv()
        resp: str = self.sendcmd(cmd)
        if not resp.startswith("1"):
            tcp_close(dfd)
            raise OSError(resp)
        out: bytes = b""
        while True:
            chunk: bytes = tcp_recv_bytes(dfd, bs)
            if len(chunk) == 0:
                break
            out = out + chunk
        tcp_close(dfd)
        self.getresp()
        return out

    def storbinary_bytes(self, cmd: str, data: bytes, blocksize: int = 32768) -> str:
        bs: int = blocksize if blocksize > 0 else 32768
        self.voidcmd("TYPE I")
        dfd: int = self._open_pasv()
        resp: str = self.sendcmd(cmd)
        if not resp.startswith("1"):
            tcp_close(dfd)
            raise OSError(resp)
        pos: int = 0
        total: int = len(data)
        while pos < total:
            end: int = pos + bs
            if end > total:
                end = total
            sent: int = tcp_send_bytes(dfd, data[pos:end])
            if sent < 0:
                tcp_close(dfd)
                raise OSError("FTP data send failed")
            pos = end
        tcp_close(dfd)
        return self.getresp()

    def retrlines_list(self, cmd: str) -> list[str]:
        self.voidcmd("TYPE A")
        dfd: int = self._open_pasv()
        resp: str = self.sendcmd(cmd)
        if not resp.startswith("1"):
            tcp_close(dfd)
            raise OSError(resp)
        raw_bytes: bytes = b""
        while True:
            chunk: bytes = tcp_recv_bytes(dfd, 8192)
            if len(chunk) == 0:
                break
            raw_bytes = raw_bytes + chunk
        tcp_close(dfd)
        self.getresp()
        raw_text: str = raw_bytes.decode("utf-8")
        out: list[str] = []
        for ln in raw_text.split("\n"):
            clean: str = ln[:-1] if ln.endswith("\r") else ln
            if len(clean) > 0:
                out.append(clean)
        return out

    def nlst(self, path: str = "") -> list[str]:
        cmd: str = "NLST " + path if len(path) > 0 else "NLST"
        return self.retrlines_list(cmd)

    def mlsd_list(self, path: str = "") -> list[tuple[str, dict[str, str]]]:
        cmd: str = "MLSD " + path if len(path) > 0 else "MLSD"
        lines: list[str] = self.retrlines_list(cmd)
        out: list[tuple[str, dict[str, str]]] = []
        for ln in lines:
            sp: int = ln.find(" ")
            if sp < 0:
                continue
            facts_raw: str = ln[:sp]
            fname: str = ln[sp + 1 :]
            facts: dict[str, str] = {}
            for tok in facts_raw.split(";"):
                eq: int = tok.find("=")
                if eq > 0:
                    facts[tok[:eq].strip().lower()] = tok[eq + 1 :].strip()
            out.append((fname, facts))
        return out

    def pwd(self) -> str:
        resp: str = self.voidcmd("PWD")
        return parse257(resp)

    def cwd(self, dirname: str) -> str:
        eff: str = dirname if len(dirname) > 0 else "."
        if eff == "..":
            return self.voidcmd("CDUP")
        return self.voidcmd("CWD " + eff)

    def mkd(self, dirname: str) -> str:
        resp: str = self.voidcmd("MKD " + dirname)
        p: str = parse257(resp)
        return p if len(p) > 0 else dirname

    def rmd(self, dirname: str) -> str:
        return self.voidcmd("RMD " + dirname)

    def delete(self, filename: str) -> str:
        return self.voidcmd("DELE " + filename)

    def rename(self, fromname: str, toname: str) -> str:
        r: str = self.sendcmd("RNFR " + fromname)
        if not r.startswith("3"):
            raise OSError(r)
        return self.voidcmd("RNTO " + toname)

    def size(self, filename: str) -> int:
        resp: str = self.sendcmd("SIZE " + filename)
        if not resp.startswith("213"):
            raise OSError(resp)
        return int(resp[3:].strip())

    def quit(self) -> str:
        resp: str = self.voidcmd("QUIT")
        self.close()
        return resp

    def close(self) -> None:
        if self.fd >= 0:
            tcp_close(self.fd)
            self.fd = -1
        self._rbuf = b""


class FTP_TLS(FTP):
    """Explicit FTPS placeholder that fails honestly (no TLS stack bundled)."""

    def auth(self) -> str:
        raise OSError("FTPS/TLS is not supported in zero-DLL pure-FASM builds")

    def prot_p(self) -> str:
        raise OSError("FTPS/TLS is not supported in zero-DLL pure-FASM builds")

    def login(self, user: str = "anonymous", passwd: str = "") -> str:
        _u: str = user
        _p: str = passwd
        raise OSError("FTPS/TLS is not supported in zero-DLL pure-FASM builds")
