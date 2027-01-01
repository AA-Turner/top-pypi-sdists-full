"""Step 2, download, with a fake sandbox and a fake Hub. No containers, no network."""

import hashlib
from pathlib import Path

import pytest

from fakes import (
    COMMIT,
    CONFIG,
    DOWNLOAD_CID,
    SELFTEST_CID,
    FakeHub,
    FakeSandbox,
    download_events,
    git_blob,
    selftest_events,
)
from lazaret_ml import run_log
from lazaret_ml.config import Config, Secrets
from lazaret_ml.hub.client import HubError
from lazaret_ml.hub.source import parse_model_ref
from lazaret_ml.runs import Mode, PinnedFile, RunState, Status, new_run
from lazaret_ml.sandbox.monitor import Event, MonitorReport
from lazaret_ml.steps.download import files_to_download, run_download

WEIGHTS = b"\x08\x00\x00\x00\x00\x00\x00\x00{}      " * 10
CONFIG_JSON = b'{"model_type": "llama"}'
ONNX = b"onnx bytes"
CONTENTS = {"model.safetensors": WEIGHTS, "config.json": CONFIG_JSON, "onnx/model.onnx": ONNX}


def pinned(path: str, data: bytes, lfs: bool, kind: str, left_out: bool = False) -> PinnedFile:
    return PinnedFile(
        path=path,
        size=len(data),
        blob_id=git_blob(b"pointer") if lfs else git_blob(data),
        sha256=hashlib.sha256(data).hexdigest() if lfs else None,
        kind=kind,
        left_out=left_out,
    )


def make_run(mode: Mode = Mode.NORMAL, gated: bool = False) -> RunState:
    run = new_run(parse_model_ref("org/model"), mode, skip=None)
    run.source.commit = COMMIT
    run.source.gated = gated
    run.files = [
        pinned("model.safetensors", WEIGHTS, True, "safetensors"),
        pinned("config.json", CONFIG_JSON, False, "data"),
        pinned("onnx/model.onnx", ONNX, True, "onnx", left_out=True),
    ]
    run.excluded_files = ["onnx/model.onnx"]
    return run


def download(
    tmp_path: Path,
    run: RunState | None = None,
    sandbox: FakeSandbox | None = None,
    hub: FakeHub | None = None,
    config: Config = CONFIG,
    secrets: Secrets | None = None,
) -> RunState:
    run = run or make_run()
    run_download(
        run,
        config,
        secrets or Secrets(),
        hub or FakeHub(),
        sandbox if sandbox is not None else FakeSandbox(contents=dict(CONTENTS)),
        tmp_path / "quarantine",
    )
    return run


def statuses(run: RunState) -> dict[str, Status]:
    return {c.name: c.status for c in run.step("download").checks}


def details(run: RunState) -> dict[str, str]:
    return {c.name: c.detail for c in run.step("download").checks}


def test_clean_download_passes(tmp_path: Path) -> None:
    sandbox = FakeSandbox(contents=dict(CONTENTS))
    run = download(tmp_path, sandbox=sandbox)
    assert statuses(run) == dict.fromkeys(
        ["sandbox", "download", "hashes", "files", "egress", "activity"], Status.PASSED
    )
    assert run.step("download").status is Status.PASSED
    assert all(f.downloaded for f in run.files)
    [selftest, job] = sandbox.jobs
    assert selftest == {"task": "selftest"}
    urls = {f["path"]: f["url"] for f in job["files"]}
    assert urls["model.safetensors"] == (
        f"https://huggingface.co/org/model/resolve/{COMMIT}/model.safetensors"
    )
    assert "gvisor" in details(run)["sandbox"]


def test_left_out_files_are_downloaded_for_scanning(tmp_path: Path) -> None:
    sandbox = FakeSandbox(contents=dict(CONTENTS))
    download(tmp_path, sandbox=sandbox)
    assert "onnx/model.onnx" in {f["path"] for f in sandbox.jobs[1]["files"]}


def test_training_logs_are_never_downloaded() -> None:
    run = make_run()
    run.files.append(pinned("runs/events.out.tfevents.1.host", b"log", True, "training-log", True))
    wanted, not_scanned = files_to_download(run, CONFIG)
    assert "runs/events.out.tfevents.1.host" not in [f.path for f in wanted + not_scanned]


