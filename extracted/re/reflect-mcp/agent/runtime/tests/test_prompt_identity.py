# @scry.entry
# id: code.test-prompt-identity~d0f27854
# kind: code
# status: active
# weight: 0.8
# tags: ["scope:runtime", "runtime", "topic:prompt", "prompt",
#        "topic:prompt-cache", "prompt-cache", "topic:tests", "tests",
#        "topic:wake-cost", "wake-cost", "pytest"]
# summary: >
#   Tests that build_system_prompt() is the same bytes for every wake of a
#   track: two instances, two moments, with siblings starting, a routed
#   message arriving and a project-tagged message consumed in between, and
#   for every real track under agent/runtime/tracks across instances 0, 1
#   and 7. Also checks that what moved out (own inbox paths, INSTANCE
#   CONTEXT, SIBLINGS, archetype includes) is in build_wake_context() and
#   in the briefing's footer, and that a wake logs its system prompt hash.
#   Also: byte identity, stable system prompt, prompt cache hit across
#   wakes, cut 1, system_prompt_hash, build_wake_context, instance block
#   in briefing, cache write per wake.
# rationale: >
#   The prompt cache hits across wakes only while the system block is the
#   same bytes; cut 1 of the wake cost audit moved every per-wake value to
#   the briefing, and this test stops one from coming back unnoticed.
# applies: >
#   changing agent/runtime/prompt.py, adding a value to the system prompt,
#   moving text between system prompt and briefing, debugging cache misses
#   at wake start
# seeded_questions:
#   - "Is the wake system prompt identical across instances?"
#   - "Why does the first request of a wake miss the prompt cache?"
#   - "system prompt byte identity test"
#   - "where did the INSTANCE CONTEXT block go"
# @scry.entry.end

"""The wake system prompt is the same bytes for every wake of a track."""
from __future__ import annotations

import hashlib
import importlib
import json
import time
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[3]


@pytest.fixture
def load_prompt(monkeypatch):
    """Return a loader that reloads prompt.py for (root, track, instance)."""
    import agent.runtime.prompt as prompt_mod

    def _load(root: Path, track: str, instance: int):
        monkeypatch.setenv("REFLECT_PROJECT", str(root))
        monkeypatch.setenv("REFLECT_TRACK", track)
        monkeypatch.setenv("REFLECT_INSTANCE", str(instance))
        return importlib.reload(prompt_mod)

    yield _load
    monkeypatch.undo()
    importlib.reload(prompt_mod)


def _scaffold(root: Path, track: str) -> Path:
    (root / "agent" / "design").mkdir(parents=True)
    (root / "concept.md").write_text("# Concept\n")
    (root / "wake.md").write_text("# Wake\n")
    (root / "agent" / "design" / "reflection.md").write_text("# Reflection\n")
    tdir = root / "agent" / "runtime" / "tracks" / track
    tdir.mkdir(parents=True)
    (tdir / "wake.md").write_text("# Track\nCHARTER\n")
    (tdir / "config.yaml").write_text(
        "max_instances: 8\narchetype: integration-test-builder\n"
    )
    arch = root / "agent" / "projects" / "myrepo" / "agent" / "archetypes"
    arch.mkdir(parents=True)
    (arch / "integration-test-builder.md").write_text("ARCHETYPE-MARKER\n")
    return tdir


def _start_sibling(tdir: Path, n: int, subject: str) -> None:
    import os

    idir = tdir / ".instances" / str(n)
    (idir / "inbox" / ".consumed").mkdir(parents=True, exist_ok=True)
    (idir / "wake.lock").write_text(f"{os.getpid()}\n")
    (idir / "status.yaml").write_text(
        "state: running\nstarted_at: '2026-12-18T19:00:00Z'\n"
    )
    (idir / "inbox" / ".consumed" / "m.md").write_text(
        f"---\nfrom: originator\nsubject: {subject}\n---\nbody\n"
    )


