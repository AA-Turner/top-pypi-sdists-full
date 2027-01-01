"""Edit the behavior settings in an agent's `agent.yml` and commit the result.

An edit is merged into the committed `agent.yml` of the requested branch,
validated in a copy of that commit, and committed only when it is valid. An
edit of `main` is committed to a new draft branch, so `main` stays untouched.
A voice is also written into `integrations.yml` (see `rasa.builder.voices`).
"""

import io
import subprocess
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

from ruamel.yaml.comments import CommentedMap, CommentedSeq
from ruamel.yaml.scalarstring import LiteralScalarString

from rasa.builder._voice_asr import ASR_GROUP_ID
from rasa.builder.agent_behavior import read_agent_behavior
from rasa.builder.agent_id import keep_agent_id, read_agent_id, round_trip_yaml
from rasa.builder.commit_authors import StudioUser
from rasa.builder.file_edits import EditValidationError, validate_and_commit
from rasa.builder.models import (
    BehaviorFields,
    BehaviorFinding,
    BehaviorUpdateRequest,
    BehaviorUpdateResponse,
    VoiceChoice,
)
from rasa.builder.voices import (
    TTS_GROUP_ID,
    Voice,
    VoiceWrite,
    find_voice,
    primary_language,
    random_voice,
    voice_of_group,
    voices_in,
    write_language,
    write_voice,
)
from rasa.builder.workspace import Workspace, WorkspaceManager
from rasa.mantle.config.agent_spec import DEFAULT_AGENT_LANGUAGE
from rasa.shared.project_structure import MANTLE_AGENT_FILE, MANTLE_INTEGRATIONS_FILE

# Where each editable field lives in agent.yml.
BEHAVIOR_FIELD_PATHS: Dict[str, Tuple[str, ...]] = {
    "persona": ("agent", "persona"),
    "language": ("agent", "language"),
    "rules": ("rules",),
    "text_rules": ("orchestrator", "text_rules"),
    "voice_rules": ("orchestrator", "voice_rules"),
    "routing_no_active_skill": ("prompts", "routing_no_active_skill"),
}

# A broken file made validation stop instead of reporting a finding.
VALIDATION_ABORTED_CODE = "behavior.validation.aborted"

# The voice is not on the menu of `GET /voices`.
UNKNOWN_VOICE_CODE = "behavior.voice.unknown"

# The voice speaks another language than `agent.language`.
VOICE_LANGUAGE_MISMATCH_CODE = "behavior.voice.language_mismatch"

# A language change gave the agent a random voice in the new language.
VOICE_CHANGED_CODE = "behavior.voice.changed"

# A language change kept the voice, as no listed voice speaks the new language.
VOICE_KEPT_CODE = "behavior.voice.kept"

# The speech recognition group the user set does not listen in the agent's
# language, so the agent listens with the builder's group instead.
ASR_REPLACED_CODE = "behavior.voice.asr_replaced"

# The builder's speech recognition group had a setup the builder cannot move to
# the agent's language, so it was replaced by a Deepgram Nova group.
ASR_RESET_CODE = "behavior.voice.asr_reset"

# The user's speech synthesis group has no entry for the agent's language, or
# keys the TTS engine refuses, so the agent cannot speak until it is fixed.
TTS_LANGUAGE_MISSING_CODE = "behavior.voice.tts_language_missing"


@dataclass
class BehaviorEdit:
    """The files an edit of the behavior settings changes, and what to tell about it.

    Attributes:
        files: Text of each edited file, keyed by path relative to the project folder.
        warnings: What the edit did beyond the fields sent, such as a new voice.
    """

    files: Dict[str, str]
    warnings: List[BehaviorFinding] = field(default_factory=list)


class BehaviorValidationError(Exception):
    """The project with the edited `agent.yml` is not valid."""

    def __init__(
        self, errors: List[BehaviorFinding], warnings: List[BehaviorFinding]
    ) -> None:
        super().__init__("Agent behavior is invalid.")
        self.errors = errors
        self.warnings = warnings


