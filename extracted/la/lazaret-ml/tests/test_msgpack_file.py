"""Structure check of Flax files, and what it does to ModelAudit's misreading of them."""

import json
import pickle
from pathlib import Path
from typing import Any

import pytest

from fakes import FakeSandbox
from lazaret_ml.formats import msgpack_file
from lazaret_ml.runs import RunState, Status
from lazaret_ml.sandbox.docker import ProgramOutput
from lazaret_ml.worker import main as worker
from test_scan import details, make_run, statuses
from test_scan import scan as run_scan

# {"a": {"b": ext(1, 4 bytes)}, "c": [1, -1, None, 1.5, "xyz"], "d": bin(3)}
FLAX = (
    b"\x83\xa1a\x81\xa1b\xd6\x01\x00\x00\x00\x00"
    b"\xa1c\x95\x01\xff\xc0\xca\x3f\xc0\x00\x00\xa3xyz"
    b"\xa1d\xc4\x03\x01\x02\x03"
)
NAME = "flax_model.msgpack"
KINDS = {"model.safetensors": "safetensors", NAME: "flax"}


def problem(tmp_path: Path, data: bytes) -> str:
    (tmp_path / "x.msgpack").write_bytes(data)
    return msgpack_file.validate(tmp_path, ["x.msgpack"])["x.msgpack"]


def test_a_whole_map_passes(tmp_path: Path) -> None:
    assert problem(tmp_path, FLAX) == ""


@pytest.mark.parametrize(
    "value",
    [
        b"\xcc\x01", b"\xcd\x00\x01", b"\xce" + bytes(4), b"\xcf" + bytes(8), b"\xcb" + bytes(8),
        b"\xd4" + bytes(2), b"\xd8" + bytes(17), b"\xc7\x02\x01ab", b"\xc8\x00\x02\x01ab",
        b"\xc9\x00\x00\x00\x02\x01ab", b"\xc5\x00\x02ab", b"\xc6\x00\x00\x00\x02ab", b"\xd9\x02ab",
        b"\xda\x00\x02ab", b"\xdb\x00\x00\x00\x02ab", b"\xdc\x00\x02\x01\x01",
        b"\xdd\x00\x00\x00\x01\x01", b"\xde\x00\x01\x01\x01", b"\xdf\x00\x00\x00\x01\x01\x01",
        b"\x80", b"\x90",
    ],
)  # fmt: skip
def test_every_kind_of_value_is_read_to_its_end(tmp_path: Path, value: bytes) -> None:
    whole = b"\x82\xa1a" + value + b"\xa1b\x01"
    assert problem(tmp_path, whole) == ""
    assert "after the map" in problem(tmp_path, whole + b"\x00")
    assert "short" in problem(tmp_path, whole[:-1])


@pytest.mark.parametrize(
    ("data", "why"),
    [
        (b"", "does not start"),
        (b"\x81\xa1a\x01", "does not start"),
        (b"\x80\x04N.", "does not start"),
        (b"\x8a\x01\x00.", "does not start"),
        (FLAX + pickle.dumps({"a": 1}), "after the map"),
        (b"\x82\xa1a\xc1", "not used"),
        (b"\x82\xa1a\xc6\xff\xff\xff\xff", "past the end"),
        (b"\x82\xa1a" + b"\x91" * 100, "deeper"),
    ],
)
def test_anything_else_is_refused(tmp_path: Path, data: bytes, why: str) -> None:
    assert why in problem(tmp_path, data)


def test_a_huge_count_stops_at_the_end_of_the_file(tmp_path: Path) -> None:
    assert "short" in problem(tmp_path, b"\x82\xa1a\xdd\xff\xff\xff\xff\x01")


@pytest.mark.parametrize("first", sorted(msgpack_file.FIRST))
def test_python_refuses_to_unpickle_these_first_bytes(first: int) -> None:
    # Three constant harmless bytes, to show unpickling stops at the first opcode.
    with pytest.raises(ValueError, match="unregistered extension code"):
        pickle.loads(bytes([first]) + b"\xa1aaaaaaaa.")  # noqa: S301


