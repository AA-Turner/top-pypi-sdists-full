from __future__ import annotations

import os
import sys
from http import HTTPStatus
from pathlib import Path
from typing import Any, cast
from unittest.mock import AsyncMock, patch

import aiofiles.os
import pytest
from pytest_mock import MockerFixture

import asgi_webdav.provider.file_system as file_system_module
from asgi_webdav.config import Config
from asgi_webdav.constants import (
    DAV_RESERVED_FILE_SUFFIX_TEMPORARY,
    DAV_SYMLINK_CONTENT_TYPE,
    DAV_SYMLINK_RESOURCETYPE_NS,
    DAVDepth,
    DAVMethod,
    DAVPath,
    DAVUser,
)
from asgi_webdav.helpers import generate_etag
from asgi_webdav.provider.file_system import FileSystemProvider
from asgi_webdav.request import DAVRequest
from asgi_webdav.web_dav import WebDAV
from tests.kits.asgi import (
    ASGIRequest,
    ASGIResponse,
    ASGITestClient,
    create_dav_request_object,
    get_webdav_app,
)

USER_NAME = "alice"
USER_PW = "pw"
KEY_PASSWORD = "password"
OUTSIDE_SECRET = b"outside-secret"
OUTSIDE_FILE = "outside.txt"
OUTSIDE_DIR = "outside_dir"
NORMAL_FILE = "normal.txt"
LINK_FILE = "link.txt"
LINK_DIR = "link_dir"
BROKEN_LINK = "broken.txt"
LOOP_LINK = "loop"
SECRET_FILE = "secret.txt"
TREE_DIR = "tree"
LOCK_BODY = (
    b'<?xml version="1.0" encoding="utf-8" ?>'
    b'<D:lockinfo xmlns:D="DAV:">'
    b"<D:lockscope><D:exclusive/></D:lockscope>"
    b"<D:locktype><D:write/></D:locktype>"
    b"<D:owner>owner</D:owner>"
    b"</D:lockinfo>"
)
PROPPATCH_BODY = (
    b'<?xml version="1.0" encoding="utf-8" ?>'
    b'<D:propertyupdate xmlns:D="DAV:" xmlns:X="urn:test">'
    b"<D:set><D:prop><X:tag>value</X:tag></D:prop></D:set>"
    b"</D:propertyupdate>"
)


def _make_provider(
    root: Path,
    *,
    allow_symlinks: bool = False,
    home_dir: bool = False,
    ignore_property_extra: bool = False,
) -> FileSystemProvider:
    return FileSystemProvider(
        config=Config(),
        prefix=DAVPath("/"),
        uri=f"file://{root}",
        home_dir=home_dir,
        read_only=False,
        ignore_property_extra=ignore_property_extra,
        allow_symlinks=allow_symlinks,
    )


def _make_client(
    root: Path,
    *,
    allow_symlinks: bool | None = None,
    home_dir: bool = False,
    permissions: list[str] | None = None,
) -> ASGITestClient:
    provider: dict[str, Any] = {
        "prefix": "/~" if home_dir else "/",
        "uri": f"file://{root}",
        "ignore_property_extra": False,
    }
    if allow_symlinks is not None:
        provider["allow_symlinks"] = allow_symlinks
    if home_dir:
        provider["home_dir"] = True

    config = {
        "account_mapping": [
            {
                "username": USER_NAME,
                KEY_PASSWORD: USER_PW,
                "permissions": permissions if permissions is not None else ["+"],
            }
        ],
        "provider_mapping": [provider],
    }
    return ASGITestClient(get_webdav_app(config_object=config))


def _auth_headers() -> dict[bytes, bytes]:
    return ASGITestClient.create_basic_authorization_headers(USER_NAME, USER_PW)


async def _http(
    client: ASGITestClient,
    method: DAVMethod,
    path: str,
    *,
    headers: dict[bytes, bytes] | None = None,
    data: bytes = b"",
) -> ASGIResponse:
    request_headers = _auth_headers()
    if headers:
        request_headers.update(headers)
    client.request = ASGIRequest(method, path, request_headers, data)
    return await client._call_method()


def _make_requests(root: Path) -> tuple[Path, Path, Path]:
    root.mkdir(exist_ok=True)
    outside_file = root.parent / OUTSIDE_FILE
    outside_file.write_bytes(OUTSIDE_SECRET)
    outside_dir = root.parent / OUTSIDE_DIR
    outside_dir.mkdir(exist_ok=True)
    (outside_dir / SECRET_FILE).write_bytes(b"secret-content")

    (root / NORMAL_FILE).write_bytes(b"normal")
    link_file = root / LINK_FILE
    link_file.symlink_to(outside_file)
    link_dir = root / LINK_DIR
    link_dir.symlink_to(outside_dir, target_is_directory=True)
    broken = root / BROKEN_LINK
    broken.symlink_to(root.parent / "missing-target")
    loop = root / LOOP_LINK
    loop.symlink_to(root, target_is_directory=True)
    return outside_file, outside_dir, root


def _make_propfind_request(path: str = "/", depth: str = "1") -> DAVRequest:
    request = create_dav_request_object(
        method=DAVMethod.PROPFIND,
        path=path,
        headers={"depth": depth},
    )
    request.dist_src_path = DAVPath(path)
    request.user = DAVUser(USER_NAME, USER_PW, ["+"], False)
    return request


async def _run_transfer_preflight(
    provider: FileSystemProvider,
    request: DAVRequest,
    mode: file_system_module._FsTransferMode,
) -> file_system_module._FsTransferPrecheck:
    return await file_system_module._copy_move_preflight_async(
        provider.root_path,
        provider._get_fs_relative_path(request.dist_src_path, USER_NAME),
        provider._get_fs_relative_path(request.dist_dst_path, USER_NAME),
        request.depth,
        request.overwrite,
        mode,
    )


@pytest.mark.asyncio
async def test_default_forbidden_propfind_placeholder_properties(
    tmp_path: Path,
) -> None:
    root = tmp_path / "root"
    outside_file, outside_dir, _ = _make_requests(root)
    provider = _make_provider(root)

    result = await provider._do_propfind(_make_propfind_request("/", "infinity"))
    assert DAVPath(f"/{NORMAL_FILE}") in result
    assert DAVPath(f"/{LINK_DIR}/{SECRET_FILE}") not in result
    assert DAVPath(f"/{LOOP_LINK}/{NORMAL_FILE}") not in result
    assert DAVPath(f"/{LINK_FILE}") in result
    assert DAVPath(f"/{LINK_DIR}") in result
    assert DAVPath(f"/{BROKEN_LINK}") in result

    for name in (LINK_FILE, LINK_DIR, BROKEN_LINK, LOOP_LINK):
        path = DAVPath(f"/{name}")
        prop = result[path]
        assert prop.is_symlink is True
        assert prop.is_collection is False
        assert prop.basic_data.content_type == DAV_SYMLINK_CONTENT_TYPE
        assert prop.basic_data.content_length == 0
        assert prop.basic_data.etag == generate_etag(0, os.lstat(root / name).st_mtime)
        assert prop.extra_data == {}

    assert result[DAVPath(f"/{NORMAL_FILE}")].is_symlink is False

    old_etag = result[DAVPath(f"/{LINK_FILE}")].basic_data.etag
    outside_file.write_bytes(b"changed-target")
    os.utime(outside_file, (1, 1))
    result2 = await provider._do_propfind(_make_propfind_request("/", "1"))
    assert result2[DAVPath(f"/{LINK_FILE}")].basic_data.etag == old_etag

    assert outside_dir.joinpath(SECRET_FILE).exists()


@pytest.mark.asyncio
async def test_default_forbidden_propfind_direct_and_intermediate(
    tmp_path: Path,
) -> None:
    root = tmp_path / "root"
    _make_requests(root)
    provider = _make_provider(root)

    direct_file = await provider._do_propfind(
        _make_propfind_request(f"/{LINK_FILE}", "0")
    )
    assert set(direct_file) == {DAVPath(f"/{LINK_FILE}")}
    assert direct_file[DAVPath(f"/{LINK_FILE}")].is_symlink is True

    direct_dir = await provider._do_propfind(
        _make_propfind_request(f"/{LINK_DIR}", "infinity")
    )
    assert set(direct_dir) == {DAVPath(f"/{LINK_DIR}")}

    intermediate = await provider._do_propfind(
        _make_propfind_request(f"/{LINK_DIR}/{SECRET_FILE}", "0")
    )
    assert intermediate == {}


