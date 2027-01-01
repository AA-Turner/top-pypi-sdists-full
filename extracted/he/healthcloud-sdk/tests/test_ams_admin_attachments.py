"""Offline contracts for governed authoring-session attachments."""

from __future__ import annotations

import httpx
import pytest

from healthcloud import HCSDK
from healthcloud.errors import HealthCloudHTTPError


def _agent_attachment(**changes):
    return {
        "id": "attachment/one",
        "agent_id": "agent-one",
        "tenant_id": "tenant",
        "created_by_user_id": "private-user",
        "filename": "notes.txt",
        "content_type": "text/plain",
        "size_bytes": 5,
        "storage_key": "agent-attachments/tenant/agent-one/attachment-notes.txt",
        "index_status": "ready",
        "index_error": None,
        "indexed_at": "2026-11-01T09:02:00Z",
        "chunk_count": 1,
        "content_hash": "private-content-hash",
        "future_field": "ignored",
    } | changes


def _draft_attachment(**changes):
    return {
        "id": "attachment/two",
        "session_id": "session/one",
        "tenant_id": "tenant",
        "user_id": "private-user",
        "filename": "draft.md",
        "content_type": "application/octet-stream",
        "size_bytes": 5,
        "created_at": "2026-11-01T09:03:00Z",
        "updated_at": "2026-11-01T09:03:00Z",
        "future_field": "ignored",
    } | changes


def _attach(client, handler):
    client._client.close()
    client._client = httpx.Client(transport=httpx.MockTransport(handler))


