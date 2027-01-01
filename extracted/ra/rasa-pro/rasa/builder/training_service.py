"""Functions for training and loading Rasa models."""

import os
from pathlib import Path
from typing import Optional

import structlog
from sanic import Sanic

from rasa.builder.exceptions import AgentLoadError, TrainingError
from rasa.builder.models import TrainingInput
from rasa.builder.validation_service import validate_mantle_project
from rasa.core.actions.direct_custom_actions_executor import (
    DirectCustomActionExecutor,
)
from rasa.core.agent import Agent, load_agent
from rasa.core.channels.inspector import InspectorInputChannel
from rasa.core.config.configuration import Configuration
from rasa.exceptions import ValidationError as EngineValidationError
from rasa.mantle.agent_archive.snapshot import package_agent_archive
from rasa.model import get_latest_model
from rasa.model_training import TrainingResult, train
from rasa.shared.constants import DEFAULT_ENDPOINTS_PATH, DEFAULT_MANTLE_BUILDS_PATH
from rasa.shared.importers.importer import TrainingDataImporter
from rasa.shared.project_structure import (
    resolve_default_models_path,
    resolve_project_config_path,
)

structlogger = structlog.get_logger()


def update_agent(agent: Optional[Agent], app: Sanic) -> None:
    """Replace the running agent and refresh associated runtime state.

    Also re-registers custom action modules from the filesystem, since
    the builder process stays alive across retrains and would otherwise
    serve stale or deleted actions.

    Args:
        agent: The new agent instance, or `None` to clear it.
        app: The Sanic application whose context is being updated.
    """
    # Stop the retired agent's privacy manager background thread, unless we are
    # swapping in the same agent instance. This is the single chokepoint for every
    # agent swap (training, reload, shutdown via ``update_agent(None, app)``).
    previous_agent = getattr(app.ctx, "agent", None)
    if isinstance(previous_agent, Agent) and previous_agent is not agent:
        app.add_task(previous_agent.close())
        previous_agent.stop_privacy_manager()

    app.ctx.agent = agent
    if hasattr(app.ctx, "input_channel") and isinstance(
        app.ctx.input_channel, InspectorInputChannel
    ):
        app.ctx.input_channel.agent = agent

    # Re-register action modules from disk. Runs after the agent swap so a
    # failure here never prevents installing the new agent. If this fails
    # (e.g. syntax error in an action file), reset_action_registration
    # clears the registration flag and the next run() call retries.
    try:
        DirectCustomActionExecutor.reset_action_registration()
    except Exception as e:
        structlogger.warning(
            "training_service.update_agent.action_reset_failed",
            event_info="Action re-registration failed; will retry on next action call",
            error=str(e),
            exc_info=True,
        )


async def train_and_load_agent(input: TrainingInput, role: str, action: str) -> Agent:
    """Train a model and load an agent.

    Args:
        input: Training input with importer and endpoints file
        role: Role of the agent
        action: Action of the agent

    Returns:
        Loaded and ready agent

    Raises:
        TrainingError: If training fails
        AgentLoadError: If agent loading fails
    """
    try:
        # Train the model
        training_result = await _train_model(
            input.importer,
            input.endpoints_file,
            input.config_file,
            role=role,
            action=action,
        )

        # Load the agent
        agent_instance = await _load_agent(training_result.model, input.endpoints_file)

        # Verify agent is ready
        if not agent_instance.is_ready():
            raise AgentLoadError("Agent failed to load properly - model is not ready")

        structlogger.info("training.agent_ready", model_path=training_result.model)

        return agent_instance

    except (TrainingError, AgentLoadError):
        raise
    except BaseException as e:
        if isinstance(e, KeyboardInterrupt):
            raise
        if isinstance(e, SystemExit):
            raise TrainingError(f"SystemExit during training: {e}")
        if isinstance(e, Exception):
            raise TrainingError(f"Unexpected error during training: {e}")
        raise


async def package_and_load_mantle_agent(project_root: Path) -> Agent:
    """Package a Mantle (CALM v2) project and load the resulting agent.

    Mantle projects have no graph-training step: "training" packages the
    project's `agent.yml`, `integrations.yml`, and `skills/` tree into an
    agent build (see `rasa.mantle.agent_archive.snapshot.package_agent_archive`).

    Validation runs first via `validate_mantle_project` so a misconfigured
    project fails with structured findings rather than a stringified
    packaging exception; packaging itself then runs with `validate=False` to
    avoid validating the project twice.

    Args:
        project_root: Root directory of the Mantle project (contains
            `agent.yml`, `integrations.yml`, `skills/`).

    Returns:
        Loaded and ready agent.

    Raises:
        ValidationError: If project validation fails.
        TrainingError: If packaging fails.
        AgentLoadError: If agent loading fails.
    """
    validate_mantle_project(project_root)

    try:
        config_path = resolve_project_config_path(project_root=project_root)
    except EngineValidationError as e:
        raise TrainingError(f"Could not resolve Mantle project config: {e}")

    if not config_path:
        raise TrainingError(
            f"No Mantle agent configuration found under '{project_root}'"
        )

    try:
        structlogger.info("training.mantle.started", project_root=str(project_root))

        # Sub-agents are read the same way as for v1 training, so a Mantle
        # project's skills can call configured sub-agents when loaded.
        Configuration.initialise_sub_agents(sub_agents_path=None)

        packaging_result = package_agent_archive(
            config_path=config_path,
            output=str(project_root / DEFAULT_MANTLE_BUILDS_PATH),
            validate=False,
        )

        if not packaging_result or not packaging_result.model:
            raise TrainingError("Packaging completed but no model was produced")

        structlogger.info(
            "training.mantle.completed", model_path=packaging_result.model
        )

    except TrainingError:
        raise
    except Exception as e:
        raise TrainingError(f"Mantle packaging failed: {e}")

    endpoints_file = project_root / DEFAULT_ENDPOINTS_PATH
    agent_instance = await _load_agent(
        packaging_result.model, endpoints_file, project_root=project_root
    )

    if not agent_instance.is_ready():
        raise AgentLoadError("Agent failed to load properly - model is not ready")

    structlogger.info("training.mantle.agent_ready", model_path=packaging_result.model)

    return agent_instance