@pytest.mark.asyncio
async def test_default_forbidden_etag_does_not_stat_target(
    tmp_path: Path, mocker: MockerFixture
) -> None:
    root = tmp_path / "root"
    _make_requests(root)
    provider = _make_provider(root)
    prop = (await provider._do_propfind(_make_propfind_request(f"/{LINK_FILE}", "0")))[
        DAVPath(f"/{LINK_FILE}")
    ]
    expected_etag = prop.basic_data.etag

    mocker.patch.object(
        aiofiles.os, "stat", side_effect=AssertionError("must not stat target")
    )
    assert (
        await provider._get_res_etag_from_res_dist_path(
            DAVPath(f"/{LINK_FILE}"), USER_NAME
        )
        == expected_etag
    )
    request = create_dav_request_object(method=DAVMethod.GET, path=f"/{LINK_FILE}")
    request.dist_src_path = DAVPath(f"/{LINK_FILE}")
    request.user = DAVUser(USER_NAME, USER_PW, ["+"], False)
    assert await provider._get_res_etag(request) == expected_etag


@pytest.mark.asyncio
async def test_default_forbidden_http_access_and_mutations(
    tmp_path: Path,
) -> None:
    root = tmp_path / "root"
    outside_file, outside_dir, _ = _make_requests(root)
    client = _make_client(root)

    response = await _http(client, DAVMethod.GET, f"/{LINK_FILE}")
    assert response.status_code == HTTPStatus.FORBIDDEN
    response = await _http(client, DAVMethod.HEAD, f"/{LINK_FILE}")
    assert response.status_code == HTTPStatus.FORBIDDEN
    response = await _http(client, DAVMethod.GET, f"/{LINK_DIR}/{SECRET_FILE}")
    assert response.status_code == HTTPStatus.FORBIDDEN

    response = await _http(client, DAVMethod.PUT, f"/{LINK_FILE}", data=b"replacement")
    assert response.status_code == HTTPStatus.FORBIDDEN
    assert outside_file.read_bytes() == OUTSIDE_SECRET
    assert list(root.glob("*.davtmp")) == []

    response = await _http(client, DAVMethod.PUT, f"/{LINK_DIR}/new.txt", data=b"new")
    assert response.status_code == HTTPStatus.FORBIDDEN
    assert not outside_dir.joinpath("new.txt").exists()

    response = await _http(client, DAVMethod.MKCOL, f"/{LINK_DIR}/newdir")
    assert response.status_code == HTTPStatus.FORBIDDEN
    assert not outside_dir.joinpath("newdir").exists()

    response = await _http(client, DAVMethod.MKCOL, "/newdir")
    assert response.status_code == HTTPStatus.CREATED
    assert root.joinpath("newdir").is_dir()

    response = await _http(
        client,
        DAVMethod.COPY,
        f"/{LINK_FILE}",
        headers={b"destination": b"/copy.txt"},
    )
    assert response.status_code == HTTPStatus.FORBIDDEN
    assert not root.joinpath("copy.txt").exists()

    response = await _http(
        client,
        DAVMethod.COPY,
        f"/{NORMAL_FILE}",
        headers={b"destination": f"/{LINK_DIR}/copy.txt".encode()},
    )
    assert response.status_code == HTTPStatus.FORBIDDEN
    assert not outside_dir.joinpath("copy.txt").exists()

    response = await _http(
        client,
        DAVMethod.MOVE,
        f"/{LINK_FILE}",
        headers={b"destination": b"/moved.txt"},
    )
    assert response.status_code == HTTPStatus.FORBIDDEN
    assert root.joinpath(LINK_FILE).is_symlink()
    assert not root.joinpath("moved.txt").exists()

    response = await _http(
        client, DAVMethod.PROPPATCH, f"/{LINK_FILE}", data=PROPPATCH_BODY
    )
    assert response.status_code == HTTPStatus.FORBIDDEN

    response = await _http(client, DAVMethod.DELETE, f"/{LINK_DIR}/{SECRET_FILE}")
    assert response.status_code == HTTPStatus.FORBIDDEN
    assert outside_dir.joinpath(SECRET_FILE).exists()

    response = await _http(
        client,
        DAVMethod.PROPFIND,
        "/",
        headers={b"depth": b"1"},
    )
    assert response.status_code == HTTPStatus.MULTI_STATUS
    assert f'xmlns:A="{DAV_SYMLINK_RESOURCETYPE_NS}"'.encode() in response.data
    assert b"<A:symlink" in response.data
    assert DAV_SYMLINK_CONTENT_TYPE.encode() in response.data


@pytest.mark.asyncio
async def test_directory_browser_marks_symlink_placeholder(tmp_path: Path) -> None:
    root = tmp_path / "root"
    _make_requests(root)
    provider = _make_provider(root)
    properties = await provider._do_propfind(_make_propfind_request("/", "1"))
    html = await WebDAV(Config())._create_dir_browser_content(
        "Mozilla/5.0", DAVPath("/"), properties
    )
    assert f"/{LINK_FILE}".encode() in html
    assert b"(symlink)" in html


@pytest.mark.asyncio
async def test_default_forbidden_delete_semantics(tmp_path: Path) -> None:
    root = tmp_path / "root"
    outside_file, outside_dir, _ = _make_requests(root)
    tree = root / TREE_DIR
    tree.mkdir()
    (tree / NORMAL_FILE).write_text("x", encoding="utf-8")
    (tree / LINK_DIR).symlink_to(outside_dir, target_is_directory=True)
    nested = tree / "nested"
    nested.mkdir()
    (nested / NORMAL_FILE).write_text("nested", encoding="utf-8")
    client = _make_client(root)

    response = await _http(client, DAVMethod.DELETE, f"/{LINK_FILE}")
    assert response.status_code == HTTPStatus.NO_CONTENT
    assert not os.path.lexists(root / LINK_FILE)
    assert outside_file.read_bytes() == OUTSIDE_SECRET

    response = await _http(client, DAVMethod.DELETE, f"/{LINK_DIR}")
    assert response.status_code == HTTPStatus.NO_CONTENT
    assert not os.path.lexists(root / LINK_DIR)
    assert outside_dir.joinpath(SECRET_FILE).exists()

    response = await _http(client, DAVMethod.DELETE, f"/{BROKEN_LINK}")
    assert response.status_code == HTTPStatus.NO_CONTENT
    assert not os.path.lexists(root / BROKEN_LINK)

    response = await _http(client, DAVMethod.DELETE, f"/{TREE_DIR}")
    assert response.status_code == HTTPStatus.NO_CONTENT
    assert not root.joinpath(TREE_DIR).exists()
    assert outside_dir.joinpath(SECRET_FILE).exists()

    response = await _http(client, DAVMethod.DELETE, f"/{NORMAL_FILE}")
    assert response.status_code == HTTPStatus.NO_CONTENT
    assert not root.joinpath(NORMAL_FILE).exists()


