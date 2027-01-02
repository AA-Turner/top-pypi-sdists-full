from http import HTTPStatus
from pathlib import Path
from typing import Any
from unittest.mock import AsyncMock

import pytest
from pytest_mock import MockerFixture

from asgi_webdav.auth import DAVAuth
from asgi_webdav.config import Config, generate_config_from_dict
from asgi_webdav.constants import DAVMethod, DAVPath, DAVUser
from asgi_webdav.exceptions import DAVException
from asgi_webdav.lock import DAVLockKeeper
from asgi_webdav.provider.common import DAVProvider
from asgi_webdav.provider.file_system import FileSystemProvider
from asgi_webdav.template import TemplateLoader

from .kits.asgi import (
    ASGIRequest,
    ASGIResponse,
    ASGITestClient,
    create_dav_request_object,
    get_webdav_app,
)

USER_ALICE = "alice"
USER_BOB = "bob"
USER_CHARLIE = "charlie"
USER_ANONYMOUS = "anonymous"
USER_DYNAMIC = "dynamic-user"
USER_LDAP_TEMPLATE = "*ldap"
USER_PW = "pw"
HOME_PREFIX = "/~"
KEY_ACCOUNT_MAPPING = "account_mapping"
KEY_PROVIDER_MAPPING = "provider_mapping"
KEY_ANONYMOUS = "anonymous"
KEY_ENABLE = "enable"
KEY_ALLOW_MISSING_AUTH_HEADER = "allow_missing_auth_header"
KEY_USER = "user"
KEY_USERNAME = "username"
KEY_PERMISSIONS = "permissions"
KEY_ALLOW_HOME_DIR = "allow_home_dir"
KEY_PREFIX = "prefix"
KEY_URI = "uri"
KEY_HOME_DIR = "home_dir"
KEY_DAV_LOCK = "dav_lock"
KEY_REQUEST_IFS_STRICT = "request_ifs_strict"
SHARED_PREFIX = "/"
MEMORY_URI = "memory:///"
HOME_PROVIDER: dict[str, Any] = {
    KEY_PREFIX: HOME_PREFIX,
    KEY_URI: "file://{homes}",
    KEY_HOME_DIR: True,
}
KEY_PASSWORD = "password"
HOME_FILE_NAME = "file.txt"
HOME_ALICE_CONTENT = b"alice-home"
HOME_BOB_CONTENT = b"bob-home"
HOME_BOB_UPDATED = b"bob-updated"
SHARED_FILE_NAME = "shared.txt"
SHARED_FILE_CONTENT = b"shared"
LOCK_BODY = (
    b'<?xml version="1.0" encoding="utf-8" ?>'
    b'<D:lockinfo xmlns:D="DAV:">'
    b"<D:lockscope><D:exclusive/></D:lockscope>"
    b"<D:locktype><D:write/></D:locktype>"
    b"<D:owner>owner</D:owner>"
    b"</D:lockinfo>"
)
PROPFIND_LOCK_BODY = (
    b'<?xml version="1.0" encoding="utf-8" ?>'
    b'<D:propfind xmlns:D="DAV:">'
    b"<D:prop><D:lockdiscovery/></D:prop>"
    b"</D:propfind>"
)
HEADER_DEPTH = b"depth"
HEADER_IF = b"if"
HEADER_LOCK_TOKEN = b"lock-token"
HEADER_ETAG = b"etag"
HEADER_CONTENT_TYPE = b"content-type"
DEPTH_ZERO = b"0"
DEPTH_ONE = b"1"
XML_HEADERS = {HEADER_CONTENT_TYPE: b"application/xml"}
HOME_FILE_URL = f"{HOME_PREFIX}/{HOME_FILE_NAME}"


def _account(
    username: str,
    *,
    permissions: list[str] | None = None,
    allow_home_dir: bool | None = None,
) -> dict[str, Any]:
    account: dict[str, Any] = {
        KEY_USERNAME: username,
        KEY_PASSWORD: USER_PW,
        KEY_PERMISSIONS: [] if permissions is None else permissions,
    }
    if allow_home_dir is not None:
        account[KEY_ALLOW_HOME_DIR] = allow_home_dir
    return account


