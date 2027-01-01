"""Functions for validating Rasa projects."""

import functools
import sys
import threading
import warnings
from contextlib import contextmanager
from pathlib import Path
from typing import (
    TYPE_CHECKING,
    Any,
    Callable,
    Dict,
    Generator,
    List,
    Mapping,
    Optional,
    ParamSpec,
    TypeVar,
)

import structlog

from rasa.builder import config
from rasa.builder.exceptions import ValidationError
from rasa.builder.logging_utils import capture_validation_logs
from rasa.cli.validation.bot_config import validate_files
from rasa.core.available_agents import DEFAULT_AGENTS_CONFIG_FOLDER
from rasa.mantle.config.channels import parse_channels, resolve_voice_channel_speech
from rasa.mantle.config.integrations_file import read_integrations_mapping
from rasa.mantle.config.validation import agent_voice_settings
from rasa.mantle.tools.inventory import ToolInventory, inspect_project_tools
from rasa.mantle.validation import collect_project_findings
from rasa.mantle.validation_finding import ValidationFinding
from rasa.model_manager.runner_service import has_inspector_channel_configured
from rasa.shared.exceptions import RasaException
from rasa.shared.importers.importer import TrainingDataImporter
from rasa.shared.project_structure import MANTLE_INTEGRATIONS_FILE

structlogger = structlog.get_logger()

if TYPE_CHECKING:
    from rasa.mantle.config.agent_spec import VoiceSettingsConfig

_P = ParamSpec("_P")
_R = TypeVar("_R")

# Validation touches process-wide state: the `sys.exit` patch, the
# `Configuration` singleton, and Mantle validation importing an agent's `lib`
# and `hooks` packages into `sys.modules` under those bare names. The builder's
# event loop and the MCP server thread both validate, for different agents, so
# every validation runs under this one lock.
_VALIDATION_LOCK = threading.Lock()


def _serialized(validate: Callable[_P, _R]) -> Callable[_P, _R]:
    """Run `validate` while holding the process-wide validation lock.

    The lock is held for the whole validation, so a caller on the event loop
    would block it while waiting. Such callers run validation in a worker
    thread (`asyncio.to_thread`).
    """

    @functools.wraps(validate)
    def locked(*args: _P.args, **kwargs: _P.kwargs) -> _R:
        with _VALIDATION_LOCK:
            return validate(*args, **kwargs)

    return locked


@contextmanager
def _mock_sys_exit() -> Generator[Dict[str, bool], Any, None]:
    """Context manager to prevent sys.exit from being called during validation."""
    was_sys_exit_called = {"value": False}

    def sys_exit_mock(code: int = 0) -> None:
        was_sys_exit_called["value"] = True

    original_exit = sys.exit
    sys.exit = sys_exit_mock  # type: ignore

    try:
        yield was_sys_exit_called
    finally:
        sys.exit = original_exit


def project_sub_agents_path(project_folder: Path) -> Optional[Path]:
    """Return the sub-agents folder of a project, or `None` if it has none.

    Rasa treats an explicitly given sub-agents folder that does not exist as a
    configuration error, while `None` means "use the default folder, if any".
    That default is relative to the working directory, which is not a project
    folder in the builder, so it only resolves to a folder by accident.

    Args:
        project_folder: Root folder of the project.

    Returns:
        The project's sub-agents folder if it exists, otherwise `None`.
    """
    sub_agents_path = project_folder / DEFAULT_AGENTS_CONFIG_FOLDER
    return sub_agents_path if sub_agents_path.is_dir() else None


