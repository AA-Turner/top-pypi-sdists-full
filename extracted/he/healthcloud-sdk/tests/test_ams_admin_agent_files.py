"""Offline contracts for the AMS agent-file reads and the transport bytes mode."""

from __future__ import annotations

import httpx
import pytest

from healthcloud import HCSDK
from healthcloud.errors import HealthCloudHTTPError

AGENT_FILE = {
    "id": "file/one",
    "agent_id": "agent",
    "tenant_id": "tenant",
    "created_by_user_id": "admin",
    "created_at": "2026-01-01T00:00:00Z",
    "updated_at": "2026-01-02T00:00:00Z",
    "filename": "synthetic.txt",
    "content_type": "text/plain",
    "size_bytes": 11,
    "storage_key": "opaque-storage-pointer",
    "index_status": "ready",
    "index_error": None,
    "indexed_at": "2026-01-02T00:00:00Z",
    "chunk_count": 3,
    "content_hash": "opaque-content-hash",
    "future_field": "ignored",
}

INDEX_STATUS = {
    "attachment_id": "file/one",
    "agent_id": "agent",
    "status": "failed",
    "error": "Text extraction is not implemented for this format",
    "chunk_count": 0,
    "indexed_at": None,
}


def _attach(client, handler):
    client._client.close()
    client._client = httpx.Client(transport=httpx.MockTransport(handler))


def test_agent_files_resource_borrows_transport_and_decodes_typed_reads():
    """Wrong routes, params, auth, decoding, or extra methods break this test."""
    from healthcloud.clients.ams_admin_resources import AgentFilesResource
    from healthcloud.models.ams_admin import AgentFile, AgentFileIndexStatus

    calls: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(f"{request.method} {request.url}")
        assert request.headers["Authorization"] == "Bearer private-token"
        assert not request.url.query, "an agent-file read takes no query parameters"
        if request.url.path.endswith("/files"):
            return httpx.Response(200, json=[AGENT_FILE])
        if request.url.path.endswith("/index-status"):
            return httpx.Response(200, json=INDEX_STATUS)
        return httpx.Response(200, content=b"%PDF-1.4 synthetic")

    with HCSDK(access_token="private-token", ams_base_url_override="https://ams.example.test/api/ams") as sdk:
        client = sdk.ams_admin
        resource = client.agent_files
        assert isinstance(resource, AgentFilesResource)
        assert resource._client is client
        assert not hasattr(resource, "close")
        # The three reads and the two send-once writes live on one resource, so
        # the pinned ``AmsAdminClient`` method count does not move for either write.
        assert all(callable(getattr(resource, name)) for name in ("upload", "delete"))
        assert not hasattr(resource, "create")
        _attach(client, handler)

        agent_files = resource.list("agent")
        status = resource.index_status("agent", "file/one")
        content = resource.download("agent", "file/one")

        assert [type(item) for item in agent_files] == [AgentFile]
        assert isinstance(status, AgentFileIndexStatus)
        assert content == b"%PDF-1.4 synthetic"

    assert calls == [
        "GET https://ams.example.test/api/ams/agents/agent/files",
        "GET https://ams.example.test/api/ams/agents/agent/files/file%2Fone/index-status",
        "GET https://ams.example.test/api/ams/agents/agent/files/file%2Fone/content",
    ]


def test_agent_file_model_never_carries_the_opaque_storage_fields():
    """The opaque object pointer and digest must be unprojectable, not just unprinted."""
    from healthcloud.models.ams_admin import AgentFile

    agent_file = AgentFile.model_validate(AGENT_FILE)

    assert not hasattr(agent_file, "storage_key")
    assert not hasattr(agent_file, "content_hash")
    assert not hasattr(agent_file, "future_field")
    assert agent_file.index_error is None


@pytest.mark.parametrize("identifier", ["", "   ", ".", "..", 1, b"agent"])
def test_agent_file_reads_refuse_unsafe_ids_before_transport(identifier: object):
    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, lambda request: pytest.fail(f"unsafe ID reached transport: {request.url}"))
        with pytest.raises(ValueError):
            sdk.ams_admin.agent_files.list(identifier)
        with pytest.raises(ValueError):
            sdk.ams_admin.agent_files.index_status("agent", identifier)
        with pytest.raises(ValueError):
            sdk.ams_admin.agent_files.download("agent", identifier)