@pytest.mark.asyncio
async def test_default_forbidden_copy_move_scope_and_preflight(
    tmp_path: Path,
) -> None:
    root = tmp_path / "root"
    outside_file, outside_dir, _ = _make_requests(root)
    src_dir = root / "src_dir"
    src_dir.mkdir()
    (src_dir / NORMAL_FILE).write_text("x", encoding="utf-8")
    (src_dir / LINK_FILE).symlink_to(outside_file)
    nested_dir = src_dir / "nested"
    nested_dir.mkdir()
    (nested_dir / LINK_FILE).symlink_to(outside_file)

    dst_dir = root / "dst_dir"
    dst_dir.mkdir()
    (dst_dir / "source.txt").symlink_to(outside_file)

    client = _make_client(root)

    # single file copied into a directory whose target name is a symlink
    src_file = root / "source.txt"
    src_file.write_text("source", encoding="utf-8")
    response = await _http(
        client,
        DAVMethod.COPY,
        "/source.txt",
        headers={b"destination": b"/dst_dir/"},
    )
    assert response.status_code == HTTPStatus.FORBIDDEN
    assert outside_file.read_bytes() == OUTSIDE_SECRET

    for depth, expected in (
        ("0", HTTPStatus.CREATED),
        ("1", HTTPStatus.FORBIDDEN),
        ("infinity", HTTPStatus.FORBIDDEN),
    ):
        destination = f"/out_dir_{depth}".encode()
        response = await _http(
            client,
            DAVMethod.COPY,
            "/src_dir",
            headers={b"destination": destination, b"depth": depth.encode()},
        )
        assert response.status_code == expected
        if expected == HTTPStatus.CREATED:
            out_dir = root / f"out_dir_{depth}"
            assert out_dir.is_dir()
            assert not (out_dir / LINK_FILE).exists()
        else:
            assert not root.joinpath(f"out_dir_{depth}").exists()

    response = await _http(
        client,
        DAVMethod.MOVE,
        "/src_dir",
        headers={b"destination": b"/moved_dir"},
    )
    assert response.status_code == HTTPStatus.FORBIDDEN
    assert src_dir.exists()
    assert not root.joinpath("moved_dir").exists()

    # destination overwrite tree with a symlink is rejected before rmtree
    response = await _http(
        client,
        DAVMethod.MOVE,
        "/source.txt",
        headers={b"destination": b"/dst_dir"},
    )
    assert response.status_code == HTTPStatus.FORBIDDEN
    assert outside_file.read_bytes() == OUTSIDE_SECRET

    # normal copy/move success paths and nested-tree scan
    normal_source = root / "normal_source.txt"
    normal_source.write_text("normal", encoding="utf-8")
    response = await _http(
        client,
        DAVMethod.COPY,
        "/normal_source.txt",
        headers={b"destination": b"/normal_copy.txt"},
    )
    assert response.status_code == HTTPStatus.CREATED
    assert root.joinpath("normal_copy.txt").read_text(encoding="utf-8") == "normal"

    clean_dir = root / "clean_dir"
    clean_dir.mkdir()
    response = await _http(
        client,
        DAVMethod.COPY,
        "/normal_source.txt",
        headers={b"destination": b"/clean_dir/"},
    )
    assert response.status_code == HTTPStatus.NO_CONTENT
    assert clean_dir.joinpath("normal_source.txt").exists()

    clean_dst = root / "clean_dst"
    clean_dst.mkdir()
    clean_src = root / "clean_src"
    clean_src.mkdir()
    (clean_src / NORMAL_FILE).write_text("x", encoding="utf-8")
    response = await _http(
        client,
        DAVMethod.COPY,
        "/clean_src",
        headers={b"destination": b"/clean_dst", b"depth": b"infinity"},
    )
    assert response.status_code == HTTPStatus.NO_CONTENT
    assert clean_dst.joinpath(NORMAL_FILE).exists()

    nested_only_src = root / "nested_only_src"
    nested_only_sub = nested_only_src / "sub"
    nested_only_sub.mkdir(parents=True)
    (nested_only_sub / LINK_FILE).symlink_to(outside_file)
    response = await _http(
        client,
        DAVMethod.COPY,
        "/nested_only_src",
        headers={b"destination": b"/nested_only_dst", b"depth": b"infinity"},
    )
    assert response.status_code == HTTPStatus.FORBIDDEN
    assert not root.joinpath("nested_only_dst").exists()

    move_source = root / "move_source.txt"
    move_source.write_text("move", encoding="utf-8")
    response = await _http(
        client,
        DAVMethod.MOVE,
        "/move_source.txt",
        headers={b"destination": b"/move_dest.txt"},
    )
    assert response.status_code == HTTPStatus.CREATED
    assert root.joinpath("move_dest.txt").read_text(encoding="utf-8") == "move"

    response = await _http(
        client,
        DAVMethod.COPY,
        "/missing_source.txt",
        headers={b"destination": b"/missing_copy.txt"},
    )
    assert response.status_code == HTTPStatus.NOT_FOUND

    clean_dir_with_sidecar = root / "clean_dir_with_sidecar"
    clean_dir_with_sidecar.mkdir()
    (clean_dir_with_sidecar / "normal_source.txt.davext").symlink_to(
        tmp_path / "outside_sidecar.davext"
    )
    response = await _http(
        client,
        DAVMethod.COPY,
        "/normal_source.txt",
        headers={b"destination": b"/clean_dir_with_sidecar/"},
    )
    assert response.status_code == HTTPStatus.FORBIDDEN

    clean_dst_with_link = root / "clean_dst_with_link"
    clean_dst_with_link.mkdir()
    (clean_dst_with_link / LINK_FILE).symlink_to(outside_file)
    response = await _http(
        client,
        DAVMethod.COPY,
        "/clean_src",
        headers={b"destination": b"/clean_dst_with_link", b"depth": b"infinity"},
    )
    assert response.status_code == HTTPStatus.NO_CONTENT
    assert (clean_dst_with_link / LINK_FILE).is_symlink()

    clean_dst_with_mirror_link = root / "clean_dst_with_mirror_link"
    clean_dst_with_mirror_link.mkdir()
    (clean_dst_with_mirror_link / NORMAL_FILE).symlink_to(outside_file)
    response = await _http(
        client,
        DAVMethod.COPY,
        "/clean_src",
        headers={
            b"destination": b"/clean_dst_with_mirror_link",
            b"depth": b"infinity",
        },
    )
    assert response.status_code == HTTPStatus.FORBIDDEN
    assert outside_file.read_bytes() == OUTSIDE_SECRET

    # sidecar symlink preflight
    sidecar_target = tmp_path / "sidecar.json"
    sidecar_target.write_text('{"property": []}', encoding="utf-8")
    sidecar = root / "source.txt.davext"
    sidecar.symlink_to(sidecar_target)
    response = await _http(
        client,
        DAVMethod.COPY,
        "/source.txt",
        headers={b"destination": b"/copy.txt"},
    )
    assert response.status_code == HTTPStatus.FORBIDDEN
    assert not root.joinpath("copy.txt").exists()

    dest_sidecar_target = tmp_path / "dest_sidecar_target.davext"
    dest_sidecar_target.write_text("{}", encoding="utf-8")
    root.joinpath("dest_sidecar.txt.davext").symlink_to(dest_sidecar_target)
    response = await _http(
        client,
        DAVMethod.COPY,
        "/normal_source.txt",
        headers={b"destination": b"/dest_sidecar.txt"},
    )
    assert response.status_code == HTTPStatus.FORBIDDEN


@pytest.mark.asyncio
async def test_default_forbidden_sidecar_and_if_precedence(
    tmp_path: Path, mocker: MockerFixture
) -> None:
    root = tmp_path / "root"
    outside_file, _, _ = _make_requests(root)
    outside_sidecar = tmp_path / "outside.davext"
    outside_sidecar.write_text(
        '{"property": [[["urn:test", "tag"], "secret"]]}', encoding="utf-8"
    )
    root.joinpath(f"{NORMAL_FILE}.davext").symlink_to(outside_sidecar)
    provider = _make_provider(root)
    spy = mocker.spy(file_system_module, "_load_extra_property_sync")
    result = await provider._do_propfind(_make_propfind_request("/", "1"))
    assert result[DAVPath(f"/{NORMAL_FILE}")].extra_data == {}
    called_paths = [call.args[0] for call in spy.call_args_list]
    assert root.joinpath(f"{NORMAL_FILE}.davext") not in called_paths

    client = _make_client(root)
    response = await _http(
        client, DAVMethod.PROPPATCH, f"/{NORMAL_FILE}", data=PROPPATCH_BODY
    )
    assert response.status_code == HTTPStatus.FORBIDDEN
    assert outside_sidecar.read_text(encoding="utf-8") == (
        '{"property": [[["urn:test", "tag"], "secret"]]}'
    )

    etag = await provider._get_res_etag_from_res_dist_path(
        DAVPath(f"/{LINK_FILE}"), USER_NAME
    )
    response = await _http(
        client,
        DAVMethod.PUT,
        f"/{LINK_FILE}",
        headers={b"if": f"([{etag}])".encode()},
        data=b"new",
    )
    assert response.status_code == HTTPStatus.FORBIDDEN

    response = await _http(
        client,
        DAVMethod.PUT,
        f"/{LINK_FILE}",
        headers={b"if": b'([W/"bad"])'},
        data=b"new",
    )
    assert response.status_code == HTTPStatus.PRECONDITION_FAILED
    assert outside_file.read_bytes() == OUTSIDE_SECRET


