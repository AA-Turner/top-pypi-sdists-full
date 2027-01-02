"""Regression tests for credential validation across all authentication paths."""

import hashlib
import logging
from pathlib import Path
from typing import Any

import pytest

import asgi_webdav.auth as auth_module
from asgi_webdav.auth import DAVAuth, DAVPassword, HTTPBasicAuth, HTTPDigestAuth
from asgi_webdav.cache import DAVCacheType
from asgi_webdav.config import generate_config_from_dict
from asgi_webdav.constants import DAVUser
from asgi_webdav.exceptions import DAVExceptionConfig
from asgi_webdav.template import TemplateLoader

from .kits.asgi import (
    ASGIRequest,
    ASGITestClient,
    create_dav_request_object,
    get_webdav_app,
)

USERNAME = "username"
USER_PASSWORD = "password"
REALM = "ASGI-WebDAV"
LDAP_URI = "ldap://127.0.0.1:1"
LDAP_ACCOUNT_PASSWORD = (
    f"<ldap>#2#{LDAP_URI}#cert_policy=try#uid={{username}},cn=users,dc=example,dc=test"
)
USERNAME_RAW_EMPTY = "raw-empty"
USERNAME_RAW = "raw-user"
USERNAME_HASHLIB = "hash-user"
USERNAME_DIGEST = "digest-user"
USERNAME_DIGEST_PRECOMPUTED = "digest-precomputed"
USERNAME_DIGEST_EMPTY = "digest-empty"
USERNAME_DIGEST_OTHER_REALM = "digest-other-realm"
USERNAME_LDAP = "ldap-user"
USERNAME_ANONYMOUS = "anonymous"
USERNAME_ADMIN = "admin"
USERNAME_LDAP_STYLE = "user-ldap"
USERNAME_UNDERSCORE = "user_a"
USERNAME_UNICODE = "张三"
USERNAME_UNICODE_UNDERSCORE = "用户_1"
USERNAME_UNICODE_HYPHEN = "测试-用户"
USERNAME_EMAIL = "用户@example.com"
USERNAME_COMBINING = "e\u0301"
USERNAME_LEADING_UNDERSCORE = "_user"
USERNAME_BAD_PATH = "bad/name"
USERNAME_TRAVERSAL = "../outside"
USERNAME_INVALID_SPACE = " user"
PASSWORD_WRONG = "wrong"
WRONG_REALM = "OtherRealm"


def _basic_headers(username: str, password: str) -> dict[bytes, bytes]:
    return ASGITestClient.create_basic_authorization_headers(username, password)


def _auth_header_data(headers: dict[bytes, bytes]) -> bytes:
    auth_value = headers[b"authorization"]
    return auth_value[auth_value.find(b" ") + 1 :]


def _config(accounts: list[dict[str, Any]], **extra: Any) -> dict[str, Any]:
    config: dict[str, Any] = {
        "account_mapping": accounts,
        "provider_mapping": [{"prefix": "/", "uri": "memory:///"}],
    }
    config.update(extra)
    return config


def _make_dav_auth(config_object: dict[str, Any]) -> DAVAuth:
    config = generate_config_from_dict(config_object, complete_config=True)
    return DAVAuth(config, TemplateLoader())


def _digest_headers(
    dav_auth: DAVAuth,
    username: str,
    *,
    password: str | None = None,
    ha1: str | None = None,
) -> dict[bytes, bytes]:
    challenge = dav_auth.http_digest_auth.make_auth_challenge_string().decode("utf-8")
    return ASGITestClient.create_digest_authorization_headers(
        "GET",
        "/",
        challenge,
        username,
        password=password,
        ha1=ha1,
    )


def _hashlib_password(password: str) -> str:
    digest = hashlib.sha256(f"salt:{password}".encode()).hexdigest()
    return f"<hashlib>:sha256:salt:{digest}"


def _digest_password(username: str, password: str) -> str:
    ha1 = hashlib.md5(f"{username}:{REALM}:{password}".encode()).hexdigest()
    return f"<digest>:{REALM}:{ha1}"


