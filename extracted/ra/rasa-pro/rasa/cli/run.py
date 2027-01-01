import argparse
import logging
import os
from typing import List, Text

from rasa.cli import SubParsersAction
from rasa.cli.arguments import run as arguments
from rasa.cli.arguments.default_arguments import SkipYamlValidation
from rasa.cli.project_env import resolve_project_dir
from rasa.core.config.configuration import (
    Configuration,
)
from rasa.entrypoint import run as rasa_run
from rasa.exceptions import ModelNotFound
from rasa.shared.constants import (
    DEFAULT_ACTIONS_PATH,
    DOCS_URL_MODEL_STORAGE,
)
from rasa.shared.core.domain import Domain
from rasa.shared.project_structure import (
    has_mantle_project_layout,
    resolve_default_models_path,
)
from rasa.shared.utils.cli import print_error

logger = logging.getLogger(__name__)


def add_subparser(
    subparsers: SubParsersAction, parents: List[argparse.ArgumentParser]
) -> None:
    """Add all run parsers.

    Args:
        subparsers: subparser we are going to attach to
        parents: Parent parsers, needed to ensure tree structure in argparse
    """
    run_parser = subparsers.add_parser(
        "run",
        parents=parents,
        conflict_handler="resolve",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
        help="Starts a Rasa server with your trained model.",
    )
    run_parser.set_defaults(func=run)

    run_subparsers = run_parser.add_subparsers()
    sdk_subparser = run_subparsers.add_parser(
        "actions",
        parents=parents,
        conflict_handler="resolve",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
        help="Runs the action server.",
    )
    sdk_subparser.set_defaults(func=run_actions)

    arguments.set_run_arguments(run_parser)
    arguments.set_run_action_arguments(sdk_subparser)


def run_actions(args: argparse.Namespace) -> None:
    import rasa_sdk.__main__ as sdk

    args.actions = args.actions or DEFAULT_ACTIONS_PATH

    sdk.main_from_args(args)


def _validate_model_path(model_path: Text, parameter: Text, default: Text) -> Text:
    if model_path is not None and not os.path.exists(model_path):
        raise ModelNotFound(
            f"The provided model path '{model_path}' could not be found. "
            "Provide an existing model path."
        )

    if model_path is None:
        logger.debug(
            f"Parameter '{parameter}' not set. "
            "Using default location '{default}' instead."
        )
        os.makedirs(default, exist_ok=True)
        model_path = default

    return model_path


def run(args: argparse.Namespace) -> None:
    """Entrypoint for `rasa run`.

    Args:
        args: The CLI arguments.
    """
    from pathlib import Path

    from rasa.mantle.config.integrations_file import integrations_kwargs_from_namespace

    integrations_kwargs = integrations_kwargs_from_namespace(args)
    Configuration.initialise_endpoints(
        Path(args.endpoints) if args.endpoints else None,
        model_path=args.model,
        **integrations_kwargs,
    ).initialise_sub_agents(args.sub_agents).initialise_credentials(
        Path(args.credentials) if args.credentials else None,
        model_path=args.model,
        **integrations_kwargs,
    )

    if SkipYamlValidation.DOMAIN.value in args.skip_yaml_validation:
        Domain.validate_yaml = False
    else:
        Domain.validate_yaml = True

    if args.enable_api:
        if not args.remote_storage:
            args.model = _validate_model_path(
                args.model, "model", resolve_default_models_path(resolve_project_dir())
            )
        rasa_run(**vars(args))
        return

    # if the API is not enable you cannot start without a model
    # make sure either a model server, a remote storage, or a local model is
    # configured

    import rasa.model

    # start server if remote storage is configured
    if args.remote_storage is not None:
        rasa_run(**vars(args))
        return

    # start server if model server is configured
    endpoints = Configuration.get_instance().endpoints
    model_server = endpoints.model if endpoints and endpoints.model else None
    if model_server is not None:
        rasa_run(**vars(args))
        return

    # start server if local model found
    args.model = _validate_model_path(
        args.model, "model", resolve_default_models_path(resolve_project_dir())
    )
    local_model_set = True
    try:
        rasa.model.get_local_artifact_metadata(args.model)
    except ModelNotFound:
        local_model_set = False

    if local_model_set:
        rasa_run(**vars(args))
        return

    mantle_project = has_mantle_project_layout(
        resolve_project_dir(getattr(args, "project_path", None))
    )
    print_error(_model_missing_message(mantle_project=mantle_project))


def _model_missing_message(*, mantle_project: bool) -> str:
    """Return the "no model found" text for the project layout.

    A Mantle project configures the remote model server under
    ``rasa_model_server:`` in ``integrations.yml``. A CALM project still
    passes it via ``--endpoints``.
    """
    if mantle_project:
        model_server_option = (
            "1. Configure a model server under 'rasa_model_server:' in "
            "'integrations.yml'.\n"
        )
    else:
        model_server_option = (
            "1. Configure a model server in the endpoint configuration and provide "
            "the configuration via '--endpoints'.\n"
        )
    return (
        "No model found. You have three options to provide a model:\n"
        f"{model_server_option}"
        "2. Specify a remote storage via '--remote-storage' to load the model "
        "from.\n"
        "3. Train a model before running the server using `rasa train` and "
        "use '--model' to provide the model path.\n"
        f"For more information check {DOCS_URL_MODEL_STORAGE}."
    )
