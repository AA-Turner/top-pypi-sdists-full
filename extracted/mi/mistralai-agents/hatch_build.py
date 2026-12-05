"""The sdist's build hook: it publishes `pyproject.toml` without the uv tables, which only this monorepo uses.

`[tool.uv]`, `[tool.uv.sources]` and `[[tool.uv.index]]` hold the dev lock's settings: internal indexes, monorepo
paths, and exemptions that name internal packages. None of it builds or installs the SDK, and the sdist is public, so
its copy of `pyproject.toml` leaves them out. The repository's file is unchanged.
"""

import re
import shutil
import tempfile
from pathlib import Path
from typing import Any

from hatchling.builders.hooks.plugin.interface import BuildHookInterface

# A uv table header: `[tool.uv]`, `[tool.uv.sources]`, `[[tool.uv.index]]`; not `[tool.uv-dynamic-versioning]`.
_UV_TABLE = re.compile(r"^\[\[?tool\.uv(\.[A-Za-z0-9_-]+)*\]\]?\s*(#.*)?$")


def without_uv_tables(pyproject: str) -> str:
    """``pyproject`` with every uv table left out, each from its header to the next table."""
    kept: list[str] = []
    skipping = False
    for line in pyproject.splitlines(keepends=True):
        if line.startswith("["):
            skipping = bool(_UV_TABLE.match(line.strip()))
        if not skipping:
            kept.append(line)
    return "".join(kept)


class CustomBuildHook(BuildHookInterface):  # type: ignore[type-arg]
    def initialize(self, version: str, build_data: dict[str, Any]) -> None:
        del version
        if self.target_name != "sdist":
            return
        source = Path(self.root) / "pyproject.toml"
        self._directory = tempfile.mkdtemp(prefix="agents-sdk-sdist-")
        published = Path(self._directory) / "pyproject.toml"
        published.write_text(without_uv_tables(source.read_text(encoding="utf-8")), encoding="utf-8")
        force_include: dict[str, str] = build_data["force_include"]
        for path, target in list(force_include.items()):
            if target == "pyproject.toml":
                del force_include[path]
        force_include[str(published)] = "pyproject.toml"

    def finalize(self, version: str, build_data: dict[str, Any], artifact_path: str) -> None:
        del version, build_data, artifact_path
        if directory := getattr(self, "_directory", None):
            shutil.rmtree(directory, ignore_errors=True)
