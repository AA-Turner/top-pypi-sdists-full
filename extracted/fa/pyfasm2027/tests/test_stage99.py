"""Stage 99 tests: regex (?:)/\\b/(?=)/(?!)/\\1..9 and --compat re.sub callback lowering."""

from __future__ import annotations

import os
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
def test_stage99_regex_groups_boundaries_lookahead_backrefs_win64(tmp_path: Path) -> None:
    out = _build_and_run(
        tmp_path,
        "s99_re",
        r"""
import re

def main() -> None:
    print(re.sub(r"\\binom\{([^{}]+)\}\{([^{}]+)\}", r"C(\1, \2)", r"\binom{n}{k}"))
    print(re.sub(r"\\(?:,|;|!)", " ", r"a\,b\;c\!d"))
    print(re.sub(r"\\a(?![a-zA-Z])", "ALPHA", r"\a \alpha \a+1"))
    print(re.sub(r"\b([a-z])(\d+)\b", r"\1[\2]", "k1 foo22 x3 y4z"))
    print(re.sub(r"foo(?=bar)", "BAZ", "foobar foobaz"))

if __name__ == "__main__":
    main()
""",
    )
    lines = out.splitlines()
    assert lines[0] == "C(n, k)"
    assert lines[1] == "a b c d"
    assert lines[2] == r"ALPHA \alpha ALPHA+1"
    assert lines[3] == "k[1] foo22 x[3] y4z"
    assert lines[4] == "BAZbar foobaz"


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage99_compat_re_sub_nested_callback_win64(tmp_path: Path) -> None:
    out = _build_and_run(
        tmp_path,
        "s99_cb",
        r"""
import re

def transform(s: str) -> str:
    def _wrap(m: re.Match) -> str:
        return "[" + m.group(1) + ":" + m.group(2) + "]"
    return re.sub(r"\b([a-zA-Z])(\d+)\b", _wrap, s)

def transform_limited(s: str) -> str:
    def _up(m: re.Match) -> str:
        return m.group(0).upper()
    return re.sub(r"[a-z]+", _up, s, count=2)

def main() -> None:
    print(transform("k1 + a22 + bb3"))
    print(transform_limited("one two three four"))

if __name__ == "__main__":
    main()
""",
        compat=True,
    )
    lines = out.splitlines()
    assert lines[0] == "[k:1] + [a:22] + bb3"
    assert lines[1] == "ONE TWO three four"


def test_stage99_strict_still_rejects_nested_re_sub_callback() -> None:
    src = r"""
import re

def f(s: str) -> str:
    def _cb(m: re.Match) -> str:
        return m.group(0)
    return re.sub(r"a", _cb, s)
"""
    with pytest.raises(UnsupportedFeatureError, match="first-class value"):
        compile_to_asm(
            src,
            filename="strict_cb.py",
            target="win64",
            sdk_path=SDK_DIR,
            compat=False,
        )


def test_stage99_linux64_cross_compile() -> None:
    src = r"""
import re

def transform(s: str) -> str:
    def _cb(m: re.Match) -> str:
        return "(" + m.group(1) + ")"
    return re.sub(r"\b([a-z]+)(?![0-9])", _cb, s)

def main() -> None:
    print(transform("abc def1 ghi"))
"""
    _, emit_res = compile_to_asm(
        src,
        filename="s99_l64.py",
        target="linux64",
        opt_level=2,
        sdk_path=SDK_DIR,
        compat=True,
    )
    assert "format ELF64" in emit_res.asm or "section '.text'" in emit_res.asm
