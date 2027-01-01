"""Authoring-time validation of project configuration files.

Mirrors the per-package validation pattern (``memory/validation.py``,
``tools/validation.py``, ``skills/validation.py``): checks return
:class:`~rasa.mantle.validation_finding.ValidationFinding` objects so
:func:`rasa.mantle.validation.validate_project` can aggregate them.
"""

from __future__ import annotations

import importlib
import re
from pathlib import Path
from typing import Any, Mapping

import structlog
from pydantic import BaseModel, ConfigDict, TypeAdapter
from pydantic import ValidationError as PydanticValidationError

from rasa.core.channels.voice_stream.util import SPEECH_MODEL_CREDENTIAL_KEYS
from rasa.core.config.available_endpoints import RecordingConfig
from rasa.engine.language import Language
from rasa.exceptions import ValidationError as RasaValidationError
from rasa.mantle.config.agent_privacy import validate_agent_privacy_section
from rasa.mantle.config.agent_spec import (
    REFERENCES_EMBEDDINGS_DEFAULT_HINT,
    AgentSpec,
    VoiceSettingsConfig,
    agent_spec_from_config,
    ensure_agent_identity_in_agent_yml,
    voice_settings_from_agent_config,
)
from rasa.mantle.config.authoring_documents import IntegrationsYmlDocument
from rasa.mantle.config.integrations import (
    LEFTOVER_LLM_SECTION_MESSAGE,
    KnowledgeStoreConfig,
    MCPServerSpec,
)
from rasa.mantle.config.integrations_file import integrations_yaml_path
from rasa.mantle.config.model_group_lookup import resolve_named_model_group
from rasa.mantle.config.runtime_endpoints import (
    ModelServerSettings,
    parse_event_broker,
    parse_lock_store,
    parse_model_server,
    parse_recordings,
    parse_secrets_manager,
    parse_timer_store,
    parse_tracker_store,
)
from rasa.mantle.config.tracing import parse_metrics, parse_tracing
from rasa.mantle.snapshot_lib import isolated_project_imports
from rasa.mantle.validation_finding import ValidationFinding
from rasa.shared.constants import (
    MANTLE_DOCS_BASE_URL,
    MODEL_GROUP_ID_CONFIG_KEY,
    MODEL_GROUPS_CONFIG_KEY,
    MODELS_CONFIG_KEY,
    ROUTER_CONFIG_KEY,
)
from rasa.shared.exceptions import InvalidConfigException, RasaException
from rasa.shared.project_structure import MANTLE_AGENT_FILE, MANTLE_INTEGRATIONS_FILE
from rasa.shared.providers._configs.model_group_config import ModelGroupConfig
from rasa.shared.providers.model_group_validation import (
    validate_model_group_credentials,
)
from rasa.shared.utils.common import format_validation_error
from rasa.shared.utils.yaml import read_yaml_file
from rasa.tracing.exceptions import InvalidLangfuseConfigException
from rasa.tracing.langfuse_config import validate_langfuse_config_mapping

structlogger = structlog.get_logger(__name__)

_ENV_PLACEHOLDER_PATTERN = re.compile(r"\$\{[^}]+\}")
_URL_USERINFO_PATTERN = re.compile(r"://[^/\s@]*:([^@\s/]+)@")
_LITERAL_SECRET_FIELDS = frozenset(
    {
        "password",
        "token",
        "aws_access_key_id",
        "aws_secret_access_key",
    }
)
INVALID_AGENT_LANGUAGE_CODE = "mantle.validation.config.invalid_agent_language"
_UNEXPECTED_LLM_CODE = "mantle.validation.config.unexpected_llm"
_INVALID_TRACING_CODE = "mantle.validation.config.invalid_tracing"
_INVALID_METRICS_CODE = "mantle.validation.config.invalid_metrics"
_INVALID_EVENT_BROKER_CODE = "mantle.validation.config.invalid_event_broker"
_INVALID_TIMER_STORE_CODE = "mantle.validation.config.invalid_timer_store"
_INVALID_TRACKER_STORE_CODE = "mantle.validation.config.invalid_tracker_store"
_INVALID_LOCK_STORE_CODE = "mantle.validation.config.invalid_lock_store"
_INVALID_SECRETS_MANAGER_CODE = "mantle.validation.config.invalid_secrets_manager"
_INVALID_MODEL_SERVER_CODE = "mantle.validation.config.invalid_model_server"
_INVALID_SPEECH_MODEL_GROUP_CODE = "mantle.validation.config.invalid_speech_model_group"
_SPEECH_MODEL_BETA_CODE = "mantle.validation.config.speech_model_beta"
_SPEECH_MODEL_IGNORES_CASCADED_CODE = (
    "mantle.validation.config.speech_model_ignores_cascaded_speech"
)
_INVALID_RECORDINGS_CODE = "mantle.validation.config.invalid_recordings"
_UNSUPPORTED_INTEGRATION_KEY_CODE = (
    "mantle.validation.config.unsupported_integration_key"
)
_UNKNOWN_INTEGRATION_KEY_CODE = "mantle.validation.config.unknown_integration_key"
_INTEGRATIONS_DOCS_PATH = "/reference/integrations-yml"
_REJECTED_KEYS_DOCS_PATH = f"{_INTEGRATIONS_DOCS_PATH}#keys-this-file-does-not-accept"


class _UnsupportedKeyHint(BaseModel):
    """The Mantle alternative to a CALM-only key and the docs page describing it."""

    model_config = ConfigDict(frozen=True)

    message: str
    docs_path: str


_UNSUPPORTED_INTEGRATION_KEY_HINTS: dict[str, _UnsupportedKeyHint] = {
    "nlg": _UnsupportedKeyHint(
        message=(
            "Mantle resolves responses in the skill. Set 'metadata: rephrase: true' "
            "on the response variant in the skill's 'responses.yml' instead."
        ),
        docs_path="/reference/responses-yml#metadata-rephrase",
    ),
    "action_endpoint": _UnsupportedKeyHint(
        message="Use '@tool' functions or 'mcp_servers:' instead.",
        docs_path=f"{_INTEGRATIONS_DOCS_PATH}#mcp_servers",
    ),
    "vector_store": _UnsupportedKeyHint(
        message="Use 'knowledge_stores:' instead.",
        docs_path=_INTEGRATIONS_DOCS_PATH,
    ),
    "nlu": _UnsupportedKeyHint(
        message="This engine has no NLU pipeline. Remove it.",
        docs_path=_REJECTED_KEYS_DOCS_PATH,
    ),
    "interaction_handling": _UnsupportedKeyHint(
        message=("Set 'voice.silence_timeout' in agent.yml instead."),
        docs_path="/reference/agent-yml#silence_timeout",
    ),
}
"""CALM-only top-level keys, each with the Mantle alternative to name."""

_HANDLED_ELSEWHERE_KEYS = frozenset({"llm", "models"})
"""CALM keys that already get a dedicated finding in :func:`validate_integrations`.

``llm:`` is replaced by ``orchestrator.model_group`` in ``agent.yml`` (the group
itself is declared under ``model_groups:``). ``models:`` is the remote model
server and moved to ``rasa_model_server:``. Skipping them here avoids reporting
the same key twice.
"""

_TYPE_ENV_PLACEHOLDER_CODE = "mantle.validation.config.type_env_placeholder"
_LITERAL_SECRET_CODE = "mantle.validation.config.literal_secret"
_INVALID_MCP_SERVER_CODE = "mantle.validation.config.invalid_mcp_server"
_INVALID_MODEL_GROUP_CREDENTIALS_CODE = (
    "mantle.validation.config.invalid_model_group_credentials"
)


