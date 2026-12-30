"""Select the story inputs for the managed PR suite; run no tests locally.

GitHub does not allow contexts or expressions in a reusable workflow's job
`uses:` reference, so the materializer writes a literal pin. GitHub also treats
a skipped job as successful for branch protection, so an always-running result
job publishes the fixed check rather than relying on the conditional lane job.

See GitHub Actions docs: "Reusing workflows" and "Using conditions to control
job execution". Verification uses a stand-in only; there is no live Runway run.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

import yaml

from methodology_framework.build_playbook import BindingConfigError, extract_test_story_config
from methodology_framework.check_story_lint import BINDINGS_PATH, listed_file_bullets
from methodology_framework.pr_story_guard import path_is_within, resolve_pr_story
from methodology_framework.story_model import DEFAULT_STORIES_DIR
from methodology_framework.story_parser import parse_story_file

STORY_PR_TEST_SUITE_CHECK_NAME = "Story PR test suite"


def select_pr_suite(
    repo_root: Path, stories_dir: str, pr_title: str, *, rendered_lane: str
) -> dict[str, str]:
    """Return the reusable lane's inputs, or an empty mapping for a no-call PR."""
    repo_root = repo_root.resolve()
    bindings_path = repo_root / BINDINGS_PATH
    if not bindings_path.resolve().is_relative_to(repo_root):
        raise ValueError(f"{BINDINGS_PATH} must stay inside the repository")
    try:
        config_text = bindings_path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return {}
    config = extract_test_story_config(config_text)
    if config.mode != "run":
        return {}
    if not rendered_lane:
        raise BindingConfigError("RUNWAY_SUITE_LANE is not materialized; rerun materialization")

    stories_root = repo_root / stories_dir
    if not path_is_within(stories_dir, ".") or not stories_root.resolve().is_relative_to(
        repo_root
    ):
        raise ValueError("stories_dir must be a repo-relative directory path")
    story_path = resolve_pr_story(pr_title, stories_root)
    if story_path is None:
        return {}
    if not story_path.resolve().is_relative_to(repo_root):
        raise ValueError("The resolved story must stay inside the repository")

    assert config.test_folder is not None
    story = parse_story_file(story_path)
    if any(
        path_is_within(path, config.test_folder)
        for path, _ in listed_file_bullets(story_path.read_text(encoding="utf-8"))
    ):
        inputs = dict(story_slug=story.slug, story_kind="test", scenario_path="", scenario_name="")
    elif (regression := story.regression_test) is not None and regression.kind == "scenario":
        inputs = dict(
            story_slug=story.slug,
            story_kind="code",
            scenario_path=regression.path,
            scenario_name=regression.name,
        )
    else:
        return {}

    if rendered_lane != config.runway_suite_lane:
        raise BindingConfigError(
            "RUNWAY_SUITE_LANE differs from the materialized pin; rerender it"
        )
    return inputs


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Select the story inputs for the PR suite")
    parser.add_argument("--repo-root", type=Path, default=Path("."))
    parser.add_argument("--stories-dir", default=DEFAULT_STORIES_DIR)
    parser.add_argument("--pr-title", default="")
    args = parser.parse_args(argv)
    try:
        inputs = select_pr_suite(
            args.repo_root,
            args.stories_dir,
            args.pr_title,
            rendered_lane=os.environ.get("RENDERED_RUNWAY_SUITE_LANE", ""),
        )
        if output := os.environ.get("GITHUB_OUTPUT"):
            with Path(output).open("a", encoding="utf-8") as stream:
                print(f"selection={json.dumps(inputs) if inputs else ''}", file=stream)
        else:
            print(json.dumps(inputs))
    except (OSError, ValueError, yaml.YAMLError) as exc:
        print(f"PR suite selector: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
