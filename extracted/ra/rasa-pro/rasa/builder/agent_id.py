"""Control the `agent.id` of an `agent.yml`.

Studio routes an agent's events by the `agent.id` baked into its trained model.
A Copilot or LLM edit of `agent.yml` never changes it, and replacing all files
sets it to the Studio assistant id.
"""

import asyncio
import io
import subprocess
import sys
from pathlib import Path
from typing import TYPE_CHECKING, Any, Optional, Tuple

from ruamel.yaml import YAML
from ruamel.yaml.comments import CommentedMap
from ruamel.yaml.error import YAMLError
from ruamel.yaml.resolver import VersionedResolver
from ruamel.yaml.scalarstring import DoubleQuotedScalarString

from rasa.shared.project_structure import MANTLE_AGENT_FILE

if TYPE_CHECKING:
    from rasa.builder.git_service import GitService


def read_agent_id(agent_yml: str) -> Optional[str]:
    """Return the `agent.id` of an `agent.yml` text, or `None` if it has none.

    Args:
        agent_yml: Text of an `agent.yml`.

    Returns:
        The id, or `None` when the text is not valid YAML, has no `agent`
        mapping, or the id is absent, blank or not a string. The id keeps its
        quoting, which `keep_agent_id` compares and restores.
    """
    try:
        document = round_trip_yaml().load(agent_yml)
    except YAMLError:
        return None
    agent = document.get("agent") if isinstance(document, dict) else None
    agent_id = agent.get("id") if isinstance(agent, dict) else None
    if isinstance(agent_id, str) and agent_id.strip():
        return agent_id
    return None


def keep_agent_id(previous_id: Optional[str], edited_agent_yml: str) -> str:
    """Return the edited `agent.yml` with `agent.id` set back to `previous_id`.

    The text is returned untouched when the id is already `previous_id` with
    the same quoting, when there was no id before the edit, or when the edit is
    not valid YAML (the next edit or validation deals with that).

    Args:
        previous_id: The `agent.id` before the edit, from `read_agent_id`.
        edited_agent_yml: Text of the `agent.yml` after the edit.

    Returns:
        The text to write.
    """
    if previous_id is None:
        return edited_agent_yml
    return set_agent_id(previous_id, edited_agent_yml)


def set_agent_id(agent_id: str, agent_yml: str) -> str:
    """Return `agent_yml` with `agent.id` set to `agent_id`.

    The text is returned untouched when the id is already `agent_id` with the
    same quoting, or when the text is not valid YAML or has no usable `agent`
    mapping.

    Args:
        agent_id: The id to write. Its scalar type sets the quoting.
        agent_yml: Text of an `agent.yml`.

    Returns:
        The text to write.
    """
    yaml = round_trip_yaml()
    try:
        document = yaml.load(agent_yml)
    except YAMLError:
        return agent_yml
    if not isinstance(document, dict):
        return agent_yml
    agent = document.get("agent")
    if agent is None:
        agent = document["agent"] = CommentedMap()
    if not isinstance(agent, dict):
        return agent_yml
    current_id = agent.get("id")
    # Quoting decides whether Rasa expands `${VAR}` in the id, so a quote change
    # changes the id the trained agent reports.
    if current_id == agent_id and type(current_id) is type(agent_id):
        return agent_yml
    # Assigning over a quoted value would keep its quotes, so remove it first.
    agent.pop("id", None)
    agent["id"] = agent_id
    # Insert as the first key, where the template and the builder put it.
    if isinstance(agent, CommentedMap):
        agent.move_to_end("id", last=False)
    stream = io.StringIO()
    yaml.dump(document, stream)
    return stream.getvalue()


