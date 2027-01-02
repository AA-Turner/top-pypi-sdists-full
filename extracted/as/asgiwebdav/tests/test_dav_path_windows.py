import ast
import os
from pathlib import Path

import pytest

import asgi_webdav
from asgi_webdav.config import Config, generate_config_from_dict
from asgi_webdav.constants import (
    DAVPath,
    DAVPathImpl,
    DAVPathWindows,
    DAVUser,
    _select_dav_path_class,
)
from asgi_webdav.exceptions import DAVException, DAVRequestParseError
from asgi_webdav.lock import DAVLockKeeper
from asgi_webdav.provider.file_system import FileSystemProvider
from asgi_webdav.provider.memory import MemoryFS
from asgi_webdav.web_dav import WebDAV
from tests.kits.asgi import (
    ASGITestClient,
    create_dav_request_object,
    get_webdav_app,
)

WINDOWS_INVALID_PATHS = (
    "/..\\bob\\secret.txt",
    "/C:evil",
    "/C:\\evil",
    "/\\\\server\\share",
    "//?/C:/x",
    "/.. ",
    "/...",
    "/a.",
    "/a ",
    "/CON",
    "/con.txt",
    "/CON .txt",
    "/NUL",
    "/COM1",
    "/COM¹",
    "/file:stream",
    "/a<b",
    "/a|b",
    "/a?b",
    "/a*b",
)

WINDOWS_VALID_PATHS = (
    "/",
    "/a/b",
    "/日本語/文件",
    "/.hidden",
    "/a..b",
    "/a-b",
    "/a_b@c.d-e",
)

IF_TOKEN = "token"
VALID_IF_HEADER = f"<http://example.com/safe> (<opaquelocktoken:{IF_TOKEN}>)"
WINDOWS_INVALID_IF_HEADER = f"<http://example.com/CON> (<opaquelocktoken:{IF_TOKEN}>)"
CONTROL_CHAR_IF_HEADER = f"<http://example.com/\x00> (<opaquelocktoken:{IF_TOKEN}>)"


@pytest.mark.parametrize("path", WINDOWS_INVALID_PATHS)
def test_dav_path_windows_rejects_invalid_parts(path: str) -> None:
    with pytest.raises(ValueError):
        DAVPathWindows(path)


@pytest.mark.parametrize("path", WINDOWS_VALID_PATHS)
def test_dav_path_windows_accepts_valid_paths(path: str) -> None:
    assert DAVPathWindows(path).raw == path


def test_dav_path_base_part_rules() -> None:
    for path in ("/a\x00b", "/a\nb", "/a\rb", "/a\x7fb"):
        with pytest.raises(ValueError):
            DAVPath(path)

    assert DAVPath("/..\\bob").raw == "/..\\bob"

    with pytest.raises(ValueError):
        DAVPath.validate_part("a/b")
    with pytest.raises(ValueError):
        DAVPathWindows.validate_part("a/b")


def test_dav_path_windows_preserves_subclass() -> None:
    path = DAVPathWindows("/a/b")

    children = (
        path.parent,
        path.get_child(DAVPathWindows("/a")),
        path.add_child("c"),
        path.add_child(DAVPathWindows("/d")),
    )
    assert all(isinstance(child, DAVPathWindows) for child in children)

    with pytest.raises(ValueError):
        path.add_child("a\\b")
    with pytest.raises(ValueError):
        path.add_child(DAVPath("/..\\bob"))


def test_select_dav_path_class() -> None:
    assert _select_dav_path_class("nt") is DAVPathWindows
    assert _select_dav_path_class("posix") is DAVPath
    assert DAVPathImpl is _select_dav_path_class(os.name)


