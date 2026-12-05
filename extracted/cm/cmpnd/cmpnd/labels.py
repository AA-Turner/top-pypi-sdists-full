"""Trace labels: one map of keys to a string or a list of strings.

A trace's labels say what it is: the module class, the DSPy and SDK releases
that produced it, its optimization phase, its projects and the user's own keys.
The SDK sends them in the ``labels`` section of the metadata fact it posts with
each start, and later changes as ``labels`` deltas.

Keys under ``cmpnd.`` and ``dspy.`` are reserved: the SDK, the worker's kernel
and serve set them, and user code that names one is refused. Every other key is
the user's. ``project`` is a user key that serve reads as the trace's projects.

The labels are all a trace sends of its tags, metadata, projects, class and
phase: no other trace field carries them. The caps match the ones the ingest API
applies. A label from user code past a cap is refused where the user names it.
A label, tag, metadata entry or project list that user code puts on a live trace
afterwards and that cannot be a label, because its key is in a reserved
namespace or it breaks a cap, is dropped at sealing with a warning once per
process. A value is never truncated, because a truncated value would match a
filter its producer never asked for.
"""

from __future__ import annotations

import logging
import sys
from collections.abc import Collection, Iterable, Mapping

from cmpnd_ingest import process_local
from cmpnd_ingest.trace_facts import (
    MAX_LABEL_KEYS,
    MAX_LABEL_LIST_LENGTH,
    MAX_LABEL_VALUE_BYTES,
    label_value_problem,
    utf8_length,
)
from cmpnd_ingest.trace_facts import LabelValue as LabelValue

logger = logging.getLogger("cmpnd")

#: The most keys one trace's labels hold, and one fact's labels section names.
MAX_KEYS = MAX_LABEL_KEYS
#: The room a trace's :data:`MAX_KEYS` keys keep for the keys the platform sets:
#: the module class, the DSPy and SDK releases, the optimization phase, the judged
#: component, the kernel's warning, the worker's mark on a replaced attempt and
#: ``project``, eight keys, rounded up to leave room for more.
PRODUCER_KEY_HEADROOM = 16
#: The most label keys user code sets at once: a trace's labels, a run's labels, or
#: one update of a trace. A trace started with that many still holds every key the
#: platform adds.
MAX_USER_KEYS = MAX_KEYS - PRODUCER_KEY_HEADROOM
#: The longest key, in UTF-8 bytes.
MAX_KEY_BYTES = 128
#: The longest string value, or list element, in UTF-8 bytes. Every producer shares
#: the value caps through ``cmpnd_ingest.trace_facts``.
MAX_VALUE_BYTES = MAX_LABEL_VALUE_BYTES
#: The most elements a list value holds.
MAX_LIST_LENGTH = MAX_LABEL_LIST_LENGTH

#: The key namespaces user code cannot set.
RESERVED_NAMESPACES = ("cmpnd.", "dspy.")

#: The root module's class.
MODULE_CLASS = "dspy.module_class"
#: The DSPy release that produced the trace.
DSPY_VERSION = "dspy.version"
#: The cmpnd release that produced the trace.
SDK_VERSION = "cmpnd.sdk.version"
#: The optimization phase: one of :data:`OPTIMIZATION_PHASES`.
OPTIMIZATION_PHASE = "cmpnd.optimization.phase"
#: The predictor a per-component judge trace scores.
JUDGES_COMPONENT = "cmpnd.judges.component"
#: The trace's projects.
PROJECT = "project"

#: A rollout runs the program, a metric scores it and a reflection proposes text.
OPTIMIZATION_PHASES = ("rollout", "metric", "reflection")

# The tag that carried the phase before labels. A span's tags snapshot still
# carries it for the metric and reflection phases. Serve reads a stored entry of
# that name as the phase label, so it never names a label: validate() refuses it
# and admit() drops it, as the ingest API does.
LEGACY_PHASE_TAG = "optimization_phase"


def is_reserved(key: str) -> bool:
    """Whether ``key`` is in a namespace only the SDK, the kernel and serve set."""
    return key.startswith(RESERVED_NAMESPACES)


