"""reflect docs — CLI formatting layer."""
from __future__ import annotations

import os
import subprocess
import sys
from types import SimpleNamespace

from agent.cli.ops.docs import list_docs, find_doc


def format_index_result(res: dict) -> list[str]:
    """Lines printed by `reflect docs index`; the first is the status."""
    lines = [res["status"]]
    n = len(res["links"])
    lines.append(f"  agent/reflect-docs: {n} entries, "
                 f"{len(res['changed'])} created or repaired, "
                 f"{len(res['removed'])} removed")
    for name in res["blocked"]:
        lines.append(f"  not linked, a real file or folder is there: "
                     f"agent/reflect-docs/{name}")
    if res["status"] == "scry missing":
        lines.append("  scry is not on PATH: install it with "
                     "`uv tool install scry-mcp`, then run "
                     "`reflect docs index` again")
    elif res["surfaced"]:
        lines.append("  scry surface: ok")
    if res["error"]:
        lines.append(f"  {res['error']}")
    if res["hint"]:
        lines.append(f"  {res['hint']}")
    return lines


def cmd_docs_index() -> None:
    """Link the shipped docs into this project and index them."""
    from agent.cli.ops.docs_index import index_docs
    from agent.lib.root import resolve_project_root

    res = index_docs(resolve_project_root())
    print("\n".join(format_index_result(res)))
    if res["error"]:
        raise SystemExit(1)


def format_where_result(res: dict) -> list[str]:
    """Lines printed by `reflect docs where`; the first is the path to open."""
    moved = res["moved"]
    lines = []
    if res["at"]:
        lines.append(res["at"])
        if res["file"] and res["at"] != res["asked"]:
            lines.append(f"  file: {res['file']}")
    else:
        lines.append(f"not found: {res['asked']}")
    if moved:
        note = f"  moved from {moved['old']} to {moved['new']}"
        if moved["date"]:
            note += f" on {moved['date']}"
        if moved["id"]:
            note += f" ({moved['id']})"
        lines.append(note)
    return lines


def cmd_docs_where(path: str) -> None:
    """Say where the file an old path names is now; exit 1 when nowhere."""
    from agent.cli.ops.docs import where_doc
    from agent.lib.root import resolve_project_root

    res = where_doc(resolve_project_root(), path)
    print("\n".join(format_where_result(res)))
    if res["at"] is None:
        raise SystemExit(1)


def cmd_docs(args: SimpleNamespace) -> None:
    """View reflect documentation."""
    if args.topic == "index" and not args.list_all and not args.path_only:
        cmd_docs_index()
        return

    where = getattr(args, "where_path", None)
    if args.topic == "where" and not args.list_all:
        if not where:
            print("Usage: reflect docs where <path>", file=sys.stderr)
            raise SystemExit(1)
        cmd_docs_where(where)
        return
    if where:
        print(f"Unexpected argument: {where}", file=sys.stderr)
        raise SystemExit(2)

    if args.list_all:
        topics = list_docs()
        if not topics:
            print("No docs found.")
            return
        print("Available docs:")
        for t in topics:
            print(f"  {t}")
        return

    if not args.topic:
        print("Usage: reflect docs <topic> or --list to see all docs", file=sys.stderr)
        raise SystemExit(1)

    doc_path = find_doc(args.topic)
    if doc_path is None:
        topics = list_docs()
        print(f"No docs found for '{args.topic}'.", file=sys.stderr)
        if topics:
            print("Available docs:", file=sys.stderr)
            for t in topics:
                print(f"  {t}", file=sys.stderr)
        raise SystemExit(1)

    if args.path_only:
        print(doc_path)
        return

    # Open in pager
    pager = os.environ.get("PAGER", "less")
    try:
        subprocess.run([pager, str(doc_path)])
    except FileNotFoundError:
        # Fallback: just print
        print(doc_path.read_text())
