"""Post-scaffold setup for the Mantle (`mantle`) `rasa init` engine.

Runs once the Mantle project template has been copied into the target
directory and the selected coding agents have been set up (shared with CALM,
see `rasa.cli.coding_agents_init`): secrets collection and an optional
validate-then-train pass, finishing with the same "next steps" / Inspector
offer as the legacy CALM path (`rasa.cli.scaffold.print_run_or_instructions`).

Every step here is best-effort and non-fatal: a missing credential or a
validation/training failure prints a clear message and lets `rasa init` finish
successfully rather than aborting scaffolding. An invalid or blank license
skips train / Inspector but still prints next steps.
"""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Optional, Text

import structlog

from rasa.cli.mantle_secrets import (
    apply_secrets_to_environ,
    collect_secrets,
    write_env_file,
)
from rasa.shared.constants import DEFAULT_MANTLE_BUILDS_PATH
from rasa.shared.project_structure import MANTLE_AGENT_FILE
from rasa.shared.utils.cli import print_error, print_info, print_success, print_warning

structlogger = structlog.get_logger(__name__)


def run_post_scaffold(args: argparse.Namespace, project_dir: Path) -> None:
    """Run the Mantle-only setup steps after the project has been scaffolded.

    Args:
        args: Parsed `rasa init` CLI arguments; reads `no_prompt` and
            `no_train`.
        project_dir: Absolute path to the freshly scaffolded project. The
            process's cwd has already been changed to this directory by
            `rasa.cli.scaffold.init_project`.
    """
    print_info("\nSetting up your Mantle agent...")

    secret_values = collect_secrets(assume_yes=args.no_prompt)
    write_env_file(project_dir, secret_values)
    # Disk write alone is not enough: validate/train/Inspector run in this
    # process and read credentials from the environment.
    apply_secrets_to_environ(secret_values)
    # Startup skipped license checks for ``rasa init`` so secrets could be
    # collected first. Soft-check here: blank/invalid licenses must not abort
    # scaffolding, but licensed steps (train / Inspector) are skipped.
    license_ok = _license_is_valid()

    trained_model: Optional[Text] = None
    if _should_validate_and_train(args):
        if not license_ok:
            print_warning(
                "Skipping validation and training because no valid "
                "RASA_LICENSE is available."
            )
            print_info(
                "Set RASA_LICENSE in the project `.env` (or your environment), "
                "then run 'rasa train'."
            )
        else:
            trained_model = _validate_and_train(project_dir)
    else:
        print_info("Skipping validation and training.")

    _finale(args, trained_model)


def _license_is_valid() -> bool:
    """Return whether the process environment has a usable Rasa license.

    ``validate_license_from_env`` exits the process on failure; catch that so
    a blank interactive secret cannot abort the rest of ``rasa init``.
    """
    from rasa.utils.licensing import validate_license_from_env

    try:
        validate_license_from_env()
    except SystemExit as error:
        message = str(error).strip() or "License validation failed."
        print_warning(message)
        return False
    return True


def _should_validate_and_train(args: argparse.Namespace) -> bool:
    """Decide whether to validate then train, honoring `--no-train`/`--no-prompt`.

    Args:
        args: Parsed `rasa init` CLI arguments.

    Returns:
        True if validation and training should run.
    """
    if getattr(args, "no_train", False):
        return False

    import questionary

    return bool(
        questionary.confirm("Validate and train your agent now?")
        .skip_if(args.no_prompt, default=True)
        .ask()
    )


def _validate_and_train(project_dir: Path) -> Optional[Text]:
    """Validate the project, then package an agent archive if it's valid.

    Both steps are best-effort: any failure is printed and swallowed so
    `rasa init` still finishes successfully. Training only runs when
    validation passed, so a broken project is never packaged.

    Args:
        project_dir: Absolute path to the scaffolded project (also the
            process's current working directory).

    Returns:
        The path to the packaged agent build on success; `None` if
        validation or training failed.
    """
    from rasa.exceptions import ValidationError
    from rasa.mantle.validation import validate_project

    print_info("Validating your agent...")
    try:
        validate_project(project_dir)
    except ValidationError as e:
        print_error(f"Validation failed: {e}")
        print_info("Fix the issues above, then run 'rasa train'.")
        return None
    except Exception as e:
        # Best-effort step (see module docstring): an unexpected validation
        # error must not abort `rasa init`.
        structlogger.exception(
            "cli.mantle_init.validate_project.unexpected_error", exc_info=e
        )
        print_error(f"Validation failed unexpectedly: {e}")
        return None
    print_success("Validation passed.")

    print_info("Training your agent...")
    try:
        from rasa.mantle.agent_archive.snapshot import package_agent_archive

        result = package_agent_archive(
            config_path=str(project_dir / MANTLE_AGENT_FILE),
            output=DEFAULT_MANTLE_BUILDS_PATH,
            validate=False,
        )
    except Exception as e:
        # Best-effort step (see module docstring): training must never abort
        # `rasa init`, even on an unexpected error.
        structlogger.exception(
            "cli.mantle_init.package_agent_archive.unexpected_error", exc_info=e
        )
        print_error(f"Training failed: {e}")
        print_info("Fix the issue above, then run 'rasa train'.")
        return None

    print_success("Training complete.")
    return result.model


def _finale(args: argparse.Namespace, trained_model: Optional[Text]) -> None:
    """Offer to open the Inspector after a successful train, else print next steps.

    Args:
        args: Parsed `rasa init` CLI arguments.
        trained_model: Path to the packaged agent build, or `None` if
            validation/training did not run or failed.
    """
    if trained_model is not None:
        from rasa.cli.scaffold import print_run_or_instructions

        args.model = trained_model
        print_run_or_instructions(args)
        return

    if args.no_prompt:
        print_info(
            "Once you're ready, run 'rasa train', then 'rasa inspect' "
            "to talk to your agent."
        )
    else:
        print_success(
            "Ok 👍🏼. You can train and inspect your agent any time by "
            "running 'rasa train' and 'rasa inspect' inside the project "
            "directory."
        )