async def try_load_existing_agent(
    project_folder: str, model_file: Optional[Path] = None
) -> Optional[Agent]:
    """Try to load an existing agent from the project's agent build directory.

    That is ``builds/`` for a Mantle project and ``models/`` for a CALM project.

    Args:
        project_folder: Path to the project folder
        model_file: Path to the model file to load

    Returns:
        Loaded Agent instance if successful, None otherwise
    """
    models_dir = os.path.join(
        project_folder, resolve_default_models_path(project_folder)
    )

    if not os.path.exists(models_dir) or not os.path.isdir(models_dir):
        structlogger.debug("No models directory found", models_dir=models_dir)
        return None

    try:
        # Find the latest model in the models directory
        model_path_to_load = (
            str(model_file) if model_file else get_latest_model(models_dir)
        )

        if not model_path_to_load:
            structlogger.debug(
                "No models found in models directory", models_dir=models_dir
            )
            return None

        structlogger.info(
            "Found existing model, attempting to load", model_path=model_path_to_load
        )

        # Get available endpoints for agent loading
        available_endpoints = Configuration.initialise_endpoints(
            endpoints_path=Path(project_folder) / DEFAULT_ENDPOINTS_PATH,
            project_root=Path(project_folder),
        ).endpoints
        # Get available sub agents for agent loading
        _sub_agents = Configuration.initialise_sub_agents(
            sub_agents_path=None
        ).available_agents

        # Load the agent
        agent = await load_agent(
            model_path=model_path_to_load,
            endpoints=available_endpoints,
            sub_agents=_sub_agents,
        )

        if agent and agent.is_ready():
            structlogger.info(
                "Successfully loaded existing agent", model_path=model_path_to_load
            )
            return agent
        else:
            structlogger.warning(
                "Agent loaded but not ready", model_path=model_path_to_load
            )
            return None

    except Exception as e:
        structlogger.warning(
            "Failed to load existing agent",
            models_dir=models_dir,
            error=str(e),
            exc_info=True,
        )
        return None


async def _train_model(
    importer: TrainingDataImporter,
    endpoints_file: Path,
    config_file: Path,
    role: str,
    action: str,
) -> TrainingResult:
    """Train the Rasa model."""
    try:
        structlogger.info("training.started")

        # init sub agents using the default path
        Configuration.initialise_sub_agents(sub_agents_path=None)

        training_result = await train(
            domain="",
            config=str(config_file),
            endpoints=str(endpoints_file),
            training_files=None,
            file_importer=importer,
            role=role,
            action=action,
        )

        if not training_result or not training_result.model:
            raise TrainingError("Training completed but no model was produced")

        structlogger.info("training.completed", model_path=training_result.model)

        return training_result

    except Exception as e:
        raise TrainingError(f"Model training failed: {e}")


async def _load_agent(
    model_path: str, endpoints_file: Path, project_root: Optional[Path] = None
) -> Agent:
    """Load the trained agent.

    Args:
        model_path: Path to the agent build (or CALM model archive) to load.
        endpoints_file: Path to the project's `endpoints.yml`.
        project_root: Project root used to detect a Mantle layout and read its
            `integrations.yml`. Defaults to the resolved project directory.

    Returns:
        Loaded agent.

    Raises:
        AgentLoadError: If the endpoints or the agent cannot be loaded.
    """
    try:
        structlogger.info("training.loading_agent", model_path=model_path)

        available_endpoints = Configuration.initialise_endpoints(
            endpoints_path=endpoints_file, project_root=project_root
        ).endpoints
        _sub_agents = Configuration.get_instance().available_agents

        if available_endpoints is None:
            raise AgentLoadError("No endpoints available for agent loading")

        structlogger.debug(
            "training.loading_agent.cwd",
            cwd=os.getcwd(),
            model_path=model_path,
        )

        agent_instance = await load_agent(
            model_path=model_path,
            remote_storage=None,
            endpoints=available_endpoints,
            sub_agents=_sub_agents,
        )

        if agent_instance is None:
            raise AgentLoadError("Agent loading returned None")

        structlogger.info("training.agent_loaded", model_path=model_path)

        return agent_instance

    except AgentLoadError:
        raise
    except Exception as e:
        raise AgentLoadError(f"Failed to load agent: {e}")