def key_problem(key: object) -> str | None:
    """Why ``key`` cannot name a label, or None when it can.

    A key is 1 to 128 bytes of UTF-8 with no control character and no ``=``:
    filters spell a predicate ``key=value``, so a key holding ``=`` could not be
    named.
    """
    if not isinstance(key, str):
        return f"a label key must be a string, got {type(key).__name__}"
    length = utf8_length(key)
    if length is None:
        return f"label key {key!r} is not valid UTF-8"
    if not 1 <= length <= MAX_KEY_BYTES:
        return f"label key {key!r} must be 1 to {MAX_KEY_BYTES} bytes, got {length}"
    if "=" in key:
        return f"label key {key!r} must not contain '='"
    if any(ord(ch) < 0x20 or 0x7F <= ord(ch) <= 0x9F for ch in key):
        return f"label key {key!r} must not contain a control character"
    return None


def value_problem(key: str, value: LabelValue) -> str | None:
    """Why a normalized ``value`` breaks a cap, or None when it is within them."""
    return label_value_problem(key, value)


def _a(value: object) -> str:
    """The type of ``value`` with its indefinite article, such as "an int"."""
    name = type(value).__name__
    return f"{'an' if name[:1] in 'aeiouAEIOU' else 'a'} {name}"


def normalize_value(key: str, value: object) -> LabelValue:
    """A label value as the SDK keeps it: a string, or a tuple of distinct strings.

    A list keeps its first occurrence of each string, in the order given. Any
    other type, such as a number, a boolean or None, is refused.
    """
    if isinstance(value, str):
        return value
    if isinstance(value, (list, tuple)):
        elements: Iterable[object] = value
        out: list[str] = []
        for index, element in enumerate(elements):
            if not isinstance(element, str):
                raise ValueError(
                    f"label {key!r} must be a string or a list of strings, "
                    f"but element {index}, {element!r}, is {_a(element)}"
                )
            if element not in out:
                out.append(element)
        return tuple(out)
    raise ValueError(f"label {key!r} must be a string or a list of strings, got {_a(value)}")


def check_key(key: object, *, argument: str = "labels") -> str:
    """Return ``key`` when user code may set or remove it, and raise ``ValueError`` otherwise.

    Refuses a key that cannot name a label (:func:`key_problem`), a key in a
    reserved namespace and the key :data:`LEGACY_PHASE_TAG`. ``argument`` names
    the parameter in the message.
    """
    problem = key_problem(key)
    if problem is not None:
        raise ValueError(f"{argument}: {problem}")
    assert isinstance(key, str)
    if is_reserved(key):
        namespace = next(prefix for prefix in RESERVED_NAMESPACES if key.startswith(prefix))
        raise ValueError(f"{argument}: label key {key!r} is in the reserved {namespace}* namespace, which the SDK sets")
    if key == LEGACY_PHASE_TAG:
        raise ValueError(
            f"{argument}: label key {key!r} names the optimization phase on stored traces, "
            f"which reads as {OPTIMIZATION_PHASE}, so no label can use it"
        )
    return key


def user_key_count_problem(count: int) -> str | None:
    """Why ``count`` label keys from user code are too many, or None when they fit.

    The message completes a sentence that names what holds the keys.
    """
    if count <= MAX_USER_KEYS:
        return None
    return (
        f"a user sets at most {MAX_USER_KEYS}, as a trace keeps {PRODUCER_KEY_HEADROOM} "
        f"of its {MAX_KEYS} label keys for the keys the platform sets"
    )


def validate(labels: object, *, argument: str = "labels") -> dict[str, LabelValue]:
    """Check labels user code passed, and return them normalized.

    Refuses, with a ``ValueError``, anything that is not a mapping of keys to a
    string or a list of strings, a key in a reserved namespace, the key
    :data:`LEGACY_PHASE_TAG`, a label past a cap, and more than
    :data:`MAX_USER_KEYS` keys. ``argument`` names the parameter in the message.
    """
    if not isinstance(labels, Mapping):
        raise ValueError(f"{argument} must be a dict of label keys to a string or a list of strings")
    out: dict[str, LabelValue] = {}
    for key, value in labels.items():
        key = check_key(key, argument=argument)
        try:
            normalized = normalize_value(key, value)
        except ValueError as refusal:
            raise ValueError(f"{argument}: {refusal}") from None
        problem = value_problem(key, normalized)
        if problem is not None:
            raise ValueError(f"{argument}: {problem}")
        out[key] = normalized
    if (problem := user_key_count_problem(len(out))) is not None:
        raise ValueError(f"{argument} holds {len(out)} keys; {problem}")
    return out


