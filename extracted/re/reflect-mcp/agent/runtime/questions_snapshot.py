# @scry.entry
# id: code.questions-snapshot~e31bca90
# kind: code
# status: active
# weight: 0.7
# tags: ["scope:runtime", "runtime", "topic:question-registry",
#        "question-registry", "topic:git", "git", "topic:snapshot",
#        "snapshot", "topic:preserved-record", "preserved-record",
#        "topic:dispatch", "dispatch"]
# summary: >
#   The hourly snapshot commit of agent/questions.jsonl (question
#   registry unit B9). One round commits the log with the subject
#   "chore(questions): snapshot", only that path, only when it changed,
#   at most once an hour, without the land lock, never pushing, and
#   skipping the run when another git process holds the index lock. It
#   runs from the record commit step's hourly round, after the ledger
#   round, so it uses the dispatcher's existing clock. Each run appends
#   one line (committed, unchanged, skipped with a reason, failed) to
#   agent/runtime/state/questions-snapshot.jsonl, and reflect doctor
#   reads that log. The round's steps are shared with the ask ledger
#   snapshot (agent/runtime/snapshot_commit.py). Also: questions snapshot, questions.jsonl commit,
#   chore(questions) snapshot, B9, hourly commit of the question log,
#   index lock skip, commit --only single path, questions-snapshot.jsonl.
# rationale: >
#   The question log is a tracked file that every writer appends to, so
#   it stays dirty between commits and its history is not in git. A
#   snapshot job backs it up without making each writer commit and
#   without taking the contended land lock
#   (design.question-registry~9b310be9 section 12).
# applies: >
#   changing how agent/questions.jsonl is committed, debugging a missing
#   snapshot commit, reading questions-snapshot.jsonl, changing the
#   record commit step's hourly round
# seeded_questions:
#   - "Who commits agent/questions.jsonl?"
#   - "Why is agent/questions.jsonl dirty in the main checkout?"
#   - "questions snapshot skipped index lock"
#   - "How often is the question log committed?"
# implements:
#   - "design.question-registry~9b310be9"
# @scry.entry.end
"""Hourly snapshot commit of ``agent/questions.jsonl`` (B9).

The round's steps are agent/runtime/snapshot_commit.py.  This one
commits the one path, only when it changed.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from agent.runtime import snapshot_commit

QUESTIONS_REL = "agent/questions.jsonl"
LOG_REL = "agent/runtime/state/questions-snapshot.jsonl"
SUBJECT = "chore(questions): snapshot"


def read_log(root: Path) -> list[dict[str, Any]]:
    return snapshot_commit.read_log(root, LOG_REL)


def run_round(root: Path, *, trigger: str = "cli",
              now: float | None = None) -> dict[str, Any]:
    """Run one snapshot round in root and return its log line."""
    return snapshot_commit.run_round(
        root, log_rel=LOG_REL, subject=SUBJECT,
        prepare=lambda _root, _rec: [QUESTIONS_REL], trigger=trigger, now=now)


def describe(rec: dict[str, Any]) -> str:
    return snapshot_commit.describe(rec, "questions", "questions log")
