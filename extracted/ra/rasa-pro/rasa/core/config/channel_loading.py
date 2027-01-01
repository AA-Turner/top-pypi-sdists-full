"""Resolve input-channel configuration for a project.

A Mantle project declares its channels in ``integrations.yml``; a CALM
project uses ``credentials.yml``. The two are distinguished by the same check
as CLI engine selection (:func:`~rasa.shared.engine_version.is_mantle_cli_context`):
a two-of-three Mantle layout, or a Mantle ``--model`` archive next to
``integrations.yml`` when the directory has no ``domain.yml`` and no skills
file. ``integrations.yml`` alone is not enough, so a CALM project that happens
to carry a stray copy still loads ``credentials.yml``. Channel routes are
registered once at startup. A model hot-swapped later does not rebind them.
This module is the single seam that both ``rasa run`` and ``rasa inspect`` go
through when building the :class:`CredentialsConfig`.
"""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING, Optional

import structlog

from rasa.core.config.credentials import CredentialsConfig
from rasa.exceptions import ValidationError
from rasa.mantle.config.integrations_file import integrations_yaml_path
from rasa.shared.engine_version import ModelPathArg, is_mantle_cli_context
from rasa.shared.utils.common import format_validation_error

structlogger = structlog.get_logger()

if TYPE_CHECKING:
    from rasa.mantle.config.agent_spec import VoiceSettingsConfig


def resolve_channels_config(
    credentials_path: Optional[Path] = None,
    project_root: Optional[Path] = None,
    model_path: ModelPathArg = None,
) -> Optional[CredentialsConfig]:
    """Build the channel configuration for CLI startup.

    A Mantle context loads channels exclusively from ``integrations.yml``
    (empty when it declares no ``channels:`` block) and ignores
    ``credentials.yml``. That context is a two-of-three Mantle layout, or a
    Mantle archive passed as *model_path* beside ``integrations.yml`` when the
    directory is not a CALM project and has no skills file. On that path, a
    voice side uses the channel value, then ``voice.asr`` / ``voice.tts`` in
    ``agent.yml``, then that channel's built-in default when it defines one
    for the side. Shared ``voice.speech_model``, ``background_audio``, and
    message pauses fill channel values that are omitted; silence timeout and
    interruptions are merged per call. A ``channels:`` key that is a module
    path is included when the imported class is a voice input channel. Model
    group ids are resolved from the same ``integrations.yml`` read. The
    Inspector defines Deepgram for both sides. A side with no channel value
    and no ``agent.yml`` group uses Deepgram.
    A side that is still missing fails. Otherwise channels come from
    ``credentials.yml``, including a CALM project that carries a stray
    ``integrations.yml``, and that path does not read ``agent.yml``.
    *model_path* is the startup ``--model`` value. A model loaded or
    hot-swapped later does not change the choice or re-read ``voice:``.

    Args:
        credentials_path: The raw ``--credentials`` value (unvalidated), or
            ``None``. Only used on the CALM path, where the ``credentials.yml``
            path is validated here rather than by callers.
        project_root: Project directory to read ``integrations.yml`` /
            ``credentials.yml`` from. Defaults to the current working directory,
            which is where ``rasa run`` / ``rasa inspect`` are invoked.
        model_path: Startup model archive, directory of archives, or ``None``.
            Read only for its packaged ``engine_version``.

    Returns:
        A :class:`CredentialsConfig`, or ``None`` when the project has neither an
        ``integrations.yml`` nor a ``credentials.yml``.
    """
    root = project_root or Path.cwd()

    if is_mantle_cli_context(project_root=root, model_path=model_path):
        # Mantle: channels come exclusively from integrations.yml; a missing
        # `channels:` block means no channels, not a fallback to credentials.yml.
        # Imported lazily so CALM runs never pull in the Mantle package.
        from rasa.mantle.config.channels import (
            load_integration_speech_inputs,
            resolve_voice_channel_speech,
        )

        channels, model_groups = load_integration_speech_inputs(root)
        agent_voice_settings = _agent_voice_settings(root)
        channels = resolve_voice_channel_speech(
            channels or {},
            agent_voice_settings=agent_voice_settings,
            model_groups=model_groups,
        )
        structlogger.debug(
            "channel_loading.using_integration_channels",
            channel_count=len(channels),
        )
        return CredentialsConfig(channels, integrations_yaml_path(root))

    # CALM: channels come from credentials.yml. Validate the path here (not in
    # callers) so the lookup is consistent. Imported lazily to avoid a cycle with
    # the configuration module, which imports this one at module load.
    from rasa.core.config.configuration import CredentialsConfigPath

    validated_path = CredentialsConfigPath.validate(credentials_path)
    if validated_path is None:
        return None
    return CredentialsConfig.load_from_file(validated_path)


def _agent_voice_settings(
    project_root: Path,
) -> Optional["VoiceSettingsConfig"]:
    """Return the shared ``voice:`` settings from this project's ``agent.yml``.

    Missing file or missing ``voice:`` means shared settings are unset. Model
    group ids are resolved later against ``integrations.yml``.

    Args:
        project_root: Directory that contains ``agent.yml`` when the project
            has one.

    Returns:
        The validated settings, or ``None`` when unset.

    Raises:
        ValidationError: When ``agent.voice`` is set, ``voice:`` is not a
            mapping, or a field in that block fails
            :class:`~rasa.mantle.config.agent_spec.VoiceSettingsConfig`.
            The message names the field, matching ``rasa data validate``.
    """
    import pydantic

    from rasa.mantle.config.agent_spec import (
        _INVALID_AGENT_SECTION_CODE,
        voice_settings_from_agent_config,
    )
    from rasa.shared.project_structure import MANTLE_AGENT_FILE
    from rasa.shared.utils.yaml import read_yaml_file

    agent_path = project_root / MANTLE_AGENT_FILE
    if not agent_path.is_file():
        return None
    raw = read_yaml_file(agent_path, expand_env_vars=False, skip_cache=True)
    if not isinstance(raw, dict):
        return None
    try:
        settings = voice_settings_from_agent_config(raw)
    except pydantic.ValidationError as error:
        raise ValidationError(
            code=_INVALID_AGENT_SECTION_CODE,
            event_info=(
                "Invalid agent configuration in agent.yml: "
                f"{format_validation_error(error, 'agent')}"
            ),
        ) from error
    if settings is None:
        return None
    return settings