@pytest.mark.asyncio
async def test_allow_symlinks_get_returns_target_content(tmp_path: Path) -> None:
    root = tmp_path / "root"
    _make_requests(root)
    provider = _make_provider(root, allow_symlinks=True)
    request = create_dav_request_object(method=DAVMethod.GET, path=f"/{LINK_FILE}")
    request.dist_src_path = DAVPath(f"/{LINK_FILE}")
    request.user = DAVUser(USER_NAME, USER_PW, ["+"], False)

    status, basic_data, body, content_range = await provider._do_get(request)
    assert status == HTTPStatus.OK
    assert basic_data is not None
    assert body is not None
    assert content_range is None
    assert b"".join([chunk async for chunk, _ in body]) == OUTSIDE_SECRET


@pytest.mark.asyncio
async def test_allow_symlinks_preserves_current_behavior(tmp_path: Path) -> None:
    root = tmp_path / "root"
    outside_file, _, _ = _make_requests(root)
    client = _make_client(root, allow_symlinks=True)

    response = await _http(
        client, DAVMethod.PROPFIND, "/", headers={b"depth": b"infinity"}
    )
    assert response.status_code == HTTPStatus.MULTI_STATUS
    assert f"/{LINK_DIR}/{SECRET_FILE}".encode() in response.data
    assert b"<A:symlink" not in response.data

    response = await _http(client, DAVMethod.PUT, f"/{LINK_FILE}", data=b"updated")
    assert response.status_code == HTTPStatus.NO_CONTENT
    assert not root.joinpath(LINK_FILE).is_symlink()
    assert root.joinpath(LINK_FILE).read_bytes() == b"updated"
    assert outside_file.read_bytes() == OUTSIDE_SECRET

    response = await _http(
        client,
        DAVMethod.COPY,
        f"/{LINK_DIR}",
        headers={b"destination": b"/copied_dir", b"depth": b"infinity"},
    )
    assert response.status_code == HTTPStatus.CREATED
    assert root.joinpath("copied_dir", SECRET_FILE).read_bytes() == b"secret-content"

    link_copy_src = root / "link_copy_src"
    link_copy_src.symlink_to(outside_file)
    response = await _http(
        client,
        DAVMethod.COPY,
        "/link_copy_src",
        headers={b"destination": b"/copied.txt"},
    )
    assert response.status_code == HTTPStatus.CREATED
    assert not root.joinpath("copied.txt").is_symlink()
    assert root.joinpath("copied.txt").read_bytes() == OUTSIDE_SECRET

    # legacy DELETE behavior remains unchanged in allow mode
    delete_file = root / "allow_delete.txt"
    delete_file.write_text("delete", encoding="utf-8")
    delete_dir = root / "allow_delete_dir"
    delete_dir.mkdir()
    (delete_dir / NORMAL_FILE).write_text("x", encoding="utf-8")
    move_src = root / "allow_move.txt"
    move_src.write_text("move", encoding="utf-8")

    response = await _http(
        client,
        DAVMethod.MOVE,
        "/allow_move.txt",
        headers={b"destination": b"/allow_moved.txt"},
    )
    assert response.status_code == HTTPStatus.CREATED
    assert root.joinpath("allow_moved.txt").read_text(encoding="utf-8") == "move"
    assert not move_src.exists()

    response = await _http(client, DAVMethod.DELETE, "/allow_delete.txt")
    assert response.status_code == HTTPStatus.NO_CONTENT
    assert not delete_file.exists()
    response = await _http(client, DAVMethod.DELETE, "/allow_delete_dir")
    assert response.status_code == HTTPStatus.NO_CONTENT
    assert not delete_dir.exists()
    response = await _http(client, DAVMethod.DELETE, "/allow_missing.txt")
    assert response.status_code == HTTPStatus.NOT_FOUND


@pytest.mark.asyncio
async def test_default_forbidden_lock_and_delete_placeholder(tmp_path: Path) -> None:
    root = tmp_path / "root"
    outside_file, _, _ = _make_requests(root)
    client = _make_client(root)

    response = await _http(
        client,
        DAVMethod.LOCK,
        f"/{LINK_FILE}",
        headers={b"depth": b"0"},
        data=LOCK_BODY,
    )
    assert response.status_code == HTTPStatus.OK
    response_headers = dict(response.headers)
    lock_token = response_headers[b"lock-token"]
    assert lock_token.startswith(b"opaquelocktoken:")

    response = await _http(client, DAVMethod.DELETE, f"/{LINK_FILE}")
    assert response.status_code == HTTPStatus.LOCKED

    response = await _http(
        client,
        DAVMethod.DELETE,
        f"/{LINK_FILE}",
        headers={b"if": b"(<" + lock_token + b">)"},
    )
    assert response.status_code == HTTPStatus.NO_CONTENT
    assert not os.path.lexists(root / LINK_FILE)
    assert outside_file.read_bytes() == OUTSIDE_SECRET


@pytest.mark.asyncio
async def test_home_dir_username_symlink_rejected(tmp_path: Path) -> None:
    homes = tmp_path / "homes"
    homes.mkdir()
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "home.txt").write_text("outside", encoding="utf-8")
    homes.joinpath(USER_NAME).symlink_to(outside, target_is_directory=True)
    client = _make_client(homes, home_dir=True)

    response = await _http(client, DAVMethod.GET, "/~/home.txt")
    assert response.status_code == HTTPStatus.FORBIDDEN
    response = await _http(client, DAVMethod.PROPFIND, "/~", headers={b"depth": b"0"})
    assert response.status_code == HTTPStatus.FORBIDDEN
    response = await _http(client, DAVMethod.PUT, "/~/home.txt", data=b"new")
    assert response.status_code == HTTPStatus.FORBIDDEN
    response = await _http(
        client,
        DAVMethod.LOCK,
        "/~/home.txt",
        headers={b"depth": b"0"},
        data=LOCK_BODY,
    )
    assert response.status_code == HTTPStatus.FORBIDDEN
    response = await _http(
        client,
        DAVMethod.UNLOCK,
        "/~/home.txt",
        headers={
            b"lock-token": b"<opaquelocktoken:00000000-0000-0000-0000-000000000000>"
        },
    )
    assert response.status_code == HTTPStatus.FORBIDDEN
    assert (outside / "home.txt").read_text(encoding="utf-8") == "outside"


@pytest.mark.asyncio
async def test_path_lstat_oserror_fails_closed(
    tmp_path: Path, mocker: MockerFixture
) -> None:
    root = tmp_path / "root"
    root.mkdir()
    target = root / NORMAL_FILE
    target.write_bytes(b"normal")
    provider = _make_provider(root)
    real_lstat = os.lstat

    def failing_lstat(path: os.PathLike[str] | str) -> os.stat_result:
        if Path(path) == target:
            raise PermissionError("denied")
        return real_lstat(path)

    mocker.patch("os.lstat", side_effect=failing_lstat)
    request = create_dav_request_object(method=DAVMethod.GET, path=f"/{NORMAL_FILE}")
    request.dist_src_path = DAVPath(f"/{NORMAL_FILE}")
    request.user = DAVUser(USER_NAME, USER_PW, ["+"], False)

    status, basic_data, body, content_range = await provider._do_get(request)
    assert (status, basic_data, body, content_range) == (403, None, None, None)

    result = await provider._do_propfind(_make_propfind_request(f"/{NORMAL_FILE}", "0"))
    assert result == {}


