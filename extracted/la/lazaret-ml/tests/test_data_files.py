"""Strict checks of data files: JSON, text and SentencePiece models, on synthetic samples."""

import hashlib
import os
import struct
import urllib.request
from pathlib import Path

import pytest

from fakes import CONFIG, FakeSandbox
from lazaret_ml.formats.data_files import validate
from lazaret_ml.runs import Status
from lazaret_ml.steps.scan import run_scan
from test_scan import details, make_run, quarantine_with, statuses

# Protobuf wire format, written by hand.


def varint(value: int) -> bytes:
    out = b""
    while True:
        byte = value & 0x7F
        value >>= 7
        if value:
            out += bytes([byte | 0x80])
        else:
            return out + bytes([byte])


def tag(number: int, wire: int) -> bytes:
    return varint(number << 3 | wire)


def message(number: int, body: bytes) -> bytes:
    return tag(number, 2) + varint(len(body)) + body


def piece(text: str | bytes, kind: int = 1, score: float = -1.0) -> bytes:
    raw = text.encode() if isinstance(text, str) else text
    body = message(1, raw) + tag(2, 5) + struct.pack("<f", score)
    if kind != 1:
        body += tag(3, 0) + varint(kind)
    return message(1, body)


TRAINER = message(2, tag(3, 0) + varint(32000) + message(5, b"unigram"))
NORMALIZER = message(3, message(1, b"nmt_nfkc") + message(2, b"\x00\x01\x02charsmap"))
MODEL = piece("<unk>", 2, 0.0) + piece("<s>", 3, 0.0) + piece("▁the") + TRAINER + NORMALIZER


def check(tmp_path: Path, files: dict[str, bytes]) -> dict[str, dict[str, object]]:
    for name, data in files.items():
        (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / name).write_bytes(data)
    result = validate(tmp_path, list(files))
    return {f["path"]: f for f in result["files"]}


def errors(tmp_path: Path, name: str, data: bytes) -> list[str]:
    report = check(tmp_path, {name: data})[name]
    assert report["ok"] is (report["errors"] == [])
    found = report["errors"]
    assert isinstance(found, list)
    return [str(e) for e in found]


def test_clean_files_pass(tmp_path: Path) -> None:
    reports = check(
        tmp_path,
        {
            "tokenizer.json": b'{"model": {"vocab": {"a": 0, "\\u00e9": 1}}, "x": [1, 2.5]}',
            "merges.txt": b"#version: 0.2\n\xc4\xa0 t\r\n",
            "chat_template.jinja": b"{{ messages }}\t\n",
            "tokenizer.model": MODEL,
        },
    )
    for name, report in reports.items():
        assert report["ok"] is True, (name, report)
        assert report["warnings"] == []
    assert reports["tokenizer.model"]["format"] == "sentencepiece"


@pytest.mark.parametrize(
    ("data", "expected"),
    [
        (b'{"a": 1, "a": 2}', "'a' appears twice"),
        (b'{"a": {"b": 1, "b": 1}}', "'b' appears twice"),
        (b'{"a": NaN}', "NaN is not valid JSON"),
        (b'{"a": -Infinity}', "-Infinity is not valid JSON"),
        (b'{"a": "\\ud800"}', "unpaired surrogate"),
        (b'{"\\udfff": 1}', "unpaired surrogate"),
        (b"\xef\xbb\xbf{}", "byte order mark"),
        (b'{"a": "\xff"}', "not UTF-8"),
        (b'{"a": 1} trailing', "not JSON"),
        (b"[" * 200 + b"]" * 200, "nested more than 128"),
        (b"[" * 100_000 + b"]" * 100_000, "nested too deeply"),
    ],
)
def test_bad_json_fails(tmp_path: Path, data: bytes, expected: str) -> None:
    found = errors(tmp_path, "config.json", data)
    assert found and expected in found[0], found


def test_text_files(tmp_path: Path) -> None:
    assert "NUL character" in errors(tmp_path, "vocab.txt", b"a\nb\x00\n")[0]
    assert "not UTF-8" in errors(tmp_path, "merges.txt", b"a \xff\n")[0]
    report = check(tmp_path, {"vocab.txt": b"\xef\xbb\xbfa\x1b[31m\nb\x7f\n"})["vocab.txt"]
    assert report["ok"] is True
    assert report["warnings"] == [
        "starts with a byte order mark",
        "control characters U+001B, U+007F",
    ]


