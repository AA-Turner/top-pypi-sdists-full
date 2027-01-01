import argparse
import os
import sys
from collections import defaultdict
from enum import Enum
from pathlib import Path
from typing import List, Text, Union

import structlog
from duoname import duoname

from rasa import telemetry
from rasa.cli import SubParsersAction
from rasa.cli.coding_agents_init import (
    DEFAULT_IDES,
    RASA_INIT_IDES,
    TOOLS_INIT_ONLY_IDES,
    parse_ides_argument,
    run_coding_agents_setup,
)
from rasa.cli.inspect import inspect
from rasa.cli.tools.constants import ENGINE_CALM, ENGINE_MANTLE
from rasa.entrypoint import train
from rasa.shared.constants import (
    DEFAULT_CONFIG_PATH,
    DEFAULT_DATA_PATH,
    DEFAULT_DOMAIN_PATH,
    DEFAULT_MODELS_PATH,
    DOCS_BASE_URL,
)
from rasa.shared.utils import yaml
from rasa.shared.utils.cli import print_error_and_exit, print_success

structlogger = structlog.get_logger(__name__)


class ProjectTemplateName(Enum):
    """Project templates Rasa can scaffold.

    ``mantle`` is the default for ``rasa init``. The ``calm-*`` values scaffold a
    CALM project; ``calm-default`` is also the Studio ``/project_template`` default.
    """

    MANTLE = "mantle"
    CALM_BASIC = "calm-basic"
    CALM_TUTORIAL = "calm-tutorial"
    CALM_DEFAULT = "calm-default"

    def __str__(self) -> str:
        return self.value

    @classmethod
    def get_all_values(cls) -> List[str]:
        return [name.value for name in cls]

    @classmethod
    def supported_values(cls) -> str:
        return ", ".join(cls.get_all_values())

    @classmethod
    def init_choices(cls) -> List["ProjectTemplateName"]:
        return list(cls)


template_domain_path = defaultdict(lambda: DEFAULT_DOMAIN_PATH)
template_domain_path[ProjectTemplateName.CALM_BASIC] = "domain"
template_domain_path[ProjectTemplateName.CALM_DEFAULT] = "domain"