@pytest.mark.asyncio
async def test_symlink_helpers_and_lock_hooks(
    tmp_path: Path, mocker: MockerFixture
) -> None:
    root = tmp_path / "root"
    _make_requests(root)
    provider = _make_provider(root)
    allow_provider = _make_provider(root, allow_symlinks=True)
    request = create_dav_request_object(method=DAVMethod.LOCK, path=f"/{LINK_FILE}")
    request.dist_src_path = DAVPath(f"/{LINK_FILE}")
    request.user = DAVUser(USER_NAME, USER_PW, ["+"], False)

    assert (
        await provider._check_fs_path_symlinks(DAVPath(f"/{LINK_FILE}"), USER_NAME)
    ).state is file_system_module._FsSymlinkState.FINAL
    assert (
        await allow_provider._check_fs_path_symlinks(
            DAVPath(f"/{LINK_FILE}"), USER_NAME
        )
    ).state is file_system_module._FsSymlinkState.NONE
    assert (
        await allow_provider._home_link_forbidden(DAVPath(f"/{LINK_FILE}"), USER_NAME)
        is False
    )
    assert (
        await provider._home_link_forbidden(DAVPath(f"/{LINK_FILE}"), USER_NAME)
        is False
    )

    assert await provider._parent_collection_exists(request, DAVPath("/")) is True
    assert (
        await provider._parent_collection_exists(request, DAVPath(f"/{LINK_DIR}"))
        is False
    )
    assert await provider._lock_target_exists(request, DAVPath(f"/{LINK_FILE}")) is True
    assert (
        await provider._lock_target_exists(
            request, DAVPath(f"/{LINK_DIR}/{SECRET_FILE}")
        )
        is False
    )
    assert await provider._lock_target_exists(request, DAVPath("/missing")) is False

    assert (
        await allow_provider._parent_collection_exists(request, DAVPath(f"/{LINK_DIR}"))
        is True
    )
    assert (
        await allow_provider._parent_collection_exists(request, DAVPath("/missing"))
        is False
    )
    assert (
        await allow_provider._lock_target_exists(request, DAVPath(f"/{LINK_FILE}"))
        is True
    )
    assert (
        await allow_provider._lock_target_exists(request, DAVPath("/missing")) is False
    )

    with pytest.raises(FileNotFoundError):
        await provider._get_res_etag_from_res_dist_path(
            DAVPath(f"/{LINK_DIR}/{SECRET_FILE}"), USER_NAME
        )
    assert await provider._do_propfind(_make_propfind_request("/missing", "0")) == {}
    assert await provider._fs_delete(DAVPath("/missing"), USER_NAME) == 404

    with patch.object(
        file_system_module, "_lstat_async", AsyncMock(side_effect=PermissionError("x"))
    ):
        assert await provider._fs_delete(DAVPath(f"/{NORMAL_FILE}"), USER_NAME) == 403

    copy_request = create_dav_request_object(
        method=DAVMethod.COPY, path=f"/{NORMAL_FILE}"
    )
    copy_request.dist_src_path = DAVPath(f"/{NORMAL_FILE}")
    copy_request.dist_dst_path = DAVPath("/copy_dest.txt")
    copy_request.user = DAVUser(USER_NAME, USER_PW, ["+"], False)

    precheck = await _run_transfer_preflight(
        provider, copy_request, file_system_module._FsTransferMode.COPY
    )
    assert precheck.status is None
    assert precheck.src_is_dir is False
    assert precheck.dst_existed is False

    outside_sidecar = tmp_path / "outside2.davext"
    outside_sidecar.write_text("{}", encoding="utf-8")
    copy_source = root / "copy_source.txt"
    copy_source.write_text("x", encoding="utf-8")
    copy_source.with_name(f"{copy_source.name}.davext").symlink_to(outside_sidecar)
    await provider._copy_property_file(copy_source, root / "copy_dest.txt")
    assert not os.path.lexists(root / "copy_dest.txt.davext")
    await provider._move_property_file(copy_source, root / "move_dest.txt")
    assert not os.path.lexists(root / "move_dest.txt.davext")

    plain_source = root / "plain_source.txt"
    plain_source.write_text("x", encoding="utf-8")
    await provider._copy_property_file(plain_source, root / "plain_copy.txt")
    await provider._move_property_file(plain_source, root / "plain_move.txt")
    await allow_provider._copy_property_file(plain_source, root / "allow_copy.txt")
    await allow_provider._move_property_file(plain_source, root / "allow_move.txt")

    lstat_error_source = root / "lstat_error_source.txt"
    lstat_error_source.write_text("x", encoding="utf-8")
    with patch.object(
        file_system_module, "_lstat_async", AsyncMock(side_effect=PermissionError("x"))
    ):
        await provider._copy_property_file(
            lstat_error_source, root / "lstat_error_copy.txt"
        )
    assert not os.path.lexists(root / "lstat_error_copy.txt.davext")

    state = file_system_module._FsSymlinkState
    assert not file_system_module._FsPathCheck(state.NONE).is_blocked
    assert not file_system_module._FsPathCheck(state.FINAL).blocks_components
    assert file_system_module._FsPathCheck(state.FINAL).is_blocked
    assert file_system_module._FsPathCheck(state.INTERMEDIATE).blocks_components

    sidecar_source = root / "with_sidecar.txt"
    sidecar_source.write_text("data", encoding="utf-8")
    sidecar_source.with_name("with_sidecar.txt.davext").write_text(
        '{"property": [[["urn:test", "tag"], "value"]]}', encoding="utf-8"
    )
    root.joinpath("copied_sidecar.txt.davext").write_text("{}", encoding="utf-8")
    await provider._copy_property_file(sidecar_source, root / "copied_sidecar.txt")
    assert root.joinpath("copied_sidecar.txt.davext").read_text(encoding="utf-8") == (
        '{"property": [[["urn:test", "tag"], "value"]]}'
    )
    root.joinpath("moved_sidecar.txt.davext").write_text("{}", encoding="utf-8")
    await provider._move_property_file(sidecar_source, root / "moved_sidecar.txt")
    assert root.joinpath("moved_sidecar.txt.davext").read_text(encoding="utf-8") == (
        '{"property": [[["urn:test", "tag"], "value"]]}'
    )


def test_symlink_helpers_fail_closed(tmp_path: Path, mocker: MockerFixture) -> None:
    root = tmp_path / "root"
    root.mkdir()
    normal = root / "normal.txt"
    normal.write_text("x", encoding="utf-8")
    stat_result = os.lstat(normal)

    class _PathJunctionError:
        def is_junction(self) -> bool:
            raise OSError("x")

    assert file_system_module._lstat_is_symlink_or_junction(
        cast("Path", _PathJunctionError()), stat_result
    )

    class _FakeEntry:
        def is_symlink(self) -> bool:
            return False

        def is_junction(self) -> bool:
            raise OSError("x")

    assert (
        file_system_module._entry_is_symlink_or_junction(
            cast("os.DirEntry[str]", _FakeEntry())
        )
        is True
    )

    with patch("os.lstat", side_effect=PermissionError("x")):
        assert file_system_module._is_symlink_or_junction_path_sync(normal) is True

    with patch("os.scandir", side_effect=OSError("x")):
        assert file_system_module._tree_has_symlink_sync(root) is True

    fake_entry = mocker.MagicMock()
    fake_entry.is_symlink.return_value = False
    fake_entry.is_junction.return_value = False
    fake_entry.stat.side_effect = OSError("x")
    scandir = mocker.MagicMock()
    scandir.__enter__.return_value = [fake_entry]
    scandir.__exit__.return_value = False
    with patch("os.scandir", return_value=scandir):
        assert file_system_module._tree_has_symlink_sync(root) is True

    provider = _make_provider(root)
    policy = provider.build_propfind_policy(_make_propfind_request("/", "0"))
    with patch("os.lstat", side_effect=PermissionError("x")):
        scan_result = file_system_module._scan_propfind_sync(
            DAVPath("/"), root, policy, DAVDepth.ZERO, detect_symlinks=True
        )
    assert scan_result.missing is True
    with patch("os.stat", side_effect=PermissionError("x")):
        scan_result = file_system_module._scan_propfind_sync(
            DAVPath("/"), root, policy, DAVDepth.ZERO, detect_symlinks=False
        )
    assert scan_result.missing is True

    link = root / "u"
    link.symlink_to(normal)
    with patch("os.unlink", side_effect=PermissionError("x")):
        with pytest.raises(PermissionError):
            file_system_module._unlink_symlink_sync(link)
    with (
        patch.object(os, "name", "nt"),
        patch("os.unlink", side_effect=PermissionError("x")),
        patch("os.rmdir") as rmdir,
    ):
        file_system_module._unlink_symlink_sync(link)
        rmdir.assert_called_once_with(link)

    with patch("os.scandir", side_effect=OSError("x")):
        assert file_system_module._tree_has_destination_symlink_sync(root, root)
    link_root = tmp_path / "link_root"
    link_root.mkdir()
    (link_root / "link").symlink_to(normal)
    assert file_system_module._tree_has_destination_symlink_sync(
        link_root, tmp_path / "missing_dest"
    )

    class _EntryIsSymlinkError:
        def is_symlink(self) -> bool:
            raise OSError("x")

    assert file_system_module._entry_is_symlink_or_junction(
        cast("os.DirEntry[str]", _EntryIsSymlinkError())
    )


