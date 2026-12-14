"""
cmpnd - DSPy observability SDK.

Usage:
    >>> import cmpnd
    >>> cmpnd.configure(api_key="ck_xxx", project="my-project")
    >>> cmpnd.auto_instrument()
    >>>
    >>> # Your DSPy code is now automatically traced
    >>> import dspy
    >>> cot = dspy.ChainOfThought("question -> answer")
    >>> result = cot(question="What is DSPy?")
"""

import importlib.metadata
from typing import TYPE_CHECKING

import cmpnd_ingest.rejections
from cmpnd_ingest.client_floor import UpgradeRequiredWarning

from . import authored, credentials, lm_settings, preview, programs, traces
from ._http import ApiError, PlatformDowntimeError, Remedy, RemedyStep
from .callback import CmpndCallback, trace_id
from .caller_notices import CallerNoticeWarning
from .client import Client
from .configuration import configure, get_config, require_config
from .context import (
    clear_context,
    get_current_span,
    get_current_trace,
)
from .credentials import Provider, ProviderNotFound
from .datasets import DatasetNotFoundError, VersionNotFoundError, load_dataset
from .decorators import start_span, trace
from .deployment import DeployFailed
from .deployment_metadata import (
    DeploymentArtifactMetadata,
    DeploymentMetadataError,
    DeploymentSignatureResponse,
    UnsupportedDeploymentMetadataVersion,
)
from .deployment_runs import RunNotSubmitted, RunRefused, RunResultExpired, RunSubmissionUncertain, RunWaitTimeout
from .execution import DeployedProgram, RetryableProviderError, RunCancelled, RunFailed
from .exporter import flush, flush_exporter, sender_health, shutdown_exporter
from .lm_configuration import HostedLM, SystemOne, configure_lm
from .lm_settings import LMOverrides, LMSettings
from .mcp_servers import (
    Bearer,
    McpToolReference,
    OAuthClientCredentials,
    QueryParam,
    mcp_tool,
    mcp_tool_reference,
    mcp_tools,
)
from .models import SpanType, TraceStatus
from .versions import ProgramAddress

if TYPE_CHECKING:
    # Loaded on first use by __getattr__ below, because their module imports dspy.
    from .named_programs import Program, program

    # Deprecated names of Provider and ProviderNotFound, which __getattr__ returns with a warning.
    Credential = Provider
    CredentialNotFound = ProviderNotFound
from .optimization import OptimizationPaused, OptimizeError, OptimizeFailed

try:
    __version__ = importlib.metadata.version("cmpnd")
except importlib.metadata.PackageNotFoundError:
    __version__ = "0.0.0"

TraceIngestRejectedWarning = cmpnd_ingest.rejections.TraceIngestRejectedWarning

# The exact callback auto_instrument() installed, so de_instrument() removes that
# one and leaves a manually installed CmpndCallback alone. None when this SDK owns
# no global callback.
_auto_instrument_callback: CmpndCallback | None = None

