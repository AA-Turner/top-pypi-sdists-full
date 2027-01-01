"""Stage 278 tests: `shutil.make_archive` / `unpack_archive` (zip/tar/gztar) and
pure-FASM RFC 5322 / MIME `email` package (`EmailMessage`, `message_from_bytes`,
`email.parser`, RFC 2047 B/Q decoding, multipart binary attachments) with live
two-way CPython interoperability and Linux64 ELF64 cross-compilation.
"""

from __future__ import annotations

import email as py_email
import email.message as py_email_msg
import os
import shutil as py_shutil
import subprocess
import tarfile as py_tarfile
import zipfile as py_zipfile
from pathlib import Path

import pytest

from pyfasmc.compiler import build_file, compile_to_asm

ROOT = Path(__file__).resolve().parents[1]
SDK_DIR = ROOT / "sdk"
HAS_WIN64_FASM = os.name == "nt" and (SDK_DIR / "bin" / "fasm.exe").is_file()


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage278_shutil_archives_cpython_roundtrip_win64(tmp_path: Path) -> None:
    src_dir = tmp_path / "pkg"
    (src_dir / "nested").mkdir(parents=True)
    bin_data = b"ZIPTAR\x00\xfe\xffEND"
    (src_dir / "nested" / "blob.bin").write_bytes(bin_data)
    (src_dir / "readme.txt").write_text("Привет, архив!", encoding="utf-8")

    # CPython-created archives to unpack from compiled Win64 binary.
    py_zip = py_shutil.make_archive(str(tmp_path / "py_a"), "zip", str(src_dir))
    py_tgz = py_shutil.make_archive(str(tmp_path / "py_b"), "gztar", str(src_dir))

    # Malicious zip containing `../evil.txt`.
    evil_zip = tmp_path / "evil.zip"
    with py_zipfile.ZipFile(evil_zip, "w") as zf:
        zf.writestr("../evil.txt", b"bad")

    def _px(p: str | Path) -> str:
        return str(p).replace("\\", "/")

    fasm_zip_base = tmp_path / "fasm_z"
    fasm_tar_base = tmp_path / "fasm_t"
    fasm_tgz_base = tmp_path / "fasm_g"
    ext_zip = tmp_path / "ext_zip"
    ext_tgz = tmp_path / "ext_tgz"

    src = f"""
import shutil
from pathlib import Path


def main() -> None:
    out_z: str = shutil.make_archive("{_px(fasm_zip_base)}", "zip", "{_px(src_dir)}")
    out_t: str = shutil.make_archive("{_px(fasm_tar_base)}", "tar", "{_px(src_dir)}")
    out_g: str = shutil.make_archive("{_px(fasm_tgz_base)}", "gztar", "{_px(src_dir)}")
    print("MADE", out_z.endswith(".zip"), out_t.endswith(".tar"), out_g.endswith(".tar.gz"))

    shutil.unpack_archive("{_px(py_zip)}", "{_px(ext_zip)}")
    shutil.unpack_archive("{_px(py_tgz)}", "{_px(ext_tgz)}")
    b1: bytes = Path("{_px(ext_zip / 'nested' / 'blob.bin')}").read_bytes()
    b2: bytes = Path("{_px(ext_tgz / 'nested' / 'blob.bin')}").read_bytes()
    t1: str = Path("{_px(ext_zip / 'readme.txt')}").read_text(encoding="utf-8")
    print("UNP", b1.hex(), b1 == b2, t1)

    blocked: bool = False
    try:
        shutil.unpack_archive("{_px(evil_zip)}", "{_px(tmp_path / 'bad_zip_out')}")
    except ValueError:
        blocked = True
    print("EVIL_ZIP_BLOCKED", blocked)


if __name__ == "__main__":
    main()
"""
    entry = tmp_path / "s278_arch.py"
    exe = tmp_path / "s278_arch.exe"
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
        "MADE True True True",
        f"UNP {bin_data.hex()} True Привет, архив!",
        "EVIL_ZIP_BLOCKED True",
    ]
    assert not (tmp_path / "evil.txt").exists()

    # Verify CPython reads all 3 archives produced by compiled Win64 binary.
    with py_zipfile.ZipFile(str(fasm_zip_base) + ".zip", "r") as zf:
        assert zf.read("nested/blob.bin") == bin_data
        assert zf.read("readme.txt").decode("utf-8") == "Привет, архив!"
    with py_tarfile.open(str(fasm_tar_base) + ".tar", "r:") as tf:
        f_b = tf.extractfile("nested/blob.bin")
        assert f_b is not None and f_b.read() == bin_data
    with py_tarfile.open(str(fasm_tgz_base) + ".tar.gz", "r:gz") as tf:
        f_t = tf.extractfile("readme.txt")
        assert f_t is not None and f_t.read().decode("utf-8") == "Привет, архив!"


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage278_email_mime_cpython_roundtrip_win64(tmp_path: Path) -> None:
    att_bytes = b"ATT\x00DATA\xfe\xff!" * 12

    # 1. Build multipart email with UTF-8 subject and binary attachment using CPython.
    py_msg = py_email_msg.EmailMessage()
    py_msg["From"] = "alice@example.com"
    py_msg["To"] = "bob@example.com"
    py_msg["Subject"] = "Отчёт 2027"
    py_msg.set_content("Привет из CPython!\nLine 2")
    py_msg.add_attachment(
        att_bytes,
        maintype="application",
        subtype="octet-stream",
        filename="report.bin",
    )
    py_eml = tmp_path / "from_py.eml"
    py_eml.write_bytes(py_msg.as_bytes())

    # 2. Also test RFC 2047 Q-encoded header + folded continuation line.
    q_eml = tmp_path / "q_enc.eml"
    q_eml.write_bytes(
        b"From: sender@example.com\r\n"
        b"Subject: =?utf-8?Q?Hi_there?= \r\n"
        b" continued\r\n"
        b"Content-Type: text/plain; charset=utf-8\r\n"
        b"\r\n"
        b"plain body\r\n"
    )

    out_eml = tmp_path / "from_fasm.eml"

    def _px(p: Path) -> str:
        return str(p).replace("\\", "/")

    src = f"""
import email
from email.parser import BytesParser
from pathlib import Path


def main() -> None:
    raw: bytes = Path("{_px(py_eml)}").read_bytes()
    bp: BytesParser = BytesParser()
    parsed: email.EmailMessage = bp.parsebytes(raw)
    print("SUBJ", parsed["Subject"])
    print("MULTI", parsed.is_multipart(), parsed.get_content_type())
    parts: list[email.EmailMessage] = parsed.get_payload()
    print("PARTS", len(parts))
    print("BODY", parts[0].get_content().replace("\\n", "|"))
    print("ATT_FN", parts[1].get_filename())
    print("ATT_EQ", len(parts[1].get_payload_bytes()), parts[1].get_payload_bytes().hex()[:18])

    q_raw: bytes = Path("{_px(q_eml)}").read_bytes()
    qm: email.EmailMessage = email.message_from_bytes(q_raw)
    print("Q_SUBJ", qm.get("Subject"))

    out: email.EmailMessage = email.EmailMessage()
    out["From"] = "fasm@example.com"
    out["To"] = "dest@example.com"
    out["Subject"] = "Привет из FASM"
    out.set_content("Тело письма (UTF-8)")
    out.add_attachment(
        b"\\x00\\x01BIN\\xfe\\xff" * 4,
        maintype="application",
        subtype="octet-stream",
        filename="data.bin",
    )
    print("WALK", len(out.walk()))
    Path("{_px(out_eml)}").write_bytes(out.as_bytes())


if __name__ == "__main__":
    main()
"""
    entry = tmp_path / "s278_email.py"
    exe = tmp_path / "s278_email.exe"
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
        "SUBJ Отчёт 2027",
        "MULTI True multipart/mixed",
        "PARTS 2",
        "BODY Привет из CPython!|Line 2|",
        "ATT_FN report.bin",
        f"ATT_EQ {len(att_bytes)} {att_bytes.hex()[:18]}",
        "Q_SUBJ Hi there continued",
        "WALK 3",
    ]

    # 3. Verify CPython parses the MIME message produced by compiled Win64 binary.
    parsed_back = py_email.message_from_bytes(out_eml.read_bytes())
    assert parsed_back["From"] == "fasm@example.com"
    assert parsed_back["To"] == "dest@example.com"
    raw_subj = parsed_back["Subject"]
    from email.header import decode_header, make_header

    assert str(make_header(decode_header(raw_subj))) == "Привет из FASM"
    assert parsed_back.is_multipart()
    py_payload = parsed_back.get_payload()
    assert isinstance(py_payload, list)
    assert len(py_payload) == 2
    txt_part = py_payload[0]
    att_part = py_payload[1]
    assert isinstance(txt_part, py_email_msg.Message)
    assert isinstance(att_part, py_email_msg.Message)
    txt_raw = txt_part.get_payload(decode=True)
    assert isinstance(txt_raw, bytes)
    assert txt_raw.decode("utf-8") == "Тело письма (UTF-8)"
    assert att_part.get_filename() == "data.bin"
    assert att_part.get_payload(decode=True) == b"\x00\x01BIN\xfe\xff" * 4


def test_stage278_linux64_cross_compile_shutil_archive_and_email() -> None:
    src = """
import email
import shutil


def main() -> None:
    m: email.EmailMessage = email.EmailMessage()
    m["Subject"] = "Ping"
    m.set_content("Hello")
    raw: bytes = m.as_bytes()
    out: str = shutil.make_archive("/tmp/demo", "gztar", "/tmp/src")
    shutil.unpack_archive(out, "/tmp/dst")
    print(len(raw), len(out))


if __name__ == "__main__":
    main()
"""
    _ir, res = compile_to_asm(
        src, target="linux64", opt_level=2, sdk_path=SDK_DIR, compat=False
    )
    assert "format ELF64" in res.asm
    assert "mod_shutil__make_archive" in res.asm
    assert "mod_shutil__unpack_archive" in res.asm
    assert "mod_email__message__EmailMessage" in res.asm
