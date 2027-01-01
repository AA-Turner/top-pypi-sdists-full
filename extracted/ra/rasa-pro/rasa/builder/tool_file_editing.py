"""Read, replace or add a file holding an agent's tool code, and commit the result.

Studio edits a tool by editing the whole file holding its code, so imports and
helpers can change with the tool. That is a file the runtime loads tools from.
A `@tool` defined in `lib/` is not loaded, so that module is not a tool file.
A saved file is validated in a copy of the
branch HEAD and committed only when it is valid. A change of `main` is
committed to a new draft branch, so `main` stays untouched. A save that
changes nothing is not committed. A save based on an older version of the file
is merged line by line with the changes made since, so it cannot undo them; it
is refused when its edits overlap with those changes.
A new tool is added as a file of its own, `tools/<tool name>.py` for a shared
tool or `skills/<skill_id>/tools/<tool name>.py` for a skill's tool.
"""

import ast
import asyncio
import re
import subprocess
from collections import Counter
from typing import FrozenSet, List, Optional

from rasa.builder.agent_skills import shared_tool_imports
from rasa.builder.commit_authors import StudioUser
from rasa.builder.file_edits import EditValidationError, validate_and_commit
from rasa.builder.git_service import GitService
from rasa.builder.models import (
    BehaviorFinding,
    ToolFileCreateRequest,
    ToolFileCreateResponse,
    ToolFileResponse,
    ToolFileUpdateRequest,
    ToolFileUpdateResponse,
    ToolInfo,
)
from rasa.builder.tool_usage import tool_infos
from rasa.builder.validation_service import inspect_tools
from rasa.builder.workspace import Workspace, WorkspaceManager
from rasa.mantle.tools.inventory import (
    SHARED_RESERVED_TOOL_PREFIX,
    ToolEntry,
    ToolInventory,
)
from rasa.mantle.tools.loader import TOOLS_DIR_NAME, TOOLS_FILE_NAME
from rasa.shared.project_structure import MANTLE_SKILL_FILE, MANTLE_SKILLS_DIR
from rasa.shared.utils.mcp.utils import MAX_TOOL_NAME_LENGTH

# The file is no valid Python, or a tool name in it is reserved or invalid.
INVALID_SOURCE_CODE = "builder.tool_edit.invalid_source"
# A tool in the file has the name of a tool in another file of its scope.
NAME_CONFLICT_CODE = "builder.tool_edit.name_conflict"
# A broken file made validation stop instead of reporting a finding.
VALIDATION_ABORTED_CODE = "builder.tool_edit.validation_aborted"
# A tool the save removed is still named in a skill's instructions.
STALE_MENTION_CODE = "builder.tool_edit.stale_mention"
# A new tool file does not define exactly one tool.
TOOL_COUNT_CODE = "builder.tool_edit.tool_count"
# The file a new tool would be added as exists already.
FILE_EXISTS_CODE = "builder.tool_edit.file_exists"
# A new tool is for a skill the runtime does not load.
UNKNOWN_SKILL_CODE = "builder.tool_edit.unknown_skill"
# A new skill tool hides a shared tool of the same name the skill imports.
SHADOWS_SHARED_TOOL_CODE = "builder.tool_edit.shadows_shared_tool"

# Name of the decorator that marks a tool, as `@tool(...)` or `@module.tool(...)`.
_TOOL_DECORATOR_NAME = "tool"

# A tool name that is also a safe, portable file name.
_NEW_TOOL_NAME_PATTERN = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
# Words for how many tools share a name, to start a sentence with.
_COUNT_WORDS = {3: "Three", 4: "Four", 5: "Five"}
# Module name of a package; the runtime skips such a file in `tools/`.
_PACKAGE_MODULE_NAME = "__init__"

# Paths of the files the runtime loads tools from.
_TOOL_FILE_PATTERN = re.compile(
    rf"{MANTLE_SKILLS_DIR}/[^/]+/{re.escape(TOOLS_FILE_NAME)}"
    rf"|(?:{MANTLE_SKILLS_DIR}/[^/]+/)?{TOOLS_DIR_NAME}/[^/]+\.py"
)


