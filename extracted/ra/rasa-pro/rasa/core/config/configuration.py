from __future__ import annotations

import dataclasses
from pathlib import Path
from typing import Literal, Optional

import structlog

from rasa.cli.project_env import resolve_project_dir
from rasa.cli.validation.config_path_validation import get_validated_path
from rasa.core.available_agents import DEFAULT_AGENTS_CONFIG_FOLDER, AvailableAgents
from rasa.core.config.available_endpoints import AvailableEndpoints
from rasa.core.config.channel_loading import resolve_channels_config
from rasa.core.config.credentials import CredentialsConfig
from rasa.core.config.message_procesing_config import MessageProcessingConfig
from rasa.shared.constants import (
    DEFAULT_CONFIG_PATH,
    DEFAULT_CREDENTIALS_PATH,
    DEFAULT_ENDPOINTS_PATH,
)
from rasa.shared.engine_version import ModelPathArg, is_mantle_cli_context

logger = structlog.get_logger(__name__)


@dataclasses.dataclass
class ValidatedConfigPaths:
    credentials_path: Optional[Path] = None
    endpoints_path: Optional[Path] = None
    message_processing_config_path: Optional[Path] = None


@dataclasses.dataclass
class ConfigPath:
    target: Optional[Path] = None
    type: Literal["credentials", "endpoints", "config"] = "endpoints"
    alternative_targets: list[Path] = dataclasses.field(default_factory=list)
    default_path: str = ""

    @staticmethod
    def _validate(
        config_path: ConfigPath, can_be_missing: bool = True
    ) -> Optional[Path]:
        validated_path = get_validated_path(
            config_path.target,
            config_path.type,
            config_path.alternative_targets,
            can_be_missing,
        )

        if validated_path is None and can_be_missing:
            logger.debug(
                f"No {config_path.type} configuration file found. "
                f"Proceeding without {config_path.type} configuration."
            )

        if isinstance(validated_path, str):
            validated_path = Path(validated_path)

        return validated_path


@dataclasses.dataclass
class CredentialsConfigPath(ConfigPath):
    def __init__(self, target: Optional[Path] = None):
        super().__init__(
            target=target,
            type="credentials",
            alternative_targets=[Path(DEFAULT_CREDENTIALS_PATH)],
            default_path=DEFAULT_CREDENTIALS_PATH,
        )

    @staticmethod
    def validate(
        target_config_path: Optional[Path] = None, can_be_missing: bool = True
    ) -> Optional[Path]:
        config_path = CredentialsConfigPath(target=target_config_path)
        return ConfigPath._validate(config_path, can_be_missing)

    @staticmethod
    def default_file_path() -> Path:
        return Path(DEFAULT_CREDENTIALS_PATH)

    @staticmethod
    def at_path(
        root_path: Path,
    ) -> Path:
        return root_path / CredentialsConfigPath.default_file_path()


@dataclasses.dataclass
class EndpointsConfigPath(ConfigPath):
    def __init__(self, target: Optional[Path] = None):
        super().__init__(
            target=target,
            type="endpoints",
            alternative_targets=[Path(DEFAULT_ENDPOINTS_PATH)],
            default_path=DEFAULT_ENDPOINTS_PATH,
        )

    @staticmethod
    def validate(
        target_config_path: Optional[Path] = None, can_be_missing: bool = True
    ) -> Optional[Path]:
        config_path = EndpointsConfigPath(target=target_config_path)
        return ConfigPath._validate(config_path, can_be_missing)

    @staticmethod
    def default_file_path() -> Path:
        return Path(DEFAULT_ENDPOINTS_PATH)

    @staticmethod
    def at_path(
        root_path: Path,
    ) -> Path:
        return root_path / EndpointsConfigPath.default_file_path()


@dataclasses.dataclass
class MessageProcessingConfigPath(ConfigPath):
    def __init__(self, target: Optional[Path] = None):
        super().__init__(
            target=target,
            type="config",
            alternative_targets=[Path(DEFAULT_CONFIG_PATH)],
            default_path=DEFAULT_CONFIG_PATH,
        )

    @staticmethod
    def validate(
        target_config_path: Optional[Path] = None, can_be_missing: bool = True
    ) -> Optional[Path]:
        config_path = MessageProcessingConfigPath(target=target_config_path)
        return ConfigPath._validate(config_path, can_be_missing)

    @staticmethod
    def default_file_path() -> Path:
        return Path(DEFAULT_CONFIG_PATH)

    @staticmethod
    def at_path(
        root_path: Path,
    ) -> Path:
        return root_path / MessageProcessingConfigPath.default_file_path()


