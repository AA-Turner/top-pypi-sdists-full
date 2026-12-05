"""The SDK release script: bump files, the version of each commit, release tags,
publishing from the tags, and the stamp.

Network-free. Each test builds a real git repository in tmp_path with the monorepo's
``python-sdk/`` layout, and a fake PyPI answers from a dict, so this runs in the
ordinary unit lane.
"""

from __future__ import annotations

import importlib.util
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "scripts" / "sdk_version.py"
_spec = importlib.util.spec_from_file_location("sdk_version", _MODULE_PATH)
assert _spec and _spec.loader
sv = importlib.util.module_from_spec(_spec)
# Registered before it runs, because a dataclass looks its module up by name.
sys.modules[_spec.name] = sv
_spec.loader.exec_module(sv)

PYPROJECT = (
    '[project]\nname = "cmpnd"\nversion = "0.0.0+source"\ndependencies = ["httpx>=0.27.0"]\n\n'
    '[project.urls]\nHomepage = "https://cmpnd.ai"\n\n[tool.ruff]\nline-length = 120\n'
)


def git(repo: Path, *args: str) -> str:
    return subprocess.run(["git", *args], cwd=repo, check=True, capture_output=True, text=True).stdout.strip()


def commit(repo: Path, files: dict[str, str | None], message: str = "change") -> str:
    """Write (or delete, for None) files under the repo, commit them, return the sha."""
    for name, text in files.items():
        path = repo / name
        if text is None:
            git(repo, "rm", "-q", name)
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
        git(repo, "add", name)
    git(repo, "commit", "-q", "-m", message)
    return git(repo, "rev-parse", "HEAD")


def tag(repo: Path, version: str, sha: str | None = None) -> None:
    sv.create_tag(repo, version, sha or git(repo, "rev-parse", "HEAD"))


def versioned(version: str) -> str:
    """pyproject.toml as it read before releases chose the number."""
    return PYPROJECT.replace('version = "0.0.0+source"', f'version = "{version}"')


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    git(tmp_path, "init", "-q", "-b", "main")
    git(tmp_path, "config", "user.email", "test@example.com")
    git(tmp_path, "config", "user.name", "test")
    commit(tmp_path, {"python-sdk/pyproject.toml": PYPROJECT, "python-sdk/cmpnd/a.py": "x = 1\n"}, "root")
    return tmp_path


class FakePyPI:
    """PyPI's JSON API from a list of releases, counting its reads."""

    def __init__(self, releases: list[str]) -> None:
        self.releases = releases
        self.reads: list[str] = []

    def fetch_json(self, url: str) -> dict[str, Any] | None:
        self.reads.append(url)
        if url == sv.PYPI_JSON:
            return {"releases": {v: [{}] for v in self.releases}}
        version = url.removeprefix("https://pypi.org/pypi/cmpnd/").removesuffix("/json")
        return {"info": {"version": version}} if version in self.releases else None


class TestBumpKinds:
    def test_major_minor_and_patch_are_the_only_kinds(self) -> None:
        assert sv.bump_kind("python-sdk/changes/stable-api.major") == "major"
        assert sv.bump_kind("python-sdk/changes/program-names.minor") == "minor"
        assert sv.bump_kind("python-sdk/changes/floor-skip.patch") == "patch"
        assert sv.bump_kind("python-sdk/changes/rewrite.huge") is None
        assert sv.bump_kind("python-sdk/changes/notes.md") is None


class TestNextVersion:
    def test_nothing_pending_releases_nothing(self) -> None:
        assert sv.next_version("0.124.0", []) is None

    def test_patches_raise_the_patch_once(self) -> None:
        assert sv.next_version("0.124.0", ["patch", "patch"]) == "0.124.1"

    def test_a_minor_among_patches_raises_the_minor_once(self) -> None:
        assert sv.next_version("0.124.3", ["patch", "minor", "minor"]) == "0.125.0"

    def test_a_major_among_minors_raises_the_major_once(self) -> None:
        assert sv.next_version("0.124.3", ["minor", "major", "patch", "major"]) == "1.0.0"


