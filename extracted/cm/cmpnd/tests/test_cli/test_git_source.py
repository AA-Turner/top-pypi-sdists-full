from __future__ import annotations

import io
import json
import zipfile
from pathlib import Path

import pytest
from dulwich import porcelain
from dulwich.bundle import create_bundle_from_repo, write_bundle
from dulwich.repo import Repo

from cmpnd.cli import git_source
from cmpnd.cli.api_client import CliError


def main_bundle(repo):
    repo.refs[git_source.MAIN] = repo.head()
    data = io.BytesIO()
    write_bundle(data, create_bundle_from_repo(repo, [git_source.MAIN]))
    return data.getvalue()


def test_zip_checkout_includes_edits_and_rejects_a_competing_first_push(tmp_path, mock_client, monkeypatch, checkout):
    monkeypatch.chdir(tmp_path)
    mock_client._endpoint = "https://example.org"
    archive = io.BytesIO()
    with zipfile.ZipFile(archive, "w") as z:
        z.writestr("manifest.json", json.dumps({"program": "qa.py", "authored": True, "entrypoint": "program"}))
        z.writestr("qa.py", "program = 1")
    mock_client.get_bytes.return_value = archive.getvalue()
    me = {"organization": {"id": "o_test"}}
    mock_client.get.side_effect = [
        me,
        {"program_id": "p_test"},
        {"deployment_id": "d_zip"},
        me,
        {},
        me,
        {"tip": checkout.head().decode()},
    ]
    git_source.checkout(mock_client, "qa")
    root = tmp_path / "qa"
    module = root / "api/__init__.py"
    assert module.read_text() == "program = 1"
    module.write_text("program = 2")
    review = git_source.deploy(mock_client, root, None, dry_run=True)
    assert review["files"] == ["api/__init__.py"] and not review["excluded"]
    mock_client.get_bytes.return_value = main_bundle(checkout)
    with pytest.raises(CliError, match="diverged"):
        git_source.deploy(mock_client, root, None, yes=True)
    mock_client.post.assert_not_called()


@pytest.mark.parametrize("path", ["../escape", "/absolute", ".git/config", "x/.GiT/hooks/post-commit", "a\\b"])
def test_checkout_refuses_unsafe_source_members(path):
    with pytest.raises(CliError):
        git_source.check_path(path)


def commit(repo, message):
    porcelain.add(repo, paths=[Path(repo.path) / "api", Path(repo.path) / "frontend"])
    return porcelain.commit(
        repo, message=message, author=b"Author <a@example.org>", committer=b"Author <a@example.org>"
    )


@pytest.fixture
def checkout(tmp_path):
    with Repo.init(tmp_path) as repo:
        for folder in ("api", "frontend"):
            (tmp_path / folder).mkdir()
            (tmp_path / folder / "__init__.py").write_text("# package")
        commit(repo, b"initial")
        yield repo


def test_review_fetches_another_authors_commit_without_touching_local_edits(checkout, tmp_path, mock_client):
    base = checkout.head()
    with porcelain.clone(checkout, tmp_path / "other") as other:
        (tmp_path / "other/api/remote.py").write_text("published")
        tip = commit(other, b"remote edit")
        mock_client.get_bytes.return_value = main_bundle(other)
    local = tmp_path / "api/local.py"
    local.write_text("staged")
    porcelain.add(checkout, paths=[local])
    local.write_text("unstaged")
    index = (tmp_path / ".git/index").read_bytes()
    mock_client.get.side_effect = [{"organization": {"id": "o_test"}}, {"program_id": "p_test"}, {"tip": tip.decode()}]
    with pytest.raises(CliError, match="refs/cmpnd/main"):
        git_source.deploy(mock_client, tmp_path, "qa", dry_run=True)
    assert checkout.head() == base and checkout[b"refs/cmpnd/main"].id == tip
    assert local.read_text() == "unstaged" and (tmp_path / ".git/index").read_bytes() == index
    mock_client.post.assert_not_called()


def test_prepared_tip_excludes_dirty_and_staged_changes(checkout, tmp_path):
    base = checkout.head()
    (tmp_path / "frontend" / "style.css").write_text("body {}")
    tip = commit(checkout, b"CSS")
    (tmp_path / "api" / "local.py").write_text("private")
    porcelain.add(checkout, paths=[tmp_path / "api" / "local.py"])
    (tmp_path / "frontend" / "style.css").write_text("private")
    index = (tmp_path / ".git/index").read_bytes()
    plan = git_source.preview(checkout, base, frontend=True)
    assert plan.tip == tip
    assert plan.outgoing == [tip.decode()]
    assert plan.excluded == ["api/local.py", "frontend/style.css"]
    assert plan.selected == []
    assert (tmp_path / ".git/index").read_bytes() == index
    with pytest.raises(CliError, match="staged"):
        git_source.preview(checkout, tip, frontend=False)