def validate_agent(project_root: Path) -> list[ValidationFinding]:
    """Check ``agent.yml`` exists and its ``agent:`` wrapper is valid.

    Auto-generates ``agent.id`` when missing (writing it back to the file) and
    requires a non-empty ``agent.persona`` and ``orchestrator.model_group``.
    ``agent.language`` may be omitted (defaults to ``en`` at parse time). Parses
    via :func:`agent_spec_from_config` so runtime and train-time validation stay
    aligned on shape errors. The named orchestrator group, and
    ``references.embeddings`` when set, must exist in ``integrations.yml``.
    Speech groups named by ``voice.asr`` and ``voice.tts`` are checked with
    the channel configuration in :func:`validate_integrations`, using the
    same precedence as channel startup.
    """
    agent_path = project_root / MANTLE_AGENT_FILE
    if not agent_path.is_file():
        return [
            ValidationFinding(
                code="mantle.validation.config.missing_agent_yml",
                message=(
                    f"'{MANTLE_AGENT_FILE}' is required at the project root "
                    f"({project_root})."
                ),
            )
        ]

    raw = read_yaml_file(agent_path, expand_env_vars=False, skip_cache=True)
    if not isinstance(raw, Mapping):
        return [
            ValidationFinding(
                code="mantle.validation.config.invalid_agent_yml",
                message=f"'{MANTLE_AGENT_FILE}' must contain a YAML mapping.",
            )
        ]

    agent_section = raw.get("agent")
    if not isinstance(agent_section, Mapping):
        return [
            ValidationFinding(
                code="mantle.validation.config.missing_agent_section",
                message=(
                    f"'{MANTLE_AGENT_FILE}' must contain an 'agent:' section with "
                    "'persona'."
                ),
            )
        ]

    try:
        ensure_agent_identity_in_agent_yml(agent_path)
        raw = read_yaml_file(agent_path, expand_env_vars=False, skip_cache=True)
        raw_mapping = raw if isinstance(raw, Mapping) else {}
        spec = agent_spec_from_config(raw_mapping)
    except RasaValidationError as error:
        return [
            ValidationFinding(
                code="mantle.validation.config.invalid_agent_section",
                message=str(error.info or error),
            )
        ]

    integrations_path = integrations_yaml_path(project_root)
    integrations = (
        read_yaml_file(integrations_path, expand_env_vars=False, skip_cache=True)
        if integrations_path.is_file()
        else None
    )
    model_groups = (
        integrations.get("model_groups") if isinstance(integrations, Mapping) else None
    )
    declared_group_ids = _declared_model_group_ids(model_groups)
    findings = _validate_named_model_group_exists(
        spec.orchestrator.model_group,
        location=f"'orchestrator.model_group' in '{MANTLE_AGENT_FILE}'",
        declared_group_ids=declared_group_ids,
    )
    if spec.voice.speech_model is not None:
        findings.append(
            _speech_model_beta_finding(f"'voice.speech_model' in '{MANTLE_AGENT_FILE}'")
        )
    embeddings_group_id = spec.knowledge_answering.embeddings.strip()
    if embeddings_group_id:
        findings.extend(
            _validate_named_model_group_exists(
                embeddings_group_id,
                location=f"'knowledge_answering.embeddings' in '{MANTLE_AGENT_FILE}'",
                declared_group_ids=declared_group_ids,
                hint=REFERENCES_EMBEDDINGS_DEFAULT_HINT,
            )
        )
    findings.extend(
        _validate_llm_model_group_reference(
            spec.orchestrator.model_group,
            model_groups,
            declared_group_ids=declared_group_ids,
            location=f"'orchestrator.model_group' in '{MANTLE_AGENT_FILE}'",
        )
    )
    if embeddings_group_id:
        findings.extend(
            _validate_llm_model_group_reference(
                embeddings_group_id,
                model_groups,
                declared_group_ids=declared_group_ids,
                location=(f"'knowledge_answering.embeddings' in '{MANTLE_AGENT_FILE}'"),
            )
        )
    findings.extend(
        _validate_override_model_groups(spec, model_groups, declared_group_ids)
    )
    privacy_error = validate_agent_privacy_section(raw_mapping)
    if privacy_error:
        findings.append(
            ValidationFinding(
                code="mantle.validation.config.invalid_agent_privacy",
                message=privacy_error,
            )
        )
    findings.extend(_validate_agent_language(spec.language))
    return findings


def _validate_override_model_groups(
    spec: AgentSpec,
    model_groups: Any,
    declared_group_ids: set[str] | None,
) -> list[ValidationFinding]:
    """Check a set rephrase group the same way as the orchestrator group.

    An empty id is the orchestrator fallback and is not checked here. A blank id
    never arrives: parsing rejects it before this helper runs.
    """
    findings: list[ValidationFinding] = []
    overrides = (("rephrase", spec.rephrase.model_group),)
    for key, group_id in overrides:
        if not group_id:
            continue
        location = f"'{key}.model_group' in '{MANTLE_AGENT_FILE}'"
        findings.extend(
            _validate_named_model_group_exists(
                group_id,
                location=location,
                declared_group_ids=declared_group_ids,
            )
        )
        findings.extend(
            _validate_llm_model_group_reference(
                group_id,
                model_groups,
                declared_group_ids=declared_group_ids,
                location=location,
            )
        )
    return findings


def _validate_agent_language(language: str) -> list[ValidationFinding]:
    """Warn when ``agent.language`` is not a BCP 47 (or custom ``x-``) code.

    A warning, not an error: the value only matters to voice channels, and
    projects that trained with a free-form language must keep training.
    """
    try:
        Language.from_language_code(language)
    except RasaException:
        return [
            ValidationFinding(
                code=INVALID_AGENT_LANGUAGE_CODE,
                message=(
                    f"'agent.language' in '{MANTLE_AGENT_FILE}' is not a BCP 47 "
                    f"language code: '{language}'. Use a code such as 'en', "
                    "'de' or 'pt-BR'."
                ),
                severity="warning",
            )
        ]
    return []


def _validate_resolved_channel_speech(
    project_root: Path,
    integrations: Any,
    model_groups: Any,
) -> list[ValidationFinding]:
    """Resolve each voice channel the same way startup does.

    Precedence follows channel media settings, then shared ``voice:`` settings,
    then channel defaults. Shared non-media settings fill omitted channel
    values. A module-path key is checked when it imports a voice input channel.
    A broken ``agent.yml`` still leaves the channel side checked. A model group
    id that startup would not use is not a finding.
    """
    if model_groups is not None and not isinstance(model_groups, list):
        return []
    if not isinstance(integrations, Mapping):
        return []
    raw_channels = integrations.get("channels")
    if not isinstance(raw_channels, Mapping):
        return []
    from rasa.mantle.config.channels import (
        _get_voice_channel_class,
        parse_channels,
        resolve_voice_channel_speech,
    )

    try:
        parsed = parse_channels(raw_channels)
    except RasaException:
        return []

    groups = (
        [entry for entry in model_groups if isinstance(entry, dict)]
        if (isinstance(model_groups, list))
        else []
    )
    voice_settings = agent_voice_settings(project_root)
    findings: list[ValidationFinding] = []
    has_channel_speech_model = False
    for channel_name, channel_kwargs in parsed.items():
        channel_class = _get_voice_channel_class(channel_name)
        if channel_class is None:
            continue
        if channel_kwargs.get("speech_model") is not None:
            has_channel_speech_model = True
        try:
            resolved = resolve_voice_channel_speech(
                {channel_name: channel_kwargs},
                agent_voice_settings=voice_settings,
                model_groups=groups,
            )
            ignored_settings = _speech_model_ignored_cascaded_settings_finding(
                channel_name=channel_name,
                channel_kwargs=channel_kwargs,
                voice_settings=voice_settings,
                default_speech_config=getattr(
                    channel_class, "DEFAULT_SPEECH_CONFIG", None
                ),
                resolved_channel=resolved[channel_name],
            )
            if ignored_settings is not None:
                findings.append(ignored_settings)
        except (InvalidConfigException, RasaException) as error:
            findings.append(
                ValidationFinding(
                    code=_INVALID_SPEECH_MODEL_GROUP_CODE,
                    message=(
                        f"Channel '{channel_name}' in "
                        f"'{MANTLE_INTEGRATIONS_FILE}': {error}"
                    ),
                )
            )
    if has_channel_speech_model:
        findings.append(
            _speech_model_beta_finding(
                f"'speech_model' in '{MANTLE_INTEGRATIONS_FILE}'"
            )
        )
    return findings


