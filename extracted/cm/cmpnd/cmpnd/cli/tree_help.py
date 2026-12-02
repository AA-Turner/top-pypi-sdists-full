"""Recursive command-tree help for the cmpnd CLI.

Argparse only lists a parser's *immediate* subcommands, so a nested group like
``cmpnd valsets`` hides ``entries create`` / ``entries list`` / ``entries
delete`` one level down — the surface is there but undiscoverable without
drilling in parser by parser. ``TreeHelpParser`` replaces that one-level listing
with the full descendant set, so ``<command> --help`` shows everything under it
at once.

Each row is the command's **full path** (``valsets entries create``), indented
two spaces per level. The indent makes the hierarchy scannable; the repeated
words — unlike ``├─`` glyph decoration — can be copied straight into a shell.
Depth-first order keeps a group's children directly beneath it.

The class propagates for free: ``ArgumentParser.add_subparsers`` defaults its
``parser_class`` to ``type(self)``, so making the root parser a
``TreeHelpParser`` makes every group and subgroup one too.
"""

from __future__ import annotations

import argparse
import re
from typing import Any, NoReturn

_MAX_LABEL = 40


def _subparsers_action(parser: argparse.ArgumentParser) -> argparse._SubParsersAction[Any] | None:
    for action in parser._actions:
        if isinstance(action, argparse._SubParsersAction):
            return action
    return None


def _path(prog: str) -> str:
    """The command path minus the binary name: 'cmpnd valsets create' → 'valsets create'."""
    parts = prog.split(" ", 1)
    return parts[1] if len(parts) > 1 else prog


def _walk(parser: argparse.ArgumentParser, depth: int, out: list[tuple[int, str, str]]) -> None:
    action = _subparsers_action(parser)
    if action is None:
        return
    helps = {ca.dest: (ca.help or "") for ca in action._choices_actions}
    seen: set[int] = set()
    for name, sub in action.choices.items():
        # Aliases point at the same parser object as their canonical name; list
        # each command once, under the name argparse recorded help for.
        if id(sub) in seen or name not in helps:
            continue
        seen.add(id(sub))
        out.append((depth, _path(sub.prog), helps[name]))
        _walk(sub, depth + 1, out)


def format_command_tree(parser: argparse.ArgumentParser) -> str:
    """Render the full nested subcommand set under ``parser`` (empty if none).

    Each line is the copy-pasteable command path, indented by depth, followed by
    its help.
    """
    out: list[tuple[int, str, str]] = []
    _walk(parser, 0, out)
    if not out:
        return ""
    labels = ["  " * depth + path for depth, path, _ in out]
    width = min(max(len(label) for label in labels), _MAX_LABEL)
    lines = ["commands:"]
    for label, (_, _, help_text) in zip(labels, out):
        lines.append(f"  {label.ljust(width)}  {help_text}".rstrip() if help_text else f"  {label}")
    return "\n".join(lines)


def _commands_named(parser: argparse.ArgumentParser, word: str) -> list[str]:
    """The full paths of the commands below ``parser``'s own children whose last word is ``word``."""
    out: list[tuple[int, str, str]] = []
    _walk(parser, 0, out)
    return [path for depth, path, _ in out if depth > 0 and path.rsplit(" ", 1)[-1] == word]


class TreeHelpParser(argparse.ArgumentParser):
    """An ``ArgumentParser`` whose ``--help`` lists the full nested command set."""

    def error(self, message: str) -> NoReturn:
        """Refuse as argparse does, and name the group that holds a command typed without it.

        ``cmpnd tags`` is no command, but ``cmpnd programs tags`` is, so the refusal
        points there rather than leaving the user to search the tree.
        """
        choice = re.search(r"invalid choice: '([^']+)'", message)
        if choice is not None:
            paths = _commands_named(self, choice.group(1))
            if paths:
                prefix = self.prog.split(" ", 1)[0]
                message += ". Did you mean " + " or ".join(f"`{prefix} {path}`" for path in paths) + "?"
        super().error(message)

    def format_help(self) -> str:
        # Drop the subparsers action from its body group so argparse's own
        # one-level subcommand listing is omitted, while usage (built from
        # self._actions) still shows the command placeholder. The full-path list
        # below replaces the listing with the complete descendant set. The action
        # is restored at its original index, so the mutation never leaks.
        action = _subparsers_action(self)
        removed: tuple[Any, int, argparse.Action] | None = None
        if action is not None:
            for group in self._action_groups:
                if action in group._group_actions:
                    idx = group._group_actions.index(action)
                    group._group_actions.remove(action)
                    removed = (group, idx, action)
                    break
        base = super().format_help()
        if removed is not None:
            group, idx, act = removed
            group._group_actions.insert(idx, act)
        tree = format_command_tree(self)
        return f"{base}\n{tree}\n" if tree else base
