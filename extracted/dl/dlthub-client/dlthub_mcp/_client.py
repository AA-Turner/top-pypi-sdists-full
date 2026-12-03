"""The workspace that the tools read.

Each call resolves it from the environment that the call activated, and reconnects
when it changes.
"""

from __future__ import annotations

# Python internals
import importlib
import os
import threading
from contextlib import suppress
from functools import wraps
from typing import TYPE_CHECKING, Any, Callable, Optional, TypeVar, cast

if TYPE_CHECKING:
    # Current package
    from dlthub_sdk import Runtime, Sync, Workspace

F = TypeVar("F", bound=Callable[..., Any])

_lock = threading.Lock()
_runtime: Optional["Runtime[Sync]"] = None
_workspace: Optional["Workspace[Sync]"] = None
#: Whether the held credential is the login the CLI stores, which it can renew.
#: An API key and a runner-injected token cannot be renewed from here.
_stored_login = False
#: Whether that credential was refused, so the next connect re-reads the config
#: rather than trusting what this process resolved before the refusal.
_refused = False


def tool_error(message: str) -> Exception:
    """Build a ``ToolError``, whose message the MCP host passes to the agent unchanged.

    fastmcp belongs to whoever runs the server, so it is looked up rather than
    imported.

    Args:
        message: What the agent should be told.

    Returns:
        A ``ToolError``, or a plain ``RuntimeError`` when fastmcp is absent.
    """
    try:
        module = importlib.import_module("fastmcp.exceptions")
    except ImportError:
        return RuntimeError(message)
    return cast(Exception, module.ToolError(message))


def setting(attr: str) -> Optional[str]:
    """Read one runtime setting as dlt resolves it, as the CLI does.

    The remote workspace (`workspace_id`) is the one of the environment that the call
    activated. The other settings, such as the credential, the API URL and the
    organization, are not set per environment. The `RUNTIME__*` variables of a job
    run take precedence over the settings files deployed with the code.

    Args:
        attr: Field on the workspace runtime config.

    Returns:
        The value, or ``None`` when dlt resolves none.
    """
    # Current package
    from dlthub_dlt_shim import get_remote_workspace_id, run_context_active

    if attr == "workspace_id":
        value = get_remote_workspace_id()
    else:
        value = getattr(run_context_active().runtime_config, attr, None)
    return str(value) if value else None


def reread_config() -> None:
    """Re-resolve dlt's config, so a login refreshed on disk becomes visible.

    A run context resolves its config once and keeps it for the whole process. A JWT
    that another CLI command wrote stays invisible until this function runs.
    """
    # Current package
    from dlthub_dlt_shim.workspace import Container, PluggableRunContext

    # Best effort: a failure here costs a stale read, and the caller is already
    # reporting something else.
    with suppress(Exception):
        Container()[PluggableRunContext].reload_providers()


def workspace() -> "Workspace[Sync]":
    """Return the workspace this call serves, connecting when it changes.

    The credential and the URL come from the `[runtime]` config, as dlt resolves it.
    The workspace comes from the environment that the call activated. The
    `RUNTIME__*` variables of a job run take precedence over the settings files. An
    API key takes precedence over a token.

    Returns:
        The workspace, cached along with its connections until a call resolves
        another one.

    Raises:
        Exception: A ``ToolError`` naming whichever of the credential and the
            workspace is missing.
    """
    global _runtime, _workspace, _stored_login, _refused
    with _lock:
        if _workspace is not None and _workspace.id != setting("workspace_id"):
            _workspace = None
        if _workspace is None:
            if _refused:
                # A CLI command can refresh the login on disk after the refusal, and
                # a run context resolves its config only once.
                reread_config()
                _refused = False
            # Current package
            import dlthub_sdk
            from dlthub_mcp.version import USER_AGENT

            key = setting("api_key")
            token = key or setting("auth_token")
            workspace_id = setting("workspace_id")
            if not token or not workspace_id:
                # Named separately: "no credential" and "no workspace" have
                # different fixes, and reporting both reads as "not logged in".
                missing = (
                    "no runtime credential (RUNTIME__API_KEY or RUNTIME__AUTH_TOKEN)"
                    if not token
                    else "no workspace (RUNTIME__WORKSPACE_ID)"
                )
                raise tool_error(
                    f"This process has {missing}. A job run on the runtime sets "
                    "both. On a developer machine, connect a workspace with "
                    "`dlthub workspace connect`."
                )
            # Omitted rather than defaulted here: `connect` owns the default.
            base_url = setting("api_base_url")
            headers = {"User-Agent": USER_AGENT}
            runtime = (
                dlthub_sdk.connect(token=token, base_url=base_url, headers=headers)
                if base_url
                else dlthub_sdk.connect(token=token, headers=headers)
            )
            # the resolved value does not say where it came from, and only a login
            # stored on this machine can be refreshed
            _stored_login = not key and not os.environ.get("RUNTIME__AUTH_TOKEN")
            _runtime = runtime
            _workspace = runtime.workspaces.get(id=workspace_id)
        return _workspace


def runtime() -> "Runtime[Sync]":
    """Return the connection the workspace was reached through.

    Returns:
        The runtime, for the few reads that are not workspace scoped.
    """
    workspace()
    assert _runtime is not None
    return _runtime


def reset(refused: bool = False) -> None:
    """Drop the cached workspace so the next call re-reads the environment.

    Args:
        refused: Whether the credential was refused, in which case the next
            connect also re-reads dlt's config, where a refreshed login lands.
    """
    global _runtime, _workspace, _stored_login, _refused
    with _lock:
        _runtime = None
        _workspace = None
        _stored_login = False
        _refused = refused


def rejected(detail: str) -> str:
    """Drop the refused credential and name what would replace it.

    Args:
        detail: What the runtime said about the credential.

    Returns:
        The detail, followed by the fix for the credential this process holds.
    """
    stored = _stored_login
    # The re-read is deferred to the next connect: the login is refreshed after
    # this message is read, not before.
    reset(refused=stored)
    if not stored:
        return (
            f"{detail} The runtime refused the credential in RUNTIME__API_KEY or "
            "RUNTIME__AUTH_TOKEN, and nothing here can renew it."
        )
    return (
        f"{detail} The runtime refused the login stored on this machine. To "
        "refresh it, run any `dlthub` command, for example `dlthub workspace "
        "list`. If the refresh token is also invalid, that command tells you to "
        "run `dlthub login`. Then call this tool again. You do not need to "
        "reconnect the MCP server."
    )


def tool(fn: F) -> F:
    """Translate SDK errors into what the agent can act on.

    An MCP host masks the detail of anything that is not a ``ToolError``, so an
    untranslated error tells the agent nothing.

    Args:
        fn: The tool function.

    Returns:
        The same function, with SDK errors translated.
    """
    # Current package
    from dlthub_sdk.errors import DlthubError, NotAuthenticated

    @wraps(fn)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        try:
            return fn(*args, **kwargs)
        except NotAuthenticated as e:
            raise tool_error(rejected(str(e))) from e
        except (DlthubError, ValueError) as e:
            raise tool_error(str(e)) from e

    return cast(F, wrapper)


__all__ = [
    "rejected",
    "reread_config",
    "reset",
    "runtime",
    "setting",
    "tool",
    "tool_error",
    "workspace",
]
