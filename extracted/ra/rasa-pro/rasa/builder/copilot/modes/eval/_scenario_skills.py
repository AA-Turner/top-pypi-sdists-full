"""Which skills an evaluation may write new scenarios for.

The evaluator writes scenarios for skills that have none. A skill whose
scenarios the user deleted has none either, so without this check the next
evaluation would write them again. Scenario files do not name their skill, so
the check reads the branch's git history instead: once a scenario file was
deleted, only skills that did not exist before that deletion may get new
scenarios. For the same reason, an older skill that never had scenarios looks
like one whose scenarios were deleted, so it is held back too. Writing back
what the user deleted is the worse mistake, and Copilot can still write
scenarios for that skill when asked. Checking the tree just before the
deletion, rather than when each skill was added, keeps a skill that a merge
from another branch brings in counted as new, and so is one added in the
deletion's own commit. This holds when no scenario file is left too: the
evaluation job then refuses a full run, and Copilot asks the user whether to
write new scenarios.

Built-in skills (`builtin_*`) never get new scenarios from an evaluation: they
would make every run slower and costlier and use up the scenario limit. Their
existing scenarios still run, and Copilot writes new ones when the user asks.
An agent with no scenario and only built-in skills would therefore run nothing,
so the evaluation job refuses a full run of it too.
"""

from __future__ import annotations

import asyncio
import functools
import subprocess
from pathlib import Path, PurePosixPath
from typing import Optional

import structlog

from rasa.builder.eval_scenarios import EVAL_SCENARIOS_DIR, SCENARIO_SUFFIXES
from rasa.builder.git_service import GitService
from rasa.builder.project_generator.project_generator import ProjectGenerator
from rasa.mantle import builtin_skills
from rasa.shared.project_structure import MANTLE_SKILLS_DIR

structlogger = structlog.get_logger()

# Git walks the whole history for the deletion, and a click waits on it.
_HISTORY_TIMEOUT_SECONDS = 10.0


async def skills_that_may_get_scenarios(
    project_generator: ProjectGenerator, skill_ids: list[str]
) -> set[str]:
    """Return the ids of *skill_ids* the evaluator may write new scenarios for.

    Args:
        project_generator: The checkout of the branch the evaluation runs on.
        skill_ids: The agent's skills.

    Returns:
        No built-in skill. Of the others, every one while no scenario file was
        ever deleted, or when git cannot tell, else only those that did not
        exist before the newest deletion.
    """
    existing = await _skills_at_newest_deletion_if_known(project_generator) or set()
    held_back = existing | _builtin_skill_ids()
    return {skill_id for skill_id in skill_ids if skill_id not in held_back}


async def every_scenario_was_deleted(project_generator: ProjectGenerator) -> bool:
    """Return whether no scenario is left and none may be written.

    True when a scenario file was deleted, none is left, and every skill folder
    but the built-in ones existed before the newest deletion, so a full run
    would run nothing. A folder whose skill fails to load counts too, so the
    run reports that failure instead of this refusal.
    """
    project_folder = Path(project_generator.project_folder)
    if await asyncio.to_thread(_has_scenarios, project_folder):
        return False
    existing = await _skills_at_newest_deletion_if_known(project_generator)
    if existing is None:
        return False
    skill_ids = await asyncio.to_thread(_skill_folder_ids, project_folder)
    return skill_ids - _builtin_skill_ids() <= existing


async def has_only_built_in_skills_and_no_scenarios(
    project_generator: ProjectGenerator,
) -> bool:
    """Return whether no scenario exists and every skill folder is built-in.

    A full run would then write no scenario and run nothing. An agent without
    skill folders is left alone, as before built-in skills were held back.
    """
    project_folder = Path(project_generator.project_folder)
    if await asyncio.to_thread(_has_scenarios, project_folder):
        return False
    skill_ids = await asyncio.to_thread(_skill_folder_ids, project_folder)
    return bool(skill_ids) and skill_ids <= _builtin_skill_ids()


async def _skills_at_newest_deletion_if_known(
    project_generator: ProjectGenerator,
) -> Optional[set[str]]:
    """Return `_skills_at_newest_deletion`, or None when git fails.

    A git failure or timeout only logs, as if no scenario was ever deleted,
    so it never stops an evaluation.
    """
    try:
        return await _skills_at_newest_deletion(project_generator.git_service)
    except (subprocess.SubprocessError, OSError) as exc:
        structlogger.warning("eval_job.scenario_skills_failed", error=str(exc))
        return None


@functools.cache
def _builtin_skill_ids() -> frozenset[str]:
    # Folder names, so a bundled skill that fails to parse cannot stop evaluations.
    return frozenset(
        path.name
        for path in Path(builtin_skills.__file__).parent.iterdir()
        if (path / "skill.md").is_file()
    )


def _skill_folder_ids(project_folder: Path) -> set[str]:
    # The skill catalog skips `_`-prefixed folders too.
    skills_folder = project_folder / MANTLE_SKILLS_DIR
    if not skills_folder.is_dir():
        return set()
    return {
        path.name
        for path in skills_folder.iterdir()
        if path.is_dir() and not path.name.startswith("_")
    }


def _has_scenarios(project_folder: Path) -> bool:
    scenarios_folder = project_folder / EVAL_SCENARIOS_DIR
    return any(
        path.is_file() and path.suffix in SCENARIO_SUFFIXES
        for path in scenarios_folder.rglob("*")
    )


async def _skills_at_newest_deletion(git_service: GitService) -> Optional[set[str]]:
    """Return the skill folders that existed before the newest scenario deletion.

    Returns:
        The skill ids in the tree of the first parent of the newest commit that
        deleted a scenario file, or None when no commit deleted one.
    """
    deletion = await git_service.run_git_command(
        [
            "log",
            "-1",
            # A deletion committed with a similar new file, as when scenarios
            # are merged, would otherwise count as a rename.
            "--no-renames",
            "--diff-filter=D",
            "--format=%H",
            "--",
            *(
                f":(glob){EVAL_SCENARIOS_DIR}/**/*{suffix}"
                for suffix in SCENARIO_SUFFIXES
            ),
        ],
        check_output=True,
        timeout=_HISTORY_TIMEOUT_SECONDS,
    )
    if not deletion:
        return None
    listing = await git_service.run_git_command(
        [
            "ls-tree",
            "-d",
            "-z",
            "--name-only",
            f"{deletion}^1",
            "--",
            f"{MANTLE_SKILLS_DIR}/",
        ],
        check_output=True,
        decode_errors="surrogateescape",
        timeout=_HISTORY_TIMEOUT_SECONDS,
    )
    return {PurePosixPath(path).name for path in (listing or "").split("\0") if path}
