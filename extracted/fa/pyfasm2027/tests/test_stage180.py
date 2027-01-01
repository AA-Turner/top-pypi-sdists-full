"""Stage 180 tests: `BytesIO` image I/O (`PIL`/`reportlab`) & module-alias `is not None`."""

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


def _build_and_run_file(
    tmp_path: Path,
    entry: Path,
    exe: Path,
    *,
    compat: bool = True,
) -> subprocess.CompletedProcess[str]:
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
def test_stage180_bytesio_image_and_mod_alias_guard_win64(tmp_path: Path) -> None:
    (tmp_path / "helper_mod.py").write_text(
        "def ping() -> int:\n    return 42\n", encoding="utf-8"
    )
    entry = tmp_path / "s180_win64.py"
    entry.write_text(
        """
import io
import helper_mod
from PIL import Image as PILImage
from reportlab.platypus import Image as RLImage

def main() -> None:
    im = PILImage.new("RGBA", (12, 8), (10, 20, 30, 255))
    buf = io.BytesIO()
    im.save(buf, format="PNG")
    raw: bytes = buf.getvalue()
    im2 = PILImage.open(io.BytesIO(raw))
    w, h = im2.size
    rl_img = RLImage(buf, width=100.0, height=60.0)
    rl_img.hAlign = "CENTER"
    ok_mod: int = 0
    if helper_mod is not None:
        ok_mod = helper_mod.ping()
    print(w, h, 1 if raw.startswith(b"\\x89PNG") else 0, rl_img.hAlign, ok_mod)

if __name__ == "__main__":
    main()
""",
        encoding="utf-8",
    )
    proc = _build_and_run_file(tmp_path, entry, tmp_path / "s180_win64.exe", compat=True)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "12 8 1 CENTER 42"


def test_stage180_strict_rejects_pil_open_bytesio() -> None:
    src = """
import io
from PIL import Image as PILImage

def main() -> None:
    buf = io.BytesIO()
    _im = PILImage.open(buf)
"""
    with pytest.raises(CompileTypeError):
        compile_to_asm(
            src,
            filename="strict_pil_open.py",
            target="win64",
            sdk_path=SDK_DIR,
            compat=False,
        )


def test_stage180_linux64_cross_compile(tmp_path: Path) -> None:
    entry = tmp_path / "s180_linux.py"
    entry.write_text(
        """
import io
from PIL import Image as PILImage
from reportlab.platypus import Image as RLImage

def main() -> None:
    im = PILImage.new("RGBA", (6, 4), (0, 0, 0, 255))
    buf = io.BytesIO()
    im.save(buf, format="PNG")
    im2 = PILImage.open(io.BytesIO(buf.getvalue()))
    rl_img = RLImage(buf, width=50.0, height=30.0)
    rl_img.hAlign = "LEFT"
    print(im2.width, im2.height, rl_img.hAlign)

if __name__ == "__main__":
    main()
""",
        encoding="utf-8",
    )
    res = build_file(
        entry,
        tmp_path / "s180_linux.elf",
        target="linux64",
        opt_level=2,
        sdk_path=SDK_DIR,
        cache_dir=tmp_path / "cache",
        use_cache=False,
        compat=True,
    )
    assert res.assemble_result.output_path.is_file()
    assert res.assemble_result.output_path.stat().st_size > 0
