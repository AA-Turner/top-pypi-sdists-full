"""Immutable snapshots of produced files and their matching Markdown and HTML.

Each .history entry is a UTF-8 JSON header, a newline and the original file
bytes. The version ID covers the entire entry. There is no mutable index to
lose a concurrent save or a pointer to a subsequently edited file.
"""

from __future__ import annotations

import hashlib
import json
import re
import tempfile
from dataclasses import dataclass
from datetime import UTC, datetime
from difflib import unified_diff
from pathlib import Path
from typing import TYPE_CHECKING

from agntspace.agent.current_agent import current_agent_key
from agntspace.infra.path_security import safe_filename
from agntspace.infra.run_step_scope import current_run_step
from agntspace.vault.project_output import (
    ProjectOutput,
    _authorize,
    publish_new_file,
    save_project_output,
)
from agntspace.vault.reader import load_frontmatter, set_frontmatter_fields

if TYPE_CHECKING:
    from agntspace.security.contract import ContractEnforcer
    from agntspace.vault.paths import VaultPaths
    from agntspace.vault.writer import VaultWriter


@dataclass(frozen=True)
class OutputVersion:
    document_id: str
    version_id: str
    project: str
    title: str
    requested: str
    filename: str
    agent: str
    run_step: str
    created_at: str
    reason: str
    restored_from: str


@dataclass(frozen=True)
class OutputSnapshot:
    version: OutputVersion
    data: bytes
    companion: str
    preview: str


def _document_id(project: str, title: str, requested: str) -> str:
    # Keep distinct titles that slugify alike separate. Include the original
    # filename for format and theme, never a suffix allocated due to collision.
    key = json.dumps([project, title, requested]).encode()
    return hashlib.sha256(key).hexdigest()[:24]


def record_version(output: ProjectOutput, title: str, *, restored_from: str = "") -> dict[str, str]:
    project = output.directory.split("/")[1]
    document_id = _document_id(project, title, output.requested)
    header = {
        "project": project, "title": title, "requested": output.requested, "filename": output.path.name,
        "agent": current_agent_key(), "run_step": current_run_step(),
        "created_at": datetime.now(UTC).isoformat(timespec="microseconds"),
        "reason": "restored" if restored_from else "created", "restored_from": restored_from,
        "companion": output.companion, "preview": output.preview,
    }
    encoded = json.dumps(header, ensure_ascii=False).encode() + b"\n"
    digest = hashlib.sha256(encoded)
    digest.update(output.data)
    version_id = digest.hexdigest()
    name = f"{document_id}-{version_id}.bin"
    logical = f"{output.directory}/.history/{name}"
    target = _authorize(output.writer, logical)
    if target != output.path.parent / ".history" / name:
        raise PermissionError("The version destination changed during creation.")
    staged = None
    try:
        with tempfile.NamedTemporaryFile(dir=target.parent, suffix=".tmp", delete=False) as stream:
            staged = Path(stream.name)
            stream.write(encoded)
            stream.write(output.data)
        staged = publish_new_file(staged, target)
    finally:
        if staged is not None:
            staged.unlink(missing_ok=True)
    output.writer.note_stream_written(logical, len(encoded) + len(output.data))
    return {"document_id": document_id, "version_id": version_id}


class OutputHistory:
    """Project-scoped history. A read always checks today's policy for the source."""

    def __init__(self, project: str, paths: VaultPaths, contract: ContractEnforcer, writer: VaultWriter):
        self.project = safe_filename(project)
        self.directory = f"projects/{self.project}/output"
        self.paths = paths
        self.contract = contract
        self.writer = writer

    def _require(self, action: str) -> None:
        decision = self.contract.check(action)
        if not decision.allowed or decision.requires_confirmation:
            raise PermissionError(f"History requires authorization for {action}.")

    def _read_path(self, name: str) -> Path:
        logical = f"{self.directory}/{name}"
        decision = self.contract.check_vault_access(logical)
        if not decision.allowed or decision.requires_confirmation:
            raise PermissionError("This project's output is restricted.")
        expected = self.paths.resolve("projects/") / self.project / "output" / name
        if self.paths.resolve(logical) != expected:
            raise PermissionError("The version path must stay in the original project.")
        return expected

    def read_version(self, document_id: str, version_id: str) -> OutputSnapshot:
        self._require("read_vault")
        if not re.fullmatch("[0-9a-f]{24}", document_id) or not re.fullmatch("[0-9a-f]{64}", version_id):
            raise ValueError("Invalid document or version ID.")
        path = self._read_path(f".history/{document_id}-{version_id}.bin")
        raw = path.read_bytes()
        if hashlib.sha256(raw).hexdigest() != version_id:
            raise ValueError("The output version failed its integrity check.")
        header, _, data = raw.partition(b"\n")
        metadata = json.loads(header)
        companion, preview = metadata.pop("companion"), metadata.pop("preview")
        version = OutputVersion(document_id, version_id, **metadata)
        if self.project != version.project or _document_id(self.project, version.title, version.requested) != document_id:
            raise ValueError("The version belongs to a different project or document.")
        source = safe_filename(version.filename)
        self._read_path(source)
        if companion:
            self._read_path(source + ".md")
        if preview:
            self._read_path(Path(source).with_suffix(".html").name)
        return OutputSnapshot(version, data, companion, preview)

    def list_versions(self, document_id: str) -> list[OutputVersion]:
        """Return verified versions, newest first. Existing unversioned files are untouched."""
        self._require("read_vault")
        if not re.fullmatch("[0-9a-f]{24}", document_id):
            raise ValueError("Invalid document ID.")
        folder = self._read_path(".history")
        versions = [
            self.read_version(document_id, path.stem.split("-", 1)[1]).version
            for path in folder.glob(f"{document_id}-*.bin")
        ]
        return sorted(versions, key=lambda v: (v.created_at, v.version_id), reverse=True)

    def compare_summaries(self, document_id: str, before: str, after: str) -> str:
        """Compare saved companion text. Spreadsheet summaries can cover only the first 50 rows."""
        left = self.read_version(document_id, before)
        right = self.read_version(document_id, after)
        if not left.companion or not right.companion:
            raise ValueError("Both versions need a saved summary to compare.")
        return "\n".join(unified_diff(
            load_frontmatter(left.companion)[1].splitlines(),
            load_frontmatter(right.companion)[1].splitlines(),
            fromfile=left.version.filename, tofile=right.version.filename, lineterm="",
        ))

    def restore_version(self, document_id: str, version_id: str) -> OutputVersion:
        """Publish a new current version. Never replace the old or the working copy."""
        snapshot = self.read_version(document_id, version_id)
        source = snapshot.version
        self._require("write_vault")
        if _authorize(self.writer, self.directory) != self.paths.resolve(self.directory):
            raise PermissionError("The writer belongs to a different vault.")
        if not re.fullmatch(r"[a-z0-9][a-z0-9_-]*\.(?:docx|xlsx|pptx|svg)", source.requested):
            raise ValueError("Invalid produced file name.")
        output = save_project_output(
            self.writer, self.project, source.requested, lambda stream: stream.write(snapshot.data),
        )
        if snapshot.preview:
            output.write_preview(snapshot.preview)
        if snapshot.companion:
            output.write_companion(set_frontmatter_fields(snapshot.companion, {
                "source_file": output.path.name, "ingested": False,
            }))
        saved = record_version(output, source.title, restored_from=version_id)
        return self.read_version(**saved).version
