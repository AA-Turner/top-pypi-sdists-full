"""RepositoryDiff: one repository's change since a commit, less the files that may not be sent (agent feedback D62)."""

from __future__ import annotations

import hashlib
import os
import re
import time
from collections.abc import Iterable
from dataclasses import dataclass, field, replace
from typing import Any

from probe.generated.units import BYTES_PER_MIB

from .....generated.code_state import MAX_CODE_DIFF_BYTES, MAX_FILE_BYTES, OVER_1_MIB
from ....held_files import CodeHolds, FileHolds, HeldFile, HoldCause, is_block_policy_on, make_path_hold, mask_path
from ..code import _printable
from .changed_file import (
    ADDED,
    DELETED,
    MAX_LARGE_TEXT_BYTES,
    MODIFIED,
    RENAMED,
    ChangedFile,
    LargeFileBudget,
    is_binary,
    is_binary_file,
    is_near_size,
)
from .file_rules import NOT_SAVED_WORDS, FileRules
from .launch_tree import LaunchTree
from .patch import ALIKE, MAX_PATCH_BYTES, FileChange, PackedDiff, PatchSection, build_section, build_sections, list_changes, pack_diff
from .patch_scan import PatchScanner
from .repository import GitUnreadable, RepositoryReader

#: Past this many bytes of changed files no patch is made at all: packing it would hold the run's start.
MAX_CHANGED_BYTES = 200 * BYTES_PER_MIB
_STATUSES = {"R": RENAMED}
_NO_OID = re.compile(r"^0+$")


@dataclass
class RepositoryDiff:
    """``packed`` None: nothing changed, or ``too_large`` says why it is not stored."""

    #: The git tree that the commit plus the diff gives; what a restore checks itself against.
    tree_id: str
    packed: PackedDiff | None = None
    changed_files: list[ChangedFile] = field(default_factory=list)
    #: Files held back as possible keys, and those let through (the snapshot row's `skipped` and `allowed`).
    held: list[dict[str, Any]] = field(default_factory=list)
    allowed: list[dict[str, Any]] = field(default_factory=list)
    #: The upload's `meta.kept`, when a file a check found is in the patch.
    kept: dict[str, Any] | None = None
    too_large: str | None = None


