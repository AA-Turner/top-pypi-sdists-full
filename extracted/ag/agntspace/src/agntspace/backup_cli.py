"""Offline owner commands. No recovery keys in arguments, HTTP, logs or chat."""

from __future__ import annotations

import getpass
import json
import secrets
import sys
from contextlib import contextmanager
from pathlib import Path

import typer

from agntspace.automation.vault_backups import VaultBackups
from agntspace.infra.config import get_settings
from agntspace.infra.vault_archive import authenticate, new_key, recover

app = typer.Typer(
    help="Local encrypted Vault recovery. Enrollment and recovery require a private terminal.",
    no_args_is_help=True,
)


def _service():
    settings = get_settings()
    return VaultBackups(settings.app_dir, settings.root_dir)


@contextmanager
def _guard():
    try:
        yield
    except Exception as exc:
        # File errors can include sensitive document names.
        typer.echo(
            f"Backup operation failed ({type(exc).__name__}). Check the key, available space, approved locations and backup status.",
            err=True,
        )
        raise typer.Exit(1) from None


def _terminal():
    return sys.stdin.isatty() and sys.stdout.isatty()


def _prompt():
    if not _terminal():
        raise ValueError("Private terminal required")
    return getpass.getpass("Offline recovery key: ").strip()


@app.command()
def enable(
    external: Path | None = typer.Argument(
        None, help="Existing directory on a separate local disk"
    ),
    onedrive: bool = typer.Option(
        False, "--onedrive", help="Also allow encrypted copies under personal OneDrive"
    ),
):
    """Enroll daily backups. Save the new key offline before confirming."""
    if not external and not onedrive:
        raise typer.BadParameter("Choose an external folder or explicitly request --onedrive.")
    if not _terminal():
        raise typer.BadParameter("Use a private local terminal.")
    with _guard():
        secret = new_key()
        typer.echo(
            "Keep this recovery key offline, separate from the backup. Retain all older keys."
        )
        typer.echo(secret)
        if not secrets.compare_digest(_prompt(), secret):
            raise ValueError("Confirmation failed")
        _service().enable(external, onedrive, secret)
        typer.echo("Enrolled. Run 'agntspace node backup run' for the first verified snapshot.")


@app.command()
def pause():
    """Pause future snapshots. Keep all existing copies."""
    with _guard():
        _service().pause()
        typer.echo("Paused.")


@app.command()
def status():
    """Read destination availability, UTC epoch times and local verification status."""
    with _guard():
        typer.echo(json.dumps(_service().status(), indent=2))


@app.command()
def run():
    """Request a snapshot now, without replacing previous copies."""
    with _guard():
        service = _service()
        success = service.run(force=True)
        typer.echo(json.dumps(service.status(), indent=2))
    if not success:
        raise typer.Exit(1)


@app.command()
def verify(snapshot: Path):
    """Authenticate an encrypted snapshot with the offline key."""
    with _guard():
        authenticate(snapshot, _prompt())
        typer.echo("Snapshot authenticated. Use restore for a recovery drill.")


@app.command()
def restore(snapshot: Path, destination: Path):
    """Restore only to a new local directory. Does not switch or restart AgntSpace."""
    with _guard():
        service = _service()
        dest = destination.expanduser().absolute()
        if any(
            dest.resolve().is_relative_to(p.resolve())
            for p in (service.home, service.vault)
            if p != Path.home()
        ):
            raise ValueError("Restore outside live data")
        typer.echo(json.dumps(recover(snapshot, _prompt(), dest)))
