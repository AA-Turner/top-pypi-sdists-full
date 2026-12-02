"""Identity and hash computations.

A program's identity is its server-issued program id (``is_program_id``).
The 64-bit program signature hash is produced by the structural IR in
:mod:`cmpnd.ir`. ``compute_program_hash`` reflects a live ``dspy.Module``
through that pipeline, and ``program_naming`` uses the hash only to
generate a name for a program its user never named.

Sibling hashes (``compute_signature_hash`` for model-sweep grouping,
``compute_valset_hash``, ``compute_dataset_hash``, ``compute_metric_hash``,
``compute_example_hash``, ``hash_demo``) serve different stories and
are out of scope for the IR redesign.
"""

from __future__ import annotations

import functools
import hashlib
import json
import re
import typing
from typing import Any

# The SDK no longer mints eval/optimization/example ids. They are
# server-assigned and opaque to the SDK — the server (observe UUIDs, serve
# `op_`/`ev_`/`ex_` base62) mints on the synchronous start POST / on ingest,
# and the SDK adopts whatever it returns, so there is nothing here that mints
# one. OTel trace_id/span_id are the exception and stay client-side (uuid4,
# Family 1, not server-assigned).


def _unsigned_to_signed_int64(value: int) -> int:  # pyright: ignore[reportUnusedFunction]
    """Two's-complement reinterpret-cast for Postgres BIGINT / ClickHouse Int64.

    Written as arithmetic rather than as ``ctypes.c_int64(value).value``, which
    is the identical operation spelled with a C type: mask to 64 bits, then
    subtract 2^64 from anything at or above the sign bit. ``ctypes`` is not
    merely heavy for a two-line cast, it is *absent* from the worker's wasm
    kernel (`worker-wasm/guest/`), which imports this module, and whose CPython
    has no ``_ctypes`` because there is no libffi for wasi. Equivalence with
    the ctypes form is asserted over every boundary in ``tests/test_identity.py``.

    Imported by ``cmpnd.ir.hash`` and exercised by ``tests/test_identity.py``;
    pyright misses the cross-module references through the leading underscore.
    """
    masked = value & 0xFFFFFFFFFFFFFFFF
    return masked - 0x10000000000000000 if masked >= 0x8000000000000000 else masked


# A program id is server-issued: ``p_`` and twelve base62 characters, the shape
# every platform id shares. The SDK never mints one; it carries the id serve gives
# a program name, or the id a deployment's worker passes to the kernel.
_PROGRAM_ID = re.compile(r"p_[0-9A-Za-z]{12}")

_F = typing.TypeVar("_F", bound=typing.Callable[..., Any])


# Deprecated program id input: the program name form of each one, for its refusal.
PROGRAM_NAME_FORM = "cmpnd.Program(PROGRAM_NAME, module=..., lm=...)"


# Deprecated program id input: the refusal for every Python one of them, which goes when they are stripped out.
def refuses_deprecated_program_id(source: str, replacement: str) -> typing.Callable[[_F], _F]:
    """Refuse the deprecated ``program_id=`` keyword of the decorated function.

    The function no longer declares the keyword, so ``help()`` and ``inspect.signature``
    do not show it. A caller that still passes it gets a ``TypeError`` that names
    ``source`` and its ``replacement``, where Python would only say the keyword is
    unexpected.
    """

    def decorate(function: _F) -> _F:
        @functools.wraps(function)
        def refusing(*args: Any, **kwargs: Any) -> Any:
            if "program_id" in kwargs:
                raise TypeError(
                    f"{source} is deprecated and no longer accepted; give a program name instead: {replacement}"
                )
            return function(*args, **kwargs)

        return typing.cast(_F, refusing)

    return decorate


def is_program_id(value: object) -> bool:
    """Whether ``value`` has the shape of a server-issued program id.

    The ``p_`` prefix is also what tells a program id from a legacy signature
    hash wherever a parameter accepts either.
    """
    return isinstance(value, str) and _PROGRAM_ID.fullmatch(value) is not None


def validate_program_id(value: object, *, source: str = "program_id") -> str:
    """Return ``value`` unchanged when it is a program id, else raise ``ValueError``
    naming ``source`` — the argument or variable the value came from."""
    if not is_program_id(value):
        raise ValueError(
            f"{source} must be a program id such as p_0123456789Ab (got {value!r}); give a program name instead."
        )
    assert isinstance(value, str)
    return value


def compute_program_hash(module: Any) -> int | None:
    """Reflect a live ``dspy.Module`` to IR and hash it.

    Returns ``None`` when ``module`` is ``None``. The worker's kernel does not
    bundle :mod:`cmpnd.ir`, so this raises ``ModuleNotFoundError`` there; the
    kernel generates no program names, so it never calls this.
    """
    if module is None:
        return None
    from . import ir

    return ir.program_signature_hash(ir.reflect(module))


def build_signature_summary(signature: Any) -> str:
    """Human-readable 'in1, in2 -> out1, out2' summary for the UI."""
    if signature is None:
        return ""
    try:
        input_fields = getattr(signature, "input_fields", {})
        output_fields = getattr(signature, "output_fields", {})
        if input_fields or output_fields:
            return f"{', '.join(input_fields.keys())} -> {', '.join(output_fields.keys())}"
    except Exception:
        pass
    return ""


def compute_signature_hash(components: list[dict[str, Any]]) -> str:
    """SHA256[:16] grouping hash for optimization runs (model sweep grouping)."""
    normalized = []
    for comp in sorted(components, key=lambda c: c.get("name", "")):
        inputs = sorted(comp.get("inputs", []))
        outputs = sorted(comp.get("outputs", []))
        normalized.append(f"{comp.get('name', '')}:{','.join(inputs)}->{','.join(outputs)}")
    return hashlib.sha256("|".join(normalized).encode()).hexdigest()[:16]