class ToolFileNotFoundError(Exception):
    """The branch has no tool code at the requested path."""

    def __init__(self, path: str) -> None:
        super().__init__(f"No tool file at '{path}'.")
        self.path = path


class StaleToolFileError(Exception):
    """The tool file changed after the save's base, and there is no base to merge.

    That is the case when the base commit is unknown or lacks the file.
    """

    reason = "stale"

    def __init__(self, path: str, head_sha: str) -> None:
        super().__init__(
            f"'{path}' changed since you opened it. Reload it and make your "
            "changes again."
        )
        self.path = path
        self.head_sha = head_sha


class ConflictingToolFileError(StaleToolFileError):
    """The save's edits overlap with a change made to the file since its base."""

    reason = "conflict"

    def __init__(self, path: str, head_sha: str) -> None:
        super().__init__(path, head_sha)
        self.args = (
            f"'{path}' changed since you opened it, and your edits overlap with "
            "that change. Reload it and make your changes again.",
        )


class ToolFileValidationError(Exception):
    """The saved tool file, or the project with it, is not valid.

    When the save was merged with changes made since its base, the findings are
    about the merged text, which the user has not seen; `head_sha` is then the
    branch HEAD holding those changes.
    """

    def __init__(
        self,
        errors: List[BehaviorFinding],
        warnings: List[BehaviorFinding],
        head_sha: Optional[str] = None,
    ) -> None:
        super().__init__(
            "Tool file is invalid."
            if head_sha is None
            else "Tool file is invalid after merging your edits with changes made "
            "since you opened it. Reload it to see those changes."
        )
        self.errors = errors
        self.warnings = warnings
        self.head_sha = head_sha

    @property
    def merged(self) -> bool:
        """Return whether the findings are about a merged text."""
        return self.head_sha is not None


async def read_tool_file(workspace: Workspace, path: str) -> ToolFileResponse:
    """Return a file holding tool code at the branch HEAD with its tools.

    Args:
        workspace: The checkout of the branch the request names.
        path: The file, relative to the project folder.

    Returns:
        The file's text, the HEAD it was read at, the tools a change of it
        affects, and its load error if it is a tool file that fails to import.

    Raises:
        ToolFileNotFoundError: If `path` is no tool file and holds no tool code.
    """
    git_service = workspace.git_service
    async with git_service.git_operation():
        head_sha = await git_service.get_current_commit_sha()
        inventory = await asyncio.to_thread(inspect_tools, workspace.path)
        _require_tool_file(inventory, path)
        content = await _committed_text(git_service, head_sha, path)
        tools = await _tools_in(workspace, inventory, path)
    return ToolFileResponse(
        path=path,
        content=content,
        commit_sha=head_sha,
        tools=tools,
        error=next(
            (error.message for error in inventory.errors if error.path == path), None
        ),
    )


