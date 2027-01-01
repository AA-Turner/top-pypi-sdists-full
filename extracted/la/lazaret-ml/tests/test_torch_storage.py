"""Weights ModelAudit takes for a pickle: what is a note, and what still fails."""

import json
import pickle
import struct
import zipfile
from pathlib import Path
from typing import Any

import pytest

from fakes import FakeSandbox
from lazaret_ml.formats import torch_storage
from lazaret_ml.runs import RunState, Status
from lazaret_ml.sandbox.docker import ProgramOutput
from lazaret_ml.worker import main as worker
from test_scan import details, make_run, statuses
from test_scan import scan as run_scan

NAME = "pytorch_model.bin"
MEMBER = "archive/data/0"
KINDS = {"model.safetensors": "safetensors", NAME: "pytorch-pickle"}
# The first bytes of the weight that got cross-encoder/ms-marco-MiniLM-L6-v2 blocked: "C"
# starts a pickled byte string. Then "\x82:", an extension number nobody registered.
NUMBERS = bytes.fromhex("4394003c4a39f13c2b5bbe3c41b97a3c") * 16 + b"\x82:.." * 4
EXT_AT = NUMBERS.index(b"\x82:")
EVIL = b"cos\nsystem\n(S'id'\ntR."


def state_dict(count: int, key: str = "0") -> bytes:
    """What torch.save writes for {"w": a float32 tensor of ``count`` numbers}."""
    return (
        b"\x80\x02}X\x01\x00\x00\x00wctorch._utils\n_rebuild_tensor_v2\n("
        b"(X\x07\x00\x00\x00storagectorch\nFloatStorage\nX\x01\x00\x00\x00"
        + key.encode()
        + b"X\x03\x00\x00\x00cpuJ"
        + struct.pack("<i", count)
        + b"tQK\x00J"
        + struct.pack("<i", count)
        + b"\x85K\x01\x85\x89ccollections\nOrderedDict\n)RtRs."
    )