def _speech_model_ignored_cascaded_settings_finding(
    *,
    channel_name: str,
    channel_kwargs: Mapping[str, Any],
    voice_settings: VoiceSettingsConfig | None,
    default_speech_config: Any,
    resolved_channel: Mapping[str, Any],
) -> ValidationFinding | None:
    """Warn when speech-model mode suppresses effective ASR or TTS settings."""
    if not any(
        resolved_channel.get(key) is not None for key in SPEECH_MODEL_CREDENTIAL_KEYS
    ):
        return None

    ignored_settings: list[str] = []
    for side in ("asr", "tts"):
        if channel_kwargs.get(side) is not None:
            source = "channel configuration"
        elif voice_settings is not None and getattr(voice_settings, side):
            source = f"'voice.{side}' in '{MANTLE_AGENT_FILE}'"
        elif (
            isinstance(default_speech_config, Mapping)
            and default_speech_config.get(side) is not None
        ):
            source = "the channel's built-in default"
        else:
            continue
        ignored_settings.append(f"{side.upper()} from {source}")

    if not ignored_settings:
        return None

    return ValidationFinding(
        code=_SPEECH_MODEL_IGNORES_CASCADED_CODE,
        severity="warning",
        message=(
            f"Channel '{channel_name}' uses a speech model, so "
            f"{', '.join(ignored_settings)} will be ignored. To use cascaded speech "
            "here, remove any channel-level 'speech_model' and set channel-level "
            "'asr' and 'tts'."
        ),
        docs_url=f"{MANTLE_DOCS_BASE_URL}/reference/speech-models",
    )


def _speech_model_beta_finding(location: str) -> ValidationFinding:
    """Warn when a project configures the beta speech-model feature."""
    return ValidationFinding(
        code=_SPEECH_MODEL_BETA_CODE,
        severity="warning",
        message=(
            f"{location} enables speech models, a beta feature. Its behavior may "
            "change in future releases. It is not intended for production or "
            "processing sensitive or personal data."
        ),
        docs_url=f"{MANTLE_DOCS_BASE_URL}/reference/speech-models",
    )


def agent_voice_settings(project_root: Path) -> VoiceSettingsConfig | None:
    """Return validated top-level ``voice:`` settings, or ``None`` if invalid.

    A file that :func:`validate_agent` rejects contributes no channel defaults,
    so a channel that sets its own speech is still checked.
    """
    agent_path = project_root / MANTLE_AGENT_FILE
    if not agent_path.is_file():
        return None
    raw = read_yaml_file(agent_path, expand_env_vars=False, skip_cache=True)
    if not isinstance(raw, Mapping):
        return None
    try:
        agent_spec_from_config(raw)
        return voice_settings_from_agent_config(raw)
    except RasaValidationError:
        return None


def validate_integrations(project_root: Path) -> list[ValidationFinding]:
    """Check ``integrations.yml`` exists and its sections are valid.

    Dispatches to a per-section validator (currently ``knowledge_stores:``,
    ``model_groups:``, ``tracing:``, ``metrics:``, ``event_broker:``,
    ``timer_store:``, ``tracker_store:``, ``lock_store:``,
    ``secrets_manager:``, ``rasa_model_server:``, ``recordings:``, and
    ``mcp_servers:``). A leftover
    ``llm:`` section is rejected: the orchestrator names its group in
    ``agent.yml``. A top-level ``models:`` block is rejected too: that is the
    remote model server key from ``endpoints.yml``, and it must be
    ``rasa_model_server:``. Any other top-level key outside
    :class:`~rasa.mantle.config.authoring_documents.IntegrationsYmlDocument` is
    rejected, with the Mantle alternative named for CALM-only keys. Further
    sections (for example ``channels:``) get their own ``_validate_<section>``
    helper here as they gain authoring checks.
    """
    integrations_path = integrations_yaml_path(project_root)
    if not integrations_path.is_file():
        return [
            ValidationFinding(
                code="mantle.validation.config.missing_integrations",
                message=(
                    f"'{integrations_path}' is required for this Mantle project "
                    f"(project root: {project_root})."
                ),
            )
        ]

    raw = read_yaml_file(integrations_path, expand_env_vars=False, skip_cache=True)
    knowledge_stores = raw.get("knowledge_stores") if isinstance(raw, Mapping) else None
    model_groups = raw.get("model_groups") if isinstance(raw, Mapping) else None
    tracing_section = raw.get("tracing") if isinstance(raw, Mapping) else None
    metrics_section = raw.get("metrics") if isinstance(raw, Mapping) else None
    event_broker_section = raw.get("event_broker") if isinstance(raw, Mapping) else None
    timer_store_section = raw.get("timer_store") if isinstance(raw, Mapping) else None
    tracker_store_section = (
        raw.get("tracker_store") if isinstance(raw, Mapping) else None
    )
    lock_store_section = raw.get("lock_store") if isinstance(raw, Mapping) else None
    secrets_manager_section = (
        raw.get("secrets_manager") if isinstance(raw, Mapping) else None
    )
    rasa_model_server_section = (
        raw.get("rasa_model_server") if isinstance(raw, Mapping) else None
    )
    recordings_section = raw.get("recordings") if isinstance(raw, Mapping) else None
    mcp_servers = raw.get("mcp_servers") if isinstance(raw, Mapping) else None
    declared_group_ids = _declared_model_group_ids(model_groups)
    findings: list[ValidationFinding] = []
    if isinstance(raw, Mapping):
        findings.extend(_validate_top_level_keys(raw))
    if isinstance(raw, Mapping) and "llm" in raw:
        findings.append(
            ValidationFinding(
                code=_UNEXPECTED_LLM_CODE,
                message=LEFTOVER_LLM_SECTION_MESSAGE,
            )
        )
    if isinstance(raw, Mapping) and "models" in raw:
        findings.append(
            ValidationFinding(
                code=_INVALID_MODEL_SERVER_CODE,
                message=(
                    f"'{MANTLE_INTEGRATIONS_FILE}' must not contain a top-level "
                    "'models:' section. Move the remote model server to "
                    "'rasa_model_server:'. The 'models' list inside a model "
                    "group is unchanged."
                ),
            )
        )
    findings.extend(_validate_knowledge_stores_section(knowledge_stores, project_root))
    findings.extend(_validate_model_groups_section(model_groups))
    findings.extend(_validate_tracing_section(tracing_section))
    findings.extend(_validate_metrics_section(metrics_section))
    findings.extend(_validate_event_broker_section(event_broker_section))
    findings.extend(_validate_timer_store_section(timer_store_section))
    findings.extend(_validate_tracker_store_section(tracker_store_section))
    findings.extend(_validate_lock_store_section(lock_store_section))
    findings.extend(_validate_secrets_manager_section(secrets_manager_section))
    findings.extend(_validate_rasa_model_server_section(rasa_model_server_section))
    findings.extend(_validate_recordings_section(recordings_section))
    findings.extend(_validate_mcp_servers_section(mcp_servers))
    findings.extend(
        _validate_knowledge_store_embedding_references(
            knowledge_stores, declared_group_ids
        )
    )
    findings.extend(
        _validate_knowledge_store_llm_groups(
            knowledge_stores, model_groups, declared_group_ids
        )
    )
    findings.extend(_validate_resolved_channel_speech(project_root, raw, model_groups))
    return findings


