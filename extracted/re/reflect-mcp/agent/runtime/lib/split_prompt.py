# <!-- @scry.entry
# id: code.two-roots-wake-prompt~3c8f4284
# kind: code
# status: active
# weight: 0.75
# tags: ["topic:code-instance-split", "code-instance-split", "topic:wake-prompt", "wake-prompt"]
# summary: >
#   What a wake is told once reflect's code and records are two repos:
#   where the code is, where old paths went, sandbox worktrees, where a new
#   doc is written and the typed forms for history. Empty while they are
#   one folder and on a wheel install. Also: CS3, two roots, split prompt.
# rationale: >
#   A wake that does not know the code moved edits and searches the records
#   repo for it.
# applies: changing what a wake is told about the code repo
# seeded_questions:
#   - "What does a wake prompt say after the code split?"
#   - "two roots block in the system prompt"
# @scry.entry.end -->
"""The wake prompt's text for two roots (split design, sections 7 and 10)."""
from __future__ import annotations

from pathlib import Path

from agent.lib.doc_home import NEW_DOC_QUESTION
from agent.lib.roots import code_root

_SANDBOX_HEADING = "# Self-modification: sandbox-then-promote (max agency)\n"
_STORAGE = "agent/design/storage-policy.md"


def code_folder(instance: Path, code: Path | None = None) -> str | None:
    """How a wake names the code repo, or None when there is nothing to say:
    one folder for both, or an installed package with no repo."""
    code = (code or code_root()).resolve()
    if code == Path(instance).resolve() or not (code / ".git").exists():
        return None
    link = Path(instance) / "agent" / "projects" / "reflect"
    return "agent/projects/reflect" if link.resolve() == code else str(code)


def _block(where: str) -> str:
    return f"""
# The code and the records are two repos

Reflect's code is in `{where}/`, a git repo of its own. This folder holds
the records: tracks, state, reports, the constitution and docs about other
projects.

- An old path such as `agent/lib/x.py`, `bin/reflect-land` or
  `tests/test_x.py` is under `{where}/`.
- A doc that is not under this folder may be in the code repo: run
  `reflect docs where <path>`.
- Sandbox worktrees are worktrees of the code repo.
- Before you write a new design, spec, lesson or pattern, ask: {NEW_DOC_QUESTION}
- A doc about reflect is written in a worktree of the code repo
  (`{where}/bin/reflect-worktree add <slug>`) and landed with
  `{where}/bin/reflect-land content <slug>`: no lock, no tests.
- In a doc that lives in the code repo, name history in typed forms:
  `wake:<install id>/<wake id>`, `track:<name>`, `question:<number>`,
  `commit:<hash>` for a commit of this folder, or a scry id. A bare
  `agent/runtime/tracks/...` path reads as a broken link there.
"""


def for_two_roots(prompt: str, instance: Path, code: Path | None = None) -> str:
    """*prompt* as it is while there is one root; else with the code named."""
    where = code_folder(instance, code)
    if where is None:
        return prompt
    prompt = prompt.replace(f"`{_STORAGE}`", f"`{where}/{_STORAGE}`")
    prompt = prompt.replace(
        _SANDBOX_HEADING,
        f"{_SANDBOX_HEADING}\nRun every command of this section in the code repo: "
        f"`cd {where}` first.\n")
    return prompt + _block(where)
