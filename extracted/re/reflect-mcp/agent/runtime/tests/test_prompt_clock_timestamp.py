# @scry.entry
# id: code.test-prompt-clock-timestamp~32375d4e
# kind: code
# status: active
# weight: 0.8
# tags: ["scope:runtime", "runtime", "topic:prompt", "prompt",
#        "topic:tests", "tests", "topic:wake-report", "wake-report",
#        "topic:timestamp", "timestamp", "clock", "date-u",
#        "heartbeat-log", "build-system-prompt", "pytest"]
# summary: >
#   Tests that the shared wake prompt built by build_system_prompt()
#   (agent/runtime/prompt.py) tells the wake to read the clock with
#   `date -u +%Y-%m-%dT%H-%M-%SZ` at each of the three places it asks
#   for a timestamp: step 5 of "Your job" (the wake report's file
#   name), step 6 (the heartbeat log line) and the Posture bullet
#   "Filename convention for correspondence and reports". One test per
#   place, so taking the instruction out of any one place fails one
#   test. Also checks that the command's format prints the form the
#   three places ask for. Also: report name time, estimated time,
#   report named ahead of the clock, date -u instruction, wake prompt
#   timestamp test, heartbeat line timestamp.
# rationale: >
#   On 2026-12-17 architect counted 182 of 783 wake reports named with
#   a time more than two minutes after the file was written, because
#   the prompt asked for a timestamp and never said where it comes
#   from (lesson.wake-written-times-are-estimates-unless-read-from-
#   the-clock~a8363481). This test keeps the instruction at all three
#   places.
# applies: >
#   editing step 5 or step 6 of "Your job" in the wake prompt, editing
#   the Posture bullets, changing how a wake names its report,
#   removing the date command from prompt.py
# seeded_questions:
#   - "Does the wake prompt tell a wake to read the clock for a report name?"
#   - "Where is the date -u instruction in prompt.py tested?"
#   - "wake prompt clock timestamp test"
#   - "report name ahead of the clock prompt rule"
# @scry.entry.end
"""Tests that the wake prompt says a written timestamp is read from the clock.

Request 3cc894ee (architect, 2026-12-17). The prompt asks a wake for a
timestamp in three passages. Each passage, read alone, must hold the
command that reads the clock.
"""
from __future__ import annotations

import re
import time
from pathlib import Path

import pytest

import agent.runtime.prompt as prompt_mod
from agent.runtime.prompt import build_system_prompt

COMMAND = "date -u +%Y-%m-%dT%H-%M-%SZ"

STEP_5_START = "\n5. Write back: a heartbeat-shaped report at\n"
STEP_6_START = "\n6. Tick the heartbeat log:"
STEP_7_START = "\n7. **Decide when to wake again.**"
BULLET_START = "\n- **Filename convention for correspondence and reports**"


@pytest.fixture(autouse=True)
def patch_project_root(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    """Point PROJECT_ROOT at a tmp dir with the files the builder needs."""
    (tmp_path / "concept.md").write_text("concept stub\n")
    (tmp_path / "wake.md").write_text("wake stub\n")
    (tmp_path / "agent" / "design").mkdir(parents=True)
    (tmp_path / "agent" / "design" / "reflection.md").write_text(
        "reflection stub\n"
    )
    monkeypatch.setattr(prompt_mod, "PROJECT_ROOT", tmp_path)
    return tmp_path


def _one_line(text: str) -> str:
    return " ".join(text.split())


def _step_5_passage(prompt: str) -> str:
    """Step 5's first paragraph: from "5. Write back" to the blank line.

    The paragraph that names the report path. The rest of step 5 (when
    to send the originator a report) asks for no timestamp.
    """
    assert prompt.count(STEP_5_START) == 1
    start = prompt.index(STEP_5_START) + 1
    end = prompt.index("\n\n", start)
    return prompt[start:end]


def _step_6_passage(prompt: str) -> str:
    """Step 6 whole: from "6. Tick the heartbeat log" to step 7."""
    assert prompt.count(STEP_6_START) == 1
    start = prompt.index(STEP_6_START) + 1
    end = prompt.index(STEP_7_START, start)
    return prompt[start:end]


def _filename_bullet(prompt: str) -> str:
    """The Posture bullet, up to the next bullet."""
    assert prompt.count(BULLET_START) == 1
    start = prompt.index(BULLET_START) + 1
    end = prompt.index("\n- ", start)
    return prompt[start:end]


class TestEachTimestampPassageSaysReadTheClock:
    def test_step_5_report_name_reads_the_clock(self):
        passage = _step_5_passage(build_system_prompt())
        assert "{YYYY-MM-DDTHH-MM-SSZ}-wake-{slug}.md" in passage
        assert f"`{COMMAND}`" in passage
        assert "from the clock" in _one_line(passage)

    def test_step_6_heartbeat_line_reads_the_clock(self):
        passage = _step_6_passage(build_system_prompt())
        assert "{ISO_timestamp}" in passage
        assert f"`{COMMAND}`" in passage
        assert "clock" in _one_line(passage)

    def test_filename_convention_bullet_reads_the_clock(self):
        passage = _filename_bullet(build_system_prompt())
        assert "`YYYY-MM-DDTHH-MM-SSZ-<slug>.md`" in passage
        assert f"`{COMMAND}`" in passage
        assert "from the clock" in _one_line(passage)

    def test_the_three_passages_do_not_overlap(self):
        """Each place holds its own copy, so each reads alone."""
        prompt = build_system_prompt()
        passages = (
            _step_5_passage(prompt),
            _step_6_passage(prompt),
            _filename_bullet(prompt),
        )
        starts = [prompt.index(p) for p in passages]
        ends = [s + len(p) for s, p in zip(starts, passages)]
        assert starts[0] < ends[0] <= starts[1] < ends[1] <= starts[2]
        assert prompt.count(COMMAND) >= 3


class TestTheCommandPrintsTheAskedForm:
    def test_format_gives_dashes_and_a_trailing_z(self):
        """The format after `+` prints e.g. 2026-12-17T20-28-05Z."""
        fmt = COMMAND.split("+", 1)[1]
        printed = time.strftime(fmt, time.gmtime(1797539285))
        assert re.fullmatch(
            r"\d{4}-\d{2}-\d{2}T\d{2}-\d{2}-\d{2}Z", printed
        ), printed
