# @scry.entry
# id: code.test-gate-status-yaml~45918e40
# kind: code
# status: active
# weight: 0.85
# tags: ["scope:runtime", "runtime", "topic:pre-wake-gate", "pre-wake-gate",
#        "topic:dispatch", "dispatch", "topic:tests", "tests", "gate",
#        "status-yaml", "state-yaml", "liveness-wake", "pytest"]
# summary: >
#   Tests that the pre-wake gate's payload (build_briefing_payload in
#   agent/lib/gate.py) carries the asked track's status.yaml under the
#   key status_yaml: the first 2,000 characters of
#   agent/runtime/tracks/<track>/status.yaml, the empty string when
#   the track has no such file, and never the text of a state.yaml.
#   The payload has no key state_yaml. Over the cap, the last step of
#   the truncation loop halves the status text (the cap is lowered in
#   the test to reach it). Also: gate payload status_yaml,
#   gate read state.yaml a file no track has, state_yaml always empty,
#   last_summary last_exit updated_at given to the gate, liveness wake
#   gate context, spec.pre-wake-llm-gate FR2, architect 6ed2fea2.
# rationale: >
#   From the commit that shipped the gate (c7b600314, 2026-05-25) the
#   payload key state_yaml was read from state.yaml, a file no track
#   has, so the gate never saw the last wake's summary or when it
#   ended. These tests fail on that code.
# applies: >
#   changing build_briefing_payload, renaming a key of the gate payload,
#   changing what the gate is told about a track, debugging an empty
#   status_yaml in gate-log or in python -m agent.lib.gate --no-call
# seeded_questions:
#   - "Which file does the pre-wake gate read for a track's state?"
#   - "Why was state_yaml always empty in the gate payload?"
#   - "How long is the status.yaml text the gate is given?"
#   - "gate payload status_yaml test"
#   - "state.yaml status.yaml gate"
# @scry.entry.end
# @scry.bind impl.gate-status-yaml-tests~45918e40 spec.pre-wake-llm-gate~48e30afb#FR2
"""The pre-wake gate is given the asked track's status.yaml."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from agent.lib import gate as G

STATUS = (
    "last_exit: sleep\n"
    "last_summary: no-signal wake; inbox empty, no followups\n"
    "state: idle\n"
    "updated_at: '2026-11-28T17:54:27Z'\n"
)


@pytest.fixture()
def track_dir(tmp_path: Path) -> Path:
    d = tmp_path / "agent" / "runtime" / "tracks" / "alpha"
    (d / "inbox").mkdir(parents=True)
    (d / "followup").mkdir(parents=True)
    return d


def _payload(track_dir: Path) -> dict:
    root = track_dir.parents[3]
    return G.build_briefing_payload("alpha", "fr5", root)


# a. the track's status.yaml is in the payload
def test_status_yaml_text_is_in_the_payload(track_dir: Path) -> None:
    (track_dir / "status.yaml").write_text(STATUS)

    p = _payload(track_dir)

    assert p["status_yaml"] == STATUS


# b. no status.yaml: the empty string, no error
def test_track_without_status_yaml_gets_empty_string(track_dir: Path) -> None:
    assert not (track_dir / "status.yaml").exists()

    p = _payload(track_dir)

    assert p["status_yaml"] == ""


# c. a state.yaml is not read, and the old key is gone
def test_state_yaml_is_not_read(track_dir: Path) -> None:
    (track_dir / "status.yaml").write_text(STATUS)
    (track_dir / "state.yaml").write_text("marker: from-state-yaml\n")

    p = _payload(track_dir)

    assert p["status_yaml"] == STATUS
    assert "state_yaml" not in p
    assert "from-state-yaml" not in str(p)


def test_state_yaml_alone_gives_empty_string(track_dir: Path) -> None:
    (track_dir / "state.yaml").write_text("marker: from-state-yaml\n")

    p = _payload(track_dir)

    assert p["status_yaml"] == ""
    assert "from-state-yaml" not in str(p)


# d. a long status.yaml is cut to its first 2,000 characters
def test_long_status_yaml_is_cut_to_2000_characters(track_dir: Path) -> None:
    text = "".join(f"line_{i:04d}: x\n" for i in range(400))
    assert len(text) > 2000
    (track_dir / "status.yaml").write_text(text)

    p = _payload(track_dir)

    assert len(p["status_yaml"]) == 2000
    assert p["status_yaml"] == text[:2000]


# The last step of the truncation loop halves the status text. At the
# real cap no payload reaches it, so the cap is lowered here.
def test_over_the_cap_the_status_text_is_halved(
    track_dir: Path, monkeypatch
) -> None:
    (track_dir / "status.yaml").write_text("x" * 1500)
    full = _payload(track_dir)
    assert len(full["status_yaml"]) == 1500

    monkeypatch.setattr(G, "PROMPT_CONTEXT_CAP_CHARS", 600)
    cut = _payload(track_dir)

    assert len(cut["status_yaml"]) == 375
    assert cut["status_yaml"] == "x" * 375
    assert len(json.dumps(cut, ensure_ascii=False)) <= 600
    assert "state_yaml" not in cut