def _auth_headers(username: str, password: str = USER_PW) -> dict[bytes, bytes]:
    return ASGITestClient.create_basic_authorization_headers(username, password)


def _provider_mapping(homes: Path, *, shared: bool = False) -> list[dict[str, Any]]:
    provider = dict(HOME_PROVIDER)
    provider[KEY_URI] = f"file://{homes}"
    providers = [provider]
    if shared:
        providers.insert(0, {KEY_PREFIX: SHARED_PREFIX, KEY_URI: MEMORY_URI})
    return providers


def _client(
    homes: Path,
    accounts: list[dict[str, Any]],
    *,
    shared: bool = False,
    anonymous: dict[str, Any] | None = None,
    request_ifs_strict: bool = False,
) -> ASGITestClient:
    config: dict[str, Any] = {
        KEY_ACCOUNT_MAPPING: accounts,
        KEY_PROVIDER_MAPPING: _provider_mapping(homes, shared=shared),
        KEY_DAV_LOCK: {KEY_REQUEST_IFS_STRICT: request_ifs_strict},
    }
    if anonymous is not None:
        config[KEY_ANONYMOUS] = anonymous
    return ASGITestClient(get_webdav_app(config_object=config))


async def _request(
    client: ASGITestClient,
    method: DAVMethod,
    path: str,
    *,
    headers: dict[bytes, bytes] | None = None,
    data: bytes = b"",
) -> ASGIResponse:
    client.request = ASGIRequest(method, path, headers or {}, data)
    return await client._call_method()


def _create_home(homes: Path, username: str, filename: str, content: bytes) -> Path:
    home = homes / username
    home.mkdir(parents=True, exist_ok=True)
    path = home / filename
    path.write_bytes(content)
    return path


async def test_allow_home_dir_config_and_auth_propagation(
    mocker: MockerFixture,
) -> None:
    config_obj = {
        KEY_ACCOUNT_MAPPING: [
            _account(USER_ALICE, allow_home_dir=False),
            _account(USER_BOB),
            _account(USER_LDAP_TEMPLATE, allow_home_dir=False),
        ],
        KEY_ANONYMOUS: {
            KEY_ENABLE: True,
            KEY_ALLOW_MISSING_AUTH_HEADER: True,
            KEY_USER: {
                KEY_USERNAME: USER_ANONYMOUS,
                KEY_PASSWORD: "",
                KEY_PERMISSIONS: [],
                KEY_ALLOW_HOME_DIR: False,
            },
        },
        KEY_PROVIDER_MAPPING: [{KEY_PREFIX: SHARED_PREFIX, KEY_URI: MEMORY_URI}],
    }
    config = generate_config_from_dict(config_obj, complete_config=True)
    by_username = {account.username: account for account in config.account_mapping}
    assert by_username[USER_ALICE].allow_home_dir is False
    assert by_username[USER_BOB].allow_home_dir is True
    assert by_username[USER_ANONYMOUS].allow_home_dir is False

    dav_auth = DAVAuth(config, TemplateLoader())
    assert dav_auth.user_mapping[USER_ALICE].allow_home_dir is False
    assert dav_auth.user_mapping[USER_BOB].allow_home_dir is True
    assert dav_auth.user_mapping[USER_ANONYMOUS].allow_home_dir is False
    assert dav_auth.user_mapping[USER_LDAP_TEMPLATE].allow_home_dir is False

    mocker.patch.object(
        dav_auth.http_basic_auth,
        "check_password",
        new=AsyncMock(return_value=True),
    )
    request = create_dav_request_object(
        DAVMethod.GET, SHARED_PREFIX, headers=_auth_headers(USER_DYNAMIC)
    )
    assert await dav_auth.pick_out_user(request) is None
    assert request.user.username == USER_DYNAMIC
    assert request.user.allow_home_dir is False


