"""The files an app names in `[[release.version_files]]`: a path and the text around the version, `{version}` standing for it."""

from __future__ import annotations

import re
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path, PureWindowsPath

from action_platform.core.exception import ConfigError, ReleaseError
from action_platform.core.repo_view import clean

PLACEHOLDER = "{version}"
SEMVER = r"\d+\.\d+\.\d+(?:-\w+(?:[.-]\w+)*)?"


@dataclass(frozen=True)
class DeclaredVersion:
    path: str
    match: str

    @property
    def pattern(self) -> re.Pattern[str]:
        before, after = self.match.split(PLACEHOLDER)

        return re.compile(f"({re.escape(before)})({SEMVER})({re.escape(after)})")

    def found(self, text: str) -> list[str]:
        return [found[2] for found in self.pattern.finditer(text)]

    def bumped(self, text: str, version: str) -> str:
        return self.pattern.sub(lambda found: f"{found[1]}{version}{found[3]}", text)


def parse(spec: object) -> list[DeclaredVersion]:
    """`[[release.version_files]]` as entries; anything it cannot apply is refused."""
    if spec is None:
        return []

    if not isinstance(spec, list):
        raise ConfigError("release.version_files must be a list of path and match")

    return [_entry(item) for item in spec]


def reader(root: Path) -> Callable[[str], str | None]:
    """Read a file of the checkout at `root` as `rewrite` will: None when it is not there, refused when it is a link or not UTF-8."""

    def read(path: str) -> str | None:
        return _text(root, path) if (root / path).exists() else None

    return read


def unbumpable(
    entries: Sequence[DeclaredVersion], read: Callable[[str], str | None]
) -> list[str]:
    """Why each entry that a release could not rewrite cannot be."""
    problems = []

    for entry in entries:
        text = read(entry.path)

        if text is None:
            problems.append(f"{entry.path} is not in the repository")
        elif not entry.found(text):
            problems.append(f"{entry.path} has no match for {entry.match!r}")

    return problems


def require(
    entries: Sequence[DeclaredVersion], read: Callable[[str], str | None]
) -> None:
    problems = unbumpable(entries, read)

    if problems:
        raise ReleaseError(f"release.version_files: {'; '.join(problems)}")


def rewrite(root: Path, entries: Sequence[DeclaredVersion], version: str) -> list[str]:
    """Write `version` in every entry's file under `root`; the paths rewritten."""
    touched: list[str] = []

    for entry in entries:
        text = _text(root, entry.path)
        updated = entry.bumped(text, version)

        if updated != text:
            (root / entry.path).write_text(updated, encoding="utf-8")
            touched.append(entry.path)

    return list(dict.fromkeys(touched))


def _text(root: Path, path: str) -> str:
    file = root / path
    base = root.resolve()
    target = file.resolve()

    if not target.is_relative_to(base) or target != base / path or not file.is_file():
        raise ReleaseError(
            f"release.version_files: {path} is a link or not a file of the repository"
        )

    try:
        return file.read_text(encoding="utf-8")
    except UnicodeDecodeError as e:
        raise ReleaseError(f"release.version_files: {path} is not UTF-8 text") from e


def _entry(item: object) -> DeclaredVersion:
    if not isinstance(item, dict) or set(item) != {"path", "match"}:
        raise ConfigError("each of release.version_files takes path and match only")

    path, match = item["path"], item["match"]

    if not isinstance(path, str) or not isinstance(match, str):
        raise ConfigError("release.version_files path and match must be text")

    if match.count(PLACEHOLDER) != 1 or match == PLACEHOLDER:
        raise ConfigError(
            f"release.version_files match {match!r} must hold {PLACEHOLDER} once, with the text around it"
        )

    return DeclaredVersion(_relative(path), match)


def _relative(path: str) -> str:
    try:
        found = clean(path)
    except ValueError as e:
        raise ConfigError(f"release.version_files: {e}") from e

    anchored = PureWindowsPath(path).anchor or PureWindowsPath(found).anchor

    if not found or anchored or ".git" in found.split("/"):
        raise ConfigError(
            f"release.version_files path {path!r} must name a file of the repository"
        )

    return found