def test_system_prompt_byte_identical(tmp_path, load_prompt, monkeypatch):
    """Two instances, two moments, wake state changed in between."""
    track = "demo-worker"
    tdir = _scaffold(tmp_path, track)

    first = load_prompt(tmp_path, track, 0).build_system_prompt()

    # Between the two wakes: siblings start, a message is routed to n=3,
    # a project-tagged message is consumed, and the clock moves a day.
    _start_sibling(tdir, 2, "first sibling job")
    _start_sibling(tdir, 5, "second sibling job")
    inbox3 = tdir / ".instances" / "3" / "inbox"
    inbox3.mkdir(parents=True)
    (inbox3 / "msg.md").write_text("---\nfrom: originator\n---\nwork\n")
    consumed = tdir / "inbox" / ".consumed"
    consumed.mkdir(parents=True)
    (consumed / "p.md").write_text(
        "---\nfrom: originator\nproject: myrepo\n---\nrun\n"
    )
    real_time = time.time
    monkeypatch.setattr(time, "time", lambda: real_time() + 86400)

    second = load_prompt(tmp_path, track, 3).build_system_prompt()
    assert first.encode() == second.encode()

    # What moved out of the system prompt is in the wake context.
    ctx = load_prompt(tmp_path, track, 3).build_wake_context()
    assert "INSTANCE CONTEXT: you are instance n=3" in ctx
    assert "SIBLINGS" in ctx
    assert "first sibling job" in ctx
    assert "ARCHETYPE-MARKER" in ctx
    assert ".instances/3/inbox/" in ctx
    for moved in ("INSTANCE CONTEXT", "SIBLINGS", "ARCHETYPE-MARKER",
                  ".instances/3/", "first sibling job"):
        assert moved not in second


def test_n0_wake_context_names_track_inbox(tmp_path, load_prompt):
    track = "solo"
    _scaffold(tmp_path, track)
    mod = load_prompt(tmp_path, track, 0)
    ctx = mod.build_wake_context()
    assert "`agent/runtime/tracks/solo/inbox/`" in ctx
    assert "`agent/runtime/tracks/solo/inbox/.consumed/`" in ctx
    assert mod._INBOX_PHRASE in ctx
    prompt = mod.build_system_prompt()
    assert mod._INBOX_PHRASE in prompt
    assert "agent/runtime/tracks/solo/inbox/`" not in prompt.split(
        "# Current operating context"
    )[1].split("A clean place to surface")[0]


def _real_tracks() -> list[str]:
    tracks = REPO_ROOT / "agent" / "runtime" / "tracks"
    return sorted(
        d.name for d in tracks.iterdir()
        if d.is_dir() and not d.name.startswith(".")
        and (d / "wake.md").is_file()
    )


@pytest.mark.instance
def test_every_track_prompt_identical_across_instances(load_prompt):
    """For every track in the repo, n=0, n=1 and n=7 get the same bytes."""
    tracks = _real_tracks()
    assert tracks, "no tracks found"
    differ = []
    for track in tracks:
        prompts = {
            n: load_prompt(REPO_ROOT, track, n).build_system_prompt()
            for n in (0, 1, 7)
        }
        if len({p.encode() for p in prompts.values()}) != 1:
            differ.append(track)
    assert differ == [], f"system prompt differs between instances: {differ}"


def test_briefing_footer_opens_with_wake_context(monkeypatch):
    from agent.runtime import briefing

    monkeypatch.setattr(briefing, "build_briefing_body", lambda *a, **k: "BODY")
    monkeypatch.setattr(briefing, "build_briefing_footer", lambda: "FOOTER")
    monkeypatch.setattr(briefing, "_channel_catchup_section", lambda *a, **k: "")
    monkeypatch.setattr(briefing, "_extract_subjects", lambda *a, **k: [])
    from agent.runtime import lesson_retrieval
    monkeypatch.setattr(lesson_retrieval, "retrieve", lambda *a, **k: "")
    monkeypatch.setattr(
        lesson_retrieval, "retrieve_for_messages", lambda *a, **k: ""
    )
    blocks = briefing.build_briefing_content(
        "t", 3, wake_context="\nINSTANCE CONTEXT: x\n"
    )
    assert len(blocks) == 2
    assert blocks[0]["text"] == "BODY"
    assert blocks[1]["text"].startswith("INSTANCE CONTEXT: x\n\nFOOTER")


def test_briefing_stub_keeps_wake_context(monkeypatch):
    from agent.runtime import briefing

    def boom(*a, **k):
        raise RuntimeError("x")

    monkeypatch.setattr(briefing, "build_briefing_body", boom)
    monkeypatch.setattr(briefing, "_log_health_error", lambda exc: None)
    blocks = briefing.build_briefing_content("t", 3, wake_context="CTX-MARK")
    assert "CTX-MARK" in blocks[0]["text"]


def test_wake_logs_system_prompt_hash(tmp_path, monkeypatch):
    from agent.runtime import wake

    wakes = tmp_path / "wakes"
    wdir = wakes / "demo" / "w1"
    wdir.mkdir(parents=True)
    monkeypatch.setattr(wake, "WAKES_DIR", wakes)
    wake._log_system_prompt_hash("w1", wdir, "PROMPT")
    digest = hashlib.sha256(b"PROMPT").hexdigest()
    assert (wdir / "system-prompt.sha256").read_text().strip() == digest
    line = json.loads(
        (wakes / "system-prompt-hashes.jsonl").read_text().splitlines()[-1]
    )
    assert line["system_prompt_hash"] == digest
    assert line["wake_id"] == "w1"
    assert line["chars"] == 6