def to_wire(labels: Mapping[str, LabelValue]) -> dict[str, str | list[str]]:
    """Normalized labels as a request body carries them, each list value as a list."""
    return {key: value if isinstance(value, str) else list(value) for key, value in labels.items()}


# Per process, so a forked child never waits on a lock its parent held at the fork.
_dropped_lock = process_local.Lock()
_dropped_logged: set[str] = set()


def admit(labels: Mapping[str, LabelValue], *, user_keys: Collection[str] = ()) -> dict[str, LabelValue]:
    """Apply the caps to labels about to be sealed, as the ingest API would.

    Drops a label whose key or value breaks a cap. When more than
    :data:`MAX_KEYS` keys remain, the SDK's own keys go in first, the reserved
    ``cmpnd.*`` and ``dspy.*`` keys and ``project``, the trace's scope, so a
    user's keys never evict them; the user's other keys fill the rest in byte
    order. ``user_keys`` names the keys user code set, whose drops
    :func:`report_dropped` warns about.
    """
    kept: dict[str, LabelValue] = {}
    dropped: list[str] = []
    # Python orders strings by code point, which is UTF-8 byte order.
    for key in sorted(labels, key=lambda key: (not (is_reserved(key) or key == PROJECT), key)):
        value = labels[key]
        if (
            key_problem(key) is not None
            or key == LEGACY_PHASE_TAG
            or value_problem(key, value) is not None
            or len(kept) == MAX_KEYS
        ):
            dropped.append(key)
            continue
        kept[key] = value
    report_dropped(dropped, user_keys=user_keys)
    return kept


def report_dropped(dropped: Iterable[str], *, user_keys: Collection[str] = ()) -> None:
    """Log each label key the SDK did not send.

    A key from user code, a label, tag, metadata entry or the projects, warns once
    per process, as nothing else carries it to serve. Any other key is one the SDK
    derived itself and is logged at debug level only.
    """
    for key in dropped:
        if key not in user_keys:
            logger.debug("cmpnd: %r cannot be a label, so it is not sent as one", key[:MAX_KEY_BYTES])
            continue
        with _dropped_lock:
            fresh = key not in _dropped_logged
            _dropped_logged.add(key)
        if fresh:
            logger.warning(
                "cmpnd: %r cannot be a trace label (a reserved cmpnd.* or dspy.* key, or past a label cap), "
                "so it is not sent",
                key[:MAX_KEY_BYTES],
            )


_versions: dict[str, str] = {}


def _distribution_version(name: str) -> str | None:
    # Imported here: importlib.metadata loads zlib, which the worker's kernel lacks.
    try:
        import importlib.metadata

        return importlib.metadata.version(name)
    except Exception:
        return None


def sdk_version() -> str | None:
    """The cmpnd version this process runs, or None when it cannot tell.

    An installed SDK reads its distribution's metadata. The worker's kernel runs
    a copy with no metadata, whose package sets ``__version__`` instead. A source
    tree states ``0.0.0+source``, and the kernel's copy ``0.0.0+source.<hash>``, so
    a trace says which source produced it. ``0.0.0`` alone is the fallback for a copy
    that names no version, and labels nothing.
    """
    if "sdk" not in _versions:
        version = _distribution_version("cmpnd") or getattr(sys.modules.get("cmpnd"), "__version__", None)
        if not isinstance(version, str) or version in ("", "0.0.0"):
            return None
        _versions["sdk"] = version
    return _versions["sdk"]


def installed_dspy_version() -> str | None:
    """The DSPy release installed here, or None when nothing names one.

    Its distribution's metadata names the release. ``dspy.__version__`` can lag it (the
    3.5.0 tag's reads "3.4.1"), and serve chooses a deployment's kernel line from what a
    bundle states, so the module's own version is only the fallback for a copy with no
    metadata. Every client reader of the DSPy version calls this, so they cannot disagree.
    """
    version = _distribution_version("dspy")
    if not version:
        try:
            import dspy

            version = getattr(dspy, "__version__", None)
        except ImportError:
            return None
    return version if isinstance(version, str) and version else None


def dspy_version() -> str | None:
    """The DSPy release this process runs, or None before DSPy is imported.

    The kernel presets it, as its vendored DSPy carries no distribution metadata.
    """
    if "dspy" not in _versions:
        if "dspy" not in sys.modules:
            return None
        version = installed_dspy_version()
        if version is None:
            return None
        _versions["dspy"] = version
    return _versions["dspy"]
