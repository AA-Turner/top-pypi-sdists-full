"""Configuration management for the cmpnd SDK."""

from __future__ import annotations

import dataclasses
import os
import re
import sys
import unicodedata
import warnings
from dataclasses import dataclass, field

from cmpnd_ingest import process_local
from cmpnd_ingest.endpoints import Endpoints

from . import _account, identity
from . import labels as trace_labels

_config: Config | None = None
# Per process, so a forked child never waits on a lock its parent held at the fork.
_config_lock = process_local.Lock()
# Settings a configure() call made before any account was found, such as a program
# file's configure(max_input_size=...) on a machine with no key. The first call
# that finds an account applies them.
_settings_without_account: dict[str, object] = {}

_PROJECT_MAX_LENGTH = 64


def _validate_project_tags(value: object) -> list[str]:
    """Normalize and validate user-supplied project tag(s).

    Accepts a single string or a list of strings. Returns a deduplicated
    list of cleaned strings.

    Rules per element:
    - Must be a string.
    - Leading/trailing whitespace is stripped silently.
    - Empty (after strip) is rejected.
    - Length > 64 is rejected.
    - Any control character (\\n, \\t, \\r, \\0, any unicode Cc category) is rejected.
    - Everything else (spaces, unicode, punctuation, mixed case) is accepted.

    Returns a list of cleaned strings. Raises ValueError on invalid input.
    """
    if isinstance(value, str):
        items = [value]
    elif isinstance(value, list):
        items = value
    else:
        raise ValueError(f"project_tags must be a string or list of strings, got {type(value).__name__}")

    cleaned = []
    for item in items:
        if not isinstance(item, str):
            raise ValueError(f"each project tag must be a string, got {type(item).__name__}")
        c = item.strip()
        if not c:
            raise ValueError("project tag must not be empty")
        if len(c) > _PROJECT_MAX_LENGTH:
            raise ValueError(f"project tag must be at most {_PROJECT_MAX_LENGTH} characters (got {len(c)})")
        for ch in c:
            if unicodedata.category(ch) == "Cc":
                raise ValueError("project tag must not contain control characters")
        cleaned.append(c)

    if not cleaned:
        raise ValueError("project_tags must contain at least one tag")

    # Deduplicate while preserving order
    seen: set[str] = set()
    result: list[str] = []
    for c in cleaned:
        if c not in seen:
            seen.add(c)
            result.append(c)
    return result


@dataclass
class Config:
    """SDK configuration."""

    api_key: str
    # The platform's address. `endpoints` holds the app, API and ingest addresses
    # built from it.
    endpoint: str = _account.DEFAULT_ENDPOINT
    project_tags: list[str] | None = None
    # The server-issued id of the program this process runs (`p_…`), sent on
    # every trace, deployment and optimization run. None sends no id.
    program_id: str | None = None

    # Export settings
    batch_size: int = 100
    flush_interval_seconds: float = 5.0
    # Records each of a lane's two queues holds: spans in one, everything else in the
    # other. Past it, a record is dropped (``queue_full``).
    max_queue_size: int = 10000
    # The memory, in bytes, that records this process has not yet sent may hold, queued
    # or in flight, across every endpoint and key. Past it, a record is dropped
    # (``queue_bytes_full``), spans first: they may fill all but an eighth of it, which
    # stays for the records that start and end traces. Also read from
    # CMPND_MAX_QUEUE_BYTES.
    #
    # The default bridges a two-minute outage for a program that makes 50 calls a
    # second: 120 s x 50 calls/s x 20 KB = 120 MB, rounded up to 128 MiB. A small
    # Predict or ChainOfThought call queues 13 to 18 KB of JSON (measured), but holds
    # 39 to 45 KB of Python objects while it waits, and the budget counts what it
    # holds, so at that size the default bridges about 60 to 70 seconds. Each call
    # queues two records, a start and a trace, so max_queue_size would bind at 5,000
    # calls, 100 seconds: for such a program the byte budget binds first.
    max_queue_bytes: int = 128 * 1024 * 1024
    max_export_workers: int = 4

    # Emit an in_progress trace_start for every root trace, not just
    # RLM, so non-RLM programs (Predict/ReAct/CoT/optimizer students) are
    # visible while running instead of appearing only at finalize. The exporter
    # coalesces start + batch in one flush, so a fast trace still pays a single
    # insert. Set False to opt out of the extra start (traces then reappear only
    # at finalize, the prior behavior).
    stream_trace_starts: bool = True

    # Feature flags
    capture_inputs: bool = True
    capture_outputs: bool = True
    capture_prompts: bool = True
    max_input_size: int = 65536
    max_output_size: int = 65536

    # Environment
    environment: str = "development"
    service_name: str | None = None
    service_version: str | None = None

    # Additional tags applied to all traces
    default_tags: dict[str, str] = field(default_factory=dict)
    # Labels applied to all traces: user keys to a string or a list of strings.
    # A key under ``cmpnd.`` or ``dspy.`` is refused, because the SDK sets those.
    labels: dict[str, trace_labels.LabelValue] = field(default_factory=dict)

    # The platform at `endpoint`, asked with `api_key` for its API and ingest addresses on first use.
    endpoints: Endpoints = field(init=False, repr=False, compare=False)

    def __post_init__(self) -> None:
        self.endpoints = Endpoints(self.endpoint, self.api_key)
        self.endpoint = self.endpoints.app
        self.labels = trace_labels.validate(self.labels)
        # Checked on every construction, so a Config built directly (a client's,
        # a worker's) cannot carry an id configure() would have refused.
        if self.program_id is not None:
            from .identity import validate_program_id

            validate_program_id(self.program_id)


