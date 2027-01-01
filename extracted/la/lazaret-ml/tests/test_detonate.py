"""Pickle detonation. Every payload here is synthetic and harmless: it lists a folder,
runs ``exec`` on ``1+1`` or writes a file under the test's temp folder, which is enough
for the audit hook to catch."""

import io
import json
import struct
import sys
import zipfile
from pathlib import Path
from typing import Any

import pytest
from pydantic import ValidationError

from lazaret_ml import run_log
from lazaret_ml.config import Config, Secrets
from lazaret_ml.runs import PinnedFile, Status
from lazaret_ml.sandbox.docker import TaskOutput
from lazaret_ml.sandbox.monitor import Event, MonitorReport
from lazaret_ml.steps.scan import _detonate
from lazaret_ml.worker import detonate
from test_promote import config_for


def text(value: str) -> bytes:
    raw = value.encode()
    return b"X" + struct.pack("<I", len(raw)) + raw


def global_(module: str, name: str) -> bytes:
    return b"c" + module.encode() + b"\n" + name.encode() + b"\n"


def call(module: str, name: str, *args: bytes) -> bytes:
    return global_(module, name) + b"(" + b"".join(args) + b"tR"


# torch._utils._rebuild_tensor_v2(persistent storage, 0, (2,)): the shape of a real one.
TENSOR = (
    global_("torch._utils", "_rebuild_tensor_v2")
    + b"("
    + b"("
    + text("storage")
    + text("0")
    + b"tQ"
    + b"K\x00"
    + b"K\x02\x85"
    + b"tR"
)


def state_dict(*values: bytes) -> bytes:
    body = b"".join(text(f"w{i}") + value for i, value in enumerate(values))
    return b"\x80\x02" + call("collections", "OrderedDict") + b"(" + body + b"u."


def torch_zip(path: Path, pickle: bytes) -> Path:
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("archive/data.pkl", pickle)
        archive.writestr("archive/data/0", b"\0" * 8)
    return path


def test_a_clean_torch_file_loads_to_the_end(tmp_path: Path) -> None:
    result = detonate.detonate(torch_zip(tmp_path / "model.bin", state_dict(TENSOR, TENSOR)), 30)
    assert result["ok"] is True
    assert result["events"] == []
    [item] = result["pickles"]
    assert item["error"] is None and item["loaded"] == 1
    assert "torch._utils._rebuild_tensor_v2" in item["globals"]


def test_exec_hidden_after_the_tensors_runs_and_is_seen(tmp_path: Path) -> None:
    payload = call("builtins", "exec", text("1+1"))
    path = torch_zip(tmp_path / "model.bin", state_dict(TENSOR, TENSOR, payload))
    result = detonate.detonate(path, 30)
    # exec of a string compiles it first: both are seen.
    assert [e["event"] for e in result["events"]] == ["compile", "exec"]
    assert all("<string>" in e["detail"] for e in result["events"])
    assert "builtins.exec" in result["pickles"][0]["globals"]


def test_a_payload_that_looks_around_is_seen(tmp_path: Path) -> None:
    payload = call("os", "listdir", text(str(tmp_path)))
    result = detonate.detonate(torch_zip(tmp_path / "model.bin", state_dict(payload)), 30)
    assert [e["event"] for e in result["events"]] == ["os.listdir"]


def test_a_payload_that_writes_is_seen(tmp_path: Path) -> None:
    target = tmp_path / "dropped.txt"
    payload = call("builtins", "open", text(str(target)), text("w"))
    result = detonate.detonate(torch_zip(tmp_path / "model.bin", state_dict(payload)), 30)
    assert any(e["detail"] == f"write {target}" for e in result["events"])


def test_a_raw_pickle_and_trailing_data(tmp_path: Path) -> None:
    # Legacy PyTorch files: a few pickles in a row, then raw tensor bytes.
    path = tmp_path / "pytorch_model.bin"
    path.write_bytes(b"\x80\x02K\x01." + state_dict(TENSOR) + b"\x00\x01raw tensor bytes")
    result = detonate.detonate(path, 30)
    assert result["pickles"][0]["loaded"] == 2
    assert result["pickles"][0]["error"] is None


