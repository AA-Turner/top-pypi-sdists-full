"""The scripts the CI and release workflows run (scripts/ci_changes.py,
scripts/release_plan.py, scripts/push_image.py), with git, the GitHub API and Docker
faked or, for git, a throwaway repository."""

import importlib.util
import json
import os
import subprocess
import sys
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest
import yaml

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"


def load(name: str) -> ModuleType:
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / f"{name}.py")
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module  # dataclasses look their module up here
    spec.loader.exec_module(module)
    return module


changes = load("ci_changes")
release_plan = load("release_plan")
push_image = load("push_image")


# A throwaway git repository.


def git(root: Path, *args: str) -> str:
    command = ["git", "-C", str(root), *args]
    return subprocess.run(command, check=True, capture_output=True, text=True).stdout  # noqa: S603


def commit(root: Path, message: str, files: dict[str, str | None]) -> str:
    for name, text in files.items():
        path = root / name
        if text is None:
            git(root, "rm", "-q", name)
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        git(root, "add", name)
    git(root, "commit", "-q", "--allow-empty", "-m", message)
    return git(root, "rev-parse", "HEAD").strip()


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    root = tmp_path / "repo"
    root.mkdir()
    git(root, "init", "-q", "-b", "main")
    git(root, "config", "user.name", "t")
    git(root, "config", "user.email", "t@example.com")
    git(root, "config", "commit.gpgsign", "false")
    git(root, "config", "tag.gpgsign", "false")
    commit(
        root,
        "start",
        {
            "README.md": "x",
            "docs/evaluation.md": "x",
            "docs/results/clean.json": "{}",
            "src/a.py": "x",
            "SECURITY.md": "x",
        },
    )
    return root


# 1. What CI runs.


@pytest.mark.parametrize(
    ("files", "run"),
    [
        ({"docs/evaluation.md": "y"}, False),
        ({"docs/new-guide.md": "y", "SECURITY.md": "y", "CONTRIBUTING.md": "y"}, False),
        ({"docs/evaluation.md": "y", "src/a.py": "y"}, True),  # mixed
        ({"README.md": "y"}, True),  # packaged
        ({"docs/results/clean.json": "[]"}, True),  # read by the tests
        ({"docs/sub/page.md": "y"}, True),  # only docs/*.md itself
        ({"docs/evaluation.md": None}, True),  # a deletion
        ({".github/workflows/ci.yml": "y"}, True),
    ],
    ids=[
        "docs",
        "docs-several",
        "mixed",
        "readme",
        "results",
        "nested",
        "deletion",
        "workflow",
    ],
)
def test_a_pull_request_skips_code_jobs_only_for_plain_docs_changes(
    repo: Path, files: dict[str, str | None], run: bool
) -> None:
    base = git(repo, "rev-parse", "HEAD").strip()
    head = commit(repo, "change", files)
    decided, why = changes.decide(["pull_request", base, head], git=lambda *a: git(repo, *a))
    assert decided is run, why


def test_a_renamed_docs_file_runs_everything(repo: Path) -> None:
    base = git(repo, "rev-parse", "HEAD").strip()
    git(repo, "mv", "docs/evaluation.md", "docs/evaluation-old.md")
    head = commit(repo, "rename", {})
    decided, why = changes.decide(["pull_request", base, head], git=lambda *a: git(repo, *a))
    assert decided and "R100" in why


def test_an_unknown_base_or_an_empty_diff_runs_everything(repo: Path) -> None:
    head = git(repo, "rev-parse", "HEAD").strip()
    assert changes.decide(["pull_request", "0" * 40, head], git=lambda *a: git(repo, *a))[0]
    assert changes.decide(["pull_request", head, head], git=lambda *a: git(repo, *a))[0]


MERGED = {
    "number": 7,
    "merged_at": "2026-12-15",
    "merge_commit_sha": "abc",
    "base": {"ref": "main"},
}


@pytest.mark.parametrize(
    ("pulls", "run"),
    [
        ([MERGED], False),
        ([{**MERGED, "merge_commit_sha": "other"}], True),  # the PR's commit, not its merge
        ([{**MERGED, "merged_at": None}], True),
        ([{**MERGED, "base": {"ref": "dev"}}], True),
        ([], True),  # a direct push
    ],
    ids=["merge", "not-the-merge", "unmerged", "other-base", "direct"],
)
def test_a_push_skips_code_jobs_only_for_a_merged_pull_request(
    pulls: list[dict[str, Any]], run: bool
) -> None:
    waits: list[float] = []
    decided, _ = changes.decide(
        ["push", "abc", "o/r"], pulls=lambda repo, sha: pulls, sleep=waits.append
    )
    assert decided is run
    assert waits == ([] if not run else [5, 5])  # looked again before deciding