@_serialized
def validate_project(
    importer: TrainingDataImporter,
    endpoints_path: Path,
    sub_agents_path: Optional[Path],
) -> None:
    """Validate a Rasa project.

    Runs under the process-wide validation lock, so concurrent validations of
    different projects are serialized.

    Args:
        importer: Training data importer with domain, flows, and config.
        endpoints_path: Path to project endpoints config. Validation reads
            endpoints from this file so endpoint-dependent checks (for example
            response rephrasing) run against the same runtime configuration
            used for training.
        sub_agents_path: The project's sub-agents folder, see
            `project_sub_agents_path`.

    Raises:
        ValidationError: If validation fails.
    """
    with capture_validation_logs() as captured_logs:
        try:
            with _mock_sys_exit() as exit_tracker:
                from rasa.core.config.configuration import Configuration

                # Always initialize endpoints explicitly for this validation run.
                # `initialise_empty()` does not reset an existing singleton.
                Configuration.initialise_endpoints(endpoints_path=endpoints_path)
                Configuration.initialise_sub_agents(sub_agents_path=sub_agents_path)

                validate_files(
                    fail_on_warnings=config.VALIDATION_FAIL_ON_WARNINGS,
                    max_history=config.VALIDATION_MAX_HISTORY,
                    importer=importer,
                    sub_agents=str(sub_agents_path) if sub_agents_path else None,
                )

                if exit_tracker["value"]:
                    error_logs = [
                        log for log in captured_logs if log.get("log_level") != "debug"
                    ]
                    structlogger.error(
                        "validation.failed.sys_exit",
                        error_logs=error_logs,
                    )
                    raise ValidationError(
                        "Validation failed with sys.exit", validation_logs=error_logs
                    )

                structlogger.info("validation.success")

        except ValidationError:
            raise

        except BaseException as e:
            if isinstance(e, KeyboardInterrupt):
                raise
            if isinstance(e, SystemExit):
                error_logs = [
                    log for log in captured_logs if log.get("log_level") != "debug"
                ]
                structlogger.error(
                    "validation.failed.sys_exit",
                    error_logs=error_logs,
                )
                raise ValidationError(
                    f"SystemExit during validation: {e}", validation_logs=error_logs
                )
            if isinstance(e, Exception):
                error_msg = f"Validation failed with exception: {e}"
                error_logs = [
                    log for log in captured_logs if log.get("log_level") != "debug"
                ]
                structlogger.error(
                    "validation.failed.exception",
                    error=str(e),
                    validation_logs=error_logs,
                )
                raise ValidationError(error_msg, validation_logs=error_logs)
            raise


def _finding_to_validation_log(finding: ValidationFinding) -> Dict[str, Any]:
    """Shape a Mantle finding as a ``validation_logs`` entry.

    The human-readable ``message`` is placed under the ``event`` key (the key
    consumers such as the copilot MCP validation tool surface as the
    LLM-visible message), while ``code`` and ``docs_url`` are carried as extra
    keys that flow into the ``details`` mapping there.

    Args:
        finding: The finding to convert.

    Returns:
        A dict shaped like the log entries produced by `capture_validation_logs`
        for the v1 validation path.
    """
    return {
        "log_level": finding.severity,
        "event": finding.message,
        "code": finding.code,
        "docs_url": finding.docs_url,
    }


VALIDATION_WARNINGS_TEXT = (
    "Validation passed with warnings. Fix each warning, and tell the user about "
    "any you leave:"
)


def format_validation_warnings(warnings: List[ValidationFinding]) -> str:
    """Return the text that lists the warnings of a validation that passed.

    Args:
        warnings: The warnings `validate_mantle_project` returned.

    Returns:
        An instruction to fix the warnings, then one line per warning.
    """
    lines = [f"- {warning.code}: {warning.message}" for warning in warnings]
    return "\n".join([VALIDATION_WARNINGS_TEXT, *lines])