class Configuration:
    _instance: Optional[Configuration] = None

    def __init__(
        self,
        endpoints: AvailableEndpoints,
        available_agents: AvailableAgents,
        credentials: Optional[CredentialsConfig] = None,
        message_processing_config: Optional[MessageProcessingConfig] = None,
        integrations_file: Optional[Path] = None,
        integrations_explicitly_set: bool = False,
        integrations_project_root: Optional[Path] = None,
    ):
        self.credentials = credentials
        self.available_agents = available_agents
        self.endpoints = endpoints
        self.message_processing_config = message_processing_config
        self.integrations_file = integrations_file
        self.integrations_explicitly_set = integrations_explicitly_set
        self.integrations_project_root = integrations_project_root

    @classmethod
    def initialise_empty(cls) -> Configuration:
        if cls._instance is None:
            cls._instance = Configuration(
                credentials=None,
                endpoints=AvailableEndpoints(),
                available_agents=AvailableAgents(),
                message_processing_config=None,
            )
        return cls._instance

    @classmethod
    def set_integrations_file(
        cls,
        integrations_file: Optional[Path],
        *,
        explicitly_set: bool = False,
        project_root: Optional[Path] = None,
    ) -> None:
        """Record the integrations YAML path before later startup readers run.

        ``configure_commandline`` and Sanic workers need this before they load
        tracing, metrics, or channels. A later ``initialise_endpoints`` call
        replaces it when the CLI passes ``--integrations`` again.
        ``explicitly_set`` is true only when the operator passed the flag, so a
        missing default file stays a skip rather than an error. ``project_root``
        is the project this path was resolved for. Readers for a different
        project keep that project's own ``integrations.yml``.
        """
        if cls._instance is None:
            cls.initialise_empty()
        if cls._instance is not None:
            cls._instance.integrations_file = integrations_file
            cls._instance.integrations_explicitly_set = explicitly_set
            cls._instance.integrations_project_root = project_root

    @classmethod
    def initialise_endpoints(
        cls,
        endpoints_path: Optional[Path],
        project_root: Optional[Path] = None,
        model_path: ModelPathArg = None,
        integrations_path: Optional[Path] = None,
        integrations_explicitly_set: bool = False,
    ) -> Configuration:
        """Load endpoint settings for the project.

        A Mantle context (see
        :func:`~rasa.shared.engine_version.is_mantle_cli_context`) reads
        runtime endpoints from ``integrations.yml``. An ``endpoints.yml`` at
        the project root or an explicitly provided endpoints file is ignored
        with a warning. A missing project-root file is skipped and only the
        overlay runs. CALM keeps reading ``endpoints.yml``.

        Args:
            endpoints_path: The ``--endpoints`` value, resolved against the
                project root when relative. It may point to a missing default
                file.
            project_root: Directory holding ``integrations.yml``. Defaults to
                the project directory resolved from ``RASA_PROJECT_FOLDER`` or
                the working directory, where the CLI runs.
            model_path: Startup model archive, directory of archives, or
                ``None``. A Mantle archive beside ``integrations.yml`` and no
                skills directory selects the Mantle overlay.
            integrations_path: Optional ``--integrations`` override for Mantle.
            integrations_explicitly_set: Whether ``--integrations`` was passed.
        """
        logger.debug(
            "configuration.initialise_endpoints.start", endpoints_path=endpoints_path
        )

        root = project_root if project_root is not None else resolve_project_dir()
        mantle_layout = is_mantle_cli_context(project_root=root, model_path=model_path)
        cls._configure_integrations_file(
            project_root=root,
            mantle_layout=mantle_layout,
            integrations_path=integrations_path,
            integrations_explicitly_set=integrations_explicitly_set,
        )
        # A relative path is resolved against ``root``.
        # EndpointsConfigPath.validate falls back to an endpoints.yml in the
        # working directory, which can be a different project from ``root``.
        if mantle_layout:
            from rasa.mantle.config.runtime_endpoints import (
                warn_endpoints_file_ignored,
            )

            project_endpoints = root / DEFAULT_ENDPOINTS_PATH
            if project_endpoints.is_file():
                warn_endpoints_file_ignored()
            if endpoints_path is not None:
                candidate = Path(endpoints_path)
                if not candidate.is_absolute():
                    candidate = root / candidate
                if candidate != project_endpoints and candidate.is_file():
                    warn_endpoints_file_ignored()
        validated_endpoints_path = (
            None if mantle_layout else EndpointsConfigPath.validate(endpoints_path)
        )
        endpoints = (
            AvailableEndpoints.read_endpoints(validated_endpoints_path)
            if validated_endpoints_path
            else AvailableEndpoints()
        )
        if mantle_layout:
            # Imported lazily so v1 runs never pull in the Mantle package.
            from rasa.mantle.config.runtime_endpoints import (
                apply_integration_runtime_endpoints,
            )

            apply_integration_runtime_endpoints(endpoints, root)
        return cls._set_endpoints(endpoints)

    @classmethod
    def initialise_endpoints_from_object(
        cls, endpoints: AvailableEndpoints
    ) -> Configuration:
        """Initialise endpoint settings from an existing configuration object."""
        return cls._set_endpoints(endpoints)

    @classmethod
    def initialise_empty_endpoints(cls) -> Configuration:
        logger.debug("configuration.initialise_empty_endpoints.start")
        return cls._set_endpoints(AvailableEndpoints())

    @classmethod
    def initialise_message_processing(
        cls, message_processing_config_path: Path
    ) -> Configuration:
        logger.debug(
            "configuration.initialise_message_processing.start",
            message_processing_config_path=message_processing_config_path,
        )
        validated_message_processing_path = MessageProcessingConfigPath.validate(
            message_processing_config_path
        )
        message_processing_config = (
            MessageProcessingConfig.load_from_file(validated_message_processing_path)
            if validated_message_processing_path
            else None
        )
        if cls._instance is None:
            cls._instance = Configuration(
                message_processing_config=message_processing_config,
                credentials=None,
                endpoints=AvailableEndpoints(),
                available_agents=AvailableAgents(),
            )
        else:
            cls._instance.message_processing_config = message_processing_config
        return cls._instance

    @classmethod
    def initialise_credentials(
        cls,
        credentials_path: Optional[Path],
        model_path: ModelPathArg = None,
        project_root: Optional[Path] = None,
        integrations_path: Optional[Path] = None,
        integrations_explicitly_set: bool = False,
    ) -> Configuration:
        """Load channel configuration for this process.

        *model_path* is the startup ``--model`` archive. A Mantle archive next
        to ``integrations.yml``, with no skills directory, loads channels from
        that file. Otherwise the on-disk layout decides. The project directory
        is the same one :meth:`initialise_endpoints` uses, so channels and
        endpoints cannot disagree when ``RASA_PROJECT_FOLDER`` is set.

        Args:
            credentials_path: The raw ``--credentials`` value. Used only when
                the context is CALM.
            model_path: Startup model archive, directory of archives, or
                ``None``.
            project_root: Directory holding ``integrations.yml``. Defaults to
                the project directory resolved from ``RASA_PROJECT_FOLDER`` or
                the working directory, where the CLI runs.
            integrations_path: Optional ``--integrations`` override for Mantle.
            integrations_explicitly_set: Whether ``--integrations`` was passed.

        Returns:
            The process-wide :class:`Configuration`.
        """
        logger.debug(
            "configuration.initialise_credentials.start",
            credentials_path=credentials_path,
        )

        root = project_root if project_root is not None else resolve_project_dir()
        mantle_layout = is_mantle_cli_context(project_root=root, model_path=model_path)
        cls._configure_integrations_file(
            project_root=root,
            mantle_layout=mantle_layout,
            integrations_path=integrations_path,
            integrations_explicitly_set=integrations_explicitly_set,
        )
        credentials = resolve_channels_config(
            credentials_path,
            project_root=root,
            model_path=model_path,
        )
        if cls._instance is None:
            cls._instance = Configuration(
                credentials=credentials,
                endpoints=AvailableEndpoints(),
                available_agents=AvailableAgents(),
                message_processing_config=None,
            )
        else:
            cls._instance.credentials = credentials
        return cls._instance

    @classmethod
    def initialise_sub_agents(cls, sub_agents_path: Optional[Path]) -> Configuration:
        sub_agents_folder = (
            str(sub_agents_path)
            if sub_agents_path is not None
            else DEFAULT_AGENTS_CONFIG_FOLDER
        )
        logger.debug(
            "configuration.initialise_sub_agents.start",
            sub_agents_folder=sub_agents_folder,
        )
        available_agents = AvailableAgents.read_from_folder(sub_agents_folder)

        if cls._instance is None:
            cls._instance = Configuration(
                endpoints=AvailableEndpoints(),
                available_agents=available_agents,
                credentials=None,
                message_processing_config=None,
            )
        else:
            cls._instance.available_agents = available_agents
        return cls._instance

    @classmethod
    def get_instance(cls) -> Configuration:
        if cls._instance is None:
            raise Exception(
                "Configuration not initialized. "
                "Call appropriate 'initialise' methods to "
                "load the config when Rasa Pro starts: "
                "initialise_endpoints(), "
                "initialise_sub_agents(), "
                "initialise_credentials(), "
                "initialise_message_processing()"
            )
        return cls._instance

    @classmethod
    def _set_endpoints(cls, endpoints: AvailableEndpoints) -> Configuration:
        if cls._instance is None:
            cls._instance = Configuration(
                endpoints=endpoints,
                available_agents=AvailableAgents(),
                credentials=None,
                message_processing_config=None,
            )
        else:
            cls._instance.endpoints = endpoints
        return cls._instance

    @classmethod
    def _configure_integrations_file(
        cls,
        *,
        project_root: Path,
        mantle_layout: bool,
        integrations_path: Optional[Path],
        integrations_explicitly_set: bool,
    ) -> None:
        if not mantle_layout:
            return
        from rasa.mantle.config.integrations_file import resolve_integrations_file

        resolved = resolve_integrations_file(
            project_root,
            integrations_path,
            explicitly_set=integrations_explicitly_set,
        )
        if cls._instance is None:
            cls._instance = Configuration(
                endpoints=AvailableEndpoints(),
                available_agents=AvailableAgents(),
                credentials=None,
                message_processing_config=None,
                integrations_file=resolved,
                integrations_explicitly_set=integrations_explicitly_set,
                integrations_project_root=project_root,
            )
        else:
            cls._instance.integrations_file = resolved
            cls._instance.integrations_explicitly_set = integrations_explicitly_set
            cls._instance.integrations_project_root = project_root