# The extra keywords build a Config, whose program_id only a worker sets, so this refuses a caller's program_id=.
@identity.refuses_deprecated_program_id(
    "configure(program_id=)",
    f"run a {identity.PROGRAM_NAME_FORM} through cmpnd.Client.run_program(), which gives its traces the program name.",
)
def configure(
    api_key: str | None = None,
    endpoint: str | None = None,
    project_tags: str | list[str] | None = None,
    project: str | list[str] | None = None,
    **kwargs: object,
) -> Config | None:
    """
    Configure the cmpnd SDK.

    Args:
        api_key: API key for authentication. Without one, the SDK reads
            CMPND_API_KEY, then the key ``cmpnd login`` stored for the endpoint.
        endpoint: The platform's address. Defaults to CMPND_ENDPOINT, then
            https://platform.cmpnd.ai. The platform states its API and ingest
            addresses.
        project_tags: Tag(s) for grouping traces in the UI. Accepts a single
            string ("rag-v1") or a list of strings (["dspy-docs",
            "haiku-ensemble"]). Each tag: max 64 chars, no control characters.
            Defaults to None (unscoped).
        project: Deprecated alias for project_tags. Use project_tags instead.
        **kwargs: Additional configuration options (batch_size, flush_interval_seconds,
            max_input_size, etc.). ``max_queue_bytes`` bounds the memory unsent
            records hold across the process, 128 MiB by default, which bridges a
            two-minute outage at 50 calls a second of 20 KB each; see ``Config``. A
            call that passes only these needs no API key.
            With no account found, it keeps them for the first call that finds one.
            ``labels`` sets labels on every trace: a dict of keys to a string or a
            list of strings, such as ``{"env": "prod", "teams": ["search"]}``. A key
            under ``cmpnd.`` or ``dspy.`` is refused, because the SDK sets those.

    Returns:
        The configuration object, or None when a settings-only call found no
        account and kept its settings for later.

    Raises:
        ValueError: If no API key is found for a call that names an account or
            tags, if both project and project_tags are given, if tag values are
            invalid, or if a label is reserved or breaks a label cap.
        TypeError: If given the deprecated ``program_id=``. Give a program name
            instead: run a ``cmpnd.Program`` through ``cmpnd.Client.run_program()``.

    Example:
        >>> import cmpnd
        >>> cmpnd.configure(api_key="ct_xxx", project_tags="my-rag-app")
        >>> cmpnd.configure(api_key="ct_xxx", project_tags=["dspy-docs", "react-test"])
    """
    if project is not None and project_tags is not None:
        raise ValueError("Pass project_tags or project, not both")
    if project is not None:
        warnings.warn(
            "configure(project=...) is deprecated, use project_tags= instead",
            DeprecationWarning,
            stacklevel=2,
        )
        project_tags = project

    return _configure(api_key, endpoint, project_tags, None, environment_program_id=True, **kwargs)