def test_a_pull_request_that_shows_up_late_is_still_found() -> None:
    answers = [[], [MERGED]]
    decided, why = changes.decide(
        ["push", "abc", "o/r"], pulls=lambda repo, sha: answers.pop(0), sleep=lambda s: None
    )
    assert not decided and "#7" in why


def test_a_failed_lookup_runs_everything() -> None:
    def broken(repo: str, sha: str) -> list[dict[str, Any]]:
        raise subprocess.CalledProcessError(1, "gh")

    assert changes.decide(["push", "abc", "o/r"], pulls=broken)[0]
    assert changes.decide(["call"])[0]
    assert changes.decide([])[0]


def test_ci_changes_writes_the_output(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    out = tmp_path / "out"
    monkeypatch.setenv("GITHUB_OUTPUT", str(out))
    assert changes.main(["call"]) == 0
    assert out.read_text(encoding="utf-8") == "code=true\n"


# 2. What the release workflow releases.


def merge(root: Path, number: int) -> str:
    return commit(root, f"PR {number} (#{number})", {f"src/pr{number}.py": "x"})


def release(root: Path, version: str) -> str:
    sha = commit(root, f"Release {version}", {"CHANGELOG.md": version})
    git(root, "tag", "-a", version, "-m", version)
    return sha


def planner(root: Path, labels: dict[str, list[str]], direct: tuple[str, ...] = ()) -> Any:
    """plan() against ``root`` with the API answering from ``labels``: merge sha ->
    the labels of the PR merged as that commit."""

    def pulls_of(sha: str) -> list[dict[str, Any]]:
        if sha not in labels:
            return []
        number = int(git(root, "log", "-1", "--format=%s", sha).strip().split("#")[1].rstrip(")"))
        return [
            {
                "number": number,
                "merged_at": "2026-12-15",
                "merge_commit_sha": sha,
                "base": {"ref": "main"},
                "labels": [{"name": n} for n in labels[sha]],
            }
        ]

    def run(number: int, merge_sha: str, event_labels: list[str]) -> Any:
        return release_plan.plan(
            lambda *a: git(root, *a),
            pulls_of,
            head=git(root, "rev-parse", "HEAD").strip(),
            number=number,
            labels=event_labels,
            merge_sha=merge_sha,
            direct=direct,
            sleep=lambda _: None,
        )

    return run


def test_one_merge_releases_its_own_label(repo: Path) -> None:
    release(repo, "v0.1.0")
    first = merge(repo, 1)
    made = planner(repo, {})(1, first, ["minor"])
    assert (made.release, made.level, made.pulls, made.sha) == (True, "minor", {1: "minor"}, first)


def test_two_nearby_merges_are_released_together_once(repo: Path) -> None:
    """PR 1 merges, then PR 2 before PR 1's run starts: whichever run comes first
    releases both with the larger bump; the later one finds main released."""
    release(repo, "v0.1.0")
    first = merge(repo, 1)
    second = merge(repo, 2)
    plan = planner(repo, {first: ["patch"], second: ["major"]})
    made = plan(1, first, ["patch"])
    assert (made.release, made.level, sorted(made.pulls), made.sha) == (
        True,
        "major",
        [1, 2],
        second,
    )
    release(repo, "v1.0.0")
    again = plan(2, second, ["major"])
    assert not again.release and "already released as v1.0.0" in again.reason


def test_a_replaced_waiting_run_leaves_nothing_unreleased(repo: Path) -> None:
    """Three merges; GitHub cancelled the waiting run for PR 2 when PR 3's arrived.
    PR 3's run releases all three."""
    release(repo, "v0.1.0")
    shas = [merge(repo, n) for n in (1, 2, 3)]
    made = planner(repo, dict(zip(shas, [["patch"], ["minor"], ["patch"]], strict=True)))(
        3, shas[2], ["patch"]
    )
    assert sorted(made.pulls) == [1, 2, 3] and made.level == "minor"


def test_a_direct_push_alone_is_not_released(repo: Path) -> None:
    released = release(repo, "v0.1.0")
    direct = commit(repo, "direct push", {"src/x.py": "x"})
    made = planner(repo, {}, (direct,))(9, released, ["patch"])
    assert not made.release and "no pull request merged since v0.1.0" in made.reason
    assert made.sha == direct


def test_a_pull_request_without_one_version_label_stops_the_plan(repo: Path) -> None:
    release(repo, "v0.1.0")
    first = merge(repo, 1)
    second = merge(repo, 2)
    plan = planner(repo, {first: ["patch", "minor"]})
    with pytest.raises(release_plan.PlanError, match="#1 needs exactly one"):
        plan(2, second, ["patch"])
    with pytest.raises(release_plan.PlanError, match="#2 needs exactly one"):
        planner(repo, {first: ["patch"]})(2, second, ["docs"])


def test_a_merge_commit_not_on_main_stops_the_plan(repo: Path) -> None:
    release(repo, "v0.1.0")
    merge(repo, 1)
    with pytest.raises(release_plan.PlanError, match="not on main"):
        planner(repo, {})(1, "1" * 40, ["patch"])


def test_the_first_release_has_no_tag_to_start_from(repo: Path) -> None:
    initial = git(repo, "rev-parse", "HEAD").strip()
    first = merge(repo, 1)
    made = planner(repo, {}, (initial,))(1, first, ["patch"])
    assert made.release and made.pulls == {1: "patch"} and "merged yet" in made.reason


def test_the_last_tag_is_the_highest_version() -> None:
    assert release_plan.last_tag(["v0.9.0", "v0.10.0", "v0.10.0-rc1", "x"]) == "v0.10.0"
    assert release_plan.last_tag([]) is None


def test_release_plan_writes_the_outputs(
    repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    release(repo, "v0.1.0")
    first = merge(repo, 1)
    out = tmp_path / "out"
    monkeypatch.chdir(repo)
    monkeypatch.setenv("GITHUB_OUTPUT", str(out))
    monkeypatch.setenv("PR_NUMBER", "1")
    monkeypatch.setenv("PR_LABELS", json.dumps(["patch"]))
    monkeypatch.setenv("PR_MERGE_SHA", first)
    assert release_plan.main(["o/r"]) == 0
    assert out.read_text(encoding="utf-8").splitlines() == [
        "release=true",
        f"sha={first}",
        "level=patch",
        "pulls=1",
    ]


@pytest.mark.parametrize("visible", [True, False])
def test_missing_merge_metadata_cannot_lower_the_bump(repo: Path, visible: bool) -> None:
    release(repo, "v0.1.0")
    first = merge(repo, 1)
    second = merge(repo, 2)
    waits: list[float] = []

    def lookup(sha: str) -> list[dict[str, Any]]:
        assert sha == second
        if visible and len(waits) == 2:
            return [{**MERGED, "merge_commit_sha": second, "labels": [{"name": "major"}]}]
        return []

    def plan() -> Any:
        return release_plan.plan(
            lambda *a: git(repo, *a),
            lookup,
            head=second,
            number=1,
            labels=["patch"],
            merge_sha=first,
            sleep=waits.append,
        )

    if visible:
        assert plan().level == "major"
    else:
        with pytest.raises(release_plan.PlanError, match=second):
            plan()
    assert waits == [5, 5]


def tag_step(step_id: str) -> str:
    workflow = yaml.safe_load(
        (SCRIPTS.parent / ".github/workflows/release.yml").read_text(encoding="utf-8")
    )
    steps = workflow["jobs"]["tag"]["steps"]
    return str(next(s["run"] for s in steps if s.get("id") == step_id))


def test_only_a_retry_of_the_same_run_reuses_the_version(repo: Path) -> None:
    git(repo, "tag", "-a", "v1.2.3", "-m", "v1.2.3 run 42")
    code = "\n".join(tag_step("version").splitlines()[1:-1])
    for run_id, expected in [("42", "1.2.3"), ("43", "1.2.4")]:
        result = subprocess.run(  # noqa: S603
            [sys.executable, "-c", code],
            cwd=repo,
            env=dict(os.environ, GITHUB_RUN_ID=run_id, LEVEL="patch"),
            capture_output=True,
            text=True,
            check=True,
        )
        assert result.stdout.strip() == f"current={expected}"


@pytest.mark.parametrize(
    "mode", ["normal", "offline", "empty", "advanced", "lost", "rejected", "conflict"]
)
def test_release_push_checks_both_refs(repo: Path, mode: str) -> None:
    """Exercise the workflow itself against a local bare remote."""
    script = tag_step("push")
    tested = git(repo, "rev-parse", "HEAD").strip()
    git(repo, "init", "--bare", "../remote.git")
    git(repo, "remote", "add", "origin", "../remote.git")
    git(repo, "push", "origin", "main")
    (repo / "CHANGELOG.md").write_text("release", encoding="utf-8")
    wrapper = """
    git() {
      case "$1:$MODE" in
        ls-remote:offline) return 128 ;;
        ls-remote:empty) return 0 ;;
        ls-remote:advanced) echo "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa refs/heads/main"; return 0 ;;
        push:rejected) return 1 ;;
        push:lost|push:conflict)
          command git "$@" || return 1
          if [[ "$MODE" == conflict ]]; then
            command git --git-dir=../remote.git update-ref refs/tags/v1.2.3 "$TESTED"
          fi
          return 1 ;;
      esac
      command git "$@"
    }
    """
    bash = "C:/Program Files/Git/bin/bash.exe" if os.name == "nt" else "/bin/bash"
    env = dict(
        os.environ,
        MODE=mode,
        VERSION="1.2.3",
        TESTED=tested,
        GITHUB_RUN_ID="42",
        GITHUB_OUTPUT="result",
    )
    result = subprocess.run(  # noqa: S603
        [bash, "--noprofile", "--norc", "-s"],
        cwd=repo,
        env=env,
        input=wrapper + script,
        capture_output=True,
        text=True,
    )
    output = repo / "result"
    if mode in ("normal", "lost"):
        assert result.returncode == 0, result.stderr
        assert output.read_text().strip() == "version=1.2.3"
        assert git(repo, "rev-parse", "v1.2.3^").strip() == tested
    else:
        assert result.returncode != 0
        assert not output.exists()


# 3. Pushing the worker image.

REF = "ghcr.io/o/lazaret-worker:1.2.3"
REPO_NAME = "ghcr.io/o/lazaret-worker"
MINE = "sha256:" + "a" * 64
OTHER = "sha256:" + "b" * 64
Output = push_image.Output


class Registry:
    """Docker as push_image.py sees it: a local image and a registry tag, with
    scripted push failures."""

    def __init__(self, pushes: list[str | None], holds: str | None = None) -> None:
        self.pushes = pushes  # per push: None succeeds, else the error it prints
        self.holds = holds  # what the registry has under REF
        self.calls: list[str] = []
        self.lost_ack = False  # a failed push that the registry still accepted
        self.inspect_errors: list[str] = []

    def __call__(self, command: list[str]) -> Any:
        verb = command[1]
        self.calls.append(verb if verb != "buildx" else "inspect-remote")
        if verb == "image":
            return Output(0, json.dumps({"Id": MINE, "RepoDigests": []}))
        if verb == "buildx":
            if self.inspect_errors:
                return Output(1, "", self.inspect_errors.pop(0))
            if self.holds is None:
                return Output(1, "", f"ERROR: {REF}: not found")
            return Output(0, json.dumps({"digest": self.holds, "size": 856}))
        if verb == "push":
            error = self.pushes.pop(0)
            if error is None or self.lost_ack:
                self.holds = MINE
            return Output(0) if error is None else Output(1, "", error)
        raise AssertionError(command)


def publish(registry: Registry) -> tuple[str, list[float]]:
    waits: list[float] = []
    image = push_image.publish(REF, run=registry, sleep=waits.append, log=lambda m: None)
    return image, waits


def test_a_clean_push_reports_the_confirmed_digest() -> None:
    registry = Registry([None])
    assert publish(registry) == (f"{REPO_NAME}@{MINE}", [])
    assert registry.calls.count("push") == 1


def test_a_transient_failure_then_success() -> None:
    registry = Registry(["net/http: TLS handshake timeout", None])
    assert publish(registry) == (f"{REPO_NAME}@{MINE}", [10.0])


def test_a_rate_limit_and_a_server_error_are_retried() -> None:
    registry = Registry(
        ["toomanyrequests: retry later", "received unexpected HTTP status: 503", None]
    )
    assert publish(registry)[1] == [10.0, 30.0]


def test_retries_are_bounded() -> None:
    registry = Registry(["i/o timeout"] * 3)
    with pytest.raises(push_image.PushError, match="gave up after 3 attempts"):
        publish(registry)
    assert registry.calls.count("push") == 3


@pytest.mark.parametrize("digest", [MINE, OTHER])
def test_last_push_times_out_after_registry_accepts_it(digest: str) -> None:
    class LastPush(Registry):
        def __call__(self, command: list[str]) -> Any:
            out = super().__call__(command)
            if command[1] == "push" and not self.pushes:
                self.holds = digest
            return out

    registry = LastPush(["i/o timeout"] * 3)
    if digest == MINE:
        assert publish(registry) == (f"{REPO_NAME}@{MINE}", [10.0, 30.0])
    else:
        with pytest.raises(push_image.PushError, match="conflicting digest"):
            publish(registry)
    assert registry.calls.count("push") == 3


@pytest.mark.parametrize(
    "error",
    [
        "denied: permission_denied: write_package",
        "unauthorized: authentication required",
        "invalid reference format",
        "something nobody has seen before",
    ],
)
def test_other_failures_stop_at_once(error: str) -> None:
    registry = Registry([error, None])
    with pytest.raises(push_image.PushError):
        publish(registry)
    assert registry.calls.count("push") == 1


def test_a_tag_holding_another_image_is_never_overwritten() -> None:
    registry = Registry([None], holds=OTHER)
    with pytest.raises(push_image.PushError, match="never overwritten"):
        publish(registry)
    assert "push" not in registry.calls


def test_a_push_the_registry_took_although_the_client_gave_up() -> None:
    """The first push times out after the registry stored the image: the next attempt
    finds this image under the tag and reports it, without pushing again."""
    registry = Registry(["context deadline exceeded", None])
    registry.lost_ack = True
    assert publish(registry) == (f"{REPO_NAME}@{MINE}", [10.0])
    assert registry.calls.count("push") == 1


def test_a_registry_that_reports_another_digest_after_the_push_stops() -> None:
    class Swapped(Registry):
        def __call__(self, command: list[str]) -> Any:
            out = super().__call__(command)
            if command[1] == "push":
                self.holds = OTHER
            return out

    with pytest.raises(push_image.PushError, match="after the push"):
        publish(Swapped([None]))


def test_the_registry_lookup_itself_is_retried_or_stops() -> None:
    registry = Registry([None])
    registry.inspect_errors = ["502 Bad Gateway"]
    assert publish(registry) == (f"{REPO_NAME}@{MINE}", [10.0])
    registry = Registry([None])
    registry.inspect_errors = ["ERROR: failed to authorize: 403 Forbidden"]
    with pytest.raises(push_image.PushError):
        publish(registry)


def test_the_older_image_store_is_matched_by_repo_digest() -> None:
    """With Docker's older image store the ID is the config digest; the pushed digest
    shows up in RepoDigests."""

    class Classic(Registry):
        def __call__(self, command: list[str]) -> Any:
            if command[1] == "image":
                self.calls.append("image")
                pinned = [f"{REPO_NAME}@{OTHER}"] if self.holds == OTHER else []
                return Output(0, json.dumps({"Id": "sha256:" + "c" * 64, "RepoDigests": pinned}))
            out = super().__call__(command)
            if command[1] == "push" and out.code == 0:
                self.holds = OTHER
            return out

    assert publish(Classic([None]))[0] == f"{REPO_NAME}@{OTHER}"


def test_a_missing_local_image_or_a_bad_reference_stops() -> None:
    def no_image(command: list[str]) -> Any:
        return Output(1, "", "Error: No such image")

    with pytest.raises(push_image.PushError, match="no local image"):
        push_image.publish(REF, run=no_image, sleep=lambda s: None, log=lambda m: None)
    with pytest.raises(push_image.PushError, match="REPO:TAG"):
        push_image.publish("ghcr.io/o/x", run=no_image, sleep=lambda s: None, log=lambda m: None)


def test_push_image_writes_the_output(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    out = tmp_path / "out"
    monkeypatch.setenv("GITHUB_OUTPUT", str(out))
    monkeypatch.setattr(push_image, "_run", Registry([None]))
    monkeypatch.setattr(
        push_image.publish, "__defaults__", (Registry([None]), lambda s: None, print)
    )
    assert push_image.main([REF]) == 0
    assert out.read_text(encoding="utf-8") == f"image={REPO_NAME}@{MINE}\n"