def compute_valset_hash(valset: list[Any]) -> str:
    """SHA256[:16] grouping hash for validation set comparability."""
    examples_strs = []
    for ex in valset:
        if hasattr(ex, "toDict"):
            example_dict = ex.toDict()
        elif isinstance(ex, dict):
            example_dict = ex
        elif hasattr(ex, "__dict__"):
            example_dict = {k: v for k, v in ex.__dict__.items() if not k.startswith("_")}
        else:
            example_dict = {}
        from . import models

        examples_strs.append(json.dumps(models._safe_serialize(example_dict), sort_keys=True))
    examples_strs.sort()
    return hashlib.sha256("|".join(examples_strs).encode()).hexdigest()[:16]


def compute_valset_identity_hash(example_hashes: list[str]) -> str:
    """SHA256[:16] validation-set identity for optimization-run comparability.

    Keyed on the sorted list of per-example **input** hashes (each produced by
    ``compute_example_hash`` over an example's input fields, i.e. the
    ``val_example_hashes`` a run already emits). Two properties make it the right
    grouping key: it is invariant to trainset changes (it reads only the
    validation examples) and order-independent (sorted). It is deliberately
    distinct from ``compute_valset_hash`` — that hashes full example dicts for
    *dataset dedup*; this reads only the input-hash list, which is the one basis
    serve can also recompute from the ``val_example_hashes`` column it stores, so
    the SDK emit and serve's backfill agree byte-for-byte. The Go counterpart is
    ``ids.ValsetIdentityHash`` (serve/internal/platform/ids); the two are pinned
    to agree by a shared golden vector (see the module docstring's test refs).
    Empty input → "".

    A **blank** entry means the SDK couldn't identify that example's input fields
    (``_example_input_hash`` emits ``""``); such a set has no trustworthy identity,
    so return "" (excluded from grouping) rather than hashing the blanks —
    otherwise two unrelated all-blank sets of the same length would collide into
    one false comparable group.
    """
    if not example_hashes or any(h == "" for h in example_hashes):
        return ""
    joined = "|".join(sorted(example_hashes))
    return hashlib.sha256(joined.encode()).hexdigest()[:16]


def compute_dataset_hash(dataset: list[Any]) -> str:
    """SHA256[:16] hash of an evaluation dataset."""
    hasher = hashlib.sha256()
    for example in dataset:
        if hasattr(example, "toDict"):
            example_dict = example.toDict()
        elif hasattr(example, "__dict__"):
            example_dict = {k: v for k, v in example.__dict__.items() if not k.startswith("_")}
        elif isinstance(example, dict):
            example_dict = example
        else:
            example_dict = {"value": str(example)}
        for key in sorted(example_dict.keys()):
            hasher.update(f"{key}:{example_dict[key]}".encode())
    return hasher.hexdigest()[:16]


def get_program_signature(program: Any) -> Any:
    """Extract the primary signature from a program (callback metadata path)."""
    try:
        predictors = getattr(program, "predictors", None)
        if predictors and callable(predictors):
            for _name, predictor in predictors():  # pyright: ignore[reportGeneralTypeIssues]
                sig = getattr(predictor, "signature", None)
                if sig:
                    return sig
        sig = getattr(program, "signature", None)
        if sig:
            return sig
    except Exception:
        pass
    return None


def compute_example_hash(inputs: dict[str, Any]) -> str:
    """SHA256[:16] hash of an example's inputs (matches Rails-side algorithm)."""
    canonical = json.dumps(inputs, sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256(canonical.encode()).hexdigest()[:16]


def compute_metric_hash(metric_fn: Any) -> str:
    """SHA256[:16] identity for a metric function, stable across environments
    and cosmetic source edits.

    Keyed on the **module-qualified name** only (``module.qualname``). That is
    available whether or not source is retrievable, so the same metric hashes
    identically in a source-rich dev checkout and a frozen/Lambda deploy; it does
    not move when the source gains a comment or reflows whitespace; and it is
    never empty. This replaces an earlier ``inspect.getsource`` hash that
    produced a *different* value per environment (source vs. qualname fallback)
    and per cosmetic edit, splitting families that should compare.
    Editing a metric's logic without renaming keeps the hash — intended: runs of
    "the same metric" stay grouped.
    """
    qualname = getattr(metric_fn, "__qualname__", None) or getattr(metric_fn, "__name__", None)
    if qualname:
        module = getattr(metric_fn, "__module__", "") or ""
        identity_str = f"{module}.{qualname}"
    else:
        # A callable without a name (a callable instance, a functools.partial):
        # key on its type's qualified name, which is deterministic — repr()
        # would leak a memory address and defeat the stability goal.
        cls = type(metric_fn)
        module = getattr(cls, "__module__", "") or ""
        identity_str = f"{module}.{getattr(cls, '__qualname__', cls.__name__)}"
    return hashlib.sha256(identity_str.encode()).hexdigest()[:16]


def hash_demo(demo: Any) -> str:
    """12-char hash ID for a demo example."""
    try:
        if hasattr(demo, "toDict"):
            demo_dict = demo.toDict()
        elif hasattr(demo, "__dict__"):
            demo_dict = demo.__dict__
        else:
            demo_dict = {"value": str(demo)}
        return hashlib.sha256(json.dumps(demo_dict, sort_keys=True, default=str).encode()).hexdigest()[:12]
    except Exception:
        return hashlib.sha256(str(demo).encode()).hexdigest()[:12]