class _FakeStat:
    def __init__(
        self,
        st_mode: int,
        *,
        attributes: int = 0,
        reparse_tag: int = 0,
    ) -> None:
        self.st_mode = st_mode
        self.st_file_attributes = attributes
        self.st_reparse_tag = reparse_tag


class _FakeDirEntryNoJunction:
    def __init__(self, stat_result: os.stat_result) -> None:
        self._stat_result = stat_result

    def is_symlink(self) -> bool:
        return False

    def stat(self, *, follow_symlinks: bool = True) -> os.stat_result:
        return self._stat_result


def test_junction_detection_python311_fallback(tmp_path: Path) -> None:
    normal_stat = os.lstat(tmp_path)
    junction_stat = cast(
        "os.stat_result",
        _FakeStat(
            normal_stat.st_mode,
            attributes=file_system_module._FILE_ATTRIBUTE_REPARSE_POINT,
            reparse_tag=file_system_module._IO_REPARSE_TAG_MOUNT_POINT,
        ),
    )
    other_reparse_stat = cast(
        "os.stat_result",
        _FakeStat(
            normal_stat.st_mode,
            attributes=file_system_module._FILE_ATTRIBUTE_REPARSE_POINT,
            reparse_tag=0,
        ),
    )
    path_without_is_junction = cast("Path", object())
    assert file_system_module._lstat_is_symlink_or_junction(
        path_without_is_junction, junction_stat
    )
    assert not file_system_module._lstat_is_symlink_or_junction(
        path_without_is_junction, normal_stat
    )
    assert not file_system_module._lstat_is_symlink_or_junction(
        path_without_is_junction, other_reparse_stat
    )

    fake_entry = cast("os.DirEntry[str]", _FakeDirEntryNoJunction(junction_stat))
    with patch.object(os, "name", "nt"):
        assert file_system_module._entry_is_symlink_or_junction(fake_entry)
    with patch.object(os, "name", "posix"):
        assert not file_system_module._entry_is_symlink_or_junction(fake_entry)


@pytest.mark.asyncio
@pytest.mark.skipif(sys.platform != "win32", reason="Windows junction integration")
async def test_windows_junction_placeholder_and_delete(tmp_path: Path) -> None:
    try:
        winapi = __import__("_winapi")
        create_junction = getattr(winapi, "CreateJunction")
    except (ImportError, AttributeError):
        pytest.skip("_winapi.CreateJunction unavailable")

    root = tmp_path / "root"
    root.mkdir()
    target = tmp_path / "target"
    target.mkdir()
    (target / "keep.txt").write_text("keep", encoding="utf-8")
    junction = root / "junction"
    create_junction(str(target), str(junction))

    provider = _make_provider(root)
    result = await provider._do_propfind(_make_propfind_request("/", "1"))
    assert result[DAVPath("/junction")].is_symlink is True

    request = create_dav_request_object(method=DAVMethod.GET, path="/junction")
    request.dist_src_path = DAVPath("/junction")
    request.user = DAVUser(USER_NAME, USER_PW, ["+"], False)
    status, basic_data, body, content_range = await provider._do_get(request)
    assert (status, basic_data, body, content_range) == (403, None, None, None)

    assert await provider._fs_delete(DAVPath("/junction"), USER_NAME) == 204
    with pytest.raises(FileNotFoundError):
        os.lstat(junction)
    assert (target / "keep.txt").read_text(encoding="utf-8") == "keep"

    tree = root / "tree"
    tree.mkdir()
    nested_junction = tree / "nested_junction"
    create_junction(str(target), str(nested_junction))
    assert await provider._fs_delete(DAVPath("/tree"), USER_NAME) == 204
    assert not tree.exists()
    assert (target / "keep.txt").read_text(encoding="utf-8") == "keep"


@pytest.mark.asyncio
async def test_put_rejects_symlink_before_receiving_body(tmp_path: Path) -> None:
    root = tmp_path / "root"
    outside_file, _, _ = _make_requests(root)
    provider = _make_provider(root)

    for relative in (LINK_FILE, f"{LINK_DIR}/new.txt"):
        request = create_dav_request_object(method=DAVMethod.PUT, path=f"/{relative}")
        request.dist_src_path = DAVPath(f"/{relative}")
        request.user = DAVUser(USER_NAME, USER_PW, ["+"], False)
        called = False

        async def receive() -> dict[str, Any]:
            nonlocal called
            called = True
            raise AssertionError("body must not be received for forbidden symlink")

        request.receive = receive  # type: ignore[assignment]
        assert await provider._do_put(request) == 403
        assert called is False

    assert outside_file.read_bytes() == OUTSIDE_SECRET
    assert not root.joinpath(LINK_DIR, "new.txt").exists()
    assert list(root.glob("*.davtmp")) == []


@pytest.mark.asyncio
async def test_copy_move_precondition_priority(tmp_path: Path) -> None:
    root = tmp_path / "root"
    outside_file, _, _ = _make_requests(root)
    existing = root / "existing.txt"
    existing.write_text("existing", encoding="utf-8")
    client = _make_client(root)

    for method in (DAVMethod.COPY, DAVMethod.MOVE):
        response = await _http(
            client,
            method,
            "/missing.txt",
            headers={b"destination": f"/{LINK_FILE}".encode()},
        )
        assert response.status_code == HTTPStatus.NOT_FOUND

        response = await _http(
            client,
            method,
            f"/{LINK_FILE}",
            headers={b"destination": b"/existing.txt", b"overwrite": b"F"},
        )
        assert response.status_code == HTTPStatus.PRECONDITION_FAILED

        response = await _http(
            client,
            method,
            f"/{LINK_FILE}",
            headers={b"destination": b"/existing.txt", b"overwrite": b"T"},
        )
        assert response.status_code == HTTPStatus.FORBIDDEN

    assert outside_file.read_bytes() == OUTSIDE_SECRET
    assert existing.read_text(encoding="utf-8") == "existing"


@pytest.mark.asyncio
async def test_copy_depth1_scope_and_depth0_destination_link(tmp_path: Path) -> None:
    root = tmp_path / "root"
    outside_file, outside_dir, _ = _make_requests(root)
    client = _make_client(root)

    source = root / "depth1_src"
    (source / "nested").mkdir(parents=True)
    (source / "nested" / "inner.txt").write_text("inner", encoding="utf-8")
    (source / "direct.txt").write_text("direct", encoding="utf-8")
    destination = root / "depth1_dst"
    (destination / "nested").mkdir(parents=True)
    (destination / "nested" / LINK_FILE).symlink_to(outside_file)

    response = await _http(
        client,
        DAVMethod.COPY,
        "/depth1_src",
        headers={
            b"destination": b"/depth1_dst",
            b"depth": b"1",
        },
    )
    assert response.status_code == HTTPStatus.NO_CONTENT
    assert (destination / "nested" / LINK_FILE).is_symlink()
    assert (destination / "direct.txt").read_text(encoding="utf-8") == "direct"

    source2 = root / "depth1_src2"
    source2.mkdir()
    (source2 / NORMAL_FILE).write_text("x", encoding="utf-8")
    destination2 = root / "depth1_dst2"
    destination2.mkdir()
    (destination2 / NORMAL_FILE).symlink_to(outside_file)
    response = await _http(
        client,
        DAVMethod.COPY,
        "/depth1_src2",
        headers={
            b"destination": b"/depth1_dst2",
            b"depth": b"1",
        },
    )
    assert response.status_code == HTTPStatus.FORBIDDEN

    destination_link = root / "depth0_dst_link"
    destination_link.symlink_to(outside_dir, target_is_directory=True)
    response = await _http(
        client,
        DAVMethod.COPY,
        "/depth1_src2",
        headers={
            b"destination": b"/depth0_dst_link",
            b"depth": b"0",
        },
    )
    assert response.status_code == HTTPStatus.FORBIDDEN
    assert outside_dir.joinpath(SECRET_FILE).exists()


