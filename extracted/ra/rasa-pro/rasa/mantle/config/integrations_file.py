"""Resolve which ``integrations.yml`` file Mantle should read at runtime."""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any, Mapping, Optional, Sequence, Text, Union

import structlog

from rasa.exceptions import ValidationError
from rasa.shared.constants import (
    DEFAULT_INTEGRATIONS_PATH,
    LLM_CONFIG_KEY,
    MODELS_CONFIG_KEY,
)
from rasa.shared.project_structure import MANTLE_INTEGRATIONS_FILE
from rasa.shared.utils.yaml import read_yaml_file

structlogger = structlog.get_logger()

INTEGRATIONS_EXPLICITLY_SET = "integrations_explicitly_set"

# The CLI hook and endpoint/credential setup each resolve the same flag.
_logged_overrides: set[tuple[Path, Path]] = set()


class _RecordExplicitIntegrations(argparse.Action):
    """Store ``--integrations`` and record that the flag was present."""

    def __call__(
        self,
        parser: argparse.ArgumentParser,
        namespace: argparse.Namespace,
        values: Union[str, Sequence[Any], None],
        option_string: Optional[Text] = None,
    ) -> None:
        setattr(namespace, self.dest, values)
        setattr(namespace, INTEGRATIONS_EXPLICITLY_SET, True)


def add_integrations_param(
    parser: Union[argparse.ArgumentParser, argparse._ActionsContainer],
    help_text: Text,
) -> None:
    """Add ``--integrations`` for Mantle runtime configuration overrides."""
    parser.add_argument(
        "--integrations",
        action=_RecordExplicitIntegrations,
        default=DEFAULT_INTEGRATIONS_PATH,
        help=help_text,
    )


def resolve_integrations_file(
    project_root: Path,
    cli_path: Optional[Path],
    *,
    explicitly_set: bool,
) -> Path:
    """Return the integrations YAML path for a Mantle context.

    Args:
        project_root: Mantle project directory.
        cli_path: Raw ``--integrations`` value.
        explicitly_set: Whether ``--integrations`` was passed on the command line.

    Returns:
        The integrations file to read.

    Raises:
        ValidationError: When ``explicitly_set`` is true and the path is missing.
    """
    if explicitly_set:
        if cli_path is None:
            raise ValidationError(
                code="cli.integrations.path_missing",
                event_info="The integrations file path is required when "
                "'--integrations' is set.",
            )
        path = Path(cli_path)
        if not path.is_file():
            raise ValidationError(
                code="cli.integrations.path_missing",
                event_info=f"The integrations file '{path}' does not exist.",
            )
        _log_integrations_override(project_root, path)
        return path
    return Path(project_root) / MANTLE_INTEGRATIONS_FILE


def _log_integrations_override(project_root: Path, resolved: Path) -> None:
    """Log once when ``--integrations`` skips the project's own file."""
    project_file = Path(project_root) / MANTLE_INTEGRATIONS_FILE
    if not project_file.is_file() or _same_project_root(resolved, project_file):
        return
    key = (resolved.expanduser().resolve(), project_file.expanduser().resolve())
    if key in _logged_overrides:
        return
    _logged_overrides.add(key)
    structlogger.info(
        "mantle.integrations.override_in_use",
        event_info=(
            f"Using integrations file '{resolved}' from --integrations. "
            f"'{project_file}' is ignored."
        ),
    )


def _same_project_root(configured: Path, requested: Path) -> bool:
    return configured.expanduser().resolve() == requested.expanduser().resolve()


def read_integrations_mapping(
    project_root: Union[str, Path, None],
    *,
    use_configured_file: bool = False,
    expand_env_vars: bool = False,
) -> Mapping[str, Any] | None:
    """Return an ``integrations.yml`` mapping, or ``None`` when unusable.

    Snapshot and validate reads leave placeholders in place so a secret is
    not copied into a packaged model group. Channel loading expands
    ``${ENV}`` only inside ``channels:``, not in this whole-file read.

    Args:
        project_root: Directory expected to contain ``integrations.yml``.
            ``None`` uses the working directory.
        use_configured_file: When true, read the file recorded by
            ``--integrations`` when it was resolved for this project.
            Snapshot loads leave this false so they stay on
            ``<project_root>/integrations.yml``.
        expand_env_vars: When true, replace ``${ENV}`` placeholders while
            reading.

    Returns:
        The parsed mapping, or ``None`` when the file is missing or is not a
        mapping.

    Raises:
        ValidationError: When the mapping has a top-level key the authoring
            schema rejects.
    """
    root = Path(project_root) if project_root is not None else Path.cwd()
    if use_configured_file:
        integration_file = integrations_yaml_path(root)
    else:
        integration_file = root / MANTLE_INTEGRATIONS_FILE
    if not integration_file.is_file():
        return None
    raw = read_yaml_file(integration_file, expand_env_vars=expand_env_vars)
    if not isinstance(raw, Mapping):
        return None
    _reject_unknown_integration_keys(raw)
    return raw


def _reject_unknown_integration_keys(raw: Mapping[str, Any]) -> None:
    """Raise when the mapping has a top-level key the authoring schema rejects.

    ``llm`` and ``models`` already fail through their own checks. Rejecting
    them here would replace those messages.

    Raises:
        ValidationError: At least one key is outside
            ``IntegrationsYmlDocument`` and is not one of those two keys.
    """
    from rasa.mantle.config.authoring_documents import IntegrationsYmlDocument

    allowed = set(IntegrationsYmlDocument.model_fields) | {
        LLM_CONFIG_KEY,
        MODELS_CONFIG_KEY,
    }
    unknown = sorted(str(key) for key in raw if str(key) not in allowed)
    if not unknown:
        return
    listed = ", ".join(repr(key) for key in unknown)
    raise ValidationError(
        code="mantle.validation.config.unknown_integration_key",
        event_info=(
            f"'{MANTLE_INTEGRATIONS_FILE}' has unknown top-level key(s): {listed}."
        ),
    )


def integrations_yaml_path(project_root: Path) -> Path:
    """Return the effective integrations file for *project_root*.

    Uses the file on :class:`~rasa.core.config.configuration.Configuration`
    only when that singleton was resolved for this same project. Any other
    project, or an uninitialized configuration, reads
    ``<project_root>/integrations.yml``. Other lookup failures propagate.
    """
    from rasa.core.config.configuration import Configuration

    default = Path(project_root) / MANTLE_INTEGRATIONS_FILE
    instance = Configuration._instance
    if (
        instance is None
        or instance.integrations_file is None
        or instance.integrations_project_root is None
        or not _same_project_root(
            instance.integrations_project_root, Path(project_root)
        )
    ):
        return default
    return instance.integrations_file


def integrations_kwargs_from_namespace(args: argparse.Namespace) -> dict[str, Any]:
    """Build keyword arguments for :meth:`Configuration.initialise_endpoints`."""
    explicitly_set = getattr(args, INTEGRATIONS_EXPLICITLY_SET, False)
    raw = getattr(args, "integrations", None)
    return {
        "integrations_path": Path(raw) if raw is not None else None,
        "integrations_explicitly_set": explicitly_set,
    }