def test_left_out_files_can_be_turned_off_or_capped(tmp_path: Path) -> None:
    off = CONFIG.model_copy(
        update={"scan": CONFIG.scan.model_copy(update={"left_out_files": False})}
    )
    wanted, not_scanned = files_to_download(make_run(), off)
    assert [f.path for f in not_scanned] == ["onnx/model.onnx"]
    assert "onnx/model.onnx" not in [f.path for f in wanted]

    capped = CONFIG.model_copy(
        update={"scan": CONFIG.scan.model_copy(update={"left_out_max_gb": 0})}
    )
    sandbox = FakeSandbox(contents=dict(CONTENTS))
    run = download(tmp_path, sandbox=sandbox, config=capped)
    assert "1 left-out file(s) too large, not scanned" in details(run)["download"]
    assert not next(f for f in run.files if f.left_out).downloaded


def test_setup_failure_fails_every_check(tmp_path: Path) -> None:
    run = download(tmp_path, sandbox=FakeSandbox(setup_error="docker is not running"))
    assert set(statuses(run).values()) == {Status.FAILED}
    assert details(run)["sandbox"] == "setup: docker is not running"
    assert details(run)["hashes"] == "not run: no sandbox"
    assert run.step("download").status is Status.FAILED
    assert not any(f.downloaded for f in run.files)


def test_setup_failure_also_fails_in_testing_mode(tmp_path: Path) -> None:
    run = download(tmp_path, run=make_run(Mode.TESTING), sandbox=FakeSandbox(setup_error="x"))
    assert statuses(run)["sandbox"] is Status.FAILED


def test_failed_selftest_stops_before_downloading(tmp_path: Path) -> None:
    selftest = {
        "task": "selftest",
        "ok": False,
        "checks": [
            {"name": "gvisor", "ok": False, "detail": "kernel 6.6.87.2-microsoft-standard-WSL2"}
        ],
    }
    sandbox = FakeSandbox(contents=dict(CONTENTS), selftest=selftest)
    run = download(tmp_path, sandbox=sandbox)
    assert statuses(run)["sandbox"] is Status.FAILED
    assert "gvisor: kernel 6.6" in details(run)["sandbox"]
    assert len(sandbox.jobs) == 1


@pytest.mark.parametrize(
    "selftest",
    [
        {"task": "selftest", "ok": True, "checks": []},
        {"task": "selftest", "ok": True},
        {"task": "selftest", "ok": True, "checks": ["nope"]},
        {"task": "selftest", "ok": False, "checks": [{"name": "x", "ok": True}]},
    ],
)
def test_odd_selftest_results_fail(tmp_path: Path, selftest: dict[str, object]) -> None:
    run = download(tmp_path, sandbox=FakeSandbox(contents=dict(CONTENTS), selftest=selftest))
    assert statuses(run)["sandbox"] is Status.FAILED


def test_tampered_file_fails_hashes(tmp_path: Path) -> None:
    contents = {**CONTENTS, "model.safetensors": WEIGHTS[:-1] + b"!"}
    run = download(tmp_path, sandbox=FakeSandbox(contents=contents))
    assert statuses(run)["hashes"] is Status.FAILED
    assert "model.safetensors: sha256 does not match" in details(run)["hashes"]
    assert not any(f.downloaded for f in run.files)


def test_tampered_small_file_fails_by_blob_id(tmp_path: Path) -> None:
    contents = {**CONTENTS, "config.json": b'{"model_type": "llamb"}'}
    run = download(tmp_path, sandbox=FakeSandbox(contents=contents))
    assert "config.json: git blob id does not match" in details(run)["hashes"]


def test_missing_file_fails_download_and_hashes(tmp_path: Path) -> None:
    contents = {k: v for k, v in CONTENTS.items() if k != "config.json"}
    run = download(tmp_path, sandbox=FakeSandbox(contents=contents))
    assert statuses(run)["download"] is Status.FAILED
    assert "config.json: HTTP 404" in details(run)["download"]
    assert "config.json: missing" in details(run)["hashes"]


def test_unexpected_files_in_quarantine_fail(tmp_path: Path) -> None:
    sandbox = FakeSandbox(contents=dict(CONTENTS), extra_files={"files/.bashrc": b"curl evil"})
    run = download(tmp_path, sandbox=sandbox)
    assert statuses(run)["files"] is Status.FAILED
    assert "files/.bashrc" in details(run)["files"]


def test_refused_connection_fails_egress(tmp_path: Path) -> None:
    log = [
        {"host": "huggingface.co", "port": 443, "allowed": True, "reason": "allowed"},
        {"host": "evil.example", "port": 443, "allowed": False, "reason": "host not allowed"},
    ]
    with run_log.capture(tmp_path, 0, Secrets(), "test"):
        run = download(tmp_path, sandbox=FakeSandbox(contents=dict(CONTENTS), proxy_log=log))
    assert statuses(run)["egress"] is Status.FAILED
    assert "evil.example:443 (host not allowed)" in details(run)["egress"]
    events = (tmp_path / "run.log").read_text(encoding="utf-8")
    assert "DEBUG proxy: allow host='huggingface.co'" in events
    assert "DEBUG proxy: deny host='evil.example'" in events