async def update_behavior(
    workspace_manager: WorkspaceManager,
    workspace: Workspace,
    update: BehaviorUpdateRequest,
    author: Optional[StudioUser] = None,
) -> BehaviorUpdateResponse:
    """Validate an edit of the behavior settings and commit it.

    Holds the git operation lock of `workspace` from reading HEAD to the
    commit, so no other change of the branch can slip in between.

    Args:
        workspace_manager: Owner of the agent's checkouts, to add a draft branch.
        workspace: The checkout of the branch the request names.
        update: The fields to change.
        author: The Studio user the commit is written as, if Studio named one.

    Returns:
        Where the edit was committed and the settings after it.

    Raises:
        BehaviorValidationError: If the project with the edit has errors.
    """
    git_service = workspace.git_service
    async with git_service.git_operation():
        head_sha = await git_service.get_current_commit_sha()
        original = await git_service.read_file_at_commit(head_sha, MANTLE_AGENT_FILE)
        original_text = original.decode("utf-8")
        integrations_text = await _read_integrations(git_service, head_sha)
        edit = edit_files(original_text, integrations_text, update.fields)
        files = edit.files
        files[MANTLE_AGENT_FILE] = keep_agent_id(
            read_agent_id(original_text), files[MANTLE_AGENT_FILE]
        )

        try:
            committed = await validate_and_commit(
                workspace_manager,
                workspace,
                head_sha,
                files,
                default_commit_message(update.fields),
                VALIDATION_ABORTED_CODE,
                author,
            )
        except EditValidationError as exc:
            raise BehaviorValidationError(
                exc.errors, edit.warnings + exc.warnings
            ) from exc
        return _response(
            workspace,
            committed.workspace,
            committed.commit_sha,
            committed.workspace is not workspace,
            edit.warnings + committed.warnings,
        )


def edit_files(
    agent_text: str, integrations_text: Optional[str], fields: BehaviorFields
) -> BehaviorEdit:
    """Return the edited text of each file an edit of `fields` changes.

    `agent.yml` is always edited. `integrations.yml` is edited when a voice is
    sent, or when `agent.language` changes while the voice is one the builder
    wrote, so its speech groups follow the new language. If that voice does not
    speak the new language, the agent gets a random voice that does; when no
    listed voice does, it keeps its voice. Either way a warning says so. A
    speech recognition group the user set stays unless it has no entry for the
    language; then the agent listens with the builder's group, with a warning.
    When the builder's group itself has a setup that cannot be moved to the
    language, it is replaced by a Nova group, also with a warning.

    When `agent.language` changes while `voice.tts` names a user's group or a
    voice that is not listed, the speech synthesis group stays as it is, with
    a warning when the TTS engine would refuse it in the new language. The
    speech recognition side follows the language as above.

    Args:
        agent_text: Text of the current `agent.yml`.
        integrations_text: Text of the current `integrations.yml`, or None
            when the project has none.
        fields: The fields to change.

    Returns:
        The edited files and the warnings about the voice.

    Raises:
        BehaviorValidationError: If the voice sent is not on the menu or speaks
            another language than the agent.
    """
    yaml = round_trip_yaml()
    agent = yaml.load(agent_text)
    old_language = _agent_language(agent)
    language = fields.language if "language" in fields.model_fields_set else None
    new_language = language or old_language

    edit = BehaviorEdit({MANTLE_AGENT_FILE: merge_behavior(agent_text, fields)})

    if fields.tts is not None:
        voice = _sent_voice(fields.tts, new_language)
    elif "language" in fields.model_fields_set:
        current = _builder_voice(agent, integrations_text, old_language)
        if current is None:
            written = write_language(
                edit.files[MANTLE_AGENT_FILE], integrations_text, new_language
            )
            _add_write(edit, written, new_language)
            return edit
        voice = _voice_for_language(current, new_language, edit.warnings)
    else:
        return edit

    written = write_voice(
        edit.files[MANTLE_AGENT_FILE], integrations_text, voice, new_language
    )
    _add_write(edit, written, new_language)
    return edit


