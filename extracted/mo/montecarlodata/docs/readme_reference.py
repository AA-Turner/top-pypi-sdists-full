"""Write the CLI reference as ReadMe pages, so ReadMe's Ask AI can answer CLI questions.

Ask AI only answers from pages inside the ReadMe project, so the command reference that Sphinx
publishes at https://clidocs.getmontecarlo.com/ is also written as markdown for ReadMe's Git
sync. The pages come from the same click command tree and help text as that site.

Layout (one folder, replaced as a whole on every run):

    <out>/index.md              the root `montecarlo` command, its global options, every command
    <out>/<slug>.md             one page per top-level command, with all of its subcommands
    <out>/<slug>/index.md       a command whose page would be too long, listing its subcommands
    <out>/<slug>/<sub>.md       ...and one page per subcommand
    <out>/_order.yaml           page order, one file per folder

Usage:

    python docs/readme_reference.py --out <folder>

    # Add the folder to the parent folder's page order, if it isn't listed yet.
    python docs/readme_reference.py --add-to-order <parent>/_order.yaml --slug <slug> \
        [--after <slug>]
"""

from __future__ import annotations

import argparse
import inspect
import json
import re
import shutil
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional

import click

CLIDOCS_URL = "https://clidocs.getmontecarlo.com/"
INSTALL = "pip install montecarlodata"
# A command page bigger than this is split into one page per subcommand, so that each page stays
# small enough to be retrieved and cited on its own.
SPLIT_BYTES = 40_000
SUMMARY_CHARS = 250
GENERATED_NOTE = (
    "This page is generated from the CLI's help text on each release. "
    "Changes made in ReadMe are overwritten."
)


@dataclass
class Entry:
    """One visible command, in the order the CLI reference lists it."""

    path: str  # "montecarlo integrations add-snowflake"
    depth: int  # 0 for the root, 1 for a top-level command
    command: click.Command
    ctx: click.Context


def anchor(path: str) -> str:
    """The id Sphinx gives the command's section on clidocs, e.g. montecarlo-discovery."""
    return re.sub(r"[^a-z0-9]+", "-", path.lower()).strip("-")


def slug(path: str) -> str:
    # ReadMe slugs are unique across the project, and the v2 CLI's reference has commands with the
    # same names (e.g. `montecarlo configure`), so v1's slugs carry the version.
    return "cli-v1-" + anchor(path)


def mdx_escape(text: str) -> str:
    """Escape <, >, { and } outside `code spans`, since ReadMe renders pages as MDX."""
    parts = re.split(r"(`[^`]*`)", text)
    for i in range(0, len(parts), 2):
        parts[i] = (
            parts[i]
            .replace("<", "&lt;")
            .replace(">", "&gt;")
            .replace("{", "&#123;")
            .replace("}", "&#125;")
        )
    return "".join(parts)