def _validate_top_level_keys(raw: Mapping[Any, Any]) -> list[ValidationFinding]:
    """Reject top-level keys that ``integrations.yml`` does not accept.

    The allowed set comes from ``IntegrationsYmlDocument`` so this check, the
    published JSON Schema, and the authoring docs cannot drift apart. Findings
    name the key and the file only, never the value.
    """
    allowed = frozenset(IntegrationsYmlDocument.model_fields)
    findings: list[ValidationFinding] = []
    for key in raw:
        if key in allowed or key in _HANDLED_ELSEWHERE_KEYS:
            continue
        prefix = f"'{MANTLE_INTEGRATIONS_FILE}' must not contain a top-level '{key}:'"
        if key in _UNSUPPORTED_INTEGRATION_KEY_HINTS:
            hint = _UNSUPPORTED_INTEGRATION_KEY_HINTS[key]
            findings.append(
                ValidationFinding(
                    code=_UNSUPPORTED_INTEGRATION_KEY_CODE,
                    message=f"{prefix} section. {hint.message}",
                    docs_url=f"{MANTLE_DOCS_BASE_URL}{hint.docs_path}",
                )
            )
        else:
            findings.append(
                ValidationFinding(
                    code=_UNKNOWN_INTEGRATION_KEY_CODE,
                    message=(
                        f"'{MANTLE_INTEGRATIONS_FILE}' has an unknown top-level "
                        f"key '{key}'. Allowed keys: {', '.join(sorted(allowed))}."
                    ),
                    docs_url=f"{MANTLE_DOCS_BASE_URL}{_INTEGRATIONS_DOCS_PATH}",
                )
            )
    return findings


def _structural_group_id(entry: Any) -> str:
    """Return the id when the entry has the shape every model group shares.

    This does not parse the entry as an LLM client. A speech group uses the
    same id and ``models`` list and must not drop the id index.
    """
    if not isinstance(entry, Mapping):
        raise TypeError("must be a mapping.")
    group_id = entry.get(MODEL_GROUP_ID_CONFIG_KEY)
    if not isinstance(group_id, str) or not group_id.strip():
        raise ValueError("Model group id must be a non-empty string.")
    models = entry.get(MODELS_CONFIG_KEY)
    if not isinstance(models, list) or not models:
        raise ValueError(
            f"Missing required key '{MODELS_CONFIG_KEY}' in "
            f"'{MODEL_GROUPS_CONFIG_KEY}' config."
        )
    if any(not isinstance(model, Mapping) for model in models):
        raise TypeError("Each entry under 'models' must be a mapping.")
    return group_id.strip()


def _declared_model_group_ids(model_groups: Any) -> set[str] | None:
    """Return declared ids when every model-group entry has an id and models.

    A missing section is an empty id set so orchestrator and embeddings
    references fail authoring-time validation instead of skipping. A present
    non-list section returns ``None`` so only the section-shape finding is
    reported. ``None`` is also used when a list's entries lack an id or a
    ``models`` list of mappings — the section validator already reports those.
    Entries are not parsed as LLM clients, so a speech group keeps its id.
    """
    if model_groups is None:
        return set()
    if not isinstance(model_groups, list):
        return None

    ids: set[str] = set()
    for entry in model_groups:
        try:
            ids.add(_structural_group_id(entry))
        except (ValueError, TypeError):
            return None
    return ids


def _validate_named_model_group_exists(
    group_id: str,
    *,
    location: str,
    declared_group_ids: set[str] | None,
    hint: str = "",
) -> list[ValidationFinding]:
    """Report if ``group_id`` is blank or not a declared model group.

    Leading and trailing whitespace is ignored, matching
    :func:`rasa.mantle.config.model_group_lookup.resolve_named_model_group`.
    Callers that treat a blank name as "use the default" must skip this check.

    Args:
        group_id: Model group id from ``agent.yml``.
        location: Where the id was set, included in the finding message.
        declared_group_ids: Ids declared in ``integrations.yml``, or ``None``
            when the list could not be parsed (then nothing is reported here).
        hint: Optional sentence appended to the unknown-group message, for
            settings that have a built-in default the builder can fall back to.
    """
    stripped_id = group_id.strip()
    if not stripped_id:
        return [
            ValidationFinding(
                code="mantle.validation.config.unknown_model_group",
                message=f"{location} model group name is blank.",
            )
        ]
    if declared_group_ids is None or stripped_id in declared_group_ids:
        return []
    message = (
        f"{location} references model group '{stripped_id}', which is "
        f"not declared in '{MANTLE_INTEGRATIONS_FILE}'."
    )
    if hint:
        message = f"{message} {hint}"
    return [
        ValidationFinding(
            code="mantle.validation.config.unknown_model_group",
            message=message,
        )
    ]


def _import_custom_knowledge_store_class(type_name: str) -> type:
    """Import ``type_name`` and require a published ``KnowledgeStore`` subclass.

    Builtin short names are not passed here. Any failure to import the module
    or to satisfy the published contract becomes a ``ValueError``, so train
    reports an invalid store instead of crashing on the customer's exception.
    """
    from rasa.api.knowledge._factory import resolve_knowledge_store_class

    _import_knowledge_store_module(type_name)
    try:
        return resolve_knowledge_store_class(type_name)
    except Exception as error:
        # Lookup can run customer code (a module ``__getattr__``), so the message
        # is never shown. A TypeError is the contract check failing.
        detail = type(error).__name__
        if isinstance(error, TypeError):
            detail = f"{detail}: must be a subclass of KnowledgeStore"
        raise ValueError(
            f"Could not import knowledge store class '{type_name}' ({detail})."
        ) from error


def _import_knowledge_store_module(type_name: str) -> None:
    """Run the customer's module so a failure is reported without its message.

    The module is cached afterwards, so the resolver does not run it again and
    its own messages, which hold no customer text, can be shown in full.

    Raises:
        ValueError: When the module raises while importing. The message names
            the exception type and, for a missing module, the module name.
    """
    module_name = type_name.rpartition(".")[0]
    if not module_name:
        return
    try:
        importlib.import_module(module_name)
    # ``SystemExit`` is not an ``Exception``: a top-level ``sys.exit()`` in the
    # module would otherwise stop the validating process.
    except (Exception, SystemExit) as error:
        # A customer module can raise with a secret in the message, and the
        # finding is printed by train and CI.
        error_type = type(error).__name__
        structlogger.error(
            "mantle.knowledge_store.import_failed",
            store_type=type_name,
            error_type=error_type,
        )
        detail = error_type
        if isinstance(error, ModuleNotFoundError) and error.name:
            detail = f"{error_type}: no module named '{error.name}'"
        raise ValueError(
            f"Could not import knowledge store class '{type_name}' ({detail})."
        ) from error


def _custom_knowledge_store_findings(
    type_name: str, index: int
) -> list[ValidationFinding]:
    """Import a custom store class once and require a ``KnowledgeStore`` subclass."""
    try:
        _import_custom_knowledge_store_class(type_name)
    except ValueError as error:
        return [
            ValidationFinding(
                code="mantle.validation.config.invalid_knowledge_store",
                message=(
                    f"Knowledge store at index {index} in "
                    f"'{MANTLE_INTEGRATIONS_FILE}' is invalid: "
                    f"{str(error).rstrip('.')}."
                ),
            )
        ]
    return []


