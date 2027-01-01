"""Stage 287 tests: pure-FASM RFC/XZ 1.0.4 `lzma` module (bidirectional interop
with CPython `lzma` / `liblzma` across `FORMAT_XZ`, `FORMAT_ALONE`, `FORMAT_RAW`
`FILTER_LZMA2`, `FILTER_DELTA`, all 4 check types), `tarfile` `.tar.xz`, `shutil`
`xztar`, `mimetypes` `.txz`, `--compat` `LZMAError`, and Linux64 ELF64 build.
"""

from __future__ import annotations

import lzma as host_lzma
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
    rng = random.Random(287)
    rand_bin = bytes(rng.randrange(256) for _ in range(4096))
    # Multi-chunk input (>75 KB) spanning 2 LZMA2 chunks (64 KiB + remainder)
    multi = bytearray()
    for i in range(76000):
        multi.append((i * 37 + (i >> 6) * 13 + (i >> 10) * 5) & 0xFF)
    return {
        "empty": b"",
        "one": b"A",
        "hello": b"hello",
        "rep": b"ABCD" * 500,
        "utf8": "Привет, мир! Pure FASM lzma/xz работает: ₽ € ₸ ₴\n".encode(),
        "rand": rand_bin,
        "multi": bytes(multi),
    }


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage287_lzma_interop_with_cpython_win64(tmp_path: Path) -> None:
    vectors = _make_vectors()
    in_dir = tmp_path / "in"
    out_dir = tmp_path / "out"
    in_dir.mkdir()
    out_dir.mkdir()

    for name, raw in vectors.items():
        (in_dir / f"{name}.raw").write_bytes(raw)
        (in_dir / f"{name}.xz").write_bytes(host_lzma.compress(raw, format=host_lzma.FORMAT_XZ))
        (in_dir / f"{name}.lzma").write_bytes(
            host_lzma.compress(raw, format=host_lzma.FORMAT_ALONE)
        )
        (in_dir / f"{name}.raw2").write_bytes(
            host_lzma.compress(
                raw,
                format=host_lzma.FORMAT_RAW,
                filters=[{"id": host_lzma.FILTER_LZMA2, "preset": 4}],
            )
        )

    # All 4 integrity check types on XZ
    for chk_name, chk_id in (
        ("none", host_lzma.CHECK_NONE),
        ("crc32", host_lzma.CHECK_CRC32),
        ("crc64", host_lzma.CHECK_CRC64),
        ("sha256", host_lzma.CHECK_SHA256),
    ):
        (in_dir / f"chk_{chk_name}.xz").write_bytes(
            host_lzma.compress(
                b"Integrity check payload!", format=host_lzma.FORMAT_XZ, check=chk_id
            )
        )

    # Extreme preset raw LZMA2 + Delta + LZMA2 (matching main38.py usage)
    (in_dir / "ext_raw2.bin").write_bytes(
        host_lzma.compress(
            vectors["rep"],
            format=host_lzma.FORMAT_RAW,
            filters=[{"id": host_lzma.FILTER_LZMA2, "preset": 9 | host_lzma.PRESET_EXTREME}],
        )
    )
    delta_src = bytes((i * 3) & 0xFF for i in range(512))
    (in_dir / "delta.raw").write_bytes(delta_src)
    (in_dir / "delta.xz").write_bytes(
        host_lzma.compress(
            delta_src,
            format=host_lzma.FORMAT_XZ,
            filters=[
                {"id": host_lzma.FILTER_DELTA, "dist": 4},
                {"id": host_lzma.FILTER_LZMA2, "preset": 4},
            ],
        )
    )

    # Concatenated XZ streams with 4-byte zero padding
    (in_dir / "concat.xz").write_bytes(
        host_lzma.compress(b"Part1-", format=host_lzma.FORMAT_XZ)
        + b"\x00\x00\x00\x00"
        + host_lzma.compress(b"Part2", format=host_lzma.FORMAT_XZ)
    )

    # Corrupt CRC64 XZ + bad magic
    corrupt = bytearray(host_lzma.compress(b"corrupt test", format=host_lzma.FORMAT_XZ))
    corrupt[-16] ^= 0xFF
    (in_dir / "bad_crc.xz").write_bytes(bytes(corrupt))
    (in_dir / "bad_magic.xz").write_bytes(b"BADHEADER1234567")

    in_p = in_dir.as_posix()
    out_p = out_dir.as_posix()
    names_lit = "[" + ", ".join(repr(k) for k in vectors) + "]"

    src = f"""
import lzma
from pathlib import Path


def main() -> int:
    in_dir: str = "{in_p}"
    out_dir: str = "{out_p}"
    names: list[str] = {names_lit}
    raw_flt: list[dict[str, int]] = [{{"id": lzma.FILTER_LZMA2, "preset": 4}}]

    for nm in names:
        exp: bytes = Path(in_dir + "/" + nm + ".raw").read_bytes()

        # Decompress CPython XZ, ALONE, RAW-LZMA2
        dxz: bytes = lzma.decompress(Path(in_dir + "/" + nm + ".xz").read_bytes())
        if dxz != exp:
            print("DEC_XZ_FAIL", nm, len(dxz), len(exp))
            return 1
        dal: bytes = lzma.decompress(
            Path(in_dir + "/" + nm + ".lzma").read_bytes(), lzma.FORMAT_ALONE
        )
        if dal != exp:
            print("DEC_ALONE_FAIL", nm, len(dal), len(exp))
            return 2
        dr2: bytes = lzma.decompress(
            Path(in_dir + "/" + nm + ".raw2").read_bytes(), lzma.FORMAT_RAW, 0, raw_flt
        )
        if dr2 != exp:
            print("DEC_RAW2_FAIL", nm, len(dr2), len(exp))
            return 3

        # Compress in all 3 formats & round-trip inside FASM
        cxz: bytes = lzma.compress(exp, lzma.FORMAT_XZ)
        if lzma.decompress(cxz) != exp:
            print("RT_XZ_FAIL", nm)
            return 4
        cal: bytes = lzma.compress(exp, lzma.FORMAT_ALONE)
        if lzma.decompress(cal, lzma.FORMAT_ALONE) != exp:
            print("RT_ALONE_FAIL", nm)
            return 5
        cr2: bytes = lzma.compress(exp, lzma.FORMAT_RAW, -1, 6, raw_flt)
        if lzma.decompress(cr2, lzma.FORMAT_RAW, 0, raw_flt) != exp:
            print("RT_RAW2_FAIL", nm)
            return 6
        Path(out_dir + "/" + nm + ".xz").write_bytes(cxz)
        Path(out_dir + "/" + nm + ".lzma").write_bytes(cal)
        Path(out_dir + "/" + nm + ".raw2").write_bytes(cr2)

    # All 4 check types decode & encode
    for ck in ["none", "crc32", "crc64", "sha256"]:
        dc: bytes = lzma.decompress(Path(in_dir + "/chk_" + ck + ".xz").read_bytes())
        if dc != b"Integrity check payload!":
            print("CHK_DEC_FAIL", ck)
            return 7
    Path(out_dir + "/enc_sha256.xz").write_bytes(
        lzma.compress(b"SHA256 checked!", lzma.FORMAT_XZ, lzma.CHECK_SHA256)
    )
    Path(out_dir + "/enc_crc32.xz").write_bytes(
        lzma.compress(b"CRC32 checked!", lzma.FORMAT_XZ, lzma.CHECK_CRC32)
    )

    # Extreme raw LZMA2 + Delta+LZMA2 + concatenated XZ
    d_ext: bytes = lzma.decompress(
        Path(in_dir + "/ext_raw2.bin").read_bytes(), lzma.FORMAT_RAW, 0, raw_flt
    )
    print("EXT_OK", 1 if d_ext == Path(in_dir + "/rep.raw").read_bytes() else 0)
    d_del: bytes = lzma.decompress(Path(in_dir + "/delta.xz").read_bytes())
    print("DELTA_OK", 1 if d_del == Path(in_dir + "/delta.raw").read_bytes() else 0)
    d_cat: bytes = lzma.decompress(Path(in_dir + "/concat.xz").read_bytes())
    print("CONCAT", d_cat.decode("utf-8"))

    # LZMACompressor & LZMADecompressor
    co: lzma.LZMACompressor = lzma.LZMACompressor(lzma.FORMAT_XZ, lzma.CHECK_CRC64)
    _a: bytes = co.compress(b"Hello ")
    _b: bytes = co.compress(b"LZMA!")
    c_inc: bytes = co.flush()
    Path(out_dir + "/inc.xz").write_bytes(c_inc)
    do: lzma.LZMADecompressor = lzma.LZMADecompressor()
    d_inc: bytes = do.decompress(c_inc + b"EXTRA")
    eof_i: int = 1 if do.eof else 0
    print("INC", d_inc.decode("utf-8"), eof_i, do.check, do.unused_data.decode("utf-8"))

    # LZMAFile write, append, chunked read
    fp: str = out_dir + "/file_test.xz"
    with lzma.open(fp, "wb") as wf:
        _nw: int = wf.write(b"0123456789abcdefghijklmnopqrstuvwxyz")
    with lzma.open(fp, "ab") as af:
        _na: int = af.write(b"+DONE")
    got: str = ""
    with lzma.open(fp, "rb") as rf:
        while True:
            ch: bytes = rf.read(13)
            if len(ch) == 0:
                break
            got += ch.decode("utf-8")
    print("FILE_RT", got)

    # Error handling
    e_crc: int = 0
    try:
        _e1: bytes = lzma.decompress(Path(in_dir + "/bad_crc.xz").read_bytes())
    except lzma.LZMAError:
        e_crc = 1
    e_mag: int = 0
    try:
        _e2: bytes = lzma.decompress(Path(in_dir + "/bad_magic.xz").read_bytes())
    except lzma.LZMAError:
        e_mag = 1
    print("ERRS", e_crc, e_mag)
    return 0


main()
"""
    script = tmp_path / "s287_lzma.py"
    script.write_text(src, encoding="utf-8")
    exe = tmp_path / "s287_lzma.exe"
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
    assert "EXT_OK 1" in lines
    assert "DELTA_OK 1" in lines
    assert "CONCAT Part1-Part2" in lines
    assert f"INC Hello LZMA! 1 {host_lzma.CHECK_CRC64} EXTRA" in lines
    assert "FILE_RT 0123456789abcdefghijklmnopqrstuvwxyz+DONE" in lines
    assert "ERRS 1 1" in lines

    # Verify EVERY file produced by pure-FASM lzma decompresses cleanly in CPython/liblzma!
    for name, raw in vectors.items():
        fxz = (out_dir / f"{name}.xz").read_bytes()
        fal = (out_dir / f"{name}.lzma").read_bytes()
        fr2 = (out_dir / f"{name}.raw2").read_bytes()
        assert host_lzma.decompress(fxz, format=host_lzma.FORMAT_XZ) == raw, f"XZ fail: {name}"
        assert host_lzma.decompress(fal, format=host_lzma.FORMAT_ALONE) == raw, (
            f"ALONE fail: {name}"
        )
        assert (
            host_lzma.decompress(
                fr2,
                format=host_lzma.FORMAT_RAW,
                filters=[{"id": host_lzma.FILTER_LZMA2}],
            )
            == raw
        ), f"RAW2 fail: {name}"

    # Verify real LZMA compression ratio on repetitive 2000-byte input
    assert len((out_dir / "rep.xz").read_bytes()) < 200
    assert len((out_dir / "rep.raw2").read_bytes()) < 150

    assert host_lzma.decompress((out_dir / "enc_sha256.xz").read_bytes()) == b"SHA256 checked!"
    assert host_lzma.decompress((out_dir / "enc_crc32.xz").read_bytes()) == b"CRC32 checked!"
    assert host_lzma.decompress((out_dir / "inc.xz").read_bytes()) == b"Hello LZMA!"
    assert (
        host_lzma.decompress((out_dir / "file_test.xz").read_bytes())
        == b"0123456789abcdefghijklmnopqrstuvwxyz+DONE"
    )


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage287_tarfile_shutil_mimetypes_xztar_win64(tmp_path: Path) -> None:
    src_dir = tmp_path / "pkg"
    sub_dir = src_dir / "sub"
    sub_dir.mkdir(parents=True)
    (src_dir / "hello.txt").write_bytes(b"Hello from FASM xztar!\n")
    (sub_dir / "data.bin").write_bytes(bytes(range(256)))

    cp_txz = tmp_path / "from_cpython.tar.xz"
    with host_tarfile.open(cp_txz, "w:xz") as tf:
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
    tf_out: str = "{tmp_p}/from_fasm.tar.xz"
    with tarfile.open(tf_out, "w:xz") as tf:
        tf.add("{src_p}/hello.txt", "pkg/hello.txt")
        tf.add("{src_p}/sub/data.bin", "pkg/sub/data.bin")

    arc_path: str = shutil.make_archive("{tmp_p}/made", "xztar", "{tmp_p}", "pkg")
    print("ARC_OK", 1 if arc_path.endswith(".tar.xz") else 0)

    ext_cp: str = "{tmp_p}/ext_cp"
    with tarfile.open("{tmp_p}/from_cpython.tar.xz", "r:*") as tf2:
        tf2.extractall(ext_cp)
    print("CP_TXT", Path(ext_cp + "/pkg/hello.txt").read_bytes().decode("utf-8").strip())
    print("CP_BIN_LEN", len(Path(ext_cp + "/pkg/sub/data.bin").read_bytes()))

    ext_sh: str = "{tmp_p}/ext_sh"
    shutil.unpack_archive(arc_path, ext_sh)
    print("SH_BIN_LEN", len(Path(ext_sh + "/pkg/sub/data.bin").read_bytes()))

    m1, e1 = mimetypes.guess_type("archive.tar.xz")
    m2, e2 = mimetypes.guess_type("archive.txz")
    print("MIME1", m1, e1)
    print("MIME2", m2, e2)
    return 0


