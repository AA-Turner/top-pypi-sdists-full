"""Stage 265 tests: streaming binary file.read(n), JsonValue dict API,
thread field cleanup, Counter(bytes), pathlib.Path.suffixes,
multi-owner command widgets, event-dict queue lowering, and
hoisted class constant instance access.
"""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

from pyfasmc.compiler import build_file, compile_to_asm
from pyfasmc.errors import CompileTypeError

ROOT = Path(__file__).resolve().parents[1]
SDK_DIR = ROOT / "sdk"
HAS_WIN64_FASM = os.name == "nt" and (SDK_DIR / "bin" / "fasm.exe").is_file()


def _build_and_run(
    tmp_path: Path,
    name: str,
    src: str,
    *,
    compat: bool = True,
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
        [str(res.assemble_result.output_path)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage265_binary_read_n_strict_and_compat_win64(tmp_path: Path) -> None:
    data_path = tmp_path / "chunks.bin"
    payload = b"0123456789ABCDEF"
    data_path.write_bytes(payload)
    src = f"""
def main() -> None:
    with open({str(data_path)!r}, "rb") as f:
        c0: bytes = f.read(0)
        c1: bytes = f.read(5)
        c2: bytes = f.read(6)
        c3: bytes = f.read(100)
        c4: bytes = f.read(4)
        print(len(c0), c1.decode("ascii"), c2.decode("ascii"), c3.decode("ascii"), len(c4))
    with open({str(data_path)!r}, "rb") as f2:
        all_b: bytes = f2.read(-1)
        print(len(all_b), all_b == b"0123456789ABCDEF")


if __name__ == "__main__":
    main()
"""
    proc = _build_and_run(tmp_path, "s265_read_n", src, compat=False)
    assert proc.returncode == 0, proc.stderr + proc.stdout
    assert proc.stdout.strip().splitlines() == [
        "0 01234 56789A BCDEF 0",
        "16 True",
    ]


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage265_compat_pipeline_win64(tmp_path: Path) -> None:
    src = """
from collections import Counter
import hashlib
import json
from pathlib import Path
import queue
import re
import threading


class Engine:
    RULES = [
        (re.compile(r"abc", re.IGNORECASE), 10, "Demo"),
    ]

    def __init__(self) -> None:
        self.custom = self._load_json(Path("nope_s265_sig.json"), {})
        self.excl = self._load_json(Path("nope_s265_exc.json"), [])

    @staticmethod
    def _load_json(path: Path, default):
        if path.exists():
            try:
                with open(path, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                return default
        return default

    def add_sig(self, key: str, name: str) -> None:
        self.custom[key] = [name, "high", "desc"]

    def add_excl(self, item: str) -> None:
        self.excl.append(item)


class Worker:
    def __init__(self, event_queue: queue.Queue) -> None:
        self.event_queue = event_queue
        self._thread = None

    def start(self, tag: str) -> None:
        self._thread = threading.Thread(target=self._run, args=(tag,), daemon=True)
        self._thread.start()

    def _run(self, tag: str) -> None:
        arr = [1, 2, 3]
        arr[:] = [4, 5]
        self.event_queue.put({"type": "done", "tag": tag, "count": len(arr)})


class App:
    def __init__(self) -> None:
        self.engine = Engine()
        self.event_queue = queue.Queue()
        self.worker = Worker(self.event_queue)


def main() -> None:
    app = App()
    app.engine.add_sig("k1", "Rule1")
    app.engine.add_excl("C:/skip")
    app.worker.start("ok")
    ev = app.event_queue.get_nowait()
    print(len(app.engine.RULES), ev["type"], ev["tag"], ev["count"])

    h = hashlib.sha256()
    h.update(b"ab")
    h.update(b"c")
    print(h.hexdigest() == hashlib.sha256(b"abc").hexdigest())

    cnt = Counter(b"aabbca")
    print(cnt[97], cnt[98], cnt[99])

    p = Path("archive.tar.gz")
    print(",".join(p.suffixes), len(Path(".hidden").suffixes))

    jv: json.JsonValue = json.loads("{}")
    jv["rec"] = {"id": "Q-1", "size": 42}
    print(bool(jv), str(jv["rec"]["id"]), str(jv["rec"]["size"]), bool(jv.get("missing")))
    print(json.dumps(jv))
    del jv["rec"]
    print(bool(jv))


if __name__ == "__main__":
    main()
"""
    proc = _build_and_run(tmp_path, "s265_compat", src, compat=True)
    assert proc.returncode == 0, proc.stderr + proc.stdout
    lines = proc.stdout.strip().splitlines()
    assert lines == [
        "1 done ok 2",
        "True",
        "3 2 1",
        ".tar,.gz 0",
        "True Q-1 42 False",
        '{"rec":{"id":"Q-1","size":42}}',
        "False",
    ]


def test_stage265_strict_and_linux64_read_n() -> None:
    bad_src = (
        "def main() -> None:\n"
        "    with open('x.bin', 'rb') as f:\n"
        "        print(len(f.read(1, 2)))\n"
    )
    with pytest.raises(CompileTypeError, match="at most 1 argument"):
        compile_to_asm(bad_src, target="win64", sdk_path=SDK_DIR)

    lin_src = (
        "def main() -> None:\n"
        "    with open('x.bin', 'rb') as f:\n"
        "        b: bytes = f.read(64)\n"
        "        print(len(b))\n"
    )
    _ir, res = compile_to_asm(lin_src, target="linux64", sdk_path=SDK_DIR, compat=False)
    assert "format ELF64" in res.asm
    assert "_rt_file_read_bytes_n" in res.asm
