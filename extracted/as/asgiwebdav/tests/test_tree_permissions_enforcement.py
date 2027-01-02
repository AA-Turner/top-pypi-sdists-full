"""Regression tests for tree permissions and cross-provider boundaries."""

from pathlib import Path
from typing import Any

import pytest

from asgi_webdav.config import Config
from asgi_webdav.constants import DAVPath, DAVUser
from asgi_webdav.provider.memory import MemoryProvider

from .kits.asgi import (
    ASGITestClient,
    create_dav_request_object,
    get_webdav_app,
    send_dav_request,
)

PASSWORD = "pw"
USERNAME_ALL = "all"
USERNAME_RESTRICTED = "user_a"
USERNAME_ANONYMOUS = "anonymous"
ROOT_PATH = "/"
CHILD_PREFIX = "/child"
CHILD_DEEP_PREFIX = "/child/deep"
RESOURCE_FILE = "/file.txt"
CHILD_FILE = "/child/file.txt"
CHILD_COPY_DST = "/child/copied.txt"
CHILD_MOVE_DST = "/child/moved.txt"
CHILD_COPY_TO_ROOT_DST = "/child_copy.txt"
COPY_DST = "/copy.txt"
MOVED_DST = "/moved.txt"
SHARED_PREFIX = "/data"
SHARED_COLLECTION = "/data/coll"
SHARED_SECRET = "/data/coll/secret"
SHARED_PUBLIC = "/data/coll/pub"
SHARED_COPY = "/data/coll_copy"
SHARED_MOVED = "/data/coll_moved"
COLLECTION = "/coll"
COLLECTION_SECRET = "/coll/secret"
COLLECTION_PUBLIC = "/coll/pub"
COPIED_COLLECTION = "/copy"
MOVED_COLLECTION = "/moved"


async def _request(
    client: ASGITestClient,
    user: str | None,
    method: str,
    path: str,
    *,
    data: bytes | None = None,
    **headers: str,
) -> tuple[int, bytes]:
    return await send_dav_request(
        client,
        method,
        path,
        username=user,
        password=PASSWORD,
        data=data,
        **headers,
    )


def _cross_provider_config() -> dict[str, Any]:
    return {
        "account_mapping": [
            {
                "username": USERNAME_ALL,
                "password": PASSWORD,
                "permissions": ["+"],
            }
        ],
        "provider_mapping": [
            {"prefix": ROOT_PATH, "uri": "memory:///"},
            {"prefix": CHILD_PREFIX, "uri": "memory:///"},
            {"prefix": CHILD_DEEP_PREFIX, "uri": "memory:///"},
        ],
    }


def _prefixed_config(uri: str) -> dict[str, Any]:
    return {
        "account_mapping": [
            {
                "username": USERNAME_ALL,
                "password": PASSWORD,
                "permissions": ["+"],
            },
            {
                "username": USERNAME_RESTRICTED,
                "password": PASSWORD,
                "permissions": ["+^/data", "-^/data/coll/secret"],
            },
        ],
        "provider_mapping": [{"prefix": SHARED_PREFIX, "uri": uri}],
    }


@pytest.mark.asyncio
async def test_cross_provider_tree_operations_are_rejected() -> None:
    client = ASGITestClient(get_webdav_app(config_object=_cross_provider_config()))
    assert (await _request(client, USERNAME_ALL, "PUT", RESOURCE_FILE, data=b"root"))[
        0
    ] == 201
    assert (await _request(client, USERNAME_ALL, "PUT", CHILD_FILE, data=b"child"))[
        0
    ] == 201

    assert (
        await _request(
            client,
            USERNAME_ALL,
            "COPY",
            RESOURCE_FILE,
            destination=CHILD_COPY_DST,
        )
    )[0] == 400
    assert (
        await _request(
            client,
            USERNAME_ALL,
            "MOVE",
            RESOURCE_FILE,
            destination=CHILD_MOVE_DST,
        )
    )[0] == 400
    assert (
        await _request(
            client,
            USERNAME_ALL,
            "COPY",
            CHILD_FILE,
            destination=CHILD_COPY_TO_ROOT_DST,
        )
    )[0] == 400

    assert (await _request(client, USERNAME_ALL, "DELETE", ROOT_PATH))[0] == 400
    assert (await _request(client, USERNAME_ALL, "DELETE", CHILD_PREFIX))[0] == 400
    assert (await _request(client, USERNAME_ALL, "GET", RESOURCE_FILE)) == (
        200,
        b"root",
    )
    assert (await _request(client, USERNAME_ALL, "GET", CHILD_FILE)) == (200, b"child")

    assert (
        await _request(
            client,
            USERNAME_ALL,
            "COPY",
            RESOURCE_FILE,
            destination=COPY_DST,
        )
    )[0] == 201
    assert (
        await _request(
            client,
            USERNAME_ALL,
            "MOVE",
            COPY_DST,
            destination=MOVED_DST,
        )
    )[0] == 201
    assert (await _request(client, USERNAME_ALL, "DELETE", MOVED_DST))[0] == 204