class TestAddedBumps:
    def test_only_files_added_since_the_release_commit_count(self, repo: Path) -> None:
        released = commit(repo, {"python-sdk/changes/one.patch": "One.\n"})
        commit(repo, {"python-sdk/changes/two.minor": "Two.\n"})
        assert sv.added_bumps(repo, released) == ["python-sdk/changes/two.minor"]

    def test_pruning_released_files_counts_nothing(self, repo: Path) -> None:
        released = commit(repo, {"python-sdk/changes/one.patch": "One.\n"})
        commit(repo, {"python-sdk/changes/one.patch": None})
        assert sv.added_bumps(repo, released) == []

    def test_a_renamed_file_counts_under_its_new_name(self, repo: Path) -> None:
        # Rename detection would hide the add behind an R. A rename to another kind is a
        # new bump, so it counts.
        released = commit(repo, {"python-sdk/changes/one.patch": "One.\n"})
        git(repo, "mv", "python-sdk/changes/one.patch", "python-sdk/changes/one.minor")
        git(repo, "commit", "-q", "-m", "rename")
        assert sv.added_bumps(repo, released) == ["python-sdk/changes/one.minor"]

    def test_files_of_other_kinds_never_count(self, repo: Path) -> None:
        released = git(repo, "rev-parse", "HEAD")
        commit(repo, {"python-sdk/changes/odd.huge": "Odd.\n"})
        assert sv.added_bumps(repo, released) == []


class TestReleaseTags:
    def test_reads_annotated_and_lightweight_tags_as_their_commits(self, repo: Path) -> None:
        first = git(repo, "rev-parse", "HEAD")
        second = commit(repo, {"python-sdk/tests/t.py": "pass\n"})
        tag(repo, "0.2.0", first)
        git(repo, "tag", "sdk-v0.3.0", second)
        git(repo, "tag", "sdk-vnext", second)
        assert sv.release_tags(repo) == {"0.2.0": first, "0.3.0": second}


class TestPublishedMetadata:
    def test_a_dependency_change_needs_a_bump_file(self, repo: Path) -> None:
        base = git(repo, "rev-parse", "HEAD")
        commit(repo, {"python-sdk/pyproject.toml": PYPROJECT.replace("httpx>=0.27.0", "httpx>=0.28.1")})
        problems = sv.check_pull_request(repo, base)
        assert len(problems) == 1 and "pyproject.toml [project]" in problems[0]

    def test_a_readme_change_needs_a_bump_file(self, repo: Path) -> None:
        commit(repo, {"python-sdk/README.md": "# cmpnd\n"})
        base = git(repo, "rev-parse", "HEAD")
        commit(repo, {"python-sdk/README.md": "# cmpnd, the SDK\n"})
        assert len(sv.check_pull_request(repo, base)) == 1

    def test_a_tool_setting_ships_nothing(self, repo: Path) -> None:
        base = git(repo, "rev-parse", "HEAD")
        commit(repo, {"python-sdk/pyproject.toml": PYPROJECT.replace("line-length = 120", "line-length = 100")})
        assert sv.check_pull_request(repo, base) == []


class TestPathsWithSpaces:
    def test_a_bump_file_name_with_a_space_stays_one_path(self, repo: Path) -> None:
        base = git(repo, "rev-parse", "HEAD")
        commit(repo, {"python-sdk/cmpnd/a.py": "x = 2\n", "python-sdk/changes/source checkout.patch": "Spaced.\n"})
        assert sv.check_pull_request(repo, base) == []
        assert sv.added_bumps(repo, base) == ["python-sdk/changes/source checkout.patch"]


class TestStamp:
    def test_writes_the_version_and_the_source_commit(self) -> None:
        sha = "a" * 40
        text = sv.stamp(PYPROJECT, "0.124.1", sha)
        assert 'version = "0.124.1"\n' in text
        assert f'"Source Commit" = "https://github.com/cmpnd-ai/cmpnd-platform/commit/{sha}"' in text

    @pytest.mark.parametrize("version", ["0.0.0", "0.0.0+source", "1.2.0.dev0", "1.2.0rc1", "1.2", "1.2.0+local"])
    def test_refuses_anything_but_a_plain_release(self, version: str) -> None:
        with pytest.raises(sv.ReleaseError):
            sv.stamp(PYPROJECT, version, "a" * 40)

    def test_refuses_a_tree_that_is_already_stamped(self) -> None:
        stamped = sv.stamp(PYPROJECT, "0.124.1", "a" * 40)
        with pytest.raises(sv.ReleaseError):
            sv.stamp(stamped, "0.124.2", "b" * 40)