@_serialized
def validate_mantle_project(project_root: Path) -> List[ValidationFinding]:
    """Validate a Mantle (CALM v2) project before packaging.

    Runs under the process-wide validation lock, so concurrent validations of
    different projects are serialized.

    Runs every authoring check via
    `rasa.mantle.validation.collect_project_findings`, which returns every
    finding instead of raising. Informational and warning findings are logged
    but never block packaging, mirroring Mantle's own `validate_project`
    semantics. Errors are logged and raised as a single `ValidationError`.

    Args:
        project_root: Directory containing the project's `agent.yml`,
            `integrations.yml`, and `skills/` tree.

    Returns:
        The warning-severity findings, which do not fail validation (info
        findings are logged and excluded).

    Raises:
        ValidationError: If one or more error-severity findings are found, or
            if collecting findings itself raises unexpectedly (e.g. malformed
            YAML).
    """
    try:
        findings = _collect_builder_findings(project_root)
    except Exception as e:
        error_msg = f"Mantle validation failed with exception: {e}"
        structlogger.error(
            "validation.mantle.failed.exception",
            error=str(e),
        )
        raise ValidationError(error_msg, validation_logs=[])

    errors: List[ValidationFinding] = [
        finding for finding in findings if finding.severity == "error"
    ]
    warnings: List[ValidationFinding] = [
        finding for finding in findings if finding.severity == "warning"
    ]
    infos: List[ValidationFinding] = [
        finding for finding in findings if finding.severity == "info"
    ]

    for finding in infos:
        structlogger.info(
            "validation.mantle.info",
            code=finding.code,
            event_info=finding.message,
            docs_url=finding.docs_url,
        )

    for finding in warnings:
        structlogger.warning(
            "validation.mantle.warning",
            code=finding.code,
            event_info=finding.message,
            docs_url=finding.docs_url,
        )

    if errors:
        for finding in errors:
            structlogger.error(
                "validation.mantle.error",
                code=finding.code,
                event_info=finding.message,
                docs_url=finding.docs_url,
            )
        validation_logs = [_finding_to_validation_log(finding) for finding in errors]
        raise ValidationError(
            f"Mantle project validation found {len(errors)} error(s)",
            validation_logs=validation_logs,
        )

    structlogger.info("validation.success")
    return warnings


@_serialized
def collect_mantle_findings(project_root: Path) -> List[ValidationFinding]:
    """Return every Mantle validation finding of a project, without raising.

    Runs under the process-wide validation lock, like `validate_mantle_project`.
    Validation may write a missing `agent.id` into `agent.yml`, so pass a copy
    of the project when the folder must stay untouched.

    Args:
        project_root: Directory containing the project's `agent.yml`.

    Returns:
        All errors, warnings, and informational findings; empty when there are
        none.
    """
    return _collect_builder_findings(project_root)


def _collect_builder_findings(project_root: Path) -> List[ValidationFinding]:
    """Return the Mantle findings plus the checks the builder's deploy needs.

    The model manager refuses to train an agent without the Inspector channel,
    which Mantle itself doesn't require. Reporting it here lets the Copilot fix
    the project before training instead of failing there.
    """
    findings = collect_project_findings(project_root)
    integrations_path = project_root / MANTLE_INTEGRATIONS_FILE
    # A missing file is already reported by Mantle's own validation.
    if integrations_path.is_file() and not has_inspector_channel_configured(
        str(project_root)
    ):
        findings.append(_MISSING_INSPECTOR_CHANNEL_FINDING)
    findings.extend(_inspector_voice_findings(project_root))
    return findings


_MISSING_INSPECTOR_CHANNEL_FINDING = ValidationFinding(
    code="builder.validation.missing_inspector_channel",
    message=(
        f"'{MANTLE_INTEGRATIONS_FILE}' must enable the `inspector` channel under "
        "`channels` (`channels: {inspector: {enabled: true}}`). The builder "
        "needs it to train and preview the agent, so keep it even when the "
        "agent uses no other integrations."
    ),
)


# Studio gives the Inspector its Deepgram endpoint, key and sample rate through
# env vars (DEEPGRAM_BASE_URL, DEEPGRAM_API_KEY, RASA_INSPECTOR_SAMPLE_RATE). A
# value written in the project wins over those, so voice stops working through
# the AI gateway or the user's own key. These checks keep the project on what
# Studio sets, while the voice and language stay free to change. They are
# warnings, so an imported project still trains and its text chat works.
_INSPECTOR_CHANNEL = "inspector"
# Providers that read Studio's Deepgram settings. Add a provider here once it
# works through the gateway.
_STUDIO_VOICE_PROVIDERS = ("deepgram", "deepgram_flux")
_STUDIO_DEEPGRAM_API_KEY = "${DEEPGRAM_API_KEY}"
_VOICE_CODE_PREFIX = "builder.validation.inspector_voice_"
# The Inspector switches to a speech-to-speech model for either key: Rasa
# renames `speech_model` to `speech_model_config` when it builds the channel.
_SPEECH_MODEL_KEYS = ("speech_model", "speech_model_config")
_VOICE_HINT = (
    "Studio sets this for voice in the Inspector. You can still change the "
    "voice and the language."
)
_VOICE_IMPACT = (
    "Until this is fixed, voice does not work in the Inspector in Studio. "
    "Text chat still works."
)


