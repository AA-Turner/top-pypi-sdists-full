"""Regression tests: permission rules below a collection also hold for COPY,
MOVE and DELETE of that collection."""

from collections.abc import AsyncIterator
from pathlib import Path
from typing import Any

import pytest
import pytest_asyncio

from .kits.asgi import ASGITestClient, get_webdav_app, send_dav_request

PW = "password"
USER_ALL = "all"
USER_A = "user_a"
ROOT = "/"
SHARE = "/share"
DENIED = "/share/no_a"
DENIED_MEMBER = f"{DENIED}/s"
SHARE_OK = f"{SHARE}/ok"
SHARE_OK2 = f"{SHARE}/ok2"
SHARE_X = "/share_x"
SHARE_MOVED = f"{SHARE}/moved"
SHARE_0 = "/share_0"
SHARE_N = "/share_n"
SHARE_1 = "/share_1"
SHARE_PUB = f"{SHARE}/pub"
SHARE_PUB_DEEP = f"{SHARE_PUB}/deep"
SHARE_PUB_DEEP_F = f"{SHARE_PUB_DEEP}/f"
SHARE_PUB2 = f"{SHARE}/pub2"
SHARE_PUB3 = f"{SHARE}/pub3"
SHARE_DOCS = f"{SHARE}/docs"
SHARE_DOCS_KEEP = f"{SHARE_DOCS}/keep"
SHARE_SRC = f"{SHARE}/src"
SHARE_SRC_KEEP = f"{SHARE_SRC}/keep"
SHARE_SRC_OTHER = f"{SHARE_SRC}/other"
SHARE_NONE = f"{SHARE}/none"
EVERYTHING = "/everything"
EVERYTHING_DENIED_MEMBER = f"{EVERYTHING}/no_a/s"
MISSING_DEST = "/share/missing/parent/dst"
FILE_DATA = b"D"


def _config(uri: str) -> dict[str, Any]:
    return {
        "account_mapping": [
            {"username": USER_ALL, "password": PW, "permissions": ["+"]},
            {
                "username": USER_A,
                "password": PW,
                "permissions": [
                    "+^/$",
                    "+^/share",
                    "-^/share/no_a",
                    "-^/share/docs/keep$",
                    "-.*secret$",
                ],
            },
        ],
        "provider_mapping": [{"prefix": ROOT, "uri": uri}],
    }


class Env:
    def __init__(self, uri: str) -> None:
        config = _config(uri)
        config["anonymous"] = {
            "enable": True,
            "user": {
                "username": "anonymous",
                "password": "",
                "permissions": ["+^/$", "+^/share", "-^/share/no_a"],
            },
        }
        self.client = ASGITestClient(get_webdav_app(config_object=config))

    async def req(
        self,
        user: str | None,
        method: str,
        path: str,
        *,
        data: bytes | None = None,
        **headers: str,
    ) -> tuple[int, bytes]:
        return await send_dav_request(
            self.client,
            method,
            path,
            username=user,
            password=PW,
            data=data,
            **headers,
        )


@pytest_asyncio.fixture(params=["memory", "file"])
async def env(request: pytest.FixtureRequest, tmp_path: Path) -> AsyncIterator[Env]:
    e = Env("memory:///" if request.param == "memory" else f"file://{tmp_path}")
    for p in (SHARE, DENIED, SHARE_PUB, SHARE_PUB_DEEP):
        assert (await e.req(USER_ALL, "MKCOL", p))[0] == 201
    for p in (DENIED_MEMBER, SHARE_OK, SHARE_PUB_DEEP_F):
        assert (await e.req(USER_ALL, "PUT", p, data=FILE_DATA))[0] == 201
    yield e


async def _unchanged(env: Env) -> None:
    assert (await env.req(USER_ALL, "GET", DENIED_MEMBER)) == (200, FILE_DATA)
    assert (await env.req(USER_ALL, "GET", SHARE_OK)) == (200, FILE_DATA)


@pytest.mark.asyncio
@pytest.mark.parametrize("method", ["COPY", "MOVE"])
@pytest.mark.parametrize("source", [SHARE, "/share/", "//share", "/%73hare"])
async def test_copy_and_move_refuse_a_denied_member(
    env: Env, method: str, source: str
) -> None:
    for destination in (SHARE_X, f"http://other.example{SHARE_X}/"):
        status, _ = await env.req(
            USER_A, method, source, destination=destination, depth="infinity"
        )
        assert status in (403, 404)  # 404: this spelling names nothing
        assert (await env.req(USER_ALL, "GET", f"{SHARE_X}/no_a/s"))[0] == 404
    await _unchanged(env)


@pytest.mark.asyncio
@pytest.mark.parametrize("method", ["COPY", "MOVE"])
async def test_missing_destination_parent_returns_conflict(
    env: Env, method: str
) -> None:
    status, _ = await env.req(
        USER_A, method, SHARE, destination=MISSING_DEST, depth="infinity"
    )
    assert status == 409
    assert (await env.req(USER_ALL, "GET", MISSING_DEST))[0] == 404
    await _unchanged(env)


