"""Rasa project-aware file operations with path-safety checks.

These are the implementations behind the copilot's project file tools: they
take an explicit ``project_folder`` and are independent of any agent runtime,
so they can be registered on an agent or called directly from tests.

They are deliberately not exposed through the local MCP server — external IDEs
(Cursor and the like) bring their own file operations — so the copilot
registers them natively instead.
"""

import os
import shutil
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import structlog

from rasa.builder.agent_id import agent_id_of_file, keep_agent_id, read_agent_id
from rasa.builder.copilot.mcp_server.models import (
    DeleteFilesResponse,
    FileContentResponse,
    FileListResponse,
    FileUpdateFailure,
    ReadFilesResponse,
    UpdateFilesResponse,
    WriteFileResponse,
)
from rasa.builder.project_generator import (
    bot_file_paths,
    get_bot_files,
    is_restricted_path,
    path_relative_to_project,
    unsafe_write_to_bot_files,
)
from rasa.builder.secret_scan import SecretFinding, scan_file
from rasa.shared.project_structure import MANTLE_AGENT_FILE
from rasa.utils.io import InvalidPathException

structlogger = structlog.get_logger()


def _organize_files_by_directory(
    file_paths: List[str],
) -> Tuple[Dict[str, List[str]], List[str]]:
    file_tree: Dict[str, List[str]] = {}
    root_files: List[str] = []

    for file_path in sorted(file_paths):
        if "/" in file_path:
            parts = file_path.split("/")
            directory = parts[0]
            filename = "/".join(parts[1:])

            if directory not in file_tree:
                file_tree[directory] = []
            file_tree[directory].append(filename)
        else:
            root_files.append(file_path)

    return file_tree, root_files


def _tree_prefix(is_last_dir: bool, is_last_file: bool) -> str:
    if is_last_dir:
        return "    └──" if is_last_file else "    ├──"
    return "│   └──" if is_last_file else "│   ├──"


def _build_file_tree_view(
    file_tree: Dict[str, List[str]], root_files: List[str]
) -> str:
    tree_lines = []
    tree_lines.append("Project Structure:")
    tree_lines.append(".")

    for f in root_files:
        tree_lines.append(f"├── {f}")

    dirs = sorted(file_tree.keys())
    for i, directory in enumerate(dirs):
        is_last_dir = i == len(dirs) - 1
        prefix = "└──" if is_last_dir else "├──"
        tree_lines.append(f"{prefix} {directory}/")

        files_in_dir = sorted(file_tree[directory])
        for j, f in enumerate(files_in_dir):
            is_last_file = j == len(files_in_dir) - 1
            file_prefix = _tree_prefix(is_last_dir, is_last_file)
            tree_lines.append(f"{file_prefix} {f}")

    return "\n".join(tree_lines)


async def list_files(project_folder: str) -> FileListResponse:
    """List all bot project files with directory structure.

    Args:
        project_folder: Path to the project folder

    Returns:
        FileListResponse containing files organized by directory with a tree structure.
    """
    try:
        project_path = Path(project_folder)

        # Collect all allowed files
        all_files = list(bot_file_paths(project_path))
        all_file_paths = [
            str(file_path.relative_to(project_path)) for file_path in all_files
        ]

        file_tree, root_files = _organize_files_by_directory(all_file_paths)
        tree_view = _build_file_tree_view(file_tree, root_files)

        return FileListResponse(
            success=True,
            tree=tree_view,
            files=sorted(all_file_paths),
            count=len(all_file_paths),
            directories=list(file_tree.keys()),
        )

    except Exception as e:
        structlogger.error(
            "copilot.file_operations.list_files.error",
            event_info="Failed to list files",
            error=str(e),
        )
        return FileListResponse(
            success=False,
            files=[],
            count=0,
            directories=[],
            error=f"Failed to list files: {e!s}",
        )


