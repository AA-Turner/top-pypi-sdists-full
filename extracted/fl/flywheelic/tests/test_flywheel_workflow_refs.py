"""Tests for Flywheel wrapper workflow ref automation."""

from __future__ import annotations

import io
import json
import textwrap
import zipfile
from collections.abc import Callable
from pathlib import Path
from typing import Any, NoReturn

import pytest
import yaml

from methodology_framework.check_flywheel_workflow_refs import build_parser as check_parser
from methodology_framework.check_flywheel_workflow_refs import main as check_main
from methodology_framework.flywheel_workflow_refs import (
    PACKAGED_WRAPPER_TEMPLATE_RESOURCE,
    VERSION_FILE,
    WHEEL_RELEASE_POLICY_PATH,
    LiveReleasePolicy,
    ReleasePolicy,
    check_workflow_refs,
    evaluate_version_freshness,
    fetch_latest_published_release_policy,
    find_flywheel_refs,
    find_flywheel_version_inputs,
    format_mismatch,
    load_packaged_release_policy,
    load_release_policy_file,
    normalize_version_ref,
    parse_release_policy,
    parse_version_ref,
    update_workflow_refs,
)
from methodology_framework.update_flywheel_workflow_refs import main as update_main

REPO_ROOT = Path(__file__).resolve().parents[1]
WRAPPER_TEMPLATE_ROOT = REPO_ROOT.joinpath(
    "src", "methodology_framework", *PACKAGED_WRAPPER_TEMPLATE_RESOURCE
)
VERSION_GUARD_WRAPPER_TEMPLATE = WRAPPER_TEMPLATE_ROOT / "flywheel-version-guard.yml"


def _write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def _wrapper(ref: str = "v0.4.6", *, flywheel_version: str | None = None) -> str:
    fv_line = ""
    if flywheel_version is not None:
        fv_line = f'\n      flywheel_version: "{flywheel_version}"'
    return textwrap.dedent(
        f"""\
        jobs:
          sync:
            uses: invoice-cloud/Flywheel/.github/workflows/sync.yml@{ref}
            with:
              install_from_local: false{fv_line}
        """
    )


def _build_register_wrapper(ref: str = "v0.4.13", *, flywheel_version: str = "0.4.13") -> str:
    return textwrap.dedent(
        f"""\
        name: Flywheel build and register playbook wrapper

        on:
          workflow_call:
            inputs:
              playbook_body_path:
                description: "Path within the caller's repo to the parameterized playbook body"
                required: true
                type: string
              bindings_path:
                description: "Path within the caller's repo to the per-project bindings file"
                required: true
                type: string
          workflow_dispatch:
            inputs:
              playbook_body_path:
                description: "Path within this repo to the parameterized playbook body"
                required: true
                type: string
                default: "methodology/playbooks/router-base.body.md"
              bindings_path:
                description: "Path within this repo to .flywheel/playbook-bindings.yml"
                required: true
                type: string
                default: ".flywheel/playbook-bindings.yml"

        jobs:
          version-guard:
            uses: ./.github/workflows/flywheel-version-guard.yml
            with:
              wrapper_file: .github/workflows/flywheel-build-and-register.yml

          build-and-register:
            needs: version-guard
            uses: invoice-cloud/Flywheel/.github/workflows/build-and-register.yml@{ref}
            with:
              playbook_body_path: ${{{{ inputs.playbook_body_path }}}}
              bindings_path: ${{{{ inputs.bindings_path }}}}
              devin-org-id: ${{{{ vars.DEVIN_ORG_ID }}}}
              devin-playbook-scope: ${{{{ vars.DEVIN_PLAYBOOK_SCOPE || 'org' }}}}
              devin-api-root: ${{{{ vars.DEVIN_API_ROOT }}}}
              flywheel_version: "{flywheel_version}"
              install_from_local: false
        """
    )


def _old_build_register_wrapper(ref: str = "v0.4.6") -> str:
    return textwrap.dedent(
        f"""\
        name: Flywheel build and register playbook wrapper

        on:
          workflow_call:
            inputs:
              playbook_body_path:
                description: "Path within the caller's repo to the parameterized playbook body"
                required: true
                type: string
              bindings_path:
                description: "Path within the caller's repo to the per-project bindings file"
                required: true
                type: string

        jobs:
          build-and-register:
            uses: invoice-cloud/Flywheel/.github/workflows/build-and-register.yml@{ref}
            with:
              playbook_body_path: ${{{{ inputs.playbook_body_path }}}}
              bindings_path: docs/jira-pickup-config.md
              devin-org-id: ${{{{ vars.DEVIN_ORG_ID }}}}
        """
    )


def _policy(
    *,
    latest: str = "v0.4.6",
    minimum_supported: str = "v0.4.6",
    max_minor_lag: int = 3,
    blocked_versions: list[str] | None = None,
    warning_versions: list[str] | None = None,
) -> str:
    return (
        "{\n"
        f'  "latest": "{latest}",\n'
        f'  "minimum_supported": "{minimum_supported}",\n'
        f'  "max_minor_lag": {max_minor_lag},\n'
        f'  "blocked_versions": {blocked_versions or []},\n'.replace("'", '"')
        + f'  "warning_versions": {warning_versions or []}\n'.replace("'", '"')
        + "}\n"
    )


def _write_policy(tmp_path: Path, content: str | None = None) -> Path:
    policy_file = tmp_path / "policy.json"
    _write(policy_file, content or _policy())
    return policy_file


def _live_policy(
    *,
    package_version: str = "0.11.0",
    latest: str = "v0.11.0",
    minimum_supported: str = "v0.11.0",
    max_minor_lag: int = 3,
    blocked_versions: list[str] | None = None,
) -> LiveReleasePolicy:
    return LiveReleasePolicy(
        package_version=package_version,
        policy=parse_release_policy(
            {
                "latest": latest,
                "minimum_supported": minimum_supported,
                "max_minor_lag": max_minor_lag,
                "blocked_versions": blocked_versions or [],
                "warning_versions": [],
            }
        ),
    )