@pytest.mark.asyncio
@pytest.mark.parametrize("overwrite", ["T", "F"])
async def test_delete_and_overwrite_refuse_a_denied_member(
    env: Env, overwrite: str
) -> None:
    assert (await env.req(USER_A, "DELETE", SHARE))[0] == 403
    assert (await env.req(USER_A, "MKCOL", SHARE_X))[0] == 201
    assert (await env.req(USER_A, "MKCOL", f"{SHARE_X}/no_a"))[0] == 201
    for method in ("COPY", "MOVE"):
        for destination in (SHARE, f"{SHARE}/"):
            status, _ = await env.req(
                USER_A,
                method,
                SHARE_X,
                destination=destination,
                depth="infinity",
                overwrite=overwrite,
            )
            assert status == 403
    await _unchanged(env)


@pytest.mark.asyncio
async def test_rule_on_a_file_name_deep_below(env: Env) -> None:
    assert (await env.req(USER_ALL, "PUT", f"{SHARE_PUB_DEEP}/secret", data=b"S"))[
        0
    ] == 201
    for path in (SHARE_PUB, SHARE_PUB_DEEP):
        assert (await env.req(USER_A, "DELETE", path))[0] == 403
        status, _ = await env.req(USER_A, "MOVE", path, destination=SHARE_MOVED)
        assert status == 403


@pytest.mark.asyncio
async def test_copy_depth_counts_only_what_is_copied(env: Env) -> None:
    # the collection alone, then its direct members: no_a is one of them
    status, _ = await env.req(USER_A, "COPY", SHARE, destination=SHARE_0, depth="0")
    assert status == 201
    status, _ = await env.req(USER_A, "COPY", SHARE, destination=SHARE_N)
    assert status == 201
    status, _ = await env.req(USER_A, "COPY", SHARE, destination=SHARE_1, depth="1")
    assert status == 403
    for path in (
        f"{SHARE_0}/no_a/s",
        f"{SHARE_N}/no_a/s",
        f"{SHARE_1}/no_a/s",
    ):
        assert (await env.req(USER_ALL, "GET", path))[0] == 404


@pytest.mark.asyncio
@pytest.mark.parametrize("method", ["COPY", "MOVE"])
@pytest.mark.parametrize("exists", [True, False])
async def test_file_sent_to_a_collection(env: Env, method: str, exists: bool) -> None:
    # the file provider writes a copied file to <collection>/<source name>
    for path in (SHARE_DOCS, SHARE_SRC):
        assert (await env.req(USER_A, "MKCOL", path))[0] == 201
    for path in (SHARE_SRC_KEEP, SHARE_SRC_OTHER):
        assert (await env.req(USER_A, "PUT", path, data=b"NEW"))[0] == 201
    if exists:
        assert (await env.req(USER_ALL, "PUT", SHARE_DOCS_KEEP, data=b"S"))[0] == 201
    status, _ = await env.req(USER_A, method, SHARE_SRC_KEEP, destination=SHARE_DOCS)
    assert status == 403
    after = await env.req(USER_ALL, "GET", SHARE_DOCS_KEEP)
    if exists:
        assert after == (200, b"S")
    else:
        assert after[0] == 404
    if not exists:  # a name without a rule is still accepted
        status, _ = await env.req(
            USER_A, method, SHARE_SRC_OTHER, destination=SHARE_DOCS
        )
        assert status == 204


@pytest.mark.asyncio
async def test_anonymous_is_asked_to_log_in(env: Env) -> None:
    assert (await env.req(None, "DELETE", SHARE))[0] == 401
    await _unchanged(env)


@pytest.mark.asyncio
async def test_permitted_trees_still_work(env: Env) -> None:
    status, _ = await env.req(
        USER_A, "COPY", SHARE_PUB, destination=SHARE_PUB2, depth="infinity"
    )
    assert status == 201
    assert (await env.req(USER_A, "GET", f"{SHARE_PUB2}/deep/f"))[1] == FILE_DATA
    status, _ = await env.req(USER_A, "MOVE", SHARE_PUB2, destination=SHARE_PUB3)
    assert status == 201
    assert (await env.req(USER_A, "GET", f"{SHARE_PUB3}/deep/f"))[1] == FILE_DATA
    status, _ = await env.req(USER_A, "MOVE", SHARE_OK, destination=SHARE_OK2)
    assert status == 201
    assert (await env.req(USER_A, "DELETE", SHARE_OK2))[0] == 204
    assert (await env.req(USER_A, "DELETE", SHARE_PUB3))[0] == 204
    assert (await env.req(USER_A, "DELETE", SHARE_NONE))[0] == 404
    status, _ = await env.req(
        USER_ALL, "COPY", SHARE, destination=EVERYTHING, depth="infinity"
    )
    assert status == 201
    assert (await env.req(USER_ALL, "GET", EVERYTHING_DENIED_MEMBER))[1] == FILE_DATA
    assert (await env.req(USER_ALL, "DELETE", SHARE))[0] == 204