def _validate_knowledge_store_embedding_references(
    knowledge_stores: Any,
    declared_group_ids: set[str] | None,
) -> list[ValidationFinding]:
    """Require each knowledge-store embeddings id to name a declared group."""
    if not isinstance(knowledge_stores, list):
        return []
    findings: list[ValidationFinding] = []
    for index, entry in enumerate(knowledge_stores):
        try:
            store = KnowledgeStoreConfig.model_validate(entry)
        except (PydanticValidationError, TypeError, ValueError):
            continue
        findings.extend(
            _validate_named_model_group_exists(
                store.embeddings,
                location=(
                    f"'knowledge_stores[{index}].embeddings' in "
                    f"'{MANTLE_INTEGRATIONS_FILE}'"
                ),
                declared_group_ids=declared_group_ids,
            )
        )
    return findings


def _validate_knowledge_store_llm_groups(
    knowledge_stores: Any,
    model_groups: Any,
    declared_group_ids: set[str] | None,
) -> list[ValidationFinding]:
    """Parse each knowledge-store embeddings group as an LLM client."""
    if not isinstance(knowledge_stores, list):
        return []
    findings: list[ValidationFinding] = []
    for index, entry in enumerate(knowledge_stores):
        try:
            store = KnowledgeStoreConfig.model_validate(entry)
        except (PydanticValidationError, TypeError, ValueError):
            continue
        findings.extend(
            _validate_llm_model_group_reference(
                store.embeddings,
                model_groups,
                declared_group_ids=declared_group_ids,
                location=(
                    f"'knowledge_stores[{index}].embeddings' in "
                    f"'{MANTLE_INTEGRATIONS_FILE}'"
                ),
            )
        )
    return findings


def _validate_llm_model_group_reference(
    group_id: str,
    model_groups: Any,
    *,
    declared_group_ids: set[str] | None,
    location: str,
) -> list[ValidationFinding]:
    """Parse a declared group as an LLM client when a reference names it.

    Unknown ids are reported separately. A group that resolves as ASR or TTS
    is rejected here: a speech group is not an LLM client, even when its
    ``provider`` and ``model`` would otherwise parse as one.
    """
    stripped_id = group_id.strip()
    if declared_group_ids is None or stripped_id not in declared_group_ids:
        return []
    try:
        entry = _model_group_entry(stripped_id, model_groups)
    except InvalidConfigException as error:
        return [
            ValidationFinding(
                code="mantle.validation.config.invalid_model_group",
                message=f"{location}: {error}",
            )
        ]
    if entry is None:
        return []
    speech_rejection = _speech_group_as_llm_finding(stripped_id, entry, location)
    if speech_rejection is not None:
        return [speech_rejection]
    try:
        ModelGroupConfig.from_dict(entry)
    except (ValueError, TypeError, KeyError, AttributeError) as error:
        return [
            ValidationFinding(
                code="mantle.validation.config.invalid_model_group",
                message=(
                    f"{location} model group '{stripped_id}' is not a valid "
                    f"LLM model group: {error}"
                ),
            )
        ]
    return _unused_model_warning(entry, stripped_id)


def _speech_group_as_llm_finding(
    group_id: str,
    entry: Mapping[str, Any],
    location: str,
) -> ValidationFinding | None:
    """Reject a speech group named where an LLM client is required."""
    from rasa.mantle.config.speech_model_group import speech_slot_for_model_group

    if speech_slot_for_model_group(group_id, [dict(entry)]) is None:
        return None
    return ValidationFinding(
        code="mantle.validation.config.invalid_model_group",
        message=(
            f"{location} model group '{group_id}' is a speech model group "
            "and cannot be used as an LLM."
        ),
    )


def _model_group_entry(group_id: str, model_groups: Any) -> dict[str, Any] | None:
    """Return the one group with this id.

    A missing list has no groups. Non-mapping entries are skipped; the section
    validator already reports those.

    Raises:
        InvalidConfigException: When the id is blank, unknown, or declared
            more than once. The message does not include secret values.
    """
    if not isinstance(model_groups, list):
        return None
    groups = [dict(entry) for entry in model_groups if isinstance(entry, Mapping)]
    return resolve_named_model_group(group_id, groups, part="model group")


def _unused_model_warning(
    entry: Mapping[str, Any], group_id: str
) -> list[ValidationFinding]:
    """Warn when an LLM group lists extra models and has no router."""
    models = entry.get(MODELS_CONFIG_KEY)
    if isinstance(models, list) and len(models) > 1 and ROUTER_CONFIG_KEY not in entry:
        return [
            ValidationFinding(
                code="mantle.validation.config.unused_model_group_models",
                message=(
                    f"Model group '{group_id}' in '{MANTLE_INTEGRATIONS_FILE}' "
                    f"lists more than one model but has no '{ROUTER_CONFIG_KEY}'. "
                    "Only the first model is used; extra entries are ignored."
                ),
                severity="warning",
            )
        ]
    return []


def _validate_knowledge_stores_section(
    knowledge_stores: Any,
    project_root: Path,
) -> list[ValidationFinding]:
    """Validate the optional ``knowledge_stores:`` section of ``integrations.yml``.

    Each entry is parsed with
    :class:`~rasa.mantle.config.integrations.KnowledgeStoreConfig` so the
    validator and the runtime agree on the required shape, and store ``id``s
    must be unique so a retrieval hook can address a store unambiguously. The
    id ``references`` is reserved for the local index. A
    literal ``api_key``, ``token``, ``password``, or a URL with embedded
    credentials is a warning: train still succeeds. A missing section is
    valid (knowledge stores are optional).
    """
    if knowledge_stores is None:
        return []
    if not isinstance(knowledge_stores, list):
        return [
            ValidationFinding(
                code="mantle.validation.config.invalid_knowledge_store",
                message=(
                    f"The 'knowledge_stores:' section of '{MANTLE_INTEGRATIONS_FILE}' "
                    "must be a list of store definitions."
                ),
            )
        ]

    from rasa.mantle.config.knowledge_stores import REFERENCES_STORE_ID

    findings: list[ValidationFinding] = []
    seen_ids: set[str] = set()
    with isolated_project_imports(project_root):
        for index, entry in enumerate(knowledge_stores):
            try:
                store = KnowledgeStoreConfig.model_validate(entry)
            except PydanticValidationError as error:
                problems = format_validation_error(error, "knowledge_stores")
                findings.append(
                    ValidationFinding(
                        code="mantle.validation.config.invalid_knowledge_store",
                        message=(
                            f"Knowledge store at index {index} in "
                            f"'{MANTLE_INTEGRATIONS_FILE}' is invalid: {problems}."
                        ),
                    )
                )
                continue
            if store.id == REFERENCES_STORE_ID:
                findings.append(
                    ValidationFinding(
                        code="mantle.validation.config.invalid_knowledge_store",
                        message=(
                            f"Knowledge store id '{store.id}' in "
                            f"'{MANTLE_INTEGRATIONS_FILE}' is reserved for the "
                            "local references index."
                        ),
                    )
                )
                continue
            if store.id in seen_ids:
                findings.append(
                    ValidationFinding(
                        code="mantle.validation.config.duplicate_knowledge_store_id",
                        message=(
                            f"Duplicate knowledge store id '{store.id}' in "
                            f"'{MANTLE_INTEGRATIONS_FILE}'; ids must be unique."
                        ),
                    )
                )
            seen_ids.add(store.id)
            if store.is_custom_class:
                findings.extend(_custom_knowledge_store_findings(store.type, index))
            findings.extend(
                _literal_secret_warnings(
                    store.params,
                    f"knowledge_stores[{index}]",
                    extra_secret_fields=frozenset({"api_key"}),
                )
            )
    return findings