async def test_home_dir_allow_home_dir_denied_and_other_provider(
    tmp_path: Path, mocker: MockerFixture
) -> None:
    homes = tmp_path / "homes"
    _create_home(homes, USER_ALICE, HOME_FILE_NAME, HOME_ALICE_CONTENT)
    _create_home(homes, USER_CHARLIE, HOME_FILE_NAME, HOME_ALICE_CONTENT)
    client = _client(
        homes,
        [
            _account(USER_ALICE, permissions=["+"], allow_home_dir=False),
            _account(USER_CHARLIE, permissions=["+"]),
        ],
        shared=True,
    )
    storage_spy = mocker.spy(FileSystemProvider, "_get_fs_path")
    etag_spy = mocker.spy(DAVProvider, "_get_res_etag_from_res_path")
    lock_create_spy = mocker.spy(DAVLockKeeper, "create")
    lock_new_spy = mocker.spy(DAVLockKeeper, "new")
    lock_get_spy = mocker.spy(DAVLockKeeper, "get")
    lock_snapshot_spy = mocker.spy(DAVLockKeeper, "snapshot")
    propfind_spy = mocker.spy(FileSystemProvider, "_do_propfind")

    response = await _request(
        client,
        DAVMethod.GET,
        HOME_FILE_URL,
        headers=_auth_headers(USER_ALICE),
    )
    assert response.status_code == HTTPStatus.FORBIDDEN
    assert storage_spy.call_count == 0
    assert etag_spy.call_count == 0

    response = await _request(
        client,
        DAVMethod.PUT,
        f"{SHARED_PREFIX}{SHARED_FILE_NAME}",
        headers=_auth_headers(USER_ALICE),
        data=SHARED_FILE_CONTENT,
    )
    assert response.status_code in {HTTPStatus.CREATED, HTTPStatus.NO_CONTENT}

    response = await _request(
        client,
        DAVMethod.HEAD,
        HOME_FILE_URL,
        headers=_auth_headers(USER_CHARLIE),
    )
    assert response.status_code == HTTPStatus.OK
    charlie_etag = response.headers[HEADER_ETAG]
    storage_spy.reset_mock()
    etag_spy.reset_mock()

    response = await _request(
        client,
        DAVMethod.PUT,
        HOME_FILE_URL,
        headers={
            **_auth_headers(USER_ALICE),
            HEADER_IF: f"([{charlie_etag.decode()}])".encode(),
        },
        data=HOME_BOB_UPDATED,
    )
    assert response.status_code == HTTPStatus.FORBIDDEN
    assert storage_spy.call_count == 0
    assert etag_spy.call_count == 0

    response = await _request(
        client,
        DAVMethod.PUT,
        HOME_FILE_URL,
        headers={
            **_auth_headers(USER_CHARLIE),
            HEADER_IF: f"([{charlie_etag.decode()}])".encode(),
        },
        data=HOME_BOB_UPDATED,
    )
    assert response.status_code in {HTTPStatus.OK, HTTPStatus.NO_CONTENT}
    assert storage_spy.call_count > 0
    assert etag_spy.call_count > 0
    assert (homes / USER_CHARLIE / HOME_FILE_NAME).read_bytes() == HOME_BOB_UPDATED

    lock_create_spy.reset_mock()
    lock_new_spy.reset_mock()
    lock_get_spy.reset_mock()
    lock_snapshot_spy.reset_mock()
    response = await _request(
        client,
        DAVMethod.LOCK,
        HOME_FILE_URL,
        headers={
            **_auth_headers(USER_ALICE),
            **XML_HEADERS,
            HEADER_DEPTH: DEPTH_ZERO,
        },
        data=LOCK_BODY,
    )
    assert response.status_code == HTTPStatus.FORBIDDEN
    assert lock_create_spy.call_count == 0
    assert lock_new_spy.call_count == 0
    assert lock_get_spy.call_count == 0
    assert lock_snapshot_spy.call_count == 0

    propfind_spy.reset_mock()
    response = await _request(
        client,
        DAVMethod.PROPFIND,
        HOME_FILE_URL,
        headers={**_auth_headers(USER_ALICE), HEADER_DEPTH: DEPTH_ZERO},
    )
    assert response.status_code == HTTPStatus.FORBIDDEN
    assert propfind_spy.call_count == 0

    response = await _request(
        client,
        DAVMethod.PROPFIND,
        SHARED_PREFIX,
        headers={**_auth_headers(USER_ALICE), HEADER_DEPTH: DEPTH_ONE},
    )
    assert response.status_code == HTTPStatus.MULTI_STATUS
    assert f"/{SHARED_FILE_NAME}".encode() in response.data
    assert HOME_PREFIX.encode() not in response.data
    assert propfind_spy.call_count == 0

    propfind_spy.reset_mock()
    response = await _request(
        client,
        DAVMethod.PROPFIND,
        SHARED_PREFIX,
        headers={**_auth_headers(USER_CHARLIE), HEADER_DEPTH: DEPTH_ONE},
    )
    assert response.status_code == HTTPStatus.MULTI_STATUS
    assert HOME_PREFIX.encode() in response.data
    assert propfind_spy.call_count > 0