class TestPullRequestCheck:
    def test_shipped_source_with_a_bump_file_passes(self, repo: Path) -> None:
        base = git(repo, "rev-parse", "HEAD")
        commit(repo, {"python-sdk/cmpnd/a.py": "x = 2\n", "python-sdk/changes/x.patch": "X is two.\n"})
        assert sv.check_pull_request(repo, base) == []

    def test_shipped_source_without_a_bump_file_fails(self, repo: Path) -> None:
        base = git(repo, "rev-parse", "HEAD")
        commit(repo, {"python-sdk/cmpnd_ingest/b.py": "y = 1\n"})
        problems = sv.check_pull_request(repo, base)
        assert len(problems) == 1
        assert "python-sdk/cmpnd_ingest/b.py" in problems[0]
        assert "python-sdk/changes/" in problems[0]

    def test_another_pull_requests_pending_file_does_not_count(self, repo: Path) -> None:
        # The other pull request's bump file merged before this one's base. This pull
        # request's own diff still needs its own.
        commit(repo, {"python-sdk/changes/other.minor": "Other.\n"})
        base = git(repo, "rev-parse", "HEAD")
        commit(repo, {"python-sdk/cmpnd/a.py": "x = 2\n"})
        assert len(sv.check_pull_request(repo, base)) == 1

    def test_a_change_outside_shipped_source_needs_no_bump_file(self, repo: Path) -> None:
        base = git(repo, "rev-parse", "HEAD")
        commit(repo, {"python-sdk/tests/test_a.py": "assert True\n", "python-sdk/scripts/s.py": "pass\n"})
        assert sv.check_pull_request(repo, base) == []

    def test_a_removed_shipped_file_needs_a_bump_file(self, repo: Path) -> None:
        base = git(repo, "rev-parse", "HEAD")
        commit(repo, {"python-sdk/cmpnd/a.py": None})
        assert len(sv.check_pull_request(repo, base)) == 1

    def test_a_misnamed_file_under_changes_fails(self, repo: Path) -> None:
        base = git(repo, "rev-parse", "HEAD")
        commit(repo, {"python-sdk/changes/x.huge": "Big.\n"})
        problems = sv.check_pull_request(repo, base)
        assert problems and "x.huge" in problems[0]

    def test_the_directory_readme_is_not_a_bump_file(self, repo: Path) -> None:
        base = git(repo, "rev-parse", "HEAD")
        commit(repo, {"python-sdk/changes/README.md": "# Bump files\n"})
        assert sv.check_pull_request(repo, base) == []
        assert sv.added_bumps(repo, base) == []

    def test_the_readme_does_not_stand_in_for_a_bump_file(self, repo: Path) -> None:
        base = git(repo, "rev-parse", "HEAD")
        commit(repo, {"python-sdk/cmpnd/a.py": "x = 2\n", "python-sdk/changes/README.md": "# Bump files\n"})
        assert len(sv.check_pull_request(repo, base)) == 1

    def test_a_major_bump_file_passes(self, repo: Path) -> None:
        base = git(repo, "rev-parse", "HEAD")
        commit(repo, {"python-sdk/cmpnd/a.py": "x = 2\n", "python-sdk/changes/stable-api.major": "Stable API.\n"})
        assert sv.check_pull_request(repo, base) == []

    def test_an_empty_bump_file_fails(self, repo: Path) -> None:
        base = git(repo, "rev-parse", "HEAD")
        commit(repo, {"python-sdk/cmpnd/a.py": "x = 2\n", "python-sdk/changes/x.patch": "\n"})
        problems = sv.check_pull_request(repo, base)
        assert problems and "x.patch" in problems[0]

    def test_the_diff_starts_at_the_merge_base(self, repo: Path) -> None:
        # main moved on after the branch point with a shipped change of its own. The
        # pull request touched only tests, so it needs no bump file.
        fork = git(repo, "rev-parse", "HEAD")
        git(repo, "checkout", "-q", "-b", "feature")
        commit(repo, {"python-sdk/tests/test_a.py": "assert True\n"})
        git(repo, "checkout", "-q", "main")
        main_tip = commit(repo, {"python-sdk/cmpnd/a.py": "x = 3\n", "python-sdk/changes/m.patch": "M.\n"})
        git(repo, "checkout", "-q", "feature")
        assert fork != main_tip
        assert sv.check_pull_request(repo, main_tip) == []


def bump(name: str, note: str | None = None) -> dict[str, str | None]:
    return {f"python-sdk/changes/{name}": f"{note or name}\n"}


