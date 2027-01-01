"""Fail closed before approving fixtures or running untrusted workers."""

from pathlib import Path
from typing import Any

import pytest

from test_ci_scripts import load

validation = load("validate_install")
fixture = load("installation_fixture")


def test_tiny_model_is_pinned() -> None:
    import hashlib

    hub = fixture.LocalHub()
    info = hub.model_info("fixture/tiny", "main")
    (file,) = info.files
    data = hub.fetch_small(info.repo_id, info.commit, file.path, file.size)
    assert data.startswith(b"GGUF")
    assert len(data) == file.size
    assert hashlib.sha256(data).hexdigest() == file.sha256


@pytest.mark.parametrize("fault", ["other", "missing", "nonroutine", "failed"])
def test_only_expected_routine_warnings_can_be_approved(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fault: str
) -> None:
    steps = [
        {"id": step, "checks": [{"name": name, "routine": True, "status": "warning"}]}
        for step, name in (("weight-diff", "base"), ("gpu-test", "machine"))
    ]
    result: dict[str, Any] = {
        "decision": "needs-review",
        "steps": steps,
        "run_id": "test",
        "blockers": [],
    }
    monkeypatch.setattr(validation, "cli", lambda *args: result)
    assert validation.request(tmp_path, tmp_path) == "test"
    if fault == "other":
        result["steps"][0]["checks"][0]["name"] = "unexpected"
    elif fault == "missing":
        result["steps"].pop()
    elif fault == "nonroutine":
        result["steps"][0]["checks"][0]["routine"] = False
    else:
        result["decision"] = "failed"
    with pytest.raises(RuntimeError, match="unexpected gate"):
        validation.request(tmp_path, tmp_path)


def test_failed_signature_stops_before_pull(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    calls = []

    def refuse(*args: str) -> None:
        calls.append(args)
        raise RuntimeError("untrusted")

    monkeypatch.setattr(validation, "command", refuse)
    with pytest.raises(RuntimeError, match="untrusted"):
        validation.check_worker(tmp_path, "image", tmp_path)
    assert len(calls) == 1
    assert calls[0][:3] == ("cosign", "verify", "image")
    assert validation.WORKFLOW in calls[0] and validation.ISSUER in calls[0]


@pytest.mark.parametrize(
    "image", ["None", "ghcr.io/sartajbhuvaji/lazaret-worker:latest", "other@sha256:" + "a" * 64]
)
def test_bad_wheel_pin_is_refused(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, image: str
) -> None:
    def respond(*args: str) -> str:
        return "lazaret 1.0.0" if args[-1] == "--version" else image

    monkeypatch.setattr(validation, "command", respond)
    with pytest.raises(RuntimeError, match="worker pin"):
        validation.install(tmp_path, "1.0.0", fresh=True)