async def test_anonymous_home_allow_and_deny(
    tmp_path: Path, mocker: MockerFixture
) -> None:
    homes = tmp_path / "homes"
    _create_home(homes, USER_ANONYMOUS, HOME_FILE_NAME, HOME_ALICE_CONTENT)
    allowed = _client(
        homes,
        [],
        anonymous={
            KEY_ENABLE: True,
            KEY_ALLOW_MISSING_AUTH_HEADER: True,
            KEY_USER: {
                KEY_USERNAME: USER_ANONYMOUS,
                KEY_PASSWORD: "",
                KEY_PERMISSIONS: [],
                KEY_ALLOW_HOME_DIR: True,
            },
        },
    )
    storage_spy = mocker.spy(FileSystemProvider, "_get_fs_path")
    etag_spy = mocker.spy(DAVProvider, "_get_res_etag_from_res_path")
    response = await _request(allowed, DAVMethod.HEAD, HOME_FILE_URL)
    assert response.status_code == HTTPStatus.OK
    storage_spy.reset_mock()
    etag_spy.reset_mock()

    denied = _client(
        homes,
        [],
        anonymous={
            KEY_ENABLE: True,
            KEY_ALLOW_MISSING_AUTH_HEADER: True,
            KEY_USER: {
                KEY_USERNAME: USER_ANONYMOUS,
                KEY_PASSWORD: "",
                KEY_PERMISSIONS: [],
                KEY_ALLOW_HOME_DIR: False,
            },
        },
    )
    response = await _request(denied, DAVMethod.HEAD, HOME_FILE_URL)
    assert response.status_code == HTTPStatus.UNAUTHORIZED
    assert storage_spy.call_count == 0
    assert etag_spy.call_count == 0

    response = await _request(
        denied,
        DAVMethod.PUT,
        HOME_FILE_URL,
        headers={HEADER_IF: b'(["etag"])'},
        data=HOME_ALICE_CONTENT,
    )
    assert response.status_code == HTTPStatus.UNAUTHORIZED
    assert storage_spy.call_count == 0
    assert etag_spy.call_count == 0


def test_home_dir_missing_username_fail_closed(tmp_path: Path) -> None:
    provider = FileSystemProvider(
        config=Config(),
        prefix=DAVPath(HOME_PREFIX),
        uri=f"file://{tmp_path}",
        home_dir=True,
        read_only=False,
        ignore_property_extra=False,
    )
    request = create_dav_request_object(DAVMethod.GET, HOME_FILE_URL)
    request.user = DAVUser("", "", [], False)
    assert provider.check_request_access(request) is False
    with pytest.raises(DAVException):
        provider.get_lock_namespace(request)
    with pytest.raises(DAVException):
        provider._get_fs_path(DAVPath(f"/{HOME_FILE_NAME}"), None)


