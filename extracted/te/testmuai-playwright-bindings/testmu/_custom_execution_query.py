"""Query sandbox for @executor log extraction (grep_execution).

Twin of api_calls.py: LLM-authored extraction code runs in a pre-spawned
single-worker process pool with the same restricted-builtins namespace. The
sandbox object is ``logs`` — a dict mapping executor id -> the text of
the executor log (``testmu._executor_log``) — so one extraction may combine several logs
(``logs['seed']``). Backs the CUSTOM_EXECUTION_QUERY node at replay/export.
"""

from __future__ import annotations

import concurrent.futures
import os
import textwrap
import traceback

import multiprocessing as _mp

from testmu._devtools_types import DevtoolsQueryResult
from testmu._executor_log import executor_log_path

try:
    _ctx = _mp.get_context("forkserver")
except ValueError:
    _ctx = _mp.get_context("spawn")

_executor = concurrent.futures.ProcessPoolExecutor(max_workers=1, mp_context=_ctx)

import atexit as _atexit
_atexit.register(lambda: _executor.shutdown(wait=False, cancel_futures=True))


def _run_in_worker(code: str, logs: dict) -> tuple[str, str]:
    """Runs in a pre-spawned worker process — fully isolated."""
    import json
    import math
    import re

    wrapped = textwrap.dedent(f"""\
def __extract__():
{textwrap.indent(code, '    ')}

__result__ = __extract__()
""")
    try:
        import builtins as _builtins
        _allowed_builtins = {
            name: getattr(_builtins, name)
            for name in (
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
            if hasattr(_builtins, name)
        }
        ns: dict = {
            "__builtins__": _allowed_builtins,
            "json": json,
            "re": re,
            "math": math,
            "logs": dict(logs),
        }
        exec(compile(wrapped, "<custom-execution-extract>", "exec"), ns)
        raw = ns.get("__result__")
        return ("ok", str(raw) if raw is not None else "")
    except Exception:
        return ("err", traceback.format_exc())


def _custom_execution_query(
    code: str,
    logs: dict,
    timeout_sec: float = 2.0,
) -> DevtoolsQueryResult:
    """Raw sandbox executor — runs extraction code against a {id: text} dict.

    Private; same shape as ``_api_calls_query``. The public async wrapper
    ``custom_execution_query`` (below) resolves log files by id and is what
    generated test code calls.
    """
    try:
        future = _executor.submit(_run_in_worker, code, dict(logs))
        tag, val = future.result(timeout=timeout_sec)
    except concurrent.futures.TimeoutError:
        _replace_executor()
        return DevtoolsQueryResult(success=False, error="Execution timeout: code exceeded time limit")
    except concurrent.futures.BrokenExecutor:
        _replace_executor()
        return DevtoolsQueryResult(success=False, error="Executor crashed — replaced")
    except Exception as exc:
        return DevtoolsQueryResult(success=False, error=str(exc))

    if tag == "ok":
        return DevtoolsQueryResult(success=True, value=val)
    return DevtoolsQueryResult(success=False, error=val)


def _resolve_logs(source_ids: list, cwd: str | None) -> dict:
    """Read the executor log for each id into {id: text}.

    The path is resolved by the shared rule (spec §5.2 — OS temp by default,
    overridable via KANE_EXECUTOR_LOG_DIR), the SAME rule `execute_custom_script`
    writes with, so write and read agree with no shared state. `cwd` is accepted
    for backward compatibility but no longer selects the log location.

    Raises RuntimeError on a missing log — at replay the CUSTOM_EXECUTION_QUERY
    always runs after the executor step regenerated the file, so a miss is a
    real error, not empty data.
    """
    logs: dict = {}
    for sid in source_ids or []:
        path = executor_log_path(sid)
        if not os.path.isfile(path):
            raise RuntimeError(f"custom_execution_query: log not found for id {sid!r}: {path}")
        with open(path, "r", encoding="utf-8", errors="replace") as fh:
            logs[sid] = fh.read()
    return logs


async def custom_execution_query(code: str, source_ids: list, cwd: str | None = None) -> str:
    """Async wrapper called by generated test code as
    ``testmu.custom_execution_query(code=<code>, source_ids=[<id>...])``.

    Resolves the executor logs by id and returns the extracted string
    ("" on a sandbox failure) — not a ``DevtoolsQueryResult`` — so the output
    variable receives the value.
    """
    logs = _resolve_logs(source_ids, cwd)
    result = _custom_execution_query(code, logs)
    return result.value if result.success else ""


def _replace_executor() -> None:
    """Kill stuck workers and create a fresh pool."""
    global _executor
    for pid, proc in list(_executor._processes.items()):
        proc.terminate()
    _executor.shutdown(wait=False, cancel_futures=True)
    _executor = concurrent.futures.ProcessPoolExecutor(max_workers=1, mp_context=_ctx)
