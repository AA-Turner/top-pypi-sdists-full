"""Create project deliverables under a fresh name, even across worker processes."""

from __future__ import annotations

import os
import tempfile
from collections.abc import Callable
from dataclasses import dataclass
from itertools import count
from pathlib import Path
from typing import BinaryIO

from agntspace.infra.path_security import PathEscape, safe_filename
from agntspace.vault.writer import VaultWriter


def _authorize(writer: VaultWriter, logical: str) -> Path:
    try:
        return writer.authorize_stream(logical, contract_action="write_vault")
    except PathEscape:
        if os.name != "nt":
            raise
        # A concurrent mkdir can make Windows resolve just the candidate
        # with an extended path prefix. Repeat the full authorization and
        # confinement check once on the now-existing path, never strip it.
        return writer.authorize_stream(logical, contract_action="write_vault")


def publish_new_file(staged: Path, target: Path) -> Path | None:
    """Claim a fresh name atomically. Return the temporary link left to remove."""
    if os.name == "nt":
        staged.rename(target)
        return None
    # POSIX rename would replace a file another writer just created.
    os.link(staged, target)
    return staged


@dataclass
class ProjectOutput:
    path: Path
    directory: str
    writer: VaultWriter
    requested: str
    data: bytes
    companion: str = ""
    preview: str = ""

    def write_companion(self, text: str) -> Path:
        """Create the summary exclusively, including against a late manual edit."""
        path = self._write_text(self.path.with_name(self.path.name + ".md"), text)
        self.companion = text
        return path

    def write_preview(self, text: str) -> Path:
        path = self._write_text(self.path.with_suffix(".html"), text)
        self.preview = text
        return path

    def _write_text(self, target: Path, text: str) -> Path:
        logical = f"{self.directory}/{target.name}"
        if _authorize(self.writer, logical) != target:
            raise PermissionError("The output destination changed during creation.")
        data = text.encode("utf-8")
        with target.open("xb") as stream:
            stream.write(data)
        self.writer.note_stream_written(logical, len(data))
        return target


def save_project_output(
    writer: VaultWriter, project: str, filename: str, render: Callable[[BinaryIO], object],
) -> ProjectOutput:
    """Render once. Claim the first free name without a check-then-replace race."""
    directory = f"projects/{safe_filename(project)}/output"
    requested = Path(safe_filename(filename))
    folder = _authorize(writer, directory)
    if folder != _authorize(writer, "projects/") / safe_filename(project) / "output":
        raise PermissionError("The output folder must belong to this project.")
    folder.mkdir(parents=True, exist_ok=True)
    if _authorize(writer, f"{directory}/.history") != folder / ".history":
        raise PermissionError("The version folder must belong to this project.")
    staged = None
    try:
        for number in count(1):
            name = requested.name if number == 1 else f"{requested.stem}-{number}{requested.suffix}"
            path = folder / name
            destinations = [path, folder / f"{name}.md"]
            if requested.suffix == ".pptx":
                destinations.append(path.with_suffix(".html"))
            if any(os.path.lexists(target) for target in destinations):
                continue
            # A restricted companion must block the whole create before any
            # content reaches disk. Each later write checks its own path again.
            for target in destinations:
                if _authorize(writer, f"{directory}/{target.name}") != target:
                    raise PermissionError("The output destination changed during creation.")
            if staged is None:
                with tempfile.NamedTemporaryFile(dir=folder, suffix=".tmp", delete=False) as stream:
                    staged = Path(stream.name)
                    render(stream)
                    # Preserve the rendered bytes before anyone can edit the published file.
                    stream.seek(0)
                    data = stream.read()
            try:
                staged = publish_new_file(staged, path)
            except FileExistsError:
                continue
            writer.note_stream_written(f"{directory}/{name}", len(data))
            return ProjectOutput(path, directory, writer, requested.name, data)
    finally:
        if staged is not None:
            staged.unlink(missing_ok=True)