@pytest.mark.parametrize("request_ifs_strict", [False, True])
async def test_home_dir_if_etag_uses_current_user(
    tmp_path: Path, request_ifs_strict: bool
) -> None:
    homes = tmp_path / "homes"
    _create_home(homes, USER_ALICE, HOME_FILE_NAME, HOME_ALICE_CONTENT)
    _create_home(homes, USER_BOB, HOME_FILE_NAME, HOME_BOB_CONTENT)
    client = _client(
        homes,
        [_account(USER_ALICE), _account(USER_BOB)],
        request_ifs_strict=request_ifs_strict,
    )

    alice_etag = (
        await _request(
            client,
            DAVMethod.HEAD,
            HOME_FILE_URL,
            headers=_auth_headers(USER_ALICE),
        )
    ).headers[HEADER_ETAG]
    bob_etag = (
        await _request(
            client,
            DAVMethod.HEAD,
            HOME_FILE_URL,
            headers=_auth_headers(USER_BOB),
        )
    ).headers[HEADER_ETAG]
    assert alice_etag != bob_etag

    response = await _request(
        client,
        DAVMethod.PUT,
        HOME_FILE_URL,
        headers={
            **_auth_headers(USER_ALICE),
            HEADER_IF: f"([{bob_etag.decode()}])".encode(),
        },
        data=HOME_BOB_UPDATED,
    )
    assert response.status_code == HTTPStatus.PRECONDITION_FAILED

    response = await _request(
        client,
        DAVMethod.PUT,
        HOME_FILE_URL,
        headers={
            **_auth_headers(USER_ALICE),
            HEADER_IF: f"<{HOME_FILE_URL}> ([{alice_etag.decode()}])".encode(),
        },
        data=HOME_BOB_UPDATED,
    )
    assert response.status_code in {HTTPStatus.OK, HTTPStatus.NO_CONTENT}
    assert (homes / USER_ALICE / HOME_FILE_NAME).read_bytes() == HOME_BOB_UPDATED


async def test_home_dir_lock_namespace_isolation(tmp_path: Path) -> None:
    homes = tmp_path / "homes"
    _create_home(homes, USER_ALICE, HOME_FILE_NAME, HOME_ALICE_CONTENT)
    _create_home(homes, USER_BOB, HOME_FILE_NAME, HOME_BOB_CONTENT)
    client = _client(homes, [_account(USER_ALICE), _account(USER_BOB)])

    lock_response = await _request(
        client,
        DAVMethod.LOCK,
        HOME_FILE_URL,
        headers={**_auth_headers(USER_ALICE), **XML_HEADERS, HEADER_DEPTH: DEPTH_ZERO},
        data=LOCK_BODY,
    )
    assert lock_response.status_code == HTTPStatus.OK
    alice_token = lock_response.headers[HEADER_LOCK_TOKEN].decode("utf-8")
    token_value = alice_token.split(":", 1)[1]

    bob_propfind = await _request(
        client,
        DAVMethod.PROPFIND,
        HOME_FILE_URL,
        headers={
            **_auth_headers(USER_BOB),
            **XML_HEADERS,
            HEADER_DEPTH: DEPTH_ZERO,
        },
        data=PROPFIND_LOCK_BODY,
    )
    assert bob_propfind.status_code == HTTPStatus.MULTI_STATUS
    assert token_value.encode() not in bob_propfind.data

    bob_put = await _request(
        client,
        DAVMethod.PUT,
        HOME_FILE_URL,
        headers=_auth_headers(USER_BOB),
        data=HOME_BOB_UPDATED,
    )
    assert bob_put.status_code in {HTTPStatus.OK, HTTPStatus.NO_CONTENT}
    assert (homes / USER_BOB / HOME_FILE_NAME).read_bytes() == HOME_BOB_UPDATED

    bob_unlock = await _request(
        client,
        DAVMethod.UNLOCK,
        HOME_FILE_URL,
        headers={
            **_auth_headers(USER_BOB),
            HEADER_LOCK_TOKEN: f"<{alice_token}>".encode(),
        },
    )
    assert bob_unlock.status_code == HTTPStatus.CONFLICT

    alice_propfind = await _request(
        client,
        DAVMethod.PROPFIND,
        HOME_FILE_URL,
        headers={
            **_auth_headers(USER_ALICE),
            **XML_HEADERS,
            HEADER_DEPTH: DEPTH_ZERO,
        },
        data=PROPFIND_LOCK_BODY,
    )
    assert alice_propfind.status_code == HTTPStatus.MULTI_STATUS
    assert token_value.encode() in alice_propfind.data

    alice_unlock = await _request(
        client,
        DAVMethod.UNLOCK,
        HOME_FILE_URL,
        headers={
            **_auth_headers(USER_ALICE),
            HEADER_LOCK_TOKEN: f"<{alice_token}>".encode(),
        },
    )
    assert alice_unlock.status_code == HTTPStatus.NO_CONTENT