def test_network_trouble_is_not_an_egress_failure(tmp_path: Path) -> None:
    log = [{"host": "huggingface.co", "port": 443, "allowed": False, "reason": "cannot resolve"}]
    run = download(tmp_path, sandbox=FakeSandbox(contents=dict(CONTENTS), proxy_log=log))
    assert statuses(run)["egress"] is Status.PASSED


def test_stopped_or_unpinned_runs_are_not_downloaded(tmp_path: Path) -> None:
    sandbox = FakeSandbox()
    stopped = make_run()
    stopped.stopped = "resolve/license: not allowed"
    download(tmp_path, run=stopped, sandbox=sandbox)
    unpinned = make_run()
    unpinned.source.commit = None
    download(tmp_path, run=unpinned, sandbox=sandbox)
    assert sandbox.jobs == []
    assert stopped.step("download").status is Status.PENDING


def test_skipped_in_testing_mode(tmp_path: Path) -> None:
    run = new_run(parse_model_ref("org/model"), Mode.TESTING, skip=["download"])
    run.source.commit = COMMIT
    sandbox = FakeSandbox()
    download(tmp_path, run=run, sandbox=sandbox)
    assert run.step("download").status is Status.SKIPPED
    assert sandbox.jobs == []


def test_gated_model_without_token_is_a_setup_failure(tmp_path: Path) -> None:
    sandbox = FakeSandbox(contents=dict(CONTENTS))
    run = download(tmp_path, run=make_run(gated=True), sandbox=sandbox)
    assert details(run)["download"] == "setup: gated or private model needs HF_TOKEN"
    assert len(sandbox.jobs) == 1  # the self-test only


def test_gated_model_uses_signed_links_and_never_passes_the_token(tmp_path: Path) -> None:
    hub = FakeHub(signed={"config.json": None}, small={"config.json": CONFIG_JSON})
    sandbox = FakeSandbox(contents=dict(CONTENTS))
    token = "hf_" + "x" * 30
    run = download(
        tmp_path,
        run=make_run(gated=True),
        sandbox=sandbox,
        hub=hub,
        secrets=Secrets({"HF_TOKEN": token}),
    )
    assert set(statuses(run).values()) == {Status.PASSED}, details(run)
    urls = {f["path"]: f["url"] for f in sandbox.jobs[1]["files"]}
    assert urls["model.safetensors"].startswith("https://us.aws.cdn.hf.co/")
    assert "config.json" not in urls
    assert ("fetch_small", "config.json") in hub.calls
    assert "1 small gated file(s) fetched by the host" in details(run)["download"]
    assert token not in repr(sandbox.jobs)


def test_gated_link_error_fails(tmp_path: Path) -> None:
    hub = FakeHub(link_error=HubError("unauthorized", "no access to model.safetensors"))
    run = download(
        tmp_path, run=make_run(gated=True), hub=hub, secrets=Secrets({"HF_TOKEN": "hf_" + "y" * 30})
    )
    assert "cannot get download links: no access" in details(run)["download"]
    assert statuses(run)["egress"] is Status.FAILED


def test_downloaded_run_is_still_blocked_until_later_steps(tmp_path: Path) -> None:
    run = download(tmp_path)
    run.step("resolve").status = Status.PASSED
    assert "step scan is pending" in run.promotion_blockers()


def test_monitor_that_missed_the_selftest_probes_is_blind(tmp_path: Path) -> None:
    events = [e for e in selftest_events() if e.kind != "connect"]
    sandbox = FakeSandbox(contents=dict(CONTENTS), selftest_report=MonitorReport(events=events))
    run = download(tmp_path, sandbox=sandbox)
    assert statuses(run)["sandbox"] is Status.FAILED
    assert "connect:169.254.169.254:80" in details(run)["sandbox"]
    assert len(sandbox.jobs) == 1


@pytest.mark.parametrize(
    ("report", "reason"),
    [
        (MonitorReport(), "no events from the container"),
        (MonitorReport(events=selftest_events(), dropped=3), "3 event(s) dropped"),
        (MonitorReport(events=selftest_events(), errors=["DecodeError: bad varint"]), "bad varint"),
    ],
)
def test_blind_monitor_fails_the_sandbox_check(
    tmp_path: Path, report: MonitorReport, reason: str
) -> None:
    run = download(tmp_path, sandbox=FakeSandbox(contents=dict(CONTENTS), selftest_report=report))
    assert statuses(run)["sandbox"] is Status.FAILED
    assert reason in details(run)["sandbox"]