class DiffBuilder:
    """The diff from ``base`` to the launch tree, in two steps. `build`: every file up to 1 MB, all others named `over
    1 MB`. `finish`: the patches of the large text files git tracks, once nothing else needs the time, then the packing. A
    file that may not be sent keeps its version at ``base``."""

    def __init__(
        self, reader: RepositoryReader, tree: LaunchTree, rules: FileRules, base: str, scanner: PatchScanner,
        holds: FileHolds, budget: LargeFileBudget,
    ) -> None:  # fmt: skip
        self.reader, self.tree, self.rules, self.base, self.scanner = reader, tree, rules, base, scanner
        self.budget = budget
        self.holds = CodeHolds(rules.allow_list, holds)
        self.out = RepositoryDiff(tree.oid)
        #: Path -> why its change is not in the patch.
        self.left_out: dict[str, str] = {path: file.not_saved or "" for path, file in tree.left_out.items()}
        self.changes = list_changes(reader, base, tree.oid)
        self.sizes = reader.read_sizes({oid for change in self.changes for oid in change.file_oids})
        self._sections: list[PatchSection] = []
        #: Not in the patch for their size alone.
        self._over_size: dict[str, FileChange] = {}
        self._binary: set[str] = set()

    def build(self) -> RepositoryDiff:
        for change in self.changes:
            self._check_name_and_size(change)
        kept = [change for change in self.changes if change.path not in self.left_out]
        size = sum(self._get_size(change) for change in kept)
        if size > MAX_CHANGED_BYTES:
            self.out.too_large = f"{size // BYTES_PER_MIB} MB of changed files, over {MAX_CHANGED_BYTES // BYTES_PER_MIB} MB"
        else:
            self._build_patch()
        self._list_results()
        return self.out

    def finish(self) -> None:
        """Whatever goes wrong here costs only the large files."""
        if self.out.too_large:
            return
        small, changes, left_out, tree_id = self._sections, self.changes, dict(self.left_out), self.out.tree_id
        sections = self._add_large_sections(small)
        if sections:
            self._pack(sections)
        if self.out.too_large or not sections:
            # As before the large files, but for what the key scan said of them.
            self.changes, self.left_out = changes, {path: self.left_out.get(path) or why for path, why in left_out.items()}
            self.out.tree_id, self.out.too_large = tree_id, None
            self._pack(small)
        self._list_results()

    def _add_large_sections(self, small: list[PatchSection]) -> list[PatchSection]:
        """``small`` and the large files' sections, the saved tree made for both; none when no large file may be sent."""
        large = self._build_large_sections()
        self._leave_out_clashes()
        large = [section for section in large if section.change.path not in self.left_out]
        if not large:
            return []
        try:
            self.out.tree_id = self._write_saved_tree()
        except GitUnreadable:
            return []
        # The old name's deletion is in the move.
        moved = {change.old_path for change in self.changes if change.old_path is not None}
        kept = [section for section in small if section.change.status != "D" or section.change.path not in moved]
        return sorted([*kept, *large], key=lambda section: os.fsencode(section.change.path))

    def _list_results(self) -> None:
        self.out.changed_files = self._list_changed_files()
        self.out.held, self.out.allowed = self.holds.held, self.holds.allowed
        self.out.kept = self.holds.build_kept_meta() if self.out.packed is not None else None

    def _get_size(self, change: FileChange) -> int:
        """The larger of the two versions: a patch can hold either. A new name or mode alone holds none, but the opt-in
        policy reads the file all the same (`PatchScanner`)."""
        if change.old_oid == change.new_oid and not is_block_policy_on():
            return 0
        return max((self.sizes.get(oid, 0) for oid in change.file_oids), default=0)

    def _build_large_sections(self) -> list[PatchSection]:
        """The sections that may be sent, their files no longer left out."""
        sections = []
        try:
            waiting = self._choose_large_texts()
        except GitUnreadable:
            return []
        for n_done, change in enumerate(waiting):
            with self.budget.take_time(len(waiting) - n_done) as seconds:
                section = self._build_large_section(change, time.monotonic() + seconds)
            if section is not None:
                sections.append(section)
        # What turned out binary is free again, for the repositories inside this one.
        self.budget.choose({change.path: self._get_size(change) for change in waiting if change.path not in self._binary})
        return sections

    def _choose_large_texts(self) -> list[FileChange]:
        """The edited ones, then the moved, the smallest first. A guess from the file as it is now puts binary ones last:
        reading every changed checkpoint to know would take the start."""
        moved = self._find_moves()
        edited = {path: change for path, change in self._over_size.items()
                  if not change.is_new_file and change.new_file_oid is not None} | moved  # fmt: skip
        marked = self.reader.list_marked_binary(edited)
        sizes = {path: self._get_size(change) for path, change in edited.items() if path not in marked}
        full_paths = {path: os.path.join(self.reader.paths.root, path) for path in sizes}
        guessed = frozenset(path for path, full in full_paths.items() if os.path.isfile(full) and is_binary_file(full))
        return [edited[path] for path in self.budget.choose(sizes, guessed, moved)]

    def _find_moves(self) -> dict[str, FileChange]:
        """The new large files that are a tracked one under another name, by the new one. What was edited since counts for
        less than half (`ALIKE`)."""
        gone = {change.path: change for change in self.changes if change.status == "D" and change.file_oids
                and self.left_out.get(change.path, OVER_1_MIB) == OVER_1_MIB}  # fmt: skip
        new = {path: change for path, change in self._over_size.items()
               if change.is_new_file and self._get_size(change) <= MAX_LARGE_TEXT_BYTES
               and any(is_near_size(self._get_size(change), self._get_size(old)) for old in gone.values())}  # fmt: skip
        if not new:
            return {}
        old = [path for path, change in gone.items() if any(is_near_size(self._get_size(change), self._get_size(it)) for it in new.values())]
        try:
            with self.budget.take_time(2) as seconds:
                found = list_changes(self.reader, self.base, self.tree.oid, paths=(*old, *new), timeout=seconds, renames=ALIKE)
        except GitUnreadable:
            return {}
        return {change.path: change for change in found if change.old_path in gone and change.path in new}

    def _build_large_section(self, change: FileChange, deadline: float) -> PatchSection | None:
        """None: it stays `over 1 MiB`, or is held. A binary file, a patch over 1 MB, one git or the key scan has no time for."""
        try:
            blobs = self.reader.read_blobs(change.file_oids, timeout=deadline - time.monotonic())
            if any(is_binary(raw) for raw in blobs.values()):
                self._binary.add(change.path)
                return None
            section = build_section(self.reader, self.base, self.tree.oid, change, timeout=deadline - time.monotonic())
            if section.is_binary or len(section.data) > MAX_FILE_BYTES:
                return None
            found = self.scanner.scan(section, timeout=deadline - time.monotonic())
            if found is not None and found.cause is HoldCause.SCAN_TIME:
                return None
            del self.left_out[change.path]
            if found is not None and self._should_hold(change, found, is_large_text=True):
                return None
            if change.old_path is not None:
                self.left_out.pop(change.old_path, None)
                self.changes = [other for other in self.changes if other.path not in change.paths] + [change]
            return section
        except GitUnreadable:
            self.left_out.setdefault(change.path, OVER_1_MIB)
            return None

    def _check_name_and_size(self, change: FileChange) -> None:
        if not change.file_oids:
            return
        for path in change.paths:
            is_tracked = path not in self.tree.new_paths
            is_key_file = self.rules.is_name_held(path, is_tracked=is_tracked)
            if is_key_file and change.new_file_oid is None:
                self.rules.mark_in_removed(path)
            if is_key_file and change.new_file_oid is None and not self.holds.is_keeping:
                self.left_out.setdefault(change.path, NOT_SAVED_WORDS["secret"])  # as `_should_hold`: never a hold
                continue
            reason = self.rules.find_stop(
                path, is_tracked=is_tracked, now_at=change.path, is_in_removed=self._has_other_old_bytes(change)
            )
            if reason is not None:
                self.left_out.setdefault(change.path, NOT_SAVED_WORDS.get(reason, reason))
            elif path in self.left_out:
                self.left_out.setdefault(change.path, self.left_out[path])
            elif is_key_file:
                self._should_hold(change, HeldFile(mask_path(change.path), HoldCause.NAME))
        if change.path not in self.left_out:  # the patch names it, and a server cannot hide a name inside the patch
            found = make_path_hold(change.path, checked="\n".join(change.paths))
            if found is not None:
                self._should_hold(change, found)
        if self._get_size(change) > MAX_FILE_BYTES and change.path not in self.left_out:
            self.left_out[change.path] = OVER_1_MIB
            self._over_size[change.path] = change

    def _should_hold(self, change: FileChange, found: HeldFile, *, is_large_text: bool = False) -> bool:
        """Whether ``found`` keeps this change out of the patch."""
        if change.new_file_oid is None and not self.holds.is_keeping:
            is_held = True  # a deletion is recorded by name; nothing of the file is missing from the record
        else:
            # What a later `allow-file` checks its file against. One held by its name is not read; one over the size
            # limit goes nowhere.
            is_read = found.cause is not HoldCause.NAME and (is_large_text or self.sizes.get(change.new_oid, 0) <= MAX_FILE_BYTES)
            sha256 = self._read_sha256(change) if is_read else None
            # Only a scan of the content says which lines: any other cause is as much the old version's. A hit there also
            # ends the scan before the opt-in policy is asked of the old version.
            is_told_apart = found.cause is HoldCause.CONTENT and not is_block_policy_on()
            is_in_removed = found.is_in_removed if is_told_apart else self._has_other_old_bytes(change)
            is_held = self.holds.should_hold(
                replace(found, sha256=sha256, size=self.sizes.get(change.new_oid), is_in_removed=is_in_removed), change.path,
                read_sha256=lambda: sha256 or self._read_sha256(change), is_tracked=change.path not in self.tree.new_paths,
            )  # fmt: skip
        if is_held:
            self.left_out.setdefault(change.path, NOT_SAVED_WORDS.get(found.reason, found.reason))
        return is_held

    @staticmethod
    def _has_other_old_bytes(change: FileChange) -> bool:
        return change.old_file_oid not in (None, change.new_oid)

    def _read_sha256(self, change: FileChange) -> str | None:
        if change.new_file_oid is None:
            return None
        return hashlib.sha256(self.reader.read_blobs([change.new_oid])[change.new_oid]).hexdigest()

    def _build_patch(self) -> None:
        """Until every section left passes the scan. Taking a file out can change its neighbour's section (a move whose
        other half was held), so a section not seen before is scanned before it is sent."""
        scanned: set[bytes] = set()
        while True:
            self._leave_out_clashes()
            self.out.tree_id = self._write_saved_tree()
            sections = build_sections(self.reader, self.base, self.out.tree_id)
            new = [section for section in sections if section.data not in scanned]
            scanned |= {section.data for section in new}
            held = [section for section in new if not self._is_sendable(section)]
            if not held:
                break
        self._sections = sections

    def _pack(self, sections: list[PatchSection]) -> None:
        if not sections:
            return
        size = sum(len(section.data) for section in sections)
        if size > MAX_PATCH_BYTES:
            self.out.too_large = f"{size // BYTES_PER_MIB} MB of changes, over {MAX_PATCH_BYTES // BYTES_PER_MIB} MB"
            return
        packed = pack_diff(sections)
        if len(packed.data) > MAX_CODE_DIFF_BYTES:
            limit = MAX_CODE_DIFF_BYTES // BYTES_PER_MIB
            self.out.too_large = f"{len(packed.data) / BYTES_PER_MIB:.0f} MB, over {limit} MB"
        else:
            self.out.packed = packed

    def _is_sendable(self, section: PatchSection) -> bool:
        found = self.scanner.scan(section)
        return found is None or not self._should_hold(section.change, found)

    def _leave_out_clashes(self) -> None:
        """A file left out comes back in the saved tree at its committed version. Where a folder took its place (or it
        was in a folder a file replaced), both cannot be there: what took the place is left out too, by name."""
        while True:
            back = {change.old_path or change.path for change in self.changes
                    if change.path in self.left_out and not _NO_OID.match(change.old_oid)}  # fmt: skip
            above_back = {folder for path in back for folder in _list_folders_above(path)}
            clashing = [
                change.path for change in self.changes if change.path not in self.left_out and change.status != "D"
                and (change.path in above_back or not back.isdisjoint(_list_folders_above(change.path)))
            ]  # fmt: skip
            if not back or not clashing:
                return
            self.left_out |= dict.fromkeys(clashing, "it replaces a file that was not saved")

    def _write_saved_tree(self) -> str:
        """The launch tree with every left-out file back at its committed version."""
        undone = [change for change in self.changes if change.path in self.left_out]
        if not undone:
            return self.tree.oid
        self.reader.run("read-tree", self.tree.oid)
        lines = []
        for change in undone:
            lines += [f"0 {'0' * len(change.new_oid)}\t{path}\0" for path in change.paths[-1:]]
            if not _NO_OID.match(change.old_oid):
                lines.append(f"{change.old_mode} {change.old_oid}\t{change.old_path or change.path}\0")
        stdin = "".join(lines).encode("utf-8", "surrogateescape")
        self.reader.run("update-index", "--replace", "-z", "--index-info", stdin=stdin)
        return self.reader.run("write-tree", "--missing-ok").decode().strip()

    def _list_changed_files(self) -> list[ChangedFile]:
        listed = {path: replace(file, path=_printable(path)) for path, file in self.tree.left_out.items()}
        for change in self.changes:
            if change.path in listed or not change.file_oids:
                continue
            is_deleted = change.new_file_oid is None
            on_disk = self.tree.large.get(change.path) if change.path in self.left_out else None
            listed[change.path] = ChangedFile(
                path=_printable(change.path),
                status=DELETED if is_deleted else ADDED if change.is_new_file else _STATUSES.get(change.status, MODIFIED),
                old_path=_printable(change.old_path) if change.old_path is not None else None,
                size_bytes=self.sizes.get(change.old_oid if is_deleted else change.new_oid),
                modified_at=on_disk.modified_at if on_disk is not None else None,
                # A restore deletes a file listed as deleted, in the patch or not.
                not_saved=None if is_deleted else self.left_out.get(change.path),
                is_deleted_by_name=is_deleted and change.path in self.left_out,
            )
        return sorted(listed.values(), key=lambda file: file.path)


def _list_folders_above(path: str) -> list[str]:
    parts = path.split("/")
    return ["/".join(parts[:count]) for count in range(1, len(parts))]


def mark_folder(entries: Iterable[dict[str, Any]], folder: str) -> list[dict[str, Any]]:
    """A submodule's entries, with paths from the outer repository's root."""
    return [{**entry, "path": f"{folder}/{entry['path']}"} for entry in entries]