async def save_tool_file(
    workspace_manager: WorkspaceManager,
    workspace: Workspace,
    update: ToolFileUpdateRequest,
    author: Optional[StudioUser] = None,
) -> ToolFileUpdateResponse:
    """Replace a file holding tool code, validate the project and commit it.

    Holds the git operation lock of `workspace` from reading HEAD to the
    commit, so no other change of the branch can slip in between.

    Args:
        workspace_manager: Owner of the agent's checkouts, to add a draft branch.
        workspace: The checkout of the branch the request names.
        update: The file, its new text, and the commit the text is based on.
            If the file changed after that commit, the new text is merged
            with those changes, and the merged text is validated and saved.
        author: The Studio user the commit is written as, if Studio named one.

    Returns:
        Where the file was committed, whether anything changed, whether the
        text was merged (and then the saved text), and the tools the file
        affects after the save.

    Raises:
        ToolFileNotFoundError: If `path` is no tool file and holds no tool code.
        StaleToolFileError: If the file changed after `base_commit_sha`, and
            that commit is unknown or lacks the file.
        ConflictingToolFileError: If the file changed after `base_commit_sha`
            on the lines the save edits, or next to them.
        ToolFileValidationError: If the file defines a tool name twice, a tool
            name is taken, reserved or too long, or the project with the file
            has errors.
    """
    git_service = workspace.git_service
    path = update.path
    async with git_service.git_operation():
        head_sha = await git_service.get_current_commit_sha()
        inventory = await asyncio.to_thread(inspect_tools, workspace.path)
        _require_tool_file(inventory, path)
        committed = await _committed_text(git_service, head_sha, path)

        content = update.content
        merged = False
        if (
            content != committed
            and update.base_commit_sha is not None
            and await _changed_since(
                git_service, update.base_commit_sha, head_sha, path
            )
        ):
            content = await _merge(
                git_service, update.base_commit_sha, head_sha, path, content, committed
            )
            merged = True

        if content == committed:
            return _response(
                workspace,
                workspace,
                head_sha,
                False,
                await _tools_in(workspace, inventory, path),
                [],
                committed if merged else None,
            )

        merged_head_sha = head_sha if merged else None
        refusals = _duplicate_refusals(_tool_name_list(content), path)
        if _is_tool_file(path):
            refusals += _name_refusals(_tool_names(content), path, inventory)
        if refusals:
            raise ToolFileValidationError(refusals, [], merged_head_sha)

        try:
            committed_edit = await validate_and_commit(
                workspace_manager,
                workspace,
                head_sha,
                {path: content},
                f"Update tool file {path}",
                VALIDATION_ABORTED_CODE,
                author,
            )
        except EditValidationError as exc:
            raise ToolFileValidationError(
                exc.errors, exc.warnings, merged_head_sha
            ) from exc

        target_inventory = await asyncio.to_thread(
            inspect_tools, committed_edit.workspace.path
        )
        mentions = await _stale_mentions(
            git_service, head_sha, _removed_tools(inventory, target_inventory, path)
        )
        return _response(
            workspace,
            committed_edit.workspace,
            committed_edit.commit_sha,
            True,
            await _tools_in(committed_edit.workspace, target_inventory, path),
            committed_edit.warnings + mentions,
            content if merged else None,
        )


async def create_tool_file(
    workspace_manager: WorkspaceManager,
    workspace: Workspace,
    request: ToolFileCreateRequest,
    author: Optional[StudioUser] = None,
) -> ToolFileCreateResponse:
    """Add a tool file named after its one tool, validate and commit it.

    The file is added as `tools/<tool name>.py`, or with `skill_id` as
    `skills/<skill_id>/tools/<tool name>.py`. Holds the git operation lock of
    `workspace` from reading HEAD to the commit, as `save_tool_file` does.

    Args:
        workspace_manager: Owner of the agent's checkouts, to add a draft branch.
        workspace: The checkout of the branch the request names.
        request: The text of the new file, the skill it is for, if any, and
            the commit it is based on.
        author: The Studio user the commit is written as, if Studio named one.

    Returns:
        Where the file was committed, its path, and the tools it defines. A
        skill tool that hides a shared tool the skill imports gets a
        `SHADOWS_SHARED_TOOL_CODE` warning.

    Raises:
        StaleToolFileError: If the file's path changed after `base_commit_sha`.
        ToolFileValidationError: If the text does not define exactly one tool,
            its name is reserved, taken, too long or no valid file name, the skill is
            not loaded, the file exists, or the project with the file has
            errors.
    """
    name = _new_tool_name(request.content)
    skill_id = request.skill_id
    folder = (
        TOOLS_DIR_NAME
        if skill_id is None
        else f"{MANTLE_SKILLS_DIR}/{skill_id}/{TOOLS_DIR_NAME}"
    )
    path = f"{folder}/{name}.py"
    git_service = workspace.git_service
    async with git_service.git_operation():
        head_sha = await git_service.get_current_commit_sha()
        if skill_id is not None:
            await _require_skill(git_service, head_sha, skill_id)
        await _refuse_existing_tool_file(git_service, head_sha, folder, name)
        if request.base_commit_sha is not None and await _changed_since(
            git_service, request.base_commit_sha, head_sha, path
        ):
            raise StaleToolFileError(path, head_sha)

        inventory = await asyncio.to_thread(inspect_tools, workspace.path)
        refusals = _name_refusals(frozenset([name]), path, inventory)
        if refusals:
            raise ToolFileValidationError(refusals, [])

        try:
            committed_edit = await validate_and_commit(
                workspace_manager,
                workspace,
                head_sha,
                {path: request.content},
                f"Add tool file {path}",
                VALIDATION_ABORTED_CODE,
                author,
            )
        except EditValidationError as exc:
            raise ToolFileValidationError(exc.errors, exc.warnings) from exc

        target_inventory = await asyncio.to_thread(
            inspect_tools, committed_edit.workspace.path
        )
        shadowing = (
            []
            if skill_id is None
            else await _shadowing_warnings(workspace, inventory, skill_id, name)
        )
        saved = _response(
            workspace,
            committed_edit.workspace,
            committed_edit.commit_sha,
            True,
            await _tools_in(committed_edit.workspace, target_inventory, path),
            committed_edit.warnings + shadowing,
        )
    return ToolFileCreateResponse(**saved.model_dump(), path=path)


