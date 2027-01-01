"""Stage 277 tests: pure-FASM POSIX ustar `tarfile` (`.tar` / `.tar.gz`) with live
byte-for-byte CPython interoperability, path-traversal rejection, long ustar prefix
names, `mimetypes` lookup, and Linux64 ELF64 cross-compilation.
"""

from __future__ import annotations

import io
import os
import subprocess
import tarfile as py_tarfile
from pathlib import Path

import pytest

from pyfasmc.compiler import build_file, compile_to_asm

ROOT = Path(__file__).resolve().parents[1]
SDK_DIR = ROOT / "sdk"
HAS_WIN64_FASM = os.name == "nt" and (SDK_DIR / "bin" / "fasm.exe").is_file()


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage277_tarfile_cpython_roundtrip_and_security_win64(tmp_path: Path) -> None:
    payload_bin = b"HDR\x00MID\xfe\xffEND"
    long_name = ("dir_" + "a" * 40 + "/") * 2 + ("sub_" + "b" * 35 + ".bin")
    assert len(long_name) > 100

    # 1. Build valid .tar and .tar.gz archives with CPython (using POSIX ustar format).
    src_tar = tmp_path / "from_py.tar"
    src_tgz = tmp_path / "from_py.tar.gz"

    def _populate_py_tar(tf: py_tarfile.TarFile) -> None:
        d = py_tarfile.TarInfo("nested")
        d.type = py_tarfile.DIRTYPE
        d.mode = 0o755
        tf.addfile(d)

        f = py_tarfile.TarInfo("nested/data.bin")
        f.size = len(payload_bin)
        f.mode = 0o644
        tf.addfile(f, io.BytesIO(payload_bin))

        lf = py_tarfile.TarInfo(long_name)
        lf.size = 5
        lf.mode = 0o644
        tf.addfile(lf, io.BytesIO(b"LONG!"))

    with py_tarfile.open(src_tar, "w", format=py_tarfile.USTAR_FORMAT) as tf:
        _populate_py_tar(tf)
    with py_tarfile.open(src_tgz, "w:gz", format=py_tarfile.USTAR_FORMAT) as tf:
        _populate_py_tar(tf)

    # 2. Build malicious traversal tar to ensure extractall refuses `..`.
    evil_tar = tmp_path / "evil.tar"
    with py_tarfile.open(evil_tar, "w", format=py_tarfile.USTAR_FORMAT) as tf:
        ef = py_tarfile.TarInfo("../escape.txt")
        ef.size = 3
        tf.addfile(ef, io.BytesIO(b"bad"))

    # 3. Prepare source folder for compiled Win64 binary to archive.
    tree_dir = tmp_path / "src_tree"
    (tree_dir / "sub").mkdir(parents=True)
    (tree_dir / "sub" / "hello.bin").write_bytes(b"\x00\x01\x02XYZ\xff")
    (tree_dir / "note.txt").write_text("Привет, tar!", encoding="utf-8")

    out_tar = tmp_path / "from_fasm.tar"
    out_tgz = tmp_path / "from_fasm.tar.gz"
    extract_dir = tmp_path / "extracted"

    def _px(p: Path) -> str:
        return str(p).replace("\\", "/")

    src = f"""
import tarfile
from io import BytesIO
from pathlib import Path


def main() -> None:
    print("IS_TAR", tarfile.is_tarfile("{_px(src_tar)}"))
    print("IS_TGZ", tarfile.is_tarfile("{_px(src_tgz)}"))
    print("IS_TXT", tarfile.is_tarfile("{_px(tree_dir / 'note.txt')}"))

    tf_r: tarfile.TarFile = tarfile.open("{_px(src_tar)}", "r:*")
    names: list[str] = tf_r.getnames()
    print("TAR_NAMES", len(names), names[0], names[1])
    raw_bin: bytes = tf_r.extractfile_bytes("nested/data.bin")
    print("TAR_BIN", len(raw_bin), raw_bin.hex())
    long_bytes: bytes = tf_r.extractfile_bytes("{long_name}")
    print("TAR_LONG", long_bytes.decode("utf-8"))
    tf_r.extractall("{_px(extract_dir)}")
    tf_r.close()

    tf_gz: tarfile.TarFile = tarfile.open("{_px(src_tgz)}", "r:gz")
    gz_bin: bytes = tf_gz.extractfile_bytes("nested/data.bin")
    print("TGZ_BIN", len(gz_bin), gz_bin.hex())
    tf_gz.close()

    # Path traversal must be rejected.
    tf_bad: tarfile.TarFile = tarfile.open("{_px(evil_tar)}", "r")
    blocked: bool = False
    try:
        tf_bad.extractall("{_px(tmp_path / 'bad_out')}")
    except (tarfile.TarError, ValueError):
        blocked = True
    tf_bad.close()
    print("TRAVERSAL_BLOCKED", blocked)

    # Create .tar and .tar.gz from compiled binary for CPython to verify.
    for out_p, wmode in [("{_px(out_tar)}", "w"), ("{_px(out_tgz)}", "w:gz")]:
        tf_w: tarfile.TarFile = tarfile.open(out_p, wmode)
        tf_w.add("{_px(tree_dir)}", "bundle")
        extra: tarfile.TarInfo = tarfile.TarInfo("bundle/mem.bin")
        extra.mode = 0o640
        tf_w.addfile(extra, BytesIO(b"MEM\\x00OK"))
        tf_w.close()

    extracted_bytes: bytes = Path("{_px(extract_dir / 'nested' / 'data.bin')}").read_bytes()
    print("EXT_OK", extracted_bytes == raw_bin)


if __name__ == "__main__":
    main()
"""
    entry = tmp_path / "s277_tar.py"
    exe = tmp_path / "s277_tar.exe"
    entry.write_text(src, encoding="utf-8")
    res = build_file(
        entry,
        exe,
        target="win64",
        opt_level=2,
        sdk_path=SDK_DIR,
        cache_dir=tmp_path / "cache",
        use_cache=False,
        compat=False,
    )
    proc = subprocess.run(
        [str(res.assemble_result.output_path)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
        timeout=15,
    )
    assert proc.returncode == 0, proc.stderr + proc.stdout
    assert proc.stdout.strip().splitlines() == [
        "IS_TAR True",
        "IS_TGZ True",
        "IS_TXT False",
        "TAR_NAMES 3 nested nested/data.bin",
        f"TAR_BIN {len(payload_bin)} {payload_bin.hex()}",
        "TAR_LONG LONG!",
        f"TGZ_BIN {len(payload_bin)} {payload_bin.hex()}",
        "TRAVERSAL_BLOCKED True",
        "EXT_OK True",
    ]
    assert not (tmp_path / "escape.txt").exists()

    # 4. Verify CPython reads both archives emitted by our compiled Win64 binary.
    def _verify_py_tar(tf: py_tarfile.TarFile) -> None:
        names = tf.getnames()
        assert "bundle/note.txt" in names
        assert "bundle/sub/hello.bin" in names
        assert "bundle/mem.bin" in names
        f_note = tf.extractfile("bundle/note.txt")
        assert f_note is not None
        assert f_note.read().decode("utf-8") == "Привет, tar!"
        f_hello = tf.extractfile("bundle/sub/hello.bin")
        assert f_hello is not None
        assert f_hello.read() == b"\x00\x01\x02XYZ\xff"
        f_mem = tf.extractfile("bundle/mem.bin")
        assert f_mem is not None
        assert f_mem.read() == b"MEM\x00OK"

    with py_tarfile.open(out_tar, "r:") as tf:
        _verify_py_tar(tf)
    with py_tarfile.open(out_tgz, "r:gz") as tf:
        _verify_py_tar(tf)


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage277_mimetypes_strict_win64(tmp_path: Path) -> None:
    src = """
import mimetypes


def main() -> None:
    m1, e1 = mimetypes.guess_type("https://example.com/files/report.tar.gz?dl=1#top")
    m2, e2 = mimetypes.guess_type("backup.tgz")
    m3, e3 = mimetypes.guess_type("photo.PNG")
    m4, e4 = mimetypes.guess_type("noext")
    print("M1", m1, e1)
    print("M2", m2, e2)
    print("M3", m3, e3)
    print("M4", len(m4), len(e4))
    mimetypes.add_type("application/x-pyfasm", "pfsm")
    m5, _e5 = mimetypes.guess_type("demo.pfsm")
    print("M5", m5)
    print("EXT", mimetypes.guess_extension("application/json"))
    print("RF1", "ababa".rfind("ab"), "ababa".rfind("ab", 0, 3), "ababa".rfind("z"))
    print("RF2", "abc".rfind(""), "abc".rfind("", 0, 2), "abc".rfind("b", -2))


if __name__ == "__main__":
    main()
"""
    entry = tmp_path / "s277_mime.py"
    exe = tmp_path / "s277_mime.exe"
    entry.write_text(src, encoding="utf-8")
    res = build_file(
        entry,
        exe,
        target="win64",
        opt_level=2,
        sdk_path=SDK_DIR,
        cache_dir=tmp_path / "cache",
        use_cache=False,
        compat=False,
    )
    proc = subprocess.run(
        [str(res.assemble_result.output_path)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
        timeout=15,
    )
    assert proc.returncode == 0, proc.stderr + proc.stdout
    assert proc.stdout.strip().splitlines() == [
        "M1 application/x-tar gzip",
        "M2 application/x-tar gzip",
        "M3 image/png ",
        "M4 0 0",
        "M5 application/x-pyfasm",
        "EXT .json",
        "RF1 2 0 -1",
        "RF2 3 2 1",
    ]


def test_stage277_linux64_cross_compile_tarfile_mimetypes() -> None:
    src = """
import mimetypes
import tarfile


def main() -> None:
    mt, enc = mimetypes.guess_type("archive.tar.gz")
    tf: tarfile.TarFile = tarfile.open("/tmp/demo.tar.gz", "w:gz")
    info: tarfile.TarInfo = tarfile.TarInfo("hello.txt")
    tf.addfile_bytes(info, b"hi")
    tf.close()
    print(mt, enc, tarfile.is_tarfile("/tmp/demo.tar.gz"))


if __name__ == "__main__":
    main()
"""
    _ir, res = compile_to_asm(
        src, target="linux64", opt_level=2, sdk_path=SDK_DIR, compat=False
    )
    assert "format ELF64" in res.asm
    assert "mod_tarfile__TarFile" in res.asm
    assert "mod_mimetypes__guess_type" in res.asm
