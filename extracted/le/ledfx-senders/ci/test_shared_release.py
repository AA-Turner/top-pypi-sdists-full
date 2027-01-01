"""Consumer authority remains explicit around the pinned shared transaction."""

import json
import os
import re
import subprocess
import sys
import textwrap
import tomllib
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def test_release_workflow_preserves_identity_gates_and_same_run_artifacts() -> None:
    workflow = (ROOT / ".github/workflows/ci.yml").read_text()
    job = workflow.split("\n  publish-release:\n", 1)[1]
    for required in (
        "needs: [plan, ci-passed]",
        "github.repository == 'LedFx/ledfx-senders'",
        "github.event_name == 'push'",
        "startsWith(github.ref, 'refs/tags/v')",
        "needs.plan.outputs.release == 'true'",
        "environment: pypi",
        "queue: max",
        "cancel-in-progress: false",
        "name: sender-dist",
        "permission-contents: write",
        "permission-attestations: write",
    ):
        assert required in job
    assert "run-id:" not in job
    assert workflow.count("id-token: write") == 1
    pins = re.findall(
        r"uses: LedFx/release-ci/actions/release@([0-9a-f]{40})(?:[ \t]+#.*)?[ \t]*$",
        job,
        re.MULTILINE,
    )
    assert len(pins) == 3 and len(set(pins)) == 1
    assert job.count("uses: LedFx/release-ci/actions/release@") == 3
    assert job.count("project: release-tools") == 3
    assert job.count("wheel-plan: ${{ needs.plan.outputs.wheel-plan }}") == 3
    planning = re.findall(
        r"uses: LedFx/release-ci/actions/plan@([0-9a-f]{40})(?:[ \t]+#.*)?[ \t]*$",
        workflow,
        re.MULTILINE,
    )
    assert planning == [pins[0]]
    assert "sparse-checkout-cone-mode: false" in job
    assert "pyproject.toml" in job
    assert "policy:" not in workflow
    assert (
        "uv run --frozen --only-group wheel-build python -m cibuildwheel ." in workflow
    )
    assert (
        '--config-file pyproject.toml --platform "$PLATFORM" --archs "$ARCH"'
        in workflow
    )
    assert "uses: pypa/cibuildwheel@" not in workflow
    assert (
        job.index("phase: prepare")
        < job.index("uses: actions/attest@")
        < job.index("phase: check-upload")
        < job.index("uses: pypa/gh-action-pypi-publish@")
        < job.index("phase: finalize")
    )
    assert "bundle-path" in job and "sender-release-snapshot.json" in job
    assert "softprops" not in workflow and "--clobber" not in workflow


def test_pyproject_keeps_native_portable_matrix() -> None:
    config = tomllib.loads((ROOT / "pyproject.toml").read_text())
    rows = config["tool"]["release-ci"]["targets"]
    assert rows and len({(row["platform"], row["arch"]) for row in rows}) == len(rows)
    assert all({"runner", "platform", "arch"} <= set(row) for row in rows)
    dependencies = config["dependency-groups"]["wheel-build"]
    assert len(dependencies) == 1
    assert re.fullmatch(
        r"cibuildwheel(?:\[uv\])?==[0-9]+\.[0-9]+\.[0-9]+", dependencies[0]
    )
    assert config["project"]["name"] == "ledfx-senders"
    assert set(config["tool"]["release-ci"]) == {"targets"}
    assert not (ROOT / ".github/release-policy.json").exists()


