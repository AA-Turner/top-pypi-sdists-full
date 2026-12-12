"""Query layer for @executor log extraction (grep_execution) — appium sync twin.

Same contract as testmu (playwright) ``custom_execution_query``, but synchronous
(the appium world is sync) and in-process: LLM-authored parse code runs in a
restricted-builtins namespace against ``logs`` — a dict mapping executor id ->
the text of ``<cwd>/tmp/executor-<id>.log``. Backs the CUSTOM_EXECUTION_QUERY
node at replay/export.
"""

from __future__ import annotations

import os
import textwrap


def _restricted_builtins() -> dict:
    import builtins as _builtins
    names = (
        "None", "True", "False",
        "abs", "all", "any", "bool", "bytes", "chr", "dict", "dir",
        "divmod", "enumerate", "filter", "float", "format", "frozenset",
        "getattr", "hasattr", "hash", "hex", "int", "isinstance",
        "issubclass", "iter", "len", "list", "map", "max", "min",
        "next", "oct", "ord", "pow", "print", "range", "repr",
        "reversed", "round", "set", "slice", "sorted", "str", "sum",
        "tuple", "type", "vars", "zip",
        "ArithmeticError", "AssertionError", "AttributeError",
        "EOFError", "Exception", "FileNotFoundError", "FloatingPointError",
        "IOError", "ImportError", "IndexError", "KeyError", "LookupError",
        "MemoryError", "ModuleNotFoundError", "NameError", "NotImplemented",
        "NotImplementedError", "OSError", "OverflowError", "RecursionError",
        "RuntimeError", "StopIteration", "SyntaxError", "TypeError",
        "UnicodeDecodeError", "UnicodeEncodeError", "UnicodeError",
        "ValueError", "ZeroDivisionError",
    )
    return {name: getattr(_builtins, name) for name in names if hasattr(_builtins, name)}


def _custom_execution_query(code: str, logs: dict) -> str:
    """Run extraction code against a {id: text} dict; return the value string ("" on error)."""
    import json
    import math
    import re

    wrapped = textwrap.dedent(f"""\
def __extract__():
{textwrap.indent(code, '    ')}

__result__ = __extract__()
""")
    ns: dict = {
        "__builtins__": _restricted_builtins(),
        "json": json,
        "re": re,
        "math": math,
        "logs": dict(logs),
    }
    try:
        exec(compile(wrapped, "<custom-execution-extract>", "exec"), ns)
        raw = ns.get("__result__")
        return str(raw) if raw is not None else ""
    except Exception:
        return ""


def _resolve_logs(source_ids: list, cwd: str | None) -> dict:
    """Read <cwd>/tmp/executor-<id>.log for each id into {id: text}; raise on a miss."""
    workdir = cwd or os.getcwd()
    logs: dict = {}
    for sid in source_ids or []:
        path = os.path.join(workdir, "tmp", f"executor-{sid}.log")
        if not os.path.isfile(path):
            raise RuntimeError(f"custom_execution_query: log not found for id {sid!r}: {path}")
        with open(path, "r", encoding="utf-8", errors="replace") as fh:
            logs[sid] = fh.read()
    return logs


def custom_execution_query(code: str, source_ids: list, cwd: str | None = None) -> str:
    """Sync verb called by generated appium test code as
    ``testmu_appium.custom_execution_query(code=<code>, source_ids=[<id>...])``.

    Resolves the executor logs by id and returns the extracted string.
    """
    logs = _resolve_logs(source_ids, cwd)
    return _custom_execution_query(code, logs)