async def read_assistant_files(
    project_folder: str,
    exclude_docs: bool = True,
    allowed_extensions: Optional[str] = None,
) -> ReadFilesResponse:
    """Read all bot project files.

    Args:
        project_folder: Path to the project folder
        exclude_docs: Whether to exclude the docs directory (default: True)
        allowed_extensions: Comma-separated list of file extensions to include
                          (e.g., "yaml,yml,py"). If not provided, includes all files.

    Returns:
        ReadFilesResponse containing a mapping of file paths to their contents.
    """
    try:
        project_path = Path(project_folder)

        # Parse allowed extensions if provided
        extensions = None
        if allowed_extensions:
            extensions = [ext.strip().lower() for ext in allowed_extensions.split(",")]

        bot_files: Dict[str, Optional[str]] = get_bot_files(
            project_path, extensions, exclude_docs
        )

        return ReadFilesResponse(files=bot_files, count=len(bot_files))

    except Exception as e:
        structlogger.error(
            "copilot.file_operations.read_assistant_files.error",
            event_info="Failed to read bot files",
            error=str(e),
        )
        return ReadFilesResponse(
            files={},
            count=0,
            error=f"Failed to read bot files: {e!s}",
        )


async def get_file_content(project_folder: str, file_path: str) -> FileContentResponse:
    """Get the content of a specific bot project file.

    Args:
        project_folder: Path to the project folder
        file_path: Relative path to the file within the project

    Returns:
        FileContentResponse containing the file content and metadata.

    Raises:
        InvalidPathException: If file path is invalid or access is denied
    """
    try:
        project_path = Path(project_folder)
        full_path = project_path / file_path

        # Security check
        if is_restricted_path(project_path, full_path):
            raise InvalidPathException(
                f"Access denied to '{file_path}'. Cannot access hidden files, "
                "__pycache__, or files outside the project directory."
            )

        if not full_path.exists():
            return FileContentResponse(
                file_path=file_path,
                content=None,
                exists=False,
                error=f"File not found: {file_path}",
            )

        content = full_path.read_text(encoding="utf-8")
        return FileContentResponse(
            file_path=file_path,
            content=content,
            exists=True,
        )

    except Exception as e:
        structlogger.error(
            "copilot.file_operations.get_file_content.error",
            event_info="Failed to get file content",
            file_path=file_path,
            error=str(e),
        )
        return FileContentResponse(
            file_path=file_path,
            content=None,
            exists=False,
            error=f"Failed to get file content: {e!s}",
        )


async def write_file(
    project_folder: str, file_path: str, content: str
) -> WriteFileResponse:
    """Write content to a bot project file.

    This will create or overwrite the file at the specified path.

    Args:
        project_folder: Path to the project folder
        file_path: Relative path to the file within the project (e.g., "domain.yml")
        content: The content to write to the file

    Returns:
        WriteFileResponse indicating success or failure. Content that holds a
        secret is not written; the message says where the secret is and how
        to refer to it instead. Neither is content that changes `agent.id`.

    """
    try:
        findings = scan_file(file_path, content)
        if findings:
            return _secret_refused_response(file_path, findings)
        project_path = Path(project_folder)
        kept = _with_agent_id_kept(project_path, file_path, content)
        if kept is None:
            return _agent_id_refused_response(project_path, file_path)
        unsafe_write_to_bot_files(
            project_path, {file_path: kept}, fail_on_restricted_path=True
        )
        return WriteFileResponse(
            success=True,
            file_path=file_path,
            message=f"Successfully wrote {len(kept)} characters to {file_path}",
        )

    except Exception as e:
        structlogger.error(
            "copilot.file_operations.write_file.error",
            event_info="Failed to write file",
            file_path=file_path,
            error=str(e),
        )
        return WriteFileResponse(
            success=False,
            file_path=file_path,
            message=f"Failed to write file: {e!s}",
        )


def _with_agent_id_kept(
    project_path: Path, file_path: str, content: str
) -> Optional[str]:
    """Return `content` of `file_path`, or `None` if it changes `agent.id`.

    The Copilot may edit the rest of `agent.yml`, but not the id that Studio
    routes the agent's events by. An edit that only changes the id's quoting
    gets the previous quoting back, since quoting decides whether Rasa expands
    `${VAR}` in it.
    """
    agent_file = path_relative_to_project(project_path, MANTLE_AGENT_FILE)
    if path_relative_to_project(project_path, file_path) != agent_file:
        return content
    previous_id = agent_id_of_file(agent_file)
    kept = keep_agent_id(previous_id, content)
    if kept != content and read_agent_id(content) != previous_id:
        return None
    return kept


