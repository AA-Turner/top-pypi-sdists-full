"""Semantic versions as values, and the files a project keeps its version in."""

from __future__ import annotations

import os
import re
from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from functools import total_ordering
from pathlib import Path

import tomllib

from action_platform.core.exception import ActionPlatformError
from action_platform.core.release import declared

SEMVER_RE = re.compile(r"^(\d+)\.(\d+)\.(\d+)(?:-([\w.]+))?$")


@total_ordering
@dataclass(frozen=True)
class Version:
    major: int
    minor: int
    patch: int
    pre: str | None = None

    @classmethod
    def parse(cls, text: str) -> Version:
        match = SEMVER_RE.match(text.strip().lstrip("v"))

        if not match:
            raise ActionPlatformError(f"Invalid semver: {text!r}")

        major, minor, patch, pre = match.groups()

        return cls(int(major), int(minor), int(patch), pre)

    @classmethod
    def is_valid(cls, text: str) -> bool:
        return bool(SEMVER_RE.match(text.strip().lstrip("v")))

    def __lt__(self, other: object) -> bool:
        if not isinstance(other, Version):
            return NotImplemented

        return self._precedence() < other._precedence()

    def _precedence(self) -> tuple:
        identifiers = tuple(
            (0, int(part), "") if part.isdigit() else (1, 0, part)
            for part in (self.pre or "").split(".")
            if part
        )

        return (self.major, self.minor, self.patch, self.pre is None, identifiers)

    def __str__(self) -> str:
        base = f"{self.major}.{self.minor}.{self.patch}"

        return f"{base}-{self.pre}" if self.pre else base

    @property
    def stable(self) -> Version:
        return Version(self.major, self.minor, self.patch)

    @property
    def is_prerelease(self) -> bool:
        return self.pre is not None

    def bump(self, level: str) -> Version:
        """`major` / `minor` / `patch`, or an explicit version to jump to."""
        if level == "major":
            return Version(self.major + 1, 0, 0)

        if level == "minor":
            return Version(self.major, self.minor + 1, 0)

        if level == "patch":
            return Version(self.major, self.minor, self.patch + 1)

        return Version.parse(level)

    def next_rc(self, existing_tags: list[str]) -> Version:
        """This stable version plus the next -rc.N not yet tagged."""
        prefix = f"v{self.stable}-rc."
        taken = [
            int(t[len(prefix) :])
            for t in existing_tags
            if t.startswith(prefix) and t[len(prefix) :].isdigit()
        ]

        return Version(
            self.major, self.minor, self.patch, f"rc.{max(taken, default=0) + 1}"
        )


VERSION_PATTERNS = {
    "pyproject.toml": re.compile(r'^(version\s*=\s*")[^"]*(")', re.M),
    "package.json": re.compile(r'^(\s*"version":\s*")[^"]*(")', re.M),
    "Cargo.toml": re.compile(r'^(version\s*=\s*")[^"]*(")', re.M),
    "composer.json": re.compile(r'^(\s*"version":\s*")[^"]*(")', re.M),
    "manifest.json": re.compile(r'^(\s*"version":\s*")[^"]*(")', re.M),
    "pom.xml": re.compile(r"^(  <version>)[^<]*(</version>)", re.M),
}
LOCK_BLOCK = "[[package]]"
LOCK_PACKAGE_RE = re.compile(r'(\nname = "([^"]+)"\nversion = ")([^"]+)(")')
SKIPPED_DIRS = {"target", "node_modules", "vendor"}
INIT_RE = re.compile(r'^(__version__\s*=\s*")[^"]*(")', re.M)

CONSTANT_PATTERNS = {
    "**/*.go": re.compile(r'^(const Version\s*=\s*")[^"]*(")', re.M),
    "src/lib.rs": re.compile(r'^(pub const VERSION: &str\s*=\s*")[^"]*(")', re.M),
    "src/index.ts": re.compile(r'^(export const VERSION\s*=\s*")[^"]*(")', re.M),
    "src/Version.php": re.compile(r"^(\s*public const VERSION\s*=\s*')[^']*(')", re.M),
    "src/main/java/**/Version.java": re.compile(
        r'^(\s*public static final String VERSION\s*=\s*")[^"]*(")', re.M
    ),
    "**/version.rb": re.compile(r'^(\s*VERSION\s*=\s*")[^"]*(")', re.M),
}