async def test_home_dir_lock_namespace_lifecycle(tmp_path: Path) -> None:
    homes = tmp_path / "homes"
    _create_home(homes, USER_ALICE, HOME_FILE_NAME, HOME_ALICE_CONTENT)
    _create_home(homes, USER_BOB, HOME_FILE_NAME, HOME_BOB_CONTENT)
    client = _client(homes, [_account(USER_ALICE), _account(USER_BOB)])

    alice_lock = await _request(
        client,
        DAVMethod.LOCK,
        HOME_FILE_URL,
        headers={**_auth_headers(USER_ALICE), **XML_HEADERS, HEADER_DEPTH: DEPTH_ZERO},
        data=LOCK_BODY,
    )
    assert alice_lock.status_code == HTTPStatus.OK
    alice_token = alice_lock.headers[HEADER_LOCK_TOKEN].decode("utf-8")
    bob_lock = await _request(
        client,
        DAVMethod.LOCK,
        HOME_FILE_URL,
        headers={**_auth_headers(USER_BOB), **XML_HEADERS, HEADER_DEPTH: DEPTH_ZERO},
        data=LOCK_BODY,
    )
    assert bob_lock.status_code == HTTPStatus.OK
    bob_token = bob_lock.headers[HEADER_LOCK_TOKEN].decode("utf-8")
    assert alice_token != bob_token

    for headers, token in (
        (_auth_headers(USER_ALICE), alice_token),
        (_auth_headers(USER_BOB), bob_token),
    ):
        refresh = await _request(
            client,
            DAVMethod.LOCK,
            HOME_FILE_URL,
            headers={**headers, HEADER_IF: f"(<{token}>)".encode()},
        )
        assert refresh.status_code == HTTPStatus.OK
        assert refresh.headers[HEADER_LOCK_TOKEN].decode("utf-8") == token

    delete_response = await _request(
        client,
        DAVMethod.DELETE,
        HOME_FILE_URL,
        headers={
            **_auth_headers(USER_ALICE),
            HEADER_IF: f"(<{alice_token}>)".encode(),
        },
    )
    assert delete_response.status_code == HTTPStatus.NO_CONTENT
    assert not (homes / USER_ALICE / HOME_FILE_NAME).exists()
    assert (homes / USER_BOB / HOME_FILE_NAME).read_bytes() == HOME_BOB_CONTENT

    bob_propfind = await _request(
        client,
        DAVMethod.PROPFIND,
        HOME_FILE_URL,
        headers={
            **_auth_headers(USER_BOB),
            **XML_HEADERS,
            HEADER_DEPTH: DEPTH_ZERO,
        },
        data=PROPFIND_LOCK_BODY,
    )
    assert bob_propfind.status_code == HTTPStatus.MULTI_STATUS
    bob_token_value = bob_token.split(":", 1)[1]
    alice_token_value = alice_token.split(":", 1)[1]
    assert bob_token_value.encode() in bob_propfind.data
    assert alice_token_value.encode() not in bob_propfind.data

    bob_unlock = await _request(
        client,
        DAVMethod.UNLOCK,
        HOME_FILE_URL,
        headers={
            **_auth_headers(USER_BOB),
            HEADER_LOCK_TOKEN: f"<{bob_token}>".encode(),
        },
    )
    assert bob_unlock.status_code == HTTPStatus.NO_CONTENT