def _agent_id_refused_response(project_path: Path, file_path: str) -> WriteFileResponse:
    agent_file = path_relative_to_project(project_path, MANTLE_AGENT_FILE)
    structlogger.info(
        "copilot.file_operations.write_file.agent_id_refused", file_path=file_path
    )
    return WriteFileResponse(
        success=False,
        file_path=file_path,
        message=f"Not written, because the edit changes or removes agent.id. "
        f"It must stay '{agent_id_of_file(agent_file)}': Studio sets it to the "
        "project name and uses it to show the agent's conversations. Make the "
        "edit again without touching agent.id, and tell the user the id cannot "
        "be changed.",
    )


def _secret_refused_response(
    file_path: str, findings: List[SecretFinding]
) -> WriteFileResponse:
    structlogger.info(
        "copilot.file_operations.write_file.secret_refused",
        file_path=file_path,
        finding_count=len(findings),
    )
    reasons = " ".join(finding.message() for finding in findings)
    return WriteFileResponse(
        success=False,
        file_path=file_path,
        message=f"Not written, because a secret must never be stored in a "
        f"file. {reasons}",
    )


async def update_files(
    project_folder: str, files: Dict[str, str]
) -> UpdateFilesResponse:
    """Update multiple bot project files at once.

    This is useful for making coordinated changes across multiple files.

    Args:
        project_folder: Path to the project folder
        files: Dictionary mapping file paths to their new contents

    Returns:
        UpdateFilesResponse with results for each file
    """
    try:
        updated = []
        failed = []

        for file_path, content in files.items():
            result = await write_file(project_folder, file_path, content)

            if result.success:
                updated.append(file_path)
            else:
                failed.append(
                    FileUpdateFailure(
                        file_path=file_path,
                        error=result.message,
                    )
                )

        success = len(failed) == 0
        message = f"Updated {len(updated)} file(s)"
        if failed:
            message += f", {len(failed)} failed"

        return UpdateFilesResponse(
            success=success,
            updated=updated,
            failed=failed,
            message=message,
        )

    except Exception as e:
        structlogger.error(
            "copilot.file_operations.update_files.error",
            event_info="Failed to update files",
            error=str(e),
        )
        return UpdateFilesResponse(
            success=False,
            updated=[],
            failed=[FileUpdateFailure(error=str(e))],
            message=f"Failed to update files: {e!s}",
        )


async def edit_file(
    project_folder: str,
    file_path: str,
    old_string: str,
    new_string: str,
    replace_all: bool = False,
) -> WriteFileResponse:
    """Replace exact text in a bot project file and leave the rest untouched.

    The strings are matched with the file's own line endings, so a CRLF file
    stays CRLF.

    Args:
        project_folder: Path to the project folder
        file_path: Relative path to the file within the project
        old_string: Text to replace. It must occur exactly once unless
            ``replace_all`` is set.
        new_string: Text to put in its place
        replace_all: Replace every occurrence instead of exactly one

    Returns:
        WriteFileResponse indicating success, or why the edit was refused. An
        edit that leaves a secret in the file is not written.
    """
    try:
        full_path = _resolve_changeable_path(_project_root(project_folder), file_path)
        if not full_path.is_file():
            raise ValueError(f"File not found: {file_path}")
        # Bytes rather than text mode, which would rewrite CRLF line endings.
        content = full_path.read_bytes().decode("utf-8")
        updated, count = _replace_exact(content, old_string, new_string, replace_all)
        findings = scan_file(file_path, updated)
        if findings:
            return _secret_refused_response(file_path, findings)
        kept = _with_agent_id_kept(Path(project_folder), file_path, updated)
        if kept is None:
            return _agent_id_refused_response(Path(project_folder), file_path)
        full_path.write_bytes(kept.encode("utf-8"))
    except (InvalidPathException, ValueError) as e:
        return WriteFileResponse(success=False, file_path=file_path, message=str(e))
    except Exception as e:
        structlogger.error(
            "copilot.file_operations.edit_file.error",
            event_info="Failed to edit file",
            file_path=file_path,
            error=str(e),
        )
        return WriteFileResponse(
            success=False, file_path=file_path, message=f"Failed to edit file: {e!s}"
        )
    return WriteFileResponse(
        success=True,
        file_path=file_path,
        message=f"Replaced {count} occurrence(s) in {file_path}",
    )


