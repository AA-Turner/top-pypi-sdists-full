"""Genuine or not touched: what an update believes, with the real uv against an index of our own."""

import os
import shutil
import subprocess

import pytest
from fake_index import index  # noqa: F401  (a fixture)
from fake_releases import HAVE, NEW, fake  # noqa: F401  (a fixture)

from rdp_kit_client import updates

UNTOUCHED = "Nothing was changed."


def snapshot(folder):
    return {str(p.relative_to(folder)): (p.lstat().st_size, p.lstat().st_mtime_ns) for p in sorted(folder.rglob("*"))
            if p.is_file() and "__pycache__" not in str(p)}


def installed(index):  # noqa: F811
    index.publish(HAVE)
    index.install(HAVE)
    index.server.requests.clear()
    return snapshot(index.folder / "tools")


def test_a_genuine_one_is_put_in_place_the_way_it_was_installed(index):  # noqa: F811
    installed(index)
    index.publish(NEW)
    done = index.run("update")
    assert done.returncode == 0, done.stdout + done.stderr
    assert index.version() == NEW
    assert f"One step back: uv tool install {updates.NAME}=={HAVE}" in done.stdout
    assert len(index.downloads()) == 1  # what was checked is what was installed
    receipt = (index.folder / "tools" / updates.NAME / "uv-receipt.toml").read_text(encoding="utf-8")
    assert f'requirements = [{{ name = "{updates.NAME}" }}]' in receipt  # not pinned to this version
    assert not list((index.folder / "state").rglob("update-*"))
    assert index.run("update").stdout == f"You have the newest version for this system ({NEW}).\n"
    assert index.uv("tool", "install", f"{updates.NAME}=={HAVE}").returncode == 0  # the way back it names
    assert index.version() == HAVE


@pytest.mark.parametrize("lie, words, downloaded", [
    ({"pypi": "1" * 64}, "wrong checksum: GitHub and PyPI don't have the same", 0),
    ({"publisher": {"repository": "somebody/rdp-kit-client"}}, "wrong signature", 0),
    ({"publisher": {"workflow": "other.yml"}}, "wrong signature", 0),
    ({"publisher": {"kind": "GitLab"}}, "wrong signature", 0),
    ({"subject": "2" * 64}, "wrong signature", 0),
    ({"signer": ("somebody/rdp-kit-client", "release.yml")}, "wrong signature: our own release did not sign", 0),
    ({"way": "crash"}, "the signature can't be checked", 0),
    ({"served": {"__init__.py": "print('another file')"}}, "wrong checksum: what was downloaded is not our file", 1),
    ({"served": b"PK no wheel at all"}, "uv could not do it", 1),
    ({"changed": {"__init__.py": "raise SystemExit(3)"}}, "uv could not do it", 1),
    ({"changed": {"app.py": "import a_module_that_is_missing"}}, "No module named 'a_module_that_is_missing'", 1),
])
def test_anything_else_changes_nothing_and_says_so(index, lie, words, downloaded):  # noqa: F811
    before = installed(index)
    index.publish(NEW, **lie)
    done = index.run("update")
    assert done.returncode == 1 and words in done.stdout and done.stdout.endswith(f"{UNTOUCHED}\n"), done.stdout
    assert len(index.downloads()) == downloaded
    assert snapshot(index.folder / "tools") == before and index.version() == HAVE
    assert not list((index.folder / "state").rglob("update-*"))
    # uv keeps a file it refused in its cache and would install it later without a word: not in the user's cache
    assert not [p for p in (index.folder / "cache").rglob("*") if NEW in p.name]


def test_a_cut_download_changes_nothing(index):  # noqa: F811
    before = installed(index)
    name = index.publish(NEW)
    index.server.answers[f"/files/{name}"] = index.server.answers[f"/files/{name}"][:5000]
    done = index.run("update")
    assert done.returncode == 1 and done.stdout.endswith(f"{UNTOUCHED}\n")
    assert snapshot(index.folder / "tools") == before and index.version() == HAVE


def test_no_provenance_is_no_update(index):  # noqa: F811
    before = installed(index)
    name = index.publish(NEW)
    index.server.answers[f"/integrity/{updates.NAME}/{NEW}/{name}/provenance"] = 404
    done = index.run("update")
    assert done.returncode == 1 and "answered 404" in done.stdout and index.downloads() == []
    assert snapshot(index.folder / "tools") == before


def test_an_older_version_is_never_offered_and_an_old_file_in_a_new_release_neither(index):  # noqa: F811
    installed(index)
    index.publish("20261228.9")
    assert "You have the newest version" in index.run("update").stdout
    index.releases.insert(0, {"tag_name": NEW, "body": "", "assets": index.releases[0]["assets"]})
    assert "You have the newest version" in index.run("update").stdout
    assert index.downloads() == []


def test_withdrawn_is_not_installed(index):  # noqa: F811
    installed(index)
    index.publish(NEW)
    index.files[-1]["yanked"] = "a fault"
    done = index.run("update")
    assert done.returncode == 1 and "was withdrawn" in done.stdout


