"""Stage 294 tests: walrus-in-lambda fix, tuple-list lambda defunctionalization,
compat `bytearray`/`memoryview`, native `int.from_bytes`/`int.to_bytes`,
`list[int].extend(bytes)`, `bytes(tuple[int])`, `bytes.join()`, `Counter(bytes|list[int]|Any)`,
`hmac.new(..., hashlib.*)`, `struct.unpack_from` with `Ns` bytes fields, uint64 `struct.pack`,
`zipfile` `ZipInfo`/`open`/`open_info`/`writestr(bytes)` + ZipCrypto decrypt,
`io.BytesIO`/`StringIO` `__enter__`/`__exit__`/`seek(pos, whence)`,
native `FileSeek` (`file.seek`/`file.tell` on Win64 & Linux64),
polymorphic `shutil.copyfileobj`, `Optional[Callable]` bound-method lowering,
and `--compat` heterogeneous tuple `for`-loop unrolling.
"""

from __future__ import annotations

import hashlib
import hmac as py_hmac
import os
import struct
import subprocess
import zipfile as py_zipfile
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
def test_stage294_native_binary_and_file_seek_strict_win64(tmp_path: Path) -> None:
    bin_path = tmp_path / "seek_test.bin"
    bin_s = str(bin_path).replace("\\", "\\\\")

    src = f"""
def main() -> int:
    # 1. int.from_bytes / int.to_bytes (big, little, signed)
    b_be: bytes = (0x01020304).to_bytes(4, "big")
    b_le: bytes = (0x01020304).to_bytes(4, "little")
    b_neg: bytes = (-5).to_bytes(2, "big", signed=True)
    print(
        "IB",
        int.from_bytes(b_be, "big"),
        int.from_bytes(b_le, "little"),
        int.from_bytes(b_neg, "big", signed=True),
    )

    # 2. bytes(tuple[int, ...]) and bytes.join()
    t1: tuple[int, int, int] = (65, 66, 67)
    joined: bytes = b"-".join([bytes(t1), b"XY", b"Z"])
    print("BJ", joined.decode())

    # 3. list[int].extend(bytes)
    acc: list[int] = [1, 2]
    acc.extend(b"\\x03\\x04")
    print("LE", len(acc), acc[2], acc[3])

    # 4. Native OS FileSeek: file.tell() and file.seek(off, whence=0|1|2)
    with open("{bin_s}", "wb") as wf:
        p0: int = wf.tell()
        wf.write(b"0123456789ABCDEF")
        p1: int = wf.tell()
    with open("{bin_s}", "rb") as rf:
        rf.seek(4)
        c1: bytes = rf.read(4)
        rf.seek(2, 1)
        c2: bytes = rf.read(3)
        pos_mid: int = rf.tell()
        rf.seek(-4, 2)
        c3: bytes = rf.read(4)
    print("SK", p0, p1, c1.decode(), c2.decode(), pos_mid, c3.decode())
    return 0


main()
"""
    exe = _build_win64(tmp_path, "stage294_strict", src, compat=False)
    proc = subprocess.run([str(exe)], capture_output=True, text=True, check=False)
    assert proc.returncode == 0, proc.stderr + proc.stdout
    assert proc.stdout.strip().splitlines() == [
        f"IB {0x01020304} {0x01020304} -5",
        "BJ ABC-XY-Z",
        "LE 4 3 4",
        "SK 0 16 4567 ABC 13 CDEF",
    ]


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage294_compat_pipeline_walrus_counter_hmac_struct_zip_win64(tmp_path: Path) -> None:
    out_zip = tmp_path / "out.zip"
    out_copy = tmp_path / "copied.bin"
    out_zip_s = str(out_zip).replace("\\", "\\\\")
    out_copy_s = str(out_copy).replace("\\", "\\\\")

    src = f"""
import hashlib
import hmac
import io
import shutil
import struct
import zipfile
from collections import Counter
from typing import Callable, List, Optional, Tuple


class Codec:
    @staticmethod
    def enc(d: bytes) -> bytes:
        out = bytearray(len(d))
        mv = memoryview(d)
        for i in range(len(d)):
            out[i] = mv[i:i + 1][0] ^ 0x5A
        return bytes(out)

    @staticmethod
    def dec(c: bytes) -> bytes:
        out = bytearray()
        for b in c:
            out.append(b ^ 0x5A)
        return bytes(out)


class App:
    def __init__(self) -> None:
        self.last_msg = ""

    def _on_prog(self, pct: float, msg: str) -> None:
        self.last_msg = msg

    def run_all(self, data: bytes, progress_cb: Optional[Callable[[float, str], None]] = None):
        if progress_cb:
            progress_cb(50.0, "half")
        pipelines: List[Tuple[str, Callable[[bytes], Tuple[bytes, bytes]]]] = [
            ("RAW", lambda d: (d, d)),
            ("XOR", lambda d: ((c := Codec.enc(d)), Codec.dec(c))),
        ]
        ok_cnt = 0
        for _idx, (pname, fn) in enumerate(pipelines):
            comp, rest = fn(data)
            if rest == data and len(comp) == len(data):
                ok_cnt += 1
        return ok_cnt


def check_struct_and_hmac():
    packed = struct.pack("<HHH2sBH", 0x9901, 7, 2, b"AE", 3, 8)
    tag, sz, vver, vid, strength, actual = struct.unpack_from("<HHH2sBH", packed, 0)
    u64_max = struct.pack("<Q", 0xFFFFFFFFFFFFFFFF)
    mac = hmac.new(b"secret", b"payload", hashlib.sha256).hexdigest()
    mac1 = hmac.new(b"secret", b"payload", hashlib.sha1).hexdigest()
    return (
        tag, sz, vver, vid.decode(), strength, actual,
        len(u64_max), u64_max[0], mac[:12], mac1[:12],
    )


def check_counter_and_copy(raw_f: io.BufferedReader):
    data = raw_f.read()
    c_b = Counter(data)
    c_l = Counter([1, 2, 1, 1, 3])
    return len(c_b), next(iter(c_l)), c_l[1]


def main() -> int:
    app = App()
    ok_cnt = app.run_all(b"HelloNova", progress_cb=app._on_prog)
    print("PL", ok_cnt, app.last_msg)

    t_res = check_struct_and_hmac()
    print(
        "SH", t_res[0], t_res[1], t_res[2], t_res[3], t_res[4],
        t_res[5], t_res[6], t_res[7], t_res[8], t_res[9],
    )

    # zipfile writestr(bytes), ZipInfo attrs, open(info), shutil.copyfileobj -> bfile
    with zipfile.ZipFile("{out_zip_s}", "w") as zf:
        zf.writestr("dir/", b"")
        zf.writestr("a.bin", b"AABCDA")
    with zipfile.ZipFile("{out_zip_s}", "r") as zf2:
        for info in zf2.infolist():
            if info.is_dir():
                print("ZD", info.filename)
            else:
                with zf2.open(info, "r") as src:
                    with open("{out_copy_s}", "wb") as dst:
                        shutil.copyfileobj(src, dst)
                print("ZF", info.filename, info.file_size, info.CRC & 0xFFFFFFFF)

    with open("{out_copy_s}", "rb") as rf:
        n_cb, first_k, ones = check_counter_and_copy(rf)
    print("CC", n_cb, first_k, ones)

    # Heterogeneous tuple loop in --compat
    pair = (10, "hi")
    seen = []
    for item in pair:
        seen.append(str(item))
    print("HT", ",".join(seen))
    return 0


main()
"""
    exe = _build_win64(tmp_path, "stage294_compat", src, compat=True)
    proc = subprocess.run([str(exe)], capture_output=True, text=True, check=False)
    assert proc.returncode == 0, proc.stderr + proc.stdout
    exp_mac256 = py_hmac.new(b"secret", b"payload", hashlib.sha256).hexdigest()[:12]
    exp_mac1 = py_hmac.new(b"secret", b"payload", hashlib.sha1).hexdigest()[:12]
    with py_zipfile.ZipFile(out_zip, "r") as host_zf:
        assert host_zf.read("a.bin") == b"AABCDA"
        exp_crc = host_zf.getinfo("a.bin").CRC & 0xFFFFFFFF
    assert out_copy.read_bytes() == b"AABCDA"
    assert proc.stdout.strip().splitlines() == [
        "PL 2 half",
        f"SH {0x9901} 7 2 AE 3 8 8 255 {exp_mac256} {exp_mac1}",
        "ZD dir/",
        f"ZF a.bin 6 {exp_crc}",
        "CC 4 1 3",
        "HT 10,hi",
    ]


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage294_zipcrypto_decrypt_interop_win64(tmp_path: Path) -> None:
    # Build a ZipCrypto-encrypted archive (matches PKWARE APPNOTE 6.1.5) via pure Python helper.
    payload_plain = b"Secret NovaArchiver Payload!"
    crc_val = __import__("zlib").crc32(payload_plain) & 0xFFFFFFFF
    tbl = []
    for i in range(256):
        c = i
        for _ in range(8):
            c = ((c >> 1) ^ 0xEDB88320) if (c & 1) else (c >> 1)
        tbl.append(c & 0xFFFFFFFF)

    def _enc(raw: bytes, pwd: bytes, crc_v: int) -> bytes:
        k0, k1, k2 = 0x12345678, 0x23456789, 0x34567890
        for b in pwd:
            k0 = (k0 >> 8) ^ tbl[(k0 ^ b) & 0xFF]
            k1 = ((k1 + (k0 & 0xFF)) * 134775813 + 1) & 0xFFFFFFFF
            k2 = (k2 >> 8) ^ tbl[(k2 ^ (k1 >> 24)) & 0xFF]
        hdr = b"\x01\x02\x03\x04\x05\x06\x07\x08\x09\x0a\x0b" + bytes([(crc_v >> 24) & 0xFF])
        out = bytearray()
        for p in hdr + raw:
            t = (k2 | 2) & 0xFFFF
            out.append(p ^ (((t * (t ^ 1)) >> 8) & 0xFF))
            k0 = (k0 >> 8) ^ tbl[(k0 ^ p) & 0xFF]
            k1 = ((k1 + (k0 & 0xFF)) * 134775813 + 1) & 0xFFFFFFFF
            k2 = (k2 >> 8) ^ tbl[(k2 ^ (k1 >> 24)) & 0xFF]
        return bytes(out)

    enc_data = _enc(payload_plain, b"Pass99", crc_val)
    fn_b = b"secret.txt"
    lh = struct.pack(
        "<IHHHHHIIIHH",
        0x04034B50, 20, 0x0801, 0, 0, 0, crc_val, len(enc_data), len(payload_plain), len(fn_b), 0
    ) + fn_b + enc_data
    cd = struct.pack(
        "<IHHHHHHIIIHHHHHII",
        0x02014B50, 20, 20, 0x0801, 0, 0, 0, crc_val, len(enc_data), len(payload_plain),
        len(fn_b), 0, 0, 0, 0, 0, 0
    ) + fn_b
    eocd = struct.pack("<IHHHHIIH", 0x06054B50, 0, 0, 1, 1, len(cd), len(lh), 0)
    zpath = tmp_path / "enc.zip"
    zpath.write_bytes(lh + cd + eocd)
    zpath_s = str(zpath).replace("\\", "\\\\")

    src = f"""
import zipfile


def main() -> int:
    with zipfile.ZipFile("{zpath_s}", "r") as zf:
        bad = 0
        try:
            with zf.open("secret.txt", "r", pwd=b"Wrong"):
                pass
        except RuntimeError:
            bad = 1
        with zf.open("secret.txt", "r", pwd=b"Pass99") as f:
            txt: str = f.read().decode()
        print("ZC", bad, txt)
    return 0


main()
"""
    exe = _build_win64(tmp_path, "stage294_zipcrypto", src, compat=False)
    proc = subprocess.run([str(exe)], capture_output=True, text=True, check=False)
    assert proc.returncode == 0, proc.stderr + proc.stdout
    assert proc.stdout.strip() == "ZC 1 Secret NovaArchiver Payload!"


@pytest.mark.skipif(not HAS_LINUX64_FASM, reason="FASM not available for linux64 cross-asm")
def test_stage294_linux64_elf64(tmp_path: Path) -> None:
    src = """
def main() -> int:
    b: bytes = (0x123456).to_bytes(4, "big")
    v: int = int.from_bytes(b, "big")
    j: bytes = b",".join([b"a", b"b"])
    with open("/tmp/x.bin", "rb") as f:
        p: int = f.tell()
        f.seek(4, 1)
    print(v, j.decode(), p)
    return 0


main()
"""
    py_path = tmp_path / "s294_linux.py"
    out_path = tmp_path / "s294_linux"
    py_path.write_text(src, encoding="utf-8")
    res = build_file(
        py_path,
        out_path,
        target="linux64",
        opt_level=2,
        sdk_path=SDK_DIR,
        cache_dir=tmp_path / "cache",
        use_cache=False,
        compat=False,
    )
    assert res.assemble_result.output_path.read_bytes()[:4] == b"\x7fELF"
