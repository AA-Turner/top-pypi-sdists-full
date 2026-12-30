"""Read the evidence for a regression declaration without running the regression."""

from __future__ import annotations

import ast
import re
import subprocess
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

import frontmatter
import yaml

from methodology_framework.build_playbook import TestStoryConfig, extract_test_story_config
from methodology_framework.check_story_lint import BINDINGS_PATH, listed_file_bullets
from methodology_framework.check_test_folder_pr import _changes, _feature_removal, _git
from methodology_framework.post_exec_gate import post_exec_block
from methodology_framework.pr_story_guard import path_is_within, resolve_pr_story
from methodology_framework.pr_suite_selector import STORY_PR_TEST_SUITE_CHECK_NAME
from methodology_framework.story_discovery import get_all_story_files
from methodology_framework.story_model import RegressionTest, StoryMeta
from methodology_framework.story_parser import parse_story_file

_SCENARIO = re.compile(r"^(?:Scenario(?: Outline| Template)?|Example):\s*(.*)$")
_SCOPE = re.compile(r"^(Feature|Business Need|Ability|Rule):")
_YAML_STRING = "tag:yaml.org,2002:str"
_READ_ERRORS = (OSError, ValueError, yaml.YAMLError, subprocess.CalledProcessError)


@dataclass(frozen=True)
class Decision:
    notices: tuple[str, ...] = ()
    unmet: tuple[str, ...] = ()


def _read_blob(root: Path, ref: str, path: str) -> str | None:
    if not path_is_within(path, "."):
        raise ValueError(f"Not a repository-relative path: {path!r}")
    normalized = Path(path).as_posix()
    tree = _git(root, "--literal-pathspecs", "ls-tree", "-z", ref, "--", normalized)
    for entry in tree.split(b"\0"):
        metadata, _, name = entry.partition(b"\t")
        if not name or name.decode("utf-8", errors="surrogateescape") != normalized:
            continue
        mode, _, oid = metadata.split()
        if mode in (b"100644", b"100755"):
            return _git(root, "cat-file", "blob", oid.decode("ascii")).decode("utf-8")
        raise ValueError(f"Not a regular file in the PR tree: {path!r}")
    return None


def _mapping_field(node: yaml.Node | None, key: str) -> yaml.Node | None:
    if not isinstance(node, yaml.MappingNode) or node.tag != "tag:yaml.org,2002:map":
        return None
    matches = [
        value
        for k, value in node.value
        if isinstance(k, yaml.ScalarNode) and k.tag == _YAML_STRING and k.value == key
    ]
    return matches[0] if len(matches) == 1 else None


def _recorded_runs(content: str) -> set[str]:
    block = post_exec_block(content)
    try:
        notes = yaml.compose(block, Loader=yaml.SafeLoader) if block else None
    except yaml.YAMLError:
        return set()
    evidence = _mapping_field(notes, "regression_evidence")
    return {
        name
        for name in ("base_run", "passing_run")
        if isinstance(run := _mapping_field(evidence, name), yaml.ScalarNode)
        and run.tag == _YAML_STRING
        and run.value.strip()
    }


def _unit_present(text: str, regression: RegressionTest) -> bool:
    name = re.escape(regression.name)
    suffix = Path(regression.path).suffix
    if suffix == ".py":
        try:
            return any(
                isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
                and node.name == regression.name
                for node in ast.walk(ast.parse(text))
            )
        except SyntaxError:
            return False
    if suffix in (".js", ".jsx", ".mjs", ".cjs", ".ts", ".tsx", ".mts", ".cts"):
        pattern = rf"""^\s*(?:it|test)(?:\.only)?\(\s*(['"`]){name}\1\s*,"""
    elif suffix == ".go":
        pattern = rf"^\s*func\s+{name}\s*\("
    elif suffix == ".rs":
        pattern = rf"^\s*(?:async\s+)?fn\s+{name}\s*\("
    elif suffix in (".cs", ".java", ".kt", ".swift"):
        pattern = rf"^\s*(?:\w+\s+)*(?:void|fun|func|Task)\s+{name}\s*\("
    else:
        return False
    return re.search(pattern, text, re.MULTILINE) is not None


def _scenario_present(text: str, name: str) -> bool:
    tags: set[str] = set()
    feature_tags: set[str] = set()
    rule_tags: set[str] = set()
    matches: list[bool] = []
    docstring = ""
    for raw in text.splitlines():
        line = raw.strip()
        if docstring:
            if line == docstring:
                docstring = ""
            continue
        if not line or line.startswith("#"):
            continue
        if line.startswith(('"""', "```")):
            docstring = line[:3]
        elif line.startswith("@"):
            tags.update(line.split())
            continue
        elif scope := _SCOPE.match(line):
            if scope[1] == "Rule":
                rule_tags = tags
            else:
                feature_tags, rule_tags = tags, set()
        elif (scenario := _SCENARIO.fullmatch(line)) and scenario[1] == name:
            matches.append("@blocked" not in tags | feature_tags | rule_tags)
        tags = set()
    return matches == [True]


def _test_story_paths(content: str, folder: str) -> list[str]:
    return [p for p, _ in listed_file_bullets(content) if path_is_within(p, folder)]


