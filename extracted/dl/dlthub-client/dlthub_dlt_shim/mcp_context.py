"""The arguments and the telemetry decorator of the MCP tools.

The arguments are `environment` and `profile`, for the tools that work with a remote
workspace. On dlt 1.33 and later, the MCP server of dlt runs each call with the
profile that they select. Only the modules that define tools import this module,
because the import loads the MCP server context of dlt.
"""

# Python internals
import functools
import importlib
import inspect
from collections.abc import Callable
from typing import Any, TypeVar, cast

# Current package
from dlthub_dlt_shim import HAS_ENVIRONMENTS

TFun = TypeVar("TFun", bound=Callable[..., Any])

if HAS_ENVIRONMENTS:
    # Other libraries
    from dlt._workspace.mcp.context import (
        TEnvironmentArgument,
        TProfileArgument,
        with_mcp_tool_telemetry,
    )
else:
    # Other libraries
    from dlt.common.exceptions import MissingDependencyException

    _with_dlt_tool_telemetry: Callable[..., Callable[[Any], Any]] | None
    try:
        # Other libraries
        from dlt._workspace.mcp.context import (
            with_mcp_tool_telemetry as _with_dlt_tool_telemetry,
        )
    except MissingDependencyException:
        # dlt before 1.33 loads its MCP server, and so fastmcp, with the context module
        _with_dlt_tool_telemetry = None

    # the docstring of a tool describes the argument
    TEnvironmentArgument = str | None
    TProfileArgument = str | None

    def with_mcp_tool_telemetry(**extra_props: Any) -> Callable[[TFun], TFun]:
        """Return the telemetry decorator of dlt, for dlt before 1.33.

        The decorator reloads the run context for each call and sends telemetry, when
        `fastmcp` is installed. On such a dlt, the server cannot select a profile for a
        call. A call fails when it names `environment`, or names `profile` on a tool
        without `environment`.
        """

        def decorator(fn: TFun) -> TFun:
            signature = inspect.signature(fn)
            # the `profile` of a tool with an `environment` reaches the tool as it is
            selects = (
                {"environment"}
                if "environment" in signature.parameters
                else {"profile"} & set(signature.parameters)
            )

            @functools.wraps(fn)
            def wrapper(*args: Any, **kwargs: Any) -> Any:
                if selects:
                    arguments = signature.bind_partial(*args, **kwargs).arguments
                    for name in sorted(selects):
                        if arguments.get(name) is not None:
                            raise create_tool_error_for_old_dlt(name)
                return fn(*args, **kwargs)

            if _with_dlt_tool_telemetry is None:
                return cast(TFun, wrapper)
            return cast(TFun, _with_dlt_tool_telemetry(**extra_props)(wrapper))

        return decorator


def create_tool_error_for_old_dlt(argument: str) -> Exception:
    """Return the error of a call that names `argument` on dlt before 1.33."""
    return _create_tool_error(
        f"The `{argument}` argument needs dlt 1.33 or later, which declares profiles and"
        " environments. Call the tool without it."
    )


def _create_tool_error(message: str) -> Exception:
    try:
        module = importlib.import_module("fastmcp.exceptions")
    except ImportError:
        return RuntimeError(message)
    return cast(Exception, module.ToolError(message))


__all__ = [
    "TEnvironmentArgument",
    "TProfileArgument",
    "create_tool_error_for_old_dlt",
    "with_mcp_tool_telemetry",
]