@pytest.mark.asyncio
async def test_copy_depth_infinity_mirror_and_fail_closed(tmp_path: Path) -> None:
    root = tmp_path / "root"
    outside_file, _, _ = _make_requests(root)
    client = _make_client(root)

    source = root / "deep_src"
    (source / "sub").mkdir(parents=True)
    (source / "sub" / NORMAL_FILE).write_text("x", encoding="utf-8")
    destination = root / "deep_dst"
    (destination / "sub").mkdir(parents=True)
    (destination / "sub" / NORMAL_FILE).symlink_to(outside_file)
    response = await _http(
        client,
        DAVMethod.COPY,
        "/deep_src",
        headers={b"destination": b"/deep_dst", b"depth": b"infinity"},
    )
    assert response.status_code == HTTPStatus.FORBIDDEN

    destination_clean = root / "deep_dst_clean"
    destination_clean.mkdir()
    real_lstat = os.lstat
    failing_path = destination_clean / "sub"

    def failing_lstat(path: os.PathLike[str] | str) -> os.stat_result:
        if Path(path) == failing_path:
            raise PermissionError("denied")
        return real_lstat(path)

    with patch("os.lstat", side_effect=failing_lstat):
        response = await _http(
            client,
            DAVMethod.COPY,
            "/deep_src",
            headers={
                b"destination": b"/deep_dst_clean",
                b"depth": b"infinity",
            },
        )
    assert response.status_code == HTTPStatus.FORBIDDEN


@pytest.mark.asyncio
async def test_copy_move_preflight_lstat_errors_fail_closed(
    tmp_path: Path,
) -> None:
    root = tmp_path / "root"
    root.mkdir()
    source = root / NORMAL_FILE
    source.write_text("x", encoding="utf-8")
    provider = _make_provider(root)
    request = create_dav_request_object(method=DAVMethod.COPY, path=f"/{NORMAL_FILE}")
    request.dist_src_path = DAVPath(f"/{NORMAL_FILE}")
    request.dist_dst_path = DAVPath("/copy_dest.txt")
    request.user = DAVUser(USER_NAME, USER_PW, ["+"], False)
    real_lstat = os.lstat

    source_calls = 0

    def source_error(path: os.PathLike[str] | str) -> os.stat_result:
        nonlocal source_calls
        if Path(path) == source:
            source_calls += 1
            if source_calls == 2:
                raise PermissionError("source")
        return real_lstat(path)

    with patch("os.lstat", side_effect=source_error):
        precheck = await _run_transfer_preflight(
            provider, request, file_system_module._FsTransferMode.COPY
        )
    assert precheck.status == 403

    def parent_error(path: os.PathLike[str] | str) -> os.stat_result:
        if Path(path) == root:
            raise PermissionError("parent")
        return real_lstat(path)

    with patch("os.lstat", side_effect=parent_error):
        precheck = await _run_transfer_preflight(
            provider, request, file_system_module._FsTransferMode.COPY
        )
    assert precheck.status == 403

    destination = root / "copy_dest.txt"
    destination_calls = 0

    def destination_error(path: os.PathLike[str] | str) -> os.stat_result:
        nonlocal destination_calls
        if Path(path) == destination:
            destination_calls += 1
            if destination_calls == 2:
                raise PermissionError("destination")
        return real_lstat(path)

    with patch("os.lstat", side_effect=destination_error):
        precheck = await _run_transfer_preflight(
            provider, request, file_system_module._FsTransferMode.COPY
        )
    assert precheck.status == 403

    missing_parent_request = create_dav_request_object(
        method=DAVMethod.COPY, path=f"/{NORMAL_FILE}"
    )
    missing_parent_request.dist_src_path = DAVPath(f"/{NORMAL_FILE}")
    missing_parent_request.dist_dst_path = DAVPath("/missing_parent/dest.txt")
    missing_parent_request.user = DAVUser(USER_NAME, USER_PW, ["+"], False)
    precheck = await _run_transfer_preflight(
        provider, missing_parent_request, file_system_module._FsTransferMode.COPY
    )
    assert precheck.status == 409


@pytest.mark.asyncio
async def test_allow_symlinks_cycle_and_sidecar_and_home_dir(tmp_path: Path) -> None:
    root = tmp_path / "root"
    (root / "dir" / "sub").mkdir(parents=True)
    (root / "dir" / "sub" / NORMAL_FILE).write_text("x", encoding="utf-8")
    (root / "dir" / LOOP_LINK).symlink_to(root, target_is_directory=True)
    provider = _make_provider(root, allow_symlinks=True)
    result = await provider._do_propfind(_make_propfind_request("/", "infinity"))
    assert DAVPath(f"/dir/{LOOP_LINK}") in result
    assert DAVPath(f"/dir/{LOOP_LINK}/dir") not in result

    sidecar_root = tmp_path / "sidecar_root"
    sidecar_root.mkdir()
    sidecar_target = sidecar_root / NORMAL_FILE
    sidecar_target.write_text("x", encoding="utf-8")
    outside_sidecar = tmp_path / "outside_sidecar.davext"
    outside_sidecar.write_text(
        '{"property": [[["urn:test", "tag"], "value"]]}', encoding="utf-8"
    )
    (sidecar_root / f"{NORMAL_FILE}.davext").symlink_to(outside_sidecar)
    sidecar_provider = _make_provider(sidecar_root, allow_symlinks=True)
    prop = await sidecar_provider._create_dav_property_obj(
        _make_propfind_request(f"/{NORMAL_FILE}", "0"),
        DAVPath(f"/{NORMAL_FILE}"),
        sidecar_target,
        os.stat(sidecar_target),
    )
    assert prop.extra_data.get(("urn:test", "tag")) == "value"

    homes = tmp_path / "homes"
    homes.mkdir()
    outside_home = tmp_path / "outside_home"
    outside_home.mkdir()
    (outside_home / "home.txt").write_text("outside-home", encoding="utf-8")
    homes.joinpath(USER_NAME).symlink_to(outside_home, target_is_directory=True)
    home_provider = _make_provider(homes, allow_symlinks=True, home_dir=True)
    home_request = create_dav_request_object(method=DAVMethod.GET, path="/home.txt")
    home_request.dist_src_path = DAVPath("/home.txt")
    home_request.user = DAVUser(USER_NAME, USER_PW, ["+"], False)
    status, basic_data, body, content_range = await home_provider._do_get(home_request)
    assert status == HTTPStatus.OK
    assert basic_data is not None
    assert body is not None
    assert content_range is None
    assert b"".join([chunk async for chunk, _ in body]) == b"outside-home"


def test_destination_mirror_scan_branches(
    tmp_path: Path, mocker: MockerFixture
) -> None:
    root = tmp_path / "root"
    root.mkdir()
    temp_file = root / f"upload{DAV_RESERVED_FILE_SUFFIX_TEMPORARY}"
    temp_file.write_text("x", encoding="utf-8")
    assert not file_system_module._tree_has_destination_symlink_sync(
        root, tmp_path / "missing_destination"
    )

    fake_entry = mocker.MagicMock()
    fake_entry.name = NORMAL_FILE
    fake_entry.is_symlink.return_value = False
    fake_entry.is_junction.return_value = False
    fake_entry.stat.side_effect = OSError("x")
    scandir = mocker.MagicMock()
    scandir.__enter__.return_value = [fake_entry]
    scandir.__exit__.return_value = False
    with patch("os.scandir", return_value=scandir):
        assert file_system_module._tree_has_destination_symlink_sync(
            root, tmp_path / "missing_destination"
        )