def _validate_model_groups_section(model_groups: Any) -> list[ValidationFinding]:
    """Validate the optional ``model_groups:`` section of ``integrations.yml``.

    Every entry needs an id and a ``models`` list of mappings. Group ids must
    be unique. Credential checks use the shared model-group rules. Whether a
    group is a valid LLM client is checked only where ``agent.yml`` or a
    knowledge store names that id. A missing section is valid.
    """
    if model_groups is None:
        return []
    if not isinstance(model_groups, list):
        return [
            ValidationFinding(
                code="mantle.validation.config.invalid_model_group",
                message=(
                    f"The 'model_groups:' section of '{MANTLE_INTEGRATIONS_FILE}' "
                    "must be a list of model-group definitions."
                ),
            )
        ]

    findings: list[ValidationFinding] = []
    seen_ids: set[str] = set()
    for index, entry in enumerate(model_groups):
        if not isinstance(entry, dict):
            findings.append(
                ValidationFinding(
                    code="mantle.validation.config.invalid_model_group",
                    message=(
                        f"Model group at index {index} in "
                        f"'{MANTLE_INTEGRATIONS_FILE}' must be a mapping."
                    ),
                )
            )
            continue
        try:
            group_id = _structural_group_id(entry)
        except (ValueError, TypeError) as error:
            findings.append(
                ValidationFinding(
                    code="mantle.validation.config.invalid_model_group",
                    message=(
                        f"Model group at index {index} in "
                        f"'{MANTLE_INTEGRATIONS_FILE}' is invalid: {error}"
                    ),
                )
            )
            continue
        findings.extend(_validate_model_group_credentials(entry, index))
        if group_id in seen_ids:
            findings.append(
                ValidationFinding(
                    code="mantle.validation.config.duplicate_model_group_id",
                    message=(
                        f"Duplicate model group id '{group_id}' in "
                        f"'{MANTLE_INTEGRATIONS_FILE}'; ids must be unique."
                    ),
                )
            )
        seen_ids.add(group_id)
    return findings


def _validate_model_group_credentials(
    model_group: dict[str, Any], index: int
) -> list[ValidationFinding]:
    """Validate model credentials with the shared CALM model-group rules."""
    models = model_group.get("models")
    if not isinstance(models, list):
        return []

    try:
        validate_model_group_credentials([model_group])
    except RasaValidationError as error:
        return [
            ValidationFinding(
                code=_INVALID_MODEL_GROUP_CREDENTIALS_CODE,
                message=(
                    f"Model group at index {index} in "
                    f"'{MANTLE_INTEGRATIONS_FILE}' has invalid credentials: "
                    f"{error.info or error}"
                ),
            )
        ]
    return []


def _validate_tracing_section(tracing_section: Any) -> list[ValidationFinding]:
    """Validate the optional ``tracing:`` section of ``integrations.yml``.

    Reuses :func:`~rasa.mantle.config.tracing.parse_tracing` for shape and
    type checks, including the one-Langfuse / one-backend rule for a list.
    A Langfuse entry also runs
    :func:`~rasa.tracing.langfuse_config.validate_langfuse_config_mapping` for
    ``${VAR}`` key syntax and the optional environment name — the same rules
    the runtime apply path enforces. OTLP and Jaeger stop at the schema check.
    A missing section is valid (tracing is optional).
    """
    if tracing_section is None:
        return []
    if not isinstance(tracing_section, (Mapping, list)):
        return [
            ValidationFinding(
                code=_INVALID_TRACING_CODE,
                message=(
                    f"The 'tracing:' section of '{MANTLE_INTEGRATIONS_FILE}' must "
                    "be a mapping or a list."
                ),
            )
        ]

    try:
        settings = parse_tracing(tracing_section)
    except RasaException as error:
        return [
            ValidationFinding(
                code=_INVALID_TRACING_CODE,
                message=str(error),
            )
        ]

    if settings.langfuse is None:
        return []

    try:
        validate_langfuse_config_mapping(settings.langfuse.as_config_dict())
    except InvalidLangfuseConfigException as error:
        return [
            ValidationFinding(
                code=_INVALID_TRACING_CODE,
                message=(
                    f"The 'tracing:' section of '{MANTLE_INTEGRATIONS_FILE}' is "
                    f"invalid: {error}"
                ),
            )
        ]
    return []


def _validate_metrics_section(metrics_section: Any) -> list[ValidationFinding]:
    """Validate the optional ``metrics:`` section of ``integrations.yml``.

    Reuses :func:`~rasa.mantle.config.tracing.parse_metrics`. A missing section
    is valid (metrics are optional and independent of tracing).
    """
    if metrics_section is None:
        return []
    if not isinstance(metrics_section, Mapping):
        return [
            ValidationFinding(
                code=_INVALID_METRICS_CODE,
                message=(
                    f"The 'metrics:' section of '{MANTLE_INTEGRATIONS_FILE}' must "
                    "be a mapping."
                ),
            )
        ]

    try:
        parse_metrics(metrics_section)
    except RasaException as error:
        return [
            ValidationFinding(
                code=_INVALID_METRICS_CODE,
                message=str(error),
            )
        ]
    return []


def _validate_event_broker_section(
    event_broker_section: Any,
) -> list[ValidationFinding]:
    """Validate the optional ``event_broker:`` section of ``integrations.yml``.

    Reuses :func:`~rasa.mantle.config.runtime_endpoints.parse_event_broker`
    so the authoring check and the runtime loader agree on the accepted
    shape. A missing section is valid (an event broker is optional).
    """
    if event_broker_section is None:
        return []
    if not isinstance(event_broker_section, Mapping):
        return [
            ValidationFinding(
                code=_INVALID_EVENT_BROKER_CODE,
                message=(
                    f"The 'event_broker:' section of '{MANTLE_INTEGRATIONS_FILE}' "
                    "must be a mapping."
                ),
            )
        ]

    type_warning = _type_env_placeholder_warning(event_broker_section, "event_broker")
    if type_warning:
        return type_warning

    try:
        parse_event_broker(event_broker_section)
    except RasaException as error:
        return [
            ValidationFinding(
                code=_INVALID_EVENT_BROKER_CODE,
                message=str(error),
            )
        ]
    return []


def _validate_timer_store_section(
    timer_store_section: Any,
) -> list[ValidationFinding]:
    """Validate the optional ``timer_store:`` section of ``integrations.yml``.

    Reuses :func:`~rasa.mantle.config.runtime_endpoints.parse_timer_store`
    so the authoring check and the runtime loader agree on the accepted
    shape, including the Redis config. ``${VAR}`` placeholders are not
    expanded here, so a typed Redis field such as ``port: ${REDIS_PORT}`` is
    not type-checked until startup. A missing section is valid and keeps the
    in-memory timer manager.
    """
    if timer_store_section is None:
        return []
    if not isinstance(timer_store_section, Mapping):
        return [
            ValidationFinding(
                code=_INVALID_TIMER_STORE_CODE,
                message=(
                    f"The 'timer_store:' section of '{MANTLE_INTEGRATIONS_FILE}' "
                    "must be a mapping."
                ),
            )
        ]

    type_warning = _type_env_placeholder_warning(timer_store_section, "timer_store")
    if type_warning:
        return type_warning

    try:
        parse_timer_store(
            _timer_store_section_for_train_validation(timer_store_section)
        )
    except RasaException as error:
        return [
            ValidationFinding(
                code=_INVALID_TIMER_STORE_CODE,
                message=str(error),
            )
        ]
    return []