def add_subparser(
    subparsers: SubParsersAction, parents: List[argparse.ArgumentParser]
) -> None:
    """Add all init parsers.

    Args:
        subparsers: subparser we are going to attach to
        parents: Parent parsers, needed to ensure tree structure in argparse
    """
    scaffold_parser = subparsers.add_parser(
        "init",
        parents=parents,
        help="Creates a new project. Defaults to a Mantle agent.",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    scaffold_parser.add_argument(
        "--no-prompt",
        action="store_true",
        help="Automatically choose default options for prompts and suppress warnings.",
    )
    scaffold_parser.add_argument(
        "--init-dir",
        default=None,
        help="Directory where your project should be initialized.",
    )
    scaffold_parser.add_argument(
        "--template",
        type=ProjectTemplateName,
        choices=ProjectTemplateName.init_choices(),
        default=ProjectTemplateName.MANTLE,
        help=(
            "Project to scaffold: 'mantle' (default), 'calm-default', "
            "'calm-basic', or 'calm-tutorial'."
        ),
    )
    scaffold_parser.add_argument(
        "--no-train",
        action="store_true",
        help=("Skip validating and training the project after scaffolding."),
    )
    scaffold_parser.add_argument(
        "--ides",
        type=parse_ides_argument,
        default=argparse.SUPPRESS,
        help=(
            "Comma-separated list of coding agents (IDEs) to set up for the "
            f"project: {', '.join(RASA_INIT_IDES)}. Registers the Rasa MCP "
            "server and installs agent skills and offline docs for each; an "
            "empty value (--ides '') skips setup. Omit this flag to be "
            f"prompted, with {','.join(DEFAULT_IDES)} pre-selected. With "
            f"--no-prompt, omitting it sets up {','.join(DEFAULT_IDES)} for "
            "Mantle projects and nothing for CALM projects. Set up "
            f"{', '.join(TOOLS_INIT_ONLY_IDES)} with 'rasa tools init' instead."
        ),
    )
    scaffold_parser.set_defaults(func=run)


def print_train_or_instructions(args: argparse.Namespace) -> None:
    """Train a model if the user wants to."""
    import questionary

    print_success("Finished creating project structure.")

    if getattr(args, "no_train", False):
        print_success(
            "No problem 👍🏼. You can also train a model later by going "
            "to the project directory and running 'rasa train'."
        )
        return

    should_train = (
        questionary.confirm("Do you want to train an initial model? 💪🏽")
        .skip_if(args.no_prompt, default=True)
        .ask()
    )

    if should_train:
        # Startup skipped license checks for ``rasa init``; enforce before train.
        from rasa.utils.licensing import validate_license_from_env

        validate_license_from_env()
        print_success("Training an initial model...")
        training_result = train(
            domain=template_domain_path[args.template],
            config=DEFAULT_CONFIG_PATH,
            training_files=DEFAULT_DATA_PATH,
            output=DEFAULT_MODELS_PATH,
        )
        args.model = training_result.model

        print_run_or_instructions(args)

    else:
        print_success(
            "No problem 👍🏼. You can also train a model later by going "
            "to the project directory and running 'rasa train'."
        )


def print_run_or_instructions(args: argparse.Namespace) -> None:
    import questionary

    from rasa.core import constants

    should_run = (
        questionary.confirm("Do you want to speak to the trained assistant? 🤖")
        .skip_if(args.no_prompt, default=False)
        .ask()
    )

    if should_run:
        # Startup skipped license checks for ``rasa init``; enforce before inspect.
        from rasa.utils.licensing import validate_license_from_env

        validate_license_from_env()
        # provide defaults for command line arguments
        attributes = [
            "endpoints",
            "credentials",
            "cors",
            "auth_token",
            "jwt_secret",
            "jwt_method",
            "enable_api",
            "remote_storage",
            "sub_agents",
        ]
        for a in attributes:
            setattr(args, a, None)
        args.port = constants.DEFAULT_SERVER_PORT
        args.skip_yaml_validation = ["domain"]

        inspect(args)
    else:
        if args.no_prompt:
            print(
                "If you want to speak to the assistant, "
                "run 'rasa inspect' at any time inside "
                "the project directory."
            )
        else:
            print_success(
                "Ok 👍🏼. "
                "If you want to speak to the assistant, "
                "run 'rasa inspect' at any time inside "
                "the project directory."
            )


def init_project(args: argparse.Namespace, path: Text) -> None:
    """Inits project.

    Scaffolds the project, sets up the selected coding agents (see
    `rasa.cli.coding_agents_init`), then runs the engine's post-scaffold flow.
    Coding agents are set up first because the CALM flow can end in a blocking
    `rasa inspect`.

    Args:
        args: Parsed CLI arguments. `template` selects the scaffold
            (`mantle`, `calm-default`, `calm-basic`, or `calm-tutorial`). `ides` and
            `no_prompt` select the coding agents to set up.
        path: Directory the project is created in.
    """
    os.chdir(path)
    template = getattr(args, "template", ProjectTemplateName.MANTLE)
    engine = _engine_for_template(template)
    create_initial_project(".", template)
    print(f"Created project directory at '{os.getcwd()}'.")

    run_coding_agents_setup(args, Path(os.getcwd()), engine)

    if engine == ENGINE_MANTLE:
        from rasa.cli.mantle_init import run_post_scaffold

        run_post_scaffold(args, Path(os.getcwd()))
    else:
        print_train_or_instructions(args)


def create_initial_project(
    path: Text,
    template: ProjectTemplateName = ProjectTemplateName.MANTLE,
) -> None:
    """Creates directory structure and templates for initial project.

    Args:
        path: Directory the project files are copied into.
        template: Project to copy. ``mantle`` is the default and does not get
            a random ``assistant_id`` (there is no ``config.yml``).
    """
    import shutil

    # `shutil.copytree` replaces the removed `distutils.dir_util.copy_tree`
    # (distutils was dropped from the stdlib in Python 3.12). `dirs_exist_ok`
    # allows copying into a directory that already exists, and unlike the old
    # `dir_util` there is no module-level path cache to clear beforehand.
    shutil.copytree(scaffold_path(template), path, dirs_exist_ok=True)

    if template == ProjectTemplateName.MANTLE:
        # The packaged tree is the only copy of the built-in skills. The
        # template does not keep a second one.
        _install_mantle_builtin_skills(Path(path))
    else:
        create_random_assistant_id(path)


def _engine_for_template(template: ProjectTemplateName) -> Text:
    """Return the engine that owns a project template."""
    if template == ProjectTemplateName.MANTLE:
        return ENGINE_MANTLE
    return ENGINE_CALM


def _install_mantle_builtin_skills(project_path: Path) -> None:
    """Copy packaged built-in skill folders into ``skills/<id>/``.

    Skill folders come from ``rasa/mantle/builtin_skills``. Engine messages
    stay in that package; a same-named project response overrides one.
    Readable system memory stays in Rasa's code. Package modules and caches
    are not project files.
    """
    import shutil

    source = Path(__file__).resolve().parent.parent / "mantle" / "builtin_skills"
    skills_root = project_path / "skills"
    skills_root.mkdir(parents=True, exist_ok=True)
    for child in sorted(source.iterdir()):
        # The package root also holds Python modules, the engine response
        # file, and caches (__init__.py, __pycache__). Those are not project
        # skill folders.
        if not child.is_dir() or child.name.startswith("_") or child.suffix == ".py":
            continue
        shutil.copytree(
            child,
            skills_root / child.name,
            dirs_exist_ok=True,
            ignore=shutil.ignore_patterns("__pycache__", "*.pyc"),
        )


def create_random_assistant_id(path: Text) -> None:
    """Create a random assistant id."""
    assistant_id = f"{duoname()}"
    config = yaml.read_yaml_file(os.path.join(path, "config.yml"))

    if isinstance(config, dict):
        config["assistant_id"] = assistant_id
        yaml.write_yaml(config, os.path.join(path, "config.yml"))
    else:
        structlogger.warning(
            "cli.scaffold.create_random_assistant_id.invalid_config", config=config
        )


def scaffold_path(template: Union[ProjectTemplateName, Text]) -> Text:
    """Resolve the on-disk path for a bundled project template directory.

    Args:
        template: A CALM `ProjectTemplateName` member, or a plain directory
            name under `rasa.cli.project_templates` (e.g. `"mantle"`).

    Returns:
        Absolute path to the template directory.
    """
    import importlib_resources

    import rasa.cli.project_templates

    template_module = rasa.cli.project_templates.__name__
    name = template.value if isinstance(template, ProjectTemplateName) else template
    return str(importlib_resources.files(template_module).joinpath(name))


def print_cancel() -> None:
    print_success("Ok. You can continue setting up by running 'rasa init' 🙋🏽‍♀️")
    sys.exit(0)


def _ask_create_path(path: Text) -> None:
    import questionary

    should_create = questionary.confirm(
        f"Path '{path}' does not exist 🧐. Create path?"
    ).ask()

    if should_create:
        try:
            os.makedirs(path)
        except (PermissionError, OSError, FileExistsError) as e:
            print_error_and_exit(
                f"Failed to create project path at '{path}'. " f"Error: {e}"
            )
    else:
        print_success(
            "Ok, will exit for now. You can continue setting up by "
            "running 'rasa init' again 🙋🏽‍♀️"
        )
        sys.exit(0)


def _has_visible_entries(path: Text) -> bool:
    """Check whether a directory has any non-hidden entries.

    Hidden entries (dot-files and dot-directories, e.g. `.venv` or `.git`)
    are ignored so that initializing a project in a directory that already
    holds a virtualenv or git repo (e.g. after `uv venv` or `git init`) does
    not trip the "directory not empty" prompt below.

    Args:
        path: Directory to inspect.

    Returns:
        True if `path` contains at least one entry whose name does not
        start with a dot.
    """
    return any(not entry.startswith(".") for entry in os.listdir(path))


def _ask_overwrite(path: Text) -> None:
    import questionary

    overwrite = questionary.confirm(
        "Directory '{}' is not empty. Continue?".format(os.path.abspath(path))
    ).ask()
    if not overwrite:
        print_cancel()


def run(args: argparse.Namespace) -> None:
    import questionary

    print_success("Welcome to Rasa! 🤖\n")
    print(
        "By installing and using this software, you agree to be bound by the terms "
        "and conditions of the Developer Terms available at "
        "https://rasa.com/developer-terms. "
        "Please review the Developer Terms carefully before proceeding.\n"
    )
    if args.no_prompt:
        print(
            f"To get started quickly, an "
            f"initial project will be created.\n"
            f"If you need some help, check out "
            f"the documentation at {DOCS_BASE_URL}.\n"
        )
    else:
        print(
            f"To get started quickly, an "
            f"initial project will be created.\n"
            f"If you need some help, check out "
            f"the documentation at {DOCS_BASE_URL}.\n"
            f"Now let's start! 👇🏽\n"
        )

    if args.init_dir is not None:
        path = args.init_dir
    else:
        path = (
            questionary.text(
                "Please enter a path where the project will be "
                "created [default: current directory]"
            )
            .skip_if(args.no_prompt, default="")
            .ask()
        )
        # set the default directory. we can't use the `default` property
        # in questionary as we want to avoid showing the "." in the prompt as the
        # initial value. users tend to overlook it and it leads to invalid
        # paths like: ".C:\mydir".
        # Can't use `if not path` either, as `None` will be handled differently (abort)
        if path == "":
            path = "."

    # Expand a leading `~` / `~user` in the entered path so `os.makedirs`,
    # `os.path.isdir`, and `os.chdir` below operate on the user's real home
    # directory instead of creating a literal `~` folder under the cwd.
    if path is not None:
        path = os.path.expanduser(path)

    if args.no_prompt and not os.path.isdir(path):
        print_error_and_exit(f"Project init path '{path}' not found.")

    if path and not os.path.isdir(path):
        _ask_create_path(path)

    if path is None or not os.path.isdir(path):
        print_cancel()

    if not args.no_prompt and _has_visible_entries(path):
        _ask_overwrite(path)

    telemetry.track_project_init(path)

    init_project(args, path)
