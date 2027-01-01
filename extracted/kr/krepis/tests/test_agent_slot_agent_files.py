"""Per-agent registry rows and failure pages written from one template per kind."""
from __future__ import annotations

from pathlib import Path

import pytest

from krepis.agent_slot import agent_files

CONFIG = """\
live_defaults:
  unit: x-{agent}.service
live:
  ada:
    leads: {check_minutes: 5}
  bo-b: {}
"""


def tree(root: Path) -> Path:
    config = root / "config.yaml"
    config.write_text(CONFIG, encoding="utf-8")
    files = {
        "all/registry/agent-slot-{agent}.yaml": "component_id: agent-slot-{agent}\nlabel: '{Agent} slot'\n",
        "all/pages/{agent}_health.yaml": "headline: '{Agent} is down'\n",
        "leads/registry/agent-lead-{agent}.yaml": "component_id: agent-lead-{agent}\n",
    }
    for name, text in files.items():
        path = root / "templates" / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    return config


def test_each_live_agent_gets_the_common_files_and_those_of_the_features_its_own_block_turns_on(tmp_path: Path) -> None:
    config = tree(tmp_path)
    assert agent_files.main([str(config)]) == 0
    assert sorted(p.name for p in (tmp_path / "observability.d").iterdir()) == [
        "agent-lead-ada.yaml", "agent-slot-ada.yaml", "agent-slot-bo-b.yaml"]
    text = (tmp_path / "observability.d" / "agent-slot-bo-b.yaml").read_text(encoding="utf-8")
    assert text.splitlines()[1:] == ["component_id: agent-slot-bo-b", "label: 'Bo B slot'"]
    assert text.startswith(agent_files.PREFIX) and "templates/all/registry/agent-slot-{agent}.yaml" in text
    assert (tmp_path / "failure-pages" / "ada_health.yaml").is_file()
    assert agent_files.main([str(config), "--check"]) == 0


def test_a_hand_edited_copy_fails_the_check_and_is_written_again(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    config = tree(tmp_path)
    agent_files.main([str(config)])
    copy = tmp_path / "failure-pages" / "ada_health.yaml"
    copy.write_text(copy.read_text(encoding="utf-8") + "extra: 1\n", encoding="utf-8")
    assert agent_files.main([str(config), "--check"]) == 1
    assert "failure-pages/ada_health.yaml: differs from its template" in capsys.readouterr().err
    agent_files.main([str(config)])
    assert agent_files.main([str(config), "--check"]) == 0


def test_a_written_file_no_template_gives_any_more_is_removed_and_a_hand_file_is_kept(tmp_path: Path) -> None:
    config = tree(tmp_path)
    agent_files.main([str(config)])
    config.write_text(CONFIG.replace("    leads: {check_minutes: 5}\n", "    {}\n").replace("  ada:\n    {}", "  ada: {}"),
                      encoding="utf-8")
    hand = tmp_path / "observability.d" / "box.yaml"
    hand.write_text("component_id: box\n", encoding="utf-8")
    assert agent_files.main([str(config), "--check"]) == 1
    agent_files.main([str(config)])
    assert not (tmp_path / "observability.d" / "agent-lead-ada.yaml").exists()
    assert hand.is_file()


def test_a_missing_template_tree_is_refused_and_no_written_file_is_removed(tmp_path: Path) -> None:
    config = tree(tmp_path)
    agent_files.main([str(config)])
    (tmp_path / "templates").rename(tmp_path / "moved")
    assert agent_files.main([str(config)]) == 2
    assert (tmp_path / "observability.d" / "agent-slot-ada.yaml").is_file()


def test_an_unreadable_deployment_file_names_only_the_error_class(tmp_path: Path,
                                                                    capsys: pytest.CaptureFixture[str]) -> None:
    config = tree(tmp_path)
    config.write_text("live:\n  ada: [unclosed SENTINEL-VALUE\n", encoding="utf-8")
    assert agent_files.main([str(config)]) == 2
    assert "SENTINEL" not in capsys.readouterr().err
