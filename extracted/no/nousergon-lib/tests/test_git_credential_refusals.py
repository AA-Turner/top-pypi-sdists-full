"""Refusals by the Git credential helper before it can mint or send a token.

Each test names the check it guards: a request for another scheme or host, a
malformed repository path, an undeclared mode, or a non-https API URL must
fail with one sanitized event, no stdout, and no call to the mint.
"""

from __future__ import annotations

import io
import secrets
import urllib.request
from pathlib import Path
from typing import Any

import pytest

from nousergon_lib import github_app

TOKEN = "ghs_" + secrets.token_hex(8)
OWNER, REPO, PREFIX = (secrets.token_hex(4) for _ in range(3))
CONFIG = f"""\
github_app:
  owner: o{OWNER}
  ssm_prefix: /{PREFIX}/
  modes:
    push:
      permissions: {{contents: write}}
      repositories: [r{REPO}]
"""


@pytest.fixture
def config_path(tmp_path: Path) -> str:
    path = tmp_path / "config.yaml"
    path.write_text(CONFIG)
    return str(path)


@pytest.fixture
def mints(monkeypatch: pytest.MonkeyPatch) -> list[dict[str, Any]]:
    calls: list[dict[str, Any]] = []

    def fake(**kwargs: Any) -> str:
        calls.append(kwargs)
        return TOKEN

    monkeypatch.setattr(github_app, "installation_token", fake)
    return calls


def _assert_refused(code: int, out: str, err: str, mints: list[dict[str, Any]], reason: str) -> None:
    assert (code, out, mints) == (1, "", [])
    assert len(err.splitlines()) == 1
    assert f"outcome=refused reason={reason}" in err


def _get(config_path: str, request: str, capsys: pytest.CaptureFixture[str]) -> tuple[int, str, str]:
    code = github_app.git_credential_main(["--config", config_path, "--mode", "push", "get"], io.StringIO(request))
    out, err = capsys.readouterr()
    return code, out, err


PATH = f"o{OWNER}/r{REPO}.git"


@pytest.mark.parametrize(
    "credential_request",
    [
        f"protocol=http\nhost=github.com\npath={PATH}\n",
        f"protocol=https\nhost=example.com\npath={PATH}\n",
        f"protocol=https\nhost=github.com.example.com\npath={PATH}\n",
        f"protocol=https\nhost=github.com:8443\npath={PATH}\n",
        f"host=github.com\npath={PATH}\n",
        f"protocol=https\npath={PATH}\n",
    ],
    ids=["protocol-http", "host-other", "host-prefix-suffix", "host-port", "no-protocol", "no-host"],
)
def test_get_refuses_anything_but_https_github_com(
    config_path: str, mints: list[dict[str, Any]], capsys: pytest.CaptureFixture[str], credential_request: str
) -> None:
    code, out, err = _get(config_path, credential_request, capsys)
    _assert_refused(code, out, err, mints, "not_github_https")


@pytest.mark.parametrize(
    "path",
    [f"o{OWNER}/r{REPO}/more", f"o{OWNER}/", f"o{OWNER}/.git"],
    ids=["extra-segment", "trailing-slash", "empty-repo-before-dot-git"],
)
def test_get_refuses_paths_that_are_not_owner_and_repo(
    config_path: str, mints: list[dict[str, Any]], capsys: pytest.CaptureFixture[str], path: str
) -> None:
    request = f"protocol=https\nhost=github.com\npath={path}\n"
    code, out, err = _get(config_path, request, capsys)
    _assert_refused(code, out, err, mints, "path_not_owner_repo")


def test_token_refuses_unknown_mode(config_path: str, mints: list[dict[str, Any]], capsys: pytest.CaptureFixture[str]) -> None:
    code = github_app.git_credential_main(
        ["--config", config_path, "--mode", "missing", "token", f"r{REPO}"]
    )
    out, err = capsys.readouterr()
    _assert_refused(code, out, err, mints, "unknown_mode")


def test_token_refuses_missing_repository(config_path: str, mints: list[dict[str, Any]], capsys: pytest.CaptureFixture[str]) -> None:
    code = github_app.git_credential_main(["--config", config_path, "--mode", "push", "token"])
    out, err = capsys.readouterr()
    _assert_refused(code, out, err, mints, "repo_missing")


@pytest.mark.parametrize("url", ["http://github.com/o/r", "file:///etc/passwd"], ids=["http", "file"])
def test_safe_urlopen_refuses_non_https_without_opening(
    monkeypatch: pytest.MonkeyPatch, url: str
) -> None:
    opened: list[object] = []

    def fake_open(*args: object, **kwargs: object) -> object:
        opened.append((args, kwargs))
        return object()

    monkeypatch.setattr(github_app.urllib.request, "urlopen", fake_open)
    with pytest.raises(github_app.GitHubAppTokenError, match="refusing non-https"):
        github_app._safe_urlopen(urllib.request.Request(url), timeout=30)  # noqa: S310 -- refused before opening
    assert opened == []
