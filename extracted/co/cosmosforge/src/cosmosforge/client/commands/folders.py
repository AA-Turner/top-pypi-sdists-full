"""Folder submission and browsing commands for the CLI."""

import tarfile
import tempfile
from contextlib import nullcontext
from pathlib import Path
from urllib.parse import quote

import typer
from rich.console import Console

from cosmosforge.client.config import load_config
from cosmosforge.client.commands.refine import RefineRejected, refine_submission
from cosmosforge.client.upload import upload_archive
from cosmosforge.core.structure import check_structure
from cosmosforge.core.task_content import content_hash


def _discover(root: Path, recursive: bool) -> list[Path]:
    found = []

    def visit(parent: Path) -> None:
        for child in sorted(parent.iterdir()):
            if not child.is_dir() or child.is_symlink() or child.name.startswith("."):
                continue
            if not recursive or (child / "task.toml").is_file():
                found.append(child)
            else:
                visit(child)

    visit(root)
    return found


def _choose_action(relative: Path, task_id: str) -> str:
    while True:
        choice = typer.prompt(
            f"{relative} conflicts with {task_id}. "
            "Choose write (w), new (n), or skip (s)", default="s", err=True
        ).strip().lower()
        if choice in {"w", "write", "n", "new", "s", "skip"}:
            return {"w": "write", "n": "new", "s": "skip"}.get(choice, choice)
        typer.echo("Enter w, n, or s.", err=True)


def _upload_task(client, archive: Path, label: str, folder: str, relative: Path,
                 action: str, expected_hash: str | None) -> bool:
    while True:
        result = upload_archive(client, archive, label, folder,
                                conflict=action, expected_hash=expected_hash)
        if result.status_code == 200:
            task = result.json()
            status = {"unchanged": " (skipped: identical content)",
                      "overwritten": " (overwritten)"}.get(task.get("status"), "")
            typer.echo(f"{relative} -> {task['task_id']}{status}")
            return True
        if result.status_code == 409:
            try:
                detail = result.json().get("detail")
            except ValueError:
                detail = None
            if isinstance(detail, dict) and detail.get("code") == "task_content_conflict":
                action = _choose_action(relative, detail["task_id"])
                if action == "skip":
                    typer.echo(f"{relative} -> {detail['task_id']} (skipped)")
                    return True
                expected_hash = detail["content_hash"] if action == "write" else None
                continue
            typer.echo("Conflict handling requires an updated CosmosForge server.", err=True)
        typer.echo(f"{relative}: {result.text}", err=True)
        return False


def _submit_task(client, task: Path, label: str, folder: str, relative: Path,
                 console: Console) -> bool:
    response = client.get(f"/folders/{quote(folder, safe='')}/task-hash",
                          params={"name": task.name})
    if response.status_code != 200:
        if response.status_code == 404:
            typer.echo("Checking task content before upload requires an updated server.", err=True)
        typer.echo(f"{relative}: {response.text}", err=True)
        return False
    remote_hash = response.json()["content_hash"]
    action = "compare"
    if remote_hash is not None:
        try:
            with console.status(f"Checking content of {label}"):
                local_hash = content_hash(task)
        except (OSError, ValueError) as exc:
            typer.echo(f"{relative}: {exc}", err=True)
            return False
        task_id = f"{folder}/{task.name}"
        if local_hash == remote_hash:
            typer.echo(f"{relative} -> {task_id} (skipped: identical content)")
            return True
        action = _choose_action(relative, task_id)
        if action == "skip":
            typer.echo(f"{relative} -> {task_id} (skipped)")
            return True
    with tempfile.TemporaryDirectory(prefix="cf-folder-") as tmp:
        archive = Path(tmp) / f"{task.name}.tar.gz"
        with console.status(f"Packing {label}"):
            with tarfile.open(archive, "w:gz") as tar:
                tar.add(task, arcname=task.name)
        return _upload_task(client, archive, label, folder, relative, action,
                            remote_hash if action == "write" else None)


def submit_folder(
    path: Path = typer.Argument(..., help="Directory containing Harbor task directories."),
    name: str = typer.Option(..., "--name", help="Folder to create or reuse on the server."),
    recursive: bool = typer.Option(False, "--recursive"),
    train: bool = False,
    replace: bool = False,
    dry_run: bool = False,
    auto_refine: bool = typer.Option(False, "--auto-refine", help="Apply simple Dockerfile fixes and report build issues before upload."),
):
    """Create or merge a folder; add new tasks and prompt to write/new/skip conflicts.

    Remote tasks absent locally are kept. For one task, use cf submit --folder NAME.
    """
    from cosmosforge.client.cli import _client

    if train:
        raise typer.BadParameter(
            "Training uploads moved to cf collect --folder FOLDER --task TASK --train --destination NAME."
        )
    if replace or dry_run:
        raise typer.BadParameter("--replace and --dry-run are not supported for submit-folder.")
    if not path.is_dir():
        typer.echo(f"not a directory: {path}", err=True)
        raise typer.Exit(2)
    tasks = _discover(path, recursive)
    if not tasks:
        typer.echo("no task directories found", err=True)
        raise typer.Exit(2)
    failed = False
    console = Console(stderr=True)
    with _client(load_config()) as client:
        from cosmosforge.client.cli import _submit_run
        response = _submit_run(client, "/folders", {"name": name})
        if response.status_code not in {200, 409}:
            typer.echo(f"folder creation failed: {response.text}", err=True)
            raise typer.Exit(1)
        typer.echo(f"FOLDER={name}")
        for index, task in enumerate(tasks, start=1):
            relative = task.relative_to(path)
            label = f"{relative} [{index}/{len(tasks)}]"
            errors = check_structure(task)
            if errors:
                typer.echo(f"{relative}: {'; '.join(errors)}", err=True)
                failed = True
                continue
            staging_context = tempfile.TemporaryDirectory(prefix="cf-refine-") if auto_refine else nullcontext()
            with staging_context as staging:
                if staging is not None:
                    try:
                        task = refine_submission(task, Path(staging), str(relative))
                    except (OSError, RefineRejected) as exc:
                        typer.echo(f"Auto-refine {relative}: {exc}", err=True)
                        failed = True
                        continue
                if not _submit_task(client, task, label, name, relative, console):
                    failed = True
    if failed:
        raise typer.Exit(1)


def folders(
    output: str = typer.Option("table", help="table or json."),
    names_only: bool = typer.Option(False, "--names-only", help="Print a JSON name list."),
    sort: str = typer.Option("uploaded", help="uploaded or name."),
    train: bool = False,
    limit: int | None = typer.Option(None, min=1, help="Maximum folders to show after sorting."),
):
    """List folders with task sizes and associated run counts."""
    from cosmosforge.client.commands.catalog import browse

    browse(None, output, names_only, sort, folders=True, train=train, limit=limit)


def folder(
    name: str = typer.Argument(...),
    output: str = typer.Option("table", help="table or json."),
    names_only: bool = typer.Option(False, "--names-only", help="Print a JSON name list."),
    sort: str = typer.Option("uploaded", help="uploaded or name."),
    train: bool = False,
):
    """List one folder's uploaded tasks, run counts, and current-version checks."""
    from cosmosforge.client.commands.catalog import browse

    browse(name, output, names_only, sort, train=train)
