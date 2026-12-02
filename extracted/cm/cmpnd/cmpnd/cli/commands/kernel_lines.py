"""`cmpnd kernel-lines`: the DSPy minors a deployed program can run on.

    cmpnd kernel-lines list --text

Each line, such as ``dspy-3.5``, runs one DSPy minor's newest patch. ``cmpnd deploy
--dspy 3.5`` puts a new version on a line, and ``cmpnd deployments redeploy <version>
--dspy 3.5`` moves an existing version's program to one. A deprecated line keeps
running the versions already on it until it retires, and takes no new ones.
"""

from __future__ import annotations

import argparse
import typing

from ... import kernel_lines
from .. import api_client, views


def register(subparsers: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    parser = subparsers.add_parser("kernel-lines", help="List the DSPy minors deployed programs can run on")
    sub = parser.add_subparsers(dest="action")
    listing = sub.add_parser("list", help="List the kernel lines the platform offers")
    views.add_text_flag(listing)
    listing.set_defaults(func=handle_list)


def handle_list(client: api_client.ApiClient, args: typing.Any) -> typing.Any:
    payload = client.get(kernel_lines.ROUTE)
    if not getattr(args, "text", False):
        return payload
    lines = kernel_lines.lines_from_listing(payload)
    if not lines:
        print("The platform lists no kernel lines.")
        return None
    header = ("LINE", "DSPY", "STATE", "NEW VERSIONS", "NOTE")
    rows: list[tuple[str, ...]] = [header]
    for line in lines:
        rows.append(
            (
                line.id,
                line.dspy_version or line.dspy_minor,
                line.state,
                "yes" if line.selectable else "no",
                _note(line),
            )
        )
    widths = [max(len(row[i]) for row in rows) for i in range(len(header))]
    for row in rows:
        print("  ".join(cell.ljust(widths[i]) for i, cell in enumerate(row)).rstrip())
    return None


def _note(line: kernel_lines.KernelLine) -> str:
    if line.state == "retired":
        return f"retired {line.retired_on}" if line.retired_on else "retired"
    if line.state == "deprecated":
        return f"retires {line.retires_on}" if line.retires_on else "will retire"
    return "default" if line.default else ""
