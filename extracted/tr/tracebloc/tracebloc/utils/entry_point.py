"""The error for a model file that has no ``MyModel`` entry point.

Worked out from the file's source with ``ast``, never by running it: the
``main_class`` / ``main_method`` it declares and the top-level classes and
functions it defines, so the message names what was looked for and what the
file has instead.
"""

from __future__ import annotations

import ast
import os

_KINDS = {"main_class": "class", "main_method": "function"}
_PLURALS = {"class": "classes", "function": "functions"}
_NAMES_SHOWN = 6


def missing_entry_point_message(path: str, filename: str = "") -> str:
    """Why the module at ``path`` exposes no ``MyModel``, and what to change.

    ``filename`` is the name the user uploaded, when it differs from ``path``'s.
    """
    shown = filename or os.path.basename(path)
    try:
        with open(path, "r", encoding="utf-8-sig") as source:
            tree = ast.parse(source.read())
    except (OSError, SyntaxError, ValueError):
        tree = None
    if tree is None:
        return (
            f"Model file '{shown}' does not define an entry point. Add a "
            f"`MyModel` function or class that builds and returns your model."
        )
    defined: dict[str, list[str]] = {
        "main_class": [n.name for n in tree.body if isinstance(n, ast.ClassDef)],
        "main_method": [
            n.name
            for n in tree.body
            if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))
        ],
    }
    listing = _listing(defined)
    for key, target in _declared_entry_points(tree).items():
        kind = _KINDS[key]
        if target in defined[key]:
            return (
                f"{key} = {target!r} names {kind} {target}, but it was not "
                f"renamed to MyModel. Rename the {kind} to MyModel in the file."
            )
        other = next(k for k in _KINDS if k != key)
        if target in defined[other]:
            return (
                f"{key} = {target!r} names a {_KINDS[other]}: replace that "
                f"line with {other} = {target!r}."
            )
        return (
            f"{key} = {target!r} names no top-level {kind} in the file. "
            f"It defines {listing}. Set {key} to the {kind} that builds your "
            f"model, or {other} to a {_KINDS[other]}."
        )
    example = next(
        (f"`{key} = {names[0]!r}`" for key, names in defined.items() if names),
        None,
    )
    fix = f", or declare it, e.g. {example}" if example else ""
    return (
        f"Model file '{shown}' has no `MyModel` entry point and declares no "
        f"`main_class` or `main_method`. It defines {listing}. Name the class "
        f"or function that builds your model MyModel{fix}."
    )


def _declared_entry_points(tree: ast.Module) -> dict[str, str]:
    """``{"main_class": name, "main_method": name}`` for each one the module
    assigns at top level, last assignment winning, as the rewriter reads it."""
    declared: dict[str, str] = {}
    for node in tree.body:
        if not (isinstance(node, ast.Assign) and len(node.targets) == 1):
            continue
        target = node.targets[0]
        if not (isinstance(target, ast.Name) and target.id in _KINDS):
            continue
        value = node.value
        if isinstance(value, ast.Constant) and isinstance(value.value, str):
            name = value.value
        elif isinstance(value, ast.Name):
            name = value.id
        else:
            continue
        declared.pop(target.id, None)
        if name:
            declared[target.id] = name
    return declared


def _listing(defined: dict[str, list[str]]) -> str:
    parts: list[str] = []
    for key, names in defined.items():
        if names:
            kind = _KINDS[key] if len(names) == 1 else _PLURALS[_KINDS[key]]
            more = ", …" if len(names) > _NAMES_SHOWN else ""
            parts.append(f"{kind} {', '.join(names[:_NAMES_SHOWN])}{more}")
    return "; ".join(parts) if parts else "no top-level class or function"