def _scenario_base_run(
    root: Path,
    stories_root: Path,
    head: str,
    merge_base: str,
    story: StoryMeta,
    regression: RegressionTest,
    folder: str,
    own_runs: set[str],
    unchanged_test_folder: bool,
) -> str | None:
    candidates: list[str] = []
    unresolved: list[str] = []
    has_test_story = False
    if story.depends_on:
        files = get_all_story_files(stories_root)
        for slug in story.depends_on:
            matches = [path for path in files if path.stem == slug]
            if len(matches) != 1:
                unresolved.append(slug)
                continue
            dep_path = matches[0]
            if (dep := _read_blob(root, head, dep_path.relative_to(root).as_posix())) is None:
                unresolved.append(slug)
                continue
            if paths := _test_story_paths(dep, folder):
                has_test_story = True
                if any(path_is_within(regression.path, path) for path in paths):
                    candidates.append(dep)
    if has_test_story:
        if len(candidates) != 1:
            return "regression_evidence.base_run: cannot identify one test-story dependency"
        if "base_run" not in _recorded_runs(candidates[0]):
            return "regression_evidence.base_run: missing or invalid in the test-story dependency"
    elif unresolved:
        return f"regression_evidence.base_run: cannot resolve dependency {unresolved[0]!r}"
    else:
        before = _read_blob(root, merge_base, regression.path)
        if before is None or not _scenario_present(before, regression.name):
            return "regression_evidence.base_run: no test story or runnable scenario at base"
        if not unchanged_test_folder or "base_run" not in own_runs:
            return (
                "regression_evidence.base_run: need code-story evidence and no test-folder edits"
            )
    return None


def evaluate_evidence(
    repo_root: Path,
    stories_dir: str,
    base_ref: str,
    head_ref: str,
    pr_title: str,
    read_suite_result: Callable[[str, str], str | None],
) -> Decision:
    """Evaluate the PR with its head checked out for shared story resolution."""
    root = repo_root.resolve()
    stories_root = root / stories_dir
    if not path_is_within(stories_dir, ".") or not stories_root.resolve().is_relative_to(root):
        raise ValueError("stories_dir must be a repository-relative directory")
    story_path = resolve_pr_story(pr_title, stories_root)
    if story_path is None:
        return Decision(("No active implementation story resolved from the PR title.",))
    if not story_path.resolve().is_relative_to(root):
        raise ValueError("The resolved story must stay inside the repository")
    head = (
        _git(root, "rev-parse", "--verify", "--end-of-options", f"{head_ref}^{{commit}}")
        .decode("ascii")
        .strip()
    )
    content = _read_blob(root, head, story_path.relative_to(root).as_posix())
    if content is None or content != story_path.read_bytes().decode("utf-8"):
        raise ValueError("The resolved story is not a regular, unchanged file in the PR head")
    if "regression_test" not in frontmatter.loads(content).metadata:
        return Decision(("The resolved story has no regression_test declaration.",))
    story = parse_story_file(story_path)
    regression = story.regression_test
    if regression is None:
        return Decision(unmet=("regression_test: empty declaration",))

    unmet: list[str] = []
    notices: list[str] = []
    try:
        bindings = _read_blob(root, head, BINDINGS_PATH.as_posix())
        config = (
            TestStoryConfig("off") if bindings is None else extract_test_story_config(bindings)
        )
    except _READ_ERRORS as exc:
        config = None
        unmet.append(f"Test-story mode could not be evaluated: {exc}")
    enabled = config is not None and config.mode != "off"
    if regression.kind == "scenario" and not enabled:
        if config is not None:
            notices.append("Scenario regression checks are off.")
        return Decision(tuple(notices), tuple(unmet))

    runs = _recorded_runs(content)
    for field in ("base_run", "passing_run") if regression.kind == "unit" else ("passing_run",):
        if field not in runs:
            unmet.append(f"regression_evidence.{field}: missing or invalid in {story.slug!r}")
    try:
        test = _read_blob(root, head, regression.path)
    except _READ_ERRORS:
        test = None
    if regression.kind == "unit" and (test is None or not _unit_present(test, regression)):
        unmet.append(
            f"Unit test {regression.name!r} not found at {regression.path!r} in the PR tree."
        )
    if regression.kind == "scenario" and (
        test is None or not _scenario_present(test, regression.name)
    ):
        unmet.append(
            f"Scenario {regression.name!r} at {regression.path!r} "
            "is missing, ambiguous or blocked."
        )

    if config is not None and config.mode != "off":
        folder = config.test_folder
        assert folder is not None
        base = None
        inside = None
        try:
            base = _git(root, "merge-base", "--", base_ref, head).decode("ascii").strip()
            inside = [
                change
                for change in _changes(root, base, head)
                if any(path_is_within(path, folder) for path in change.paths)
            ]
            if not _test_story_paths(content, folder):
                allowed = (
                    len(inside) == 1
                    and regression.kind == "scenario"
                    and inside[0].paths == (Path(regression.path).as_posix(),)
                    and regression.path.endswith(".feature")
                    and _feature_removal(root, inside[0], regression.name, story.slug)
                )
                if inside and not allowed:
                    paths = sorted({path for change in inside for path in change.paths})
                    unmet.append(f"Test-folder edits outside Exception A: {paths!r}")
        except _READ_ERRORS:
            unmet.append("Exception A: could not evaluate the test-folder diff.")
        if regression.kind == "scenario":
            try:
                finding = (
                    _scenario_base_run(
                        root,
                        stories_root,
                        head,
                        base,
                        story,
                        regression,
                        folder,
                        runs,
                        inside == [],
                    )
                    if base is not None
                    else "regression_evidence.base_run: could not resolve the PR merge base."
                )
            except _READ_ERRORS:
                finding = "regression_evidence.base_run: could not read the base or dependency."
            if finding:
                unmet.append(finding)
        if config.mode == "rules":
            notices.append("Suite result not required in rules mode.")
        else:
            name = STORY_PR_TEST_SUITE_CHECK_NAME
            result = read_suite_result(name, head)
            if result != "success":
                unmet.append(
                    f"{name}: expected success, found {result or 'no evaluable result'!r}."
                )
    return Decision(tuple(notices), tuple(unmet))