def released(repo: Path, version: str) -> str:
    """Main as it stood before bump files, at ``version``, then the switch to
    ``0.0.0+source``, which adds no bump file. Returns the switch commit."""
    commit(repo, {"python-sdk/pyproject.toml": versioned(version)})
    return commit(repo, {"python-sdk/pyproject.toml": PYPROJECT})


@pytest.fixture(autouse=True)
def no_network(monkeypatch: pytest.MonkeyPatch) -> None:
    """Computing a version reads git alone. Only `build` reads PyPI, through an
    injected fetch."""

    def refuse(*_args: object, **_kwargs: object) -> None:
        raise AssertionError("read the network")

    monkeypatch.setattr(sv.urllib.request, "urlopen", refuse)


class TestVersionAt:
    """version(C) is version(first parent of C) raised by the largest bump among the bump
    files C adds; a commit that adds none keeps its parent's version."""

    def sequence(self, repo: Path) -> dict[str, str]:
        expected = {released(repo, "0.124.0"): "0.124.0"}
        changes: list[tuple[dict[str, str | None], str]] = [
            (bump("a.patch"), "0.124.1"),
            ({"python-sdk/tests/t.py": "pass\n"}, "0.124.1"),
            (bump("b.minor"), "0.125.0"),
            ({**bump("c.patch"), **bump("d.minor"), **bump("e.patch")}, "0.126.0"),
            ({"python-sdk/cmpnd/a.py": "x = 2\n", **bump("f.patch")}, "0.126.1"),
            ({**bump("g.minor"), **bump("h.major")}, "1.0.0"),
            ({"python-sdk/README.md": "# cmpnd\n"}, "1.0.0"),
            (bump("i.patch"), "1.0.1"),
            (bump("j.minor"), "1.1.0"),
        ]
        for files, version in changes:
            expected[commit(repo, files)] = version
        return expected

    def test_each_commit_steps_from_its_first_parent(self, repo: Path) -> None:
        expected = self.sequence(repo)
        assert {sha: sv.version_at(repo, sha) for sha in expected} == expected

    def test_the_history_lists_each_commit_that_adds_bump_files(self, repo: Path) -> None:
        expected = self.sequence(repo)
        steps = sv.history(repo)
        assert [step.version for step in steps] == [
            "0.124.0",
            "0.124.1",
            "0.125.0",
            "0.126.0",
            "0.126.1",
            "1.0.0",
            "1.0.1",
            "1.1.0",
        ]
        assert all(expected[step.commit] == step.version for step in steps[1:])
        assert steps[3].bumps == (
            "python-sdk/changes/c.patch",
            "python-sdk/changes/d.minor",
            "python-sdk/changes/e.patch",
        )

    def test_the_answer_is_the_same_with_and_without_tags(self, repo: Path) -> None:
        expected = self.sequence(repo)
        assert sv.tag_history(repo) == [
            f"sdk-v{v}" for v in ("0.124.1", "0.125.0", "0.126.0", "0.126.1", "1.0.0", "1.0.1", "1.1.0")
        ]
        assert {sha: sv.version_at(repo, sha) for sha in expected} == expected
        for dropped in (["0.126.0"], ["0.124.1", "0.125.0", "1.0.0"], ["0.126.1", "1.0.1", "1.1.0"]):
            for version in dropped:
                git(repo, "tag", "-d", f"sdk-v{version}")
            assert {sha: sv.version_at(repo, sha) for sha in expected} == expected

    def test_a_tag_is_a_genesis_on_its_own(self, repo: Path) -> None:
        # A shallow history may hold a tag and no committed version below it.
        tag(repo, "0.124.0")
        c = commit(repo, bump("a.minor"))
        assert sv.version_at(repo, c) == "0.125.0"
        tag(repo, "0.125.0", c)
        # The tag names c's version, so c's own bump file is not applied a second time.
        assert sv.history(repo, c) == [sv.Step(c, "0.125.0")]

    def test_a_merge_counts_once_at_the_merge(self, repo: Path) -> None:
        # Squash merges keep main linear, but a merge's first parent is what main was.
        released(repo, "0.124.0")
        git(repo, "checkout", "-q", "-b", "feature")
        side = commit(repo, bump("side.minor"))
        commit(repo, bump("side2.patch"))
        git(repo, "checkout", "-q", "main")
        commit(repo, bump("main.patch"))
        git(repo, "merge", "-q", "--no-ff", "-m", "merge", "feature")
        assert sv.version_at(repo) == "0.125.0"
        assert [step.version for step in sv.history(repo)] == ["0.124.0", "0.124.1", "0.125.0"]
        assert sv.version_at(repo, side) == "0.125.0"  # its own first-parent history

    def test_a_tag_off_the_first_parent_chain_is_not_a_genesis(self, repo: Path) -> None:
        released(repo, "0.124.0")
        git(repo, "checkout", "-q", "-b", "side")
        tag(repo, "9.0.0", commit(repo, bump("side.major")))
        git(repo, "checkout", "-q", "main")
        commit(repo, bump("x.patch"))
        assert sv.version_at(repo) == "0.124.1"

    def test_a_renamed_bump_file_counts_as_its_new_kind(self, repo: Path) -> None:
        released(repo, "0.124.0")
        commit(repo, bump("one.patch"))
        git(repo, "mv", "python-sdk/changes/one.patch", "python-sdk/changes/one.minor")
        git(repo, "commit", "-q", "-m", "rename")
        assert sv.version_at(repo) == "0.125.0"

    def test_pruning_bump_files_changes_nothing(self, repo: Path) -> None:
        released(repo, "0.124.0")
        commit(repo, bump("one.patch"))
        commit(repo, {"python-sdk/changes/one.patch": None})
        assert sv.version_at(repo) == "0.124.1"

    def test_files_of_other_kinds_raise_nothing(self, repo: Path) -> None:
        released(repo, "0.124.0")
        commit(repo, {"python-sdk/changes/odd.huge": "Odd.\n", "python-sdk/changes/README.md": "# Bump files\n"})
        assert sv.version_at(repo) == "0.124.0"
        assert len(sv.history(repo)) == 1

    def test_a_bump_file_name_with_a_space_counts(self, repo: Path) -> None:
        released(repo, "0.124.0")
        commit(repo, bump("source checkout.minor"))
        assert sv.history(repo)[-1].bumps == ("python-sdk/changes/source checkout.minor",)
        assert sv.version_at(repo) == "0.125.0"

    def test_with_no_committed_version_and_no_tag_it_fails(self, repo: Path) -> None:
        commit(repo, bump("x.patch"))
        with pytest.raises(sv.ReleaseError, match="no committed version"):
            sv.version_at(repo)