class VersionFiles:
    """LAST_VERSION plus every manifest, `__version__` and version constant under one directory."""

    def __init__(
        self,
        root: Path,
        last_version_file: str = "LAST_VERSION",
        repository: Path | None = None,
        extra: Sequence[declared.DeclaredVersion] = (),
    ) -> None:
        """`repository` is the checkout around `root`: a component's Cargo.lock may sit in a directory above it, up to there."""
        self.root = Path(root)
        self.repository = Path(repository) if repository else self.root
        self.last = self.root / last_version_file
        self.extra = extra

    def read(self) -> str:
        return (
            self.last.read_text(encoding="utf-8").strip()
            if self.last.exists()
            else "0.0.0"
        )

    def write(self, version: str) -> None:
        self.last.write_text(f"{version}\n", encoding="utf-8")

    def declared(self) -> tuple[str, str] | None:
        """The version the first manifest under the root declares, with the manifest's name; None when none declares one."""
        for name, pattern in VERSION_PATTERNS.items():
            path = self.root / name

            if not path.is_file():
                continue

            found = pattern.search(path.read_text(errors="replace", encoding="utf-8"))

            if found:
                value = found.group(0)[len(found.group(1)) : -len(found.group(2))]

                if value.strip():
                    return value.strip(), name

        return None

    def sync(self, version: str) -> list[str]:
        """Write `version` everywhere it is declared, Cargo.lock's workspace packages included. Returns the files touched, relative to the root."""
        touched = []

        for name, pattern in VERSION_PATTERNS.items():
            if self._rewrite(self.root / name, pattern, version):
                touched.append(name)

        lock = self._lock() if "Cargo.toml" in touched else None

        if lock and self._relock(lock, version):
            touched.append(Path(os.path.relpath(lock, self.root)).as_posix())

        for init in sorted(self.root.glob("*/__init__.py")):
            if self._rewrite(init, INIT_RE, version):
                touched.append(init.relative_to(self.root).as_posix())

        for glob, pattern in CONSTANT_PATTERNS.items():
            for path in sorted(self.root.glob(glob)):
                if (
                    path.is_dir()
                    or "node_modules" in path.parts
                    or "vendor" in path.parts
                    or any("{{" in part for part in path.parts)
                ):
                    continue

                if self._rewrite(path, pattern, version):
                    touched.append(path.relative_to(self.root).as_posix())

        extra = declared.rewrite(self.root, self.extra, version)

        return list(dict.fromkeys([*touched, *extra]))

    def _lock(self) -> Path | None:
        """The closest Cargo.lock from the root up to the repository."""
        for folder in (self.root, *self.root.parents):
            path = folder / "Cargo.lock"

            if path.is_file():
                return path

            if folder == self.repository:
                break

        return None

    def _relock(self, path: Path, version: str) -> bool:
        """Give the crates that carry `version` the same one in Cargo.lock, as `cargo` would, without running it."""
        names = set(self._crates(version))

        if not names:
            return False

        text = path.read_text(encoding="utf-8")
        blocks = text.split(LOCK_BLOCK)
        bumped = {}

        for index, block in enumerate(blocks):
            found = LOCK_PACKAGE_RE.search(block)

            if found is None or found[2] not in names or "\nsource = " in block:
                continue

            bumped[found[2]] = found[3]
            blocks[index] = LOCK_PACKAGE_RE.sub(rf"\g<1>{version}\g<4>", block, count=1)

        updated = LOCK_BLOCK.join(blocks)

        for name, old in bumped.items():
            updated = updated.replace(f'"{name} {old}"', f'"{name} {version}"')

        if updated == text:
            return False

        path.write_text(updated, encoding="utf-8")

        return True

    def _crates(self, version: str) -> Iterator[str]:
        """The names of the root crate at `version` and of every crate that inherits it from the workspace."""
        root = _toml(self.root / "Cargo.toml")
        shared = root.get("workspace", {}).get("package", {}).get("version") == version

        for manifest in self.root.rglob("Cargo.toml"):
            if SKIPPED_DIRS.intersection(manifest.relative_to(self.root).parts):
                continue

            package = _toml(manifest).get("package", {})
            declared = package.get("version")
            inherited = shared and declared == {"workspace": True}
            own = manifest.parent == self.root and declared == version

            if "name" in package and (inherited or own):
                yield package["name"]

    @staticmethod
    def _rewrite(path: Path, pattern: re.Pattern, version: str) -> bool:
        if not path.exists():
            return False

        text = path.read_text(encoding="utf-8")
        updated = pattern.sub(rf"\g<1>{version}\g<2>", text)

        if updated == text:
            return False

        path.write_text(updated, encoding="utf-8")

        return True


def _toml(path: Path) -> dict:
    """The parsed manifest; empty when it cannot be read, as a template's cannot."""
    try:
        return tomllib.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError):
        return {}


def parse(version: str) -> tuple[int, int, int, str | None]:
    v = Version.parse(version)

    return v.major, v.minor, v.patch, v.pre


def bump(version: str, level: str) -> str:
    return str(Version.parse(version).bump(level))


def strip_pre(version: str) -> str:
    return str(Version.parse(version).stable)


def next_rc(base: str, existing_tags: list[str]) -> str:
    return str(Version.parse(base).next_rc(existing_tags))


def read(path: Path) -> str:
    return VersionFiles(path.parent, path.name).read()


def write(path: Path, version: str) -> None:
    VersionFiles(path.parent, path.name).write(version)


def sync_files(root: Path, version: str) -> list[str]:
    return VersionFiles(root).sync(version)