def _aligned_repo(tmp_path: Path, version: str) -> Path:
    _write(tmp_path / VERSION_FILE, f"{version}\n")
    wrapper_file = Path(".github/workflows/flywheel-sync.yml")
    _write(
        tmp_path / wrapper_file,
        _wrapper(version, flywheel_version=version.removeprefix("v")),
    )
    return wrapper_file


class _FakeResponse:
    def __init__(self, payload: bytes) -> None:
        self._payload = payload

    def read(self) -> bytes:
        return self._payload

    def __enter__(self) -> _FakeResponse:
        return self

    def __exit__(self, *_exc: object) -> bool:
        return False


def _wheel_bytes(policy_json: str) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("methodology_framework/__init__.py", "")
        if policy_json:
            archive.writestr(WHEEL_RELEASE_POLICY_PATH, policy_json)
    return buffer.getvalue()


def _pypi_metadata(version: str, wheel_url: str) -> dict[str, Any]:
    return {
        "info": {"version": version},
        "releases": {
            version: [
                {"packagetype": "sdist", "url": "https://files.invalid/FlywheelIC.tar.gz"},
                {
                    "packagetype": "bdist_wheel",
                    "url": "https://files.invalid/yanked.whl",
                    "yanked": True,
                },
                {"packagetype": "bdist_wheel", "url": wheel_url, "yanked": False},
            ],
            "0.99.0rc1": [
                {
                    "packagetype": "bdist_wheel",
                    "url": "https://files.invalid/prerelease.whl",
                    "yanked": False,
                }
            ],
        },
    }


def _fake_urlopen(responses: dict[str, bytes], calls: list[str]) -> Callable[..., _FakeResponse]:
    def urlopen(url: str, timeout: float | None = None) -> _FakeResponse:
        calls.append(url)
        if url not in responses:
            raise AssertionError(f"unexpected fetch: {url}")
        return _FakeResponse(responses[url])

    return urlopen


def _version_guard_checker_argv(repo_root: Path, wrapper_file: Path) -> list[str]:
    """Return the checker argv the materialized version-guard wrapper actually runs."""
    workflow = yaml.safe_load(VERSION_GUARD_WRAPPER_TEMPLATE.read_text(encoding="utf-8"))
    run = next(
        step["run"]
        for step in workflow["jobs"]["guard"]["steps"]
        if step.get("name") == "Check Flywheel wrapper refs and freshness policy"
    )
    tokens = [token for token in run.split() if token != "\\"]
    assert tokens[:3] == [
        "python",
        "-m",
        "methodology_framework.check_flywheel_workflow_refs",
    ]
    substitutions = {".": str(repo_root), '"$WRAPPER_FILE"': wrapper_file.as_posix()}
    return [substitutions.get(token, token) for token in tokens[3:]]


def test_version_parsing_accepts_stable_refs_with_outer_whitespace() -> None:
    assert normalize_version_ref(" v0.4.7\n") == "v0.4.7"
    assert parse_version_ref("v1.2.3").minor == 2


@pytest.mark.parametrize("version", ["0.4.7", "v0.4", "v0.4.7-rc.1", "main", "v0.4.7\nx"])
def test_version_parsing_rejects_invalid_refs(version: str) -> None:
    with pytest.raises(ValueError, match="Invalid Flywheel version ref"):
        normalize_version_ref(version)


def test_release_policy_file_parses_required_fields(tmp_path: Path) -> None:
    policy = load_release_policy_file(
        _write_policy(
            tmp_path,
            _policy(
                latest="v0.7.0",
                minimum_supported="v0.4.0",
                blocked_versions=["v0.2.0"],
                warning_versions=["v0.4.0"],
            ),
        ),
        repo_root=tmp_path,
    )

    assert policy.latest == "v0.7.0"
    assert policy.minimum_supported == "v0.4.0"
    assert policy.max_minor_lag == 3
    assert policy.blocked_versions == ("v0.2.0",)
    assert policy.warning_versions == ("v0.4.0",)


def test_packaged_release_policy_parses() -> None:
    policy = load_packaged_release_policy()

    assert policy.latest.startswith("v")
    assert policy.minimum_supported.startswith("v")
    assert policy.max_minor_lag == 3


def test_release_policy_rejects_missing_required_fields() -> None:
    with pytest.raises(ValueError, match="missing required field"):
        parse_release_policy({"latest": "v0.4.6"})


def test_current_version_equal_latest_passes() -> None:
    result = evaluate_version_freshness(
        "v0.4.6",
        parse_release_policy(
            {
                "latest": "v0.4.6",
                "minimum_supported": "v0.4.6",
                "max_minor_lag": 3,
                "blocked_versions": [],
                "warning_versions": [],
            }
        ),
    )

    assert result.failures == ()
    assert result.minor_lag == 0


def test_current_version_within_max_minor_lag_passes() -> None:
    result = evaluate_version_freshness(
        "v0.4.6",
        parse_release_policy(
            {
                "latest": "v0.7.0",
                "minimum_supported": "v0.4.0",
                "max_minor_lag": 3,
                "blocked_versions": [],
                "warning_versions": [],
            }
        ),
    )

    assert result.failures == ()
    assert result.minor_lag == 3


def test_current_version_beyond_max_minor_lag_fails() -> None:
    result = evaluate_version_freshness(
        "v0.3.0",
        parse_release_policy(
            {
                "latest": "v0.7.0",
                "minimum_supported": "v0.3.0",
                "max_minor_lag": 3,
                "blocked_versions": [],
                "warning_versions": [],
            }
        ),
    )

    assert result.minor_lag == 4
    assert any("exceeds the allowed lag" in failure for failure in result.failures)


def test_current_version_below_minimum_supported_fails() -> None:
    result = evaluate_version_freshness(
        "v0.3.9",
        parse_release_policy(
            {
                "latest": "v0.7.0",
                "minimum_supported": "v0.4.0",
                "max_minor_lag": 99,
                "blocked_versions": [],
                "warning_versions": [],
            }
        ),
    )

    assert any("minimum supported" in failure for failure in result.failures)


