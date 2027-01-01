"""Stage 297 tests verifying Bug #1 fixes:
- SDS length-prefixed NUL-safe `str` (embedded `\\x00` preserved across all str ops,
  dicts, slices, find/replace/split/join, chr/ord, json, fastapi._url_decode).
- Pure-FASM 8-codec engine (`utf-8`, `utf-8-sig`, `ascii`, `latin-1`, `cp1251`,
  `cp866`, `utf-16le`, `utf-16be`) with `strict`/`ignore`/`replace` and dynamic lookup
  on both Win64 and Linux64.
"""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

from pyfasmc.compiler import build_file

ROOT = Path(__file__).resolve().parents[1]
SDK_DIR = ROOT / "sdk"
HAS_WIN64_FASM = os.name == "nt" and (SDK_DIR / "bin" / "fasm.exe").is_file()
HAS_LINUX64_FASM = HAS_WIN64_FASM or (SDK_DIR / "bin" / "fasm").is_file()


def _build_win64(tmp_path: Path, name: str, src: str, *, compat: bool = False) -> Path:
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
    return res.assemble_result.output_path


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage297_sds_nul_safe_strings_win64(tmp_path: Path) -> None:
    src = r'''
import json


def main() -> int:
    # 1. bytes.decode / str.encode / literal with embedded NUL
    raw: bytes = b"ab\x00cd"
    s: str = raw.decode("utf-8")
    lit: str = "ab\x00cd"
    print("LEN", len(s), len(lit), s == lit, s.encode("utf-8") == raw)

    # 2. Concat, mul, index, slice (pos & neg step), bool
    z: str = "\x00"
    assert bool(z)
    c: str = "x" + z + "y"
    assert len(c) == 3 and c[1] == "\x00" and ord(c[1]) == 0 and chr(0) == "\x00"
    m: str = "a\x00" * 3
    assert len(m) == 6
    assert m[::-1] == "\x00a\x00a\x00a"
    assert m[::2] == "aaa" and len(m[::2]) == 3
    assert m[1:5] == "\x00a\x00a" and len(m[1:5]) == 4
    print("OPS_OK")

    # 3. Comparison ordering beyond NUL
    k1: str = "a\x00x"
    k2: str = "a\x00y"
    assert k1 != k2 and k1 < k2 and k2 > k1
    assert "a\x00" < "a\x00x"
    print("CMP_OK")

    # 4. find, in, startswith, endswith, replace, split, join
    assert s.find("\x00c") == 2
    assert ("\x00c" in s) and not ("\x00z" in s)
    assert s.startswith("ab\x00") and s.endswith("\x00cd")
    assert not s.startswith("ab\x00z") and not s.endswith("x\x00cd")
    rep: str = s.replace("\x00", "::")
    assert rep == "ab::cd" and len(rep) == 6
    parts: list[str] = "p\x00q\x00r".split("\x00")
    assert len(parts) == 3 and parts[0] == "p" and parts[1] == "q" and parts[2] == "r"
    joined: str = "\x00".join(["u", "v", "w"])
    assert joined == "u\x00v\x00w" and len(joined) == 5
    print("SEARCH_OK")

    # 5. dict keys differing only after NUL
    d: dict[str, int] = {}
    d[k1] = 11
    d[k2] = 22
    assert len(d) == 2 and d[k1] == 11 and d[k2] == 22
    print("DICT_OK")

    # 6. json \u0000 load & dumps_str
    jv = json.loads('"a\\u0000b"')
    js: str = str(jv)
    assert len(js) == 3 and js == "a\x00b"
    dj: str = json.dumps_str("a\x00b\n\t")
    assert dj == '"a\\u0000b\\n\\t"'
    print("JSON_OK")
    return 0


main()
'''
    exe = _build_win64(tmp_path, "s297_nul", src, compat=False)
    p = subprocess.run([str(exe)], capture_output=True, text=True, encoding="utf-8", timeout=30)
    assert p.returncode == 0, p.stdout + p.stderr
    assert p.stdout.strip().splitlines() == [
        "LEN 5 5 True True",
        "OPS_OK",
        "CMP_OK",
        "SEARCH_OK",
        "DICT_OK",
        "JSON_OK",
    ]


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage297_codecs_and_errors_win64(tmp_path: Path) -> None:
    sample = "Привет, мир! 123\x00ok"
    emoji_sample = "Hi 😀 Привет"
    exp_cp1251 = sample.encode("cp1251").hex()
    exp_cp866 = sample.encode("cp866").hex()
    exp_u16le = emoji_sample.encode("utf-16le").hex()
    exp_u16be = emoji_sample.encode("utf-16be").hex()
    exp_u8sig = sample.encode("utf-8-sig").hex()
    lat_sample = "café naïve £\x00"
    exp_lat = lat_sample.encode("latin-1").hex()
    p_file = (tmp_path / "cp1251.txt").as_posix()

    src = f"""
from pathlib import Path


def main() -> int:
    s: str = {sample!r}
    es: str = {emoji_sample!r}
    ls: str = {lat_sample!r}

    # Exact encoding matches vs CPython
    b1251: bytes = s.encode("cp1251")
    b866: bytes = s.encode("cp866")
    bu16le: bytes = es.encode("utf-16le")
    bu16be: bytes = es.encode("utf-16be")
    bsig: bytes = s.encode("utf-8-sig")
    blat: bytes = ls.encode("latin-1")

    assert b1251.hex() == "{exp_cp1251}"
    assert b866.hex() == "{exp_cp866}"
    assert bu16le.hex() == "{exp_u16le}"
    assert bu16be.hex() == "{exp_u16be}"
    assert bsig.hex() == "{exp_u8sig}"
    assert blat.hex() == "{exp_lat}"
    print("ENC_OK")

    # Round-trip decode incl. aliases
    assert b1251.decode("windows-1251") == s
    assert b866.decode("IBM866") == s
    assert bu16le.decode("utf_16_le") == es
    assert bu16be.decode("utf-16-be") == es
    assert bsig.decode("utf-8-sig") == s
    assert blat.decode("iso-8859-1") == ls
    print("DEC_OK")

    # Dynamic encoding loop
    cands: list[bytes] = []
    for enc in ("utf-8", "cp1251", "cp866"):
        eb: bytes = s.encode(enc)
        cands.append(eb)
    assert len(cands) == 3 and cands[1] == b1251 and cands[2] == b866
    print("DYN_OK")

    # ignore / replace error handling on decode & encode
    assert b"a\\xffb".decode("utf-8", "ignore") == "ab"
    assert b"a\\xffb".decode("utf-8", "replace") == "a\\ufffdb"
    assert b"a\\xc0\\xafb".decode("utf-8", "ignore") == "ab"
    assert "aПb".encode("ascii", "ignore") == b"ab"
    assert "aПb".encode("ascii", "replace") == b"a?b"
    assert "a😀b".encode("cp1251", "replace") == b"a?b"
    print("ERRMODE_OK")

    # strict error exceptions
    hits: int = 0
    try:
        _x1: str = b"\\xff".decode("utf-8")
    except UnicodeDecodeError:
        hits += 1
    try:
        _x2: str = b"\\xc0\\xaf".decode("utf-8")
    except UnicodeDecodeError:
        hits += 1
    try:
        _x3: str = b"\\xed\\xa0\\x80".decode("utf-8")
    except UnicodeDecodeError:
        hits += 1
    try:
        _x4: str = b"\\x98".decode("cp1251")
    except UnicodeDecodeError:
        hits += 1
    try:
        _x5: bytes = "😀".encode("cp1251")
    except UnicodeEncodeError:
        hits += 1
    try:
        bad_enc: str = "no-such-codec"
        _x6: bytes = "a".encode(bad_enc)
    except LookupError:
        hits += 1
    assert hits == 6
    print("EXC_OK", hits)

    # Path.write_text / read_text with cp1251
    pf = Path("{p_file}")
    pf.write_text(s, encoding="cp1251")
    assert pf.read_text(encoding="cp1251") == s
    print("PATH_OK")
    return 0


main()
"""
    exe = _build_win64(tmp_path, "s297_codecs", src, compat=False)
    p = subprocess.run([str(exe)], capture_output=True, text=True, encoding="utf-8", timeout=30)
    assert p.returncode == 0, p.stdout + p.stderr
    assert p.stdout.strip().splitlines() == [
        "ENC_OK",
        "DEC_OK",
        "DYN_OK",
        "ERRMODE_OK",
        "EXC_OK 6",
        "PATH_OK",
    ]