def _timer_store_section_for_train_validation(
    section: Mapping[str, Any],
) -> dict[str, Any]:
    """Drop typed Redis placeholders without treating ``type`` as Redis-only.

    Train validation strips placeholders that
    :class:`~rasa.core.timer_stores.redis_timer_store.RedisSessionTimerStoreConfig`
    would reject (``port``, ``db``, …). That model's ``type`` is
    ``Literal["redis"]``, so ``type: ${TIMER_STORE}`` would also be stripped
    and then look like an omitted type (in-memory). A placeholder in ``type``
    is reported as a warning before this helper runs. Store selection belongs
    to :class:`~rasa.mantle.config.runtime_endpoints.TimerStoreSettings`, so
    ``type`` is always kept when it is a string constant.
    """
    # Imported lazily: the Redis client is unused for in-memory and custom stores.
    from rasa.core.timer_stores.redis_timer_store import RedisSessionTimerStoreConfig

    stripped = _without_typed_env_placeholders(section, RedisSessionTimerStoreConfig)
    if "type" in section:
        stripped["type"] = section["type"]
    return stripped


def _validate_tracker_store_section(
    tracker_store_section: Any,
) -> list[ValidationFinding]:
    """Validate the optional ``tracker_store:`` section of ``integrations.yml``.

    Reuses :func:`~rasa.mantle.config.runtime_endpoints.parse_tracker_store`
    so the authoring check and the runtime loader agree on the accepted
    shape. A missing section is valid and keeps the in-memory tracker store.
    A literal ``password``, ``token``, or URL with embedded credentials is a
    warning: train still succeeds.
    """
    if tracker_store_section is None:
        return []
    if not isinstance(tracker_store_section, Mapping):
        return [
            ValidationFinding(
                code=_INVALID_TRACKER_STORE_CODE,
                message=(
                    f"The 'tracker_store:' section of '{MANTLE_INTEGRATIONS_FILE}' "
                    "must be a mapping."
                ),
            )
        ]

    type_warning = _type_env_placeholder_warning(tracker_store_section, "tracker_store")
    if type_warning:
        return type_warning

    try:
        parse_tracker_store(tracker_store_section)
    except RasaException as error:
        return [
            ValidationFinding(
                code=_INVALID_TRACKER_STORE_CODE,
                message=str(error),
            )
        ]
    return _literal_secret_warnings(tracker_store_section, "tracker_store")


def _validate_lock_store_section(
    lock_store_section: Any,
) -> list[ValidationFinding]:
    """Validate the optional ``lock_store:`` section of ``integrations.yml``.

    Reuses :func:`~rasa.mantle.config.runtime_endpoints.parse_lock_store`
    so the authoring check and the runtime loader agree on the accepted
    shape, including the Redis config. ``${VAR}`` placeholders are not
    expanded here, so a typed Redis field such as ``port: ${REDIS_PORT}`` is
    not type-checked until startup. A missing section is valid and keeps the
    in-memory lock store. A literal ``password``, ``token``, or URL with
    embedded credentials is a warning: train still succeeds.
    """
    if lock_store_section is None:
        return []
    if not isinstance(lock_store_section, Mapping):
        return [
            ValidationFinding(
                code=_INVALID_LOCK_STORE_CODE,
                message=(
                    f"The 'lock_store:' section of '{MANTLE_INTEGRATIONS_FILE}' "
                    "must be a mapping."
                ),
            )
        ]

    type_warning = _type_env_placeholder_warning(lock_store_section, "lock_store")
    if type_warning:
        return type_warning

    try:
        parse_lock_store(_lock_store_section_for_train_validation(lock_store_section))
    except RasaException as error:
        return [
            ValidationFinding(
                code=_INVALID_LOCK_STORE_CODE,
                message=str(error),
            )
        ]
    return _literal_secret_warnings(lock_store_section, "lock_store")


def _validate_secrets_manager_section(
    secrets_manager_section: Any,
) -> list[ValidationFinding]:
    """Validate the optional ``secrets_manager:`` section of ``integrations.yml``.

    Reuses :func:`~rasa.mantle.config.runtime_endpoints.parse_secrets_manager`
    so the authoring check and the runtime loader agree on the accepted
    shape. A missing section is valid and leaves the ``VAULT_*`` environment
    path unchanged. A literal ``token`` or URL with embedded credentials is a
    warning: train still succeeds.
    """
    if secrets_manager_section is None:
        return []
    if not isinstance(secrets_manager_section, Mapping):
        return [
            ValidationFinding(
                code=_INVALID_SECRETS_MANAGER_CODE,
                message=(
                    f"The 'secrets_manager:' section of '{MANTLE_INTEGRATIONS_FILE}' "
                    "must be a mapping."
                ),
            )
        ]

    type_warning = _type_env_placeholder_warning(
        secrets_manager_section, "secrets_manager"
    )
    if type_warning:
        return type_warning

    try:
        parse_secrets_manager(secrets_manager_section)
    except RasaException as error:
        return [
            ValidationFinding(
                code=_INVALID_SECRETS_MANAGER_CODE,
                message=str(error),
            )
        ]
    return _literal_secret_warnings(secrets_manager_section, "secrets_manager")


def _validate_recordings_section(
    recordings_section: Any,
) -> list[ValidationFinding]:
    """Validate the optional ``recordings:`` section of ``integrations.yml``.

    Reuses :func:`~rasa.mantle.config.runtime_endpoints.parse_recordings` so
    the authoring check and the runtime loader agree on the accepted shape.
    ``${VAR}`` placeholders in typed fields such as ``enabled`` are not
    type-checked until startup. A missing section is valid and leaves
    recording off.
    """
    if recordings_section is None:
        return []
    if not isinstance(recordings_section, Mapping):
        return [
            ValidationFinding(
                code=_INVALID_RECORDINGS_CODE,
                message=(
                    f"The 'recordings:' section of '{MANTLE_INTEGRATIONS_FILE}' "
                    "must be a mapping."
                ),
            )
        ]

    try:
        parse_recordings(
            _without_typed_env_placeholders(recordings_section, RecordingConfig)
        )
    except RasaException as error:
        return [
            ValidationFinding(
                code=_INVALID_RECORDINGS_CODE,
                message=str(error),
            )
        ]
    return []


def _lock_store_section_for_train_validation(
    section: Mapping[str, Any],
) -> dict[str, Any]:
    """Drop typed Redis placeholders without treating ``type`` as Redis-only.

    Train validation strips placeholders that
    :class:`~rasa.core.lock_store.RedisLockStoreConfig` would reject
    (``port``, ``db``, …). ``type`` selects the store and is always kept when
    it is a string constant.
    """
    from rasa.core.lock_store import RedisLockStoreConfig

    stripped = _without_typed_env_placeholders(section, RedisLockStoreConfig)
    if "type" in section:
        stripped["type"] = section["type"]
    return stripped