def skill_id_of(path: str) -> Optional[str]:
    """Return the skill owning tool file `path`, or `None` for a shared one."""
    parts = path.split("/")
    if len(parts) >= 3 and parts[0] == MANTLE_SKILLS_DIR:
        return parts[1]
    return None


def _is_tool_file(path: str) -> bool:
    """Return whether the runtime loads `path` as a tool file.

    Tool files are `skills/<id>/tools.py`, `skills/<id>/tools/*.py` and
    `tools/*.py`. Other files, such as modules in `lib/`, only hold code that
    tool files import.
    """
    return _TOOL_FILE_PATTERN.fullmatch(path) is not None


def _require_tool_file(inventory: ToolInventory, path: str) -> None:
    """Refuse a path that is no tool file and holds no tool code.

    A tool file the runtime loads is accepted even when it registers no tool,
    so a skill's `tools.py` holding only helpers can still get a tool added.

    Raises:
        ToolFileNotFoundError: If the runtime loads no tool file at `path`, and
            no tool has its code in it.
    """
    listed = set(inventory.files) | {
        tool.defined_in for tool in inventory.tools if tool.defined_in is not None
    }
    if path not in listed:
        raise ToolFileNotFoundError(path)


async def _committed_text(git_service: GitService, head_sha: str, path: str) -> str:
    """Return the text of `path` in commit `head_sha`.

    Raises:
        ToolFileNotFoundError: If the commit has no such file, e.g. it is not
            committed yet.
    """
    try:
        content = await git_service.read_file_at_commit(head_sha, path)
    except subprocess.CalledProcessError as exc:
        raise ToolFileNotFoundError(path) from exc
    return content.decode("utf-8")


async def _changed_since(
    git_service: GitService, base_sha: str, head_sha: str, path: str
) -> bool:
    """Return whether `path` differs between two commits.

    An unknown `base_sha` counts as a change, since nothing shows the file is
    the same.
    """
    try:
        await git_service.run_git_command(
            ["diff", "--quiet", base_sha, head_sha, "--", path],
            skip_error_logging=True,
        )
    except subprocess.CalledProcessError:
        return True
    return False


async def _merge(
    git_service: GitService,
    base_sha: str,
    head_sha: str,
    path: str,
    content: str,
    committed: str,
) -> str:
    """Merge the save's text with the changes made to `path` since `base_sha`.

    Args:
        git_service: Git of the checkout the save is for.
        base_sha: Commit the save's text is based on.
        head_sha: Branch HEAD, for the errors.
        path: The file.
        content: The save's text.
        committed: The file's text at `head_sha`.

    Returns:
        The file's text with both the save's edits and the changes since
        `base_sha`.

    Raises:
        StaleToolFileError: If `base_sha` is unknown or lacks the file.
        ConflictingToolFileError: If the save's edits overlap with the changes.
    """
    try:
        base = await git_service.read_file_at_commit(base_sha, path)
    except subprocess.CalledProcessError as exc:
        raise StaleToolFileError(path, head_sha) from exc
    merged = await git_service.merge_texts(base.decode("utf-8"), content, committed)
    if merged is None:
        raise ConflictingToolFileError(path, head_sha)
    return merged


def _tool_names(content: str) -> FrozenSet[str]:
    """Return the names of the top-level `@tool` functions in `content`."""
    return frozenset(_tool_name_list(content))


