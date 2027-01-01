# @scry.entry
# id: code.test-prompt-shared-content~7e76a247
# kind: code
# status: active
# weight: 0.85
# tags: ["scope:runtime", "runtime", "topic:prompt", "prompt",
#        "topic:tests", "tests", "inbox-as-email", "shared-prompt",
#        "build-system-prompt", "pytest"]
# summary: >
#   Tests for shared wake prompt content in build_system_prompt()
#   (agent/runtime/prompt.py). Covers the inbox-as-email paragraph
#   (tracks must know that sending the originator an inbox message IS
#   emailing them — no separate mailer needed). Also: shared-prompt test,
#   inbox-as-email, build_system_prompt, inbox notifier email, originator
#   email via inbox, reflect track send originator, no separate mailer.
# rationale: >
#   Keeps the inbox-as-email paragraph from being accidentally removed
#   from the shared prompt. Without it, tracks build separate mailers
#   instead of using the inbox mechanism that already delivers emails.
# applies: >
#   changing build_system_prompt, adding to shared prompt, testing prompt
#   content, inbox-as-email regression, stagebase-validator mailer recap
# seeded_questions:
#   - "Is the inbox-as-email paragraph in the shared wake prompt?"
#   - "Test that tracks know inbox sends are emails"
#   - "build_system_prompt inbox email test"
#   - "shared prompt regression test"
# @scry.entry.end

"""Tests for shared wake prompt content (build_system_prompt)."""
from __future__ import annotations

from pathlib import Path

import pytest

import agent.runtime.prompt as prompt_mod
from agent.runtime.prompt import build_system_prompt


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture(autouse=True)
def patch_project_root(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    """Point PROJECT_ROOT at a tmp dir with minimal required stubs."""
    # Required by build_system_prompt
    (tmp_path / "concept.md").write_text("concept stub\n")
    (tmp_path / "wake.md").write_text("wake stub\n")
    # Optional; absence is logged but not fatal
    (tmp_path / "agent" / "design").mkdir(parents=True)
    (tmp_path / "agent" / "design" / "reflection.md").write_text(
        "reflection stub\n"
    )
    monkeypatch.setattr(prompt_mod, "PROJECT_ROOT", tmp_path)
    return tmp_path


# ---------------------------------------------------------------------------
# Inbox-as-email paragraph
# ---------------------------------------------------------------------------

class TestInboxAsEmailParagraph:
    def test_paragraph_present(self):
        """build_system_prompt() must contain the inbox-as-email paragraph."""
        prompt = build_system_prompt()
        assert "inbox IS the email channel" in prompt

    def test_paragraph_names_mcp_tool(self):
        """The paragraph must name the MCP tool tracks use to send."""
        prompt = build_system_prompt()
        assert "mcp__reflect__track send" in prompt
        assert "to=originator" in prompt

    def test_paragraph_mentions_cli_alternative(self):
        """The paragraph must also mention the CLI shorthand."""
        prompt = build_system_prompt()
        assert "reflect track send originator" in prompt

    def test_paragraph_says_no_separate_mailer(self):
        """The paragraph must tell tracks not to build a separate mailer."""
        prompt = build_system_prompt()
        assert "mailer" in prompt

    def test_paragraph_mentions_reply_routing(self):
        """The paragraph must say the originator's reply routes back to inbox."""
        prompt = build_system_prompt()
        assert "reply" in prompt.lower()
        assert "inbox" in prompt.lower()


# ---------------------------------------------------------------------------
# Blocker-email rule
# ---------------------------------------------------------------------------

class TestBlockerEmailRule:
    def test_rule_present(self):
        """build_system_prompt() must contain the blocker-email rule."""
        prompt = build_system_prompt()
        assert "Blocked on someone other than the originator" in prompt

    def test_rule_names_subject_prefix(self):
        """The rule must specify the 'Blocked:' subject prefix."""
        prompt = build_system_prompt()
        assert "Blocked:" in prompt

    def test_rule_names_blocked_on_trigger(self):
        """The rule must reference the blocked-on-trigger followup dir."""
        prompt = build_system_prompt()
        assert "blocked-on-trigger" in prompt

    def test_rule_says_one_message_per_blocker(self):
        """The rule must say not to re-send while the same blocker stands."""
        prompt = build_system_prompt()
        assert "do not re-send" in prompt


# ---------------------------------------------------------------------------
# Blocked on the originator: ask a question (action items retired 2026-12-30)
# ---------------------------------------------------------------------------

def _paragraph(prompt: str, head: str) -> str:
    start = prompt.index(head)
    end = prompt.index("\n\n", start)
    return " ".join(prompt[start:end].split())


class TestBlockedOnOriginatorRule:
    def test_wake_blocked_on_originator_mints_a_question(self):
        prompt = build_system_prompt()
        para = _paragraph(prompt, "**Blocked on the originator?")
        assert "reflect question mint" in para and "--followup <name>" in para
        assert "question action=mint" in para          # the MCP tool
        assert "action-item" not in para

    def test_originator_wait_does_not_send_a_blocked_message(self):
        para = _paragraph(build_system_prompt(), "**Blocked on the originator?")
        assert "do not block the followup by hand" in para
        assert "do not send a `Blocked:`" in para

    def test_wait_on_anyone_else_still_sends_blocked_message(self):
        para = _paragraph(build_system_prompt(), "**Blocked on someone other than the originator?")
        assert "subject starts with" in para and "`Blocked:`" in para
        assert "anyone other than the originator" in para

    def test_the_hand_block_on_the_originator_is_gone(self):
        prompt = build_system_prompt()
        assert "Parking on the originator" not in prompt
        assert '--waiting-on originator' not in prompt
