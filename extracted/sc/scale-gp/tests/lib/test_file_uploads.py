from __future__ import annotations

import io
import os
from typing import Any, Callable, Awaitable

import httpx
import pytest
from respx import MockRouter

from scale_gp import SGPClient, AsyncSGPClient

base_url = os.environ.get("TEST_API_BASE_URL", "http://127.0.0.1:4010")

FILE_BYTES = b"file-bytes-under-test"

# (path, form field, sync call, async call) for every multipart method that takes a file.
UPLOADS: list[tuple[str, str, Callable[[SGPClient], Any], Callable[[AsyncSGPClient], Awaitable[Any]]]] = [
    (
        "/v4/beta/files",
        "file",
        lambda c: c.beta.files.create(file=io.BytesIO(FILE_BYTES)),
        lambda c: c.beta.files.create(file=io.BytesIO(FILE_BYTES)),
    ),
    (
        "/v4/applications/upload-files",
        "files",
        lambda c: c.applications.upload_files(files=[io.BytesIO(FILE_BYTES)]),
        lambda c: c.applications.upload_files(files=[io.BytesIO(FILE_BYTES)]),
    ),
    (
        "/v4/applications/upload-files",
        "files",
        lambda c: c.applications.upload_files(files=(io.BytesIO(FILE_BYTES),)),
        lambda c: c.applications.upload_files(files=(io.BytesIO(FILE_BYTES),)),
    ),
    (
        "/v4/knowledge-bases/kb_id/upload_files",
        "files",
        lambda c: c.knowledge_bases.upload_files(
            "kb_id",
            chunking_strategy_config="{}",
            data_source_config="{}",
            files=[io.BytesIO(FILE_BYTES)],
            force_reupload=False,
        ),
        lambda c: c.knowledge_bases.upload_files(
            "kb_id",
            chunking_strategy_config="{}",
            data_source_config="{}",
            files=[io.BytesIO(FILE_BYTES)],
            force_reupload=False,
        ),
    ),
    (
        "/v4/training-datasets",
        "file",
        lambda c: c.training_datasets.create(
            account_id="account_id", file=io.BytesIO(FILE_BYTES), name="name", schema_type="GENERATION"
        ),
        lambda c: c.training_datasets.create(
            account_id="account_id", file=io.BytesIO(FILE_BYTES), name="name", schema_type="GENERATION"
        ),
    ),
]


def assert_sent_file_part(request: httpx.Request, field: str) -> None:
    body = request.read()
    assert f'name="{field}"; filename="upload"'.encode() in body
    assert FILE_BYTES in body


@pytest.mark.parametrize("path, field, call, _", UPLOADS, ids=[u[0] for u in UPLOADS])
def test_upload_sends_file_bytes(
    respx_mock: MockRouter, path: str, field: str, call: Callable[[SGPClient], Any], _: Any
) -> None:
    route = respx_mock.post(path).mock(return_value=httpx.Response(200, json={}))
    call(SGPClient(base_url=base_url, api_key="test_key"))
    assert_sent_file_part(route.calls.last.request, field)


@pytest.mark.parametrize("path, field, _, call", UPLOADS, ids=[u[0] for u in UPLOADS])
async def test_async_upload_sends_file_bytes(
    respx_mock: MockRouter, path: str, field: str, _: Any, call: Callable[[AsyncSGPClient], Awaitable[Any]]
) -> None:
    route = respx_mock.post(path).mock(return_value=httpx.Response(200, json={}))
    await call(AsyncSGPClient(base_url=base_url, api_key="test_key"))
    assert_sent_file_part(route.calls.last.request, field)