def _tool_name_list(content: str) -> List[str]:
    """Return the name of each top-level `@tool` function in `content`, in order.

    A name is listed once per function, so a name defined twice is listed
    twice. The text is parsed, not imported. Text that does not parse has no
    names here; validation reports why it does not import.
    """
    try:
        module = ast.parse(content)
    except (SyntaxError, ValueError):
        return []
    return [
        node.name
        for node in module.body
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
        and any(_decorator_name(d) == _TOOL_DECORATOR_NAME for d in node.decorator_list)
    ]


def _duplicate_refusals(names: List[str], location: str) -> List[BehaviorFinding]:
    """Return an error for each tool name `names` holds more than once.

    Python keeps only the last function of a name, so the earlier tools of
    that name would be dropped silently.

    Args:
        names: Tool names of one file, as `_tool_name_list` returns them.
        location: The file, as the message names it.
    """
    return [
        _error(NAME_CONFLICT_CODE, _duplicate_message(name, count, location))
        for name, count in sorted(Counter(names).items())
        if count > 1
    ]


def _duplicate_message(name: str, count: int, location: str) -> str:
    """Return the message for `count` tools in `location` all named `name`."""
    if count == 2:
        return f"Two tools in {location} are named '{name}'. Rename one of them."
    word = _COUNT_WORDS.get(count, str(count))
    return (
        f"{word} tools in {location} are named '{name}'. Rename all but one of " "them."
    )


def _new_tool_name(content: str) -> str:
    """Return the name of the one tool new file text `content` defines.

    The name becomes the file name, so it must be a portable one.

    Raises:
        ToolFileValidationError: If the text does not parse, defines no tool
            or several, defines one tool name twice, or the tool's name cannot
            name a tool file.
    """
    try:
        ast.parse(content)
    except (SyntaxError, ValueError) as exc:
        line = getattr(exc, "lineno", None)
        where = f" (line {line})" if line else ""
        raise ToolFileValidationError(
            [
                _error(
                    INVALID_SOURCE_CODE, f"The file is not valid Python{where}: {exc}"
                )
            ],
            [],
        ) from exc
    duplicates = _duplicate_refusals(_tool_name_list(content), "the new tool file")
    if duplicates:
        raise ToolFileValidationError(duplicates, [])
    names = sorted(_tool_names(content))
    if len(names) != 1:
        found = f"{len(names)}: {', '.join(names)}" if names else "none"
        raise ToolFileValidationError(
            [
                _error(
                    TOOL_COUNT_CODE,
                    "A new tool file must define exactly one @tool function; it "
                    f"defines {found}.",
                )
            ],
            [],
        )
    name = names[0]
    if name == _PACKAGE_MODULE_NAME or not _NEW_TOOL_NAME_PATTERN.fullmatch(name):
        raise ToolFileValidationError(
            [
                _error(
                    INVALID_SOURCE_CODE,
                    f"'{name}' cannot name a tool file. Use only English letters, "
                    "digits and underscores, and another name than "
                    f"'{_PACKAGE_MODULE_NAME}'.",
                )
            ],
            [],
        )
    return name


async def _require_skill(git_service: GitService, head_sha: str, skill_id: str) -> None:
    """Refuse a skill id that names no skill the runtime loads in `head_sha`.

    A skill is a folder `skills/<skill_id>/` with a `skill.md`, whose name does
    not start with `_`. A tool file in any other folder would never load.

    Raises:
        ToolFileValidationError: If `skill_id` names no such skill.
    """
    is_folder_name = (
        "/" not in skill_id and "\\" not in skill_id and skill_id not in {".", ".."}
    )
    if (
        is_folder_name
        and skill_id in await _skill_ids(git_service, head_sha)
        and MANTLE_SKILL_FILE
        in await _tree_entries(
            git_service, head_sha, f"{MANTLE_SKILLS_DIR}/{skill_id}", []
        )
    ):
        return
    raise ToolFileValidationError(
        [
            _error(
                UNKNOWN_SKILL_CODE,
                f"There is no skill '{skill_id}' to add the tool to. A skill is "
                f"a folder {MANTLE_SKILLS_DIR}/<id>/ with a {MANTLE_SKILL_FILE}, "
                "and its name does not start with '_'.",
            )
        ],
        [],
    )


