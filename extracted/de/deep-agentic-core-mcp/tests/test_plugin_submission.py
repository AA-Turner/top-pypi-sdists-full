"""Keep Claude's source free of OpenAI agent metadata without losing it in ZIPs."""

import importlib.util
import json
import struct
import subprocess
import sys
import zipfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "prepare_submission", ROOT / "scripts/prepare_submission.py"
)
assert SPEC is not None and SPEC.loader is not None
submission = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(submission)


def test_openai_candidate_preserves_metadata_outside_claude_source(tmp_path: Path) -> None:
    source = submission.SOURCE
    assert not list(source.rglob("agents"))
    assert not list(source.rglob("settings.json"))
    assert not list(source.rglob("commands"))
    candidate = tmp_path / "deepagentlabs"
    submission.copy_candidate(candidate)
    for skill in (source / "skills").iterdir():
        assert (candidate / "skills" / skill.name / "SKILL.md").read_bytes() == (
            skill / "SKILL.md"
        ).read_bytes()
        relative = Path("skills") / skill.name / "agents/openai.yaml"
        assert (candidate / relative).read_bytes() == (
            submission.OPENAI_METADATA / relative
        ).read_bytes()
    assert (candidate / "README.md").read_bytes() == (source / "README.md").read_bytes()
    claude = json.loads((candidate / ".claude-plugin/plugin.json").read_text())
    assert (candidate / claude["icon"]).is_file()
    assert (candidate / claude["icon"]).read_bytes() == (
        submission.OPENAI_METADATA / ".claude-plugin/icon.png"
    ).read_bytes()
    assert claude["version"] == json.loads((candidate / "plugin.json").read_text())["version"]
    for name in submission.PORTABLE_FILES:
        assert (candidate / name).read_bytes() == (submission.OPENAI_METADATA / name).read_bytes()


def test_missing_openai_metadata_fails_before_copy(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    metadata = tmp_path / "metadata"
    metadata.mkdir()
    monkeypatch.setattr(submission, "OPENAI_METADATA", metadata)
    candidate = tmp_path / "candidate"
    with pytest.raises(ValueError, match="must match the source skills"):
        submission.copy_candidate(candidate)
    assert not candidate.exists()


def test_claude_source_text_avoids_restricted_words() -> None:
    submission.check_claude_text(submission.SOURCE)
    manifest = json.loads((submission.SOURCE / ".claude-plugin/plugin.json").read_text())
    assert "email" not in manifest["author"]


@pytest.mark.parametrize(
    "line",
    [
        "differs from installed libraries",
        "run npm first",
        "not shell commands",
        "use $TOKEN",
        "see https://example.com",
        "read resource://docs/catalog",
        "call `core.health`",
        "edit .mcp.json",
        "mail person@example.org",
        "pass --allowedTools",
    ],
)
def test_claude_text_check_rejects_commands_and_addresses(tmp_path: Path, line: str) -> None:
    skill = tmp_path / "skills/demo/SKILL.md"
    skill.parent.mkdir(parents=True)
    skill.write_text(line + "\n")
    with pytest.raises(ValueError, match=r"skills/demo/SKILL\.md:1"):
        submission.check_claude_text(tmp_path)


def test_claude_text_check_allows_tools_and_relative_links(tmp_path: Path) -> None:
    skill = tmp_path / "skills/demo/SKILL.md"
    skill.parent.mkdir(parents=True)
    skill.write_text("Read [the guide](../../references/ecosystem.md), then `core.docs_read`.\n")
    submission.check_claude_text(tmp_path)


def test_claude_readme_allows_addresses_but_not_commands(tmp_path: Path) -> None:
    readme = tmp_path / "README.md"
    readme.write_text("See [docs](https://example.com) or mail person@example.org.\n")
    submission.check_claude_text(tmp_path)
    readme.write_text("Then install the package.\n")
    with pytest.raises(ValueError, match=r"README\.md:1 \(install\)"):
        submission.check_claude_text(tmp_path)


def test_claude_source_image_budget() -> None:
    assert 0 < submission.check_claude_image_budget(submission.SOURCE) <= 500_000


def test_claude_source_holds_only_allowlisted_files() -> None:
    source = submission.SOURCE
    assert submission.check_claude_files(source) == 10
    for name in ("plugin.json", "mcp.json", "LICENSE"):
        assert not (source / name).exists()


@pytest.mark.parametrize(
    "name",
    ["LICENSE", "plugin.json", "mcp.json", "AGENTS.md", "skills/demo/run.sh", "agents/x.md"],
)
def test_claude_allowlist_rejects_other_files(tmp_path: Path, name: str) -> None:
    target = tmp_path / name
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text("content\n")
    with pytest.raises(ValueError, match="outside the Claude allowlist"):
        submission.check_claude_files(tmp_path)


@pytest.mark.parametrize("content", [b"#!/bin/sh\n", b"text\0more"])
def test_claude_allowlist_rejects_disguised_content(tmp_path: Path, content: bytes) -> None:
    (tmp_path / "README.md").write_bytes(content)
    with pytest.raises(ValueError, match="not plain text"):
        submission.check_claude_files(tmp_path)


def test_claude_image_budget_counts_all_images(tmp_path: Path) -> None:
    (tmp_path / "icon.png").write_bytes(b"x" * 300_000)
    assets = tmp_path / "assets"
    assets.mkdir()
    (assets / "second.PNG").write_bytes(b"x" * 200_001)
    with pytest.raises(ValueError, match="Claude image budget exceeded"):
        submission.check_claude_image_budget(tmp_path)


def test_submission_command_validates_the_assembled_openai_icon(tmp_path: Path) -> None:
    output = tmp_path / "submission"
    result = subprocess.run(
        [sys.executable, str(ROOT / "scripts/prepare_submission.py"), "--output", str(output)],
        check=True,
        capture_output=True,
        text=True,
    )
    report = json.loads(result.stdout)
    assert report["claude_source_image_bytes"] <= 500_000
    with zipfile.ZipFile(output / report["archive"]) as bundle:
        icon = bundle.read("deepagentlabs/.claude-plugin/icon.png")
        width, height = struct.unpack(">II", icon[16:24])
        assert 256 <= width == height <= 4096
        assert icon == (submission.OPENAI_METADATA / ".claude-plugin/icon.png").read_bytes()