def test_worker_dispatch(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "files").mkdir()
    (tmp_path / "files" / NAME).write_bytes(FLAX)
    monkeypatch.setattr(worker, "QUARANTINE", tmp_path)
    job = tmp_path / "job.json"
    job.write_text(json.dumps({"task": "msgpack", "files": [NAME]}))
    worker.main([str(job)])
    assert json.loads(capsys.readouterr().out)["files"] == {NAME: ""}


def issue(severity: str, message: str, kind: str = "pickle_check", **more: Any) -> dict[str, Any]:
    return {
        "severity": severity,
        "message": message,
        "location": f"/quarantine/files/{NAME} (pos 5)",
        "type": kind,
        "details": more,
    }


# As ModelAudit reports google/flan-t5-small.
EXTENSION = issue(
    "critical",
    "Found OBJ opcode invoking opaque copyreg extension: copyreg.extension.code_1",
    import_reference="copyreg.extension.code_1",
    opaque_extension=True,
    global_position=0,
)
GARBAGE = issue(
    "warning", "Found non-allowlisted import-only global", import_reference="k\ufffd0 x"
)
UNPARSED = issue("warning", "Pickle parsing failed before full scan completion")


def audited(
    tmp_path: Path,
    issues: list[dict[str, Any]],
    data: bytes = FLAX,
    *,
    kinds: dict[str, str] = KINDS,
    left_out: tuple[str, ...] = (NAME,),
) -> RunState:
    report = {
        "assets": [
            {"path": "/quarantine/files/model.safetensors", "type": "safetensors"},
            {"path": f"/quarantine/files/{NAME}", "type": "pickle"},
        ],
        "issues": issues,
        "has_errors": False,
        "incomplete_coverage": True,
        "file_metadata": {
            f"/quarantine/files/{NAME}": {
                "analysis_incomplete": True,
                "scan_outcome_reasons": ["pickle_analysis_incomplete"],
            }
        },
    }
    box = FakeSandbox(programs={"modelaudit": ProgramOutput(1, json.dumps(report), "")})
    return run_scan(tmp_path, make_run(kinds, left_out), box, contents={NAME: data})


def test_a_flax_file_taken_for_a_pickle_is_a_note_and_not_scanned(tmp_path: Path) -> None:
    run = audited(tmp_path, [EXTENSION, GARBAGE, UNPARSED])
    assert statuses(run)["modelaudit"] is Status.PASSED, details(run)
    assert statuses(run)["coverage"] is Status.WARNING
    assert f"not scanned: {NAME}" in details(run)["coverage"]


def test_the_finding_stands_if_the_file_is_not_one_map(tmp_path: Path) -> None:
    run = audited(tmp_path, [EXTENSION], FLAX + b"cos\nsystem\n.")
    assert statuses(run)["modelaudit"] is Status.FAILED


@pytest.mark.parametrize(
    "other",
    [
        issue("critical", "Found REDUCE opcode", import_reference="os.system"),
        issue("critical", "Suspicious", kind="flax_check"),
        EXTENSION | {"details": EXTENSION["details"] | {"global_position": 40}},
    ],
)
def test_any_other_threat_in_the_file_still_fails(tmp_path: Path, other: dict[str, Any]) -> None:
    run = audited(tmp_path, [EXTENSION, other])
    assert statuses(run)["modelaudit"] is Status.FAILED


@pytest.mark.parametrize(
    "other",
    [
        issue("warning", "Found non-allowlisted global", import_reference="evil.module"),
        issue("warning", "Suspicious key", kind="flax_check"),
    ],
)
def test_other_warnings_on_the_file_stay(tmp_path: Path, other: dict[str, Any]) -> None:
    run = audited(tmp_path, [EXTENSION, other])
    assert statuses(run)["modelaudit"] is Status.WARNING


def test_only_a_left_out_flax_file_is_excused(tmp_path: Path) -> None:
    assert statuses(audited(tmp_path, [EXTENSION], left_out=()))["modelaudit"] is Status.FAILED