main()
"""
    script = tmp_path / "s287_tar.py"
    script.write_text(src, encoding="utf-8")
    exe = tmp_path / "s287_tar.exe"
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
    assert "CP_TXT Hello from FASM xztar!" in lines
    assert "CP_BIN_LEN 256" in lines
    assert "SH_BIN_LEN 256" in lines
    assert "MIME1 application/x-tar xz" in lines
    assert "MIME2 application/x-tar xz" in lines

    for path in (tmp_path / "from_fasm.tar.xz", tmp_path / "made.tar.xz"):
        with host_tarfile.open(path, "r:xz") as tf:
            names = set(tf.getnames())
            assert "pkg/hello.txt" in names
            assert "pkg/sub/data.bin" in names
            fh = tf.extractfile("pkg/hello.txt")
            fb = tf.extractfile("pkg/sub/data.bin")
            assert fh is not None and fh.read() == b"Hello from FASM xztar!\n"
            assert fb is not None and fb.read() == bytes(range(256))


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage287_lzma_compat_except_and_linux64_elf(tmp_path: Path) -> None:
    compat_src = """
import lzma

def main() -> int:
    caught = 0
    try:
        lzma.decompress(b"NOT_AN_XZ_STREAM")
    except lzma.LZMAError:
        caught = 1
    print("CAUGHT", caught)
    return 0

