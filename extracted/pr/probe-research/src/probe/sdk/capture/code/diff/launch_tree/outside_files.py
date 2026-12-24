"""New files outside the launch folder: whose they are nobody says, so they are named and never saved (D73)."""

from __future__ import annotations

import os
from typing import Any

from ..changed_file import ADDED, MAX_NAMED_ALIKE, OUTSIDE_FOLDER, ChangedFile, describe_file_on_disk
from ..file_rules import SECRET, FileRules
from ..repository import GitUnreadable, RepositoryReader
from .file_kinds import CODE_SUFFIXES, is_program
from .launch_tree import LaunchTree
from .made_files import is_generated_file

#: Looking for them may not hold the run's start.
_LIST_SECONDS = 2.0
_LIST_NEW = ("ls-files", "-z", "--others", "--exclude-standard")


def list_outside_files(reader: RepositoryReader, tree: LaunchTree, ignore: Any) -> list[ChangedFile]:
    """New files outside the launch folder (D73): named, never saved. The run may import code from there, so that is
    missing; anything else (a config or a notebook: only the command says it is the run's) leaves the state alone, a
    folder of it named once."""
    if tree.new_file_folder == "":
        return []
    rules = FileRules(reader.paths.root, ignore=ignore)  # its own: these files are not in the list of held files
    rules.find_made_folder = tree.made.find_top
    try:
        needed = _list_programs(reader, tree, rules)
        found = reader.list_paths(*_LIST_NEW, "--directory", "--no-empty-directory", timeout=_LIST_SECONDS)
    except GitUnreadable as exc:
        return [ChangedFile(".", ADDED, not_saved=f"new files outside the launch folder were not listed ({exc})")]
    others = [
        ChangedFile(path, ADDED, not_saved=OUTSIDE_FOLDER, is_optional=True) for path in found
        if tree.is_outside(path)
        and rules.find_stop(f"{path}x" if path.endswith("/") else path, is_tracked=False) in (None, SECRET, "non_utf8_name")
    ]  # fmt: skip
    return list({file.path: file for file in [*others, *needed]}.values())


def _list_programs(reader: RepositoryReader, tree: LaunchTree, rules: FileRules) -> list[ChangedFile]:
    """Each new code file outside, however deep."""
    patterns = [f":(icase)*{suffix}" for suffix in CODE_SUFFIXES]
    found = reader.list_paths(*_LIST_NEW, "--", *patterns, timeout=_LIST_SECONDS, is_literal=False)
    paths = [
        path for path in found
        if tree.is_outside(path) and is_program(path) and rules.find_stop(path, is_tracked=False) in (None, SECRET)
    ]  # fmt: skip
    root = reader.paths.root
    named = [
        describe_file_on_disk(root, path, ADDED, OUTSIDE_FOLDER, is_optional=is_generated_file(os.path.join(root, path)))
        for path in paths[:MAX_NAMED_ALIKE]
    ]
    if len(paths) > len(named):
        named.append(ChangedFile(".", ADDED, not_saved=f"{len(paths) - len(named):,} more new files {OUTSIDE_FOLDER}"))
    return named