def test_upload_sidecars_leave_frozen_inputs_unchanged(tmp_path: Path) -> None:
    workflow = (ROOT / ".github/workflows/ci.yml").read_text()
    match = re.search(
        r"(?m)^      - name: Stage verified distributions for PyPI\n"
        r"(?:(?:^        .*\n)|(?:^\n))*?^        run: \|\n"
        r"((?:^          .*\n|^\n)+)",
        workflow,
    )
    assert match is not None, "The uploader needs a separate verified input copy"
    stage = workflow.split("      - name: Stage verified distributions for PyPI\n", 1)[
        1
    ].split("\n      - ", 1)[0]
    assert "if: steps.upload.outputs.pypi_upload == 'true'" in stage
    assert "working-directory: ${{ github.workspace }}" in stage
    assert workflow.index("phase: check-upload") < workflow.index(
        "Stage verified distributions for PyPI"
    )
    uploader = workflow.split("uses: pypa/gh-action-pypi-publish@", 1)[1].split(
        "\n      - ", 1
    )[0]
    assert "packages-dir: pypi-dist/" in uploader
    script = textwrap.dedent(match.group(1))
    original = tmp_path / "dist"
    original.mkdir()
    frozen = {
        "example-1.0-py3-none-any.whl": b"tested wheel",
        "example-1.0.tar.gz": b"tested sdist",
    }
    for name, data in frozen.items():
        (original / name).write_bytes(data)
    result = subprocess.run(
        ["bash", "-euo", "pipefail", "-c", script],
        cwd=tmp_path,
        env={**os.environ, "GITHUB_WORKSPACE": str(tmp_path)},
        capture_output=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    staging = tmp_path / "pypi-dist"
    assert {p.name: p.read_bytes() for p in staging.iterdir()} == frozen
    for name in frozen:
        (staging / (name + ".publish.attestation")).write_bytes(
            b"generated PyPI sidecar"
        )
    assert {p.name: p.read_bytes() for p in original.iterdir()} == frozen
    before_retry = {p.name: p.read_bytes() for p in staging.iterdir()}
    retry = subprocess.run(
        ["bash", "-euo", "pipefail", "-c", script],
        cwd=tmp_path,
        env={**os.environ, "GITHUB_WORKSPACE": str(tmp_path)},
        capture_output=True,
        check=False,
    )
    assert retry.returncode != 0
    assert {p.name: p.read_bytes() for p in staging.iterdir()} == before_retry
    assert {p.name: p.read_bytes() for p in original.iterdir()} == frozen


def _ci_passed(plan: dict[str, str], results: dict[str, str]) -> tuple[bool, str]:
    """Run the CI passed step on the given job results."""
    workflow = (ROOT / ".github/workflows/ci.yml").read_text()
    job = workflow.split("\n  ci-passed:\n", 1)[1].split("\n  publish-release:\n", 1)[0]
    match = re.search(r"(?m)^        run: \|\n((?:^          .*\n|^\n)+)", job)
    assert match is not None, "CI passed needs a script"
    listed = re.search(r"(?m)^    needs: \[(.+)\]$", job)
    assert listed is not None
    assert set(listed.group(1).split(", ")) == set(results)
    needs = {
        name: {"result": result, "outputs": plan if name == "plan" else {}}
        for name, result in results.items()
    }
    done = subprocess.run(
        ["bash", "-euo", "pipefail", "-c", textwrap.dedent(match.group(1))],
        env={**os.environ, "NEEDS": json.dumps(needs)},
        capture_output=True,
        text=True,
        check=False,
    )
    return done.returncode == 0, done.stdout + done.stderr


# The jobs that the plan may leave out, and those that the merge queue runs.
PLANNED = (
    "native-kernel",
    "native-hue-interop",
    "native-wheels",
    "native-wheel-runtime",
    "native-wheel-runtime-armv7l",
    "sender-package",
    "source-install",
)
QUEUED = ("native-kernel", "native-wheels", "native-wheel-runtime")


def _planned(*jobs: str) -> tuple[dict[str, str], dict[str, str]]:
    """The plan's answers for these jobs, and the results of a green run."""
    plan = {job: "true" if job in jobs else "false" for job in PLANNED}
    results = {job: "success" if job in jobs else "skipped" for job in PLANNED}
    return plan, {"plan": "success", "lint": "success", **results}


def test_ci_passed_needs_every_planned_job_to_succeed() -> None:
    everything, full = _planned(*PLANNED)
    queue, queued = _planned(*QUEUED)
    version, version_only = _planned()

    for plan, results in ((everything, full), (queue, queued), (version, version_only)):
        passed, output = _ci_passed(plan, results)
        assert passed, output
        for name in results:
            for result in ("failure", "cancelled", "abandoned", ""):
                passed, output = _ci_passed(plan, {**results, name: result})
                assert not passed, output

    # A job that should have run was skipped, and one that shouldn't have, ran.
    for plan, results in (
        (everything, version_only),
        (version, full),
        (queue, full),
        (everything, queued),
    ):
        passed, output = _ci_passed(plan, results)
        assert not passed, output
    # No runner took the macOS wheels, so what needs them was skipped.
    after_wheels = PLANNED[PLANNED.index("native-wheels") + 1 :]
    no_wheels = {**full, **dict.fromkeys(after_wheels, "skipped")}
    passed, output = _ci_passed(everything, {**no_wheels, "native-wheels": "abandoned"})
    assert not passed, output
    # A failed plan has no outputs.
    failed_plan = {**dict.fromkeys(full, "skipped"), "plan": "failure"}
    passed, output = _ci_passed({}, failed_plan)
    assert not passed, output


@pytest.mark.parametrize("job", PLANNED)
def test_a_job_and_ci_passed_read_the_same_plan_output(job: str) -> None:
    workflow = (ROOT / ".github/workflows/ci.yml").read_text()
    planning = workflow.split("\n  plan:\n", 1)[1].split("\n  lint:\n", 1)[0]
    assert f"      {job}: ${{{{ steps.hosts.outputs.{job} }}}}\n" in planning
    text = re.split(r"(?m)^  (?=\S)", workflow.split(f"\n  {job}:\n", 1)[1])[0]
    assert f"\n    if: needs.plan.outputs.{job} == 'true'\n" in text
    needs = re.search(r"(?m)^    needs: \[(.+)\]$", text)
    assert needs is not None and "plan" in needs[1].split(", ")


def _resolved_source(expression: str, context: dict[str, str]) -> str:
    expression = expression.strip()
    assert expression.startswith("${{") and expression.endswith("}}"), expression
    terms = [term.strip() for term in expression[3:-2].split("||")]
    assert terms in (
        ["github.sha"],
        ["github.event.pull_request.head.sha", "github.sha"],
    ), "unsupported source binding"
    return next(context[term] for term in terms if context[term])


def _step_binding(step: str, key: str, default: str | None = None) -> str:
    match = re.search(rf"(?m)^\s+{re.escape(key)}: (.+)$", step)
    if match is not None:
        return match.group(1)
    assert default is not None, f"missing {key} binding"
    return default


@pytest.mark.parametrize("event", ["pull_request", "merge_group", "main", "tag"])
def test_plan_source_matches_actual_checkout_and_audit(
    tmp_path: Path, event: str
) -> None:
    def git(*arguments: str) -> str:
        return subprocess.check_output(
            ["git", "-C", str(tmp_path), *arguments],
            text=True,
            stderr=subprocess.PIPE,
            timeout=10,
        ).strip()

    git("init", "--quiet", "--initial-branch=main")
    commit = (
        "-c",
        "user.name=Source Binding Test",
        "-c",
        "user.email=source@example.invalid",
        "-c",
        "commit.gpgsign=false",
        "commit",
        "--quiet",
        "--allow-empty",
        "-m",
    )
    git(*commit, "PR source")
    pull_request_head = git("rev-parse", "HEAD")
    git(*commit, "Event source differs from PR head")
    event_sha = git("rev-parse", "HEAD")
    context = {
        "github.event.pull_request.head.sha": pull_request_head
        if event == "pull_request"
        else "",
        "github.sha": event_sha,
    }
    workflow = (ROOT / ".github/workflows/ci.yml").read_text()
    planning_job = workflow.split("\n  plan:\n", 1)[1].split("\n  lint:\n", 1)[0]
    steps = re.split(r"(?m)^      - ", planning_job)
    checkout = next(step for step in steps if "uses: actions/checkout@" in step)
    planner = next(
        step for step in steps if "uses: LedFx/release-ci/actions/plan@" in step
    )
    checkout_sha = _resolved_source(_step_binding(checkout, "ref"), context)
    # The pinned plan action's published default is github.sha. Exercise that
    # default when the consumer omits its input, reproducing the hosted failure.
    supplied_sha = _resolved_source(
        _step_binding(planner, "source-sha", "${{ github.sha }}"), context
    )
    audit_sha = _resolved_source(_step_binding(workflow, "SOURCE_SHA"), context)
    git("checkout", "--quiet", "--detach", checkout_sha)
    actual_head = git("rev-parse", "HEAD")
    expected = pull_request_head if event == "pull_request" else event_sha
    assert actual_head == expected
    assert supplied_sha == actual_head, "plan input labels another source as tested"
    assert audit_sha == actual_head, "wheel audit labels another source as tested"
    if event == "pull_request":
        assert supplied_sha != event_sha, (
            "synthetic PR merge must not label head wheels"
        )


WORKFLOW_ONLY = ".github/workflows/pr-title.yml"
INTEL = "macos-x86_64"


def _decide(
    tmp_path: Path,
    files: list[tuple[str, str | None]],
    *,
    event: str = "pull_request",
    base: str = "main",
    changed: int | None = None,
    api_fails: bool = False,
    version_only: str = "",
) -> dict[str, str]:
    """Run the plan job's choice of jobs and hosts, with a stand-in for gh."""
    workflow = (ROOT / ".github/workflows/ci.yml").read_text()
    job = workflow.split("\n  plan:\n", 1)[1].split("\n  lint:\n", 1)[0]
    step = job.split("      - id: hosts\n", 1)[1]
    script = textwrap.dedent(step.split("        run: |\n", 1)[1])
    listed = "\n".join(
        json.dumps({"filename": name, "previous_filename": old}) for name, old in files
    )
    (tmp_path / "files").write_text(listed)
    gh = tmp_path / "gh"
    gh.write_text('#!/bin/sh\ncat "$FILES"\nexit "$GH_STATUS"\n')
    gh.chmod(0o755)
    config = tomllib.loads((ROOT / "pyproject.toml").read_text())
    output = tmp_path / "output"
    pull_request = event == "pull_request"
    done = subprocess.run(
        ["bash", "-eo", "pipefail", "-c", script],
        env={
            **os.environ,
            "PATH": f"{tmp_path}{os.pathsep}{os.environ['PATH']}",
            "FILES": str(tmp_path / "files"),
            "GH_STATUS": "1" if api_fails else "0",
            "REPO": "LedFx/ledfx-senders",
            "EVENT": event,
            "VERSION_ONLY": version_only,
            "PR": "1" if pull_request else "",
            "BASE_REF": base if pull_request else "",
            "CHANGED_FILES": str(len(files) if changed is None else changed)
            if pull_request
            else "",
            "MATRIX": json.dumps({"include": config["tool"]["release-ci"]["targets"]}),
            "GITHUB_OUTPUT": str(output),
            "GITHUB_STEP_SUMMARY": str(tmp_path / "summary"),
        },
        capture_output=True,
        text=True,
        check=False,
    )
    assert done.returncode == 0, done.stdout + done.stderr
    return dict(line.split("=", 1) for line in output.read_text().splitlines())


def _hosts(
    tmp_path: Path,
    files: list[tuple[str, str | None]],
    *,
    event: str = "pull_request",
    base: str = "main",
    changed: int | None = None,
    api_fails: bool = False,
) -> tuple[set[str], list[str]]:
    """The targets that are built, and those of the installed-wheel tests."""
    outputs = _decide(
        tmp_path,
        files,
        event=event,
        base=base,
        changed=changed,
        api_fails=api_fails,
    )
    wheels = {row["target"] for row in json.loads(outputs["matrix"])["include"]}
    tests = [row["target"] for row in json.loads(outputs["runtime-matrix"])["include"]]
    return wheels, tests


@pytest.mark.skipif(sys.platform == "win32", reason="the step runs on Linux")
def test_the_merge_queue_builds_and_tests_on_linux_and_windows(tmp_path: Path) -> None:
    outputs = _decide(tmp_path, [], event="merge_group")
    assert {job: outputs[job] for job in PLANNED} == _planned(*QUEUED)[0]
    built = [row["target"] for row in json.loads(outputs["matrix"])["include"]]
    assert sorted(built) == ["linux-x86_64", "windows-amd64"]
    tested = json.loads(outputs["runtime-matrix"])["include"]
    assert [(row["target"], row["pythons"]) for row in tested] == [
        ("linux-x86_64", "3.11 3.15"),
        ("windows-amd64", "3.11 3.15"),
    ]


@pytest.mark.skipif(sys.platform == "win32", reason="the step runs on Linux")
@pytest.mark.parametrize("event", ["pull_request", "merge_group", "push"])
def test_a_version_only_change_runs_no_native_job(tmp_path: Path, event: str) -> None:
    outputs = _decide(tmp_path, [], event=event, version_only="true")
    assert {job: outputs[job] for job in PLANNED} == _planned()[0]


@pytest.mark.skipif(sys.platform == "win32", reason="the step runs on Linux")
@pytest.mark.parametrize(
    "event", ["pull_request", "push", "schedule", "workflow_dispatch"]
)
def test_every_job_runs_outside_the_merge_queue(tmp_path: Path, event: str) -> None:
    # version-scope gives no answer for some events: that is not "version only".
    for version_only in ("", "false"):
        outputs = _decide(tmp_path, [], event=event, version_only=version_only)
        assert {job: outputs[job] for job in PLANNED} == _planned(*PLANNED)[0]


@pytest.mark.skipif(sys.platform == "win32", reason="the step runs on Linux")
def test_the_installed_wheel_tests_cover_every_host(tmp_path: Path) -> None:
    config = tomllib.loads((ROOT / "pyproject.toml").read_text())
    targets = {row["target"] for row in config["tool"]["release-ci"]["targets"]}
    wheels, tests = _hosts(tmp_path, [], event="push")
    assert wheels == targets
    # armv7l has a job of its own.
    assert set(tests) == targets - {"linux-armv7l"}


@pytest.mark.parametrize(
    ("job", "limit", "pythons"),
    [
        ("native-wheel-runtime", r'time_limit\.py" (\d+) ', 7),
        ("native-wheel-runtime", r"\$limit (\d+) ", 7),
        ("native-wheel-runtime-armv7l", r"--kill-after=30 (\d+) ", 4),
    ],
)
def test_a_job_has_time_for_every_python_to_hang(
    job: str, limit: str, pythons: int
) -> None:
    workflow = (ROOT / ".github/workflows/ci.yml").read_text()
    text = workflow.split(f"\n  {job}:\n", 1)[1]
    seconds = re.search(limit, text)
    minutes = re.search(r"(?m)^    timeout-minutes: (\d+)$", text)
    assert seconds is not None and minutes is not None
    # Five minutes for the setup before the first Python.
    assert pythons * (int(seconds[1]) + 30) + 300 <= int(minutes[1]) * 60


def _built_pythons() -> list[str]:
    """The Pythons that cibuildwheel builds a wheel for."""
    config = tomllib.loads((ROOT / "pyproject.toml").read_text())
    pythons: list[str] = []
    for selector in config["tool"]["cibuildwheel"]["build"].split():
        match = re.fullmatch(r"cp3\{([0-9,]+)\}(t?)-\*", selector)
        assert match is not None, f"unknown build selector: {selector}"
        pythons += [f"3.{minor}{match[2]}" for minor in match[1].split(",")]
    return sorted(pythons)


@pytest.mark.skipif(sys.platform == "win32", reason="the step runs on Linux")
def test_every_built_wheel_is_tested_on_its_python(tmp_path: Path) -> None:
    _hosts(tmp_path, [], event="push")
    outputs = (tmp_path / "output").read_text().splitlines()
    matrix = dict(line.split("=", 1) for line in outputs)["runtime-matrix"]
    tested: dict[str, list[str]] = {}
    for row in json.loads(matrix)["include"]:
        tested.setdefault(row["target"], []).extend(row["pythons"].split())
    for target, pythons in tested.items():
        assert sorted(pythons) == _built_pythons(), target
    workflow = (ROOT / ".github/workflows/ci.yml").read_text()
    job = workflow.split("\n  native-wheel-runtime-armv7l:\n", 1)[1]
    shards = re.search(r"(?m)^        pythons: (\[.*\])$", job)
    assert shards is not None
    armv7l = [python for shard in json.loads(shards[1]) for python in shard.split()]
    # "system" is Debian's own Python, with its NumPy.
    assert sorted(armv7l) == sorted([*_built_pythons(), "system"])


@pytest.mark.skipif(sys.platform == "win32", reason="the step runs on Linux")
@pytest.mark.parametrize(
    "files",
    [
        [("README.md", None)],
        [(WORKFLOW_ONLY, None), ("renovate.json", None)],
        [("validation/a/evidence.tar.gz", None), ("hk.pkl", None)],
        [("src/ledfx_senders/ddp.py", None), ("src/ledfx_senders/_native.pyi", None)],
        [("tests/test_artnet.py", None), ("ci/native_wheel_smoke.py", None)],
        [("tests/fixtures/e131/data.bin", None), ("ci/install-native-rust.sh", None)],
        [(".github/workflows/ci.yml", None)],
        [("mise.toml", None), ("mise.lock", None)],
    ],
)
def test_a_pull_request_without_native_or_packaging_code_leaves_intel_macos_out(
    tmp_path: Path, files: list[tuple[str, str | None]]
) -> None:
    wheels, tests = _hosts(tmp_path, files)
    assert INTEL not in wheels and "macos-arm64" in wheels
    assert INTEL not in tests and "macos-arm64" in tests


@pytest.mark.skipif(sys.platform == "win32", reason="the step runs on Linux")
@pytest.mark.parametrize(
    "path",
    [
        "pyproject.toml",
        "uv.lock",
        "rust-toolchain.toml",
        "pdm_build.py",
        "native/src/lib.rs",
        "native/README.md",
        "native/bench/receiver/test_receiver.py",
        "src/ledfx_senders/py.typed",
        "src/ledfx_senders/kernel.c",
        ".github/workflows/new.yml",
        "a-new-file",
        "ci/audit_native_wheels.py",
        "tools/new.py",
    ],
)
def test_intel_macos_runs_when_native_or_packaging_code_may_change(
    tmp_path: Path, path: str
) -> None:
    wheels, tests = _hosts(tmp_path, [("README.md", None), (path, None)])
    assert INTEL in wheels and tests.count(INTEL) == 2


@pytest.mark.skipif(sys.platform == "win32", reason="the step runs on Linux")
def test_intel_macos_runs_when_the_files_are_not_known(tmp_path: Path) -> None:
    prose: list[tuple[str, str | None]] = [("README.md", None)]
    cases = [
        _hosts(tmp_path, prose, event="push"),
        _hosts(tmp_path, prose, event="workflow_dispatch"),
        _hosts(tmp_path, prose, event="schedule"),
        _hosts(tmp_path, prose, base="feat/lower-layer"),
        _hosts(tmp_path, prose, api_fails=True),
        _hosts(tmp_path, prose, changed=2),
        _hosts(tmp_path, []),
        # Renamed out of the native code.
        _hosts(tmp_path, [("notes.md", "native/notes.rs")]),
    ]
    for wheels, tests in cases:
        assert INTEL in wheels and INTEL in tests
