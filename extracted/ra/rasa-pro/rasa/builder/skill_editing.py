"""Add a skill to an agent, or replace files of one, and commit the result.

The sent files replace those of `skills/<skill_id>/` in the committed project
of the requested branch, or make up a new skill folder. The change is
validated in a copy of that commit and committed only when it is valid. A
change of `main` is committed to a new draft branch, so `main` stays
untouched. An edit that changes nothing is not committed.
"""

import asyncio
import subprocess
from typing import Dict, FrozenSet, List, Optional, Tuple, Union

from rasa.builder.agent_skills import list_agent_skills
from rasa.builder.commit_authors import StudioUser
from rasa.builder.file_edits import EditValidationError, validate_and_commit
from rasa.builder.git_service import GitService
from rasa.builder.models import (
    BehaviorFinding,
    SkillCreateRequest,
    SkillInfo,
    SkillUpdateRequest,
    SkillUpdateResponse,
)
from rasa.builder.workspace import Workspace, WorkspaceManager
from rasa.mantle.content.responses import RESPONSES_FILENAME
from rasa.shared.project_structure import MANTLE_SKILL_FILE, MANTLE_SKILLS_DIR

# A broken file made validation stop instead of reporting a finding.
VALIDATION_ABORTED_CODE = "skill.validation.aborted"

# Request field to the name of the file it replaces in the skill folder.
_SKILL_FILE_FIELDS: Dict[str, str] = {
    "skill_md": MANTLE_SKILL_FILE,
    "responses_yml": RESPONSES_FILENAME,
}


class SkillNotFoundError(Exception):
    """The branch has no skill folder with the requested id."""

    def __init__(self, skill_id: str) -> None:
        super().__init__(f"Skill '{skill_id}' not found.")
        self.skill_id = skill_id


class SkillAlreadyExistsError(Exception):
    """The branch already has a skill folder with the requested id."""

    def __init__(self, skill_id: str) -> None:
        super().__init__(f"Skill '{skill_id}' already exists.")
        self.skill_id = skill_id


class SkillValidationError(Exception):
    """The project with the edited skill files is not valid."""

    def __init__(
        self, errors: List[BehaviorFinding], warnings: List[BehaviorFinding]
    ) -> None:
        super().__init__("Skill is invalid.")
        self.errors = errors
        self.warnings = warnings


async def update_skill(
    workspace_manager: WorkspaceManager,
    workspace: Workspace,
    skill_id: str,
    update: SkillUpdateRequest,
    author: Optional[StudioUser] = None,
) -> SkillUpdateResponse:
    """Validate new text of a skill's files and commit it.

    Holds the git operation lock of `workspace` from reading HEAD to the
    commit, so no other change of the branch can slip in between.

    Args:
        workspace_manager: Owner of the agent's checkouts, to add a draft branch.
        workspace: The checkout of the branch the request names.
        skill_id: Id (folder name) of the skill to edit.
        update: The files to replace.
        author: The Studio user the commit is written as, if Studio named one.

    Returns:
        Where the edit was committed, whether anything changed, and the skill
        after it.

    Raises:
        SkillNotFoundError: If the branch has no such skill.
        SkillValidationError: If the project with the edit has errors.
    """
    git_service = workspace.git_service
    async with git_service.git_operation():
        head_sha = await git_service.get_current_commit_sha()
        if not await _skill_exists(git_service, head_sha, skill_id):
            raise SkillNotFoundError(skill_id)

        files = await _changed_files(
            git_service, head_sha, skill_file_edits(skill_id, update)
        )
        if not files:
            skill = await _reload_skill(workspace, skill_id)
            return _response(workspace, workspace, head_sha, False, skill, [])

        target, commit_sha, warnings = await _validate_and_commit(
            workspace_manager,
            workspace,
            head_sha,
            files,
            default_commit_message(skill_id, files),
            author,
        )
        skill = await _reload_skill(target, skill_id)
        return _response(workspace, target, commit_sha, True, skill, warnings)


async def create_skill(
    workspace_manager: WorkspaceManager,
    workspace: Workspace,
    new_skill: SkillCreateRequest,
    author: Optional[StudioUser] = None,
) -> SkillUpdateResponse:
    """Validate a new skill folder and commit it.

    Holds the git operation lock of `workspace` from reading HEAD to the
    commit, so no other change of the branch can slip in between.

    Args:
        workspace_manager: Owner of the agent's checkouts, to add a draft branch.
        workspace: The checkout of the branch the request names.
        new_skill: Id and files of the skill to add.
        author: The Studio user the commit is written as, if Studio named one.

    Returns:
        Where the skill was committed and the skill as listed by GET /skills.

    Raises:
        SkillAlreadyExistsError: If `skills/` of the branch has an entry with
            the id, compared case-insensitively.
        SkillValidationError: If the project with the new skill has errors.
    """
    git_service = workspace.git_service
    skill_id = new_skill.id
    async with git_service.git_operation():
        head_sha = await git_service.get_current_commit_sha()
        if skill_id.casefold() in await _skills_folder_entries(git_service, head_sha):
            raise SkillAlreadyExistsError(skill_id)

        files = skill_file_edits(skill_id, new_skill)
        target, commit_sha, warnings = await _validate_and_commit(
            workspace_manager,
            workspace,
            head_sha,
            files,
            f"Add skill {skill_id}",
            author,
        )
        skill = await _reload_skill(target, skill_id)
        return _response(workspace, target, commit_sha, True, skill, warnings)