@pytest.mark.asyncio
@pytest.mark.parametrize("provider_kind", ["memory", "file"])
async def test_prefixed_provider_tree_permission_uses_global_url_path(
    tmp_path: Path, provider_kind: str
) -> None:
    uri = "memory:///" if provider_kind == "memory" else f"file://{tmp_path}"
    client = ASGITestClient(get_webdav_app(config_object=_prefixed_config(uri)))
    assert (await _request(client, USERNAME_ALL, "MKCOL", SHARED_COLLECTION))[0] == 201
    assert (await _request(client, USERNAME_ALL, "PUT", SHARED_SECRET, data=b"secret"))[
        0
    ] == 201
    assert (await _request(client, USERNAME_ALL, "PUT", SHARED_PUBLIC, data=b"pub"))[
        0
    ] == 201

    assert (await _request(client, USERNAME_RESTRICTED, "DELETE", SHARED_COLLECTION))[
        0
    ] == 403
    assert (
        await _request(
            client,
            USERNAME_RESTRICTED,
            "COPY",
            SHARED_COLLECTION,
            destination=SHARED_COPY,
            depth="infinity",
        )
    )[0] == 403
    assert (
        await _request(
            client,
            USERNAME_RESTRICTED,
            "MOVE",
            SHARED_COLLECTION,
            destination=SHARED_MOVED,
        )
    )[0] == 403

    assert (await _request(client, USERNAME_ALL, "GET", SHARED_SECRET)) == (
        200,
        b"secret",
    )
    assert (await _request(client, USERNAME_ALL, "GET", SHARED_COPY))[0] == 404
    assert (await _request(client, USERNAME_ALL, "GET", SHARED_MOVED))[0] == 404
    assert (await _request(client, USERNAME_RESTRICTED, "DELETE", SHARED_PUBLIC))[
        0
    ] == 204


@pytest.mark.asyncio
async def test_memory_provider_locked_recheck_blocks_mutation() -> None:
    provider = MemoryProvider(
        config=Config(),
        prefix=DAVPath(ROOT_PATH),
        uri="memory:///",
        home_dir=False,
        read_only=False,
        ignore_property_extra=False,
    )
    provider.fs.add_node(DAVPath(COLLECTION))
    provider.fs.add_node(DAVPath(COLLECTION_SECRET), content=b"s")
    provider.fs.add_node(DAVPath(COLLECTION_PUBLIC), content=b"p")

    user = DAVUser(
        "restricted",
        "",
        [f"+^{ROOT_PATH}", f"-^{COLLECTION_SECRET}"],
        False,
    )
    delete_request = create_dav_request_object(method="DELETE", path=COLLECTION)
    delete_request.user = user
    delete_request.dist_src_path = DAVPath(COLLECTION)
    assert await provider._do_delete(delete_request) == 403
    assert provider.fs.get_node(DAVPath(COLLECTION_SECRET)) is not None

    copy_request = create_dav_request_object(
        method="COPY", path=COLLECTION, headers={"depth": "infinity"}
    )
    copy_request.user = user
    copy_request.dist_src_path = DAVPath(COLLECTION)
    copy_request.dist_dst_path = DAVPath(COPIED_COLLECTION)
    copy_request.lock_ifs = []
    assert await provider._do_copy(copy_request) == 403
    assert provider.fs.get_node(DAVPath(COPIED_COLLECTION)) is None

    move_request = create_dav_request_object(
        method="MOVE", path=COLLECTION, headers={"destination": MOVED_COLLECTION}
    )
    move_request.user = user
    move_request.dist_src_path = DAVPath(COLLECTION)
    move_request.dist_dst_path = DAVPath(MOVED_COLLECTION)
    move_request.lock_ifs = []
    assert await provider._do_move(move_request) == 403
    assert provider.fs.get_node(DAVPath(COLLECTION_SECRET)) is not None
    assert provider.fs.get_node(DAVPath(MOVED_COLLECTION)) is None