async def _refuse_existing_tool_file(
    git_service: GitService, head_sha: str, folder: str, name: str
) -> None:
    """Refuse a new tool whose file `folder/<name>.py` exists in `head_sha`.

    Names are compared ignoring case, since on a case-insensitive file system
    `tools/Foo.py` and `tools/foo.py` are one file.

    Raises:
        ToolFileValidationError: If such a file exists.
    """
    file_name = f"{name}.py".casefold()
    for entry in await _tree_entries(git_service, head_sha, folder, []):
        if entry.casefold() == file_name:
            raise ToolFileValidationError(
                [
                    _error(
                        FILE_EXISTS_CODE,
                        f"A tool file {folder}/{entry} already exists. Rename the "
                        f"function '{name}'.",
                    )
                ],
                [],
            )


async def _shadowing_warnings(
    workspace: Workspace, inventory: ToolInventory, skill_id: str, name: str
) -> List[BehaviorFinding]:
    """Warn when new skill tool `name` hides a shared tool the skill imports.

    A skill's own tool wins over a shared tool of the same name, so the skill
    no longer calls the shared one. Without the import, the shared tool was
    not available to the skill, and nothing changes for it.
    """
    shared = next(
        (tool for tool in inventory.tools if tool.name == name and not tool.skill_id),
        None,
    )
    if shared is None:
        return []
    imports = await asyncio.to_thread(shared_tool_imports, workspace.path)
    if name not in imports.get(skill_id, frozenset()):
        return []
    return [
        BehaviorFinding(
            code=SHADOWS_SHARED_TOOL_CODE,
            message=(
                f"Tool '{name}' of skill '{skill_id}' hides the shared tool "
                f"'{name}' from {shared.path}, which the skill imports. The skill "
                "now calls its own tool."
            ),
            severity="warning",
        )
    ]


def _decorator_name(decorator: ast.expr) -> str:
    """Return the name a decorator calls, e.g. `tool` for `@x.tool(...)`."""
    target = decorator.func if isinstance(decorator, ast.Call) else decorator
    if isinstance(target, ast.Name):
        return target.id
    if isinstance(target, ast.Attribute):
        return target.attr
    return ""


def _name_refusals(
    names: FrozenSet[str], path: str, inventory: ToolInventory
) -> List[BehaviorFinding]:
    """Return an error for each tool name that is too long, reserved or taken.

    LLM providers refuse a tool name longer than `MAX_TOOL_NAME_LENGTH`. A
    tool's scope is its skill, or the shared `tools/` folder. Two tools of
    one scope with the same name shadow each other at runtime.
    """
    skill_id = skill_id_of(path)
    refusals = []
    for name in sorted(names):
        if len(name) > MAX_TOOL_NAME_LENGTH:
            refusals.append(
                _error(
                    INVALID_SOURCE_CODE,
                    f"Tool '{name}' has {len(name)} characters; LLM providers "
                    f"accept at most {MAX_TOOL_NAME_LENGTH}. Choose a shorter name.",
                )
            )
        if skill_id is None and name.startswith(SHARED_RESERVED_TOOL_PREFIX):
            refusals.append(
                _error(
                    INVALID_SOURCE_CODE,
                    f"Shared tool '{name}' cannot start with "
                    f"'{SHARED_RESERVED_TOOL_PREFIX}'; that prefix is reserved for "
                    "skill memory setters. Choose another name.",
                )
            )
        clash = next(
            (
                tool
                for tool in inventory.tools
                if tool.name == name and tool.skill_id == skill_id and tool.path != path
            ),
            None,
        )
        if clash is not None:
            refusals.append(
                _error(
                    NAME_CONFLICT_CODE,
                    f"Tool '{name}' in {path} has the same name as a tool in "
                    f"{clash.path}. Choose another name.",
                )
            )
    return refusals


def _error(code: str, message: str) -> BehaviorFinding:
    return BehaviorFinding(code=code, message=message, severity="error")


def _removed_tools(
    before: ToolInventory, after: ToolInventory, path: str
) -> List[ToolEntry]:
    """Return the tools of `path` in `before` that `after` no longer lists.

    A tool of `path` is registered from it or has its code in it. Since only
    `path` changed, each such tool missing afterwards was removed by the save.
    """
    remaining = {(tool.name, tool.path) for tool in after.tools}
    return [
        tool
        for tool in before.tools
        if _affected_by(tool, path) and (tool.name, tool.path) not in remaining
    ]