async def delete_paths(project_folder: str, paths: List[str]) -> DeleteFilesResponse:
    """Delete bot project files and folders.

    Every path is checked before anything is deleted, so one refused path leaves
    the project untouched. Folders go with their contents, and parent folders
    left empty are removed too. A folder holding hidden files is refused.

    Args:
        project_folder: Path to the project folder
        paths: Relative paths of the files or folders to delete

    Returns:
        DeleteFilesResponse listing the deleted files. On failure it says why, and
        lists any files already deleted before an unexpected error stopped it.
    """
    project_root = _project_root(project_folder)
    deleted: List[str] = []
    try:
        if not paths:
            raise ValueError("No paths given.")
        targets = [_resolve_existing_path(project_root, path) for path in paths]
        deleted = sorted(
            {file for target in targets for file in _files_in(project_root, target)}
        )
        for target in targets:
            _remove(target)
            _remove_empty_parents(project_root, target)
    except (InvalidPathException, ValueError) as e:
        return DeleteFilesResponse(success=False, message=str(e))
    except Exception as e:
        structlogger.error(
            "copilot.file_operations.delete_paths.error",
            event_info="Failed to delete files",
            error=str(e),
        )
        # Earlier paths may already be gone; report them so they get committed.
        gone = [file for file in deleted if not os.path.lexists(project_root / file)]
        return DeleteFilesResponse(
            success=False,
            deleted=gone,
            message=f"Failed to delete files: {e!s}. Deleted {len(gone)} file(s) "
            "before the failure; the rest are still there.",
        )
    return DeleteFilesResponse(
        success=True, deleted=deleted, message=f"Deleted {len(deleted)} file(s)"
    )


async def move_path(
    project_folder: str, old_path: str, new_path: str
) -> WriteFileResponse:
    """Move or rename a bot project file or folder.

    The destination must not exist yet. Missing parent folders are created, and
    folders the move leaves empty are removed. A folder holding hidden files is
    refused.

    Args:
        project_folder: Path to the project folder
        old_path: Relative path of the file or folder to move
        new_path: Relative path to move it to

    Returns:
        WriteFileResponse for the new path, or why the move was refused
    """
    try:
        project_root = _project_root(project_folder)
        source = _resolve_existing_path(project_root, old_path)
        target = _resolve_changeable_path(project_root, new_path)
        if target.exists():
            raise ValueError(f"'{new_path}' already exists.")
        if target.is_relative_to(source):
            raise ValueError(f"Cannot move '{old_path}' into itself.")
        # The secret check depends on the file name, so a renamed file is
        # checked again. A folder move keeps its files' names.
        if source.is_file():
            content = source.read_text(encoding="utf-8", errors="replace")
            findings = scan_file(new_path, content)
            if findings:
                return _secret_refused_response(new_path, findings)
        target.parent.mkdir(parents=True, exist_ok=True)
        source.rename(target)
        _remove_empty_parents(project_root, source)
    except (InvalidPathException, ValueError) as e:
        return WriteFileResponse(success=False, file_path=new_path, message=str(e))
    except Exception as e:
        structlogger.error(
            "copilot.file_operations.move_path.error",
            event_info="Failed to move file",
            old_path=old_path,
            new_path=new_path,
            error=str(e),
        )
        return WriteFileResponse(
            success=False, file_path=new_path, message=f"Failed to move: {e!s}"
        )
    return WriteFileResponse(
        success=True, file_path=new_path, message=f"Moved {old_path} to {new_path}"
    )


def _project_root(project_folder: str) -> Path:
    return Path(os.path.abspath(project_folder))


