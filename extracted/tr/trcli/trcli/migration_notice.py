"""
Migration notice for TRCLI.

TRCLI has moved to a new GitHub repository. The notice is written to stderr only,
so stdout (e.g. --json-output) stays machine readable in CI pipelines.

Suppress it with the --no-migration-notice flag, the TRCLI_NO_MIGRATION_NOTICE
environment variable, or `no_migration_notice: true` in the config file.
"""

import os
import sys

import click

MIGRATION_NEW_REPO_URL = "https://github.com/sembi-oss/trcli"
MIGRATION_NOTICE_ENV_VAR = "TRCLI_NO_MIGRATION_NOTICE"


def get_migration_notice() -> str:
    """Return the user-facing migration notice text."""
    return (
        "NOTICE: TRCLI has moved to a new repository.\n"
        f"   New home: {MIGRATION_NEW_REPO_URL}\n"
        "   Issues, releases and contributions now live there. The PyPI package (trcli) and the CLI\n"
        "   commands are unchanged, so no action is needed to keep using trcli. Please update\n"
        "   bookmarks, CI references and git remotes.\n"
        f"   Silence this notice with --no-migration-notice or {MIGRATION_NOTICE_ENV_VAR}=1."
    )


def emit_migration_notice() -> None:
    """Print the migration notice to stderr. Never raises."""
    try:
        click.secho(get_migration_notice(), fg="yellow", err=True)
    except Exception:
        pass


def is_notice_suppressed_early() -> bool:
    """Check suppression before click has parsed the options (used for `trcli` and `trcli --help`).

    Honors the env var and the --no-migration-notice flag in sys.argv. The config file is not read
    at this stage, so `no_migration_notice` in config.yml only applies to regular command runs.
    """
    env_value = os.environ.get(MIGRATION_NOTICE_ENV_VAR, "").strip().lower()
    return env_value in ("1", "true", "t", "yes", "y", "on") or "--no-migration-notice" in sys.argv[1:]
