"""Stage 107 tests: socket inet_ntop/inet_pton, urlsafe_b64, time_ns, os.sep, Iterable compat."""

from __future__ import annotations

import base64 as py_b64
import os
import socket as py_sock
import subprocess
from pathlib import Path

import pytest

from pyfasmc.compiler import build_file, compile_to_asm
from pyfasmc.errors import UnsupportedFeatureError

ROOT = Path(__file__).resolve().parents[1]
SDK_DIR = ROOT / "sdk"
HAS_WIN64_FASM = os.name == "nt" and (SDK_DIR / "bin" / "fasm.exe").is_file()


def _build_and_run(
    tmp_path: Path,
    name: str,
    src: str,
    *,
    compat: bool = False,
) -> str:
    py_path = tmp_path / f"{name}.py"
    exe_path = tmp_path / f"{name}.exe"
    py_path.write_text(src, encoding="utf-8")
    res = build_file(
        py_path,
        exe_path,
        target="win64",
        opt_level=2,
        sdk_path=SDK_DIR,
        cache_dir=tmp_path / "cache",
        use_cache=False,
        compat=compat,
    )
    proc = subprocess.run(
        [str(res.assemble_result.output_path)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    return proc.stdout.strip()


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage107_socket_inet_base64_time_os_win64(tmp_path: Path) -> None:
    ipv6_cases = [
        "::",
        "::1",
        "fe80::",
        "2001:0DB8::0001",
        "2001:db8:0:1:1:1:1:1",
        "2001:0:0:1:0:0:0:1",
        "2001:0:0:1:0:0:1:1",
        "::ffff:192.0.2.1",
        "1:2:3:4:5:6:7::",
    ]
    expected_v6 = [
        py_sock.inet_ntop(py_sock.AF_INET6, py_sock.inet_pton(py_sock.AF_INET6, ip))
        for ip in ipv6_cases
    ]
    sample_b = b"\xfb\xff\xfe?\xfb\xef\xbe"
    expected_uenc = py_b64.urlsafe_b64encode(sample_b).decode("ascii")
    expected_b64 = py_b64.b64encode(sample_b).decode("ascii")
    assert "+" in expected_b64 and "/" in expected_b64
    assert "-" in expected_uenc and "_" in expected_uenc

    out = _build_and_run(
        tmp_path,
        "s107_net",
        """
import base64
import os
import socket
import time

def check_bad_ip(fam: int, s: str) -> bool:
    try:
        socket.inet_pton(fam, s)
        return False
    except OSError:
        return True

def main() -> None:
    cases: list[str] = [
        "::",
        "::1",
        "fe80::",
        "2001:0DB8::0001",
        "2001:db8:0:1:1:1:1:1",
        "2001:0:0:1:0:0:0:1",
        "2001:0:0:1:0:0:1:1",
        "::ffff:192.0.2.1",
        "1:2:3:4:5:6:7::",
    ]
    for ip in cases:
        packed: bytes = socket.inet_pton(socket.AF_INET6, ip)
        print(socket.inet_ntop(socket.AF_INET6, packed))
    v4: bytes = socket.inet_aton("192.0.2.42")
    print(
        socket.inet_ntoa(v4),
        socket.AF_UNSPEC,
        socket.IPPROTO_IP,
        socket.IPPROTO_IPV6,
        socket.TCP_NODELAY,
    )
    bad1: bool = check_bad_ip(socket.AF_INET, "999.0.0.1")
    bad2: bool = check_bad_ip(socket.AF_INET, "01.2.3.4")
    bad3: bool = check_bad_ip(socket.AF_INET6, "1::2::3")
    bad4: bool = check_bad_ip(socket.AF_INET6, ":::")
    bad5: bool = check_bad_ip(socket.AF_INET6, "1:2:3:4:5:6:7:8::")
    print(bad1, bad2, bad3, bad4, bad5)
    raw: bytes = b"\\xfb\\xff\\xfe?\\xfb\\xef\\xbe"
    uenc: bytes = base64.urlsafe_b64encode(raw)
    udec: bytes = base64.urlsafe_b64decode(uenc)
    senc: bytes = base64.b64encode(raw)
    sdec: bytes = base64.b64decode(senc)
    print(uenc.decode("ascii"), udec == raw, sdec == raw)
    t1: int = time.monotonic_ns()
    p1: int = time.perf_counter_ns()
    w1: int = time.time_ns()
    t2: int = time.monotonic_ns()
    print(t1 >= 0, t2 >= t1, p1 >= 0, w1 > 1000000000000000000)
    print(os.sep, os.pathsep)

if __name__ == "__main__":
    main()
""",
    )
    lines = out.splitlines()
    assert lines[: len(expected_v6)] == expected_v6
    idx = len(expected_v6)
    assert lines[idx] == "192.0.2.42 0 0 41 1"
    assert lines[idx + 1] == "True True True True True"
    assert lines[idx + 2] == f"{expected_uenc} True True"
    assert lines[idx + 3] == "True True True True"
    assert lines[idx + 4] == f"{os.sep} {os.pathsep}"


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage107_compat_typing_iterable_and_strict_reject(tmp_path: Path) -> None:
    src = """
from typing import AbstractSet, Iterable, Sequence

def summarize(items: Iterable[str], nums: Sequence[int], tags: AbstractSet[int]) -> int:
    total: int = len(items)
    for n in nums:
        total += n
    if 2 in tags:
        total += 10
    return total

def main() -> None:
    print(summarize(["a", "b"], [1, 2, 3], {2, 5}))

if __name__ == "__main__":
    main()
"""
    out = _build_and_run(tmp_path, "s107_iter", src, compat=True)
    assert out == "18"

    with pytest.raises(UnsupportedFeatureError, match="AbstractSet"):
        compile_to_asm(src, filename="s107_strict.py", target="win64", sdk_path=SDK_DIR)


def test_stage107_linux64_cross_compile() -> None:
    src = """
import base64
import os
import socket
import time

def main() -> None:
    p: bytes = socket.inet_pton(socket.AF_INET6, "2001:db8::1")
    s: str = socket.inet_ntop(socket.AF_INET6, p)
    v4: str = socket.inet_ntoa(socket.inet_aton("10.0.0.1"))
    enc: bytes = base64.urlsafe_b64encode(b"\\xfb\\xff")
    dec: bytes = base64.urlsafe_b64decode(enc)
    print(s, v4, socket.AF_UNSPEC, len(dec), time.time_ns() >= 0, os.sep, os.pathsep)
"""
    _, emit_res = compile_to_asm(
        src, filename="s107_l64.py", target="linux64", opt_level=2, sdk_path=SDK_DIR
    )
    assert "format ELF64" in emit_res.asm or "section '.text'" in emit_res.asm