def checkpoint(path: Path, numbers: bytes = NUMBERS, pkl: bytes | None = None) -> bytes:
    path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(path, "w") as zf:
        zf.writestr("archive/data.pkl", pkl or state_dict(len(numbers) // 4))
        zf.writestr(MEMBER, numbers)
        zf.writestr("archive/data/1", NUMBERS)
    return path.read_bytes()


def explain(tmp_path: Path, starts: list[int], member: str = MEMBER, **more: Any) -> str:
    checkpoint(tmp_path / NAME, **more)
    return torch_storage.explain(tmp_path, {NAME: {member: starts}})[NAME][member]


def test_numbers_that_only_look_like_a_pickle_are_explained(tmp_path: Path) -> None:
    assert explain(tmp_path, [0, 57, EXT_AT]) == ""


def pad(data: bytes) -> bytes:
    return data + b"\x00" * (-len(data) % 4)


@pytest.mark.parametrize(
    ("numbers", "starts"),
    [
        (pad(EVIL), []),
        (pad(b"\x00" * 8 + EVIL), [8]),
        (pad(EVIL[:-1] + b"\xff"), [0]),  # runs its call, then breaks
        (pad(b"\x00" * 8 + b"Pid\n."), [8]),  # asks the loader for an object
        (pad(b"\x80\x04\x8c\x02os\x8c\x06system\x93."), [0]),
    ],
)
def test_a_pickle_that_looks_something_up_is_not(
    tmp_path: Path, numbers: bytes, starts: list[int]
) -> None:
    assert "looks something up" in explain(tmp_path, starts, numbers=numbers)


def test_the_entry_must_be_the_numbers_of_a_tensor(tmp_path: Path) -> None:
    # Entry 1 is in the archive, but data.pkl never mentions it.
    assert explain(tmp_path, [0], "archive/data/1") == "not the numbers of a tensor"
    assert explain(tmp_path, [0], "archive/data.pkl") == "not the numbers of a tensor"
    wrong_size = state_dict(len(NUMBERS) // 4 - 1)
    assert "cannot read the checkpoint" in explain(tmp_path, [0], pkl=wrong_size)
    assert "cannot read the checkpoint" in explain(tmp_path, [0], pkl=EVIL)


def test_odd_input_is_never_explained(tmp_path: Path) -> None:
    for starts in ([len(NUMBERS)], [-1], list(range(100))):
        assert "positions" in explain(tmp_path, starts)
    (tmp_path / "broken.bin").write_bytes(b"PK\x03\x04 no archive")
    jobs = {"broken.bin": {MEMBER: [0]}, "missing.bin": {MEMBER: [0]}, "../x": {MEMBER: [0]}}
    assert all(found[MEMBER] for found in torch_storage.explain(tmp_path, jobs).values())


def test_worker_dispatch(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    checkpoint(tmp_path / "files" / NAME)
    monkeypatch.setattr(worker, "QUARANTINE", tmp_path)
    job = tmp_path / "job.json"
    job.write_text(json.dumps({"task": "torch-storages", "files": {NAME: {MEMBER: [57]}}}))
    worker.main([str(job)])
    assert json.loads(capsys.readouterr().out)["files"] == {NAME: {MEMBER: ""}}


def issue(severity: str, message: str, where: str, member: str = MEMBER, **more: Any) -> Any:
    return {
        "severity": severity,
        "message": message,
        "location": f"/quarantine/files/{NAME}:{member} ({where})",
        "type": "pickle_check",
        "details": more,
    }


# As ModelAudit reports cross-encoder/ms-marco-MiniLM-L6-v2.
UNFINISHED = issue(
    "critical",
    "Nested pickle analysis did not complete",
    "nested raw pickle at pos 57",
    nested_encoding="raw",
    nested_status="inconclusive",
)
EXTENSION = issue(
    "warning",
    "Encountered EXT1 extension reference code_58; extension resolution is opaque",
    f"follow-on pickle stream at pos {EXT_AT}) (pos 3624",
    opcode="EXT1",
    symbol="copyreg.extension.code_58",
)
UNPARSED = issue(
    "warning",
    "Pickle parsing failed before full scan completion",
    "pos 272",
    category="parse_error",
    parsing_failed=True,
)
ALL = [UNFINISHED, EXTENSION, UNPARSED]


def audited(
    tmp_path: Path,
    issues: list[Any],
    *,
    left_out: tuple[str, ...] = (NAME,),
    **more: Any,
) -> RunState:
    report = {
        "assets": [
            {"path": "/quarantine/files/model.safetensors", "type": "safetensors"},
            {"path": f"/quarantine/files/{NAME}", "type": "pytorch"},
        ],
        "issues": issues,
        "has_errors": False,
        "incomplete_coverage": True,
        "file_metadata": {
            f"/quarantine/files/{NAME}": {
                "analysis_incomplete": True,
                "scan_outcome_reasons": ["nested_pickle_incomplete"],
            }
        },
    }
    box = FakeSandbox(programs={"modelaudit": ProgramOutput(1, json.dumps(report), "")})
    data = checkpoint(tmp_path / "made" / NAME, **more)
    return run_scan(tmp_path, make_run(KINDS, left_out), box, contents={NAME: data})


def test_weights_taken_for_a_pickle_are_notes(tmp_path: Path) -> None:
    run = audited(tmp_path, ALL)
    assert statuses(run)["modelaudit"] is Status.PASSED, details(run)


def test_the_findings_stand_when_the_worker_cannot_explain_them(tmp_path: Path) -> None:
    run = audited(tmp_path, ALL, numbers=pad(b"\x00" * 57 + EVIL))
    assert statuses(run)["modelaudit"] is Status.FAILED


@pytest.mark.parametrize(
    "other",
    [
        issue("critical", "Found REDUCE opcode", "pos 9", import_reference="os.system"),
        UNFINISHED | {"location": f"/quarantine/files/{NAME}:archive/data/1 (pos 0)"},
        UNFINISHED | {"details": UNFINISHED["details"] | {"nested_status": "malicious"}},
        UNFINISHED | {"details": UNFINISHED["details"] | {"nested_encoding": "base64"}},
        UNFINISHED | {"type": "pytorch_zip_check"},
    ],
)
def test_any_other_threat_still_fails(tmp_path: Path, other: dict[str, Any]) -> None:
    # Several of these carry the same words as the explained finding.
    assert statuses(audited(tmp_path, [*ALL, other]))["modelaudit"] is Status.FAILED


def test_an_unexplained_entry_does_not_hide_behind_another(tmp_path: Path) -> None:
    other = issue(
        "critical",
        UNFINISHED["message"],
        "nested raw pickle at pos 57",
        "archive/data/1",
        **UNFINISHED["details"],
    )
    assert statuses(audited(tmp_path, [*ALL, other]))["modelaudit"] is Status.FAILED


def test_a_kept_file_is_not_excused(tmp_path: Path) -> None:
    assert statuses(audited(tmp_path, ALL, left_out=()))["modelaudit"] is Status.FAILED


def test_python_stops_at_an_unregistered_extension() -> None:
    with pytest.raises(ValueError, match="unregistered extension code"):
        pickle.loads(b"\x82:.")  # noqa: S301 - our own bytes