def _add_write(edit: BehaviorEdit, written: VoiceWrite, language: str) -> None:
    """Add the files of `written` to `edit`, with a warning for what it left."""
    edit.files.update(written.files)
    if written.unused_asr_group_id is not None:
        edit.warnings.append(_asr_unused_warning(written.unused_asr_group_id, language))
    if written.asr_group_reset:
        edit.warnings.append(_asr_reset_warning(language))
    if written.failing_tts_group_id is not None:
        edit.warnings.append(
            _tts_failing_warning(written.failing_tts_group_id, language)
        )


def merge_behavior(original: str, fields: BehaviorFields) -> str:
    """Write the fields that were sent into the text of an `agent.yml`.

    Only the fields that were sent are touched; comments, key order and every
    other key survive. Missing sections are created.

    Args:
        original: Text of the current `agent.yml`.
        fields: The fields to change.

    Returns:
        The edited text.
    """
    yaml = round_trip_yaml()
    document = yaml.load(original)
    for name in BEHAVIOR_FIELD_PATHS:
        if name in fields.model_fields_set:
            *sections, key = BEHAVIOR_FIELD_PATHS[name]
            parent = document
            for section in sections:
                parent = parent.setdefault(section, CommentedMap())
            parent[key] = _yaml_value(getattr(fields, name))

    stream = io.StringIO()
    yaml.dump(document, stream)
    return stream.getvalue()


def _speaks(voice: Voice, language: str) -> bool:
    """Return whether `voice` speaks `language`, ignoring the region."""
    return primary_language(voice.language) == primary_language(language)


def _sent_voice(choice: VoiceChoice, language: str) -> Voice:
    """Return the listed voice of `choice`, which must speak `language`.

    Raises:
        BehaviorValidationError: If the voice is not on the menu or speaks
            another language.
    """
    voice = find_voice(choice.provider, choice.voice)
    if voice is None:
        raise _voice_error(
            UNKNOWN_VOICE_CODE,
            f"'{choice.voice}' of '{choice.provider}' is not a voice "
            f"the agent can speak with. Pick one from the voice list.",
        )
    if not _speaks(voice, language):
        raise _voice_error(
            VOICE_LANGUAGE_MISMATCH_CODE,
            f"The voice '{voice.name}' speaks '{voice.language}', but the agent's "
            f"language is '{language}'. Pick a voice in '{language}', or "
            f"change the language together with the voice.",
        )
    return voice


def _builder_voice(
    agent: Any, integrations_text: Optional[str], language: str
) -> Optional[Voice]:
    """Return the listed voice of the builder's own `voice.tts` group, or None.

    None when `voice.tts` names another group, or the group does not name a
    listed voice under `language`.
    """
    voice_section = agent.get("voice") if isinstance(agent, dict) else None
    if not isinstance(voice_section, dict):
        return None
    if voice_section.get("tts") != TTS_GROUP_ID:
        return None
    integrations = round_trip_yaml().load(integrations_text or "") or {}
    groups = integrations.get("model_groups") if isinstance(integrations, dict) else []
    for group in groups if isinstance(groups, list) else []:
        if isinstance(group, dict) and group.get("id") == TTS_GROUP_ID:
            choice = voice_of_group(group, language)
            if choice is None:
                return None
            return find_voice(choice["provider"], choice["voice"])
    return None


def _voice_for_language(
    current: Voice, language: str, warnings: List[BehaviorFinding]
) -> Voice:
    """Return the voice the agent speaks with after its language became `language`.

    The current voice when it speaks `language`, else a random voice that does,
    else the current voice still. A warning is added when the voice is not one
    that speaks `language`.
    """
    if _speaks(current, language):
        return current
    if not voices_in(language):
        warnings.append(
            _voice_warning(
                VOICE_KEPT_CODE,
                f"No voice speaks '{language}' yet, so the agent keeps the voice "
                f"{current.name}, which speaks '{current.language}'.",
            )
        )
        return current
    voice = random_voice(language)
    warnings.append(
        _voice_warning(
            VOICE_CHANGED_CODE,
            f"The agent's language is now '{language}', so its voice changed "
            f"from {current.name} to {voice.name}. You can pick another voice "
            f"on the Voice page.",
        )
    )
    return voice