class TestColdStart:
    """Before bump files, each commit's pyproject.toml named its version. The rule starts
    from git alone: no tag and no PyPI read."""

    def test_a_commit_whose_pyproject_names_a_version_has_that_version(self, repo: Path) -> None:
        first = commit(repo, {"python-sdk/pyproject.toml": versioned("0.125.0")})
        last = commit(repo, {"python-sdk/pyproject.toml": versioned("0.126.0"), "python-sdk/cmpnd/a.py": "x = 2\n"})
        between = commit(repo, {"python-sdk/tests/t.py": "pass\n"})
        assert [sv.version_at(repo, sha) for sha in (first, last, between)] == ["0.125.0", "0.126.0", "0.126.0"]

    def test_the_first_commit_after_the_switch_counts_from_the_last_committed_version(self, repo: Path) -> None:
        commit(repo, {"python-sdk/pyproject.toml": versioned("0.126.1")})
        switch = commit(
            repo,
            {
                "python-sdk/pyproject.toml": PYPROJECT,
                "python-sdk/changes/README.md": "# Bump files\n",
                **bump("source-checkout-version.patch"),
                **bump("upgrade-guide.patch"),
            },
        )
        assert sv.version_at(repo, switch) == "0.126.2"
        assert sv.tag_history(repo) == ["sdk-v0.126.2"]
        assert sv.version_at(repo, switch) == "0.126.2"

    def test_a_committed_version_after_the_nearest_tag_wins(self, repo: Path) -> None:
        # sdk-v0.2.0 is the one tag from before this design. Counting from it would skip
        # every release the committed version line made.
        tag(repo, "0.2.0")
        released(repo, "0.126.1")
        commit(repo, bump("x.patch"))
        assert sv.version_at(repo) == "0.126.2"