def _configure(
    api_key: str | None,
    endpoint: str | None,
    project_tags: str | list[str] | None,
    program_id: str | None,
    *,
    environment_program_id: bool = True,
    **kwargs: object,
) -> Config | None:
    """Build and store the configuration, with no deprecation warning.

    ``environment_program_id`` false leaves ``CMPND_PROGRAM_ID`` unread. The CLI never
    runs inside a worker, so it passes false, and a variable left in a user's shell
    neither names the program nor fails the command. A user's call goes through
    :func:`configure`, which refuses ``program_id=``.
    """
    addresses = _account.endpoints(endpoint)
    resolved_api_key = _account.api_key(api_key, addresses.app)
    if not resolved_api_key:
        settings_only = bool(kwargs) and all(v is None for v in (api_key, endpoint, project_tags, program_id))
        if not settings_only:
            raise ValueError(_account.missing_key_message(addresses.app))
        settings = _checked_settings(kwargs)
        if _config is not None:
            # No source names an account, so the settings apply to the one configured.
            return _store(dataclasses.replace(_config, **settings))
        _settings_without_account.update(settings)
        return None

    # Settings an earlier call stored before any account was found; this call's win.
    kwargs = {**_settings_without_account, **kwargs}

    resolved_tags = _validate_project_tags(project_tags) if project_tags is not None else None
    resolved_program_id = _resolve_program_id(program_id) if environment_program_id or program_id is not None else None

    # Resolve size limits from env vars if not provided in kwargs
    if "max_input_size" not in kwargs:
        env_max_input = os.getenv("CMPND_MAX_INPUT_SIZE")
        if env_max_input:
            kwargs["max_input_size"] = int(env_max_input)

    if "max_output_size" not in kwargs:
        env_max_output = os.getenv("CMPND_MAX_OUTPUT_SIZE")
        if env_max_output:
            kwargs["max_output_size"] = int(env_max_output)

    if "max_queue_bytes" not in kwargs:
        env_max_queue_bytes = max_queue_bytes_from_environment()
        if env_max_queue_bytes is not None:
            kwargs["max_queue_bytes"] = env_max_queue_bytes

    config = Config(
        api_key=resolved_api_key,
        endpoint=addresses.app,
        project_tags=resolved_tags,
        program_id=resolved_program_id,
        **kwargs,  # pyright: ignore[reportArgumentType]
    )
    warn_about_sending(config.endpoint)
    _settings_without_account.clear()
    return _store(config)


_BINARY_UNITS = {"": 1, "kib": 1024, "mib": 1024**2, "gib": 1024**3}
_SIZE = re.compile(r"\s*(\d+)\s*([a-z]*)\s*", re.IGNORECASE)


def max_queue_bytes_from_environment() -> int | None:
    """``CMPND_MAX_QUEUE_BYTES`` in bytes, or None when it is unset or not a size.

    Takes a count of bytes or one with a binary unit, such as ``134217728`` or
    ``128MiB``. A value that is neither warns and leaves the default, because a
    typo in a memory bound should not stop the program that configures cmpnd.
    """
    value = os.getenv("CMPND_MAX_QUEUE_BYTES")
    if not value:
        return None
    match = _SIZE.fullmatch(value)
    unit = _BINARY_UNITS.get(match.group(2).lower()) if match else None
    if match is None or unit is None or int(match.group(1)) <= 0:
        warnings.warn(
            f"cmpnd: CMPND_MAX_QUEUE_BYTES={value!r} is not a size in bytes, such as 134217728 or 128MiB; "
            "using the default.",
            SendingSettingsWarning,
            stacklevel=_stacklevel_outside_cmpnd(),
        )
        return None
    return int(match.group(1)) * unit


def _store(config: Config) -> Config:
    global _config
    with _config_lock:
        _config = config
    return config


# The fields a call may set without naming an account. The account fields and the
# program id are set only with an account.
_ACCOUNT_FIELDS = frozenset({"api_key", "endpoint", "project_tags", "program_id"})


def _checked_settings(settings: dict[str, object]) -> dict[str, object]:
    """``settings``, refused with the TypeError ``Config`` would raise if one is not a setting."""
    known = {f.name for f in dataclasses.fields(Config)} - _ACCOUNT_FIELDS
    unknown = sorted(set(settings) - known)
    if unknown:
        raise TypeError(f"configure() got an unexpected keyword argument {unknown[0]!r}")
    return settings


class SendingSettingsWarning(UserWarning):
    """A setting that would keep traces from reaching the server, found when cmpnd is configured."""


