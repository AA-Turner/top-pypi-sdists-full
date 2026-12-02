"""`cmpnd skill install|uninstall|status` against a temporary home folder.

Every test runs with HOME, the config folder and the current folder in a
temporary path, and with a small fake bundle, so the real skill text can change
without touching these tests.
"""

from __future__ import annotations

import argparse
import io
import json
import os
import shutil
from pathlib import Path

import pytest

from cmpnd.cli import api_client
from cmpnd.cli.commands import skill as skill_cmd
from cmpnd.cli.skill import agents, bundle, install

BUNDLE = {
    "SKILL.md": b"---\nname: cmpnd\n---\n# Cmpnd\n",
    "references/setup.md": b"# Setup\n",
}
BUNDLE_NEXT = {
    "SKILL.md": b"---\nname: cmpnd\n---\n# Cmpnd, revised\n",
    "references/setup.md": b"# Setup\n",
    "references/new.md": b"# New\n",
}


@pytest.fixture
def home(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    home = tmp_path / "home"
    home.mkdir()
    project = tmp_path / "project"
    project.mkdir()
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("CMPND_CONFIG_DIR", str(home / ".config" / "cmpnd"))
    monkeypatch.chdir(project)
    use_bundle(monkeypatch, BUNDLE, "0.91.0")
    # No command here may read stdin; a read would hang an agent.
    monkeypatch.setattr("sys.stdin", _NoStdin())
    return home


class _NoStdin(io.StringIO):
    def read(self, *args: object) -> str:
        raise AssertionError("cmpnd skill read stdin")

    def readline(self, *args: object) -> str:
        raise AssertionError("cmpnd skill read stdin")


def use_bundle(monkeypatch: pytest.MonkeyPatch, files: dict[str, bytes], version: str) -> None:
    monkeypatch.setattr(bundle, "files", lambda: dict(files))
    monkeypatch.setattr(bundle, "cli_version", lambda: version)


def make_agent_home(home: Path, *markers: str) -> None:
    for marker in markers:
        (home / marker).mkdir(parents=True, exist_ok=True)


def run(argv: list[str]) -> tuple[int, str]:
    """Run `cmpnd skill ...` through its handlers and return (exit code, stdout)."""
    parser = argparse.ArgumentParser()
    skill_cmd.register(parser.add_subparsers(dest="resource"))
    args = parser.parse_args(["skill", *argv])
    out = io.StringIO()
    code = 0
    import contextlib

    with contextlib.redirect_stdout(out):
        try:
            args.func(None, args)
        except SystemExit as e:
            code = int(e.code or 0)
        except api_client.CliError as e:
            out.write(f"ERROR: {e}\n")
            code = 1
    return code, out.getvalue()


def record_of(folder: Path) -> dict:
    return json.loads((folder / install.RECORD_NAME).read_text())


# --------------------------------------------------------------------------
# The agent table and detection
# --------------------------------------------------------------------------


class TestAgents:
    def test_the_table_has_eight_verified_agents(self):
        assert sorted(agents.verified_ids()) == sorted(
            ["claude-code", "codex", "cursor", "gemini-cli", "copilot", "pi", "cline", "opencode"]
        )

    def test_detection_uses_home_markers_only(self, home: Path):
        # A project folder named .claude says nothing about the machine.
        (Path.cwd() / ".claude").mkdir()
        assert agents.detect(home).verified == ()
        make_agent_home(home, ".claude")
        assert [a.id for a in agents.detect(home).verified] == ["claude-code"]

    def test_detection_separates_unverified_agents(self, home: Path):
        make_agent_home(home, ".codex", ".hermes")
        found = agents.detect(home)
        assert [a.id for a in found.verified] == ["codex"]
        assert "hermes-agent" in [a.id for a in found.unverified]

    def test_detection_lists_every_path_it_checked(self, home: Path):
        found = agents.detect(home)
        assert home / ".claude" in found.checked
        assert all(p.is_relative_to(home) for p in found.checked)

    def test_claude_code_does_not_read_the_shared_folder(self):
        claude = agents.by_id("claude-code")
        codex = agents.by_id("codex")
        assert claude is not None and codex is not None
        assert not claude.reads_shared_folder(agents.USER)
        assert codex.reads_shared_folder(agents.USER)
        assert codex.reads_shared_folder(agents.PROJECT)


# --------------------------------------------------------------------------
# Installing
# --------------------------------------------------------------------------


class TestInstall:
    def test_installs_one_copy_and_links_claude_code(self, home: Path):
        make_agent_home(home, ".claude", ".codex")
        code, out = run(["install"])
        assert code == 0, out
        copy = home / ".agents" / "skills" / "cmpnd"
        link = home / ".claude" / "skills" / "cmpnd"
        assert (copy / "SKILL.md").read_bytes() == BUNDLE["SKILL.md"]
        assert link.is_symlink()
        assert os.readlink(link) == os.path.join("..", "..", ".agents", "skills", "cmpnd")
        assert not (home / ".codex" / "skills" / "cmpnd").exists()
        record = record_of(copy)
        assert record["cli_version"] == "0.91.0"
        assert sorted(record["agents"]) == ["claude-code", "codex"]
        assert record["links"] == [str(link)]
        assert record["files"]["SKILL.md"] == bundle.digest(BUNDLE["SKILL.md"])
        assert "Installed the Cmpnd skill 0.91.0 at ~/.agents/skills/cmpnd" in out

    def test_claude_code_alone_gets_the_same_layout(self, home: Path):
        make_agent_home(home, ".claude")
        assert run(["install"])[0] == 0
        assert (home / ".agents" / "skills" / "cmpnd" / "SKILL.md").is_file()
        assert (home / ".claude" / "skills" / "cmpnd").is_symlink()

    def test_new_files_and_folders_are_world_readable(self, home: Path):
        make_agent_home(home, ".codex")
        run(["install"])
        copy = home / ".agents" / "skills" / "cmpnd"
        assert (copy / "SKILL.md").stat().st_mode & 0o777 == 0o644
        assert (copy / "references").stat().st_mode & 0o777 == 0o755

    def test_the_registry_lists_the_copy(self, home: Path):
        make_agent_home(home, ".codex")
        run(["install"])
        assert install.read_registry() == [home / ".agents" / "skills" / "cmpnd"]

    def test_a_second_install_with_the_same_files_writes_nothing(self, home: Path):
        make_agent_home(home, ".claude")
        run(["install"])
        copy = home / ".agents" / "skills" / "cmpnd"
        before = record_of(copy)["installed_at"]
        (copy / install.RECORD_NAME).touch()
        mtime = (copy / install.RECORD_NAME).stat().st_mtime_ns
        code, out = run(["install"])
        assert code == 0
        assert "already current" in out
        assert record_of(copy)["installed_at"] == before
        assert (copy / install.RECORD_NAME).stat().st_mtime_ns == mtime

    def test_an_update_replaces_the_files_and_keeps_the_users_own(self, home: Path, monkeypatch: pytest.MonkeyPatch):
        make_agent_home(home, ".claude")
        run(["install"])
        copy = home / ".agents" / "skills" / "cmpnd"
        (copy / "notes.md").write_text("mine")
        use_bundle(monkeypatch, BUNDLE_NEXT, "0.92.0")
        code, out = run(["install"])
        assert code == 0, out
        assert (copy / "SKILL.md").read_bytes() == BUNDLE_NEXT["SKILL.md"]
        assert (copy / "references" / "new.md").is_file()
        assert (copy / "notes.md").read_text() == "mine"
        assert "notes.md" not in record_of(copy)["files"]
        assert "It replaces version 0.91.0." in out
        assert not [p for p in copy.parent.iterdir() if p.name.startswith(".cmpnd.")]

    def test_an_edited_file_stops_the_install(self, home: Path, monkeypatch: pytest.MonkeyPatch):
        make_agent_home(home, ".claude")
        run(["install"])
        copy = home / ".agents" / "skills" / "cmpnd"
        (copy / "SKILL.md").write_text("my edit")
        use_bundle(monkeypatch, BUNDLE_NEXT, "0.92.0")
        code, out = run(["install"])
        assert code == 1
        assert "edited files: SKILL.md" in out
        assert (copy / "SKILL.md").read_text() == "my edit"
        code, _ = run(["install", "--force"])
        assert code == 0
        assert (copy / "SKILL.md").read_bytes() == BUNDLE_NEXT["SKILL.md"]

    def test_a_newer_install_is_replaced_when_asked(self, home: Path, monkeypatch: pytest.MonkeyPatch):
        make_agent_home(home, ".claude")
        use_bundle(monkeypatch, BUNDLE_NEXT, "0.92.0")
        run(["install"])
        use_bundle(monkeypatch, BUNDLE, "0.91.0")
        code, out = run(["install"])
        assert code == 0, out
        assert "It replaces version 0.92.0." in out
        assert record_of(home / ".agents" / "skills" / "cmpnd")["cli_version"] == "0.91.0"

    def test_a_link_into_a_clone_is_replaced_and_the_clone_is_left_alone(self, home: Path, tmp_path: Path):
        make_agent_home(home, ".claude")
        clone = tmp_path / "src" / "cmpnd-skill" / "cmpnd"
        clone.mkdir(parents=True)
        (clone / "SKILL.md").write_text("clone")
        (home / ".claude" / "skills").mkdir(parents=True)
        (home / ".claude" / "skills" / "cmpnd").symlink_to(clone)
        code, out = run(["install"])
        assert code == 0, out
        assert "replaces a link to" in out
        assert str(clone) in out or "src/cmpnd-skill/cmpnd" in out
        assert (clone / "SKILL.md").read_text() == "clone"
        link = home / ".claude" / "skills" / "cmpnd"
        assert link.resolve() == (home / ".agents" / "skills" / "cmpnd").resolve()

    def test_a_folder_the_cli_did_not_write_needs_force(self, home: Path):
        make_agent_home(home, ".codex")
        foreign = home / ".agents" / "skills" / "cmpnd"
        foreign.mkdir(parents=True)
        (foreign / "SKILL.md").write_text("someone else's")
        code, out = run(["install"])
        assert code == 1
        assert "did not write it" in out
        assert (foreign / "SKILL.md").read_text() == "someone else's"
        assert run(["install", "--force"])[0] == 0
        assert (foreign / "SKILL.md").read_bytes() == BUNDLE["SKILL.md"]

    def test_a_link_site_folder_the_cli_did_not_write_needs_force(self, home: Path):
        make_agent_home(home, ".claude")
        foreign = home / ".claude" / "skills" / "cmpnd"
        foreign.mkdir(parents=True)
        (foreign / "SKILL.md").write_text("old manual copy")
        code, out = run(["install"])
        assert code == 1
        assert "~/.claude/skills/cmpnd exists and the CLI did not write it" in out
        assert not (home / ".agents" / "skills" / "cmpnd").exists()
        assert run(["install", "--force"])[0] == 0
        assert foreign.is_symlink()

    def test_adding_an_agent_keeps_the_ones_installed_before(self, home: Path):
        run(["install", "--agent", "claude-code"])
        code, _ = run(["install", "--agent", "cursor"])
        assert code == 0
        record = record_of(home / ".agents" / "skills" / "cmpnd")
        assert sorted(record["agents"]) == ["claude-code", "cursor"]
        assert (home / ".claude" / "skills" / "cmpnd").is_symlink()

    def test_unverified_agents_install_only_when_named(self, home: Path):
        make_agent_home(home, ".claude", ".hermes")
        code, out = run(["install"])
        assert code == 0
        assert "Hermes Agent" in out and "--agent hermes-agent" in out
        assert not (home / ".hermes" / "skills" / "cmpnd").exists()
        code, out = run(["install", "--agent", "hermes-agent"])
        assert code == 0, out
        assert (home / ".hermes" / "skills" / "cmpnd").is_symlink()
        assert "(unverified)" in out

    def test_no_agent_found_names_the_flag(self, home: Path):
        code, out = run(["install"])
        assert code == 1
        assert "--agent" in out and "claude-code" in out

    def test_an_unknown_agent_is_refused(self, home: Path):
        code, out = run(["install", "--agent", "nope"])
        assert code == 1
        assert "Unknown agent 'nope'" in out

    def test_an_agent_with_no_user_folder_is_refused(self, home: Path):
        code, out = run(["install", "--agent", "claude-desktop"])
        assert code == 1
        assert "no user-scope skills folder" in out

    def test_a_project_install_links_claude_code_inside_the_project(self, home: Path):
        code, _ = run(["install", "--project", "--agent", "claude-code", "--agent", "codex"])
        assert code == 0
        project = Path.cwd()
        assert (project / ".agents" / "skills" / "cmpnd" / "SKILL.md").is_file()
        link = project / ".claude" / "skills" / "cmpnd"
        assert os.readlink(link) == os.path.join("..", "..", ".agents", "skills", "cmpnd")
        assert not (home / ".agents").exists()

    def test_dir_writes_a_plain_copy(self, home: Path, tmp_path: Path):
        target = tmp_path / "workspace" / ".claude" / "skills"
        code, out = run(["install", "--dir", str(target)])
        assert code == 0, out
        assert (target / "cmpnd" / "SKILL.md").read_bytes() == BUNDLE["SKILL.md"]
        assert record_of(target / "cmpnd")["links"] == []

    def test_dry_run_writes_nothing_and_lists_checked_paths(self, home: Path):
        make_agent_home(home, ".claude")
        code, out = run(["install", "--dry-run"])
        assert code == 0
        assert "Would install" in out
        assert "~/.claude" in out
        assert not (home / ".agents").exists()
        assert not install.registry_path().exists()

    def test_dry_run_json_prints_each_files_contents(self, home: Path):
        make_agent_home(home, ".claude")
        code, out = run(["install", "--dry-run", "--json"])
        assert code == 0
        data = json.loads(out)
        assert data["result"] == "planned"
        assert data["files"]["references/setup.md"] == "# Setup\n"

    def test_a_failure_puts_everything_back(self, home: Path, monkeypatch: pytest.MonkeyPatch):
        make_agent_home(home, ".claude")
        run(["install"])
        copy = home / ".agents" / "skills" / "cmpnd"
        link = home / ".claude" / "skills" / "cmpnd"
        use_bundle(monkeypatch, BUNDLE_NEXT, "0.92.0")

        def broken_symlink(*_a: object, **_k: object) -> None:
            raise OSError("disk full")

        monkeypatch.setattr(install.os, "symlink", broken_symlink)
        with pytest.raises(OSError):
            install.execute_install(
                install.plan_install(install.scope_for(False, None), install.choose_agents(None), force=False)
            )
        monkeypatch.undo()
        assert (copy / "SKILL.md").read_bytes() == BUNDLE["SKILL.md"]
        assert record_of(copy)["cli_version"] == "0.91.0"
        assert link.is_symlink() and link.resolve() == copy.resolve()
        assert sorted(p.name for p in copy.parent.iterdir()) == ["cmpnd"]

    def test_a_deleted_file_is_restored(self, home: Path):
        make_agent_home(home, ".claude")
        run(["install"])
        copy = home / ".agents" / "skills" / "cmpnd"
        (copy / "references" / "setup.md").unlink()
        code, out = run(["install"])
        assert code == 0, out
        assert "already current" not in out
        assert (copy / "references" / "setup.md").read_bytes() == BUNDLE["references/setup.md"]

    def test_user_files_in_a_copy_at_a_link_path_need_force(self, home: Path):
        make_agent_home(home, ".claude")
        plan = install.plan_install(install.scope_for(False, None), install.choose_agents(None), force=False)
        install.execute_install(plan, use_links=False)
        site = home / ".claude" / "skills" / "cmpnd"
        (site / "notes.md").write_text("mine")
        code, out = run(["install"])
        assert code == 1
        assert "notes.md" in out
        assert (site / "notes.md").read_text() == "mine"

    def test_a_failed_registry_write_puts_everything_back(self, home: Path, monkeypatch: pytest.MonkeyPatch):
        make_agent_home(home, ".claude")
        run(["install"])
        copy = home / ".agents" / "skills" / "cmpnd"
        use_bundle(monkeypatch, BUNDLE_NEXT, "0.92.0")

        def broken_register(_copy: Path) -> None:
            raise OSError("config folder is read-only")

        monkeypatch.setattr(install, "_register", broken_register)
        with pytest.raises(OSError):
            install.execute_install(
                install.plan_install(install.scope_for(False, None), install.choose_agents(None), force=False)
            )
        assert record_of(copy)["cli_version"] == "0.91.0"
        assert (copy / "SKILL.md").read_bytes() == BUNDLE["SKILL.md"]
        assert sorted(p.name for p in copy.parent.iterdir()) == ["cmpnd"]

    def test_a_file_added_during_an_update_stops_it(self, home: Path, monkeypatch: pytest.MonkeyPatch):
        make_agent_home(home, ".claude")
        run(["install"])
        copy = home / ".agents" / "skills" / "cmpnd"
        use_bundle(monkeypatch, BUNDLE_NEXT, "0.92.0")
        plan = install.plan_install(install.scope_for(False, None), install.choose_agents(None), force=False)
        (copy / "late.md").write_text("written after the plan")
        with pytest.raises(install.SkillError, match="changed during the install"):
            install.execute_install(plan)
        assert (copy / "late.md").read_text() == "written after the plan"
        assert record_of(copy)["cli_version"] == "0.91.0"

    def test_the_registry_keeps_both_entries_when_two_installs_register(self, home: Path):
        import threading

        copies = [home / f"skills-{i}" / "cmpnd" for i in range(8)]
        threads = [threading.Thread(target=install._register, args=(c,)) for c in copies]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        assert sorted(install.read_registry()) == sorted(copies)
        assert not install.registry_path().with_suffix(".lock").exists()

    def test_without_symlinks_each_agent_gets_a_copy(self, home: Path):
        make_agent_home(home, ".claude")
        plan = install.plan_install(install.scope_for(False, None), install.choose_agents(None), force=False)
        install.execute_install(plan, use_links=False)
        site = home / ".claude" / "skills" / "cmpnd"
        assert site.is_dir() and not site.is_symlink()
        assert (site / "SKILL.md").read_bytes() == BUNDLE["SKILL.md"]


# --------------------------------------------------------------------------
# Uninstalling
# --------------------------------------------------------------------------


class TestUninstall:
    def test_removes_the_copy_and_its_links(self, home: Path):
        make_agent_home(home, ".claude")
        run(["install"])
        code, out = run(["uninstall"])
        assert code == 0, out
        assert not (home / ".agents" / "skills" / "cmpnd").exists()
        assert not (home / ".claude" / "skills" / "cmpnd").is_symlink()
        assert install.read_registry() == []

    def test_keeps_a_copy_with_edits_unless_forced(self, home: Path):
        make_agent_home(home, ".claude")
        run(["install"])
        copy = home / ".agents" / "skills" / "cmpnd"
        (copy / "notes.md").write_text("mine")
        code, out = run(["uninstall"])
        assert code == 1
        assert "notes.md" in out
        assert copy.exists()
        assert run(["uninstall", "--force"])[0] == 0
        assert not copy.exists()

    def test_an_agent_removes_only_its_link(self, home: Path):
        run(["install", "--agent", "claude-code", "--agent", "codex"])
        code, out = run(["uninstall", "--agent", "claude-code"])
        assert code == 0, out
        copy = home / ".agents" / "skills" / "cmpnd"
        assert copy.exists()
        assert not (home / ".claude" / "skills" / "cmpnd").is_symlink()
        assert record_of(copy)["agents"] == ["codex"]
        assert record_of(copy)["links"] == []

    def test_removes_copies_written_in_place_of_links(self, home: Path):
        make_agent_home(home, ".claude")
        plan = install.plan_install(install.scope_for(False, None), install.choose_agents(None), force=False)
        install.execute_install(plan, use_links=False)
        site = home / ".claude" / "skills" / "cmpnd"
        assert site.is_dir() and not site.is_symlink()
        code, out = run(["uninstall"])
        assert code == 0, out
        assert not site.exists()
        assert not (home / ".agents" / "skills" / "cmpnd").exists()

    def test_a_recorded_path_outside_the_scope_is_left_alone(self, home: Path, tmp_path: Path):
        run(["install", "--project", "--agent", "claude-code"])
        project = Path.cwd()
        other = tmp_path / "other-project" / ".claude" / "skills" / "cmpnd"
        other.mkdir(parents=True)
        copy = project / ".agents" / "skills" / "cmpnd"
        # A committed record names another project's skill folder as one of its links.
        record = record_of(copy)
        record["links"].append(str(other))
        (copy / install.RECORD_NAME).write_text(json.dumps(record))
        shutil.copytree(copy, other, dirs_exist_ok=True)
        code, out = run(["uninstall", "--project"])
        assert code == 0, out
        assert not copy.exists()
        assert (other / "SKILL.md").exists()

    def test_leaves_a_link_it_did_not_make(self, home: Path, tmp_path: Path):
        clone = tmp_path / "clone"
        clone.mkdir()
        (home / ".agents" / "skills").mkdir(parents=True)
        (home / ".agents" / "skills" / "cmpnd").symlink_to(clone)
        code, out = run(["uninstall"])
        assert code == 1
        assert "did not make" in out
        assert (home / ".agents" / "skills" / "cmpnd").is_symlink()


# --------------------------------------------------------------------------
# Status
# --------------------------------------------------------------------------


def states(out: str) -> dict[str, str]:
    data = json.loads(out)
    return {entry["path"]: entry["state"] for entry in data["installs"]}


class TestStatus:
    def test_nothing_installed(self, home: Path):
        code, out = run(["status"])
        assert code == 0
        assert "No Cmpnd skill install found" in out

    def test_current(self, home: Path):
        make_agent_home(home, ".claude")
        run(["install"])
        code, out = run(["status", "--json"])
        assert code == 0
        assert states(out) == {str(home / ".agents" / "skills" / "cmpnd"): "current"}

    def test_stale_exits_one(self, home: Path, monkeypatch: pytest.MonkeyPatch):
        make_agent_home(home, ".claude")
        run(["install"])
        use_bundle(monkeypatch, BUNDLE_NEXT, "0.92.0")
        code, out = run(["status", "--json"])
        assert code == 1
        assert list(states(out).values()) == ["stale"]

    def test_newer_exits_zero(self, home: Path, monkeypatch: pytest.MonkeyPatch):
        make_agent_home(home, ".claude")
        use_bundle(monkeypatch, BUNDLE_NEXT, "0.92.0")
        run(["install"])
        use_bundle(monkeypatch, BUNDLE, "0.91.0")
        code, out = run(["status", "--json"])
        assert code == 0
        assert list(states(out).values()) == ["newer"]

    def test_edited_exits_one(self, home: Path):
        make_agent_home(home, ".claude")
        run(["install"])
        (home / ".agents" / "skills" / "cmpnd" / "SKILL.md").write_text("mine")
        code, out = run(["status", "--json"])
        assert code == 1
        entry = json.loads(out)["installs"][0]
        assert entry["state"] == "edited"
        assert entry["edited"] == ["SKILL.md"]

    def test_missing(self, home: Path):
        make_agent_home(home, ".claude")
        run(["install"])
        import shutil

        shutil.rmtree(home / ".agents" / "skills" / "cmpnd")
        code, out = run(["status", "--json"])
        assert states(out)[str(home / ".agents" / "skills" / "cmpnd")] == "missing"

    def test_a_deleted_file_reads_as_edited(self, home: Path):
        make_agent_home(home, ".claude")
        run(["install"])
        (home / ".agents" / "skills" / "cmpnd" / "references" / "setup.md").unlink()
        code, out = run(["status", "--json"])
        assert code == 1
        entry = json.loads(out)["installs"][0]
        assert entry["state"] == "edited"
        assert entry["edited"] == ["references/setup.md (missing)"]

    def test_an_edit_in_a_copy_at_a_link_path_reads_as_edited(self, home: Path):
        make_agent_home(home, ".claude")
        plan = install.plan_install(install.scope_for(False, None), install.choose_agents(None), force=False)
        install.execute_install(plan, use_links=False)
        site = home / ".claude" / "skills" / "cmpnd"
        (site / "SKILL.md").write_text("mine")
        code, out = run(["status", "--json"])
        assert code == 1
        assert states(out)[str(site)] == "edited"
        assert states(out)[str(home / ".agents" / "skills" / "cmpnd")] == "current"

    def test_linked(self, home: Path, tmp_path: Path):
        clone = tmp_path / "clone"
        clone.mkdir()
        (home / ".claude" / "skills").mkdir(parents=True)
        (home / ".claude" / "skills" / "cmpnd").symlink_to(clone)
        code, out = run(["status", "--json"])
        assert code == 0
        entry = json.loads(out)["installs"][0]
        assert entry["state"] == "linked"
        assert entry["target"] == str(clone)

    def test_a_recorded_link_that_now_points_elsewhere_reads_as_linked(self, home: Path, tmp_path: Path):
        make_agent_home(home, ".claude")
        run(["install"])
        clone = tmp_path / "clone"
        clone.mkdir()
        link = home / ".claude" / "skills" / "cmpnd"
        link.unlink()
        link.symlink_to(clone)
        code, out = run(["status", "--json"])
        assert states(out) == {str(home / ".agents" / "skills" / "cmpnd"): "current", str(link): "linked"}

    def test_finds_a_project_install_from_inside_the_project(self, home: Path):
        run(["install", "--project", "--agent", "codex"])
        code, out = run(["status", "--json"])
        assert states(out) == {str(Path.cwd() / ".agents" / "skills" / "cmpnd"): "current"}

    def test_lists_both_scopes(self, home: Path):
        run(["install", "--agent", "codex"])
        run(["install", "--project", "--agent", "codex"])
        code, out = run(["status", "--json"])
        assert sorted(states(out).values()) == ["current", "current"]

    def test_text_names_the_cli_version(self, home: Path):
        make_agent_home(home, ".claude")
        run(["install"])
        code, out = run(["status"])
        assert "This cmpnd is 0.91.0." in out
        assert "current" in out and "Claude Code" in out


# --------------------------------------------------------------------------
# The real bundle
# --------------------------------------------------------------------------


class TestRealBundle:
    def test_the_package_ships_a_skill(self):
        files = bundle.files()
        assert "SKILL.md" in files
        assert any(name.startswith("references/") for name in files)
        assert not any("__pycache__" in name for name in files)

    def test_version_key_orders_releases(self):
        assert bundle.version_key("0.9.0") < bundle.version_key("0.10.0")
        assert bundle.version_key("0.91.0") == bundle.version_key("0.91.0")
        assert bundle.version_key("0.91.0rc1") == (0, 91, 0)