def set_assistant_id(assistant_id: str, agent_yml: str) -> Tuple[str, Optional[str]]:
    """Return `agent_yml` with `agent.id` set to the Studio assistant id.

    The id is double-quoted, so Rasa never expands `${VAR}` in a project name.

    Args:
        assistant_id: The Studio assistant id.
        agent_yml: Text of an `agent.yml`.

    Returns:
        The text to write, and the id it replaced if that was a different one.
    """
    previous_id = read_agent_id(agent_yml)
    updated = set_agent_id(DoubleQuotedScalarString(assistant_id), agent_yml)
    if previous_id is None or str(previous_id) == assistant_id:
        return updated, None
    return updated, str(previous_id)


def agent_id_of_file(agent_file: Path) -> Optional[str]:
    """Return the `agent.id` of the `agent.yml` at `agent_file`, if there is one."""
    if not agent_file.is_file():
        return None
    return read_agent_id(agent_file.read_text(encoding="utf-8"))


def restore_agent_id_in_file(agent_file: Path, previous_id: Optional[str]) -> None:
    """Set `agent.id` of the `agent.yml` at `agent_file` back to `previous_id`.

    Does nothing when the file is missing or already has that id.
    """
    if not agent_file.is_file():
        return
    text = agent_file.read_text(encoding="utf-8")
    restored = keep_agent_id(previous_id, text)
    if restored != text:
        agent_file.write_text(restored, encoding="utf-8")


async def restore_committed_agent_id(
    git_service: "GitService", project_folder: Path
) -> None:
    """Set `agent.id` of the project's `agent.yml` back to the last committed one.

    Run before committing an LLM's changes. The file tools only keep an id the
    file still has, so deleting or breaking `agent.yml` first loses it.
    """
    committed_id = await _last_committed_agent_id(git_service)
    await asyncio.to_thread(
        restore_agent_id_in_file, project_folder / MANTLE_AGENT_FILE, committed_id
    )


async def _last_committed_agent_id(git_service: "GitService") -> Optional[str]:
    """Return the `agent.id` of the newest commit whose `agent.yml` has one.

    Looks past HEAD because a turn can commit `agent.yml` deleted or broken.
    """
    try:
        log = await git_service.run_git_command(
            ["log", "--format=%H", "--", MANTLE_AGENT_FILE], check_output=True
        )
    except subprocess.CalledProcessError:
        log = None
    agent_id = None
    for commit_sha in (log or "").split():
        try:
            committed = await git_service.read_file_at_commit(
                commit_sha, MANTLE_AGENT_FILE
            )
        except subprocess.CalledProcessError:
            continue
        agent_id = read_agent_id(committed.decode("utf-8"))
        if agent_id is not None:
            break
    return agent_id


def round_trip_yaml() -> YAML:
    """Return a round-trip parser that writes untouched values back as they were.

    Its resolver leaves out Rasa's process-wide `!env_var` resolver. With it,
    a plain `${VAR}` would be written back quoted, and Rasa does not expand
    environment variables in quoted values.
    """
    yaml = YAML()
    yaml.Resolver = _ResolverWithoutEnvVars
    yaml.preserve_quotes = True
    # Do not re-wrap long lines the edit did not touch.
    yaml.width = 4096
    return yaml


class _ResolverWithoutEnvVars(VersionedResolver):
    """The round-trip resolver without the `!env_var` implicit resolver."""

    def add_version_implicit_resolver(
        self, version: Any, tag: Any, regexp: Any, first: Any
    ) -> None:
        """Register an implicit resolver, unless it is the `!env_var` one."""
        if tag == "!env_var":
            return
        super().add_version_implicit_resolver(version, tag, regexp, first)


def yaml_scalar(value: str) -> str:
    """Return `value` as a YAML scalar that loads back as exactly that string.

    Always double-quoted, because Rasa expands `${VAR}` in plain scalars.
    """
    stream = io.StringIO()
    yaml = round_trip_yaml()
    # The caller writes the scalar as one line, so it must never wrap.
    yaml.width = sys.maxsize
    yaml.dump({"v": DoubleQuotedScalarString(value)}, stream)
    text = stream.getvalue()
    return text[len("v: ") :].removesuffix("\n")