def _resolve_changeable_path(project_root: Path, relative_path: str) -> Path:
    """Return the absolute path of a project file or folder the copilot may change.

    The path is checked as written and again with links followed, so a link in
    the project cannot lead a change outside it or into a restricted folder.

    Raises:
        InvalidPathException: If the path is the project root, lies outside the
            project, or is hidden, a ``__pycache__`` or under ``models/`` /
            ``builds/``.
    """
    full_path = path_relative_to_project(project_root, relative_path)
    real_root = project_root.resolve()
    real_path = full_path.resolve()
    if (
        full_path == project_root
        or real_path == real_root
        or is_restricted_path(project_root, full_path)
        or not real_path.is_relative_to(real_root)
        or is_restricted_path(real_root, real_path)
    ):
        raise InvalidPathException(
            f"'{relative_path}' is restricted. The project root, hidden files, "
            "__pycache__, models/, builds/ and links leading out of the project "
            "cannot be changed."
        )
    return full_path


def _resolve_existing_path(project_root: Path, relative_path: str) -> Path:
    """Return the absolute path of an existing project path the copilot may change.

    Raises:
        InvalidPathException: If the path cannot be changed (see
            ``_resolve_changeable_path``), or is a folder holding hidden files,
            which a delete or move would take with it.
        ValueError: If nothing exists at the path.
    """
    full_path = _resolve_changeable_path(project_root, relative_path)
    if not full_path.exists():
        raise ValueError(f"Not found: {relative_path}")
    hidden = _hidden_paths_in(project_root, full_path)
    if hidden:
        raise InvalidPathException(
            f"'{relative_path}' holds hidden files that cannot be changed: "
            f"{', '.join(hidden)}. Change the other files in it one by one instead."
        )
    return full_path


def _replace_exact(
    content: str, old_string: str, new_string: str, replace_all: bool
) -> Tuple[str, int]:
    """Return ``content`` with ``old_string`` replaced, and the replacement count.

    Raises:
        ValueError: With a message the model can act on, if ``old_string`` is
            empty, equals ``new_string``, is missing, or matches more than once
            without ``replace_all``.
    """
    if not old_string:
        raise ValueError("old_string is empty. Write the whole file to create it.")
    if old_string == new_string:
        raise ValueError("old_string and new_string are identical, nothing to do.")
    if "\r\n" in content:
        old_string, new_string = _to_crlf(old_string), _to_crlf(new_string)
    count = content.count(old_string)
    if count == 0:
        raise ValueError(
            "No match for old_string. Re-read the file and copy the text exactly, "
            "including whitespace and indentation."
        )
    if count > 1 and not replace_all:
        raise ValueError(
            f"Found {count} matches for old_string. Include more surrounding lines "
            "to make it unique, or set replace_all to replace every match."
        )
    replacements = count if replace_all else 1
    return content.replace(old_string, new_string, replacements), replacements


def _to_crlf(text: str) -> str:
    return text.replace("\r\n", "\n").replace("\n", "\r\n")


def _files_in(project_root: Path, path: Path) -> List[str]:
    is_folder = path.is_dir() and not path.is_symlink()
    files = sorted(path.rglob("*")) if is_folder else [path]
    return [
        file.relative_to(project_root).as_posix()
        for file in files
        if file.is_file() or file.is_symlink()
    ]


def _hidden_paths_in(project_root: Path, path: Path) -> List[str]:
    # Only the outermost hidden entries; a hidden folder stands for its contents.
    # __pycache__ is a cache, so it may go along with its folder.
    if not path.is_dir() or path.is_symlink():
        return []
    return [
        entry.relative_to(project_root).as_posix()
        for entry in sorted(path.rglob("*"))
        if entry.name.startswith(".")
        and not any(part.startswith(".") for part in entry.relative_to(path).parts[:-1])
    ]


def _remove(path: Path) -> None:
    # An earlier path in the same call may already have taken this one with it.
    # A link is removed itself, never what it points to.
    if path.is_dir() and not path.is_symlink():
        shutil.rmtree(path)
    elif path.is_symlink() or path.exists():
        path.unlink()


def _remove_empty_parents(project_root: Path, path: Path) -> None:
    # Best effort: the change itself is done, and an empty folder left behind
    # must not report it as failed, or it would not be committed with the run.
    parent = path.parent
    try:
        while parent != project_root and parent.is_dir() and not any(parent.iterdir()):
            parent.rmdir()
            parent = parent.parent
    except OSError as e:
        structlogger.warning(
            "copilot.file_operations.remove_empty_parents.error",
            event_info="Failed to remove an emptied folder",
            error=str(e),
        )