__all__ = [
    # Configuration
    "configure",
    "configure_lm",
    "SystemOne",
    "HostedLM",
    "get_config",
    "require_config",
    # Main callback
    "CmpndCallback",
    # Auto-instrumentation
    "auto_instrument",
    "de_instrument",
    # Scoped, membership-based tracing
    "Client",
    # Manual tracing
    "trace",
    "start_span",
    # Prediction → trace correlation
    "trace_id",
    # Context access
    "get_current_trace",
    "get_current_span",
    "clear_context",
    # Sending and cleanup
    "flush",
    "sender_health",
    "flush_exporter",
    "shutdown_exporter",
    # Programmatic backend reads (cmpnd.traces.list / cmpnd.traces.show)
    "traces",
    # Program name checks (cmpnd.programs.validate_program_name)
    "programs",
    # The provider value types (cmpnd.Provider), and the deprecated cmpnd.credentials.get / list,
    # which cmpnd.Client.get_provider / list_providers replace
    "credentials",
    "Provider",
    "ProviderNotFound",
    # A program declared by name
    "Program",
    "program",
    # Preview APIs (cmpnd.preview.Durable, cmpnd.preview.Route), which may change in any release
    "preview",
    "authored",
    "ApiError",
    # Raised by an API call while the platform is in scheduled downtime
    "PlatformDowntimeError",
    "Remedy",
    "RemedyStep",
    # Raised once when the server no longer supports this release
    "UpgradeRequiredWarning",
    # Raised once per process for each thing the platform asks of you, such as
    # accepting changed Terms of Service
    "CallerNoticeWarning",
    # Raised once per status and error code when the server rejects trace data
    "TraceIngestRejectedWarning",
    # Types
    "SpanType",
    "TraceStatus",
    # Deploy & execute
    "DeployFailed",
    "DeploymentArtifactMetadata",
    "DeploymentSignatureResponse",
    "DeploymentMetadataError",
    "UnsupportedDeploymentMetadataVersion",
    "RunSubmissionUncertain",
    "RunNotSubmitted",
    "RunRefused",
    "RunWaitTimeout",
    "RunResultExpired",
    "RunFailed",
    "RunCancelled",
    "DeployedProgram",
    "LMOverrides",
    "LMSettings",
    "lm_settings",
    "RetryableProviderError",
    "ProgramAddress",
    # Optimize
    "OptimizationPaused",
    "OptimizeError",
    "OptimizeFailed",
    # MCP tool servers
    "mcp_tool",
    "mcp_tools",
    "Bearer",
    "OAuthClientCredentials",
    "QueryParam",
    "McpToolReference",
    "mcp_tool_reference",
    # Datasets
    "load_dataset",
    "DatasetNotFoundError",
    "VersionNotFoundError",
    # Optimizers (import from cmpnd.optimizers)
    # "optimizers",  # Use: from cmpnd.optimizers import TrackedGEPA
]


def auto_instrument() -> CmpndCallback:
    """
    One-liner to enable DSPy tracing.

    Automatically registers a CmpndCallback with DSPy's global settings
    and patches dspy.GEPA and dspy.experimental.ReAnchor to record each
    compile as an optimization run.
    Must call configure() first.

    Returns:
        The callback instance that was registered.

    Raises:
        RuntimeError: If configure() hasn't been called.
        ImportError: If dspy is not installed.

    Example:
        >>> import cmpnd
        >>> cmpnd.configure(api_key="ck_xxx")
        >>> cmpnd.auto_instrument()
        >>>
        >>> # Now all DSPy calls are traced
        >>> import dspy
        >>> cot = dspy.ChainOfThought("question -> answer")
        >>> result = cot(question="What is the meaning of life?")
    """
    # Ensure we're configured
    require_config()

    # Import dspy
    try:
        import dspy
    except ImportError as e:
        raise ImportError("dspy is required for auto_instrument(). Install with: pip install dspy") from e

    # Create callback
    callback = CmpndCallback()

    # Get current callbacks and avoid duplicates. Remember the exact instance this
    # call installs so de_instrument() removes only it — never a CmpndCallback an
    # application installed itself. When one is already present (this call or a
    # manual install), we add nothing and own nothing to remove.
    global _auto_instrument_callback
    current_callbacks = dspy.settings.get("callbacks", []) or []
    if not any(isinstance(cb, CmpndCallback) for cb in current_callbacks):
        dspy.configure(callbacks=[*current_callbacks, callback])
        _auto_instrument_callback = callback

    # Patch GEPA for automatic optimization tracking
    from . import _gepa_patch

    _gepa_patch.patch_gepa()

    # Record each dspy.experimental.ReAnchor compile as an optimization run too.
    from . import _reanchor_patch

    _reanchor_patch.patch_reanchor()

    # Persist the compiled-from lineage tag across state-only save/load so a
    # continued optimization still stamps compiled_from_run_id after a disk
    # reload / process restart.
    from . import _program_patch

    _program_patch.patch_program_state()

    return callback