def is_valid_skill_id(skill_id: str) -> bool:
    """Return whether `skill_id` can name a skill folder listed by GET /skills.

    The id must be one path segment that the skill catalog does not skip,
    so it cannot point outside `skills/`.
    """
    return (
        bool(skill_id)
        and skill_id not in (".", "..")
        and "/" not in skill_id
        and "\\" not in skill_id
        and not skill_id.startswith("_")
    )


def skill_file_edits(
    skill_id: str, request: Union[SkillUpdateRequest, SkillCreateRequest]
) -> Dict[str, str]:
    """Return the sent files keyed by path relative to the project folder."""
    return {
        f"{MANTLE_SKILLS_DIR}/{skill_id}/{file_name}": getattr(request, field)
        for field, file_name in _SKILL_FILE_FIELDS.items()
        if field in request.model_fields_set
    }


def default_commit_message(skill_id: str, files: Dict[str, str]) -> str:
    """Return the commit message of an edit of `files` in skill `skill_id`."""
    names = [path.rsplit("/", 1)[-1] for path in files]
    return f"Update skill {skill_id}: {', '.join(names)}"


async def _validate_and_commit(
    workspace_manager: WorkspaceManager,
    workspace: Workspace,
    head_sha: str,
    files: Dict[str, str],
    message: str,
    author: Optional[StudioUser],
) -> Tuple[Workspace, str, List[BehaviorFinding]]:
    """Validate `files` on top of `head_sha` and commit them when valid.

    Returns:
        The workspace of the branch holding the commit, the commit's SHA, and
        the validation warnings.

    Raises:
        SkillValidationError: If the project with `files` has errors.
    """
    try:
        committed = await validate_and_commit(
            workspace_manager,
            workspace,
            head_sha,
            files,
            message,
            VALIDATION_ABORTED_CODE,
            author,
        )
    except EditValidationError as exc:
        raise SkillValidationError(exc.errors, exc.warnings) from exc
    return committed.workspace, committed.commit_sha, committed.warnings


async def _skills_folder_entries(
    git_service: GitService, head_sha: str
) -> FrozenSet[str]:
    """Return the casefolded names in `skills/` of commit `head_sha`."""
    try:
        listing = await git_service.run_git_command(
            ["ls-tree", "--name-only", f"{head_sha}:{MANTLE_SKILLS_DIR}"],
            check_output=True,
            skip_error_logging=True,
        )
    except subprocess.CalledProcessError:
        return frozenset()
    return frozenset(name.casefold() for name in (listing or "").splitlines())


async def _skill_exists(git_service: GitService, head_sha: str, skill_id: str) -> bool:
    """Return whether commit `head_sha` has a folder for skill `skill_id`."""
    if not is_valid_skill_id(skill_id):
        return False
    return (
        await _object_type(git_service, f"{head_sha}:{MANTLE_SKILLS_DIR}/{skill_id}")
        == "tree"
    )


async def _object_type(git_service: GitService, object_name: str) -> Optional[str]:
    """Return the type of git object `object_name` (e.g. `<sha>:<path>`), if any."""
    try:
        return await git_service.run_git_command(
            ["cat-file", "-t", object_name],
            check_output=True,
            skip_error_logging=True,
        )
    except subprocess.CalledProcessError:
        return None


async def _changed_files(
    git_service: GitService, head_sha: str, files: Dict[str, str]
) -> Dict[str, str]:
    """Return the entries of `files` whose text differs from commit `head_sha`."""
    changed = {}
    for path, content in files.items():
        if await _object_type(git_service, f"{head_sha}:{path}") != "blob":
            changed[path] = content
            continue
        committed = await git_service.read_file_at_commit(head_sha, path)
        if committed != content.encode("utf-8"):
            changed[path] = content
    return changed


async def _reload_skill(workspace: Workspace, skill_id: str) -> SkillInfo:
    """Load skill `skill_id` from the checkout the way GET /skills lists it."""
    listing = await asyncio.to_thread(list_agent_skills, workspace.path)
    for skill in listing.skills:
        if skill.id == skill_id:
            return skill
    raise SkillNotFoundError(skill_id)


def _response(
    base: Workspace,
    target: Workspace,
    commit_sha: str,
    changed: bool,
    skill: SkillInfo,
    warnings: List[BehaviorFinding],
) -> SkillUpdateResponse:
    """Build the response of an edit of a skill on `target`."""
    return SkillUpdateResponse(
        branch=target.branch,
        base_branch=base.branch,
        commit_sha=commit_sha,
        branch_created=target is not base,
        changed=changed,
        skill=skill,
        warnings=warnings,
    )