def one_line(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def help_paragraphs(text: Optional[str]) -> List[str]:
    """Help text as plain paragraphs. A click "\\b" paragraph keeps its line breaks."""
    if not text:
        return []
    text = inspect.cleandoc(text.split("\f")[0])
    out = []
    for para in re.split(r"\n\s*\n", text):
        if para.startswith("\b"):
            out.append("```text\n" + para[1:].strip("\n") + "\n```")
        elif para.strip():
            out.append(mdx_escape(one_line(para)))
    return out


def summary(command: click.Command) -> str:
    """The first help paragraph, cut at a word boundary, for lists of commands."""
    plain = next((p for p in help_paragraphs(command.help) if not p.startswith("```")), "")
    plain = plain.replace("&lt;", "<").replace("&gt;", ">")
    plain = plain.replace("&#123;", "{").replace("&#125;", "}")
    if len(plain) <= SUMMARY_CHARS:
        return plain
    return plain[: SUMMARY_CHARS - 3].rsplit(" ", 1)[0] + "..."


def option_line(option: click.Option) -> str:
    names = ", ".join(option.opts)
    if option.secondary_opts:
        names += " / " + ", ".join(option.secondary_opts)
    if not option.is_flag and not option.count:
        names += f" <{option.metavar or option.name}>"
    details = []
    if option.required:
        details.append("**Required**")
    if option.help:
        details.append(mdx_escape(one_line(option.help)))
    if isinstance(option.type, click.Choice):
        details.append("Options: " + " | ".join(f"`{c}`" for c in option.type.choices) + ".")
    if option.show_default and option.default is not None and not callable(option.default):
        shown = option.show_default if isinstance(option.show_default, str) else option.default
        details.append(f"Default: `{shown}`.")
    if option.envvar:
        envvars = [option.envvar] if isinstance(option.envvar, str) else list(option.envvar)
        details.append("Environment variable: " + ", ".join(f"`{e}`" for e in envvars) + ".")
    line = f"- `{names}`"
    return line + (": " + " ".join(details) if details else "")


def argument_line(argument: click.Argument) -> str:
    kind = "Required" if argument.required else "Optional"
    multiple = ", can be repeated" if argument.nargs != 1 else ""
    return f"- `{argument.human_readable_name}`: {kind} argument{multiple}."


def command_body(entry: Entry) -> str:
    """Help text, usage, options and arguments of one command, without headings."""
    command, ctx = entry.command, entry.ctx
    blocks = help_paragraphs(command.help)
    usage = " ".join([ctx.command_path] + command.collect_usage_pieces(ctx))
    blocks.append(f"```shell\n{usage}\n```")
    options = [
        option_line(p)
        for p in command.params
        if isinstance(p, click.Option) and not getattr(p, "hidden", False)
    ]
    if options:
        blocks.append("**Options**\n\n" + "\n".join(options))
    arguments = [argument_line(p) for p in command.params if isinstance(p, click.Argument)]
    if arguments:
        blocks.append("**Arguments**\n\n" + "\n".join(arguments))
    return "\n\n".join(blocks)


def walk(command: click.Command, ctx: click.Context, depth: int) -> List[Entry]:
    """Every visible command under `command`, depth first, in the order click lists them."""
    entries = [Entry(ctx.command_path, depth, command, ctx)]
    if isinstance(command, click.Group):
        for name in command.list_commands(ctx):
            sub = command.get_command(ctx, name)
            if sub is None or sub.hidden:
                continue
            sub_ctx = click.Context(sub, info_name=name, parent=ctx)
            entries.extend(walk(sub, sub_ctx, depth + 1))
    return entries


def frontmatter(title: str) -> str:
    # No excerpt: ReadMe shows it under the title, and the page already opens with the same
    # help text, so every page would repeat its first paragraph.
    return "\n".join(["---", f"title: {json.dumps(title)}", "hidden: false", "---"])


# Link text stays plain: ReadMe styles a link whose text is a `code span` as code, so it doesn't
# look like a link.
def source_line(path: str) -> str:
    return f"Source: [{path} in the CLI reference]({CLIDOCS_URL}#{anchor(path)})"


def page(title: str, parts: List[str], path: str) -> str:
    body = "\n\n".join(p for p in parts if p)
    text = f"{frontmatter(title)}\n\n{body}\n\n{source_line(path)}\n\n*{GENERATED_NOTE}*\n"
    # Some defaults are paths under the home folder of whoever builds the pages (e.g. the
    # --config-path help); show them the way a reader would see them on their own machine.
    return text.replace(str(Path.home()), "~")


def link_list(entries: List[Entry], target) -> str:
    lines = []
    for e in entries:
        text = summary(e.command)
        lines.append(f"- [{e.path}](doc:{target(e)})" + (f": {mdx_escape(text)}" if text else ""))
    return "\n".join(lines)


def order_file(slugs: List[str]) -> str:
    return "".join(f"- {s}\n" for s in slugs)


def build_pages(root: click.Command, prog: str = "montecarlo") -> Dict[str, str]:
    """Map of file path (relative to the output folder) to file content."""
    root_ctx = click.Context(root, info_name=prog)
    entries = walk(root, root_ctx, 0)
    top = [e for e in entries if e.depth == 1]
    files: Dict[str, str] = {}

    files["index.md"] = page(
        "v1",
        [
            f"This is the reference for v1 of the Monte Carlo CLI: the Python CLI, the `{prog}` "
            f"command installed with `{INSTALL}`. This page covers the root command and its global "
            "options, and lists every command; each command has its own page. v2 is the newer CLI "
            "built on REST API v2, with [its own reference](https://clidocs.getmontecarlo.com/v2/index.html).",
            command_body(entries[0]),
            "**Commands**\n\n" + link_list(top, lambda e: slug(e.path)),
        ],
        prog,
    )

    for group in top:
        start = entries.index(group)
        below = []
        for e in entries[start + 1 :]:
            if e.depth <= group.depth:
                break
            below.append(e)
        intro = (
            f"`{group.path}` is part of v1 of the Monte Carlo CLI, the Python CLI (`{prog}`, "
            f"installed with `{INSTALL}`). This page covers "
            + ("its subcommands, usage and options." if below else "its usage and options.")
        )
        title = f"{group.path} (CLI v1)"
        sections = [
            f"{'#' * min(e.depth + 1, 4)} `{e.path}`\n\n{command_body(e)}\n\n{source_line(e.path)}"
            for e in below
        ]
        whole = page(title, [intro, command_body(group)] + sections, group.path)
        if len(whole.encode()) <= SPLIT_BYTES:
            files[f"{slug(group.path)}.md"] = whole
            continue

        # Too long to retrieve well: the command page lists its subcommands, which get a page each.
        files[f"{slug(group.path)}/index.md"] = page(
            title,
            [
                intro,
                command_body(group),
                "**Subcommands** (each has its own page)\n\n"
                + link_list(below, lambda e: slug(e.path)),
            ],
            group.path,
        )
        for e in below:
            files[f"{slug(group.path)}/{slug(e.path)}.md"] = page(
                f"{e.path} (CLI v1)",
                [
                    f"`{e.path}` is a command of v1 of the Monte Carlo CLI, the Python CLI "
                    f"(`montecarlodata`), in the `{group.path}` group.",
                    command_body(e),
                ],
                e.path,
            )
        files[f"{slug(group.path)}/_order.yaml"] = order_file([slug(e.path) for e in below])

    files["_order.yaml"] = order_file([slug(e.path) for e in top])
    return files


def write_pages(files: Dict[str, str], out: Path) -> None:
    """Replace `out` with `files`, refusing to remove a folder this script didn't write."""
    if out.exists():
        index = out / "index.md"
        ours = index.is_file() and GENERATED_NOTE in index.read_text(encoding="utf-8")
        if any(out.iterdir()) and not ours:
            raise SystemExit(
                f"{out} is not empty and wasn't written by this script; not replacing it."
            )
        shutil.rmtree(out)
    for rel, content in files.items():
        target = out / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")


def _entry_name(line: str) -> str:
    name = line.strip()
    if name.startswith("-"):
        name = name[1:].strip()
    return name.strip("'\"")


def add_to_order(path: Path, slug: str, after: Optional[str] = None) -> bool:
    """List `slug` in the `_order.yaml` at `path`, after `after` if given and present, else last.

    Returns False, leaving the file alone, when `slug` is already listed.
    """
    if not path.is_file():
        raise SystemExit(f"{path} does not exist; can't add {slug} to it.")
    lines = path.read_text(encoding="utf-8").splitlines()
    names = [_entry_name(line) for line in lines]
    if slug in names:
        return False
    at = names.index(after) + 1 if after in names else len(lines)
    lines.insert(at, f"- {slug}")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return True


def main(argv: Optional[List[str]] = None) -> None:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--out", type=Path, help="folder to write the pages into")
    mode.add_argument("--add-to-order", type=Path, help="_order.yaml to list --slug in")
    parser.add_argument("--slug", help="with --add-to-order: the entry to add")
    parser.add_argument("--after", help="with --add-to-order: the entry to add it after, if any")
    args = parser.parse_args(argv)

    if args.add_to_order:
        if not args.slug:
            parser.error("--add-to-order requires --slug")
        added = add_to_order(args.add_to_order, args.slug, args.after)
        verb = "added to" if added else "already listed in"
        print(f"{args.slug} {verb} {args.add_to_order}", file=sys.stderr)
        return

    from montecarlodata.cli import entry_point

    files = build_pages(entry_point)
    write_pages(files, args.out)
    pages = [f for f in files if f.endswith(".md")]
    sizes = sorted(len(files[f].encode()) for f in pages)
    print(
        json.dumps(
            {
                "pages": len(pages),
                "total_kb": round(sum(sizes) / 1e3),
                "max_kb": round(sizes[-1] / 1e3, 1),
            }
        ),
        file=sys.stderr,
    )


if __name__ == "__main__":
    main()