@pytest.mark.parametrize(
    ("data", "expected"),
    [
        (MODEL + b"\x00", "field number 0"),
        (MODEL + b"\x0a\x05ab", "runs past the end"),
        (MODEL + b"\xff", "truncated varint"),
        (MODEL + tag(6, 2) + varint(0), "ModelProto has no field 6"),
        (MODEL + tag(200, 2) + varint(0), "ModelProto has no field 200"),
        (MODEL + tag(2, 0) + varint(1), "wrong wire type"),
        (MODEL + tag(7, 3), "wire type 3"),
        (MODEL + TRAINER, "trainer_spec appears twice"),
        (MODEL + message(4, b"\x0a\x09short"), "runs past the end"),
        (MODEL + piece("▁the"), "appears twice (ids 2, 3)"),
        (MODEL + piece(b"\xff\xfe"), "is not UTF-8"),
        (MODEL + piece("x", 9), "unknown type 9"),
        (MODEL + message(1, message(1, b"y") + tag(4, 0) + varint(1)), "unknown field 4"),
        (MODEL + message(1, tag(2, 5) + b"\x00" * 4), "is empty"),
        (MODEL + piece("<unk2>", 2), "2 unknown pieces"),
        (TRAINER, "has no pieces"),
        (piece("a") + piece("b"), "0 unknown pieces"),
        (MODEL + b"\x80" * 11, "longer than 10 bytes"),
        (b"\x0a" + b"\xff" * 9 + b"\x02", "longer than 64 bits"),
    ],
)
def test_bad_sentencepiece_fails(tmp_path: Path, data: bytes, expected: str) -> None:
    found = errors(tmp_path, "tokenizer.model", data)
    assert found and expected in found[0], found


def test_other_files_fail_closed(tmp_path: Path) -> None:
    assert errors(tmp_path, "weights.dat", b"x") == ["no check for this kind of file"]
    assert errors(tmp_path, "too/big.json", b"{}") == []
    assert check_missing(tmp_path) == "not a regular file"


def check_missing(tmp_path: Path) -> str:
    result = validate(tmp_path, ["missing.json"])
    return str(result["files"][0]["errors"][0])


def test_scan_fails_on_a_bad_data_file(tmp_path: Path) -> None:
    result = {
        "task": "data-files",
        "ok": False,
        "files": [
            {
                "path": "config.json",
                "ok": False,
                "format": "json",
                "errors": ["key 'a' appears twice in one object"],
                "warnings": [],
            }
        ],
    }
    run = make_run({"model.safetensors": "safetensors", "config.json": "data"}, left_out=())
    run_scan(run, CONFIG, FakeSandbox(data_files_result=result), quarantine_with(tmp_path, run))
    assert statuses(run)["headers"] is Status.FAILED
    assert "config.json: key 'a' appears twice" in details(run)["headers"]


def test_scan_warns_on_control_characters(tmp_path: Path) -> None:
    result = {
        "task": "data-files",
        "ok": True,
        "files": [
            {
                "path": "config.json",
                "ok": True,
                "format": "text",
                "errors": [],
                "warnings": ["control characters U+001B"],
            }
        ],
    }
    run = make_run({"model.safetensors": "safetensors", "config.json": "data"}, left_out=())
    run_scan(run, CONFIG, FakeSandbox(data_files_result=result), quarantine_with(tmp_path, run))
    assert statuses(run)["headers"] is Status.WARNING
    assert statuses(run)["coverage"] is Status.PASSED


def test_coverage_needs_every_data_file_checked(tmp_path: Path) -> None:
    result = {"task": "data-files", "ok": True, "files": []}
    run = make_run({"model.safetensors": "safetensors", "config.json": "data"}, left_out=())
    run_scan(run, CONFIG, FakeSandbox(data_files_result=result), quarantine_with(tmp_path, run))
    assert statuses(run)["headers"] is Status.FAILED
    assert "skipped a file" in details(run)["headers"]
    assert "config.json (not read by headers)" in details(run)["coverage"]


# A real SentencePiece model from the Hub, pinned. Needs the network, so it runs with the
# sandbox tests.
LLAMA_TOKENIZER = (
    "https://huggingface.co/hf-internal-testing/llama-tokenizer/resolve/"
    "d02ad6cb9dd2c2296a6332199fa2fdca5938fef0/tokenizer.model"
)
LLAMA_SHA256 = "9e556afd44213b6bd1be2b850ebbbd98f5481437a8021afaf58ee7fb1818d347"


@pytest.mark.sandbox
@pytest.mark.skipif(
    os.environ.get("LAZARET_SANDBOX_TESTS") != "1",
    reason="set LAZARET_SANDBOX_TESTS=1 to fetch the real tokenizer",
)
def test_a_real_sentencepiece_model_passes(tmp_path: Path) -> None:
    with urllib.request.urlopen(LLAMA_TOKENIZER, timeout=60) as response:
        data = response.read()
    assert hashlib.sha256(data).hexdigest() == LLAMA_SHA256
    report = check(tmp_path, {"tokenizer.model": data})["tokenizer.model"]
    assert report["ok"] is True, report
