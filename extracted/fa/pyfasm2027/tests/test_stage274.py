"""Stage 274 tests: real shutil.disk_usage (GetDiskFreeSpaceExW / sys_statfs),
argparse sys.argv[1:] + constant defaults, print(flush=...), stdlib exception types,
dict unpacking ({**a, **b}) + JsonValue dict.update, dispatch-dict lambda lowering,
collections.defaultdict, typed dict queue, hmac.compare_digest(str, str), platform if
folding, except-handler name freshening, always-None dataclass guard pruning, optional-import
dead symbol pruning, flat float coordinate list widening, and Tkinter Radiobutton/Button/Style
compat (Win64 strict + compat + Linux64).
"""

from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

import pytest

from pyfasmc.compiler import build_file, compile_to_asm

ROOT = Path(__file__).resolve().parents[1]
SDK_DIR = ROOT / "sdk"
HAS_WIN64_FASM = os.name == "nt" and (SDK_DIR / "bin" / "fasm.exe").is_file()


def _build_and_run(
    tmp_path: Path,
    name: str,
    src: str,
    *,
    compat: bool = False,
    args: list[str] | None = None,
) -> subprocess.CompletedProcess[str]:
    entry = tmp_path / f"{name}.py"
    exe = tmp_path / f"{name}.exe"
    entry.write_text(src, encoding="utf-8")
    res = build_file(
        entry,
        exe,
        target="win64",
        opt_level=2,
        sdk_path=SDK_DIR,
        cache_dir=tmp_path / "cache",
        use_cache=False,
        compat=compat,
    )
    return subprocess.run(
        [str(res.assemble_result.output_path), *(args or [])],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage274_strict_disk_usage_argparse_exc_flush(tmp_path: Path) -> None:
    py_du = shutil.disk_usage(str(tmp_path))
    src = f"""
import argparse
import queue
import shutil
import socket
import subprocess


def main() -> None:
    du = shutil.disk_usage(r"{tmp_path}")
    print("DU", du.total == {py_du.total}, du.free > 0, du.used == du.total - du.free)
    print("FLUSH", flush=True)

    p = argparse.ArgumentParser("demo")
    p.add_argument("--cfg", default_str="def.json")
    ns = p.parse_args()
    print("CFG", ns.get_str("cfg"))

    try:
        raise subprocess.TimeoutExpired("ls")
    except subprocess.TimeoutExpired:
        print("EXC_TO")

    q = queue.Queue()
    try:
        _x = q.get_nowait()
    except queue.Empty:
        print("EXC_EMPTY")

    try:
        raise queue.Full()
    except queue.Full:
        print("EXC_FULL")

    try:
        raise socket.timeout("to")
    except socket.timeout:
        print("EXC_SOCK")


if __name__ == "__main__":
    main()
"""
    proc = _build_and_run(
        tmp_path,
        "s274_strict",
        src,
        compat=False,
        args=["--cfg", "custom.json"],
    )
    assert proc.returncode == 0, proc.stderr + proc.stdout
    assert proc.stdout.strip().splitlines() == [
        "DU True True True",
        "FLUSH",
        "CFG custom.json",
        "EXC_TO",
        "EXC_EMPTY",
        "EXC_FULL",
        "EXC_SOCK",
    ]


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage274_compat_nexussh_patterns_win64(tmp_path: Path) -> None:
    src = """
import argparse
import collections
import hmac
import json
import queue
import sys
from dataclasses import dataclass
from typing import Any, Dict, List

try:
    import nonexistent_ssh_pkg_274  # type: ignore[import-not-found]
    HAS_SSH = True
except Exception:
    HAS_SSH = False

if sys.platform == "win32":
    UI_FONT = "Segoe UI"
else:
    UI_FONT = "DejaVu Sans"

DEFAULT_CFG = "fallback.json"

if HAS_SSH:
    class DeadSSHHelper:
        def run(self) -> int:
            return nonexistent_ssh_pkg_274.call()


def dead_ssh_fn(x: Any) -> str:
    return x.asbytes().decode("ascii")


@dataclass
class Session:
    sid: str
    channel: Any = None


class DeadWorker:
    def serve(self) -> None:
        self.channel.sendall(b"hi")


class Core:
    def __init__(self) -> None:
        self.attempts: Dict[str, List[int]] = collections.defaultdict(list)
        self.log_queue: "queue.Queue[Dict[str, str]]" = queue.Queue(maxsize=10)

    def start(self) -> bool:
        if not HAS_SSH:
            return False
        return self._accept()

    def _accept(self) -> bool:
        _w = DeadWorker()
        _s = nonexistent_ssh_pkg_274.Transport()
        try:
            _x = dead_ssh_fn(_s)
        except nonexistent_ssh_pkg_274.SSHError:
            return False
        return True

    def disconnect(self, s: Session) -> bool:
        if s.channel and not s.channel.closed:
            s.channel.close()
        return True

    def dispatch(self, cmd: str, args: List[str]) -> str:
        handlers = {
            "echo": lambda a: " ".join(a),
            "ping": lambda _: "pong",
        }
        if cmd in handlers:
            return handlers[cmd](args)
        return "unknown"

    def record(self, ip: str, val: int) -> int:
        lst = [x for x in self.attempts[ip]]
        lst.append(val)
        self.attempts[ip] = lst
        return len(lst)


def main() -> None:
    parser = argparse.ArgumentParser("test")
    parser.add_argument("--config", default=DEFAULT_CFG)
    args = parser.parse_args()
    defaults = {"host": "127.0.0.1", "port": 2222}
    raw = json.loads('{"settings": {"port": 2200}}')
    merged = {**defaults, **raw.get("settings", {})}

    c = Core()
    c.log_queue.put_nowait({"msg": "ok"})
    ev = c.log_queue.get_nowait()

    entries = [{"m": "a"}]
    exc_seen = ""
    try:
        for e in entries:
            _m = e["m"]
        raise OSError("boom")
    except OSError as e:
        exc_seen = str(e)

    print("FLAG", HAS_SSH, UI_FONT, args.config)
    print("MERGED", merged["host"], merged["port"])
    print("DISP", c.dispatch("echo", ["hi", "ok"]), c.dispatch("ping", []))
    print("DD", c.record("1.2.3.4", 10), c.record("1.2.3.4", 20), ev["msg"])
    print("HMAC", hmac.compare_digest("abc", "abc"), hmac.compare_digest("abc", "xyz"))
    print("DISC", c.start(), c.disconnect(Session(sid="1")), len(exc_seen) > 0)


if __name__ == "__main__":
    main()
"""
    proc = _build_and_run(tmp_path, "s274_compat", src, compat=True)
    assert proc.returncode == 0, proc.stderr + proc.stdout
    assert proc.stdout.strip().splitlines() == [
        "FLAG False Segoe UI fallback.json",
        "MERGED 127.0.0.1 2200",
        "DISP hi ok pong",
        "DD 1 2 ok",
        "HMAC True False",
        "DISC False True True",
    ]


def test_stage274_linux64_disk_usage_cross_compile() -> None:
    src = """
import argparse
import shutil


def main() -> None:
    du = shutil.disk_usage("/")
    p = argparse.ArgumentParser("x")
    ns = p.parse_args()
    print(du.total > 0, du.free >= 0, ns.has("x"))
"""
    _ir, res = compile_to_asm(src, target="linux64", sdk_path=SDK_DIR, compat=False)
    assert "format ELF64" in res.asm
    assert "_rt_os_disk_total" in res.asm
    assert "_rt_os_disk_free" in res.asm
    assert "137" in res.asm