@pytest.mark.parametrize("body", [{}, ["not-a-row"], [AGENT_FILE | {"id": ""}], [AGENT_FILE | {"size_bytes": "11"}]])
def test_agent_file_list_refuses_a_body_that_is_not_rows(body: object):
    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, lambda request: httpx.Response(200, json=body))
        with pytest.raises(ValueError):
            sdk.ams_admin.agent_files.list("agent")


def test_agent_file_index_status_returns_none_for_a_bodyless_answer_rather_than_inventing_one():
    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, lambda request: httpx.Response(200, content=b""))
        assert sdk.ams_admin.agent_files.index_status("agent", "file") is None
        _attach(sdk.ams_admin, lambda request: httpx.Response(200, json=["not-an-object"]))
        with pytest.raises(ValueError):
            sdk.ams_admin.agent_files.index_status("agent", "file")


def test_agent_file_download_returns_exact_bytes_and_a_zero_byte_answer_stays_bytes():
    payload = b"\x00\x01binary\xff\xfe not utf-8"
    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, lambda request: httpx.Response(200, content=payload))
        assert sdk.ams_admin.agent_files.download("agent", "file") == payload
        _attach(sdk.ams_admin, lambda request: httpx.Response(200, content=b""))
        empty = sdk.ams_admin.agent_files.download("agent", "file")
        assert empty == b"" and isinstance(empty, bytes)


def test_agent_file_download_404_is_the_shared_http_error():
    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, lambda request: httpx.Response(404, json={"error": "AIAgentAttachment not found"}))
        with pytest.raises(HealthCloudHTTPError) as error:
            sdk.ams_admin.agent_files.download("agent", "file")
        assert error.value.status_code == 404


def test_transport_binary_mode_returns_raw_bytes_and_leaves_the_other_modes_alone():
    """The bytes mode is additive: JSON and text callers keep their exact answers."""

    def request(response: httpx.Response):
        def handler(request: httpx.Request) -> httpx.Response:
            return response

        return handler

    with HCSDK(access_token="private-token") as sdk:
        client = sdk.ams_admin
        # Invalid UTF-8 is content to a bytes read and a hard error to a text read.
        _attach(client, request(httpx.Response(200, content=b"\xff\xfe")))
        assert client.request("GET", "/raw", binary=True) == b"\xff\xfe"
        with pytest.raises(ValueError):
            client.request("GET", "/raw", text=True)
        # A body-less answer is b"" in bytes mode and None in the JSON mode.
        _attach(client, request(httpx.Response(200, content=b"")))
        assert client.request("GET", "/raw", binary=True) == b""
        assert client.request("GET", "/raw") is None
        # JSON parses exactly as before.
        _attach(client, request(httpx.Response(200, json={"ok": True})))
        assert client.request("GET", "/raw") == {"ok": True}
        assert client.request("GET", "/raw", binary=True) == b'{"ok":true}'
        # One answer has one body: both at once is refused rather than guessed.
        with pytest.raises(ValueError):
            client.request("GET", "/raw", text=True, binary=True)
        # A non-2xx answer is still an error, never written as if it were content
        # (httpx does not follow redirects, so a 3xx would otherwise be a file).
        _attach(client, request(httpx.Response(302, headers={"location": "/elsewhere"})))
        with pytest.raises(HealthCloudHTTPError) as error:
            client.request("GET", "/raw", binary=True)
        assert error.value.status_code == 302


def _multipart(request: httpx.Request) -> tuple[dict[str, str], dict[str, tuple[str, bytes, str]]]:
    """Split one multipart body into its form fields and its file parts."""

    from email import policy as email_policy
    from email.parser import BytesParser

    message = BytesParser(policy=email_policy.default).parsebytes(
        b"Content-Type: "
        + request.headers["content-type"].encode()
        + b"\r\nMIME-Version: 1.0\r\n\r\n"
        + request.content
    )
    fields: dict[str, str] = {}
    files: dict[str, tuple[str, bytes, str]] = {}
    for part in message.iter_parts():
        name = part.get_param("name", header="content-disposition")
        payload = part.get_payload(decode=True) or b""
        filename = part.get_filename()
        if filename is None:
            fields[name] = payload.decode()
        else:
            files[name] = (filename, payload, part.get_content_type())
    return fields, files