def _stacklevel_outside_cmpnd() -> int:
    """The ``stacklevel`` that points the caller's warning at the first frame outside cmpnd.

    The user's call reaches the warning through wrappers and helpers whose number
    differs by entry point, so a fixed level points into cmpnd's own files.
    """
    folders = tuple(
        os.path.dirname(os.path.abspath(path)) + os.sep
        for path in (__file__, getattr(sys.modules.get("cmpnd_ingest"), "__file__", None) or __file__)
    )
    # Level 1 is the frame that calls warnings.warn, this function's caller.
    level = 1
    frame = sys._getframe(1)
    while frame.f_back is not None and frame.f_code.co_filename.startswith(folders):
        frame = frame.f_back
        level += 1
    return level


def warn_about_sending(endpoint: str) -> None:
    """Read the proxy and CA settings once, now, and warn about any that would stop traces later.

    Traces are sent from a background thread that starts on the first trace, where
    an error reaches no caller. So the settings it will use are read and checked
    here, in the process that configures cmpnd and before it forks: the endpoint,
    the proxy and ``no_proxy`` variables, ``SSL_CERT_FILE`` and ``SSL_CERT_DIR``,
    and whether this platform can start a thread at all. It then prepares the
    sender (:func:`prepare_sending`), so the first trace does not.

    A process without the transport sends nothing and so has nothing to check. The
    hosted kernel is one: its vendored SDK records into the worker's collector.
    """
    try:
        from cmpnd_ingest import network
    except ImportError:
        return

    problems = list(network.resolve().problems)
    endpoint_problem = network.endpoint_problem(endpoint)
    if endpoint_problem is not None:
        problems.append(endpoint_problem)
    if not network.can_start_threads():
        problems.append("this platform cannot start threads, so cmpnd cannot send traces in the background")
    stacklevel = _stacklevel_outside_cmpnd() if problems else 1
    for problem in problems:
        warnings.warn(
            f"cmpnd: {problem}; traces may not reach the server.", SendingSettingsWarning, stacklevel=stacklevel
        )
    prepare_sending()


def prepare_sending() -> None:
    """Import what the sender needs and build its TLS context, now, once per process tree.

    The first trace would otherwise pay for it, tens of milliseconds on the caller's
    thread. A preloading server configures before it forks, so its workers inherit
    the work done. A failure here is left for the first trace, which tries again and
    reports it.
    """
    try:
        from cmpnd_ingest import sender
    except ImportError:
        return
    sender._prepare_the_sender()


def _resolve_program_id(explicit: str | None) -> str | None:
    """The explicit argument, else ``CMPND_PROGRAM_ID``, checked for shape.

    ``CMPND_PROGRAM_ID`` lets a process that runs one deployed program name that
    program's id without code, so it is not refused as the deprecated argument is.

    An empty variable counts as unset, so a shell that exports it blank behaves
    like one that does not export it.
    """
    from .identity import validate_program_id

    if explicit is not None:
        return validate_program_id(explicit)
    environment = os.getenv("CMPND_PROGRAM_ID")
    if environment:
        return validate_program_id(environment, source="CMPND_PROGRAM_ID")
    return None


def get_config() -> Config | None:
    """Get the current SDK configuration."""
    return _config


def require_config() -> Config:
    """
    Get the current SDK configuration, raising if not configured.

    Raises:
        RuntimeError: If configure() has not been called.
    """
    config = get_config()
    if config is None:
        raise RuntimeError(
            "cmpnd not configured. Call cmpnd.configure() with an API key from api_key=, "
            "CMPND_API_KEY or `cmpnd login` first."
        )
    return config


def _current_project_tags() -> list[str] | None:  # pyright: ignore[reportUnusedFunction]  # used cross-module as a dataclass default_factory
    """Read the currently-configured project tags, or None if unconfigured.

    Builders copy these values when execution begins, so later configuration
    changes affect only future traces and spans.
    """
    cfg = get_config()
    return list(cfg.project_tags) if cfg and cfg.project_tags is not None else None


def _current_program_id() -> str | None:  # pyright: ignore[reportUnusedFunction]  # used cross-module as a dataclass default_factory
    """Read the current config's program id, which only ``CMPND_PROGRAM_ID`` sets, or None.

    The builders snapshot it at construction, as they do project tags, so a
    trace keeps the id it started under across a later configure().
    """
    cfg = get_config()
    return cfg.program_id if cfg else None


def _current_labels() -> dict[str, trace_labels.LabelValue]:  # pyright: ignore[reportUnusedFunction]  # used cross-module as a dataclass default_factory
    """Read the currently-configured labels, snapshotted as project tags are."""
    cfg = get_config()
    return dict(cfg.labels) if cfg else {}