def test_a_broken_pickle_is_reported_not_hidden(tmp_path: Path) -> None:
    path = tmp_path / "model.pkl"
    path.write_bytes(b"\x80\x02" + global_("collections", "OrderedDict") + b"(")
    result = detonate.detonate(path, 30)
    assert result["pickles"][0]["loaded"] == 0
    assert result["pickles"][0]["error"]


def test_not_a_pickle(tmp_path: Path) -> None:
    path = tmp_path / "model.bin"
    path.write_bytes(b"GGUF....")
    assert detonate.detonate(path, 30)["note"] == "not a pickle"


@pytest.mark.parametrize("count", [detonate.MAX_PICKLES, detonate.MAX_PICKLES + 1])
def test_zip_pickle_member_limit(tmp_path: Path, count: int) -> None:
    path = tmp_path / "model.bin"
    with zipfile.ZipFile(path, "w") as archive:
        for i in range(count):
            archive.writestr(f"{i}/data.pkl", b"I17\n.")
    report = detonate.detonate(path, 30)
    if count > detonate.MAX_PICKLES:
        assert report["ok"] is False
        assert "pickle members" in report["error"]
    else:
        assert report["ok"] is True
        assert [item["loaded"] for item in report["pickles"]] == [1] * count


@pytest.mark.parametrize("data", [b"I17\n.", b"K\x11."])
def test_legacy_scalar_pickle_is_recognized(tmp_path: Path, data: bytes) -> None:
    path = tmp_path / "value.pkl"
    path.write_bytes(data)
    report = detonate.detonate(path, 30)
    assert report["pickles"][0]["loaded"] == 1
    assert report["pickles"][0]["error"] is None


@pytest.mark.parametrize("extra", [0, 1])
def test_raw_stream_load_limit(tmp_path: Path, extra: int) -> None:
    path = tmp_path / "values.pkl"
    path.write_bytes(b"I17\n." * (detonate.MAX_PICKLES + extra))
    report = detonate.detonate(path, 30)
    [item] = report["pickles"]
    assert item["loaded"] == detonate.MAX_PICKLES
    expected = f"stopped at the {detonate.MAX_PICKLES}-load limit" if extra else None
    assert item["error"] == expected


