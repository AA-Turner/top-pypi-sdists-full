"""An app's configuration, the platform's record. It is laid into the files of a build alone, under the file name `ap-build` reads; plugins read `ctx.configuration`. A template ships its tables in `template-tables.toml`, or in `platform.toml` when it is older."""

from __future__ import annotations

import os
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

import tomllib

from action_platform.core.exception import TemplateError
from action_platform.core.manifest import dump_toml
from action_platform.core.repo_view import LocalView, RepoView

RECORD_FILE = "platform.toml"
TEMPLATE_FILE = "template-tables.toml"
TEMPLATE_FILES = (TEMPLATE_FILE, RECORD_FILE)


def built_from(view: RepoView, tables: dict) -> Path:
    """The files of `view` on disk for a build, with `tables` laid over them; a checkout on this machine is left as it is."""
    root = view.materialize()

    if not isinstance(view, LocalView):
        _lay(root, dump_toml(tables) if tables else None)

    return root


@contextmanager
def recorded(root: Path, tables: dict) -> Iterator[None]:
    """`tables` laid into the checkout at `root` for the commands that read them there; once the block ends the repository has the file it had, or none."""
    file = root / RECORD_FILE
    link = file.readlink() if file.is_symlink() else None
    own = file.read_bytes() if link is None and file.exists() else None

    try:
        _lay(root, dump_toml(tables) if tables else None)

        yield
    finally:
        file.unlink(missing_ok=True)

        if link is not None:
            file.symlink_to(link)
        elif own is not None:
            file.write_bytes(own)


def template_tables(root: Path) -> dict:
    """The configuration a template ships with, for the record of the app generated from it; empty when it ships none."""
    file = next(
        (root / name for name in TEMPLATE_FILES if (root / name).is_file()), None
    )

    if file is None:
        return {}

    target = file

    if file.is_symlink():
        target = file.resolve()

        if file.name == TEMPLATE_FILE or not target.is_relative_to(root.resolve()):
            raise TemplateError(f"{file.name} is a symlink; refused")

    try:
        return tomllib.loads(_read_unlinked(target))
    except (tomllib.TOMLDecodeError, UnicodeDecodeError) as e:
        raise TemplateError(f"the template's configuration is invalid: {e}") from e


def take_template_tables(project: Path) -> dict:
    """`template_tables` of a project just generated, which keeps no copy of them."""
    tables = template_tables(project)

    for name in TEMPLATE_FILES:
        file = project / name

        if file.is_symlink() or file.is_file():
            file.unlink()

    return tables


def _read_unlinked(path: Path) -> str:
    """The text of `path`, refused when a link has taken its place since it was checked."""
    try:
        descriptor = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
    except OSError as e:
        raise TemplateError(f"the template's configuration cannot be read: {e}") from e

    with os.fdopen(descriptor, encoding="utf-8") as handle:
        return handle.read()


def _lay(root: Path, text: str | None) -> None:
    """`text` as the file itself: a symbolic link left there is replaced, never written through."""
    file = root / RECORD_FILE
    file.unlink(missing_ok=True)

    if text is not None:
        file.write_text(text, encoding="utf-8")


__all__ = [
    "RECORD_FILE",
    "TEMPLATE_FILE",
    "built_from",
    "recorded",
    "take_template_tables",
    "template_tables",
]
