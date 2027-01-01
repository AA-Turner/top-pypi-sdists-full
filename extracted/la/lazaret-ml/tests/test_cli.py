import json
import re
from dataclasses import replace
from pathlib import Path

import pytest
from typer.testing import CliRunner

from fakes import COMMIT, INFO, FakeHub, FakeSandbox, content, file
from lazaret_ml import __version__, cli
from lazaret_ml.cli import TESTING_WARNING, app
from lazaret_ml.config import SECRET_NAMES, load_settings
from lazaret_ml.hub.client import HubError
from lazaret_ml.runs import STEP_IDS

CONFIG = """
storage:
  trusted_bucket: s3://bucket/models/
  quarantine_bucket: s3://bucket/quarantine/
  region: us-west-2
policy:
  allowed_formats: [safetensors]
  allowed_licenses: [mit]
"""

SECRET = "hf_" + "s" * 34

# Captured before the autouse fixture swaps it for a fake.
REAL_HUB_FACTORY = cli._hub


@pytest.fixture
def config(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    for name in SECRET_NAMES:
        monkeypatch.delenv(name, raising=False)
    path = tmp_path / "lazaret.yaml"
    path.write_text(CONFIG, encoding="utf-8")
    return path


def run(config: Path, *args: str, env: dict[str, str] | None = None):  # type: ignore[no-untyped-def]
    base = ["--config", str(config), "--env-file", str(config.parent / ".env")]
    return CliRunner().invoke(app, [*base, *args], env=env)


EXITS = {
    "promoted": 0,
    "promotable": 0,
    "needs-review": 0,
    "waiting": 0,
    "failed": 1,
    "stopped": 1,
    "rejected": 1,
}


def assert_exit_matches(result) -> None:  # type: ignore[no-untyped-def]
    """The exit status follows the run's decision (decisions.decision)."""
    text = result.stdout
    if text.lstrip().startswith("{"):
        found = json.loads(text)["decision"]
    else:
        found = re.findall(r"^Decision (\S+)$", text, re.M)[-1]
    assert result.exit_code == EXITS[found], (found, result.output)


def test_version() -> None:
    result = CliRunner().invoke(app, ["--version"])
    assert result.exit_code == 0
    assert result.stdout.strip() == f"lazaret {__version__}"


def test_help_lists_commands() -> None:
    result = CliRunner().invoke(app, ["--help"])
    assert result.exit_code == 0
    for command in ("config", "request", "status", "checks", "approve", "reject", "verify"):
        assert command in result.stdout


def test_config_json_reports_secrets_without_values(config: Path) -> None:
    result = run(config, "config", "--json", env={"HF_TOKEN": SECRET})
    assert result.exit_code == 0
    data = json.loads(result.stdout)
    assert data["config"]["storage"]["region"] == "us-west-2"
    assert data["secrets"]["HF_TOKEN"] == "set"
    assert data["secrets"]["REVIEW_MODEL_API_KEY"] == "missing"
    assert SECRET not in result.output


def test_config_text_never_prints_secret(config: Path) -> None:
    (config.parent / ".env").write_text(f"HF_TOKEN={SECRET}\n", encoding="utf-8")
    result = run(config, "config")
    assert result.exit_code == 0
    assert "HF_TOKEN: set" in result.stdout
    assert SECRET not in result.output


def test_missing_config_is_an_error(tmp_path: Path) -> None:
    result = run(tmp_path / "missing.yaml", "config", "--json")
    assert result.exit_code == 2
    assert "not found" in json.loads(result.stdout)["error"]


def test_request_checkpoint_size(
    config: Path, fake_hub: FakeHub, fake_sandbox: FakeSandbox
) -> None:
    large = replace(file("model.safetensors"), size=2**21)
    fake_hub.info = replace(INFO, files=(large,))
    result = run(config, "request", "org/model", "--checkpoint-mib", "1", "--json")
    # The fake serves no range, so the request must fail rather than accept missing bytes.
    assert result.exit_code == 1
    ranges = [job["files"][0] for job in fake_sandbox.jobs if job["task"] == "download"]
    assert len(ranges) == 1
    assert ranges[0]["size"] == 2**20 and ranges[0]["file_size"] == large.size
    assert ranges[0]["offset"] == 0
    assert (config.parent / "runs/.checkpoints").is_dir()
    assert run(config, "request", "org/model", "--checkpoint-mib", "0").exit_code == 2


def test_request_creates_run_state(config: Path) -> None:
    result = run(config, "request", "https://huggingface.co/org/model", "--json")
    assert_exit_matches(result)
    data = json.loads(result.stdout)
    assert data["mode"] == "normal"
    assert data["source"]["repo_id"] == "org/model"
    assert data["source"]["requested_revision"] == "main"
    assert data["promotable"] is False
    run_file = config.parent / "runs" / data["run_id"] / "run.json"
    assert json.loads(run_file.read_text(encoding="utf-8"))["run_id"] == data["run_id"]


@pytest.mark.parametrize(
    ("flags", "env", "info", "debug"),
    [
        ([], {}, False, False),
        (["-v"], {}, True, False),
        (["-vv"], {}, True, True),
        ([], {"LAZARET_VERBOSE": "2"}, True, True),
    ],
)
def test_run_log_is_always_written_and_verbose_preserves_json(
    config: Path, flags: list[str], env: dict[str, str], info: bool, debug: bool
) -> None:
    result = run(config, *flags, "request", "org/model", "--json", env=env)
    data = json.loads(result.stdout)
    log = (config.parent / "runs" / data["run_id"] / "run.log").read_text(encoding="utf-8")
    assert "step resolve started" in log
    assert "check resolve/commit status=passed" in log
    assert "command request ended" in log
    assert ("step resolve started" in result.stderr) is info
    assert ("check resolve/commit status=passed" in result.stderr) is debug


def test_runs_dir_is_relative_to_config(
    config: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    monkeypatch.chdir(elsewhere)
    result = run(config, "request", "org/model", "--json")
    run_id = json.loads(result.stdout)["run_id"]
    assert (config.parent / "runs" / run_id / "run.json").is_file()
    assert not (elsewhere / "runs").exists()


def test_run_state_holds_no_secrets(config: Path) -> None:
    env = {"HF_TOKEN": SECRET, "REVIEW_MODEL_API_KEY": "review-key-value"}
    result = run(config, "request", "org/model", "--json", env=env)
    run_id = json.loads(result.stdout)["run_id"]
    text = (config.parent / "runs" / run_id / "run.json").read_text(encoding="utf-8")
    assert SECRET not in text
    assert "review-key-value" not in text


def test_request_testing_mode_warns_and_records_skips(config: Path) -> None:
    result = run(
        config, "request", "org/model", "--testing", "--skip", "gpu-test,weight-diff", "--json"
    )
    assert_exit_matches(result)
    assert TESTING_WARNING in result.stderr
    data = json.loads(result.stdout)
    assert data["mode"] == "testing"
    assert data["skipped"] == ["gpu-test", "weight-diff"]
    assert "run is in testing mode" in data["blockers"]


def test_skip_without_testing_is_refused(config: Path) -> None:
    result = run(config, "request", "org/model", "--skip", "gpu-test")
    assert result.exit_code == 2
    assert "testing mode" in result.stderr
    assert not (config.parent / "runs").exists()


def test_unknown_skip_is_refused(config: Path) -> None:
    result = run(config, "request", "org/model", "--testing", "--skip", "everything", "--json")
    assert result.exit_code == 2
    assert "unknown step" in json.loads(result.stdout)["error"]


def test_bad_model_ref_is_refused(config: Path) -> None:
    result = run(config, "request", "https://huggingface.co/datasets/org/data")
    assert result.exit_code == 2
    assert "only model repos" in result.stderr


def test_status_round_trip(config: Path) -> None:
    created = json.loads(run(config, "request", "org/model", "--json").stdout)
    result = run(config, "status", created["run_id"], "--json")
    assert_exit_matches(result)
    data = json.loads(result.stdout)
    assert data["run_id"] == created["run_id"]
    assert data["steps"] == created["steps"]


def test_status_text(config: Path) -> None:
    created = json.loads(run(config, "request", "org/model", "--testing", "--json").stdout)
    result = run(config, "status", created["run_id"])
    assert_exit_matches(result)
    assert "org/model @ main" in result.stdout
    assert "Promotion blocked:" in result.stdout
    assert TESTING_WARNING in result.stderr


def test_report_renders_authenticated_evidence(config: Path) -> None:
    env = {"LAZARET_STATE_KEY": STATE_KEY}
    created = json.loads(run(config, "request", "org/model", "--testing", "--json", env=env).stdout)
    run_id = created["run_id"]
    result = run(config, "report", run_id, "--json", env=env)
    assert result.exit_code == 0, result.output
    data = json.loads(result.stdout)
    assert data["run_id"] == run_id
    assert [step["id"] for step in data["steps"]] == list(STEP_IDS)
    assert data["steps"][-1]["recorded_status"] == created["steps"][-1]["status"]
    assert data["warnings_digest"]
    assert data["chamber"]["status"] == "not-run"
    markdown = run(config, "report", run_id, env=env)
    assert markdown.exit_code == 0
    assert "## Files" in markdown.stdout
    assert "## GPU chamber" in markdown.stdout


def test_report_lists_steps_with_no_saved_checks(config: Path) -> None:
    from lazaret_ml.hub.source import parse_model_ref
    from lazaret_ml.runs import Mode, RunStore, new_run

    record = new_run(parse_model_ref("org/model"), Mode.NORMAL)
    record.steps.pop()
    RunStore(config.parent / "runs", STATE_KEY).save(record)
    result = run(config, "report", record.run_id, "--json", env={"LAZARET_STATE_KEY": STATE_KEY})
    assert result.exit_code == 0, result.output
    step = json.loads(result.stdout)["steps"][-1]
    assert step["id"] == "promote"
    assert step["status"] == "not-run"
    assert step["not_run_reason"] == "no completed step recorded"


def test_report_refuses_unsigned_run(config: Path) -> None:
    created = json.loads(run(config, "request", "org/model", "--json").stdout)
    result = run(config, "report", created["run_id"], "--json")
    assert result.exit_code == 2
    assert "LAZARET_STATE_KEY" in json.loads(result.stdout)["error"]


def test_status_unknown_run(config: Path) -> None:
    result = run(config, "status", "20261212T103000Z-0123abcd", "--json")
    assert result.exit_code == 2
    assert "no run" in json.loads(result.stdout)["error"]


def test_status_rejects_path_traversal(config: Path) -> None:
    result = run(config, "status", "../../etc", "--json")
    assert result.exit_code == 2
    assert "not a valid run id" in json.loads(result.stdout)["error"]


def test_verify_needs_a_commit_folder(config: Path) -> None:
    result = run(config, "verify", "s3://bucket/models/org/model/abc/", "--json")
    assert result.exit_code == 2
    assert "is not a promoted folder" in json.loads(result.stdout)["error"]


def test_request_runs_resolve_and_pins_commit(config: Path) -> None:
    result = run(config, "request", "org/model", "--json")
    assert_exit_matches(result)
    data = json.loads(result.stdout)
    assert data["source"]["commit"] == COMMIT
    resolve = next(s for s in data["steps"] if s["id"] == "resolve")
    assert resolve["status"] == "passed"
    assert [c["name"] for c in resolve["checks"]][:2] == ["commit", "access"]
    saved = json.loads(
        (config.parent / "runs" / data["run_id"] / "run.json").read_text(encoding="utf-8")
    )
    assert saved["source"]["commit"] == COMMIT
    assert saved["steps"][0]["checks"] == resolve["checks"]


def test_request_notes_a_local_sandbox(config: Path, fake_hub: FakeHub) -> None:
    result = run(config, "request", "org/model")
    assert cli.LOCAL_SANDBOX_NOTE in result.stderr
    assert "sandbox.provider" not in result.stdout
    data = run(config, "request", "org/model", "--json")
    assert "sandbox.provider" not in data.output


def test_request_on_a_remote_sandbox_has_no_note(
    config: Path, fake_hub: FakeHub, fake_sandbox: FakeSandbox
) -> None:
    text = config.read_text(encoding="utf-8")
    config.write_text(text + "sandbox:\n  provider: digitalocean\n", encoding="utf-8")
    result = run(config, "request", "org/model")
    assert_exit_matches(result)
    assert "sandbox.provider" not in result.output


def test_request_shows_warnings(config: Path, fake_hub: FakeHub) -> None:
    fake_hub.info = replace(INFO, files=(*INFO.files, file("modeling_custom.py")))
    fake_hub.small["modeling_custom.py"] = b"import torch\n"
    result = run(config, "request", "org/model")
    assert_exit_matches(result)
    assert "remote-code  warning" in result.stdout
    assert "modeling_custom.py" in result.stdout
    assert "1 warning(s) need sign-off: resolve/remote-code (0/1)" in (result.stdout)
    assert "not applicable: the model card names no base model" in result.stdout


def test_required_approvals_come_from_config(config: Path, fake_hub: FakeHub) -> None:
    from lazaret_ml.approver_keys import generate

    keys = {who: generate()[1] for who in ("a@example.com", "b@example.com")}
    listed = "".join(f"    {who}: {key}\n" for who, key in keys.items())
    config.write_text(
        CONFIG + f"approvals:\n  required: 2\n  approvers: [{', '.join(keys)}]\n  keys:\n{listed}",
        encoding="utf-8",
    )
    fake_hub.info = replace(INFO, files=(*INFO.files, file("modeling_custom.py")))
    fake_hub.small["modeling_custom.py"] = b"import torch\n"
    data = json.loads(run(config, "request", "org/model", "--json").stdout)
    assert data["blockers"][-1].startswith("1 warning(s) need sign-off: resolve/remote-code (0/2)")


def test_request_records_hub_failure(config: Path, fake_hub: FakeHub) -> None:
    fake_hub.info = HubError("unavailable", "cannot reach the Hub: ConnectError")
    result = run(config, "request", "org/model", "--json")
    # A run that stopped is refused: exit 1, with the run still printed.
    assert result.exit_code == 1
    data = json.loads(result.stdout)
    assert data["decision"] == "stopped"
    assert data["source"]["commit"] is None
    assert "cannot reach the Hub" in data["stopped"]
    log = (config.parent / "runs" / data["run_id"] / "run.log").read_text(encoding="utf-8")
    assert "step resolve status=failed" in log
    assert "command request ended" in log
    status = json.loads(run(config, "status", data["run_id"], "--json").stdout)
    assert status["stopped"] == data["stopped"]


def test_hub_client_gets_token_from_secrets(config: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    seen: list[str | None] = []

    class Recorder:
        def __init__(self, token: str | None = None) -> None:
            seen.append(token)

    monkeypatch.setattr(cli, "HttpHubClient", Recorder)
    settings = load_settings(config, None, {"HF_TOKEN": SECRET})
    REAL_HUB_FACTORY(settings)
    assert seen == [SECRET]


def test_left_out_files_are_listed(
    config: Path, fake_hub: FakeHub, fake_sandbox: FakeSandbox
) -> None:
    fake_hub.info = replace(INFO, files=(*INFO.files, file("model.onnx"), file("tf_model.h5")))
    fake_sandbox.contents.update({p: content(p) for p in ("model.onnx", "tf_model.h5")})
    text = run(config, "request", "org/model")
    assert_exit_matches(text)
    assert "Left out (other formats, training logs and arguments; never promoted):" in text.stdout
    assert "  model.onnx (scanned by modelaudit)" in text.stdout
    data = json.loads(run(config, "request", "org/model", "--json").stdout)
    assert data["excluded_files"] == ["model.onnx", "tf_model.h5"]
    assert data["promotable"] is False


def test_request_downloads_into_the_run_folder(config: Path, fake_sandbox: FakeSandbox) -> None:
    data = json.loads(run(config, "request", "org/model", "--json").stdout)
    download = next(s for s in data["steps"] if s["id"] == "download")
    assert download["status"] == "passed", download
    assert [c["name"] for c in download["checks"]] == [
        "sandbox",
        "download",
        "hashes",
        "files",
        "egress",
        "activity",
    ]
    quarantine = config.parent / "runs" / data["run_id"] / "quarantine" / "files"
    assert (quarantine / "model.safetensors").read_bytes() == content("model.safetensors")
    assert all(f["downloaded"] for f in data["files"])


def test_request_without_a_sandbox_fails_closed(config: Path, fake_sandbox: FakeSandbox) -> None:
    fake_sandbox.setup_error = "docker is not installed or not on PATH"
    data = json.loads(run(config, "request", "org/model", "--json").stdout)
    download = next(s for s in data["steps"] if s["id"] == "download")
    assert download["status"] == "failed"
    assert download["checks"][0]["detail"] == "setup: docker is not installed or not on PATH"
    assert "check download/sandbox is failed" in data["blockers"]


def test_stopped_run_does_not_start_a_sandbox(
    config: Path, fake_hub: FakeHub, fake_sandbox: FakeSandbox
) -> None:
    fake_hub.info = replace(INFO, license="proprietary")
    data = json.loads(run(config, "request", "org/model", "--json").stdout)
    assert data["stopped"]
    assert fake_sandbox.jobs == []


def test_sandbox_check(config: Path, fake_sandbox: FakeSandbox) -> None:
    result = run(config, "sandbox", "check")
    assert result.exit_code == 0, result.output
    assert "gvisor: kernel 4.19.0-gvisor" in result.stdout
    data = json.loads(run(config, "sandbox", "check", "--json").stdout)
    assert data["ok"] is True
    assert data["sandbox"] == "fake sandbox"


def test_sandbox_check_failures(config: Path, fake_sandbox: FakeSandbox) -> None:
    fake_sandbox.selftest = {
        "task": "selftest",
        "ok": False,
        "checks": [{"name": "gvisor", "ok": False, "detail": "kernel 6.6.87"}],
    }
    result = run(config, "sandbox", "check")
    assert result.exit_code == 1
    assert "FAIL" in result.stdout

    fake_sandbox.setup_error = "gVisor (runsc) is not registered with docker"
    result = run(config, "sandbox", "check", "--json")
    assert result.exit_code == 1
    assert "runsc" in json.loads(result.stdout)["error"]


def test_bench_run_checks_the_sandbox_before_scoring(
    config: Path, fake_sandbox: FakeSandbox, tmp_path: Path
) -> None:
    import benchsamples

    corpus = tmp_path / "corpus"
    benchsamples.write(corpus)
    fake_sandbox.setup_error = "gVisor runtime runsc is registered without --directfs=false"
    out = tmp_path / "results.json"
    result = run(config, "bench", "run", str(corpus), "--out", str(out))
    assert result.exit_code == 2, result.output
    assert "sandbox is not ready" in result.output
    assert "--directfs=false" in result.output
    # It stopped before scoring: no per-sample output and no results file.
    assert "Defence held" not in result.output
    assert not out.exists()


STATE_KEY = "s" * 40


def test_promote_needs_the_state_key(config: Path, fake_hub: FakeHub) -> None:
    run_id = json.loads(run(config, "request", "org/model", "--json").stdout)["run_id"]
    result = run(config, "promote", run_id)
    assert result.exit_code != 0
    assert "setup: LAZARET_STATE_KEY is not set" in result.output


def test_promote_refuses_changed_state(config: Path, fake_hub: FakeHub) -> None:
    env = {"LAZARET_STATE_KEY": STATE_KEY}
    data = json.loads(run(config, "request", "org/model", "--json", env=env).stdout)
    path = config.parent / "runs" / data["run_id"] / "run.json"
    path.write_text(path.read_text().replace('"failed"', '"passed"'))
    result = run(config, "promote", data["run_id"], env=env)
    assert result.exit_code != 0
    assert "changed outside Lazaret" in result.output


def test_promote_reads_state_with_a_good_mac(config: Path, fake_hub: FakeHub) -> None:
    env = {"LAZARET_STATE_KEY": STATE_KEY}
    data = json.loads(run(config, "request", "org/model", "--json", env=env).stdout)
    result = run(config, "promote", data["run_id"], "--json", env=env)
    assert "changed outside" not in result.output
    assert json.loads(result.stdout)["run_id"] == data["run_id"]


def test_short_state_key_is_refused(config: Path, fake_hub: FakeHub) -> None:
    result = run(config, "request", "org/model", env={"LAZARET_STATE_KEY": "short"})
    assert result.exit_code != 0
    assert "LAZARET_STATE_KEY must be at least 32 characters" in result.output


def test_sandbox_pull_needs_a_published_image(config: Path) -> None:
    # A source checkout has no published image, so there is nothing pinned to pull.
    result = run(config, "sandbox", "pull")
    assert result.exit_code != 0
    assert "lazaret sandbox build" in result.output


def test_sandbox_build_points_to_the_published_image_on_a_release(
    config: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # On a release the config pins the published image by digest; the local build's bare
    # tag cannot be selected (the validator requires a digest), so the hint must not tell
    # the user to set it. It points to the published image and `pull` instead.
    pinned = "ghcr.io/x/lazaret-worker@sha256:" + "a" * 64
    config.write_text(CONFIG + f"sandbox:\n  image: {pinned}\n", encoding="utf-8")
    monkeypatch.setattr(
        "lazaret_ml.sandbox.docker.DockerSandbox.build_image",
        lambda self: "lazaret-worker:9.9.9",
    )
    result = run(config, "sandbox", "build")
    assert result.exit_code == 0, result.output
    assert "Built lazaret-worker:9.9.9" in result.output
    assert "set sandbox.image" not in result.output
    assert pinned in result.output
    assert "lazaret sandbox pull" in result.output


def test_gpu_test_needs_a_provider(config: Path) -> None:
    result = run(config, "gpu-test", "20261213T000000Z-0123abcd")
    assert result.exit_code != 0
    assert "gpu_test.provider" in result.output


@pytest.mark.parametrize(
    ("found", "strict", "code"),
    [
        ("promoted", True, 0),
        ("promotable", True, 0),
        ("needs-review", False, 0),
        ("needs-review", True, 3),
        ("waiting", False, 0),
        ("waiting", True, 4),
        ("failed", False, 1),
        ("stopped", True, 1),
        ("rejected", False, 1),
    ],
)
def test_exit_statuses(found: str, strict: bool, code: int) -> None:
    import typer

    from lazaret_ml.cli import _exit_for

    if code == 0:
        _exit_for(found, strict)
        return
    with pytest.raises(typer.Exit) as raised:
        _exit_for(found, strict)
    assert raised.value.exit_code == code


def test_strict_status_needs_sign_off(config: Path, fake_hub: FakeHub) -> None:
    from lazaret_ml.decisions import DECISIONS

    created = json.loads(run(config, "request", "org/model", "--json").stdout)
    assert created["decision"] in DECISIONS
    loose = run(config, "status", created["run_id"], "--json")
    strict = run(config, "status", created["run_id"], "--json", "--strict")
    assert_exit_matches(loose)
    decision = json.loads(strict.stdout)["decision"]
    expected = {"needs-review": 3, "waiting": 4}.get(decision, EXITS[decision])
    assert strict.exit_code == expected


def test_cpu_sandbox_is_closed_before_the_gpu_test(
    config: Path, fake_hub: FakeHub, fake_sandbox: FakeSandbox, monkeypatch: pytest.MonkeyPatch
) -> None:
    events: list[str] = []

    def close() -> None:
        events.append("close")

    monkeypatch.setattr(fake_sandbox, "close", close, raising=False)
    monkeypatch.setattr(cli, "run_gpu_test", lambda *a, **k: events.append("gpu-test"))
    monkeypatch.setattr(cli, "run_promote", lambda *a, **k: events.append("promote"))
    run(config, "request", "org/model", "--json")
    assert events[:3] == ["close", "gpu-test", "promote"]


@pytest.mark.parametrize("command", ["inspect", "plan"])
def test_preview_is_metadata_only(
    config: Path, fake_hub: FakeHub, monkeypatch: pytest.MonkeyPatch, command: str
) -> None:
    monkeypatch.setattr(cli, "_sandbox", lambda *_: pytest.fail("created sandbox"))
    monkeypatch.setattr(cli, "_store", lambda *_: pytest.fail("opened store"))
    fake_hub.info = replace(
        INFO, files=(*INFO.files, file("modeling.py")), base_models=("org/base",)
    )
    result = run(config, command, "org/model", "--revision", COMMIT, "--json")
    assert result.exit_code == 0, result.output
    report = json.loads(result.stdout)
    assert report["commit"] == COMMIT and report["python_files"] == 1
    assert report["declared_bases"] == ["org/base"]
    assert report["architecture"] == "llama"
    assert ("download_bytes" in report) == (command == "plan")
    assert fake_hub.calls[0] == ("model_info", "org/model", COMMIT)
    assert all(call[0] in {"model_info", "account", "oldest"} for call in fake_hub.calls)
    assert not (config.parent / "runs").exists()


def test_plan_distinguishes_scan_only_and_skipped(config: Path, fake_hub: FakeHub) -> None:
    extra = file("model.onnx")
    fake_hub.info = replace(INFO, files=(*INFO.files, extra))
    for enabled in (True, False):
        config.write_text(CONFIG + f"scan:\n  left_out_files: {enabled}\n")
        result = run(config, "plan", "org/model", "--json")
        assert result.exit_code == 0, result.output
        report = json.loads(result.stdout)
        total = sum(f.size for f in INFO.files) + (extra.size if enabled else 0)
        assert report["download_bytes"] == total
        assert report["files"][-1]["action"] == ("scan-only" if enabled else "skip")
        assert report["unscanned_files"] == ([] if enabled else [extra.path])


def test_plan_refuses_disk_and_download_limits(
    config: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from types import SimpleNamespace

    def no_space(path: Path) -> SimpleNamespace:
        assert path == config.parent
        return SimpleNamespace(free=0)

    monkeypatch.setattr("shutil.disk_usage", no_space)
    result = run(config, "plan", "org/model")
    assert result.exit_code == 1 and "GB free" in result.stdout
    config.write_text(CONFIG + "download:\n  max_total_gb: 0.000000001\n")
    result = run(config, "plan", "org/model", "--json")
    assert result.exit_code == 1
    assert "over download.max_total_gb" in json.loads(result.stdout)["checks"][-1]["detail"]


def test_preview_blockers(config: Path, fake_hub: FakeHub) -> None:
    fake_hub.info = replace(INFO, license=None)
    result = run(config, "inspect", "org/model")
    assert result.exit_code == 1 and "no license declared" in result.stdout
    for info in (HubError("unavailable", "offline"), replace(INFO, commit="c" * 40)):
        fake_hub.info = info
        result = run(config, "plan", "org/model", "--revision", COMMIT, "--json")
        assert result.exit_code == 1
        report = json.loads(result.stdout)
        assert report["blocked"] and report["commit"] is None
        assert "download_bytes" not in report


def test_request_shows_progress_on_stderr_only(config: Path, fake_hub: FakeHub) -> None:
    result = run(config, "request", "org/model")
    assert "[1/" in result.stderr and "[1/" not in result.stdout
    quiet = run(config, "request", "org/model", "--json")
    json.loads(quiet.stdout)
    assert "[1/" not in quiet.output


def test_request_warns_without_a_state_key(config: Path, fake_hub: FakeHub) -> None:
    warning = "can never be approved, rejected or promoted"
    assert warning in run(config, "request", "org/model").stderr
    keyed = run(config, "request", "org/model", env={"LAZARET_STATE_KEY": "k" * 40})
    assert warning not in keyed.output


def test_progress_ends_where_the_run_stopped(config: Path, fake_hub: FakeHub) -> None:
    fake_hub.info = replace(INFO, license=None)
    result = run(config, "request", "org/model")
    assert "Stopped: resolve/license" in result.stdout
    assert "[1/8] resolve" in result.stderr and "[2/8]" not in result.stderr


def test_ui_on_another_folder_is_read_only(config: Path, tmp_path: Path) -> None:
    result = run(config, "ui", "--runs", str(tmp_path), "--by", "a@example.com", "--no-open")
    assert result.exit_code != 0
    assert "--runs is read only" in result.output
    result = run(config, "ui", "--runs", str(tmp_path / "missing"), "--no-open")
    assert result.exit_code != 0
    assert "no folder" in result.output


def test_bench_runs_stay_out_of_the_real_runs(config: Path, tmp_path: Path) -> None:
    runs = load_settings(config, config.parent / ".env").config.runs_dir
    result = run(config, "bench", "run", str(tmp_path), "--save-runs", str(runs))
    assert result.exit_code != 0
    assert "its own folder" in result.output