def de_instrument() -> None:
    """Remove global auto_instrument() instrumentation and restore patched classes.

    The full teardown counterpart to :func:`auto_instrument`: removes the exact
    ``CmpndCallback`` that :func:`auto_instrument` installed and restores
    ``dspy.GEPA``, ``dspy.experimental.ReAnchor`` and the program-state ``dump_state`` /
    ``load_state`` to pristine. Idempotent, a no-op when nothing is instrumented,
    and it touches no :class:`Client` — a client's callback is scoped through
    ``dspy.context`` and never lives in the global settings this removes. It also
    leaves a ``CmpndCallback`` an application installed itself in place, removing
    only the one this SDK owns.
    """
    global _auto_instrument_callback
    try:
        import dspy
    except ImportError:
        dspy = None

    if dspy is not None and _auto_instrument_callback is not None:
        current = list(dspy.settings.get("callbacks", []) or [])
        remaining = [cb for cb in current if cb is not _auto_instrument_callback]
        if len(remaining) != len(current):
            dspy.configure(callbacks=remaining)
    _auto_instrument_callback = None

    from . import _gepa_patch, _program_patch, _reanchor_patch

    _gepa_patch.unpatch_gepa()
    _reanchor_patch.unpatch_reanchor()
    _program_patch.unpatch_program_state()


def _mcp_tool(declaration):  # pyright: ignore[reportUnusedFunction] -- generated bundles call this hook
    """Keep generated declarations importable outside a worker without granting access."""
    return declaration


# Former top-level functions, each with the call that replaces it. A deployment runs a
# named program, and a client says which account owns it, so these work only through a
# client or the CLI.
_REPLACED_NAMES = {
    "deploy": "deploy a cmpnd.Program with cmpnd.Client().deploy_program(program)",
    "deploy_bundle": (
        "deploy a source file with `cmpnd deploy SOURCE PROGRAM_NAME`, "
        "or a cmpnd.Program with cmpnd.Client().deploy_program(program)"
    ),
    "execute": (
        "run a deployment with cmpnd.Client().run_deployment(deployment, **inputs), "
        "where entrypoint= replaces program_name="
    ),
    "deployment_run_id": "read a run id with cmpnd.Client().deployment_run_id(result)",
    "submit_deployment_run": "use cmpnd.Client().submit_deployment_run(deployment, inputs)",
    "list_deployment_runs": "use cmpnd.Client().list_deployment_runs(deployment)",
    "get_deployment_run": "use cmpnd.Client().get_deployment_run(run_id)",
    "get_deployment_run_result": "use cmpnd.Client().get_deployment_run_result(run_id)",
    "wait_deployment_run": "use cmpnd.Client().wait_deployment_run(run_id)",
    "optimize": (
        "deploy the program with cmpnd.Client().deploy_program(program), then optimize the deployment with "
        "cmpnd.Client().optimize_deployment(deployment, ...)"
    ),
}


def _replaced_name(name: str):  # noqa: ANN202 — returns a stand-in for the replaced function
    """A stand-in for ``cmpnd.<name>`` that raises a ``TypeError`` naming its replacement when called."""

    def replaced(*_args: object, **_kwargs: object) -> None:
        raise TypeError(f"cmpnd.{name}() is no longer available: {_REPLACED_NAMES[name]}.")

    replaced.__name__ = replaced.__qualname__ = name
    replaced.__doc__ = f"No longer available: {_REPLACED_NAMES[name]}."
    return replaced


def __getattr__(name: str):  # noqa: ANN202 — PEP 562 module attribute hook
    """Load ``Program`` and ``program`` on first use, because their module imports dspy.

    ``import cmpnd`` stays free of dspy until a caller asks for one of them. A name in
    ``_REPLACED_NAMES`` gives a stand-in that raises when called, so code that still
    calls it reads which call replaces it. ``Credential`` and ``CredentialNotFound``
    return ``Provider`` and ``ProviderNotFound`` with a deprecation warning.
    """
    if name in ("Program", "program"):
        from . import named_programs

        return getattr(named_programs, name)
    if name in _REPLACED_NAMES:
        return _replaced_name(name)
    if name in credentials._DEPRECATED_TYPES:
        return credentials._deprecated_type("cmpnd", name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