@pytest.mark.parametrize(
    "username",
    [
        USERNAME,
        USERNAME_LDAP_STYLE,
        USERNAME_UNDERSCORE,
        USERNAME_ANONYMOUS,
        USERNAME_ADMIN,
        USERNAME_UNICODE,
        USERNAME_UNICODE_UNDERSCORE,
        USERNAME_UNICODE_HYPHEN,
        USERNAME_EMAIL,
        USERNAME_COMBINING,
        USERNAME_LEADING_UNDERSCORE,
        "a" * 128,
    ],
)
def test_valid_usernames(username: str) -> None:
    assert auth_module._is_valid_username(username)


@pytest.mark.parametrize(
    "username",
    [
        "",
        ".",
        "..",
        "user.",
        "张三/..",
        "张三\\用户",
        "../张三",
        "user\x00",
        "user\u3000",
        "user\u200b",
        "user\u202e",
        "user😀",
        "user\uff0f",
        "user\uff0e",
        "user\u2215",
        "user,",
        "user=",
        "user+",
        "user;",
        "user<",
        "user>",
        "user#",
        'user"',
        "-user",
        "@user",
        ".user",
        "\u0301user",
        USERNAME_INVALID_SPACE,
        "a" * 129,
        "测" * 100,
    ],
)
def test_invalid_usernames(username: str) -> None:
    assert not auth_module._is_valid_username(username)


def test_lone_surrogate_username_rejected_without_startup_error(
    caplog: pytest.LogCaptureFixture,
) -> None:
    assert not auth_module._is_valid_username("\ud800")

    with caplog.at_level(logging.ERROR):
        dav_auth = _make_dav_auth(
            _config(
                [
                    {
                        "username": "\ud800",
                        "password": USER_PASSWORD,
                        "permissions": ["+"],
                    }
                ]
            )
        )
    assert "\ud800" not in dav_auth.user_mapping
    assert "Invalid username in config" in caplog.text


@pytest.mark.parametrize(
    "password,allow_empty,expected",
    [
        ("", False, False),
        ("", True, True),
        ("\x00", True, False),
        ("a\x00b", True, False),
        ("password", False, True),
    ],
)
def test_password_validation(password: str, allow_empty: bool, expected: bool) -> None:
    assert auth_module._is_valid_password(password, allow_empty=allow_empty) is expected


@pytest.mark.asyncio
@pytest.mark.parametrize("password", ["", "\x00", "\x00x", "a\x00"])
@pytest.mark.parametrize("version", ["1", "2"])
async def test_ldap_empty_password_is_never_sent(
    monkeypatch: pytest.MonkeyPatch, password: str, version: str
) -> None:
    async def bind(*args: Any, **kwargs: Any) -> tuple[bool, str | None]:
        raise AssertionError("no bind may be tried")

    monkeypatch.setattr(DAVPassword, "check_ldap_password_v1", bind)
    monkeypatch.setattr(DAVPassword, "check_ldap_password_v2", bind)
    pw_obj = DAVPassword(f"<ldap>#{version}#{LDAP_URI}#cert_policy=try#uid=u")
    valid, message = await pw_obj.check_ldap_password("u", password)
    assert not valid
    assert message is not None