def test_request_path_uses_windows_rules(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr("asgi_webdav.request.DAVPathImpl", DAVPathWindows)

    with pytest.raises(ValueError):
        create_dav_request_object(method="GET", path="/..%5Cbob%5Csecret.txt")

    with pytest.raises(ValueError):
        create_dav_request_object(
            method="MOVE",
            path="/safe",
            headers={"destination": "/..%5Cbob"},
        )


def test_request_rejects_control_char_path() -> None:
    with pytest.raises(ValueError):
        create_dav_request_object(method="GET", path="/a%00b")


def test_request_paths_use_platform_impl(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr("asgi_webdav.request.DAVPathImpl", DAVPathWindows)

    request = create_dav_request_object(
        method="MOVE",
        path="/safe",
        headers={"destination": "/target"},
    )
    assert isinstance(request.src_path, DAVPathWindows)
    assert isinstance(request.dst_path, DAVPathWindows)

    request_with_if = create_dav_request_object(
        method="GET", path="/", headers={"if": VALID_IF_HEADER}
    )
    lock_ifs = request_with_if.lock_ifs
    assert len(lock_ifs) == 1
    assert isinstance(lock_ifs[0].res_path, DAVPathWindows)


def test_request_if_header_rejects_windows_invalid_resource_tag(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr("asgi_webdav.request.DAVPathImpl", DAVPathWindows)
    request = create_dav_request_object(
        method="GET", path="/", headers={"if": WINDOWS_INVALID_IF_HEADER}
    )

    with pytest.raises(DAVRequestParseError):
        _ = request.lock_ifs


def test_request_if_header_rejects_control_char_resource_tag() -> None:
    request = create_dav_request_object(
        method="GET", path="/", headers={"if": CONTROL_CHAR_IF_HEADER}
    )

    with pytest.raises(DAVRequestParseError):
        _ = request.lock_ifs


@pytest.mark.asyncio
async def test_webdav_rejects_invalid_if_resource_tag_with_400(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr("asgi_webdav.request.DAVPathImpl", DAVPathWindows)
    client = ASGITestClient(
        get_webdav_app(
            config_object={
                "anonymous": {"enable": True},
                "provider_mapping": [{"prefix": "/", "uri": "memory:///"}],
            }
        )
    )

    response = await client.get(
        "/",
        headers={b"if": WINDOWS_INVALID_IF_HEADER.encode("utf-8")},
    )
    assert response.status_code == 400


def test_no_direct_dav_path_instantiation() -> None:
    package_root = Path(asgi_webdav.__file__).parent
    direct_calls: list[str] = []
    for source_path in sorted(package_root.rglob("*.py")):
        tree = ast.parse(source_path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if (
                isinstance(node, ast.Call)
                and isinstance(node.func, ast.Name)
                and node.func.id == "DAVPath"
            ):
                direct_calls.append(f"{source_path}:{node.lineno}")

    assert direct_calls == []


def test_webdav_provider_prefix_uses_impl(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr("asgi_webdav.web_dav.DAVPathImpl", DAVPathWindows)

    config = generate_config_from_dict(
        {"provider_mapping": [{"prefix": "/safe", "uri": "memory:///"}]}
    )
    webdav = WebDAV(config)
    assert len(webdav.prefix_provider_mapping) == 1
    assert isinstance(webdav.prefix_provider_mapping[0].prefix, DAVPathWindows)

    invalid_config = generate_config_from_dict(
        {"provider_mapping": [{"prefix": "/CON", "uri": "memory:///"}]}
    )
    with pytest.raises(ValueError):
        WebDAV(invalid_config)


def test_lock_canonical_path_uses_impl(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("asgi_webdav.lock.DAVPathImpl", DAVPathWindows)
    keeper = DAVLockKeeper()

    result = keeper.create(owner="owner", path=DAVPath("/safe"))
    assert result.lock_obj is not None
    assert isinstance(result.lock_obj.path, DAVPathWindows)

    with pytest.raises(ValueError):
        keeper.create(owner="owner", path=DAVPath("/CON"))


def _make_fs_provider(tmp_path: Path, *, home_dir: bool = False) -> FileSystemProvider:
    config = Config()
    return FileSystemProvider(
        config=config,
        prefix=DAVPath("/"),
        uri=f"file://{tmp_path}",
        home_dir=home_dir,
        read_only=False,
        ignore_property_extra=False,
    )


@pytest.mark.asyncio
async def test_fs_listing_skips_control_char_entry(tmp_path: Path) -> None:
    if os.name == "nt":
        pytest.skip("control characters are not valid Windows filenames")

    (tmp_path / "bad\x01name").write_text("bad", encoding="utf-8")
    (tmp_path / "good.txt").write_text("good", encoding="utf-8")

    provider = _make_fs_provider(tmp_path)
    request = create_dav_request_object(
        method="PROPFIND", path="/", headers={"depth": "1"}
    )
    request.dist_src_path = DAVPath("/")
    request.user = DAVUser("testuser", "", ["+"], False)

    result = await provider._do_propfind(request)

    assert set(result) == {DAVPath("/"), DAVPath("/good.txt")}


def test_fs_home_dir_username_mapping_without_platform_validation(
    tmp_path: Path,
) -> None:
    provider = _make_fs_provider(tmp_path, home_dir=True)

    assert provider._get_fs_path(DAVPath("/file"), "CON") == (tmp_path / "CON" / "file")
    assert provider._get_fs_path(DAVPath("/file"), "alice") == (
        tmp_path / "alice" / "file"
    )
    with pytest.raises(DAVException):
        provider._get_fs_path(DAVPath("/file"), None)
    with pytest.raises(DAVException):
        provider._get_fs_path(DAVPath("/file"), "")


def test_memory_fs_default_prefix_uses_impl(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr("asgi_webdav.provider.memory.DAVPathImpl", DAVPathWindows)

    memory_fs = MemoryFS()
    assert isinstance(memory_fs.prefix_path, DAVPathWindows)
    assert DAVPathWindows("/") in memory_fs.data
