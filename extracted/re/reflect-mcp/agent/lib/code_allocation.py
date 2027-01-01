# <!-- @scry.entry
# id: code.code-allocation-list~4cadaf36
# kind: code
# status: active
# weight: 0.8
# tags:
#   - "topic:code-instance-split"
#   - "code-instance-split"
#   - "topic:allocation"
#   - "allocation"
#   - "scope:substrate"
#   - "substrate"
# summary: >
#   Which tracked files the code repo gets at the code and instance
#   split: the code pathspecs of design section 3.1 and the stage-one
#   docs of the sorting rule. bin/reflect-cleanroom exports this list.
#   Also: code_files, doc_files, CODE_PATHSPECS, allocation list, what
#   goes in the code repo, CS4, CS7.
# rationale: >
#   One list in code means the rehearsal, the clean room and the cutover
#   cannot disagree about what moves.
# applies: >
#   adding a top-level folder or file the code repo needs, preparing the
#   cutover lists, a test failing in the clean room for a missing file
# seeded_questions:
#   - "Which files move to the code repo?"
#   - "code allocation pathspecs"
# @scry.entry.end -->
"""Which tracked files the code repo gets at the split.

The list is section 3.1 of design.reflect-code-instance-split~f307097c:
the code, its tests and what builds and releases it, plus the stage-one
docs picked by the sorting rule (agent/lib/doc_home.py).
``bin/reflect-cleanroom`` exports exactly this list and runs the suite
on it.
"""
from __future__ import annotations

import subprocess
from pathlib import Path

from agent.lib import doc_home

CODE_PATHSPECS = (
    "agent/__init__.py", "agent/bin", "agent/lib", "agent/cli", "agent/mcp",
    "agent/dashboard", "agent/frames/core",
    ":(glob)agent/runtime/*.py", "agent/runtime/benchmark",
    "agent/runtime/cost_aggregator", "agent/runtime/cost_estimator",
    "agent/runtime/deliverable", "agent/runtime/hooks", "agent/runtime/lib",
    "agent/runtime/scripts", "agent/runtime/tests", "agent/runtime/systemd",
    "agent/runtime/event_pusher_demo.sh", "agent/runtime/read-mirror.service",
    "agent/runtime/reflect.env.example", "agent/runtime/spend-caps.yaml",
    "agent/runtime/model-ladder.yaml", "agent/runtime/shared-acts.yaml",
    "agent/runtime/symptom-catalog.yaml",
    "agent/runtime/verifier-registry.yaml",
    "tests", "agent/tests", "conftest.py", "bin", "dashboard-ui", "docs",
    ".github", ".gitignore", "changes", "pyproject.toml", "uv.lock",
    "README.md", "LICENSE", "LICENSE-GRANT.md", "CHANGELOG.md",
)
# docs/ files that are records of this box (the wheel leaves them out).
INSTANCE_ONLY = (
    "docs/opinions/", "docs/estimates/",
    "docs/nato_implementation_decision.md",
    "docs/input-keyboard-positioning.md",
)


def _tracked(root: Path, pathspecs: tuple) -> list[str]:
    """Tracked files of *root* and new ones git does not ignore."""
    out = subprocess.run(
        ["git", "-C", str(root), "ls-files", "-z", "--cached", "--others",
         "--exclude-standard", "--", *pathspecs],
        capture_output=True, text=True, errors="replace", timeout=300,
        check=True,
    ).stdout
    return sorted({p for p in out.split("\0")
                   if p and ((root / p).is_file() or (root / p).is_symlink())})


def code_files(root: Path) -> list[str]:
    """The code, test, build and release files."""
    return [p for p in _tracked(root, CODE_PATHSPECS)
            if not p.startswith(INSTANCE_ONLY)]


def doc_files(instance: Path, code: Path | None = None) -> list[tuple[str, str]]:
    """(path on the instance, path in the code repo) of the stage-one docs."""
    sorter = doc_home.Sorter(instance, code)
    return [(v.path, v.destination) for v in sorter.moves("one")
            if v.home == "code"]
