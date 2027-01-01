"""The release and CI workflows use pinned actions and hash-locked build tools."""

import re
import tomllib
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).parents[1]
WORKFLOWS = sorted((ROOT / ".github" / "workflows").glob("*.yml"))
LOCK = ROOT / ".github" / "build-requirements.txt"


def test_every_action_is_pinned_to_a_commit() -> None:
    """Third-party actions by full commit with the version beside it; a workflow in
    this repo by path, which always runs from the caller's own commit."""
    assert WORKFLOWS
    for workflow in WORKFLOWS:
        for line in workflow.read_text(encoding="utf-8").splitlines():
            found = re.search(r"uses:\s*(\S+)(.*)", line)
            if found:
                ref, rest = found.groups()
                third_party = bool(
                    re.fullmatch(r"[\w.-]+/[\w.-]+@[0-9a-f]{40}", ref)
                    and re.fullmatch(r"\s+# v\d+\.\d+\.\d+", rest)
                )
                local = bool(re.fullmatch(r"\./\.github/workflows/[\w-]+\.yml", ref) and not rest)
                assert third_party or local, f"{workflow.name}: {line.strip()}"


def load(name: str) -> dict[Any, Any]:
    data = yaml.safe_load((ROOT / ".github" / "workflows" / name).read_text(encoding="utf-8"))
    assert isinstance(data, dict)
    return data


def steps(job: dict[str, Any]) -> list[dict[str, Any]]:
    return list(job.get("steps", []))


def test_ci_jobs_cannot_publish_and_check_out_without_credentials() -> None:
    ci = load("ci.yml")
    assert ci["permissions"] == {"contents": "read"}
    for name, job in ci["jobs"].items():
        assert set(job.get("permissions", {}).values()) <= {"read"}, name
        for step in steps(job):
            if str(step.get("uses", "")).startswith("actions/checkout@"):
                assert step["with"]["persist-credentials"] is False, name
                assert step["with"]["ref"] == "${{ inputs.ref }}", name
            assert "cache" not in step.get("with", {}), name  # no cache, see ci.yml


def test_ci_result_covers_every_job_and_runs_whatever_happened() -> None:
    jobs = load("ci.yml")["jobs"]
    result = jobs["result"]
    assert result["if"] == "always()"
    assert set(result["needs"]) == set(jobs) - {"result"}
    gated = set(jobs) - {"changes", "result", "dist"}
    for name in gated:
        assert jobs[name]["if"] == "needs.changes.outputs.code == 'true'", name
    assert jobs["dist"]["needs"] == "build"


def test_ci_can_be_called_on_one_commit() -> None:
    triggers = load("ci.yml")[True]  # YAML reads the key `on` as true
    assert triggers["workflow_call"]["inputs"]["ref"]["required"] is True
    assert triggers["push"] == {"branches": ["main"]}
    assert "pull_request" in triggers


def test_the_release_tests_the_commit_it_tags_before_anything_is_published() -> None:
    release = load("release.yml")
    jobs = release["jobs"]
    assert release["concurrency"] == {
        "group": "${{ github.event.pull_request.merged && 'release' || format('closed-{0}', github.run_id) }}",
        "cancel-in-progress": False,
    }
    assert jobs["ci"]["uses"] == "./.github/workflows/ci.yml"
    assert jobs["ci"]["with"]["ref"] == "${{ needs.plan.outputs.sha }}"
    assert jobs["ci"]["if"] == "needs.plan.outputs.release == 'true'"
    assert jobs["tag"]["needs"] == ["plan", "ci"]
    assert "if" not in jobs["tag"]  # any failed, skipped or cancelled CI job stops it
    tag_checkout = steps(jobs["tag"])[0]
    assert tag_checkout["with"]["ref"] == "${{ needs.plan.outputs.sha }}"
    chain = {
        "image": "tag",
        "build": ["plan", "tag", "image"],
        "pypi": ["tag", "build"],
        "github-release": ["tag", "pypi"],
    }
    for name, needs in chain.items():
        assert jobs[name]["needs"] == needs, name
    assert jobs["image"]["if"] == "needs.tag.outputs.version != ''"


def test_only_the_publishing_jobs_can_write() -> None:
    jobs = load("release.yml")["jobs"]
    writers = {
        name: {k for k, v in job.get("permissions", {}).items() if v == "write"}
        for name, job in jobs.items()
    }
    assert {name: w for name, w in writers.items() if w} == {
        "tag": {"contents"},
        "image": {"packages", "id-token"},
        "pypi": {"id-token"},
        "github-release": {"contents"},
    }
    assert jobs["pypi"]["environment"]["name"] == "pypi"
    publish = steps(jobs["pypi"])[-1]
    assert publish["uses"].startswith("pypa/gh-action-pypi-publish@")
    assert publish["with"] == {"attestations": True}


def test_the_build_lock_has_hashes_and_covers_the_dependencies() -> None:
    text = LOCK.read_text(encoding="utf-8")
    pinned = {
        m.group(1).lower().replace("_", "-") for m in re.finditer(r"^([\w.-]+)==", text, re.M)
    }
    assert text.count("--hash=sha256:") >= len(pinned)
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    needed = [
        re.split(r"[<>=!~\[ ;]", req, maxsplit=1)[0].lower().replace("_", "-")
        for req in [*project["project"]["dependencies"], *project["build-system"]["requires"]]
    ]
    assert {"build", "twine", *needed} <= pinned


def test_the_builds_install_only_from_the_lock() -> None:
    for workflow in WORKFLOWS:
        text = workflow.read_text(encoding="utf-8")
        for line in text.splitlines():
            if "pip install" in line and "tox" not in line:
                assert "--require-hashes -r .github/build-requirements.txt" in line or (
                    "--no-build-isolation --no-deps ." in line
                ), f"{workflow.name}: {line.strip()}"
        assert "python -m build\n" not in text