def test_blocked_version_fails() -> None:
    result = evaluate_version_freshness(
        "v0.4.6",
        parse_release_policy(
            {
                "latest": "v0.4.6",
                "minimum_supported": "v0.4.0",
                "max_minor_lag": 3,
                "blocked_versions": ["v0.4.6"],
                "warning_versions": [],
            }
        ),
    )

    assert any("blocked" in failure for failure in result.failures)


def test_warning_version_warns_but_passes() -> None:
    result = evaluate_version_freshness(
        "v0.4.6",
        parse_release_policy(
            {
                "latest": "v0.4.6",
                "minimum_supported": "v0.4.0",
                "max_minor_lag": 3,
                "blocked_versions": [],
                "warning_versions": ["v0.4.6"],
            }
        ),
    )

    assert result.failures == ()
    assert result.warnings == ("v0.4.6 is marked as warning-only by Flywheel release policy.",)


def test_dry_run_reports_changes_without_writing(tmp_path: Path) -> None:
    _write(tmp_path / VERSION_FILE, "v0.4.6\n")
    wrapper = tmp_path / ".github/workflows/flywheel-sync.yml"
    _write(wrapper, _wrapper("v0.4.6"))

    result = update_workflow_refs(tmp_path, "v0.4.7", dry_run=True)

    assert result.dry_run is True
    assert result.changed_files == (
        VERSION_FILE,
        Path(".github/workflows/flywheel-sync.yml"),
    )
    assert (tmp_path / VERSION_FILE).read_text(encoding="utf-8") == "v0.4.6\n"
    assert "@v0.4.6" in wrapper.read_text(encoding="utf-8")


def test_update_changes_version_file_and_wrapper_refs(tmp_path: Path) -> None:
    _write(tmp_path / VERSION_FILE, "v0.4.6\n")
    wrapper = tmp_path / ".github/workflows/flywheel-sync.yml"
    _write(wrapper, _wrapper("v0.4.6"))

    result = update_workflow_refs(tmp_path, "v0.4.7")

    assert result.changed_files == (
        VERSION_FILE,
        Path(".github/workflows/flywheel-sync.yml"),
    )
    assert (tmp_path / VERSION_FILE).read_text(encoding="utf-8") == "v0.4.7\n"
    assert "invoice-cloud/Flywheel/.github/workflows/sync.yml@v0.4.7" in wrapper.read_text(
        encoding="utf-8"
    )


def test_update_does_not_touch_unrelated_workflow_files(tmp_path: Path) -> None:
    _write(tmp_path / VERSION_FILE, "v0.4.6\n")
    _write(tmp_path / ".github/workflows/flywheel-sync.yml", _wrapper("v0.4.6"))
    unrelated = tmp_path / ".github/workflows/normal-sync.yml"
    _write(unrelated, _wrapper("v0.4.6"))

    update_workflow_refs(tmp_path, "v0.4.7")

    assert "@v0.4.6" in unrelated.read_text(encoding="utf-8")


def test_check_detects_stale_wrapper_refs(tmp_path: Path) -> None:
    _write(tmp_path / VERSION_FILE, "v0.4.7\n")
    _write(tmp_path / ".github/workflows/flywheel-sync.yml", _wrapper("v0.4.6"))

    result = check_workflow_refs(tmp_path)

    assert [mismatch.ref for mismatch in result.mismatches] == ["v0.4.6"]
    message = format_mismatch(result)
    assert "Flywheel wrapper version mismatch" in message
    assert ".flywheel/version says: v0.4.7" in message
    assert ".github/workflows/flywheel-sync.yml -> v0.4.6" in message


def test_check_fails_when_version_file_is_missing(tmp_path: Path) -> None:
    _write(tmp_path / ".github/workflows/flywheel-sync.yml", _wrapper("v0.4.6"))

    with pytest.raises(FileNotFoundError, match=r"\.flywheel/version"):
        check_workflow_refs(tmp_path)


def test_check_fails_when_wrapper_has_no_upstream_flywheel_ref(tmp_path: Path) -> None:
    _write(tmp_path / VERSION_FILE, "v0.4.6\n")
    _write(tmp_path / ".github/workflows/flywheel-empty.yml", "jobs: {}\n")

    with pytest.raises(ValueError, match="No upstream Flywheel reusable workflow refs"):
        check_workflow_refs(tmp_path)


def test_check_rejects_wrapper_file_outside_repo_root(tmp_path: Path) -> None:
    _write(tmp_path / VERSION_FILE, "v0.4.6\n")
    outside_wrapper = tmp_path.parent / "outside-wrapper.yml"
    _write(outside_wrapper, _wrapper("v0.4.6"))

    with pytest.raises(ValueError, match="Path escapes repository root"):
        check_workflow_refs(tmp_path, wrapper_file=outside_wrapper)


def test_release_policy_file_rejects_path_outside_repo_root(tmp_path: Path) -> None:
    outside_policy = tmp_path.parent / "outside-policy.json"
    _write(outside_policy, _policy())

    with pytest.raises(ValueError, match="Path escapes repository root"):
        load_release_policy_file(outside_policy, repo_root=tmp_path)


def test_update_fails_on_invalid_version_string(tmp_path: Path) -> None:
    _write(tmp_path / ".github/workflows/flywheel-sync.yml", _wrapper("v0.4.6"))

    with pytest.raises(ValueError, match="Invalid Flywheel version ref"):
        update_workflow_refs(tmp_path, "0.4.7")


def test_update_fails_when_wrappers_are_missing_without_override(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError, match="No Flywheel wrapper files"):
        update_workflow_refs(tmp_path, "v0.4.7")


def test_update_allow_missing_writes_only_version_file(tmp_path: Path) -> None:
    result = update_workflow_refs(tmp_path, "v0.4.7", allow_missing=True)

    assert result.changed_files == (VERSION_FILE,)
    assert (tmp_path / VERSION_FILE).read_text(encoding="utf-8") == "v0.4.7\n"


