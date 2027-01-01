"""Stage 121 tests: PIL line() tuple-var coords & recursive JsonValue -> Any/dict/list bridge."""

from __future__ import annotations

import os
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
    compat: bool = True,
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
def test_stage121_pil_line_vars_and_json_to_any_win64(tmp_path: Path) -> None:
    out = _build_and_run(
        tmp_path,
        "s121_all",
        """
import json
from typing import Any
from PIL import Image, ImageDraw

def parse_obj(raw: str) -> dict[str, Any]:
    return json.loads(raw)

def parse_arr(raw: str) -> list[Any]:
    return json.loads(raw)

def main() -> None:
    im: Image.Image = Image.new("RGBA", (8, 8), (0, 0, 0, 0))
    d: ImageDraw.ImageDraw = ImageDraw.Draw(im)
    pt1: tuple[float, float] = (1.0, 4.0)
    pt2: tuple[float, float] = (6.0, 4.0)
    d.line([pt1, pt2], fill=(255, 0, 0, 255), width=1)
    mid: int = im.getpixel_packed(3, 4)

    raw_obj: str = (
        '{"ok": true, "pi": 3.5, "empty": null, "quota": 299, '
        '"items": [{"title": "hi", "score": 42}]}'
    )
    obj: dict[str, Any] = parse_obj(raw_obj)
    items: Any = obj["items"]
    first: Any = items[0]
    title: str = first["title"]
    score: int = first["score"]
    ok: bool = obj["ok"]
    pi: float = obj["pi"]
    quota: int = obj["quota"]

    arr: list[Any] = parse_arr('[1, "two", null, true]')
    a0: int = arr[0]
    a1: str = arr[1]

    print(
        (mid >> 24) & 255,
        (mid >> 16) & 255,
        isinstance(items, list),
        isinstance(first, dict),
        len(items),
        title,
        score,
        ok,
        pi,
        quota,
        obj["empty"] is None,
    )
    print(len(arr), a0, a1, arr[2] is None, isinstance(arr[3], bool))

if __name__ == "__main__":
    main()
""",
        compat=True,
    )
    lines = out.splitlines()
    assert lines[0] == "255 255 True True 1 hi 42 True 3.5 299 True"
    assert lines[1] == "4 1 two True True"


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage121_json_nested_to_any_scalar_win64(tmp_path: Path) -> None:
    out = _build_and_run(
        tmp_path,
        "s121_any",
        """
import json
from typing import Any

def main() -> None:
    v: Any = json.loads('{"n": 7, "s": "ok"}')
    print(isinstance(v, dict), len(v), v["n"], v["s"])

if __name__ == "__main__":
    main()
""",
        compat=True,
    )
    assert out == "True 2 7 ok"


def test_stage121_strict_rejects_json_any_annotation() -> None:
    from pyfasmc.errors import UnsupportedFeatureError

    src = """
import json
from typing import Any

def f(raw: str) -> dict[str, Any]:
    return json.loads(raw)
"""
    with pytest.raises(UnsupportedFeatureError):
        compile_to_asm(
            src,
            filename="strict_jv_any.py",
            target="win64",
            opt_level=2,
            sdk_path=SDK_DIR,
            compat=False,
        )


def test_stage121_linux64_cross_compile(tmp_path: Path) -> None:
    src = """
import json
from typing import Any
from PIL import Image, ImageDraw

def parse_obj(raw: str) -> dict[str, Any]:
    return json.loads(raw)

def main() -> None:
    im: Image.Image = Image.new("RGBA", (4, 4), (0, 0, 0, 0))
    d: ImageDraw.ImageDraw = ImageDraw.Draw(im)
    p1: tuple[float, float] = (0.0, 1.0)
    p2: tuple[float, float] = (3.0, 1.0)
    d.line([p1, p2], fill=(1, 2, 3, 255), width=1)
    obj: dict[str, Any] = parse_obj('{"k": [1, "x"]}')
    print(im.width, len(obj["k"]), obj["k"][1])
"""
    py_path = tmp_path / "s121_l64.py"
    out_path = tmp_path / "s121_l64"
    py_path.write_text(src, encoding="utf-8")
    _, emit_res = compile_to_asm(
        src,
        filename="s121_l64.py",
        target="linux64",
        opt_level=2,
        sdk_path=SDK_DIR,
        compat=True,
    )
    assert "_pyfasm_jv_to_any" in emit_res.asm
    if HAS_WIN64_FASM:
        res = build_file(
            py_path,
            out_path,
            target="linux64",
            opt_level=2,
            sdk_path=SDK_DIR,
            cache_dir=tmp_path / "cache",
            use_cache=False,
            compat=True,
        )
        assert res.assemble_result.output_path.stat().st_size > 0
