"""`cmpnd deployments download`: a deployment's download archive, unpacked into a directory or kept as a ZIP.

Driven through the real CLI and a real ``httpx.Client`` over a mock transport, so the
request path and the bytes on disk are what a user gets.
"""

from __future__ import annotations

import io
import json
import sys
import zipfile
from pathlib import Path

import httpx
import pytest

from cmpnd.cli import main

DEPLOYMENT_ID = "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa"


def _archive(files: dict[str, str]) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as archive:
        for name, body in files.items():
            archive.writestr(name, body)
    return buf.getvalue()


DOWNLOAD = {
    "manifest.json": '{"program":"program.py","entrypoint":"program"}',
    "program.py": "import dspy\nprogram = dspy.Predict('q -> a')\n",
    "prompts/system.txt": "Answer briefly.\n",
    "program.json": "{}",
    "main.py": "from program import program\n",
    "requirements.txt": "dspy==3.5.0\n",
    "README.md": "# program\n",
}


def _run(monkeypatch: pytest.MonkeyPatch, args: list[str], answer) -> list[httpx.Request]:
    seen: list[httpx.Request] = []

    def handle(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return answer(request)

    original = httpx.Client
    monkeypatch.setattr(httpx, "Client", lambda *a, **kw: original(*a, transport=httpx.MockTransport(handle), **kw))
    monkeypatch.setattr(sys, "argv", ["cmpnd", "--api-key", "test", "--endpoint", "https://example.test", *args])
    main()
    return seen


def _serves(body: bytes):
    return lambda request: httpx.Response(
        200, content=body, headers={"Content-Type": "application/zip"}, request=request
    )


def test_download_unpacks_the_archive_into_the_directory(monkeypatch, tmp_path, capsys):
    target = tmp_path / "out"
    seen = _run(monkeypatch, ["deployments", "download", DEPLOYMENT_ID, str(target)], _serves(_archive(DOWNLOAD)))

    assert [r.url.path for r in seen] == [f"/api/v1/deployments/{DEPLOYMENT_ID}/source.zip"]
    for name, body in DOWNLOAD.items():
        assert (target / name).read_text() == body
    assert json.loads(capsys.readouterr().out) == {"path": str(target), "format": "directory"}


def test_the_top_level_download_command_is_gone(monkeypatch, tmp_path):
    with pytest.raises(SystemExit) as exc:
        _run(monkeypatch, ["download", DEPLOYMENT_ID, str(tmp_path / "out")], _serves(_archive(DOWNLOAD)))
    assert exc.value.code == 2
    assert not (tmp_path / "out").exists()


def test_download_defaults_to_a_directory_named_for_the_deployment(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    _run(monkeypatch, ["deployments", "download", DEPLOYMENT_ID], _serves(_archive(DOWNLOAD)))
    assert (tmp_path / DEPLOYMENT_ID / "main.py").read_text() == DOWNLOAD["main.py"]


def test_download_zip_writes_the_archive_unopened(monkeypatch, tmp_path, capsys):
    body = _archive(DOWNLOAD)
    target = tmp_path / "program.zip"
    _run(monkeypatch, ["deployments", "download", DEPLOYMENT_ID, "--zip", str(target)], _serves(body))
    assert target.read_bytes() == body
    assert json.loads(capsys.readouterr().out) == {"path": str(target), "format": "zip"}


def test_download_into_an_empty_directory_is_allowed(monkeypatch, tmp_path):
    target = tmp_path / "empty"
    target.mkdir()
    _run(monkeypatch, ["deployments", "download", DEPLOYMENT_ID, str(target)], _serves(_archive(DOWNLOAD)))
    assert (target / "program.py").exists()


@pytest.mark.parametrize(
    "setup",
    [
        pytest.param(lambda d: (d.mkdir(), (d / "keep.txt").write_text("mine")), id="a non-empty directory"),
        pytest.param(lambda d: d.write_text("a file"), id="a file"),
    ],
)
def test_download_refuses_a_target_that_holds_something(monkeypatch, tmp_path, capsys, setup):
    target = tmp_path / "out"
    setup(target)
    with pytest.raises(SystemExit) as exc:
        _run(monkeypatch, ["deployments", "download", DEPLOYMENT_ID, str(target)], _serves(_archive(DOWNLOAD)))
    assert exc.value.code != 0
    assert str(target) in capsys.readouterr().err


def test_download_zip_refuses_to_overwrite_a_file(monkeypatch, tmp_path, capsys):
    target = tmp_path / "program.zip"
    target.write_bytes(b"mine")
    with pytest.raises(SystemExit):
        _run(monkeypatch, ["deployments", "download", DEPLOYMENT_ID, "--zip", str(target)], _serves(_archive(DOWNLOAD)))
    assert target.read_bytes() == b"mine"


@pytest.mark.parametrize("name", ["../escape.py", "/etc/escape.py", "a/../../escape.py", "C:escape.py", "a\\escape.py"])
def test_download_refuses_an_archive_path_outside_the_directory(monkeypatch, tmp_path, capsys, name):
    target = tmp_path / "out"
    with pytest.raises(SystemExit):
        _run(
            monkeypatch,
            ["deployments", "download", DEPLOYMENT_ID, str(target)],
            _serves(_archive({**DOWNLOAD, name: "x"})),
        )
    assert not (tmp_path / "escape.py").exists()
    assert not target.exists() or not any(target.iterdir())
    assert "escape.py" in capsys.readouterr().err


def test_download_reports_serves_refusal(monkeypatch, tmp_path, capsys):
    def refuse(request):
        return httpx.Response(
            409,
            json={
                "error": "this version's source has no manifest naming its program file",
                "error_code": "unsupported_package",
            },
            request=request,
        )

    with pytest.raises(SystemExit):
        _run(monkeypatch, ["deployments", "download", DEPLOYMENT_ID, str(tmp_path / "out")], refuse)
    assert "no manifest naming its program file" in capsys.readouterr().err
    assert not (tmp_path / "out").exists()


def test_the_shell_downloads_through_the_same_handler(monkeypatch, tmp_path):
    from cmpnd.cli import api_client, shell

    body = _archive(DOWNLOAD)
    original = httpx.Client
    monkeypatch.setattr(
        httpx,
        "Client",
        lambda *a, **kw: original(*a, transport=httpx.MockTransport(_serves(body)), **kw),
    )
    client = api_client.ApiClient(api_key="test", endpoint="https://example.test")
    deployment = shell.Deployment(client, {"deployment_id": DEPLOYMENT_ID})
    path = deployment.download(str(tmp_path / "out"))
    assert Path(path) == tmp_path / "out"
    assert (tmp_path / "out" / "README.md").read_text() == DOWNLOAD["README.md"]


def test_download_refuses_two_members_that_land_on_one_file(monkeypatch, tmp_path, capsys):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as archive:
        archive.writestr("main.py", "one")
        archive.writestr("./main.py", "two")
    target = tmp_path / "out"
    with pytest.raises(SystemExit):
        _run(monkeypatch, ["deployments", "download", DEPLOYMENT_ID, str(target)], _serves(buf.getvalue()))
    assert not target.exists() or not any(target.iterdir())
    assert "land on one file" in capsys.readouterr().err


def test_download_refuses_a_directory_and_zip_together(monkeypatch, tmp_path, capsys):
    with pytest.raises(SystemExit):
        _run(
            monkeypatch,
            ["deployments", "download", DEPLOYMENT_ID, str(tmp_path / "out"), "--zip", str(tmp_path / "p.zip")],
            _serves(_archive(DOWNLOAD)),
        )
    assert not (tmp_path / "out").exists() and not (tmp_path / "p.zip").exists()
    assert "not both" in capsys.readouterr().err


@pytest.mark.parametrize(
    ("extra", "named"),
    [
        pytest.param({"Main.py": "x"}, "Main.py", id="names that differ only in case"),
        pytest.param({"main.py/data.txt": "x"}, "main.py", id="a file where another member needs a directory"),
    ],
)
def test_download_refuses_members_that_collide_on_disk(monkeypatch, tmp_path, capsys, extra, named):
    # A case-insensitive filesystem writes Main.py over main.py, and main.py cannot be a
    # file and a directory at once. Either is refused before any file is written.
    target = tmp_path / "out"
    with pytest.raises(SystemExit):
        _run(
            monkeypatch,
            ["deployments", "download", DEPLOYMENT_ID, str(target)],
            _serves(_archive({**DOWNLOAD, **extra})),
        )
    assert not target.exists() or not any(target.iterdir())
    assert named in capsys.readouterr().err
