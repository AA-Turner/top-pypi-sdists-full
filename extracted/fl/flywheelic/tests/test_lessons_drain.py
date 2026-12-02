"""Lesson capture and the retro drain (METH-77).

`lessons.md` is an append-only inbox of corrections captured at the moment of
friction; the retrospective template is what drains and clears it. The drain is
the load-bearing half — an undrained file looks like coverage — so the two files
are tied here: the template must carry the drain step and its disposition
vocabulary, and the inbox must document the same vocabulary and be clear.
"""

from __future__ import annotations

from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
LESSONS = REPO_ROOT / "methodology" / "lessons.md"
RETRO_TEMPLATE = REPO_ROOT / "methodology" / "templates" / "retrospective.md"

DISPOSITIONS = ("promoted", "followup", "discarded")


@pytest.fixture(scope="module")
def lessons_text() -> str:
    return LESSONS.read_text(encoding="utf-8")


@pytest.fixture(scope="module")
def retro_text() -> str:
    return RETRO_TEMPLATE.read_text(encoding="utf-8")


def test_lessons_inbox_exists_and_documents_its_capture_rule(lessons_text: str) -> None:
    assert "append-only" in lessons_text.lower()
    assert "followups.md" in lessons_text
    assert "inbox" in lessons_text.lower()


def test_retro_template_carries_the_drain_step(retro_text: str) -> None:
    assert "lessons.md" in retro_text
    assert "drain" in retro_text.lower()
    assert "lessons_file_cleared: false" in retro_text


@pytest.mark.parametrize("disposition", DISPOSITIONS)
def test_both_files_share_the_disposition_vocabulary(
    disposition: str, lessons_text: str, retro_text: str
) -> None:
    """A lesson drains into exactly one disposition, named the same in both files."""
    assert disposition in retro_text.lower()
    assert disposition in lessons_text.lower()


def test_lessons_inbox_has_an_append_target_section(lessons_text: str) -> None:
    """Appending is the capture path, so the section to append into must exist."""
    assert "## Open lessons" in lessons_text