@pytest.mark.asyncio
async def test_allow_symlinks_copy_move_preconditions_and_overwrite(
    tmp_path: Path,
) -> None:
    root = tmp_path / "root"
    root.mkdir()
    source = root / "source.txt"
    source.write_text("source", encoding="utf-8")
    existing = root / "existing.txt"
    existing.write_text("existing", encoding="utf-8")
    existing_dir = root / "existing_dir"
    existing_dir.mkdir()
    (existing_dir / NORMAL_FILE).write_text("nested", encoding="utf-8")
    client = _make_client(root, allow_symlinks=True)

    response = await _http(
        client,
        DAVMethod.COPY,
        "/missing.txt",
        headers={b"destination": b"/copy.txt"},
    )
    assert response.status_code == HTTPStatus.NOT_FOUND
    response = await _http(
        client,
        DAVMethod.COPY,
        "/source.txt",
        headers={b"destination": b"/no_parent/dest.txt"},
    )
    assert response.status_code == HTTPStatus.CONFLICT
    response = await _http(
        client,
        DAVMethod.COPY,
        "/source.txt",
        headers={b"destination": b"/existing.txt", b"overwrite": b"F"},
    )
    assert response.status_code == HTTPStatus.PRECONDITION_FAILED
    response = await _http(
        client,
        DAVMethod.COPY,
        "/source.txt",
        headers={b"destination": b"/existing.txt"},
    )
    assert response.status_code == HTTPStatus.NO_CONTENT
    assert existing.read_text(encoding="utf-8") == "source"

    response = await _http(
        client,
        DAVMethod.MOVE,
        "/missing.txt",
        headers={b"destination": b"/moved.txt"},
    )
    assert response.status_code == HTTPStatus.NOT_FOUND
    response = await _http(
        client,
        DAVMethod.MOVE,
        "/source.txt",
        headers={b"destination": b"/no_parent/dest.txt"},
    )
    assert response.status_code == HTTPStatus.CONFLICT
    response = await _http(
        client,
        DAVMethod.MOVE,
        "/source.txt",
        headers={b"destination": b"/existing.txt", b"overwrite": b"F"},
    )
    assert response.status_code == HTTPStatus.PRECONDITION_FAILED
    response = await _http(
        client,
        DAVMethod.MOVE,
        "/source.txt",
        headers={b"destination": b"/existing_dir"},
    )
    assert response.status_code == HTTPStatus.NO_CONTENT
    assert existing_dir.is_file()
    assert existing_dir.read_text(encoding="utf-8") == "source"

    source2 = root / "source2.txt"
    source2.write_text("source2", encoding="utf-8")
    response = await _http(
        client,
        DAVMethod.MOVE,
        "/source2.txt",
        headers={b"destination": b"/existing.txt"},
    )
    assert response.status_code == HTTPStatus.NO_CONTENT
    assert existing.read_text(encoding="utf-8") == "source2"


@pytest.mark.asyncio
async def test_restricted_user_default_symlink_policy(tmp_path: Path) -> None:
    root = tmp_path / "root"
    root.mkdir()
    outside_dir = tmp_path / "outside_dir"
    (outside_dir / "sub").mkdir(parents=True)
    outside_secret = outside_dir / "sub" / SECRET_FILE
    outside_secret.write_text("outside", encoding="utf-8")
    (root / LINK_DIR).symlink_to(outside_dir, target_is_directory=True)
    (root / LINK_FILE).symlink_to(outside_secret)
    tree = root / TREE_DIR
    tree.mkdir()
    (tree / NORMAL_FILE).write_text("inside", encoding="utf-8")
    (tree / LINK_DIR).symlink_to(outside_dir, target_is_directory=True)

    provider = _make_provider(root, allow_symlinks=False)
    direct_request = create_dav_request_object(
        method=DAVMethod.DELETE, path=f"/{LINK_DIR}/sub"
    )
    direct_request.user = DAVUser(USER_NAME, USER_PW, ["+^/"], False)
    direct_request.dist_src_path = DAVPath(f"/{LINK_DIR}/sub")
    assert await provider.check_tree_permission(direct_request) is False

    no_dst_request = create_dav_request_object(
        method=DAVMethod.COPY, path=f"/{TREE_DIR}/{NORMAL_FILE}"
    )
    no_dst_request.user = DAVUser(USER_NAME, USER_PW, ["+^/"], False)
    no_dst_request.dist_src_path = DAVPath(f"/{TREE_DIR}/{NORMAL_FILE}")
    assert await provider.check_tree_permission(no_dst_request) is True

    client = _make_client(root, allow_symlinks=False, permissions=["+^/"])
    response = await _http(client, DAVMethod.DELETE, f"/{LINK_DIR}/sub")
    assert response.status_code == HTTPStatus.FORBIDDEN
    for method, headers in (
        (
            DAVMethod.COPY,
            {b"destination": b"/copy", b"depth": b"infinity"},
        ),
        (DAVMethod.MOVE, {b"destination": b"/moved"}),
    ):
        response = await _http(client, method, f"/{LINK_DIR}/sub", headers=headers)
        assert response.status_code == HTTPStatus.FORBIDDEN

    for method in (DAVMethod.COPY, DAVMethod.MOVE):
        headers = {b"destination": f"/{LINK_DIR}/dest".encode()}
        if method == DAVMethod.COPY:
            headers[b"depth"] = b"infinity"
        response = await _http(
            client,
            method,
            f"/{TREE_DIR}/{NORMAL_FILE}",
            headers=headers,
        )
        assert response.status_code == HTTPStatus.FORBIDDEN
    assert not (outside_dir / "dest").exists()

    response = await _http(
        client,
        DAVMethod.COPY,
        f"/{TREE_DIR}",
        headers={b"destination": b"/tree_copy", b"depth": b"infinity"},
    )
    assert response.status_code == HTTPStatus.FORBIDDEN
    assert not (root / "tree_copy").exists()
    response = await _http(
        client,
        DAVMethod.MOVE,
        f"/{TREE_DIR}",
        headers={b"destination": b"/tree_moved"},
    )
    assert response.status_code == HTTPStatus.FORBIDDEN
    assert tree.exists()

    response = await _http(client, DAVMethod.DELETE, f"/{TREE_DIR}")
    assert response.status_code == HTTPStatus.NO_CONTENT
    assert not tree.exists()
    for name in (LINK_DIR, LINK_FILE):
        response = await _http(client, DAVMethod.DELETE, f"/{name}")
        assert response.status_code == HTTPStatus.NO_CONTENT
        assert not os.path.lexists(root / name)
    assert outside_secret.read_text(encoding="utf-8") == "outside"


@pytest.mark.asyncio
async def test_restricted_user_allow_symlinks_semantics(tmp_path: Path) -> None:
    root = tmp_path / "root"
    root.mkdir()
    shared = root / "shared"
    shared.mkdir()
    (shared / NORMAL_FILE).write_text("shared", encoding="utf-8")
    tree = root / TREE_DIR
    tree.mkdir()
    (tree / "a").symlink_to(shared, target_is_directory=True)
    (tree / "b").symlink_to(shared, target_is_directory=True)

    client = _make_client(root, allow_symlinks=True, permissions=["+^/"])
    response = await _http(
        client,
        DAVMethod.COPY,
        f"/{TREE_DIR}",
        headers={b"destination": b"/copy", b"depth": b"infinity"},
    )
    assert response.status_code == HTTPStatus.CREATED
    for name in ("a", "b"):
        assert (root / "copy" / name / NORMAL_FILE).read_text(
            encoding="utf-8"
        ) == "shared"

    denied_client = _make_client(
        root, allow_symlinks=True, permissions=["+^/", "-^/copy2/a/normal.txt"]
    )
    response = await _http(
        denied_client,
        DAVMethod.COPY,
        f"/{TREE_DIR}",
        headers={b"destination": b"/copy2", b"depth": b"infinity"},
    )
    assert response.status_code == HTTPStatus.FORBIDDEN
    assert not (root / "copy2").exists()

    cycle = root / "cycle"
    cycle.mkdir()
    (cycle / LOOP_LINK).symlink_to(root, target_is_directory=True)
    response = await _http(client, DAVMethod.DELETE, "/cycle")
    assert response.status_code == HTTPStatus.FORBIDDEN
    assert cycle.exists()
    response = await _http(
        client,
        DAVMethod.COPY,
        "/cycle",
        headers={b"destination": b"/cycle_copy", b"depth": b"infinity"},
    )
    assert response.status_code == HTTPStatus.FORBIDDEN
    assert not (root / "cycle_copy").exists()