def _inspector_voice_findings(project_root: Path) -> List[ValidationFinding]:
    """Report Inspector voice settings that override what Studio sets.

    Checks the `channels.inspector` keys Studio sets itself, then the ASR and
    TTS the Inspector would use, resolved in Rasa's own order:
    `channels.inspector`, then `voice` in `agent.yml`, then the built-in
    Deepgram default. A config that does not read or resolve adds nothing
    here, because Mantle's own validation reports it.

    Args:
        project_root: Directory containing `integrations.yml` and `agent.yml`.

    Returns:
        One finding per setting Studio cannot support, empty when the
        Inspector channel is missing, disabled or unreadable.
    """
    integrations = _read_integrations(project_root)
    if integrations is None:
        return []
    inspector = _inspector_channel_config(integrations)
    if inspector is None:
        return []
    findings = _inspector_channel_findings(inspector)
    if any(key in inspector for key in _SPEECH_MODEL_KEYS):
        return findings
    voice_settings = _agent_voice_settings(project_root)
    if (
        voice_settings is not None
        and voice_settings.speech_model is not None
        and not any(key in inspector for key in ("asr", "tts"))
    ):
        findings.append(
            _voice_finding(
                "speech_model",
                "`voice.speech_model` in `agent.yml`",
                "Remove it. Studio uses its own Deepgram voice and cannot use a "
                "speech-to-speech model.",
            )
        )
        return findings
    findings.extend(_inspector_speech_findings(integrations, inspector, voice_settings))
    return findings


def _read_integrations(project_root: Path) -> Optional[Mapping[str, Any]]:
    """Return the raw `integrations.yml` mapping, or `None` when unusable."""
    try:
        return read_integrations_mapping(project_root, expand_env_vars=False)
    except RasaException as error:
        structlogger.debug(
            "builder.validation.inspector_voice.integrations_unreadable",
            error_type=type(error).__name__,
        )
        return None


def _inspector_channel_config(
    integrations: Mapping[str, Any],
) -> Optional[Dict[str, Any]]:
    """Return the enabled Inspector channel's settings, or `None`."""
    channels = integrations.get("channels")
    if not isinstance(channels, Mapping) or _INSPECTOR_CHANNEL not in channels:
        return None
    try:
        parsed = parse_channels({_INSPECTOR_CHANNEL: channels[_INSPECTOR_CHANNEL]})
    except RasaException:
        return None
    return parsed.get(_INSPECTOR_CHANNEL)


def _inspector_channel_findings(
    inspector: Mapping[str, Any],
) -> List[ValidationFinding]:
    """Report `channels.inspector` keys that replace what Studio sets."""
    speech_model_message = (
        "Remove it. A speech-to-speech model skips ASR and TTS, so it "
        "does not use the Deepgram voice Studio sets up."
    )
    checks = [("sample_rate", f"Remove it. {_VOICE_HINT}")] + [
        (key, speech_model_message) for key in _SPEECH_MODEL_KEYS
    ]
    return [
        _voice_finding(key, f"`channels.inspector.{key}`", message)
        for key, message in checks
        if key in inspector
    ]