def test_update_replaces_multiple_refs_in_one_wrapper(tmp_path: Path) -> None:
    _write(tmp_path / VERSION_FILE, "v0.4.6\n")
    wrapper = tmp_path / ".github/workflows/flywheel-combined.yml"
    _write(
        wrapper,
        textwrap.dedent(
            """\
            jobs:
              sync:
                uses: invoice-cloud/Flywheel/.github/workflows/sync.yml@v0.4.5
              populate:
                uses: Invoice-Cloud/Flywheel/.github/workflows/populate-story-acus.yml@main
            """
        ),
    )

    update_workflow_refs(tmp_path, "v0.4.7")

    text = wrapper.read_text(encoding="utf-8")
    assert "invoice-cloud/Flywheel/.github/workflows/sync.yml@v0.4.7" in text
    assert "invoice-cloud/Flywheel/.github/workflows/populate-story-acus.yml@v0.4.7" in text
    assert "@v0.4.5" not in text
    assert "@main" not in text


def test_check_cli_prints_clear_failure_output(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _write(tmp_path / VERSION_FILE, "v0.4.7\n")
    _write(tmp_path / ".github/workflows/flywheel-sync.yml", _wrapper("v0.4.6"))
    policy_file = _write_policy(tmp_path, _policy(latest="v0.4.7", minimum_supported="v0.4.7"))

    assert check_main(["--repo-root", str(tmp_path), "--policy-file", str(policy_file)]) == 1

    captured = capsys.readouterr()
    assert "Flywheel wrapper version mismatch" in captured.err
    assert "Run the Flywheel workflow ref updater" in captured.err


def test_check_cli_reports_drift_and_freshness_failures(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    _write(tmp_path / VERSION_FILE, "v0.3.0\n")
    _write(tmp_path / ".github/workflows/flywheel-sync.yml", _wrapper("v0.2.0"))
    policy_file = _write_policy(
        tmp_path,
        _policy(latest="v0.7.0", minimum_supported="v0.3.0", max_minor_lag=3),
    )

    assert check_main(["--repo-root", str(tmp_path), "--policy-file", str(policy_file)]) == 1

    captured = capsys.readouterr()
    assert "Flywheel wrapper version mismatch" in captured.err
    assert "Flywheel version too old" in captured.err
    assert "This repo is 4 minor versions behind." in captured.err


def test_check_cli_policy_file_passes_and_warning_prints(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    _write(tmp_path / VERSION_FILE, "v0.4.6\n")
    _write(
        tmp_path / ".github/workflows/flywheel-sync.yml",
        _wrapper("v0.4.6", flywheel_version="0.4.6"),
    )
    policy_file = _write_policy(
        tmp_path,
        _policy(warning_versions=["v0.4.6"]),
    )

    assert check_main(["--repo-root", str(tmp_path), "--policy-file", str(policy_file)]) == 0

    captured = capsys.readouterr()
    assert "Flywheel wrapper refs aligned" in captured.out
    assert "Flywheel version freshness passed" in captured.out
    assert "WARNING:" in captured.err


def test_fetch_latest_published_release_policy_reads_policy_from_latest_wheel(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    wheel_url = "https://files.invalid/FlywheelIC-0.11.0-py3-none-any.whl"
    metadata = _pypi_metadata("0.11.0", wheel_url)
    policy_json = _policy(
        latest="v0.11.0",
        minimum_supported="v0.11.0",
        max_minor_lag=2,
        blocked_versions=["v0.9.1"],
        warning_versions=["v0.10.0"],
    )
    calls: list[str] = []
    monkeypatch.setattr(
        "methodology_framework.flywheel_workflow_refs.urllib.request.urlopen",
        _fake_urlopen(
            {
                "https://pypi.org/pypi/FlywheelIC/json": json.dumps(metadata).encode("utf-8"),
                wheel_url: _wheel_bytes(policy_json),
            },
            calls,
        ),
    )

    resolution = fetch_latest_published_release_policy()

    assert resolution.package_version == "0.11.0"
    assert resolution.policy.minimum_supported == "v0.11.0"
    assert resolution.policy.max_minor_lag == 2
    assert resolution.policy.blocked_versions == ("v0.9.1",)
    assert resolution.policy.warning_versions == ("v0.10.0",)
    assert calls == ["https://pypi.org/pypi/FlywheelIC/json", wheel_url]


def test_fetch_latest_published_release_policy_rejects_wheel_without_policy(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    wheel_url = "https://files.invalid/FlywheelIC-0.11.0-py3-none-any.whl"
    monkeypatch.setattr(
        "methodology_framework.flywheel_workflow_refs.urllib.request.urlopen",
        _fake_urlopen(
            {
                "https://pypi.org/pypi/FlywheelIC/json": json.dumps(
                    _pypi_metadata("0.11.0", wheel_url)
                ).encode("utf-8"),
                wheel_url: _wheel_bytes(""),
            },
            [],
        ),
    )

    with pytest.raises(ValueError, match="does not contain"):
        fetch_latest_published_release_policy()


def test_check_cli_resolves_live_policy_from_pypi_by_default(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _aligned_repo(tmp_path, "v0.11.0")
    calls: list[object] = []

    def fake_live(**kwargs: object) -> LiveReleasePolicy:
        calls.append(kwargs)
        return _live_policy()

    monkeypatch.setattr(
        "methodology_framework.check_flywheel_workflow_refs.fetch_latest_published_release_policy",
        fake_live,
    )

    assert check_main(["--repo-root", str(tmp_path)]) == 0

    captured = capsys.readouterr()
    assert len(calls) == 1
    assert "Flywheel release policy resolved live from PyPI: FlywheelIC 0.11.0" in captured.out
    assert "Flywheel version freshness passed" in captured.out
    assert "::warning::" not in captured.err


def test_check_cli_live_policy_fails_pin_below_floor(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _aligned_repo(tmp_path, "v0.10.0")
    monkeypatch.setattr(
        "methodology_framework.check_flywheel_workflow_refs.fetch_latest_published_release_policy",
        lambda **_kwargs: _live_policy(),
    )

    assert check_main(["--repo-root", str(tmp_path)]) == 1

    captured = capsys.readouterr()
    assert "Flywheel version too old" in captured.err
    assert "v0.10.0 is below the minimum supported Flywheel version v0.11.0" in captured.err


def test_check_cli_live_policy_fails_blocked_version(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _aligned_repo(tmp_path, "v0.11.0")
    monkeypatch.setattr(
        "methodology_framework.check_flywheel_workflow_refs.fetch_latest_published_release_policy",
        lambda **_kwargs: _live_policy(blocked_versions=["v0.11.0"]),
    )

    assert check_main(["--repo-root", str(tmp_path)]) == 1

    captured = capsys.readouterr()
    assert "v0.11.0 is blocked by Flywheel release policy" in captured.err


def test_check_cli_falls_back_to_packaged_policy_with_loud_warning(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _aligned_repo(tmp_path, load_packaged_release_policy().latest)

    def unavailable(**_kwargs: object) -> NoReturn:
        raise OSError("pypi.org unreachable")

    monkeypatch.setattr(
        "methodology_framework.check_flywheel_workflow_refs.fetch_latest_published_release_policy",
        unavailable,
    )

    assert check_main(["--repo-root", str(tmp_path)]) == 0

    captured = capsys.readouterr()
    assert "::warning::Flywheel release policy FELL BACK to the packaged copy" in captured.err
    assert "pypi.org unreachable" in captured.err
    assert "green against stale policy" in captured.err
    assert "Flywheel version freshness passed" in captured.out


def test_check_cli_packaged_only_pins_resolution_to_packaged_policy(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _aligned_repo(tmp_path, load_packaged_release_policy().latest)

    def fail_live(**_kwargs: object) -> NoReturn:
        raise AssertionError("--packaged-only must not resolve policy from PyPI")

    monkeypatch.setattr(
        "methodology_framework.check_flywheel_workflow_refs.fetch_latest_published_release_policy",
        fail_live,
    )

    assert check_main(["--repo-root", str(tmp_path), "--packaged-only"]) == 0

    captured = capsys.readouterr()
    assert "Flywheel version freshness passed" in captured.out
    assert "resolved live from PyPI" not in captured.out
    assert "::warning::" not in captured.err


def test_check_cli_packaged_only_help_names_blind_spot() -> None:
    help_text = " ".join(check_parser().format_help().split())
    assert "--packaged-only" in help_text
    assert "invisible" in help_text
    assert "stale pin can pass green" in help_text


def test_check_cli_skip_policy_fetch_skips_the_freshness_check(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _aligned_repo(tmp_path, "v0.1.0")

    def fail_live(**_kwargs: object) -> NoReturn:
        raise AssertionError("--skip-policy-fetch must not resolve policy at all")

    monkeypatch.setattr(
        "methodology_framework.check_flywheel_workflow_refs.fetch_latest_published_release_policy",
        fail_live,
    )

    assert check_main(["--repo-root", str(tmp_path), "--skip-policy-fetch"]) == 0

    captured = capsys.readouterr()
    assert "Flywheel version freshness check skipped." in captured.out


def test_version_guard_wrapper_argv_resolves_policy_live(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The materialized wrapper's own argv must take the live path, not the packaged one."""
    wrapper_file = _aligned_repo(tmp_path, "v0.11.0")
    calls: list[object] = []

    def fake_live(**kwargs: object) -> LiveReleasePolicy:
        calls.append(kwargs)
        return _live_policy()

    monkeypatch.setattr(
        "methodology_framework.check_flywheel_workflow_refs.fetch_latest_published_release_policy",
        fake_live,
    )

    argv = _version_guard_checker_argv(tmp_path, wrapper_file)
    assert "--policy-file" not in argv
    assert "--policy-url" not in argv
    assert "--packaged-only" not in argv
    assert "--skip-policy-fetch" not in argv

    assert check_main(argv) == 0
    assert len(calls) == 1


def test_check_cli_policy_url_is_explicit_override(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    current_version = load_packaged_release_policy().latest
    pkg_version = current_version.removeprefix("v")
    _write(tmp_path / VERSION_FILE, f"{current_version}\n")
    _write(
        tmp_path / ".github/workflows/flywheel-sync.yml",
        _wrapper(current_version, flywheel_version=pkg_version),
    )
    calls: list[str] = []

    def fake_fetch(policy_url: str) -> ReleasePolicy:
        calls.append(policy_url)
        return parse_release_policy(
            {
                "latest": "v0.4.6",
                "minimum_supported": "v0.4.6",
                "max_minor_lag": 3,
                "blocked_versions": [],
                "warning_versions": [],
            }
        )

    monkeypatch.setattr(
        "methodology_framework.check_flywheel_workflow_refs.fetch_release_policy", fake_fetch
    )

    assert (
        check_main(
            [
                "--repo-root",
                str(tmp_path),
                "--policy-url",
                "https://example.invalid/release-policy.json",
            ]
        )
        == 0
    )
    assert calls == ["https://example.invalid/release-policy.json"]


def test_update_cli_dry_run_prints_changed_files(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    _write(tmp_path / VERSION_FILE, "v0.4.6\n")
    _write(tmp_path / ".github/workflows/flywheel-sync.yml", _wrapper("v0.4.6"))
    policy_file = _write_policy(tmp_path, _policy(latest="v0.4.7", minimum_supported="v0.4.0"))

    assert (
        update_main(
            [
                "--repo-root",
                str(tmp_path),
                "--version",
                "v0.4.7",
                "--policy-file",
                str(policy_file),
                "--dry-run",
            ]
        )
        == 0
    )

    captured = capsys.readouterr()
    assert "Would update Flywheel wrapper refs to v0.4.7" in captured.out
    assert ".github/workflows/flywheel-sync.yml" in captured.out
    assert (tmp_path / VERSION_FILE).read_text(encoding="utf-8") == "v0.4.6\n"


def test_update_cli_refuses_blocked_version(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _write(tmp_path / VERSION_FILE, "v0.4.6\n")
    _write(tmp_path / ".github/workflows/flywheel-sync.yml", _wrapper("v0.4.6"))
    policy_file = _write_policy(
        tmp_path,
        _policy(blocked_versions=["v0.4.7"], latest="v0.4.7", minimum_supported="v0.4.0"),
    )

    assert (
        update_main(
            [
                "--repo-root",
                str(tmp_path),
                "--version",
                "v0.4.7",
                "--policy-file",
                str(policy_file),
            ]
        )
        == 1
    )

    captured = capsys.readouterr()
    assert "blocked by Flywheel release policy" in captured.err
    assert (tmp_path / VERSION_FILE).read_text(encoding="utf-8") == "v0.4.6\n"


def test_update_cli_can_skip_policy_check_for_operators(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    _write(tmp_path / VERSION_FILE, "v0.4.6\n")
    _write(tmp_path / ".github/workflows/flywheel-sync.yml", _wrapper("v0.4.6"))

    assert (
        update_main(
            [
                "--repo-root",
                str(tmp_path),
                "--version",
                "v0.4.7",
                "--skip-policy-check",
            ]
        )
        == 0
    )

    captured = capsys.readouterr()
    assert "Updated Flywheel wrapper refs to v0.4.7" in captured.out


def test_update_cli_uses_packaged_policy_by_default_without_fetch(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    current_version = load_packaged_release_policy().latest
    _write(tmp_path / VERSION_FILE, f"{current_version}\n")
    _write(tmp_path / ".github/workflows/flywheel-sync.yml", _wrapper(current_version))

    def fail_fetch(*_args: object, **_kwargs: object) -> NoReturn:
        raise AssertionError("default updater should not fetch release policy")

    monkeypatch.setattr(
        "methodology_framework.update_flywheel_workflow_refs.fetch_release_policy", fail_fetch
    )

    assert update_main(["--repo-root", str(tmp_path), "--version", current_version]) == 0


# --- flywheel_version tests ---


def test_update_writes_flywheel_version_to_wrapper(tmp_path: Path) -> None:
    _write(tmp_path / VERSION_FILE, "v0.4.6\n")
    wrapper = tmp_path / ".github/workflows/flywheel-sync.yml"
    _write(wrapper, _wrapper("v0.4.6", flywheel_version="0.4.6"))

    result = update_workflow_refs(tmp_path, "v0.4.7")

    text = wrapper.read_text(encoding="utf-8")
    assert 'flywheel_version: "0.4.7"' in text
    assert "@v0.4.7" in text
    assert result.changed_files == (
        VERSION_FILE,
        Path(".github/workflows/flywheel-sync.yml"),
    )


def test_update_dry_run_does_not_write_flywheel_version(tmp_path: Path) -> None:
    _write(tmp_path / VERSION_FILE, "v0.4.6\n")
    wrapper = tmp_path / ".github/workflows/flywheel-sync.yml"
    _write(wrapper, _wrapper("v0.4.6", flywheel_version="0.4.6"))

    update_workflow_refs(tmp_path, "v0.4.7", dry_run=True)

    text = wrapper.read_text(encoding="utf-8")
    assert 'flywheel_version: "0.4.6"' in text
    assert "@v0.4.6" in text


def test_check_detects_flywheel_version_mismatch(tmp_path: Path) -> None:
    _write(tmp_path / VERSION_FILE, "v0.4.7\n")
    _write(
        tmp_path / ".github/workflows/flywheel-sync.yml",
        _wrapper("v0.4.7", flywheel_version="0.4.6"),
    )

    result = check_workflow_refs(tmp_path)

    assert result.mismatches == ()
    assert len(result.version_input_mismatches) == 1
    assert result.version_input_mismatches[0].version == "0.4.6"


def test_check_passes_when_flywheel_version_aligned(tmp_path: Path) -> None:
    _write(tmp_path / VERSION_FILE, "v0.4.7\n")
    _write(
        tmp_path / ".github/workflows/flywheel-sync.yml",
        _wrapper("v0.4.7", flywheel_version="0.4.7"),
    )

    result = check_workflow_refs(tmp_path)

    assert result.mismatches == ()
    assert result.version_input_mismatches == ()


def test_check_flags_missing_flywheel_version_when_refs_present(tmp_path: Path) -> None:
    _write(tmp_path / VERSION_FILE, "v0.4.7\n")
    _write(
        tmp_path / ".github/workflows/flywheel-sync.yml",
        _wrapper("v0.4.7"),
    )

    result = check_workflow_refs(tmp_path)

    assert result.mismatches == ()
    assert result.version_input_mismatches == ()
    assert result.version_inputs == ()
    assert len(result.missing_version_inputs) == 1


def test_check_cli_reports_flywheel_version_mismatch(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _write(tmp_path / VERSION_FILE, "v0.4.7\n")
    _write(
        tmp_path / ".github/workflows/flywheel-sync.yml",
        _wrapper("v0.4.7", flywheel_version="0.4.6"),
    )
    policy_file = _write_policy(tmp_path, _policy(latest="v0.4.7", minimum_supported="v0.4.7"))

    assert check_main(["--repo-root", str(tmp_path), "--policy-file", str(policy_file)]) == 1

    captured = capsys.readouterr()
    assert "Flywheel wrapper version mismatch" in captured.err
    assert 'flywheel_version: "0.4.6"' in captured.err


def test_format_mismatch_includes_flywheel_version_details(tmp_path: Path) -> None:
    _write(tmp_path / VERSION_FILE, "v0.4.7\n")
    _write(
        tmp_path / ".github/workflows/flywheel-sync.yml",
        _wrapper("v0.4.7", flywheel_version="0.4.6"),
    )

    result = check_workflow_refs(tmp_path)
    message = format_mismatch(result)

    assert 'flywheel_version inputs should be "0.4.7"' in message
    assert 'flywheel_version: "0.4.6"' in message


def test_find_flywheel_version_inputs_extracts_values() -> None:
    text = textwrap.dedent("""\
        jobs:
          sync:
            uses: invoice-cloud/Flywheel/.github/workflows/sync.yml@v0.4.6
            with:
              install_from_local: false
              flywheel_version: "0.4.6"
    """)
    inputs = find_flywheel_version_inputs(text, Path("test.yml"))
    assert len(inputs) == 1
    assert inputs[0].version == "0.4.6"


def test_update_replaces_flywheel_version_in_multi_ref_wrapper(tmp_path: Path) -> None:
    _write(tmp_path / VERSION_FILE, "v0.4.6\n")
    wrapper = tmp_path / ".github/workflows/flywheel-combined.yml"
    _write(
        wrapper,
        textwrap.dedent(
            """\
            jobs:
              sync:
                uses: invoice-cloud/Flywheel/.github/workflows/sync.yml@v0.4.5
                with:
                  flywheel_version: "0.4.5"
              populate:
                uses: Invoice-Cloud/Flywheel/.github/workflows/populate-story-acus.yml@main
                with:
                  flywheel_version: "0.4.5"
            """
        ),
    )

    update_workflow_refs(tmp_path, "v0.4.7")

    text = wrapper.read_text(encoding="utf-8")
    assert 'flywheel_version: "0.4.7"' in text
    assert '"0.4.5"' not in text
    assert "@v0.4.7" in text


def test_update_build_register_wrapper_to_requested_version(tmp_path: Path) -> None:
    _write(tmp_path / VERSION_FILE, "v0.4.6\n")
    wrapper = tmp_path / ".github/workflows/flywheel-build-and-register.yml"
    _write(wrapper, _build_register_wrapper("v0.4.6", flywheel_version="0.4.6"))

    update_workflow_refs(tmp_path, "v0.4.13")

    text = wrapper.read_text(encoding="utf-8")
    assert "invoice-cloud/Flywheel/.github/workflows/build-and-register.yml@v0.4.13" in text
    assert 'flywheel_version: "0.4.13"' in text
    assert "install_from_local: false" in text
    assert "workflow_dispatch:" in text
    assert 'default: ".flywheel/playbook-bindings.yml"' in text
    assert 'flywheel_version: "0.4.6"' not in text


def test_update_regenerates_old_build_register_wrapper_from_template(tmp_path: Path) -> None:
    _write(tmp_path / VERSION_FILE, "v0.4.6\n")
    wrapper = tmp_path / ".github/workflows/flywheel-build-and-register.yml"
    _write(wrapper, _old_build_register_wrapper())

    update_workflow_refs(tmp_path, "v0.4.13")

    text = wrapper.read_text(encoding="utf-8")
    assert "workflow_call:" in text
    assert "workflow_dispatch:" in text
    assert 'default: "methodology/playbooks/router-base.body.md"' in text
    assert 'default: ".flywheel/playbook-bindings.yml"' in text
    assert "invoice-cloud/Flywheel/.github/workflows/build-and-register.yml@v0.4.13" in text
    assert 'flywheel_version: "0.4.13"' in text
    assert "install_from_local: false" in text
    assert 'flywheel_version: "0.4.6"' not in text

    result = check_workflow_refs(tmp_path)
    assert result.mismatches == ()
    assert result.version_input_mismatches == ()
    assert result.missing_version_inputs == ()


def test_update_regenerates_stale_build_register_wrapper_when_ref_already_aligned(
    tmp_path: Path,
) -> None:
    _write(tmp_path / VERSION_FILE, "v0.4.13\n")
    wrapper = tmp_path / ".github/workflows/flywheel-build-and-register.yml"
    _write(wrapper, _old_build_register_wrapper("v0.4.13"))

    result = update_workflow_refs(tmp_path, "v0.4.13")

    assert result.changed_files == (Path(".github/workflows/flywheel-build-and-register.yml"),)
    text = wrapper.read_text(encoding="utf-8")
    assert "workflow_call:" in text
    assert "workflow_dispatch:" in text
    assert 'default: "methodology/playbooks/router-base.body.md"' in text
    assert 'default: ".flywheel/playbook-bindings.yml"' in text
    assert "invoice-cloud/Flywheel/.github/workflows/build-and-register.yml@v0.4.13" in text
    assert 'flywheel_version: "0.4.13"' in text
    assert "install_from_local: false" in text

    check_result = check_workflow_refs(tmp_path)
    assert check_result.mismatches == ()
    assert check_result.version_input_mismatches == ()
    assert check_result.missing_version_inputs == ()


# --- missing flywheel_version enforcement tests ---


def test_check_detects_missing_flywheel_version_input(tmp_path: Path) -> None:
    _write(tmp_path / VERSION_FILE, "v0.4.7\n")
    _write(
        tmp_path / ".github/workflows/flywheel-sync.yml",
        _wrapper("v0.4.7"),
    )

    result = check_workflow_refs(tmp_path)

    assert result.mismatches == ()
    assert result.version_input_mismatches == ()
    assert len(result.missing_version_inputs) == 1
    assert result.missing_version_inputs[0] == Path(".github/workflows/flywheel-sync.yml")


CONSUMER_MATERIALIZE_FILE = Path(".github/workflows/flywheel-materialize.yml")
MATERIALIZE_ACTION_PATH = ".github/actions/materialize-flywheel-skeleton"


def _consumer_materialize(ref: str) -> str:
    return textwrap.dedent(
        f"""\
        name: Flywheel materialize skeleton
        on:
          workflow_dispatch:
            inputs:
              flywheel_version:
                description: "Flywheel release ref to materialize (e.g. v0.9.0)"
                required: true
                type: string
        jobs:
          materialize:
            runs-on: ubuntu-latest
            steps:
              - name: Materialize Flywheel skeleton
                uses: invoice-cloud/Flywheel/{MATERIALIZE_ACTION_PATH}@{ref}
                with:
                  flywheel-version: ${{{{ inputs.flywheel_version }}}}
        """
    )


def test_find_flywheel_refs_reads_action_refs() -> None:
    refs = find_flywheel_refs(_consumer_materialize("v0.21.0"), CONSUMER_MATERIALIZE_FILE)

    assert len(refs) == 1
    assert refs[0].wrapper_file == CONSUMER_MATERIALIZE_FILE
    assert refs[0].workflow_path == MATERIALIZE_ACTION_PATH
    assert refs[0].ref == "v0.21.0"
    assert refs[0].raw == f"invoice-cloud/Flywheel/{MATERIALIZE_ACTION_PATH}@v0.21.0"


def test_check_detects_stale_action_pin_in_consumer_materialize(tmp_path: Path) -> None:
    stale_ref = "v0.21.0"
    _aligned_repo(tmp_path, "v0.22.0")
    _write(tmp_path / CONSUMER_MATERIALIZE_FILE, _consumer_materialize(stale_ref))

    result = check_workflow_refs(tmp_path, wrapper_file=CONSUMER_MATERIALIZE_FILE)

    assert [ref.ref for ref in result.mismatches] == [stale_ref]
    assert result.mismatches[0].workflow_path == MATERIALIZE_ACTION_PATH
    assert result.missing_version_inputs == ()
    message = format_mismatch(result)
    assert f"{CONSUMER_MATERIALIZE_FILE.as_posix()} -> {stale_ref}" in message


def test_check_without_wrapper_file_tolerates_the_consumer_materialize_caller(
    tmp_path: Path,
) -> None:
    _aligned_repo(tmp_path, "v0.4.7")
    _write(tmp_path / CONSUMER_MATERIALIZE_FILE, _consumer_materialize("v0.4.7"))

    result = check_workflow_refs(tmp_path)

    assert CONSUMER_MATERIALIZE_FILE in {ref.wrapper_file for ref in result.refs}
    assert result.mismatches == ()
    assert result.version_input_mismatches == ()
    assert result.missing_version_inputs == ()


def test_check_no_missing_flywheel_version_when_present(tmp_path: Path) -> None:
    _write(tmp_path / VERSION_FILE, "v0.4.7\n")
    _write(
        tmp_path / ".github/workflows/flywheel-sync.yml",
        _wrapper("v0.4.7", flywheel_version="0.4.7"),
    )

    result = check_workflow_refs(tmp_path)

    assert result.mismatches == ()
    assert result.version_input_mismatches == ()
    assert result.missing_version_inputs == ()


def test_check_build_register_wrapper_with_call_and_dispatch_passes(tmp_path: Path) -> None:
    _write(tmp_path / VERSION_FILE, "v0.4.13\n")
    _write(
        tmp_path / ".github/workflows/flywheel-build-and-register.yml",
        _build_register_wrapper("v0.4.13", flywheel_version="0.4.13"),
    )

    result = check_workflow_refs(tmp_path)

    assert result.mismatches == ()
    assert result.version_input_mismatches == ()
    assert result.missing_version_inputs == ()
    assert [ref.workflow_path for ref in result.refs] == [
        ".github/workflows/build-and-register.yml"
    ]
    assert [version_input.version for version_input in result.version_inputs] == ["0.4.13"]


def test_format_mismatch_includes_missing_flywheel_version(tmp_path: Path) -> None:
    _write(tmp_path / VERSION_FILE, "v0.4.7\n")
    _write(
        tmp_path / ".github/workflows/flywheel-sync.yml",
        _wrapper("v0.4.7"),
    )

    result = check_workflow_refs(tmp_path)
    message = format_mismatch(result)

    assert "missing required flywheel_version input" in message.lower()
    assert ".github/workflows/flywheel-sync.yml" in message


# --- lockstep sync/ACU version drift tests ---


def _acu_wrapper(ref: str = "v0.4.6", *, flywheel_version: str | None = None) -> str:
    fv_line = ""
    if flywheel_version is not None:
        fv_line = f'\n      flywheel_version: "{flywheel_version}"'
    return textwrap.dedent(
        f"""\
        jobs:
          populate:
            uses: invoice-cloud/Flywheel/.github/workflows/populate-story-acus.yml@{ref}
            with:
              install_from_local: false{fv_line}
        """
    )


def test_check_detects_sync_acu_version_drift(tmp_path: Path) -> None:
    _write(tmp_path / VERSION_FILE, "v0.4.7\n")
    _write(
        tmp_path / ".github/workflows/flywheel-sync.yml",
        _wrapper("v0.4.7", flywheel_version="0.4.7"),
    )
    _write(
        tmp_path / ".github/workflows/flywheel-populate-story-acus.yml",
        _acu_wrapper("v0.4.6", flywheel_version="0.4.6"),
    )

    result = check_workflow_refs(tmp_path)

    assert len(result.mismatches) == 1
    assert result.mismatches[0].ref == "v0.4.6"
    assert len(result.version_input_mismatches) == 1
    assert result.version_input_mismatches[0].version == "0.4.6"


def test_check_passes_lockstep_sync_and_acu(tmp_path: Path) -> None:
    _write(tmp_path / VERSION_FILE, "v0.4.7\n")
    _write(
        tmp_path / ".github/workflows/flywheel-sync.yml",
        _wrapper("v0.4.7", flywheel_version="0.4.7"),
    )
    _write(
        tmp_path / ".github/workflows/flywheel-populate-story-acus.yml",
        _acu_wrapper("v0.4.7", flywheel_version="0.4.7"),
    )

    result = check_workflow_refs(tmp_path)

    assert result.mismatches == ()
    assert result.version_input_mismatches == ()
    assert result.missing_version_inputs == ()


def test_check_cli_reports_missing_flywheel_version(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _write(tmp_path / VERSION_FILE, "v0.4.7\n")
    _write(
        tmp_path / ".github/workflows/flywheel-sync.yml",
        _wrapper("v0.4.7"),
    )
    policy_file = _write_policy(tmp_path, _policy(latest="v0.4.7", minimum_supported="v0.4.7"))

    assert check_main(["--repo-root", str(tmp_path), "--policy-file", str(policy_file)]) == 1

    captured = capsys.readouterr()
    assert "missing required flywheel_version input" in captured.err.lower()


def test_update_then_check_roundtrip_lockstep(tmp_path: Path) -> None:
    """Updater + checker roundtrip: update sync and ACU wrappers, then check passes."""
    _write(tmp_path / VERSION_FILE, "v0.4.6\n")
    _write(
        tmp_path / ".github/workflows/flywheel-sync.yml",
        _wrapper("v0.4.6", flywheel_version="0.4.6"),
    )
    _write(
        tmp_path / ".github/workflows/flywheel-populate-story-acus.yml",
        _acu_wrapper("v0.4.6", flywheel_version="0.4.6"),
    )

    update_workflow_refs(tmp_path, "v0.4.7")

    result = check_workflow_refs(tmp_path)
    assert result.mismatches == ()
    assert result.version_input_mismatches == ()
    assert result.missing_version_inputs == ()
