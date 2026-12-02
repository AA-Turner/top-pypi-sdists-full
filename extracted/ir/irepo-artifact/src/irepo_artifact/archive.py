"""Select and copy files from a downloaded archive without materializing links."""
from __future__ import annotations

import gzip
from collections import deque
from dataclasses import dataclass, field
from pathlib import Path
import re
import shutil
import tarfile
import zlib

from .errors import DownloadError
from .layout import relative_path, select_files
from .tar_reader import ArchiveBudget, ArchiveLimitExceeded, open_archive

MAX_LINK_HOPS = 40


class ArchiveSelectionUnavailable(DownloadError):
    """The archive cannot reliably supply a listing or the selected files."""


def _canonical_member_name(member: tarfile.TarInfo) -> str:
    name = member.name.rstrip('/') if member.isdir() else member.name
    while name.startswith('./'):
        name = name[2:]
    if member.isdir() and name in ('', '.'):
        return ''
    return relative_path(name, ArchiveSelectionUnavailable)


def _safe_link_target(member: tarfile.TarInfo) -> str:
    link = member.linkname
    if (not link or link.startswith('/') or '\\' in link or '\x00' in link
            or re.match(r'^[A-Za-z]:', link)):
        raise ArchiveSelectionUnavailable('archive link has an unsafe target')
    return link


@dataclass
class _ArchiveIndex:
    """Index files and directories for manifest selection."""

    budget: ArchiveBudget
    members_by_path: dict[str, list[tarfile.TarInfo]] = field(default_factory=dict)
    directory_paths: set[str] = field(default_factory=set)

    def add(self, member: tarfile.TarInfo) -> None:
        name = _canonical_member_name(member)
        if not name:
            return
        self.members_by_path.setdefault(name, []).append(member)
        if member.isdir():
            self._add_directory(name)
        elif member.isfile() or member.issym() or member.islnk():
            parent = ''
            for part in name.split('/')[:-1]:
                parent = parent + '/' + part if parent else part
                self._add_directory(parent)

    def _add_directory(self, name: str) -> None:
        if name not in self.directory_paths:
            self.budget.add_index_path(name)
            self.directory_paths.add(name)

    def resolve_file(self, name: str) -> tarfile.TarInfo:
        pending = deque(name.split('/'))
        resolved: list[str] = []
        link_hops = 0
        # Resolve each component before ".." so an intermediate link cannot
        # change the target or hide an escape from the archive.
        while pending:
            part = pending.popleft()
            if part in ('', '.'):
                continue
            if part == '..':
                if not resolved:
                    raise ArchiveSelectionUnavailable('archive link escapes archive')
                resolved.pop()
                continue
            prefix = '/'.join([*resolved, part])
            relative_path(prefix, ArchiveSelectionUnavailable)
            entries = self.members_by_path.get(prefix, [])
            if len(entries) > 1:
                raise ArchiveSelectionUnavailable('ambiguous archive link target')
            if not entries:
                if prefix not in self.directory_paths or not pending:
                    raise ArchiveSelectionUnavailable('archive link target missing')
                resolved.append(part)
                continue
            member = entries[0]
            if member.issym() or member.islnk():
                target = _safe_link_target(member)
                link_hops += 1
                if link_hops > MAX_LINK_HOPS:
                    raise ArchiveSelectionUnavailable('archive link cycle or chain too long')
                if member.islnk():
                    resolved = []
                pending.extendleft(reversed(target.split('/')))
                continue
            if pending:
                if not member.isdir():
                    raise ArchiveSelectionUnavailable('archive link parent is not a directory')
                resolved.append(part)
            elif member.isfile():
                return member
            else:
                raise ArchiveSelectionUnavailable('archive link target is not a file')
        raise ArchiveSelectionUnavailable('archive link target is not a file')

    def select(self, includes: list[str], excludes: list[str], *,
               ap_export: bool) -> tuple[list[dict], list[tuple[str, str]]]:
        # The exported listing retains a dict per entry alongside the tar index.
        self.budget.add_metadata(192 * (len(self.directory_paths) + len(self.members_by_path)))
        rows = [{'path': path, 'type': 'dir'} for path in self.directory_paths]
        for path, entries in self.members_by_path.items():
            if path in self.directory_paths:
                if not all(entry.isdir() for entry in entries):
                    raise ArchiveSelectionUnavailable('archive writes through a non-directory member')
                continue
            if len(entries) != 1:
                raise ArchiveSelectionUnavailable('ambiguous archive member')
            member = entries[0]
            if member.isfile() or member.issym() or member.islnk():
                # A partial listing could turn a selected alias into an empty
                # successful export. Fall back if any link cannot be represented.
                content = self.resolve_file(path)
                rows.append({'path': path, 'type': 'file', 'size': content.size})
        rows.sort(key=lambda row: row['path'])
        return rows, select_files(rows, includes, excludes, ap_export=ap_export)


def _copy_selected_files(tar: tarfile.TarFile, members: list[tuple[tarfile.TarInfo, str]],
                         directory: Path) -> None:
    # Read in archive order after the index scan, so backward seeks do not
    # re-inflate the gzip stream once per file. Aliases copy an existing output.
    copied: dict[tarfile.TarInfo, Path] = {}
    for member, logical in sorted(members, key=lambda item: item[0].offset_data):
        destination = directory / logical
        destination.parent.mkdir(parents=True, exist_ok=True)
        if member in copied:
            shutil.copyfile(copied[member], destination)
            continue
        source = tar.extractfile(member)
        if source is None:
            raise ArchiveSelectionUnavailable('selected archive member has no content')
        with source, destination.open('wb') as output:
            shutil.copyfileobj(source, output)
        copied[member] = destination


def extract_selected(archive: Path, directory: Path, includes: list[str], excludes: list[str], *,
                     ap_export: bool = False) -> tuple[list[dict], list[tuple[str, str]]]:
    """Index once, select from the local listing, and copy only matching file content."""
    try:
        budget = ArchiveBudget()
        with open_archive(archive, budget) as (tar, members):
            index = _ArchiveIndex(budget)
            for member in members:
                index.add(member)
            rows, selected = index.select(includes, excludes, ap_export=ap_export)
            selected_members = [(index.resolve_file(raw), relative_path(logical, DownloadError))
                                for raw, logical in selected]
            _copy_selected_files(tar, selected_members, directory)
            return rows, selected
    except (tarfile.TarError, gzip.BadGzipFile, EOFError, zlib.error, ValueError,
            IndexError, RecursionError, ArchiveLimitExceeded):
        raise ArchiveSelectionUnavailable('cannot read selected archive content') from None