def _inspector_speech_findings(
    integrations: Mapping[str, Any],
    inspector: Dict[str, Any],
    voice_settings: Optional["VoiceSettingsConfig"],
) -> List[ValidationFinding]:
    """Resolve the Inspector's ASR and TTS engines and check each one.

    Args:
        integrations: The raw `integrations.yml` mapping.
        inspector: The enabled Inspector channel's settings.
        voice_settings: Validated shared voice settings from `agent.yml`, if any.

    Returns:
        Findings for the resolved engines, empty when they do not resolve.
    """
    raw_groups = integrations.get("model_groups")
    groups = (
        [group for group in raw_groups if isinstance(group, dict)]
        if isinstance(raw_groups, list)
        else []
    )
    agent_asr = voice_settings.asr if voice_settings is not None else ""
    agent_tts = voice_settings.tts if voice_settings is not None else ""
    try:
        with warnings.catch_warnings():
            # Mantle's own validation already warns about a legacy mapping.
            warnings.simplefilter("ignore", FutureWarning)
            resolved = resolve_voice_channel_speech(
                {_INSPECTOR_CHANNEL: inspector},
                agent_voice_settings=voice_settings,
                model_groups=groups,
            )[_INSPECTOR_CHANNEL]
    except RasaException:
        return []

    agent_groups = {"asr": agent_asr, "tts": agent_tts}
    findings: List[ValidationFinding] = []
    for side in ("asr", "tts"):
        engine = resolved.get(side)
        if not isinstance(engine, Mapping):
            continue
        where = _speech_source(inspector.get(side), side, agent_groups[side])
        findings.extend(_speech_engine_findings(engine, side, where))
    return findings


def _agent_voice_settings(
    project_root: Path,
) -> Optional["VoiceSettingsConfig"]:
    """Return validated shared voice settings from `agent.yml`, if readable.

    Matches Mantle's channel check: a broken `agent.yml` contributes no ids,
    so speech set on the channel is still checked.
    """
    try:
        settings = agent_voice_settings(project_root)
    except RasaException as error:
        structlogger.debug(
            "builder.validation.inspector_voice.agent_unreadable",
            error_type=type(error).__name__,
        )
        return None
    return settings


def _speech_source(channel_value: Any, side: str, agent_group: str) -> str:
    """Name where the Inspector's `side` comes from, for a finding message."""
    if isinstance(channel_value, str) and channel_value.strip():
        return (
            f"model group '{channel_value.strip()}' " f"(`channels.inspector.{side}`)"
        )
    if isinstance(channel_value, Mapping):
        return f"`channels.inspector.{side}`"
    return f"model group '{agent_group.strip()}' (`voice.{side}` in agent.yml)"


def _speech_engine_findings(
    engine: Mapping[str, Any], side: str, where: str
) -> List[ValidationFinding]:
    """Check one resolved ASR or TTS engine config."""
    label = side.upper()
    findings: List[ValidationFinding] = []
    provider = str(engine.get("provider") or engine.get("name") or "").strip()
    if provider.lower() not in _STUDIO_VOICE_PROVIDERS:
        allowed = " or ".join(f"`{name}`" for name in _STUDIO_VOICE_PROVIDERS)
        findings.append(
            _voice_finding(
                "provider",
                where,
                f"Inspector {label} uses provider `{provider}`. Use {allowed}, "
                "the only voice providers Studio supports.",
            )
        )
    if "endpoint" in engine:
        findings.append(
            _voice_finding(
                "endpoint",
                where,
                f"Inspector {label} sets `endpoint`. Remove it. {_VOICE_HINT}",
            )
        )
    if "api_key" in engine and engine["api_key"] != _STUDIO_DEEPGRAM_API_KEY:
        findings.append(
            _voice_finding(
                "api_key",
                where,
                f"Inspector {label} sets `api_key`. Remove it, or set it to "
                f"`{_STUDIO_DEEPGRAM_API_KEY}`. {_VOICE_HINT}",
            )
        )
    return findings


def _voice_finding(key: str, where: str, message: str) -> ValidationFinding:
    """Return an Inspector voice warning for `key` set in `where`."""
    return ValidationFinding(
        code=f"{_VOICE_CODE_PREFIX}{key}",
        message=f"'{MANTLE_INTEGRATIONS_FILE}', {where}: {message} {_VOICE_IMPACT}",
        severity="warning",
    )


@_serialized
def inspect_tools(project_root: Path) -> ToolInventory:
    """Import the project's tool modules and report its tools and broken files.

    Importing tool modules puts the project root on `sys.path` and caches the
    agent's `lib` package in `sys.modules`, the same process-wide state Mantle
    validation touches, so it runs under the validation lock. Callers on the
    event loop run it in a worker thread (`asyncio.to_thread`).

    Args:
        project_root: Directory containing the project's `skills/` tree.

    Returns:
        The project's `@tool` functions and the tool files that fail to load.
    """
    return inspect_project_tools(project_root)
