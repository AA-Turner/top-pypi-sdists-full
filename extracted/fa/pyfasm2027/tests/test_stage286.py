"""Stage 286 tests: pure-FASM RFC-compatible `bz2` module (bidirectional interop
with CPython `bz2` / `libbzip2`), `tarfile` `.tar.bz2`, `shutil` `bztar`,
`mimetypes` `.tbz2`/`.tbz`, error handling, and Linux64 ELF64 cross-compile.
"""

from __future__ import annotations

import bz2 as host_bz2
import os
import random
import subprocess
import tarfile as host_tarfile
from pathlib import Path

import pytest

from pyfasmc.compiler import build_file

ROOT = Path(__file__).resolve().parents[1]
SDK_DIR = ROOT / "sdk"
HAS_WIN64_FASM = os.name == "nt" and (SDK_DIR / "bin" / "fasm.exe").is_file()
HAS_LINUX64_FASM = HAS_WIN64_FASM or (SDK_DIR / "bin" / "fasm").is_file()


def _make_vectors() -> dict[str, bytes]:
    rng = random.Random(286)
    rand_bin = bytes(rng.randrange(256) for _ in range(4096))
    # Multi-block input (>120 KB even after RLE1)
    multi = bytearray()
    for i in range(125000):
        multi.append((i * 73 + (i >> 5) * 19 + (i >> 11) * 7) & 0xFF)
    return {
        "empty": b"",
        "one": b"A",
        "hello": b"hello",
        "banana": b"banana" * 20,
        "rle3": b"X" * 3,
        "rle4": b"X" * 4,
        "rle255": b"X" * 255,
        "rle256": b"X" * 256,
        "rle600": b"X" * 600,
        "utf8": "Привет, мир! Pure FASM bz2 работает: ₽ € ₸ ₴\n".encode(),
        "rand": rand_bin,
        "multi": bytes(multi),
    }


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage286_bz2_interop_with_cpython_win64(tmp_path: Path) -> None:
    vectors = _make_vectors()
    in_dir = tmp_path / "in"
    out_dir = tmp_path / "out"
    in_dir.mkdir()
    out_dir.mkdir()

    for name, raw in vectors.items():
        (in_dir / f"{name}.raw").write_bytes(raw)
        (in_dir / f"{name}.bz2").write_bytes(host_bz2.compress(raw, compresslevel=9))
    (in_dir / "concat.bz2").write_bytes(
        host_bz2.compress(b"hi") + host_bz2.compress(b"!")
    )
    (in_dir / "trailing.bz2").write_bytes(host_bz2.compress(b"hi") + b"JUNK")
    (in_dir / "multi_l1.bz2").write_bytes(host_bz2.compress(vectors["multi"], compresslevel=1))

    corrupt = bytearray(host_bz2.compress(b"hello world"))
    corrupt[-1] ^= 0xFF
    (in_dir / "bad_crc.bz2").write_bytes(bytes(corrupt))
    (in_dir / "bad_magic.bz2").write_bytes(b"NOPE12345678")

    in_p = in_dir.as_posix()
    out_p = out_dir.as_posix()
    names_lit = "[" + ", ".join(repr(k) for k in vectors) + "]"

    src = f"""
import bz2
from pathlib import Path


def main() -> int:
    in_dir: str = "{in_p}"
    out_dir: str = "{out_p}"
    names: list[str] = {names_lit}

    # 1. Decompress CPython-produced streams and compress with FASM bz2
    for nm in names:
        raw_exp: bytes = Path(in_dir + "/" + nm + ".raw").read_bytes()
        cp_bz: bytes = Path(in_dir + "/" + nm + ".bz2").read_bytes()
        dec: bytes = bz2.decompress(cp_bz)
        if dec != raw_exp:
            print("DEC_MISMATCH", nm, len(dec), len(raw_exp))
            return 1
        lvl: int = 1 if nm == "multi" else 9
        comp: bytes = bz2.compress(raw_exp, lvl)
        rt: bytes = bz2.decompress(comp)
        if rt != raw_exp:
            print("RT_MISMATCH", nm, len(rt), len(raw_exp))
            return 2
        Path(out_dir + "/" + nm + ".bz2").write_bytes(comp)

    # 2. Check exact empty stream bytes match CPython level 9
    empty_bz: bytes = bz2.compress(b"", 9)
    print("EMPTY_LEN", len(empty_bz))
    if empty_bz == Path(in_dir + "/empty.bz2").read_bytes():
        print("EMPTY_EXACT", 1)
    else:
        print("EMPTY_EXACT", 0)

    # 3. Multi-block level 1 stream from CPython
    ml1_raw: bytes = bz2.decompress(Path(in_dir + "/multi_l1.bz2").read_bytes())
    ml1_exp: bytes = Path(in_dir + "/multi.raw").read_bytes()
    print("MULTI_L1", 1 if ml1_raw == ml1_exp else 0)

    # 4. Concatenated streams and trailing garbage
    c_dec: bytes = bz2.decompress(Path(in_dir + "/concat.bz2").read_bytes())
    t_dec: bytes = bz2.decompress(Path(in_dir + "/trailing.bz2").read_bytes())
    print("CONCAT", c_dec.decode("utf-8"))
    print("TRAILING", t_dec.decode("utf-8"))

    # 5. BZ2Compressor & BZ2Decompressor
    comp_obj: bz2.BZ2Compressor = bz2.BZ2Compressor(5)
    _p1: bytes = comp_obj.compress(b"Alpha-")
    _p2: bytes = comp_obj.compress(b"Beta-")
    _p3: bytes = comp_obj.compress(b"Gamma")
    c_blob: bytes = comp_obj.flush()
    Path(out_dir + "/inc.bz2").write_bytes(c_blob)
    dec_obj: bz2.BZ2Decompressor = bz2.BZ2Decompressor()
    d_out: bytes = dec_obj.decompress(c_blob + b"TAIL")
    eof_i: int = 1 if dec_obj.eof else 0
    print("INC_DEC", d_out.decode("utf-8"), eof_i, dec_obj.unused_data.decode("utf-8"))

    # 6. BZ2File write, chunked read, and append
    fpath: str = out_dir + "/file_test.bz2"
    with bz2.open(fpath, "wb", 9) as wf:
        _nw: int = wf.write(b"0123456789abcdef-XYZ-END")
    with bz2.open(fpath, "ab", 9) as af:
        _na: int = af.write(b"+APP")
    chunks: str = ""
    with bz2.open(fpath, "rb") as rf:
        while True:
            ch: bytes = rf.read(7)
            if len(ch) == 0:
                break
            chunks += ch.decode("utf-8")
    print("FILE_RT", chunks)

    # 7. Error handling: bad CRC, bad magic, invalid compresslevel
    err_crc: int = 0
    try:
        _e1: bytes = bz2.decompress(Path(in_dir + "/bad_crc.bz2").read_bytes())
    except OSError:
        err_crc = 1
    err_mag: int = 0
    try:
        _e2: bytes = bz2.decompress(Path(in_dir + "/bad_magic.bz2").read_bytes())
    except OSError:
        err_mag = 1
    err_lvl0: int = 0
    try:
        _e3: bytes = bz2.compress(b"x", 0)
    except ValueError:
        err_lvl0 = 1
    err_lvl10: int = 0
    try:
        _e4: bytes = bz2.compress(b"x", 10)
    except ValueError:
        err_lvl10 = 1
    print("ERRS", err_crc, err_mag, err_lvl0, err_lvl10)
    return 0


main()
"""
    script = tmp_path / "s286_bz2.py"
    script.write_text(src, encoding="utf-8")
    exe = tmp_path / "s286_bz2.exe"
    build_file(
        script,
        exe,
        target="win64",
        opt_level=2,
        sdk_path=SDK_DIR,
        cache_dir=tmp_path / "cache",
        use_cache=False,
        compat=False,
    )
    proc = subprocess.run([str(exe)], capture_output=True, text=True, timeout=60, check=False)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    lines = proc.stdout.strip().splitlines()
    assert "EMPTY_LEN 14" in lines
    assert "EMPTY_EXACT 1" in lines
    assert "MULTI_L1 1" in lines
    assert "CONCAT hi!" in lines
    assert "TRAILING hi" in lines
    assert "INC_DEC Alpha-Beta-Gamma 1 TAIL" in lines
    assert "FILE_RT 0123456789abcdef-XYZ-END+APP" in lines
    assert "ERRS 1 1 1 1" in lines

    # Verify EVERY stream produced by pure-FASM bz2 decompresses cleanly in CPython/libbzip2!
    for name, raw in vectors.items():
        fasm_bz = (out_dir / f"{name}.bz2").read_bytes()
        assert host_bz2.decompress(fasm_bz) == raw, f"CPython failed on FASM output '{name}'"
    assert host_bz2.decompress((out_dir / "inc.bz2").read_bytes()) == b"Alpha-Beta-Gamma"
    assert (
        host_bz2.decompress((out_dir / "file_test.bz2").read_bytes())
        == b"0123456789abcdef-XYZ-END+APP"
    )


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage286_tarfile_shutil_mimetypes_bztar_win64(tmp_path: Path) -> None:
    src_dir = tmp_path / "pkg"
    sub_dir = src_dir / "sub"
    sub_dir.mkdir(parents=True)
    (src_dir / "hello.txt").write_bytes(b"Hello from FASM bztar!\n")
    (sub_dir / "data.bin").write_bytes(bytes(range(256)))

    cp_tbz = tmp_path / "from_cpython.tar.bz2"
    with host_tarfile.open(cp_tbz, "w:bz2") as tf:
        tf.add(src_dir / "hello.txt", arcname="pkg/hello.txt")
        tf.add(sub_dir / "data.bin", arcname="pkg/sub/data.bin")

    src_p = src_dir.as_posix()
    tmp_p = tmp_path.as_posix()
    src = f"""
import mimetypes
import shutil
import tarfile
from pathlib import Path


def main() -> int:
    # 1. tarfile w:bz2
    tf_out: str = "{tmp_p}/from_fasm.tar.bz2"
    with tarfile.open(tf_out, "w:bz2") as tf:
        tf.add("{src_p}/hello.txt", "pkg/hello.txt")
        tf.add("{src_p}/sub/data.bin", "pkg/sub/data.bin")

    # 2. shutil.make_archive(..., "bztar")
    arc_path: str = shutil.make_archive("{tmp_p}/made", "bztar", "{tmp_p}", "pkg")
    print("ARC_OK", 1 if arc_path.endswith(".tar.bz2") else 0)

    # 3. Auto-detect BZh in tarfile.open(..., "r:*") and unpack_archive
    ext_cp: str = "{tmp_p}/ext_cp"
    with tarfile.open("{tmp_p}/from_cpython.tar.bz2", "r:*") as tf2:
        tf2.extractall(ext_cp)
    print("CP_TXT", Path(ext_cp + "/pkg/hello.txt").read_bytes().decode("utf-8").strip())
    print("CP_BIN_LEN", len(Path(ext_cp + "/pkg/sub/data.bin").read_bytes()))

    ext_sh: str = "{tmp_p}/ext_sh"
    shutil.unpack_archive(arc_path, ext_sh)
    print("SH_BIN_LEN", len(Path(ext_sh + "/pkg/sub/data.bin").read_bytes()))

    # 4. mimetypes
    m1, e1 = mimetypes.guess_type("archive.tar.bz2")
    m2, e2 = mimetypes.guess_type("archive.tbz2")
    m3, e3 = mimetypes.guess_type("archive.tbz")
    print("MIME1", m1, e1)
    print("MIME2", m2, e2)
    print("MIME3", m3, e3)
    return 0


main()
"""
    script = tmp_path / "s286_tar.py"
    script.write_text(src, encoding="utf-8")
    exe = tmp_path / "s286_tar.exe"
    build_file(
        script,
        exe,
        target="win64",
        opt_level=2,
        sdk_path=SDK_DIR,
        cache_dir=tmp_path / "cache",
        use_cache=False,
        compat=False,
    )
    proc = subprocess.run([str(exe)], capture_output=True, text=True, timeout=60, check=False)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    lines = proc.stdout.strip().splitlines()
    assert "ARC_OK 1" in lines
    assert "CP_TXT Hello from FASM bztar!" in lines
    assert "CP_BIN_LEN 256" in lines
    assert "SH_BIN_LEN 256" in lines
    assert "MIME1 application/x-tar bzip2" in lines
    assert "MIME2 application/x-tar bzip2" in lines
    assert "MIME3 application/x-tar bzip2" in lines

    # Open both FASM-created .tar.bz2 files using CPython's real tarfile!
    for path in (tmp_path / "from_fasm.tar.bz2", tmp_path / "made.tar.bz2"):
        with host_tarfile.open(path, "r:bz2") as tf:
            names = set(tf.getnames())
            assert "pkg/hello.txt" in names
            assert "pkg/sub/data.bin" in names
            fh = tf.extractfile("pkg/hello.txt")
            fb = tf.extractfile("pkg/sub/data.bin")
            assert fh is not None and fh.read() == b"Hello from FASM bztar!\n"
            assert fb is not None and fb.read() == bytes(range(256))


@pytest.mark.skipif(not HAS_LINUX64_FASM, reason="FASM not available")
def test_stage286_bz2_linux64_elf(tmp_path: Path) -> None:
    src = """
import bz2
import tarfile


def main() -> int:
    c: bytes = bz2.compress(b"Linux64 pure FASM bzip2 test!", 9)
    d: bytes = bz2.decompress(c)
    with tarfile.open("/tmp/s286.tar.bz2", "w:bz2") as tf:
        info: tarfile.TarInfo = tarfile.TarInfo("a.txt")
        tf.addfile_bytes(info, d)
    print(len(d))
    return 0


main()
"""
    script = tmp_path / "s286_linux.py"
    script.write_text(src, encoding="utf-8")
    out_bin = tmp_path / "s286_linux"
    build_file(
        script,
        out_bin,
        target="linux64",
        opt_level=2,
        sdk_path=SDK_DIR,
        cache_dir=tmp_path / "cache",
        use_cache=False,
        compat=False,
    )
    data = out_bin.read_bytes()
    assert data[:4] == b"\x7fELF"
    assert data[4] == 2
    assert len(data) > 4096