def test_attachments_resource_borrows_transport_and_decodes_exact_routes():
    """Wrong routes, verbs, multipart shape, or decoding break this test."""
    from healthcloud.clients.ams_admin_resources import AttachmentsResource
    from healthcloud.models.ams_tuning import TuningAttachment

    calls: list[tuple[str, str, str, bytes]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(
            (
                request.method,
                request.url.raw_path.decode().split("?")[0],
                request.headers.get("content-type", ""),
                request.content,
            )
        )
        assert request.headers["Authorization"] == "Bearer private-token"
        if request.method == "POST":
            return httpx.Response(201, json=_agent_attachment())
        if request.method == "DELETE":
            return httpx.Response(204)
        return httpx.Response(200, json=[_agent_attachment(), _draft_attachment()])

    with HCSDK(access_token="private-token", ams_base_url_override="https://ams.example.test/api/ams") as sdk:
        client = sdk.ams_admin
        resource = client.sessions.attachments
        assert isinstance(resource, AttachmentsResource)
        assert resource._client is client
        assert not hasattr(resource, "close")
        assert all(not hasattr(resource, name) for name in ("get", "download", "content", "url"))
        _attach(client, handler)

        uploaded = resource.upload("session/one", filename="notes.txt", content=b"hello")
        listed = resource.list("session/one")
        removed = resource.delete("session/one", "attachment/one")

    assert isinstance(uploaded, TuningAttachment)
    assert uploaded.storage_key == "agent-attachments/tenant/agent-one/attachment-notes.txt"
    assert not hasattr(uploaded, "future_field")
    assert [item.id for item in listed] == ["attachment/one", "attachment/two"]
    # The server's two shapes decode into one model; absence is not an error.
    assert listed[1].session_id == "session/one"
    assert listed[1].storage_key is None
    assert listed[0].session_id is None
    assert removed is None

    method, path, content_type, content = calls[0]
    assert (method, path) == ("POST", "/api/ams/vibecoder/sessions/session%2Fone/attachments")
    assert content_type.startswith("multipart/form-data; boundary=")
    # One explicit `file` part, the bare filename, and the exact bytes: no JSON
    # body and no client-side content type the server would ignore.
    assert content.count(b'name="file"') == 1
    assert b'filename="notes.txt"' in content
    assert b"Content-Type: application/octet-stream" in content
    assert b"hello" in content
    assert not content.lstrip().startswith(b"{")
    assert calls[1][:3] == ("GET", "/api/ams/vibecoder/sessions/session%2Fone/attachments", "")
    assert calls[1][3] == b""
    assert calls[2][:3] == (
        "DELETE",
        "/api/ams/vibecoder/sessions/session%2Fone/attachments/attachment%2Fone",
        "",
    )
    assert calls[2][3] == b""


def test_upload_sends_the_bare_filename_with_a_supplied_content_type():
    from healthcloud.models.ams_tuning import TuningAttachment

    captured: list[bytes] = []

    def handler(request: httpx.Request) -> httpx.Response:
        captured.append(request.content)
        return httpx.Response(201, json=_agent_attachment(filename="report.pdf", content_type="application/pdf"))

    with HCSDK(access_token="private-token", ams_base_url_override="https://ams.example.test/api/ams") as sdk:
        _attach(sdk.ams_admin, handler)
        attachment = sdk.ams_admin.sessions.attachments.upload(
            "session-one",
            filename="../../etc/report.pdf",
            content=b"%PDF-1.4 fixture",
            content_type="application/pdf",
        )

    assert isinstance(attachment, TuningAttachment)
    assert b'filename="report.pdf"' in captured[0]
    assert b"etc/report.pdf" not in captured[0]
    assert b"Content-Type: application/pdf" in captured[0]


def test_local_bounds_refuse_before_any_request():
    calls: list[int] = []

    def handler(request: httpx.Request) -> httpx.Response:  # pragma: no cover - must not be reached
        calls.append(1)
        return httpx.Response(201, json=_agent_attachment())

    with HCSDK(access_token="private-token", ams_base_url_override="https://ams.example.test/api/ams") as sdk:
        resource = sdk.ams_admin.sessions.attachments
        _attach(sdk.ams_admin, handler)
        for filename, content in (
            ("", b"x"),
            ("   ", b"x"),
            ("/tmp/", b"x"),
            ("..", b"x"),
            ("notes.txt", "not bytes"),
            ("notes.txt", b"x" * (5 * 1024 * 1024 + 1)),
        ):
            with pytest.raises(ValueError):
                resource.upload("session-one", filename=filename, content=content)
        with pytest.raises(ValueError):
            resource.upload("  ", filename="notes.txt", content=b"x")
        with pytest.raises(ValueError):
            resource.list("")
        with pytest.raises(ValueError):
            resource.delete("session-one", "..")
        with pytest.raises(ValueError):
            resource.delete("", "attachment-one")
    assert calls == []


@pytest.mark.parametrize("status", [404, 413, 422])
def test_server_refusals_keep_their_own_status(status):
    """413 and 422 are different answers to the same oversize input; never normalised."""

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(status, json={"detail": "private-refusal-detail"})

    with HCSDK(access_token="private-token", ams_base_url_override="https://ams.example.test/api/ams") as sdk:
        resource = sdk.ams_admin.sessions.attachments
        _attach(sdk.ams_admin, handler)
        with pytest.raises(HealthCloudHTTPError) as excinfo:
            resource.upload("session-one", filename="notes.txt", content=b"x")
        assert excinfo.value.status_code == status
        assert excinfo.value.parsed_body == {"status": status}


def test_empty_204_body_is_none_not_a_fabricated_object():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(204, content=b"")

    with HCSDK(access_token="private-token", ams_base_url_override="https://ams.example.test/api/ams") as sdk:
        _attach(sdk.ams_admin, handler)
        assert sdk.ams_admin.sessions.attachments.delete("session-one", "attachment-one") is None


def test_malformed_attachment_readbacks_are_refused_locally():
    def handler(request: httpx.Request) -> httpx.Response:
        if request.method == "DELETE":
            return httpx.Response(204)
        return httpx.Response(201 if request.method == "POST" else 200, json=["not-an-object"])

    with HCSDK(access_token="private-token", ams_base_url_override="https://ams.example.test/api/ams") as sdk:
        resource = sdk.ams_admin.sessions.attachments
        _attach(sdk.ams_admin, handler)
        with pytest.raises(ValueError):
            resource.list("session-one")
        with pytest.raises(ValueError):
            resource.upload("session-one", filename="notes.txt", content=b"x")


def test_json_requests_stay_byte_identical_after_the_multipart_passthrough():
    """The new ``files``/``data`` kwargs must not change any JSON caller's wire bytes."""

    bodies: list[bytes] = []
    content_types: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        bodies.append(request.content)
        content_types.append(request.headers.get("content-type", ""))
        return httpx.Response(
            201,
            json={
                "id": "session",
                "tenant_id": "tenant",
                "user_id": "private-user",
                "agent_id": "agent-one",
                "mode": "plan",
            },
        )

    with HCSDK(access_token="private-token", ams_base_url_override="https://ams.example.test/api/ams") as sdk:
        _attach(sdk.ams_admin, handler)
        sdk.ams_admin.sessions.create(agent_id="agent-one")

    assert bodies == [b'{"mode":"plan","agent_id":"agent-one"}']
    assert content_types == ["application/json"]


def test_form_fields_and_file_bytes_share_one_multipart_request():
    from email import policy
    from email.parser import BytesParser

    calls = []
    content = b"\x00\xff\r\nfixture"

    def handler(request):
        message = BytesParser(policy=policy.default).parsebytes(
            b"Content-Type: " + request.headers["content-type"].encode() + b"\r\n\r\n" + request.content
        )
        calls.append(
            (
                request.method,
                request.url.path,
                [
                    (
                        part.get_param("name", header="content-disposition"),
                        part.get_filename(),
                        part.get_payload(decode=True),
                    )
                    for part in message.iter_parts()
                ],
            )
        )
        return httpx.Response(201, json={"accepted": True})

    with HCSDK(access_token="private-token", ams_base_url_override="https://ams.example.test/api/ams") as sdk:
        _attach(sdk.ams_admin, handler)
        result = sdk.ams_admin.request(
            "POST",
            "/multipart-proof",
            data={"caption": "caf\u00e9"},
            files={"file": ("notes.txt", content, "text/plain")},
        )
    assert result == {"accepted": True}
    assert calls == [
        ("POST", "/api/ams/multipart-proof", [("caption", None, "caf\u00e9".encode()), ("file", "notes.txt", content)])
    ]


def test_attachment_routes_are_reachable_from_the_public_sdk():
    """The nested resource is wired on AmsAdminClient, not only on the class."""
    with HCSDK(access_token="private-token", ams_base_url_override="https://ams.example.test/api/ams") as sdk:
        assert sdk.ams_admin.sessions.attachments is sdk.ams_admin.sessions.attachments
        assert callable(sdk.ams_admin.sessions.attachments.upload)