def _asr_unused_warning(group_id: str, language: str) -> BehaviorFinding:
    """Return the warning that the agent no longer listens with `group_id`."""
    return _voice_warning(
        ASR_REPLACED_CODE,
        f"The speech recognition group '{group_id}' has no entry for '{language}', "
        f"so the agent now listens with '{ASR_GROUP_ID}' in '{language}'. "
        f"'{group_id}' is left in integrations.yml unused.",
    )


def _asr_reset_warning(language: str) -> BehaviorFinding:
    """Return the warning that the builder's group lost the user's setup."""
    return _voice_warning(
        ASR_RESET_CODE,
        f"The speech recognition group '{ASR_GROUP_ID}' had no entry for "
        f"'{language}' and a setup that cannot be moved to it, so it now uses "
        f"Deepgram Nova in '{language}'. Its previous settings were removed.",
    )


def _tts_failing_warning(group_id: str, language: str) -> BehaviorFinding:
    """Return the warning that the user's speech synthesis group cannot speak."""
    return _voice_warning(
        TTS_LANGUAGE_MISSING_CODE,
        f"The agent's voice will fail to start until the speech synthesis group "
        f"'{group_id}' in integrations.yml has a '{language}' entry in its "
        f"language_map and no keys other than '{language}' or the agent's "
        f"additional_languages. The builder does not change that group.",
    )


def _agent_language(agent: Any) -> str:
    """Return `agent.language` of a loaded `agent.yml`, `en` when unset."""
    section = agent.get("agent") if isinstance(agent, dict) else None
    language = section.get("language") if isinstance(section, dict) else None
    if isinstance(language, str) and language.strip():
        return language.strip()
    return DEFAULT_AGENT_LANGUAGE


def _voice_error(code: str, message: str) -> BehaviorValidationError:
    """Return the error of a voice the builder refuses to write."""
    return BehaviorValidationError(
        [BehaviorFinding(code=code, message=message, severity="error")], []
    )


def _voice_warning(code: str, message: str) -> BehaviorFinding:
    """Return a warning about the voice an edit wrote."""
    return BehaviorFinding(code=code, message=message, severity="warning")


async def _read_integrations(git_service: Any, head_sha: str) -> Optional[str]:
    """Return the text of `integrations.yml` at `head_sha`, or None if missing."""
    try:
        content = await git_service.read_file_at_commit(
            head_sha, MANTLE_INTEGRATIONS_FILE
        )
    except subprocess.CalledProcessError:
        return None
    return content.decode("utf-8")


def default_commit_message(fields: BehaviorFields) -> str:
    """Return the commit message of an edit of `fields`."""
    names = [name for name in BEHAVIOR_FIELD_PATHS if name in fields.model_fields_set]
    if fields.tts is not None:
        names.append("voice")
    return f"Update agent behavior: {', '.join(names)}"


def _yaml_value(value: Any) -> Any:
    """Return `value` in the form it should be written to `agent.yml`.

    Multi-line text becomes a literal block (`|`), as authors write it.
    """
    if isinstance(value, list):
        return CommentedSeq(_yaml_value(item) for item in value)
    if isinstance(value, str) and "\n" in value:
        return LiteralScalarString(value)
    return value


def _response(
    base: Workspace,
    target: Workspace,
    commit_sha: str,
    branch_created: bool,
    warnings: List[BehaviorFinding],
) -> BehaviorUpdateResponse:
    """Build the response of an edit committed to `target`."""
    return BehaviorUpdateResponse(
        branch=target.branch,
        base_branch=base.branch,
        commit_sha=commit_sha,
        branch_created=branch_created,
        behavior=read_agent_behavior(target.path).behavior,
        warnings=warnings,
    )
