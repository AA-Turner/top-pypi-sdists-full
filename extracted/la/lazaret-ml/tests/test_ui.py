"""The local web UI: what it shows, what it lets through, and what it refuses."""

import hashlib
import json
import re
import subprocess
import threading
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import httpx
import pytest

from fakes import FakeHub
from lazaret_ml.bench.files import SAVED_SAMPLE
from lazaret_ml.config import SECRET_NAMES, load_settings
from lazaret_ml.runs import Check, Mode, Status, TemplateRecord
from lazaret_ml.steps import scan, template_check
from lazaret_ml.steps.template_check import BASE_DIR
from lazaret_ml.ui.server import (
    OUTPUT_SUFFIX,
    TOKEN_HEADER,
    UiApp,
    UiError,
    loopback,
    make_server,
    open_page,
    side_by_side,
    state,
)
from test_decisions import CONFIG, KEY, saved, store


class FakeProcess:
    def poll(self) -> int | None:
        return None


@pytest.fixture
def config(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    for name in [*SECRET_NAMES, "LAZARET_APPROVER"]:
        monkeypatch.delenv(name, raising=False)
    path = tmp_path / "lazaret.yaml"
    path.write_text(CONFIG, encoding="utf-8")
    (tmp_path / ".env").write_text(f"LAZARET_STATE_KEY={KEY}\n", encoding="utf-8")
    return path


def make_app(config: Path, approver: str | None = "ana@example.com") -> UiApp:
    settings = load_settings(config, config.parent / ".env")
    commands: list[list[str]] = []

    def spawner(command: list[str], log: Path) -> Any:
        commands.append(command)
        log.write_text("", encoding="utf-8")
        return FakeProcess()

    app = UiApp(settings, config, config.parent / ".env", approver, spawner=spawner)
    app.commands = commands  # type: ignore[attr-defined]
    return app


class Served:
    def __init__(self, app: UiApp) -> None:
        self.app = app
        self.server = make_server(app, "127.0.0.1", 0)
        self.port = self.server.server_address[1]
        self.base = f"http://127.0.0.1:{self.port}"
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.client = httpx.Client(base_url=self.base, timeout=10)

    def post(self, path: str, body: object, **headers: str) -> httpx.Response:
        sent = {"Content-Type": "application/json", TOKEN_HEADER: self.app.token, **headers}
        return self.client.post(path, content=json.dumps(body), headers=sent)

    def close(self) -> None:
        self.client.close()
        self.server.shutdown()
        self.server.server_close()


@pytest.fixture
def served(config: Path) -> Iterator[Served]:
    s = Served(make_app(config))
    yield s
    s.close()


def test_page_has_the_token_and_strict_headers(served: Served) -> None:
    page = served.client.get("/")
    assert page.status_code == 200
    assert served.app.token in page.text
    assert "__TOKEN__" not in page.text
    policy = page.headers["content-security-policy"]
    assert "script-src 'self'" in policy and "frame-ancestors 'none'" in policy
    assert "unsafe-inline" not in policy
    assert page.headers["x-frame-options"] == "DENY"
    assert served.client.get("/static/app.js").headers["content-type"].startswith("text/javascript")


def test_page_script_never_writes_html() -> None:
    script = (Path(__file__).parents[1] / "src/lazaret_ml/ui/static/app.js").read_text("utf-8")
    for sink in ("innerHTML", "outerHTML", "insertAdjacentHTML", "document.write", "eval("):
        assert sink not in script


def test_page_script_flattens_nested_elements() -> None:
    # A list of [name, detail] pairs is two levels deep. Left nested, it shows as
    # "[object HTMLElement]".
    script = (Path(__file__).parents[1] / "src/lazaret_ml/ui/static/app.js").read_text("utf-8")
    assert "of children.flat(Infinity)" in script


def test_lists_runs_and_shows_one(config: Path, served: Served) -> None:
    run = saved(config)
    listing = served.client.get("/api/runs").json()
    assert [r["run_id"] for r in listing["runs"]] == [run.run_id]
    assert listing["runs"][0]["state"] == "review"
    assert listing["approver"] == "ana@example.com"
    detail = served.client.get(f"/api/runs/{run.run_id}").json()
    assert detail["promotable"] is False
    assert detail["state"] == "review"
    assert detail["step_order"][-3:] == ["rebuild", "gpu-test", "promote"]
    assert detail["gpu_probe"] is None
    assert detail["warnings"] == [
        {
            "step": "scan",
            "check": "modelaudit",
            "label": "scan/modelaudit",
            "detail": "odd global",
            "items": [],
            "routine": False,
            "approvers": [],
        }
    ]
    assert served.client.get("/api/runs/not-a-run").status_code == 404


@pytest.mark.parametrize("artifact", ["valid", "replaced", "missing", "oversized", "invalid"])
def test_gpu_probe_only_shows_the_current_verified_transcript(
    config: Path, served: Served, artifact: str
) -> None:
    run = saved(config)
    folder = store(config).path(run.run_id).parent
    evidence = {
        "complete": True,
        "turns": 2,
        "calls": [
            {
                "turn": 1,
                "id": "synthetic",
                "name": "http_fetch",
                "arguments": '{"url":"https://example.invalid/<strong>literal</strong>"}',
                "finding": "requested an HTTP fetch",
            }
        ],
        "replies": ["", "Finished."],
        "error": None,
    }
    data = json.dumps(evidence).encode("utf-8")
    if artifact == "invalid":
        data = b'{"complete": true, "turns": 2, "calls": [null], "replies": ["", ""]}'
    elif artifact == "oversized":
        data = b" " * (1024 * 1024 + 1)
    digest = hashlib.sha256(data).hexdigest()
    filename = f"agent-probe-{digest}.json"
    step = run.step("gpu-test")
    step.status = Status.FAILED
    step.checks = [
        Check(
            name="agent-probe",
            status=Status.FAILED,
            detail=f"one flagged request / evidence {filename}",
        )
    ]
    store(config).save(run)
    old_data = b'{"older-transcript": true}'
    (folder / f"agent-probe-{hashlib.sha256(old_data).hexdigest()}.json").write_bytes(old_data)
    if artifact != "missing":
        (folder / filename).write_bytes(data + (b" " if artifact == "replaced" else b""))
    response = served.client.get(f"/api/runs/{run.run_id}")
    assert response.status_code == 200
    assert response.json()["gpu_probe"] == {
        "sha256": digest,
        "transcript": evidence if artifact == "valid" else None,
    }


@pytest.mark.parametrize("replace_file", [False, True])
def test_gpu_device_view_verifies_current_capture(
    config: Path, served: Served, replace_file: bool
) -> None:
    run = saved(config)
    evidence = {
        "before": {"GPU-example": {"power.limit": "300"}},
        "after": {"GPU-example": {"power.limit": "250"}},
        "state_error": None,
        "ioctl_error": None,
        "ioctls": [{"pid": 57, "minor": 0, "request": "0x00001234"}],
    }
    raw = json.dumps(evidence).encode()
    digest = hashlib.sha256(raw).hexdigest()
    name = f"gpu-device-{digest}.json"
    step = run.step("gpu-test")
    step.checks = [
        Check(name="gpu-state", status=Status.FAILED, detail=f"settings changed / evidence {name}"),
        Check(name="nvml-ioctls", status=Status.PASSED, detail=f"captured / evidence {name}"),
    ]
    state = store(config)
    state.save(run)
    (state.path(run.run_id).parent / name).write_bytes(raw + (b" " if replace_file else b""))
    view = served.client.get(f"/api/runs/{run.run_id}").json()["gpu_device"]
    # A capture saved before ioctl_calls existed still reads, with the count at 0.
    expected = None if replace_file else {**evidence, "ioctl_calls": 0}
    assert view == {"sha256": digest, "capture": expected}


def test_exports_run_evidence_as_plain_text(config: Path, served: Served) -> None:
    run = saved(config)
    reply = served.client.get(f"/api/runs/{run.run_id}/report")
    assert reply.status_code == 200
    assert reply.headers["content-type"].startswith("text/plain")
    assert "# Run evidence report" in reply.text
    assert "odd global" in reply.text


def test_secrets_never_reach_the_page(config: Path, served: Served) -> None:
    run = saved(config)
    for path in ("/", "/api/runs", f"/api/runs/{run.run_id}"):
        assert KEY not in served.client.get(path).text


def test_team_rejection_uses_the_server_reviewer_key(
    config: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from test_approver_keys import ANA_PRIVATE, TEAM

    config.write_text(TEAM, encoding="utf8")
    run = saved(config)
    app = Served(make_app(config))
    try:
        path = f"/api/runs/{run.run_id}/reject"
        monkeypatch.delenv("LAZARET_APPROVER_KEY", raising=False)
        assert app.post(path, {"reason": "no", "private_key": ANA_PRIVATE}).status_code == 409
        monkeypatch.setenv("LAZARET_APPROVER_KEY", ANA_PRIVATE)
        response = app.post(path, {"reason": "no"})
        assert response.status_code == 200
        assert response.json()["rejection_signature"] == "verified"
        assert ANA_PRIVATE not in response.text
    finally:
        app.close()


def test_approve_and_reject_go_through_the_cli_rules(config: Path, served: Served) -> None:
    run = saved(config)
    assert served.post(f"/api/runs/{run.run_id}/approve", {"reason": " "}).status_code == 409
    approved = served.post(
        f"/api/runs/{run.run_id}/approve",
        {"reason": "checked the global", "checks": ["scan/modelaudit"]},
    )
    assert approved.status_code == 200, approved.text
    body = approved.json()
    assert body["promotable"] is True
    assert body["approvals"][0]["by"] == "ana@example.com"
    again = served.post(
        f"/api/runs/{run.run_id}/approve", {"reason": "twice", "checks": ["scan/modelaudit"]}
    )
    assert again.status_code == 409
    assert "already signed off" in again.json()["error"]

    rejected = served.post(f"/api/runs/{run.run_id}/reject", {"reason": "changed my mind"})
    assert rejected.status_code == 200
    assert store(config).load(run.run_id).rejected is not None
    after = served.post(
        f"/api/runs/{run.run_id}/approve", {"reason": "too late", "checks": ["scan/modelaudit"]}
    )
    assert "was rejected" in after.json()["error"]


def test_approval_never_clears_testing_mode(config: Path, served: Served) -> None:
    run = saved(config, mode=Mode.TESTING)
    body = served.post(
        f"/api/runs/{run.run_id}/approve", {"reason": "fine", "checks": ["scan/modelaudit"]}
    ).json()
    assert body["promotable"] is False
    assert "run is in testing mode" in body["blockers"]


def test_read_only_without_an_approver(config: Path) -> None:
    run = saved(config)
    app = make_app(config, approver=None)
    s = Served(app)
    try:
        response = s.post(
            f"/api/runs/{run.run_id}/approve", {"reason": "ok", "checks": ["scan/modelaudit"]}
        )
        assert response.status_code == 403
        assert store(config).load(run.run_id).approvals == []
        # Read only means it cannot start runs either.
        response = s.post("/api/requests", {"model": "org/model"})
        assert response.status_code == 403
        assert "read only" in response.json()["error"]
        assert app.commands == []  # type: ignore[attr-defined]
        assert s.client.get("/api/runs").json()["approver"] is None
    finally:
        s.close()


def test_page_never_claims_a_sign_in() -> None:
    script = (Path(__file__).parents[1] / "src/lazaret_ml/ui/static/app.js").read_text("utf-8")
    assert "Signed in as" not in script
    assert "single operator: the name is not checked" in script
    assert '$("request-form").hidden = !data.approver;' in script


@pytest.mark.parametrize(
    "headers",
    [
        {TOKEN_HEADER: "wrong"},
        {TOKEN_HEADER: ""},
        {"Origin": "http://evil.example"},
        {"Host": "evil.example"},
        {"Content-Type": "text/plain"},
    ],
)
def test_posts_need_token_origin_host_and_json(
    config: Path, served: Served, headers: dict[str, str]
) -> None:
    run = saved(config)
    response = served.post(
        f"/api/runs/{run.run_id}/approve",
        {"reason": "ok", "checks": ["scan/modelaudit"]},
        **headers,
    )
    assert response.status_code in {403, 415, 421}
    assert store(config).load(run.run_id).approvals == []


def test_dns_rebinding_host_is_refused_on_reads(served: Served) -> None:
    response = served.client.get("/api/runs", headers={"Host": "evil.example"})
    assert response.status_code == 421


def test_body_too_large_is_refused(served: Served) -> None:
    response = served.post("/api/requests", {"model": "a/b", "pad": "x" * 70_000})
    assert response.status_code == 413
    assert served.app.commands == []  # type: ignore[attr-defined]


def test_request_starts_the_cli_with_a_fixed_command(config: Path, served: Served) -> None:
    response = served.post(
        "/api/requests", {"model": "https://huggingface.co/org/model", "revision": "v1"}
    )
    assert response.status_code == 202, response.text
    assert response.json()["running"] is True
    [command] = served.app.commands  # type: ignore[attr-defined]
    assert command[1:3] == ["-m", "lazaret_ml"]
    assert command[-5:] == ["request", "org/model", "--revision", "v1", "--json"]
    assert served.client.get("/api/runs").json()["requests"][0]["model"] == "org/model"


@pytest.mark.parametrize("rent", [True, False, "yes", None])
def test_a_gpu_machine_is_rented_only_on_a_yes(served: Served, rent: object) -> None:
    assert served.post("/api/requests", {"model": "org/model", "rent_gpu": rent}).status_code == 202
    [command] = served.app.commands  # type: ignore[attr-defined]
    assert ("--yes" in command) is (rent is True)


def test_plan_shows_the_run_and_starts_nothing(served: Served) -> None:
    served.app.hub = lambda settings: FakeHub()
    response = served.post("/api/plan", {"model": "org/model"})
    assert response.status_code == 200, response.text
    plan = response.json()
    assert plan["model"] == "org/model"
    assert plan["checks_on"] == "this machine (Docker and gVisor)"
    assert plan["destination"].startswith("s3://bucket/models/org/model/")
    assert served.app.commands == []  # type: ignore[attr-defined]
    assert served.client.get("/api/runs").json()["runs"] == []


def test_plan_needs_an_approver_and_a_model(config: Path, served: Served) -> None:
    assert served.post("/api/plan", {"model": "--testing"}).status_code == 400
    app = make_app(config, approver=None)
    with pytest.raises(UiError, match="read only"):
        app.plan({"model": "org/model"})


@pytest.mark.parametrize("model", ["", "--testing", "org/model; rm -rf /", "../etc/passwd"])
def test_request_refuses_a_bad_model(served: Served, model: str) -> None:
    response = served.post("/api/requests", {"model": model})
    assert response.status_code == 400
    assert served.app.commands == []  # type: ignore[attr-defined]


def test_only_loopback_addresses() -> None:
    assert loopback("127.0.0.1") and loopback("localhost")
    assert not loopback("0.0.0.0")  # noqa: S104 - the case being refused
    assert not loopback("192.168.1.10")
    with pytest.raises(ValueError, match="loopback"):
        make_server(None, "0.0.0.0", 0)  # type: ignore[arg-type]  # noqa: S104


@pytest.mark.parametrize(
    ("error", "printed"),
    [(BrokenPipeError(), False), (ConnectionResetError(), False), (KeyError("bug"), True)],
)
def test_only_dropped_connections_are_quiet(
    served: Served, capsys: pytest.CaptureFixture[str], error: Exception, printed: bool
) -> None:
    try:
        raise error
    except Exception:
        served.server.handle_error(None, ("127.0.0.1", 1))  # type: ignore[arg-type]
    assert ("Traceback" in capsys.readouterr().err) is printed


@pytest.mark.parametrize(
    ("distro", "browser", "explorer", "started", "opened"),
    [
        ("Ubuntu", "", "/mnt/c/explorer.exe", True, False),
        ("Ubuntu", "", None, False, False),
        ("Ubuntu", "firefox", "/mnt/c/explorer.exe", False, True),
        ("", "", None, False, True),
    ],
)
def test_open_page_uses_the_windows_browser_on_wsl(
    monkeypatch: pytest.MonkeyPatch,
    distro: str,
    browser: str,
    explorer: str | None,
    started: bool,
    opened: bool,
) -> None:
    commands: list[list[str]] = []
    urls: list[str] = []
    monkeypatch.setenv("WSL_DISTRO_NAME", distro)
    monkeypatch.setenv("BROWSER", browser)
    monkeypatch.setattr("lazaret_ml.ui.server.shutil.which", lambda name: explorer)
    monkeypatch.setattr(
        "lazaret_ml.ui.server.subprocess.Popen", lambda cmd, **_: commands.append(cmd)
    )
    monkeypatch.setattr("lazaret_ml.ui.server.webbrowser.open", urls.append)
    url = "http://127.0.0.1:8321/"
    open_page(url)
    assert commands == ([[explorer, url]] if started else [])
    assert urls == ([url] if opened else [])


def test_headline_follows_the_run(config: Path) -> None:
    run = saved(config)
    assert state(run, ["1 warning(s) need sign-off: scan/x (0/1)"])[0] == "review"
    run.step("download").status = Status.RUNNING
    assert state(run, [])[1] == "Running: download"
    run.step("download").status = Status.FAILED
    assert state(run, ["step download is failed"])[0] == "failed"


def test_template_diff_against_the_base(config: Path, served: Served) -> None:
    run = saved(config, warn=False)
    base = "{% for m in messages %}<|im_start|>{{ m.role }}\n{{ m.content }}{% endfor %}"
    mine = "{% for m in messages %}<|im_start|>{{ m.role | lower }}\n{{ m.content }}{% endfor %}"
    run.templates = [
        TemplateRecord(
            name="default",
            sources=["tokenizer_config.json#default"],
            sha256="a" * 64,
            verdict="new",
        )
    ]
    store(config).save(run)
    folder = store(config).path(run.run_id).parent / "templates"
    (folder / BASE_DIR).mkdir(parents=True)
    (folder / f"{'a' * 64}.jinja").write_text(mine, encoding="utf-8")
    (folder / BASE_DIR / f"{'b' * 64}.jinja").write_text(base, encoding="utf-8")
    [view] = served.client.get(f"/api/runs/{run.run_id}").json()["template_views"]
    assert view["text"] == mine
    assert view["base_sha256"] == "b" * 64
    changed = [r for r in view["diff"] if r["tag"] != "same"]
    assert changed == [{"tag": "changed", "left": "{{ m.role }}", "right": "{{ m.role | lower }}"}]


def test_side_by_side_marks_added_and_removed_lines() -> None:
    rows = side_by_side("a\nb\nc", "a\nc\nd")
    assert {"tag": "removed", "left": "b", "right": ""} in rows
    assert {"tag": "added", "left": "", "right": "d"} in rows


def test_spawn_runs_without_a_shell(tmp_path: Path) -> None:
    from lazaret_ml.ui.server import spawn

    log = tmp_path / "log.txt"
    process = spawn(["python", "-c", "import sys; sys.stderr.write('boom')"], log)
    assert process.wait(timeout=30) == 0
    assert log.read_text(encoding="utf-8") == "boom"
    assert isinstance(process, subprocess.Popen)


def test_review_progress_follows_the_gate(config: Path) -> None:
    """Two warnings, each signed off by a different approver: the gate counts each
    warning on its own, so the run is promotable, and the page must say signed off.
    The page used to require one person to have signed every warning."""
    run = saved(config)
    template = run.step("template")
    template.checks.append(Check(name="match", status=Status.WARNING, detail="new template"))
    template.status = Status.WARNING
    scan_check = run.step("scan").checks[-1]
    run.sign_off("ana@example.com", "looked", warnings=[("scan", scan_check)])
    run.sign_off("ben@example.com", "looked", warnings=[("template", template.checks[-1])])
    store(config).save(run)
    detail = make_app(config).run(run.run_id)
    assert detail["promotable"] is True
    assert detail["review"] == {
        "mode": "single-operator",
        "required": 1,
        "warnings": 2,
        "signed_off": 2,
        "complete": True,
        "short": [],
    }
    assert "approvals_counted" not in detail
    script = (Path(__file__).parents[1] / "src/lazaret_ml/ui/static/app.js").read_text("utf-8")
    assert "approvals_counted" not in script
    assert "const signedOff = data.review.complete;" in script
    assert "data.review.short.map((s) => s.label)" in script  # per warning, also the gate's


def test_review_progress_lists_what_is_short(config: Path) -> None:
    run = saved(config)
    detail = make_app(config).run(run.run_id)
    assert detail["review"]["complete"] is False
    assert detail["review"]["short"] == [{"label": "scan/modelaudit", "approvals": 0}]


def test_run_detail_carries_the_next_commands(config: Path, served: Served) -> None:
    run = saved(config)
    detail = served.client.get(f"/api/runs/{run.run_id}").json()
    assert detail["decision_problem"] is None and detail["activity"] is None
    assert any(" approve " in item["command"] for item in detail["next_steps"])
    (config.parent / ".env").write_text("", encoding="utf-8")
    unkeyed = make_app(config).run(run.run_id)
    assert unkeyed["decision_problem"]
    assert not any(" approve " in item["command"] for item in unkeyed["next_steps"])


def test_failed_request_reports_its_error(config: Path) -> None:
    app = make_app(config)

    class Ended:
        def poll(self) -> int:
            return 2

    def spawner(command: list[str], log: Path) -> Any:
        log.write_text("", encoding="utf-8")
        log.with_suffix(OUTPUT_SUFFIX).write_text('{"error": "no such model"}', encoding="utf-8")
        return Ended()

    app.spawner = spawner
    item = app.request({"model": "org/model"})
    assert item["running"] is False
    assert "no such model" in str(item["error"])


def test_icon_is_served(served: Served) -> None:
    reply = served.client.get("/static/icon.svg")
    assert reply.status_code == 200
    assert reply.headers["content-type"].startswith("image/svg+xml")


def test_font_is_served_from_the_package(served: Served) -> None:
    reply = served.client.get("/static/inter.woff2")
    assert reply.status_code == 200
    assert reply.headers["content-type"] == "font/woff2"
    assert reply.content.startswith(b"wOF2")
    assert "font-src 'self'" in reply.headers["content-security-policy"]


def test_static_files_load_nothing_from_elsewhere(served: Served) -> None:
    static = Path(__file__).parents[1] / "src/lazaret_ml/ui/static"
    used = set()
    for name in ("index.html", "app.css"):
        text = (static / name).read_text("utf-8")
        assert not re.search(r"(?:https?:)?//[a-z]", text)
        used |= set(re.findall(r"/static/[\w.-]+", text))
    for path in used:
        assert served.client.get(path).status_code == 200, path


def test_every_check_has_a_plain_name() -> None:
    root = Path(__file__).parents[1] / "src/lazaret_ml"
    script = (root / "ui/static/app.js").read_text("utf-8")
    table = script.split("const NAMES = {", 1)[1].split("};", 1)[0]
    named = set(re.findall(r'"?([a-z][a-z-]*)"?: "', table))
    recorded = set()
    for path in (root / "steps").glob("*.py"):
        recorded |= set(re.findall(r'\brecord\(\s*"([a-z-]+)"', path.read_text("utf-8")))
    recorded |= {*scan.CHECKS, scan.DETONATION, *template_check.CHECKS}
    assert len(recorded) > 40
    assert recorded - named == set()


SAMPLE = {
    "class": "pickle code execution",
    "description": "A checkpoint that runs a command when it is loaded.",
    "defence": "block",
    "outcome": "blocked",
    "category": "held",
    "detected": True,
}


@pytest.mark.parametrize(
    ("change", "expected"),
    [
        ({}, "caught"),
        ({"category": "flagged-not-held", "outcome": "flagged"}, "missed"),
        ({"category": "missed", "outcome": "passed", "detected": False}, "missed"),
        (
            {"defence": "pass", "category": None, "outcome": "passed", "detected": False},
            "clean",
        ),
        ({"defence": "pass", "category": None, "outcome": "flagged"}, "false-alarm"),
    ],
)
def test_a_saved_benchmark_sample_shows_its_score(
    config: Path, served: Served, change: dict[str, Any], expected: str
) -> None:
    run = saved(config, mode=Mode.TESTING)
    folder = store(config).path(run.run_id).parent
    (folder / SAVED_SAMPLE).write_text(json.dumps({**SAMPLE, **change}), encoding="utf-8")
    listed = served.client.get("/api/runs").json()["runs"][0]
    assert (listed["state"], listed["benchmark"]) == (expected, SAMPLE["class"])
    shown = served.client.get(f"/api/runs/{run.run_id}").json()
    assert shown["benchmark"]["description"] == SAMPLE["description"]
    assert shown["next_steps"] == []
    assert not shown["promotable"]


def test_a_real_run_never_shows_a_benchmark_score(config: Path, served: Served) -> None:
    run = saved(config)
    folder = store(config).path(run.run_id).parent
    (folder / SAVED_SAMPLE).write_text(json.dumps(SAMPLE), encoding="utf-8")
    listed = served.client.get("/api/runs").json()["runs"][0]
    assert listed["benchmark"] is None
    assert listed["state"] != "caught"
