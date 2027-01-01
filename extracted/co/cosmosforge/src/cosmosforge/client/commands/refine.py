"""Prepare a refined local copy for submission."""

import shutil
from pathlib import Path

import typer

from cosmosforge.core.submission_refine import RefineRejected as RefineRejected, plan_refinement


def refine_submission(task: Path, staging: Path, label: str) -> Path:
    changes, messages = plan_refinement(task)
    for message in messages:
        typer.echo(f"Auto-refine {label}: {message}", err=True)
    if not changes:
        return task
    staged_task = staging / task.name
    shutil.copytree(task, staged_task, symlinks=True)
    for relative, refined in changes.items():
        staged_file = staged_task / relative
        if staged_file.parent.is_symlink() or staged_file.is_symlink():
            raise OSError(f"{relative} became a symlink during submission")
        staged_file.write_bytes(refined.encode("utf-8", errors="surrogateescape"))
    return staged_task
