"""Init subcommand for the reflect CLI."""
from __future__ import annotations

import os
import sys
from pathlib import Path

from .ops.init import (
    NO_SCRY_DECLINED,
    choose_core_includes,
    confirm_no_scry,
    init_project,
    wizard_wanted,
)


def cmd_init(args) -> None:
    no_scry = bool(getattr(args, "no_scry", False))
    if no_scry:
        color = (
            sys.stdout.isatty()
            and not getattr(args, "no_color", False)
            and "NO_COLOR" not in os.environ
        )
        if not confirm_no_scry(
            assume_yes=bool(getattr(args, "yes", False)), color=color
        ):
            print(NO_SCRY_DECLINED, file=sys.stderr)
            sys.exit(1)
    core_includes: "bool | set[str]" = True
    if getattr(args, "no_core_includes", False):
        core_includes = False
    elif wizard_wanted(
        yes=bool(getattr(args, "yes", False)),
        no_wizard=bool(getattr(args, "no_wizard", False)),
    ):
        core_includes = choose_core_includes()
    result = init_project(
        args.name, path=args.path, no_scry=no_scry, core_includes=core_includes
    )
    if result["ok"]:
        print(result["message"])
    else:
        print(result["message"], file=sys.stderr)
        sys.exit(1)