main()
"""
    cs = tmp_path / "s287_compat.py"
    cs.write_text(compat_src, encoding="utf-8")
    ce = tmp_path / "s287_compat.exe"
    build_file(
        cs,
        ce,
        target="win64",
        opt_level=2,
        sdk_path=SDK_DIR,
        cache_dir=tmp_path / "cache",
        use_cache=False,
        compat=True,
    )
    proc = subprocess.run([str(ce)], capture_output=True, text=True, timeout=30, check=False)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "CAUGHT 1" in proc.stdout.strip().splitlines()

    if HAS_LINUX64_FASM:
        lin_src = """
import lzma
import tarfile


def main() -> int:
    c: bytes = lzma.compress(b"Linux64 pure FASM lzma/xz test!", lzma.FORMAT_XZ)
    d: bytes = lzma.decompress(c)
    with tarfile.open("/tmp/s287.tar.xz", "w:xz") as tf:
        info: tarfile.TarInfo = tarfile.TarInfo("a.txt")
        tf.addfile_bytes(info, d)
    print(len(d))
    return 0


main()
"""
        ls = tmp_path / "s287_linux.py"
        ls.write_text(lin_src, encoding="utf-8")
        lo = tmp_path / "s287_linux"
        build_file(
            ls,
            lo,
            target="linux64",
            opt_level=2,
            sdk_path=SDK_DIR,
            cache_dir=tmp_path / "cache",
            use_cache=False,
            compat=False,
        )
        data = lo.read_bytes()
        assert data[:4] == b"\x7fELF"
        assert data[4] == 2
        assert len(data) > 4096