def test_events_from_other_containers_do_not_count(tmp_path: Path) -> None:
    events = [Event(e.kind, "9" * 64, e.process, e.detail) for e in selftest_events()]
    sandbox = FakeSandbox(contents=dict(CONTENTS), selftest_report=MonitorReport(events=events))
    run = download(tmp_path, sandbox=sandbox)
    assert "no events from the container" in details(run)["sandbox"]


def with_download_events(*extra: Event) -> FakeSandbox:
    report = MonitorReport(events=[*download_events(), *extra])
    return FakeSandbox(contents=dict(CONTENTS), download_report=report)


@pytest.mark.parametrize(
    ("event", "finding"),
    [
        (
            Event("exec", DOWNLOAD_CID, "python", {"path": "/bin/sh", "argv": ["sh", "-c", "id"]}),
            "started a program: /bin/sh (sh -c id)",
        ),
        (Event("process", DOWNLOAD_CID, "python", {"flags": 17}), "created 1 new process(es)"),
        (
            Event("connect", DOWNLOAD_CID, "python", {"address": "169.254.169.254:80"}),
            "python connected to 169.254.169.254:80",
        ),
        (
            Event("connect", DOWNLOAD_CID, "python", {"address": "unix:/var/run/docker.sock"}),
            "python connected to unix:/var/run/docker.sock",
        ),
        (
            Event("open", DOWNLOAD_CID, "python", {"path": "/etc/cron.d/x", "flags": 0o101}),
            "python opened /etc/cron.d/x for writing",
        ),
        (
            Event("open", DOWNLOAD_CID, "python", {"path": "/proc/1/environ", "flags": 0}),
            "python read /proc/1/environ",
        ),
        (
            Event("socket", DOWNLOAD_CID, "python", {"family": "netlink"}),
            "python opened a netlink socket",
        ),
        (
            Event("bind", DOWNLOAD_CID, "python", {"address": "0.0.0.0:4444"}),
            "python bound a socket to 0.0.0.0:4444",
        ),
    ],
)
def test_suspicious_activity_fails(tmp_path: Path, event: Event, finding: str) -> None:
    run = download(tmp_path, sandbox=with_download_events(event))
    assert statuses(run)["activity"] is Status.FAILED
    assert finding in details(run)["activity"]
    assert run.step("download").status is Status.FAILED


def test_blind_download_monitor_fails_activity(tmp_path: Path) -> None:
    sandbox = FakeSandbox(contents=dict(CONTENTS), download_report=MonitorReport(dropped=1))
    run = download(tmp_path, sandbox=sandbox)
    assert details(run)["activity"].startswith("monitor is blind")


def test_clean_activity_summary(tmp_path: Path) -> None:
    run = download(tmp_path)
    assert details(run)["activity"].startswith("nothing unexpected (")
    assert SELFTEST_CID != DOWNLOAD_CID


def with_download(**fields: float) -> Config:
    return CONFIG.model_copy(update={"download": CONFIG.download.model_copy(update=fields)})


def test_total_size_over_the_cap_is_refused_before_fetching(tmp_path: Path) -> None:
    sandbox = FakeSandbox(contents=dict(CONTENTS))
    run = download(tmp_path, sandbox=sandbox, config=with_download(max_total_gb=1e-9))
    assert sandbox.jobs == []  # not even the self-test: nothing was started
    assert statuses(run)["download"] is Status.FAILED
    assert "GB to fetch, over download.max_total_gb (1e-09 GB)" in details(run)["download"]
    assert all(s is Status.FAILED for s in statuses(run).values())
    assert list(statuses(run)) == ["sandbox", "download", "hashes", "files", "egress", "activity"]
    assert not any(f.downloaded for f in run.files)


def test_not_enough_disk_is_a_setup_failure(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import shutil
    from collections import namedtuple

    usage = namedtuple("usage", "total used free")
    monkeypatch.setattr(shutil, "disk_usage", lambda _path: usage(100, 100, 0))
    sandbox = FakeSandbox(contents=dict(CONTENTS))
    run = download(tmp_path, sandbox=sandbox)
    assert sandbox.jobs == []
    detail = details(run)["download"]
    assert detail.startswith("setup: ") and "free (download.disk_factor 2.2)" in detail


def test_the_fetched_size_is_reported(tmp_path: Path) -> None:
    run = download(tmp_path)
    wanted, _ = files_to_download(make_run(), CONFIG)
    assert details(run)["download"].endswith(f" GB in {len(wanted)} file(s)")