class TestTagHistory:
    def test_tags_every_untagged_commit_that_adds_bump_files(self, repo: Path) -> None:
        released(repo, "0.124.0")
        a = commit(repo, bump("a.patch"))
        commit(repo, {"python-sdk/tests/t.py": "pass\n"})
        b = commit(repo, bump("b.minor"))
        assert sv.tag_history(repo) == ["sdk-v0.124.1", "sdk-v0.125.0"]
        assert sv.release_tags(repo) == {"0.124.1": a, "0.125.0": b}
        assert sv.tag_history(repo) == []

    def test_a_missed_tag_is_caught_up_by_the_next_commit(self, repo: Path) -> None:
        released(repo, "0.124.0")
        a = commit(repo, bump("a.patch"))
        # a's version job never ran. b's tags both.
        b = commit(repo, bump("b.patch"))
        assert sv.tag_history(repo) == ["sdk-v0.124.1", "sdk-v0.124.2"]
        assert sv.release_tags(repo) == {"0.124.1": a, "0.124.2": b}

    def test_a_version_tagged_on_another_commit_fails(self, repo: Path) -> None:
        switch = released(repo, "0.124.0")
        a = commit(repo, bump("a.patch"))
        git(repo, "tag", "sdk-v0.124.1", switch)
        with pytest.raises(sv.ReleaseError, match=a):
            sv.tag_history(repo)

    def test_a_tag_naming_another_version_than_its_commit_has_fails(self, repo: Path) -> None:
        # Readers start from the nearest tag, so a wrong one would skew every version
        # above it. The version job refuses it.
        released(repo, "0.124.0")
        a = commit(repo, bump("a.patch"))
        tag(repo, "0.130.0", a)
        with pytest.raises(sv.ReleaseError, match="sdk-v0.130.0"):
            sv.tag_history(repo)

    def test_an_old_tag_below_the_last_committed_version_is_left_alone(self, repo: Path) -> None:
        tag(repo, "0.2.0")
        released(repo, "0.124.0")
        commit(repo, bump("a.patch"))
        assert sv.tag_history(repo) == ["sdk-v0.124.1"]


@pytest.fixture
def origin(repo: Path, tmp_path: Path) -> Path:
    bare = tmp_path / "origin.git"
    git(tmp_path, "init", "-q", "--bare", str(bare))
    git(repo, "remote", "add", "origin", str(bare))
    git(repo, "push", "-q", "origin", "main")
    return bare


