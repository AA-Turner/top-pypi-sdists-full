import asyncio
import hashlib
import io
from types import SimpleNamespace
from unittest.mock import MagicMock, call

import pytest

from beta9.abstractions.base.runner import SANDBOX_STUB_TYPE
from beta9.abstractions.image import ImageBuildResult
from beta9.abstractions.sandbox import (
    AsyncSandboxInstance,
    Sandbox,
    SandboxFileSystem,
    SandboxInstance,
)
from beta9.clients.gateway import GetOrCreateStubResponse
from beta9.exceptions import SandboxConnectionError, SandboxProcessError
from beta9.sync import FileSyncResult


class FakeSandboxStub:
    def __init__(self):
        self.uploads = []
        self.deleted_files = []
        self.deleted_dirs = []
        self.statuses = []
        self.file_info = SimpleNamespace(
            name="file.txt",
            is_dir=False,
            size=4,
            mode=644,
            mod_time=0,
            owner="",
            group="",
            permissions=644,
        )

    def sandbox_download_file(self, request):
        return SimpleNamespace(ok=True, error_msg="", data=b"hello")

    def sandbox_upload_file(self, request):
        self.uploads.append(request)
        return SimpleNamespace(ok=True, error_msg="")

    def sandbox_stat_file(self, request):
        return SimpleNamespace(ok=True, error_msg="", file_info=self.file_info)

    def sandbox_delete_file(self, request):
        self.deleted_files.append(request)
        return SimpleNamespace(ok=True, error_msg="")

    def sandbox_delete_directory(self, request):
        self.deleted_dirs.append(request)
        return SimpleNamespace(ok=True, error_msg="")

    def sandbox_status(self, request):
        if self.statuses:
            return self.statuses.pop(0)
        return SimpleNamespace(ok=True, error_msg="", exit_code=-1, status="running")

    def sandbox_pause(self, request):
        self.paused = request
        return self.pause_response

    def sandbox_resume(self, request):
        self.resumed = request
        return self.resume_response


def fake_instance(stub):
    instance = SandboxInstance.__new__(SandboxInstance)
    instance.container_id = "sandbox-123"
    instance.stub = stub
    return instance


def test_sandbox_filesystem_text_bytes_and_remove_wrappers():
    stub = FakeSandboxStub()
    instance = fake_instance(stub)
    instance.process = MagicMock()
    instance.process.exec.side_effect = [
        SimpleNamespace(wait=lambda timeout: 0, stdout=io.StringIO(output))
        for data in (b"hello", b"\x00\x01")
        for output in (hashlib.sha256(data).hexdigest(), "")
    ]
    fs = SandboxFileSystem(instance)

    fs.write_text("/workspace/message.txt", "hello")
    fs.write_bytes("/workspace/blob.bin", b"\x00\x01")
    assert len(stub.uploads) == 2
    expected_commands = []
    for request, path, data in zip(
        stub.uploads, ("/workspace/message.txt", "/workspace/blob.bin"), (b"hello", b"\x00\x01")
    ):
        assert request.container_id == "sandbox-123"
        assert request.container_path.startswith(path + ".beta9-")
        assert (request.data, request.mode, request.offset) == (data, 0o644, 0)
        expected_commands.extend(
            [
                call("sha256sum", "--", request.container_path),
                call("mv", "--", request.container_path, path),
            ]
        )
    assert instance.process.exec.call_args_list == expected_commands

    assert fs.read_bytes("/workspace/message.txt") == b"hello"
    assert fs.read_text("/workspace/message.txt") == "hello"

    fs.remove("/workspace/message.txt")
    assert stub.deleted_files[-1].container_path == "/workspace/message.txt"

    stub.file_info.is_dir = True
    fs.remove("/workspace/data")
    assert stub.deleted_dirs[-1].container_path == "/workspace/data"


def test_sandbox_instance_poll_and_wait():
    stub = FakeSandboxStub()
    instance = fake_instance(stub)

    stub.statuses = [SimpleNamespace(ok=True, error_msg="", exit_code=-1, status="running")]
    assert instance.poll() is None

    stub.statuses = [
        SimpleNamespace(ok=True, error_msg="", exit_code=-1, status="running"),
        SimpleNamespace(ok=True, error_msg="", exit_code=17, status="complete"),
    ]
    assert instance.wait(timeout=1) == 17


def test_sandbox_instance_pause_and_resume_keep_the_sandbox_id():
    stub = FakeSandboxStub()
    stub.pause_response = SimpleNamespace(ok=True, error_msg="", checkpoint_id="checkpoint-1")
    stub.resume_response = SimpleNamespace(ok=True, error_msg="")
    instance = fake_instance(stub)

    assert instance.pause() == "checkpoint-1"
    # A paused sandbox has not exited: wait() and poll() go on waiting for it.
    stub.statuses = [SimpleNamespace(ok=True, error_msg="", exit_code=-1, status="paused")]
    assert instance.poll() is None
    assert instance.resume() is None
    assert stub.paused.container_id == stub.resumed.container_id == instance.sandbox_id()

    aio = AsyncSandboxInstance.__new__(AsyncSandboxInstance)
    aio._sync = instance
    stub.paused = stub.resumed = None

    async def pause_and_resume():
        checkpoint_id = await aio.pause()
        await aio.resume()
        return checkpoint_id

    assert asyncio.run(pause_and_resume()) == "checkpoint-1"
    assert stub.paused.container_id == stub.resumed.container_id == "sandbox-123"


def test_sandbox_instance_pause_and_resume_report_failures():
    stub = FakeSandboxStub()
    stub.pause_response = SimpleNamespace(
        ok=False, error_msg="Sandbox is not running", checkpoint_id=""
    )
    stub.resume_response = SimpleNamespace(ok=False, error_msg="sandbox is not paused")
    instance = fake_instance(stub)

    with pytest.raises(SandboxProcessError, match="Sandbox is not running"):
        instance.pause()
    with pytest.raises(SandboxConnectionError, match="sandbox is not paused"):
        instance.resume()


def test_sandbox_instance_poll_defaults_terminal_exit_code():
    stub = FakeSandboxStub()
    instance = fake_instance(stub)

    stub.statuses = [SimpleNamespace(ok=True, error_msg="", exit_code=-1, status="terminated")]
    assert instance.poll() == 137


def test_sandbox_prepare_runtime_uses_idle_entrypoint():
    sandbox = Sandbox()
    sandbox.image.build = MagicMock(
        return_value=ImageBuildResult(
            success=True, image_id="image-id", python_version="python3.11"
        )
    )
    sandbox.syncer.sync = MagicMock(
        return_value=FileSyncResult(success=True, object_id="object-id")
    )
    sandbox.gateway_stub.get_or_create_stub = MagicMock(
        return_value=GetOrCreateStubResponse(ok=True, stub_id="stub-id")
    )

    assert sandbox.prepare_runtime(
        stub_type=SANDBOX_STUB_TYPE,
        force_create_stub=True,
        ignore_patterns=["*"],
    )

    request = sandbox.gateway_stub.get_or_create_stub.call_args.args[0]
    assert request.entrypoint == ["tail", "-f", "/dev/null"]
