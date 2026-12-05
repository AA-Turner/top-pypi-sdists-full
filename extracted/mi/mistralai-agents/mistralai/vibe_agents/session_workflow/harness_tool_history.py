"""Map Harness tool calls to the public history shape, and saved public calls back to the model's."""

from typing import Annotated

import pydantic


class _SearchReplaceBlock(pydantic.BaseModel):
    old_str: str = pydantic.Field(min_length=1)
    new_str: str
    replace_all: bool = False


class _SearchReplaceArgs(pydantic.BaseModel):
    file_path: Annotated[str, pydantic.StringConstraints(strip_whitespace=True, min_length=1)]
    content: list[_SearchReplaceBlock] = pydantic.Field(min_length=1)


HARNESS_EDIT_TOOL_NAME = "file_system.edit"
# Sessions saved before the Harness renamed its edit tool hold calls under this
# name, already in the legacy search_replace input shape.
SAVED_HARNESS_SEARCH_REPLACE_TOOL_NAME = "file_system.search_replace"
_PUBLIC_EDIT_TOOL_NAME = "search_replace"
_MODEL_EDIT_TOOL_NAME = "edit"
_PUBLIC_TOOL_NAME_BY_HARNESS_NAME = {
    "file_system.bash": "bash",
    "file_system.read_file": "read_file",
    HARNESS_EDIT_TOOL_NAME: _PUBLIC_EDIT_TOOL_NAME,
    SAVED_HARNESS_SEARCH_REPLACE_TOOL_NAME: _PUBLIC_EDIT_TOOL_NAME,
    "file_system.write_file": "write_file",
}
# Saved history names a tool as the session publisher showed it (`search_replace`, or a
# qualified `group.tool`), while the model calls it by its direct name.
_MODEL_TOOL_NAME_BY_SAVED_NAME = {
    _PUBLIC_EDIT_TOOL_NAME: _MODEL_EDIT_TOOL_NAME,
    SAVED_HARNESS_SEARCH_REPLACE_TOOL_NAME: _MODEL_EDIT_TOOL_NAME,
    "skill.read": "skill",
}


def public_tool_name(harness_name: str) -> str:
    return _PUBLIC_TOOL_NAME_BY_HARNESS_NAME.get(harness_name, harness_name)


def public_tool_input(harness_name: str, arguments: pydantic.JsonValue) -> pydantic.JsonValue:
    """Give the Harness edit call the legacy ``search_replace`` input shape."""
    if harness_name != HARNESS_EDIT_TOOL_NAME or not isinstance(arguments, dict):
        return arguments
    return {
        "file_path": arguments.get("file_path", ""),
        "content": [{"old_str": arguments.get("old_string", ""), "new_str": arguments.get("new_string", "")}],
    }


def model_tool_name(saved_name: str) -> str:
    return _MODEL_TOOL_NAME_BY_SAVED_NAME.get(saved_name, saved_name.rpartition(".")[2])


def model_tool_input(saved_name: str, saved_input: pydantic.JsonValue) -> pydantic.JsonValue:
    """Restore legacy built-in search-replace inputs without rewriting unrelated edit tools.

    Inputs already in the edit shape, and multi-block inputs one edit cannot express, are kept.
    """
    if saved_name not in (_PUBLIC_EDIT_TOOL_NAME, SAVED_HARNESS_SEARCH_REPLACE_TOOL_NAME):
        return saved_input
    try:
        args = _SearchReplaceArgs.model_validate(saved_input)
    except pydantic.ValidationError:
        return saved_input
    if len(args.content) != 1:
        return saved_input
    block = args.content[0]
    arguments: dict[str, pydantic.JsonValue] = {
        "file_path": args.file_path,
        "old_string": block.old_str,
        "new_string": block.new_str,
    }
    if block.replace_all:
        arguments["replace_all"] = True
    return arguments
