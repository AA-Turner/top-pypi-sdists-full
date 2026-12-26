"""Whether runs ran the same code: the commit, and the changes on top of it that were not pushed."""

from __future__ import annotations

from dataclasses import dataclass
from itertools import combinations
from typing import Any

from .compared import ComparedRun

#: File paths listed per run; `changed_file_count` says how many there are.
MAX_CHANGED_FILES = 50


@dataclass(frozen=True)
class RunCode:
    run: str
    repo: str | None
    commit: str | None
    #: Changes on top of `commit` when the run started: uncommitted, or committed and not pushed. None: not recorded.
    has_changes: bool | None
    changed_files: list[str]
    changed_file_count: int
    #: The server's own words when the code is not fully recorded; else None.
    problem: str | None


@dataclass(frozen=True)
class CodeComparison:
    #: None: what is stored cannot say; `reason` has why.
    is_same: bool | None
    reason: str
    runs: list[RunCode]


def compare_code(runs: list[ComparedRun]) -> tuple[CodeComparison, list[str]]:
    """The verdict over every pair of runs, each run's own code, and what was not saved, in words."""
    codes = [_read_code(run) for run in runs]
    verdicts = [_compare_pair(*pair) for pair in combinations(list(zip(codes, map(_get_code, runs))), 2)]
    same, reason = min(verdicts, key=lambda verdict: {False: 0, None: 1, True: 2}[verdict[0]])
    notes = []
    for run in runs:
        left_out = [str(file.get("path")) for file in _list_files(_get_code(run)) if file.get("not_saved")]
        if left_out:
            notes.append(f"{run.label} has changed files that were not saved, so they were not compared: "
                         f"{', '.join(left_out[:10])}{', ...' if len(left_out) > 10 else ''}.")
    return CodeComparison(same, reason, codes), notes


def _get_code(run: ComparedRun) -> dict[str, Any]:
    """The record's own code; an older run holds the same facts on its snapshot."""
    code = run.get_dict("execution_record", "code")
    return code if code.get("base_commit") or code.get("changed_files") else run.get_dict("code_snapshot", "meta") or code


def _list_files(code: dict[str, Any]) -> list[dict[str, Any]]:
    files = code.get("changed_files")
    return [file for file in files if isinstance(file, dict)] if isinstance(files, list) else []


def _read_code(run: ComparedRun) -> RunCode:
    code, linked = _get_code(run), run.get_dict("code")
    state = run.fields.get("code_state")
    state = state if isinstance(state, dict) else {}
    files = [str(file.get("path")) for file in _list_files(code)]
    count = code.get("changed_file_count")
    count = count if isinstance(count, int) else len(files)
    said = (code.get("dirty"), run.get_dict("code_snapshot", "meta").get("dirty"), linked.get("dirty"))
    has_changes: bool | None = next((dirty for dirty in said if dirty is not None), None)
    if count or code.get("diff_sha256") or any(part.get("diff_sha256") for part in _list_submodules(code)):
        has_changes = True
    elif has_changes is None and code.get("tree_id"):
        has_changes = False  # the changes were read, and there were none
    return RunCode(
        run=run.label, repo=linked.get("repo") or code.get("remote"), commit=code.get("base_commit") or linked.get("sha"),
        has_changes=has_changes, changed_files=files[:MAX_CHANGED_FILES], changed_file_count=count,
        problem=str(state.get("text")) if state.get("is_warning") else None,
    )


def _compare_pair(first: tuple[RunCode, dict], second: tuple[RunCode, dict]) -> tuple[bool | None, str]:
    (one, one_code), (two, two_code) = first, second
    pair = f"{one.run} and {two.run}"
    for code in (one, two):
        if not code.commit:
            return None, f"{code.run} has no commit recorded"
    is_same_commit = one.commit == two.commit
    if not one.problem and not two.problem:
        trees = _get_trees(one_code), _get_trees(two_code)
        if None not in trees:
            if trees[0] == trees[1] and any(file.get("not_saved") for code in (one_code, two_code) for file in _list_files(code)):
                return None, f"{pair}: the files that were saved are the same, but some were not saved"
            if trees[0] == trees[1]:
                return True, "the same commit and the same changes" if is_same_commit else "different commits, the same files"
            return False, f"{pair}: {'the same commit, different changes' if is_same_commit else 'different commits'}"
    if not is_same_commit:
        return False, f"{pair}: different commits"
    if one.has_changes is None or two.has_changes is None:
        return None, f"{pair}: the same commit; whether there were changes on top of it is not recorded"
    if one.has_changes != two.has_changes:
        return False, f"{pair}: the same commit, but only one had changes on top of it"
    if not one.has_changes:
        return (None, f"{pair}: {one.problem or two.problem}") if one.problem or two.problem else (True, "the same commit, no changes")
    return None, f"{pair}: the same commit; the changes on top of it were not all saved"


def _get_trees(code: dict[str, Any]) -> tuple[Any, ...] | None:
    """What identifies every file that ran, submodules included; None when one of them is not recorded."""
    parts = [(part.get("path"), part.get("base_commit"), part.get("tree_id")) for part in _list_submodules(code)]
    if not code.get("tree_id") or any(not tree for *_, tree in parts):
        return None
    return (code["tree_id"], *sorted(parts, key=str))


def _list_submodules(code: dict[str, Any]) -> list[dict[str, Any]]:
    parts = code.get("submodules")
    return [part for part in parts if isinstance(part, dict)] if isinstance(parts, list) else []