def test_a_new_one_that_does_not_start_in_its_place_gives_way_to_the_old(index, monkeypatch, tmp_path):  # noqa: F811
    installed(index)
    index.publish(NEW)
    prefix = index.folder / "tools" / updates.NAME
    for key, value in index.env.items():
        monkeypatch.setenv(key, value)
    monkeypatch.setattr(updates, "INDEX", f"{index.server.base}/simple/{updates.NAME}/")
    monkeypatch.setattr(updates, "PYPI", f"{index.server.base}/simple/")
    (tmp_path / "pins.txt").write_text(index.pins, encoding="utf-8")
    monkeypatch.setattr(updates, "CHECKER_PINS", tmp_path / "pins.txt")
    monkeypatch.setattr(updates, "PROVENANCE", f"{index.server.base}/integrity/{updates.NAME}/")
    monkeypatch.setattr(updates, "CARRIED", tmp_path / "none")
    monkeypatch.setattr(updates, "RELEASES", f"{index.server.base}/{updates.OWNER}/{updates.NAME}/releases?per_page=30")
    newer = updates.look(HAVE)
    folder = updates.new_folder(tmp_path / "work")
    updates.get(newer, folder)
    real = updates._starts
    monkeypatch.setattr(updates, "_starts", lambda p, v: v != NEW and real(p, v))
    with pytest.raises(updates.Failed, match=f"doesn't start. Version {HAVE} is still here"):
        updates.put(newer, folder, prefix, HAVE)
    assert index.version() == HAVE


def test_the_old_one_comes_back_with_no_network_and_no_download(index, monkeypatch, tmp_path):  # noqa: F811
    """What uv does when the disk gets full: the old version is gone already, the new one half there."""
    installed(index)
    prefix, folder = index.folder / "tools" / updates.NAME, tmp_path / "work"
    folder.mkdir()
    before = snapshot(prefix)
    for key, value in index.env.items():
        monkeypatch.setenv(key, value)

    def full(*args, env=None):
        shutil.rmtree(prefix)
        (prefix / "bin").mkdir(parents=True)
        raise updates.Failed("uv could not do it: No space left on device")

    monkeypatch.setattr(updates, "run_uv", full)
    index.server.close()
    with pytest.raises(updates.Failed, match=f"No space left on device. Version {HAVE} is still here"):
        updates.put(updates.Newer(NEW), folder, prefix, HAVE)
    assert snapshot(prefix) == before and index.version() == HAVE and not updates.waits(prefix)


def test_no_room_for_the_old_one_beside_changes_nothing(index, monkeypatch, tmp_path):  # noqa: F811
    installed(index)
    prefix = index.folder / "tools" / updates.NAME
    before = snapshot(prefix)

    def full(*args, **kwargs):
        raise OSError(28, "No space left on device")

    monkeypatch.setattr(shutil, "copytree", full)
    with pytest.raises(updates.Failed, match=f"No space left on device. Version {HAVE} is still here"):
        updates.put(updates.Newer(NEW), tmp_path, prefix, HAVE)
    assert snapshot(prefix) == before and not updates.waits(prefix)


def test_links_as_the_users_uv_makes_them_would_point_into_nothing(index):  # noqa: F811
    index.env["UV_LINK_MODE"] = "symlink"
    installed(index)
    index.publish(NEW)
    assert index.run("update").returncode == 0
    done = index.run("--version")
    assert done.returncode == 0 and NEW in done.stdout, done.stderr


def test_the_python_it_was_installed_for_is_kept(index):  # noqa: F811
    others = [line.split()[-1] for line in index.uv("python", "find", "--system", "3.12").stdout.splitlines()]
    if not others:
        pytest.skip("no second Python here")
    index.publish(HAVE)
    assert index.uv("tool", "install", "--python", others[0], updates.NAME).returncode == 0
    index.publish(NEW)
    done = index.run("update")
    python = index.folder / "tools" / updates.NAME / "bin" / "python"
    assert done.returncode == 0, done.stdout
    assert "3.12" in subprocess.run([python, "--version"], capture_output=True, encoding="utf-8").stdout
    assert "3.12" in (python.parent.parent / "uv-receipt.toml").read_text(encoding="utf-8")


def test_uvs_words_are_whole(monkeypatch):
    def run(*args, **kwargs):
        return subprocess.CompletedProcess(args, 2, "", "Using Python\nerror: Failed to install: a.whl\n  Caused by: "
                                                        "Failed to copy to /b\n  Caused by: from /a: No space left\n")

    monkeypatch.setattr(updates, "uv", lambda: "/uv")
    monkeypatch.setattr(subprocess, "run", run)
    with pytest.raises(updates.Failed, match="^uv could not do it: Failed to install: a.whl: No space left$"):
        updates.run_uv("tool", "install")


@pytest.mark.skipif(os.name == "nt", reason="Windows never deletes the folder a program is in")
def test_a_folder_that_is_gone_since_is_no_reason_to_fail(monkeypatch, tmp_path):
    (tmp_path / "gone").mkdir()
    monkeypatch.chdir(tmp_path / "gone")
    (tmp_path / "gone").rmdir()
    updates.uv()
    monkeypatch.chdir(tmp_path)


def test_uv_is_never_taken_from_the_current_folder(monkeypatch, tmp_path):
    evil = tmp_path / ("uv.exe" if os.name == "nt" else "uv")
    evil.write_text("#!/bin/sh\n", encoding="utf-8")
    evil.chmod(0o755)
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("UV", raising=False)
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    monkeypatch.setattr(shutil, "which", lambda name: str(evil))
    assert updates.uv() != str(evil)
    monkeypatch.setattr(shutil, "which", lambda name: "uv")
    assert updates.uv() != "uv"


def test_extras_of_the_user_are_kept_by_showing_the_command(monkeypatch, tmp_path):
    (tmp_path / "uv-receipt.toml").write_text(
        f'[tool]\nrequirements = [{{ name = "{updates.NAME}" }}, {{ name = "other" }}]\nentrypoints = [\n'
        f'{{ name = "{updates.NAME}" }}]\n', encoding="utf-8")
    monkeypatch.setattr(updates.sys, "prefix", str(tmp_path))
    monkeypatch.setattr(updates.metadata, "distribution",
                        lambda name: type("D", (), {"read_text": lambda s, n: {"INSTALLER": "uv"}.get(n)})())
    assert updates.way() == (updates.OTHER, f"uv tool upgrade {updates.NAME}")