@pytest.mark.asyncio
async def test_ldap_empty_password_rejected_for_anonymous_account(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async def bind(*args: Any, **kwargs: Any) -> tuple[bool, str | None]:
        raise AssertionError("no bind may be tried")

    monkeypatch.setattr(DAVPassword, "check_ldap_password_v1", bind)
    monkeypatch.setattr(DAVPassword, "check_ldap_password_v2", bind)
    user = DAVUser(
        username=USERNAME_ANONYMOUS,
        password=LDAP_ACCOUNT_PASSWORD,
        permissions=["+"],
        admin=False,
        anonymous=True,
    )
    assert not await HTTPBasicAuth.check_password(user, "")


@pytest.mark.asyncio
async def test_basic_check_rejects_empty_and_nul_for_non_anonymous() -> None:
    users = [
        DAVUser(
            username=USERNAME,
            password=USER_PASSWORD,
            permissions=["+"],
            admin=False,
        ),
        DAVUser(
            username=USERNAME,
            password=_hashlib_password(USER_PASSWORD),
            permissions=["+"],
            admin=False,
        ),
        DAVUser(
            username=USERNAME,
            password=_digest_password(USERNAME, USER_PASSWORD),
            permissions=["+"],
            admin=False,
        ),
        DAVUser(
            username=USERNAME,
            password=LDAP_ACCOUNT_PASSWORD,
            permissions=["+"],
            admin=False,
        ),
    ]
    for user in users:
        for password in ("", "\x00", "\x00x", "a\x00"):
            assert not await HTTPBasicAuth.check_password(user, password)
    for user in users[:3]:
        assert not await HTTPBasicAuth.check_password(user, PASSWORD_WRONG)
        assert await HTTPBasicAuth.check_password(user, USER_PASSWORD)


@pytest.mark.asyncio
async def test_basic_check_anonymous_empty_password() -> None:
    user = DAVUser(
        username=USERNAME_ANONYMOUS,
        password="",
        permissions=["+"],
        admin=False,
        anonymous=True,
    )
    assert await HTTPBasicAuth.check_password(user, "")
    for password in ("\x00", "\x00x", "x"):
        assert not await HTTPBasicAuth.check_password(user, password)

    non_empty = DAVUser(
        username=USERNAME_ANONYMOUS,
        password=USER_PASSWORD,
        permissions=["+"],
        admin=False,
        anonymous=True,
    )
    assert not await HTTPBasicAuth.check_password(non_empty, "")
    assert await HTTPBasicAuth.check_password(non_empty, USER_PASSWORD)


@pytest.mark.asyncio
async def test_basic_http_rejects_empty_and_nul_for_non_anonymous() -> None:
    accounts: list[dict[str, Any]] = [
        {"username": USERNAME_RAW_EMPTY, "password": "", "permissions": ["+"]},
        {"username": USERNAME_RAW, "password": USER_PASSWORD, "permissions": ["+"]},
        {
            "username": USERNAME_HASHLIB,
            "password": _hashlib_password(USER_PASSWORD),
            "permissions": ["+"],
        },
        {
            "username": USERNAME_DIGEST,
            "password": _digest_password(USERNAME_DIGEST, USER_PASSWORD),
            "permissions": ["+"],
        },
        {
            "username": USERNAME_LDAP,
            "password": LDAP_ACCOUNT_PASSWORD,
            "permissions": ["+"],
        },
    ]
    client = ASGITestClient(get_webdav_app(config_object=_config(accounts)))
    for account in accounts:
        username = account["username"]
        for password in ("", "\x00", "\x00x", "a\x00"):
            response = await client.get("/", headers=_basic_headers(username, password))
            assert response.status_code == 401
    response = await client.get(
        "/", headers=_basic_headers(USERNAME_RAW, USER_PASSWORD)
    )
    assert response.status_code == 200


@pytest.mark.asyncio
async def test_basic_http_anonymous_empty_password() -> None:
    config = _config(
        [],
        anonymous={
            "enable": True,
            "user": {
                "username": USERNAME_ANONYMOUS,
                "password": "",
                "permissions": ["+"],
            },
        },
    )
    client = ASGITestClient(get_webdav_app(config_object=config))
    response = await client.get("/", headers=_basic_headers(USERNAME_ANONYMOUS, ""))
    assert response.status_code == 200
    response = await client.get("/", headers=_basic_headers(USERNAME_ANONYMOUS, "\x00"))
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_basic_invalid_configured_username_rejected_before_mapping() -> None:
    config = _config(
        [
            {
                "username": USERNAME_BAD_PATH,
                "password": USER_PASSWORD,
                "permissions": ["+"],
            }
        ]
    )
    dav_auth = _make_dav_auth(config)
    assert USERNAME_BAD_PATH not in dav_auth.user_mapping

    headers = _basic_headers(USERNAME_BAD_PATH, USER_PASSWORD)
    request = create_dav_request_object("GET", "/", headers=headers)
    assert await dav_auth.pick_out_user(request) == "no permission"

    client = ASGITestClient(get_webdav_app(config_object=config))
    response = await client.get("/", headers=headers)
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_basic_invalid_base64_and_utf8_return_401() -> None:
    config = _config(
        [{"username": USERNAME, "password": USER_PASSWORD, "permissions": ["+"]}]
    )
    client = ASGITestClient(get_webdav_app(config_object=config))
    for value in (
        b"Basic " + b"AAAA",
        b"Basic " + b"not-base64!!!",
        b"Basic /w==",
    ):
        response = await client.get("/", headers={b"authorization": value})
        assert response.status_code == 401


@pytest.mark.asyncio
async def test_digest_rejects_empty_password_and_allows_anonymous() -> None:
    empty_digest_ha1 = hashlib.md5(
        f"{USERNAME_DIGEST_EMPTY}:{REALM}:".encode()
    ).hexdigest()
    config = _config(
        [
            {"username": USERNAME_RAW_EMPTY, "password": "", "permissions": ["+"]},
            {
                "username": USERNAME_DIGEST_EMPTY,
                "password": f"<digest>:{REALM}:{empty_digest_ha1}",
                "permissions": ["+"],
            },
            {
                "username": USERNAME_DIGEST,
                "password": USER_PASSWORD,
                "permissions": ["+"],
            },
            {
                "username": USERNAME_DIGEST_PRECOMPUTED,
                "password": _digest_password(
                    USERNAME_DIGEST_PRECOMPUTED, USER_PASSWORD
                ),
                "permissions": ["+"],
            },
        ],
        http_digest_auth={"enable": True},
    )
    dav_auth = _make_dav_auth(config)

    for username, password, ha1 in (
        (USERNAME_RAW_EMPTY, "", None),
        (USERNAME_DIGEST_EMPTY, None, empty_digest_ha1),
    ):
        headers = _digest_headers(dav_auth, username, password=password, ha1=ha1)
        request = create_dav_request_object("GET", "/", headers=headers)
        assert await dav_auth.pick_out_user(request) == "no permission"

    accepted_ha1 = hashlib.md5(
        f"{USERNAME_DIGEST}:{REALM}:{USER_PASSWORD}".encode()
    ).hexdigest()
    headers = _digest_headers(dav_auth, USERNAME_DIGEST, ha1=accepted_ha1)
    request = create_dav_request_object("GET", "/", headers=headers)
    assert await dav_auth.pick_out_user(request) is None

    headers = _digest_headers(
        dav_auth, USERNAME_DIGEST_PRECOMPUTED, password=USER_PASSWORD
    )
    request = create_dav_request_object("GET", "/", headers=headers)
    assert await dav_auth.pick_out_user(request) is None

    # anonymous accounts accept empty credentials in Digest too
    anon_empty_raw = _config(
        [],
        http_digest_auth={"enable": True},
        anonymous={"enable": True},
    )
    anon_auth = _make_dav_auth(anon_empty_raw)
    headers = _digest_headers(anon_auth, USERNAME_ANONYMOUS, password="")
    request = create_dav_request_object("GET", "/", headers=headers)
    assert await anon_auth.pick_out_user(request) is None

    anon_empty_digest_ha1 = hashlib.md5(
        f"{USERNAME_ANONYMOUS}:{REALM}:".encode()
    ).hexdigest()
    anon_digest = _config(
        [],
        http_digest_auth={"enable": True},
        anonymous={
            "enable": True,
            "user": {
                "username": USERNAME_ANONYMOUS,
                "password": f"<digest>:{REALM}:{anon_empty_digest_ha1}",
                "permissions": ["+"],
            },
        },
    )
    anon_digest_auth = _make_dav_auth(anon_digest)
    headers = _digest_headers(
        anon_digest_auth, USERNAME_ANONYMOUS, ha1=anon_empty_digest_ha1
    )
    request = create_dav_request_object("GET", "/", headers=headers)
    assert await anon_digest_auth.pick_out_user(request) is None


@pytest.mark.parametrize("anonymous", [False, True])
def test_digest_raw_password_with_nul_is_rejected(anonymous: bool) -> None:
    digest_auth = HTTPDigestAuth(realm=REALM)
    user = DAVUser(
        username=USERNAME_ANONYMOUS,
        password="a\x00b",
        permissions=["+"],
        admin=False,
        anonymous=anonymous,
    )
    assert digest_auth.build_ha1_digest(user) is None


def test_digest_empty_ha1_realms_with_mismatched_credential_realm() -> None:
    digest_auth = HTTPDigestAuth(realm=REALM)
    username = USERNAME_DIGEST_OTHER_REALM

    def make_user(stored_credential: str) -> DAVUser:
        return DAVUser(
            username=username,
            password=stored_credential,
            permissions=["+"],
            admin=False,
        )

    challenge_empty_ha1 = hashlib.md5(f"{username}:{REALM}:".encode()).hexdigest()
    credential_empty_ha1 = hashlib.md5(
        f"{username}:{WRONG_REALM}:".encode()
    ).hexdigest()
    non_empty_ha1 = hashlib.md5(
        f"{username}:{WRONG_REALM}:{USER_PASSWORD}".encode()
    ).hexdigest()

    assert (
        digest_auth.build_ha1_digest(
            make_user(f"<digest>:{WRONG_REALM}:{challenge_empty_ha1}")
        )
        is None
    )
    assert (
        digest_auth.build_ha1_digest(
            make_user(f"<digest>:{WRONG_REALM}:{credential_empty_ha1}")
        )
        is None
    )
    assert (
        digest_auth.build_ha1_digest(
            make_user(f"<digest>:{WRONG_REALM}:{non_empty_ha1}")
        )
        == non_empty_ha1
    )


@pytest.mark.asyncio
async def test_digest_username_validation_and_unicode() -> None:
    config = _config(
        [
            {
                "username": USERNAME_UNICODE,
                "password": USER_PASSWORD,
                "permissions": ["+"],
            },
            {"username": USERNAME, "password": USER_PASSWORD, "permissions": ["+"]},
        ],
        http_digest_auth={"enable": True},
    )
    dav_auth = _make_dav_auth(config)

    headers = _digest_headers(dav_auth, USERNAME_UNICODE, password=USER_PASSWORD)
    request = create_dav_request_object("GET", "/", headers=headers)
    assert await dav_auth.pick_out_user(request) is None

    headers = _digest_headers(dav_auth, USERNAME_TRAVERSAL, password=USER_PASSWORD)
    request = create_dav_request_object("GET", "/", headers=headers)
    assert await dav_auth.pick_out_user(request) == "no permission"


@pytest.mark.asyncio
async def test_basic_username_validation_with_unicode_and_traversal(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async def accept(*args: Any, **kwargs: Any) -> tuple[bool, str | None]:
        return True, None

    monkeypatch.setattr(DAVPassword, "check_ldap_password", accept)
    dav_auth = _make_dav_auth(
        _config(
            [
                {
                    "username": "*ldap",
                    "password": LDAP_ACCOUNT_PASSWORD,
                    "permissions": ["+"],
                }
            ]
        )
    )
    for username, accepted in (
        (USERNAME_UNICODE, True),
        (USERNAME_UNICODE_UNDERSCORE, True),
        (USERNAME_TRAVERSAL, False),
        ("a/b", False),
        ("a\\b", False),
    ):
        headers = _basic_headers(username, USER_PASSWORD)
        request = create_dav_request_object("GET", "/", headers=headers)
        message = await dav_auth.pick_out_user(request)
        if accepted:
            assert message is None
        else:
            assert message is not None


@pytest.mark.asyncio
async def test_unicode_home_dir(tmp_path: Path) -> None:
    homes = tmp_path / "homes"
    home = homes / USERNAME_UNICODE
    home.mkdir(parents=True)
    (home / "hello.txt").write_text("你好", encoding="utf-8")
    (tmp_path / "outside").mkdir()
    (tmp_path / "outside" / "secret.txt").write_text("secret", encoding="utf-8")
    config = {
        "account_mapping": [
            {
                "username": USERNAME_UNICODE,
                "password": USER_PASSWORD,
                "permissions": ["+"],
            }
        ],
        "provider_mapping": [
            {"prefix": "/~", "uri": f"file://{homes}", "home_dir": True}
        ],
    }
    client = ASGITestClient(get_webdav_app(config_object=config))

    client.request = ASGIRequest(
        "HEAD", "/~/hello.txt", _basic_headers(USERNAME_UNICODE, USER_PASSWORD), b""
    )
    response = await client._call_method()
    assert response.status_code == 200

    client.request = ASGIRequest(
        "HEAD", "/~/secret.txt", _basic_headers(USERNAME_TRAVERSAL, USER_PASSWORD), b""
    )
    response = await client._call_method()
    assert response.status_code == 401


@pytest.mark.asyncio
@pytest.mark.parametrize("cache_type", [DAVCacheType.MEMORY, DAVCacheType.BYPASS])
async def test_cache_behavior(cache_type: DAVCacheType) -> None:
    config = _config(
        [
            {
                "username": USERNAME,
                "password": USER_PASSWORD,
                "permissions": ["+"],
            },
            {
                "username": USERNAME_RAW_EMPTY,
                "password": "",
                "permissions": ["+"],
            },
        ],
        http_basic_auth={"cache_type": cache_type.name.lower()},
    )
    dav_auth = _make_dav_auth(config)
    headers = _basic_headers(USERNAME, USER_PASSWORD)
    auth_header_data = _auth_header_data(headers)

    request = create_dav_request_object("GET", "/", headers=headers)
    assert await dav_auth.pick_out_user(request) is None
    request = create_dav_request_object("GET", "/", headers=headers)
    assert await dav_auth.pick_out_user(request) is None
    cached_user = await dav_auth.http_basic_auth.get_user_from_cache(auth_header_data)
    if cache_type is DAVCacheType.MEMORY:
        assert cached_user is not None
    else:
        assert cached_user is None

    bad_headers = _basic_headers(USERNAME_BAD_PATH, USER_PASSWORD)
    bad_header_data = _auth_header_data(bad_headers)
    for _ in range(2):
        request = create_dav_request_object("GET", "/", headers=bad_headers)
        assert await dav_auth.pick_out_user(request) == "no permission"
    assert await dav_auth.http_basic_auth.get_user_from_cache(bad_header_data) is None

    empty_headers = _basic_headers(USERNAME_RAW_EMPTY, "")
    empty_header_data = _auth_header_data(empty_headers)
    for _ in range(2):
        request = create_dav_request_object("GET", "/", headers=empty_headers)
        assert await dav_auth.pick_out_user(request) == "no permission"
    assert await dav_auth.http_basic_auth.get_user_from_cache(empty_header_data) is None

    if cache_type is DAVCacheType.MEMORY:
        injected = DAVUser(
            username=USERNAME_BAD_PATH,
            password=USER_PASSWORD,
            permissions=["+"],
            admin=False,
        )
        await dav_auth.http_basic_auth.update_user_to_cache(auth_header_data, injected)
        request = create_dav_request_object("GET", "/", headers=headers)
        assert await dav_auth.pick_out_user(request) == "no permission"


@pytest.mark.asyncio
async def test_anonymous_empty_password_is_cached() -> None:
    config = _config(
        [],
        anonymous={
            "enable": True,
            "user": {
                "username": USERNAME_ANONYMOUS,
                "password": "",
                "permissions": ["+"],
            },
        },
    )
    dav_auth = _make_dav_auth(config)
    headers = _basic_headers(USERNAME_ANONYMOUS, "")
    auth_header_data = _auth_header_data(headers)
    request = create_dav_request_object("GET", "/", headers=headers)
    assert await dav_auth.pick_out_user(request) is None
    assert (
        await dav_auth.http_basic_auth.get_user_from_cache(auth_header_data) is not None
    )


def test_config_layer_warnings(caplog: pytest.LogCaptureFixture) -> None:
    with caplog.at_level(logging.WARNING):
        _make_dav_auth(
            _config(
                [
                    {
                        "username": USERNAME_BAD_PATH,
                        "password": USER_PASSWORD,
                        "permissions": ["+"],
                    }
                ]
            )
        )
    assert "Invalid username in config" in caplog.text

    caplog.clear()
    with caplog.at_level(logging.WARNING):
        _make_dav_auth(
            _config(
                [
                    {
                        "username": "*ldap",
                        "password": LDAP_ACCOUNT_PASSWORD,
                        "permissions": ["+"],
                    }
                ]
            )
        )
    assert "Invalid username in config" not in caplog.text


def test_anonymous_flag_and_missing_anonymous_user() -> None:
    config = _config([], anonymous={"enable": True, "allow_missing_auth_header": False})
    dav_auth = _make_dav_auth(config)
    anonymous_user = dav_auth.user_mapping[USERNAME_ANONYMOUS]
    assert anonymous_user.anonymous is True
    assert dav_auth.anonymous_auto_match_user is None

    missing_config = generate_config_from_dict(
        _config([], anonymous={"enable": True}), complete_config=True
    )
    missing_config.account_mapping = [
        account
        for account in missing_config.account_mapping
        if account.username != USERNAME_ANONYMOUS
    ]
    with pytest.raises(DAVExceptionConfig):
        DAVAuth(missing_config, TemplateLoader())