def test_same_tip_only_selects_frontend_and_deletions(checkout, tmp_path):
    (tmp_path / "api" / "__init__.py").write_text("dirty")
    (tmp_path / "frontend" / "__init__.py").unlink()
    (tmp_path / "frontend" / "index.html").write_text("review")
    plan = git_source.preview(checkout, checkout.head(), frontend=True)
    assert plan.selected == ["frontend/__init__.py", "frontend/index.html"]
    assert plan.excluded == ["api/__init__.py"]


def test_history_counts_deleted_files(checkout, tmp_path):
    path = tmp_path / "api" / "large"
    path.write_bytes(bytes((8 << 20) + 1))
    commit(checkout, b"large file")
    path.unlink()
    commit(checkout, b"remove large file")
    with pytest.raises(CliError, match="api/large"):
        git_source.check_history(checkout, checkout.head())


def test_refuses_parent_repository(checkout, tmp_path):
    with pytest.raises(CliError, match="root"):
        git_source.open_checkout(tmp_path / "api")
    assert not (tmp_path / "api/.git").exists()


@pytest.mark.parametrize("shell_mode", [False, True])
def test_first_review_is_read_only_and_ignores_private_files(tmp_path, mock_client, shell_mode):
    api = tmp_path / "api"
    api.mkdir()
    (api / "__init__.py").write_text("program = None")
    (api / ".env").write_text("local")
    (tmp_path / "notes").write_text("local")
    mock_client._endpoint = "https://example.org"
    mock_client.get.side_effect = [{"organization": {"id": "o_1"}}, CliError("missing", status_code=404)]
    if shell_mode:
        from cmpnd.cli import shell

        deploy = shell._make_namespace(mock_client, "https://example.org")["deploy"]
        review = deploy(str(tmp_path), program="researcher", dry_run=True)
    else:
        review = git_source.deploy(mock_client, tmp_path, "researcher", dry_run=True)
    assert review["files"] == [".gitignore", "api/__init__.py"]
    assert review["actions"] == ["deploy_api"]
    assert not (tmp_path / ".git").exists()
    assert not (tmp_path / ".gitignore").exists()
    mock_client.post.assert_not_called()
    mock_client.put.assert_not_called()


def test_frontend_refuses_a_prepared_api_change(checkout, tmp_path, mock_client):
    mock_client._endpoint = "https://example.org"
    mock_client.get.side_effect = [
        {"organization": {"id": "o_1"}},
        {"program_id": "p_1"},
        {"tip": "", "api_tree": "1" * 40, "frontend_tree": ""},
    ]
    with pytest.raises(CliError, match="API tree"):
        git_source.deploy(mock_client, tmp_path, "researcher", frontend=True, dry_run=True)
    mock_client.post.assert_not_called()


def test_review_distinguishes_the_promoted_version_from_the_authored_api(checkout, tmp_path, mock_client):
    mock_client._endpoint = "https://example.org"
    review = git_source.preview(checkout, checkout.head(), frontend=False)
    trees = git_source.proposed_trees(tmp_path, checkout, review)
    state = {
        "tip": checkout.head().decode(),
        "api_tree": trees["api"],
        "frontend_tree": trees["frontend"],
        "deployment_id": "d_source",
        "default_deployment_id": "d_optimized",
        "default_api_tree": trees["api"],
        "fragment_id": "published",
        "publication": "published",
    }
    mock_client.get.side_effect = [{"organization": {"id": "o_1"}}, {"program_id": "p_1"}, state]
    plan = git_source.deploy(mock_client, tmp_path, "researcher", dry_run=True)
    assert plan["frontend_url"] == "https://example.org/ui/frontends/p_1"
    assert plan["default_api_comparison"] == "same_tree_other_deployment"
    assert plan["actions"] == []


def test_warns_when_ignore_rules_do_not_protect_a_tracked_file(checkout, tmp_path, mock_client):
    (tmp_path / ".gitignore").write_text("api/__init__.py\n")
    mock_client._endpoint = "https://example.org"
    mock_client.get.side_effect = [{"organization": {"id": "o_1"}}, {"program_id": "p_1"}, {}]
    plan = git_source.deploy(mock_client, tmp_path, "researcher", dry_run=True)
    assert any("api/__init__.py" in warning for warning in plan["warnings"])
    assert any(".gitignore" in warning for warning in plan["warnings"])
    assert plan["excluded"] == [".gitignore"]