def test_timeout_after_completed_load_is_unfinished(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = tmp_path / "values.pkl"
    path.write_bytes(b"I17\n.I23\n.")
    original_load = detonate.Loader.load
    calls = 0

    def load(loader: detonate.Loader) -> object:
        nonlocal calls
        calls += 1
        if calls == 2:
            raise TimeoutError("test deadline")
        return original_load(loader)

    monkeypatch.setattr(detonate.Loader, "load", load)
    report = detonate.detonate(path, 30)
    assert report["pickles"][0]["loaded"] == 1
    assert report["pickles"][0]["error"] == "TimeoutError: test deadline"


@pytest.mark.skipif(sys.platform == "win32", reason="SIGALRM is Unix only")
def test_a_pickle_that_hangs_is_stopped(tmp_path: Path) -> None:
    path = tmp_path / "model.pkl"
    path.write_bytes(b"\x80\x02" + call("time", "sleep", b"K\x1e") + b".")
    result = detonate.detonate(path, 1)
    assert "TimeoutError" in result["pickles"][0]["error"]


def test_the_hook_keeps_what_matters() -> None:
    recorder = detonate.Recorder("/quarantine/files/model.bin")
    recorder.armed = True
    recorder("os.system", ("curl evil",))
    recorder("subprocess.Popen", ("sh", ["sh", "-c", "id"], None, None))
    recorder("socket.connect", (None, ("203.0.113.9", 443)))
    recorder("open", ("/quarantine/files/model.bin", "rb", 0))  # the file itself
    recorder("open", ("/etc/passwd", "r", 0))
    stdlib_file = detonate.STDLIB[0] + "/json/__init__.py"
    recorder("compile", (b"", stdlib_file))  # an import
    recorder("import", ("json", None, [], [], []))
    events = [e["event"] for e in recorder.events]
    assert events == ["os.system", "subprocess.Popen", "socket.connect", "open"]
    assert recorder.events[-1]["detail"] == "read /etc/passwd"


def test_the_hook_is_quiet_until_armed() -> None:
    recorder = detonate.Recorder("x")
    recorder("os.system", ("id",))
    assert recorder.events == []


def test_stdlib_globals_are_real_and_others_are_stubs() -> None:
    seen: list[str] = []
    loader = detonate.Loader(io.BytesIO(b""), seen)
    import collections

    assert loader.find_class("collections", "OrderedDict") is collections.OrderedDict
    stub = loader.find_class("torch", "FloatStorage")
    assert issubclass(stub, detonate.Stub) and stub.__module__ == "lazaret_stub.torch"
    assert seen == ["collections.OrderedDict", "torch.FloatStorage"]


# -- the scan step's check --------------------------------------------------------------


class Sandbox:
    def __init__(self, results: dict[str, TaskOutput]) -> None:
        self.results = results
        self.jobs: list[dict[str, Any]] = []

    def run_task(
        self,
        job: dict[str, Any],
        quarantine: Path,
        egress: bool,
        read_only: bool = False,
        writable: str | None = None,
    ) -> TaskOutput:
        assert not egress and read_only
        self.jobs.append(job)
        return self.results[job["file"]]


def seen(*extra: Event) -> MonitorReport:
    return MonitorReport([Event("start", "c1", "python", {}), *extra])


def output(result: dict[str, Any] | None, monitor: MonitorReport | None = None) -> TaskOutput:
    return TaskOutput(result, None, [], monitor or seen(), "c1")


CLEAN = {
    "ok": True,
    "pickles": [{"name": "archive/data.pkl", "loaded": 1, "error": None}],
    "events": [],
}


def pinned(path: str, kind: str = "pytorch-pickle") -> PinnedFile:
    return PinnedFile(path=path, size=1, blob_id="0" * 40, kind=kind, downloaded=True)


def judge(results: dict[str, TaskOutput], files: list[PinnedFile]) -> tuple[Status, str]:
    outcome = _detonate(files, Sandbox(results), Path("q"), 60)  # type: ignore[arg-type]
    return outcome.status, outcome.detail


def test_check_passes_when_nothing_happens() -> None:
    status, detail = judge({"model.bin": output(CLEAN)}, [pinned("model.bin")])
    assert status is Status.PASSED and "loaded for real; nothing seen" in detail


def test_pickle_opcode_diagnostics_log_names_without_operands(tmp_path: Path) -> None:
    source = tmp_path / "metadata.pkl"
    source.write_bytes(b"\x80\x02" + text("synthetic-private-operand") + b".")
    report = detonate.detonate(source, 5)
    with run_log.capture(tmp_path, 0, Secrets(), "test"):
        status, _ = judge(
            {"metadata.pkl": output(json.loads(json.dumps(report)))}, [pinned("metadata.pkl")]
        )
    assert status is Status.PASSED
    log = (tmp_path / "run.log").read_text(encoding="utf-8")
    assert "offset=2 opcode=BINUNICODE" in log and "opcode=STOP" in log
    assert "synthetic-private-operand" not in log


def test_check_fails_on_what_gvisor_saw() -> None:
    sh = Event("exec", "c1", "python", {"path": "/bin/sh", "argv": ["sh", "-c", "id"]})
    status, detail = judge({"model.bin": output(CLEAN, seen(sh))}, [pinned("model.bin")])
    assert status is Status.FAILED and "started a program: /bin/sh" in detail


def test_check_fails_on_what_the_hook_saw() -> None:
    result = {**CLEAN, "events": [{"event": "os.system", "detail": "('id',)"}]}
    status, detail = judge({"model.bin": output(result)}, [pinned("model.bin")])
    assert status is Status.FAILED and "os.system" in detail


def test_check_fails_when_the_load_never_reports_back() -> None:
    status, detail = judge({"model.bin": output(None)}, [pinned("model.bin")])
    assert status is Status.FAILED and "did not report back" in detail


def test_check_fails_when_the_monitor_is_blind() -> None:
    status, _ = judge({"model.bin": output(CLEAN, MonitorReport())}, [pinned("model.bin")])
    assert status is Status.FAILED


def test_check_warns_on_a_load_that_stopped_early() -> None:
    result = {**CLEAN, "pickles": [{"name": "a.pkl", "loaded": 0, "error": "EOFError"}]}
    status, detail = judge({"model.bin": output(result)}, [pinned("model.bin")])
    assert status is Status.WARNING and "not loaded to the end" in detail


def test_check_covers_other_pickle_files_and_skips_the_rest() -> None:
    files = [pinned("model.safetensors", "safetensors"), pinned("training_args.bin", "other")]
    sandbox = Sandbox({"training_args.bin": output(CLEAN)})
    outcome = _detonate(files, sandbox, Path("q"), 60)  # type: ignore[arg-type]
    assert [job["file"] for job in sandbox.jobs] == ["training_args.bin"]
    assert outcome.status is Status.PASSED
    assert judge({}, [pinned("model.safetensors", "safetensors")])[1] == "no pickle files"


def test_detonation_needs_a_remote_sandbox(tmp_path: Path) -> None:
    data = config_for(tmp_path, None).model_dump(mode="json")
    data["scan"]["detonate_pickles"] = True
    with pytest.raises(ValidationError, match="remote sandbox"):
        Config.model_validate(data)
    data["sandbox"] = {
        "provider": "digitalocean",
        "image": "ghcr.io/x/lazaret-worker@sha256:" + "a" * 64,
    }
    assert Config.model_validate(data).scan.detonate_pickles is True


# -- fickling's worker module ------------------------------------------------------------


def test_ficklingscan_reads_zips_stacks_and_reports_errors(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    pytest.importorskip("fickling")
    from lazaret_ml.worker import ficklingscan

    clean = b"\x80\x02" + call("collections", "OrderedDict") + b"."
    evil = b"\x80\x02" + call("builtins", "exec", text("print(1)")) + b"."
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("archive/data.pkl", clean)
    (tmp_path / "model.pt").write_bytes(buffer.getvalue())
    (tmp_path / "stacked.bin").write_bytes(clean + evil)
    other = io.BytesIO()
    with zipfile.ZipFile(other, "w") as archive:
        archive.writestr("a.txt", b"x")
    (tmp_path / "empty.zip.pt").write_bytes(other.getvalue())
    assert ficklingscan.main([str(tmp_path), "model.pt", "stacked.bin", "empty.zip.pt"]) == 0
    out = json.loads(capsys.readouterr().out.strip().splitlines()[-1])
    files = {f["path"]: f for f in out["files"]}
    assert files["model.pt"]["pickles"] == 1
    assert files["stacked.bin"]["pickles"] == 2
    severities = {f["severity"] for f in files["stacked.bin"]["findings"]}
    assert "OVERTLY_MALICIOUS" in severities
    assert "no pickle" in files["empty.zip.pt"]["error"]


def test_ficklingscan_stops_at_the_tensor_bytes_of_a_legacy_file(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    pytest.importorskip("fickling")
    from lazaret_ml.worker import ficklingscan

    state = b"\x80\x02" + call("collections", "OrderedDict") + b"."
    parts = [
        ficklingscan.LEGACY_MAGIC,
        b"\x80\x02M\xe9\x03.",  # protocol version 1001
        b"\x80\x02}q\x00.",  # system info
        state,
        b"\x80\x02]q\x00X\x01\x00\x00\x000q\x01a.",  # storage keys
        b"\x08\x00\x00\x00\x00\x00\x00\x00" + bytes(range(256)),  # raw tensor bytes
    ]
    (tmp_path / "pytorch_model.bin").write_bytes(b"".join(parts))
    (tmp_path / "short.bin").write_bytes(ficklingscan.LEGACY_MAGIC + b"\x80\x02M\xe9\x03.")
    ficklingscan.main([str(tmp_path), "pytorch_model.bin", "short.bin"])
    out = json.loads(capsys.readouterr().out.strip().splitlines()[-1])
    files = {f["path"]: f for f in out["files"]}
    assert files["pytorch_model.bin"]["pickles"] == 5
    assert all("invalid opcode" not in f["message"] for f in files["pytorch_model.bin"]["findings"])
    assert "2 of its 5 pickles" in files["short.bin"]["error"]