def test_agent_file_upload_sends_one_multipart_post_with_the_file_and_the_form_field():
    """Route, method, multipart shape, or a JSON body breaks this test."""
    from healthcloud.models.ams_admin import AgentFile

    calls: list[dict] = []

    def handler(request: httpx.Request) -> httpx.Response:
        fields, files = _multipart(request)
        calls.append({"method": request.method, "path": request.url.path, "fields": fields, "files": files})
        return httpx.Response(201, json=AGENT_FILE | {"index_status": "pending"})

    with HCSDK(access_token="private-token", ams_base_url_override="https://ams.example.test/api/ams") as sdk:
        _attach(sdk.ams_admin, handler)
        agent_file = sdk.ams_admin.agent_files.upload(
            "agent",
            filename="synthetic.txt",
            content=b"synthetic bytes",
            created_by_user_id="admin",
        )

    assert isinstance(agent_file, AgentFile)
    assert len(calls) == 1
    assert calls[0]["method"] == "POST"
    assert calls[0]["path"] == "/api/ams/agents/agent/files"
    # ``created_by_user_id`` is a required FORM field, never a JSON body.
    assert calls[0]["fields"] == {"created_by_user_id": "admin"}
    filename, content, content_type = calls[0]["files"]["file"]
    assert (filename, content) == ("synthetic.txt", b"synthetic bytes")
    assert content_type == "application/octet-stream"


def test_agent_file_upload_keeps_the_insert_time_snapshot_honest():
    """The 201's index_status is an insert-time snapshot and is returned as served."""
    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, lambda request: httpx.Response(201, json=AGENT_FILE | {"index_status": "pending"}))
        agent_file = sdk.ams_admin.agent_files.upload(
            "agent", filename="synthetic.txt", content=b"x", created_by_user_id="admin"
        )
    assert agent_file.index_status == "pending"


def test_agent_file_upload_refuses_local_input_problems_before_transport():
    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, lambda request: pytest.fail(f"refused input reached transport: {request.url}"))
        resource = sdk.ams_admin.agent_files
        with pytest.raises(ValueError):
            resource.upload("agent", filename="  ", content=b"x", created_by_user_id="admin")
        with pytest.raises(ValueError):
            resource.upload("agent", filename="synthetic.txt", content="not bytes", created_by_user_id="admin")
        with pytest.raises(ValueError):
            resource.upload("agent", filename="synthetic.txt", content=b"x", created_by_user_id="   ")


def test_agent_file_upload_422_is_the_shared_http_error():
    detail = "unsupported file extension; supported: txt, md, pdf, docx"
    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, lambda request: httpx.Response(422, json={"detail": detail}))
        with pytest.raises(HealthCloudHTTPError) as error:
            sdk.ams_admin.agent_files.upload("agent", filename="a.exe", content=b"x", created_by_user_id="admin")
        assert error.value.status_code == 422
        assert error.value.parsed_body == {"status": 422}


def test_agent_file_delete_requires_a_no_content_answer_and_returns_none():
    calls: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(f"{request.method} {request.url}")
        return httpx.Response(204)

    with HCSDK(access_token="private-token", ams_base_url_override="https://ams.example.test/api/ams") as sdk:
        _attach(sdk.ams_admin, handler)
        assert sdk.ams_admin.agent_files.delete("agent", "file/one") is None
        # A body where the route promises none is a bad answer, never a silent success.
        _attach(sdk.ams_admin, lambda request: httpx.Response(200, json={"deleted": True}))
        with pytest.raises(ValueError):
            sdk.ams_admin.agent_files.delete("agent", "file/one")

    assert calls == ["DELETE https://ams.example.test/api/ams/agents/agent/files/file%2Fone"]


@pytest.mark.parametrize("identifier", ["", "   ", ".", "..", 1, b"agent"])
def test_agent_file_delete_refuses_unsafe_ids_before_transport(identifier: object):
    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, lambda request: pytest.fail(f"unsafe ID reached transport: {request.url}"))
        with pytest.raises(ValueError):
            sdk.ams_admin.agent_files.delete(identifier, "file")
        with pytest.raises(ValueError):
            sdk.ams_admin.agent_files.delete("agent", identifier)


def test_agent_file_upload_sends_only_the_bare_filename():
    """A caller sending ``../../x.txt`` is asking for the wrong file (sessions rule)."""
    calls: list = []

    def handler(request):
        fields, files = _multipart(request)
        calls.append({"fields": fields, "files": files})
        return httpx.Response(201, json=AGENT_FILE | {"index_status": "pending"})

    with HCSDK(access_token="private-token", ams_base_url_override="https://ams.example.test/api/ams") as sdk:
        _attach(sdk.ams_admin, handler)
        sdk.ams_admin.agent_files.upload(
            "agent",
            filename="../../private/synthetic.txt",
            content=b"synthetic bytes",
            created_by_user_id="admin",
        )

    filename, _content, _content_type = calls[0]["files"]["file"]
    assert filename == "synthetic.txt"