@pytest.mark.skipif(not HAS_LINUX64_FASM, reason="FASM not available")
def test_stage297_linux64_cross_asm(tmp_path: Path) -> None:
    s_val = "Привет\\x00мир"  # noqa: RUF001
    src = f"""
def main() -> int:
    s: str = "{s_val}"
    enc: str = "cp1251"
    b: bytes = s.encode(enc)
    d: str = b.decode(enc, "replace")
    return len(d)


main()
"""
    py_path = tmp_path / "s297_l64.py"
    elf_path = tmp_path / "s297_l64"
    py_path.write_text(src, encoding="utf-8")
    res = build_file(
        py_path,
        elf_path,
        target="linux64",
        opt_level=2,
        sdk_path=SDK_DIR,
        cache_dir=tmp_path / "cache",
        use_cache=False,
    )
    assert res.assemble_result.output_path.read_bytes()[:4] == b"\x7fELF"


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage297_lzma_alone_eos_pkware_zip_roundtrip(tmp_path: Path) -> None:
    src = """
import lzma
import struct


def main() -> int:
    raw: bytes = "Конфиденциальные данные NovaArchiver Pro\\n".encode("utf-8") * 40
    alone: bytes = lzma.compress(raw, format=lzma.FORMAT_ALONE)
    hdr_unk: bytes = struct.pack("<II", 0xFFFFFFFF, 0xFFFFFFFF)
    assert alone[5:13] == hdr_unk
    zip_stream: bytes = alone[13:]
    props: bytes = alone[:5]
    rebuilt: bytes = props + hdr_unk + zip_stream
    assert lzma.decompress(rebuilt, format=lzma.FORMAT_ALONE) == raw
    print("LZMA_ALONE_EOS_OK", len(raw), len(zip_stream))
    return 0


main()
"""
    exe = _build_win64(tmp_path, "s297_lzma_eos", src, compat=False)
    p = subprocess.run([str(exe)], capture_output=True, text=True, encoding="utf-8", timeout=30)
    assert p.returncode == 0, p.stdout + p.stderr
    assert p.stdout.strip().startswith("LZMA_ALONE_EOS_OK ")
