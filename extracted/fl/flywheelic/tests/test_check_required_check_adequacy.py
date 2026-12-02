"""Tests for the required-check adequacy warning (check_required_check_adequacy)."""

from __future__ import annotations

from typing import Any

import pytest

from methodology_framework import check_required_check_adequacy as adequacy
from methodology_framework.check_required_check_adequacy import (
    SKELETON_CHECK_JOBS,
    classify,
    main,
    report,
)

REPO = "invoice-cloud/backstage"
BACKSTAGE_SKELETON = frozenset(
    {
        "story-lint / story-lint / story-lint",
        "post-exec-gate / post-exec-gate / post-exec-gate",
    }
)
BACKSTAGE_REQUIRED = BACKSTAGE_SKELETON | {"build-and-test"}

ADOPTER_PREFIX = "required checks: "
SKELETON_ONLY_WARNING = "::warning::the default-branch ruleset requires only the skeleton's checks"
COULD_NOT_TELL_WARNING = f"::warning::could not read the required check set of {REPO}"


class TestClassify:
    def test_skeleton_check_jobs(self) -> None:
        assert SKELETON_CHECK_JOBS == frozenset({"story-lint", "post-exec-gate"})

    def test_backstage_real_set_has_one_adopter_context(self) -> None:
        skeleton, adopter = classify(BACKSTAGE_REQUIRED)
        assert adopter == frozenset({"build-and-test"})
        assert skeleton == BACKSTAGE_SKELETON

    def test_skeleton_contexts_alone_leave_adopter_set_empty(self) -> None:
        skeleton, adopter = classify(BACKSTAGE_SKELETON)
        assert adopter == frozenset()
        assert skeleton == BACKSTAGE_SKELETON

    def test_context_without_separator_is_its_own_leading_segment(self) -> None:
        skeleton, adopter = classify(frozenset({"story-lint", "lint-typecheck-test"}))
        assert skeleton == frozenset({"story-lint"})
        assert adopter == frozenset({"lint-typecheck-test"})

    def test_nested_reusable_path_is_skeleton_by_first_segment(self) -> None:
        skeleton, adopter = classify(frozenset({"story-lint / version-guard / guard"}))
        assert skeleton == frozenset({"story-lint / version-guard / guard"})
        assert adopter == frozenset()

    def test_prefix_without_separator_is_not_a_skeleton_segment(self) -> None:
        skeleton, adopter = classify(frozenset({"story-lint-extra / job", "post-exec-gate/x"}))
        assert skeleton == frozenset()
        assert adopter == frozenset({"story-lint-extra / job", "post-exec-gate/x"})


class TestReport:
    def test_none_is_the_could_not_tell_warning(self, capsys: pytest.CaptureFixture[str]) -> None:
        report(REPO, None)
        out, err = capsys.readouterr()
        assert out == ""
        assert err.startswith(COULD_NOT_TELL_WARNING)
        assert "token lacks administration:read" in err
        assert "first_pass_ci cannot be trusted until it can" in err
        assert SKELETON_ONLY_WARNING not in err


def _ruleset_fetcher(contexts: list[str] | None) -> Any:
    """A fetcher answering the rulesets endpoints; *contexts* None means unreadable (403)."""
    responses: dict[str, Any] = {
        f"repos/{REPO}": {"default_branch": "main"},
        f"repos/{REPO}/rulesets": [{"id": 1, "enforcement": "active", "target": "branch"}],
        f"repos/{REPO}/rulesets/1": {
            "enforcement": "active",
            "conditions": {"ref_name": {"include": ["~DEFAULT_BRANCH"], "exclude": []}},
            "rules": [
                {
                    "type": "required_status_checks",
                    "parameters": {
                        "required_status_checks": [{"context": c} for c in contexts or []]
                    },
                }
            ],
        },
    }
    if contexts is None:
        responses.pop(f"repos/{REPO}/rulesets")

    def fetch(path: str) -> Any:
        return responses.get(path)

    return fetch


@pytest.fixture()
def fake_github(monkeypatch: pytest.MonkeyPatch) -> dict[str, Any]:
    seen: dict[str, Any] = {}

    def install(contexts: list[str] | None) -> None:
        def build(token: str, **_: Any) -> Any:
            seen["token"] = token
            return _ruleset_fetcher(contexts)

        monkeypatch.setattr(adequacy, "build_github_fetcher", build)

    seen["install"] = install
    monkeypatch.setenv("GH_TOKEN", "t0ken")
    return seen


class TestMain:
    def test_adopter_set_prints_counts_on_stdout(
        self, fake_github: dict[str, Any], capsys: pytest.CaptureFixture[str]
    ) -> None:
        fake_github["install"](sorted(BACKSTAGE_REQUIRED))
        assert main(["--repo", REPO]) == 0
        out, err = capsys.readouterr()
        assert out == "required checks: 1 adopter (build-and-test), 2 skeleton\n"
        assert "::warning::" not in out + err
        assert fake_github["token"] == "t0ken"

    def test_skeleton_only_set_warns(
        self, fake_github: dict[str, Any], capsys: pytest.CaptureFixture[str]
    ) -> None:
        fake_github["install"](sorted(BACKSTAGE_SKELETON))
        assert main(["--repo", REPO]) == 0
        out, err = capsys.readouterr()
        assert ADOPTER_PREFIX not in out
        assert err == (
            "::warning::the default-branch ruleset requires only the skeleton's checks "
            "(post-exec-gate / post-exec-gate / post-exec-gate, story-lint / story-lint / "
            "story-lint) — the router's first_pass_ci sees no product CI; add the repo's own "
            "CI lane to the required set (checklist row 2.6a)\n"
        )

    def test_unreadable_set_warns_could_not_tell(
        self, fake_github: dict[str, Any], capsys: pytest.CaptureFixture[str]
    ) -> None:
        fake_github["install"](None)
        assert main(["--repo", REPO]) == 0
        out, err = capsys.readouterr()
        assert ADOPTER_PREFIX not in out
        assert err == (
            f"{COULD_NOT_TELL_WARNING} (token lacks administration:read, or no active ruleset "
            "covers the default branch) — first_pass_ci cannot be trusted until it can\n"
        )

    def test_no_required_check_is_could_not_tell(
        self, fake_github: dict[str, Any], capsys: pytest.CaptureFixture[str]
    ) -> None:
        fake_github["install"]([])
        assert main(["--repo", REPO]) == 0
        _, err = capsys.readouterr()
        assert err.startswith(COULD_NOT_TELL_WARNING)

    def test_repo_defaults_to_github_repository(
        self,
        fake_github: dict[str, Any],
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        monkeypatch.setenv("GITHUB_REPOSITORY", REPO)
        fake_github["install"](sorted(BACKSTAGE_REQUIRED))
        assert main([]) == 0
        assert capsys.readouterr().out.startswith("required checks: 1 adopter")

    def test_reader_exception_degrades_to_could_not_tell(
        self, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
    ) -> None:
        def boom(*_: Any, **__: Any) -> Any:
            raise RuntimeError("network down")

        monkeypatch.setattr(adequacy, "build_github_fetcher", boom)
        assert main(["--repo", REPO]) == 0
        assert capsys.readouterr().err.startswith(COULD_NOT_TELL_WARNING)
