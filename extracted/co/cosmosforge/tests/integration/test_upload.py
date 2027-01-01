import asyncio
import io
from pathlib import Path

import httpx
from rich.progress import Progress

from cosmosforge.client.upload import ProgressReader, upload_archive
from cosmosforge.server.upload import write_upload


def test_upload_streams_archive_and_shows_task_label(tmp_path: Path, capsys):
    archive = tmp_path / "example.tar.gz"
    archive.write_bytes(b"a" * (2 * 1024 * 1024))
    received = []

    def handle(request: httpx.Request) -> httpx.Response:
        received.append(request.read())
        return httpx.Response(200, json={"task_id": "batch/example"})

    with httpx.Client(base_url="http://test", transport=httpx.MockTransport(handle)) as client:
        result = upload_archive(client, archive, "example [1/2]", "batch")

    assert result.status_code == 200
    assert archive.read_bytes() in received[0]
    assert b'name="folder"' in received[0]
    assert "example [1/2]" in capsys.readouterr().err


def test_progress_reader_counts_bytes():
    with Progress(disable=True) as progress:
        task_id = progress.add_task("test", total=6)
        reader = ProgressReader(io.BytesIO(b"abcdef"), progress, task_id)
        assert reader.read(2) == b"ab"
        assert reader.read(4) == b"cdef"
        assert progress.tasks[0].completed == 6


def test_server_writes_upload_in_chunks(tmp_path: Path):
    class Upload:
        def __init__(self):
            self.stream = io.BytesIO(b"x" * (2 * 1024 * 1024 + 7))
            self.sizes = []

        async def read(self, size):
            self.sizes.append(size)
            return self.stream.read(size)

    upload = Upload()
    target = tmp_path / "incoming" / "task.tar.gz"
    asyncio.run(write_upload(upload, target))
    assert target.stat().st_size == 2 * 1024 * 1024 + 7
    assert set(upload.sizes) == {1024 * 1024}