async def _stale_mentions(
    git_service: GitService, head_sha: str, removed: List[ToolEntry]
) -> List[BehaviorFinding]:
    """Warn about each skill whose `skill.md` still names a removed tool.

    Validation refuses a removal that leaves a tool reference unresolved, but
    a name written in plain instruction text is no reference, so it goes stale
    silently. Only the owning skill can use a skill's tools; any skill can use
    shared ones.
    """
    mentions: List[BehaviorFinding] = []
    all_skill_ids: Optional[List[str]] = None
    for tool in removed:
        if tool.skill_id is not None:
            skill_ids = [tool.skill_id]
        else:
            if all_skill_ids is None:
                all_skill_ids = await _skill_ids(git_service, head_sha)
            skill_ids = all_skill_ids
        for skill_id in skill_ids:
            mention = await _mention(git_service, head_sha, skill_id, tool.name)
            if mention is not None:
                mentions.append(mention)
    return mentions


async def _mention(
    git_service: GitService, head_sha: str, skill_id: str, name: str
) -> Optional[BehaviorFinding]:
    """Return a warning if skill `skill_id` names tool `name` in its `skill.md`."""
    skill_md = f"{MANTLE_SKILLS_DIR}/{skill_id}/{MANTLE_SKILL_FILE}"
    try:
        content = await git_service.read_file_at_commit(head_sha, skill_md)
    except subprocess.CalledProcessError:
        return None
    text = content.decode("utf-8", errors="replace")
    if not re.search(rf"(?<!\w){re.escape(name)}(?!\w)", text):
        return None
    return BehaviorFinding(
        code=STALE_MENTION_CODE,
        message=(
            f"Skill '{skill_id}' still mentions '{name}' in {skill_md}, but the "
            "tool no longer exists. Update the skill's instructions."
        ),
        severity="warning",
    )


async def _skill_ids(git_service: GitService, head_sha: str) -> List[str]:
    """Return the skill folders of commit `head_sha` that the runtime loads."""
    folders = await _tree_entries(git_service, head_sha, MANTLE_SKILLS_DIR, ["-d"])
    return [name for name in folders if not name.startswith("_")]


async def _tree_entries(
    git_service: GitService, head_sha: str, folder: str, options: List[str]
) -> List[str]:
    """Return the names in `folder` of commit `head_sha`, or none if it is absent.

    `options` are extra `git ls-tree` options, e.g. `-d` for folders only.
    """
    try:
        listing = await git_service.run_git_command(
            ["ls-tree", *options, "--name-only", f"{head_sha}:{folder}"],
            check_output=True,
            skip_error_logging=True,
        )
    except subprocess.CalledProcessError:
        return []
    return (listing or "").splitlines()


def _affected_by(tool: ToolEntry, path: str) -> bool:
    """Return whether a change of file `path` changes `tool`."""
    return tool.path == path or tool.defined_in == path


async def _tools_in(
    workspace: Workspace, inventory: ToolInventory, path: str
) -> List[ToolInfo]:
    """Return the tools a change of file `path` affects, as GET /tools does.

    `inventory` is the inventory of the checkout of `workspace`.
    """
    affected = [tool for tool in inventory.tools if _affected_by(tool, path)]
    return await asyncio.to_thread(tool_infos, workspace.path, inventory, affected)


def _response(
    base: Workspace,
    target: Workspace,
    commit_sha: str,
    changed: bool,
    tools: List[ToolInfo],
    warnings: List[BehaviorFinding],
    merged_content: Optional[str] = None,
) -> ToolFileUpdateResponse:
    """Build the response of a save of a tool file on `target`.

    `merged_content` is the file's text at `commit_sha` when the save was
    merged with changes made since its base, and `None` otherwise.
    """
    return ToolFileUpdateResponse(
        branch=target.branch,
        base_branch=base.branch,
        commit_sha=commit_sha,
        branch_created=target is not base,
        changed=changed,
        merged=merged_content is not None,
        content=merged_content,
        tools=tools,
        warnings=warnings,
    )