class TestPushTags:
    @pytest.mark.usefixtures("origin")
    def test_pushes_the_tags(self, repo: Path) -> None:
        tag(repo, "0.124.0")
        sv.push_tags(repo, ["sdk-v0.124.0"])
        assert sv.remote_tags(repo) == {"sdk-v0.124.0": git(repo, "rev-parse", "HEAD")}

    def test_a_tag_another_run_pushed_on_the_same_commit_is_fine(
        self, repo: Path, origin: Path, tmp_path: Path
    ) -> None:
        head = git(repo, "rev-parse", "HEAD")
        other = tmp_path / "other"
        git(tmp_path, "clone", "-q", str(origin), str(other))
        sv.create_tag(other, "0.124.0", head)
        sv.push_tags(other, ["sdk-v0.124.0"])
        # This clone's own annotated tag object differs, so git refuses the push.
        sv.create_tag(repo, "0.124.0", head)
        sv.push_tags(repo, ["sdk-v0.124.0"])
        assert sv.remote_tags(repo) == {"sdk-v0.124.0": head}

    def test_a_tag_origin_holds_on_another_commit_fails(self, repo: Path, origin: Path, tmp_path: Path) -> None:
        root = git(repo, "rev-parse", "HEAD")
        head = commit(repo, bump("a.patch"))
        git(repo, "push", "-q", "origin", "main")
        other = tmp_path / "other"
        git(tmp_path, "clone", "-q", str(origin), str(other))
        sv.create_tag(other, "0.124.1", root)
        sv.push_tags(other, ["sdk-v0.124.1"])
        sv.create_tag(repo, "0.124.1", head)
        with pytest.raises(sv.ReleaseError, match="sdk-v0.124.1"):
            sv.push_tags(repo, ["sdk-v0.124.1"])

    @pytest.mark.usefixtures("origin")
    def test_the_tag_command_tags_and_pushes_with_no_pypi_read(
        self, repo: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        released(repo, "0.124.0")
        a = commit(repo, bump("a.minor"))
        monkeypatch.setattr(sv, "REPO", repo)
        assert sv.main(["tag"]) == 0
        assert sv.remote_tags(repo) == {"sdk-v0.125.0": a}


class TestCheckHead:
    def test_shipped_source_without_a_bump_file_fails(self, repo: Path) -> None:
        commit(repo, {"python-sdk/cmpnd/a.py": "x = 2\n"})
        with pytest.raises(sv.ReleaseError, match="cmpnd/a.py"):
            sv.check_head(repo)

    def test_a_dependency_change_without_a_bump_file_fails(self, repo: Path) -> None:
        commit(repo, {"python-sdk/pyproject.toml": PYPROJECT.replace("httpx>=0.27.0", "httpx>=0.28.1")})
        with pytest.raises(sv.ReleaseError, match=r"pyproject.toml \[project\]"):
            sv.check_head(repo)

    def test_shipped_source_with_a_bump_file_passes(self, repo: Path) -> None:
        commit(repo, {"python-sdk/cmpnd/a.py": "x = 2\n", **bump("x.patch")})
        sv.check_head(repo)

    def test_the_version_line_alone_ships_nothing(self, repo: Path) -> None:
        released(repo, "0.124.0")
        sv.check_head(repo)

    def test_tests_alone_ship_nothing(self, repo: Path) -> None:
        commit(repo, {"python-sdk/tests/t.py": "pass\n"})
        sv.check_head(repo)


class TestGitHubReleases:
    def test_groups_notes_by_kind_largest_first(self) -> None:
        bumps = ["changes/a.patch", "changes/b.major", "changes/c.minor", "changes/d.patch"]
        assert sv.release_notes(bumps, ["A.", "B.", "C.", "D."]) == (
            "### Major changes\n\n- B.\n\n### Minor changes\n\n- C.\n\n### Fixes\n\n- A.\n- D.\n"
        )

    def test_a_tag_lists_the_notes_its_own_commit_adds(self, repo: Path) -> None:
        released(repo, "0.124.0")
        commit(repo, bump("a.patch", "A."))
        b = commit(repo, {**bump("b.minor", "B."), **bump("c.patch", "C.")})
        assert sv.notes_at(repo, b) == "### Minor changes\n\n- B.\n\n### Fixes\n\n- C.\n"

    def test_creates_the_missing_releases_oldest_first(self, repo: Path) -> None:
        tag(repo, "0.2.0")  # from before bump files: no notes, no Release
        released(repo, "0.124.0")
        for name in ("a.patch", "b.patch", "c.patch"):
            commit(repo, bump(name, name[0].upper() + "."))
        sv.tag_history(repo)
        ran: list[tuple[str, str]] = []

        def run(argv: list[str]) -> None:
            ran.append((argv[3], Path(argv[argv.index("--notes-file") + 1]).read_text()))

        created = sv.publish_releases(repo, {"sdk-v0.124.2"}, run=run)
        assert created == ["sdk-v0.124.1", "sdk-v0.124.3"]
        assert ran == [("sdk-v0.124.1", "### Fixes\n\n- A.\n"), ("sdk-v0.124.3", "### Fixes\n\n- C.\n")]
        assert sv.publish_releases(repo, {"sdk-v0.124.1", "sdk-v0.124.2", "sdk-v0.124.3"}, run=run) == []

    @pytest.mark.parametrize("concurrent_release", [False, True])
    def test_failed_create_only_continues_when_the_release_exists(self, repo: Path, concurrent_release: bool) -> None:
        released(repo, "0.124.0")
        commit(repo, bump("a.patch"))
        commit(repo, bump("b.patch"))
        sv.tag_history(repo)
        calls: list[tuple[str, str]] = []

        def run(argv: list[str]) -> None:
            action, tag = argv[2:4]
            calls.append((action, tag))
            if tag == "sdk-v0.124.1" and (action == "create" or not concurrent_release):
                raise subprocess.CalledProcessError(1, argv)

        expected = [("create", "sdk-v0.124.1"), ("view", "sdk-v0.124.1")]
        if concurrent_release:
            assert sv.publish_releases(repo, set(), run=run) == ["sdk-v0.124.2"]
            expected.append(("create", "sdk-v0.124.2"))
        else:
            with pytest.raises(subprocess.CalledProcessError):
                sv.publish_releases(repo, set(), run=run)
        assert calls == expected


class TestUnpublished:
    """Publishing catches PyPI up with the tags: every tag above PyPI's newest release
    that HEAD reaches, oldest first."""

    def tagged(
        self, repo: Path, version: str = "0.124.0", names: tuple[str, ...] = ("a.patch", "b.patch", "c.minor")
    ) -> None:
        released(repo, version)
        for name in names:
            commit(repo, bump(name))
        sv.tag_history(repo)

    def test_only_tags_above_the_newest_release_oldest_first(self, repo: Path) -> None:
        self.tagged(repo)
        assert sv.unpublished(repo, ["0.124.0", "0.124.1"]) == ["0.124.2", "0.125.0"]

    def test_a_version_pypi_has_is_skipped(self, repo: Path) -> None:
        self.tagged(repo)
        assert sv.unpublished(repo, ["0.124.0", "0.124.1", "0.124.2", "0.125.0"]) == []

    def test_an_older_version_missing_from_pypi_is_never_republished(self, repo: Path) -> None:
        # 0.124.1 was deleted from PyPI. Only versions above the newest release count.
        self.tagged(repo)
        assert sv.unpublished(repo, ["0.124.0", "0.124.2"]) == ["0.125.0"]

    def test_orders_by_number_not_by_name(self, repo: Path) -> None:
        self.tagged(repo, "0.124.8", ("a.patch", "b.patch", "c.patch"))
        assert sv.unpublished(repo, ["0.124.8"]) == ["0.124.9", "0.124.10", "0.124.11"]

    def test_a_tag_head_does_not_reach_is_left_alone(self, repo: Path) -> None:
        self.tagged(repo)
        assert sv.unpublished(repo, ["0.124.0"], head="HEAD~1") == ["0.124.1", "0.124.2"]

    def test_builds_each_version_from_its_tagged_commit(self, repo: Path, tmp_path: Path) -> None:
        self.tagged(repo)
        tags = sv.release_tags(repo)
        built: list[tuple[str, Path, str]] = []

        def build(sdk: Path, out: Path) -> None:
            text = (sdk / "pyproject.toml").read_text()
            head = git(sdk, "rev-parse", "HEAD")
            version = next(line for line in text.splitlines() if line.startswith("version = "))
            built.append((version, out, head))
            assert f"/commit/{head}" in text

        out = tmp_path / "dist"
        assert sv.build_unpublished(repo, out, ["0.124.0", "0.124.1"], build=build) == ["0.124.2", "0.125.0"]
        assert built == [
            ('version = "0.124.2"', out / "0.124.2", tags["0.124.2"]),
            ('version = "0.125.0"', out / "0.125.0", tags["0.125.0"]),
        ]
        # The worktrees are gone and the checkout is untouched.
        assert git(repo, "worktree", "list").count("\n") == 0
        assert (repo / "python-sdk/pyproject.toml").read_text() == PYPROJECT

    def test_build_reads_pypi_once_and_prints_the_versions_for_the_publish_matrix(
        self, repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
    ) -> None:
        self.tagged(repo)
        pypi = FakePyPI(["0.124.0", "0.124.1", "0.124.2"])
        monkeypatch.setattr(sv, "REPO", repo)
        monkeypatch.setattr(sv, "fetch_json", pypi.fetch_json)

        def build(sdk: Path, out: Path) -> None:
            # uv interprets its output path from the temporary SDK checkout.
            destination = sdk / out
            destination.mkdir(parents=True)
            (destination / "cmpnd.whl").touch()

        monkeypatch.chdir(tmp_path)
        monkeypatch.setattr(sv, "uv_build", build)
        assert sv.main(["build", "dist"]) == 0
        assert (tmp_path / "dist" / "0.125.0" / "cmpnd.whl").is_file()
        assert capsys.readouterr().out.splitlines() == ['versions=["0.125.0"]']
        assert pypi.reads == [sv.PYPI_JSON]


class TestAt:
    def test_prints_the_version_of_a_commit(
        self, repo: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
    ) -> None:
        released(repo, "0.124.0")
        target = commit(repo, bump("a.minor"))
        commit(repo, bump("b.patch"))
        monkeypatch.setattr(sv, "REPO", repo)
        assert sv.main(["at", target]) == 0
        assert capsys.readouterr().out == "0.125.0\n"

    def test_a_commit_from_before_bump_files_prints_its_committed_version(
        self, repo: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
    ) -> None:
        target = commit(repo, {"python-sdk/pyproject.toml": versioned("0.126.1")})
        released(repo, "0.127.0")
        monkeypatch.setattr(sv, "REPO", repo)
        assert sv.main(["at", target]) == 0
        assert capsys.readouterr().out == "0.126.1\n"