def _literal_secret_warnings(
    section: Mapping[str, Any],
    section_name: str,
    *,
    extra_secret_fields: frozenset[str] = frozenset(),
) -> list[ValidationFinding]:
    """Warn when a secret field or a URL userinfo password is a literal.

    ``${VAR}`` placeholders and secrets-manager mappings are accepted without
    a warning. The finding names the key and never includes the value. Shared
    by the tracker store, the lock store, the secrets manager, and knowledge
    store connection settings. Dynamo access key id and secret access key are
    treated like a password. ``extra_secret_fields`` adds keys for one caller,
    such as ``api_key`` on a knowledge store.
    """
    secret_fields = _LITERAL_SECRET_FIELDS | extra_secret_fields
    findings: list[ValidationFinding] = []
    for key, value in section.items():
        if not isinstance(key, str):
            continue
        if key in secret_fields and _is_literal_secret(value):
            findings.append(
                _literal_secret_finding(
                    f"'{section_name}: {key}' in '{MANTLE_INTEGRATIONS_FILE}' "
                    "is a literal secret. Use a ${VAR} placeholder or a "
                    "secrets manager mapping ({source: secrets_manager.vault, "
                    "secret_key: ...})."
                )
            )
            continue
        if isinstance(value, str) and _url_embeds_literal_credentials(value):
            findings.append(
                _literal_secret_finding(
                    f"'{section_name}: {key}' in '{MANTLE_INTEGRATIONS_FILE}' "
                    "embeds credentials in a URL. Use a ${VAR} placeholder "
                    "instead of a user:password@ URL."
                )
            )
    return findings


def _is_literal_secret(value: Any) -> bool:
    """Test whether ``value`` is a secret written in the file itself."""
    if isinstance(value, Mapping):
        return False
    if not isinstance(value, str):
        return False
    return _ENV_PLACEHOLDER_PATTERN.search(value) is None


def _url_embeds_literal_credentials(value: str) -> bool:
    """Test whether ``value`` is a URL whose userinfo password is not ``${VAR}``."""
    match = _URL_USERINFO_PATTERN.search(value)
    if match is None:
        return False
    return _ENV_PLACEHOLDER_PATTERN.search(match.group(1)) is None


def _literal_secret_finding(message: str) -> ValidationFinding:
    """Build a non-blocking finding that does not repeat the secret value."""
    return ValidationFinding(
        code=_LITERAL_SECRET_CODE,
        severity="warning",
        message=message,
    )


def _type_env_placeholder_warning(
    section: Mapping[str, Any], section_name: str
) -> list[ValidationFinding]:
    """Warn when ``type`` is an environment variable instead of a constant.

    ``url`` and other connection fields may be ``${VAR}`` and are expanded at
    startup. ``type`` names a builtin or a class path; that choice is not a
    secret and is not expanded here.
    """
    type_value = section.get("type")
    if not isinstance(type_value, str) or not _ENV_PLACEHOLDER_PATTERN.search(
        type_value
    ):
        return []
    return [
        ValidationFinding(
            code=_TYPE_ENV_PLACEHOLDER_CODE,
            severity="warning",
            message=(
                f"'{section_name}: type' in '{MANTLE_INTEGRATIONS_FILE}' is "
                f"'{type_value}'. Environment variables in 'type' are not "
                "expanded; use a string constant. Some validation checks for "
                "this section were skipped because of this."
            ),
        )
    ]


def _validate_rasa_model_server_section(
    rasa_model_server_section: Any,
) -> list[ValidationFinding]:
    """Validate the optional ``rasa_model_server:`` section of ``integrations.yml``.

    This is the remote model server, not the ``models`` list inside a model
    group. Reuses :func:`~rasa.mantle.config.runtime_endpoints.parse_model_server`.
    ``${VAR}`` placeholders in typed fields such as ``wait_time_between_pulls``
    are not type-checked until startup. A missing section is valid (a local
    model or remote storage can be used instead).
    """
    if rasa_model_server_section is None:
        return []
    if not isinstance(rasa_model_server_section, Mapping):
        return [
            ValidationFinding(
                code=_INVALID_MODEL_SERVER_CODE,
                message=(
                    f"The 'rasa_model_server:' section of "
                    f"'{MANTLE_INTEGRATIONS_FILE}' must be a mapping with a 'url'. "
                    "This is the remote model server, not the 'models' list "
                    "inside a model group."
                ),
            )
        ]

    try:
        parse_model_server(
            _without_typed_env_placeholders(
                rasa_model_server_section, ModelServerSettings
            )
        )
    except RasaException as error:
        return [
            ValidationFinding(
                code=_INVALID_MODEL_SERVER_CODE,
                message=str(error),
            )
        ]
    return []


def _without_typed_env_placeholders(
    section: Mapping[str, Any], model: type[BaseModel]
) -> dict[str, Any]:
    """Drop ``${VAR}`` values whose field only accepts them once expanded.

    Train-time validation reads ``integrations.yml`` without expanding
    environment variables, so ``port: ${REDIS_PORT}`` is still the literal
    placeholder here, and an ``int`` field rejects it although startup accepts
    the expanded value. A placeholder is kept when ``model`` accepts it as is
    (string fields such as ``url``), so a required string field stays present.
    """
    return {
        key: value
        for key, value in section.items()
        if not _is_typed_env_placeholder(model, key, value)
    }


def _is_typed_env_placeholder(model: type[BaseModel], key: Any, value: Any) -> bool:
    """Test whether ``value`` is a placeholder that ``model.<key>`` rejects."""
    if not isinstance(value, str) or not _ENV_PLACEHOLDER_PATTERN.search(value):
        return False
    field = model.model_fields.get(key)
    if field is None:
        return False
    try:
        TypeAdapter(field.annotation).validate_python(value)
    except PydanticValidationError:
        return True
    return False


def _validate_mcp_servers_section(mcp_servers: Any) -> list[ValidationFinding]:
    """Validate the optional ``mcp_servers:`` section of ``integrations.yml``.

    Each entry is parsed with
    :class:`~rasa.mantle.config.integrations.MCPServerSpec` so train-time
    checks match the runtime loader shape (CALM list-of-named-records, auth
    folding, secret placeholders, optional ``meta_map`` / ``tool_timeout``).
    Server ``name``s must be unique. A missing section is valid (MCP servers
    are optional).
    """
    if mcp_servers is None:
        return []
    if not isinstance(mcp_servers, list):
        return [
            ValidationFinding(
                code=_INVALID_MCP_SERVER_CODE,
                message=(
                    f"The 'mcp_servers:' section of '{MANTLE_INTEGRATIONS_FILE}' "
                    "must be a list of server configurations."
                ),
            )
        ]

    findings: list[ValidationFinding] = []
    seen_names: set[str] = set()
    for index, entry in enumerate(mcp_servers):
        if not isinstance(entry, Mapping):
            findings.append(
                ValidationFinding(
                    code=_INVALID_MCP_SERVER_CODE,
                    message=(
                        f"MCP server at index {index} in "
                        f"'{MANTLE_INTEGRATIONS_FILE}' must be a mapping."
                    ),
                )
            )
            continue
        try:
            server = MCPServerSpec.model_validate(dict(entry))
        except PydanticValidationError as error:
            problems = format_validation_error(error, "mcp_servers")
            findings.append(
                ValidationFinding(
                    code=_INVALID_MCP_SERVER_CODE,
                    message=(
                        f"MCP server at index {index} in "
                        f"'{MANTLE_INTEGRATIONS_FILE}' is invalid: {problems}."
                    ),
                )
            )
            continue
        except RasaValidationError as error:
            findings.append(
                ValidationFinding(
                    code=_INVALID_MCP_SERVER_CODE,
                    message=(
                        f"MCP server at index {index} in "
                        f"'{MANTLE_INTEGRATIONS_FILE}' is invalid: {error}."
                    ),
                )
            )
            continue
        if server.name in seen_names:
            findings.append(
                ValidationFinding(
                    code="mantle.validation.config.duplicate_mcp_server_name",
                    message=(
                        f"Duplicate MCP server name '{server.name}' in "
                        f"'{MANTLE_INTEGRATIONS_FILE}'; names must be unique."
                    ),
                )
            )
        seen_names.add(server.name)
    return findings
