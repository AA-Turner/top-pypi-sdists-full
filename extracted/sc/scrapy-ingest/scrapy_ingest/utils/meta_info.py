from __future__ import annotations

import re
from dataclasses import dataclass
from importlib.metadata import PackageNotFoundError, metadata

_PACKAGE_NAME = "scrapy-ingest"


def _parse_version_tuple(raw: str) -> tuple[int, int, int] | None:
    """Parse ``MAJOR.MINOR.PATCH`` from a distribution version string."""
    _version_re = re.compile(r"^(\d+)\.(\d+)\.(\d+)")
    match = _version_re.match((raw or "").lstrip("vV"))
    if not match:
        return None
    major, minor, patch = (int(part) for part in match.groups())
    return major, minor, patch


def _parse_author(raw: str) -> tuple[str, str]:
    """Return (name, email) from 'Name <email>' notation or plain name."""
    raw = (raw or "").strip()
    match = re.compile(r"^(.*?)\s*<([^>]+)>\s*$").match(raw)
    if match:
        return match.group(1).strip(), match.group(2).strip()
    return raw, ""


@dataclass(frozen=True)
class PackageMetadata:
    """Immutable snapshot of a package's distribution metadata."""

    name: str
    version: tuple[int, int, int] | tuple[()]
    author: str
    email: str
    license: str

    @classmethod
    def load(cls, package: str = _PACKAGE_NAME) -> PackageMetadata:
        """Load metadata from the installed distribution."""
        try:
            meta = metadata(package)
        except PackageNotFoundError:
            return cls(name=package, version=(), author="", email="", license="")

        raw_author = meta.get("Author-email") or meta.get("Author") or ""
        author, email = _parse_author(raw_author)

        raw_version = meta.get("Version", "")
        parsed = _parse_version_tuple(raw_version)
        version: tuple[int, int, int] | tuple[()] = parsed if parsed is not None else ()

        return cls(
            name=meta.get("Name") or package,
            version=version,
            author=author,
            email=email,
            license=meta.get("License", ""),
        )

    def __str__(self) -> str:
        label = "%d.%d.%d" % self.version if self.version else "?"
        return f"{self.name} v{label} by {self.author} <{self.email}>"

    def __repr__(self) -> str:
        return (
            f"PackageMetadata(name={self.name!r}, version={self.version!r}, "
            f"author={self.author!r}, license={self.license!r})"
        )


# Module-level singleton — resolved once at import time.
_pkg_meta: PackageMetadata = PackageMetadata.load()
