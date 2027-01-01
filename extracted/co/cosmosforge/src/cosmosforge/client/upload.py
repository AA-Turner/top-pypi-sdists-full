"""Stream an archive while displaying upload progress in interactive terminals."""

from pathlib import Path
from typing import BinaryIO

import httpx
from rich.console import Console
from rich.progress import BarColumn, Progress, TaskProgressColumn, TextColumn, TransferSpeedColumn


class ProgressReader:
    def __init__(self, stream: BinaryIO, progress: Progress, task_id: int):
        self.stream = stream
        self.progress = progress
        self.task_id = task_id

    def read(self, size: int = -1) -> bytes:
        chunk = self.stream.read(size)
        if chunk:
            self.progress.advance(self.task_id, len(chunk))
        return chunk

    def seek(self, offset: int, whence: int = 0) -> int:
        return self.stream.seek(offset, whence)

    def tell(self) -> int:
        return self.stream.tell()


def upload_archive(client: httpx.Client, archive: Path, label: str,
                   folder: str | None = None, *, conflict: str | None = None,
                   expected_hash: str | None = None) -> httpx.Response:
    data = {}
    if folder is not None:
        data["folder"] = folder
    if conflict is not None:
        data["conflict"] = conflict
    if expected_hash is not None:
        data["expected_hash"] = expected_hash
    console = Console(stderr=True)
    progress = Progress(
        TextColumn("{task.description}"), BarColumn(), TaskProgressColumn(),
        TransferSpeedColumn(), console=console, transient=True,
        disable=not console.is_terminal,
    )
    if not console.is_terminal:
        console.print(f"Uploading {label} ({archive.stat().st_size:,} bytes)...")
    with progress, archive.open("rb") as stream:
        task_id = progress.add_task(f"Uploading {label}", total=archive.stat().st_size)
        reader = ProgressReader(stream, progress, task_id)
        return client.post("/tasks", data=data, files={"file": (archive.name, reader)})
