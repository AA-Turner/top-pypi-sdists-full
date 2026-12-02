"""Optimizer settings recorded on the optimization (``Optimizer.config()``) and shown in AI Studio."""

import dataclasses
import json
from typing import TYPE_CHECKING, Any

from pydantic.types import JsonValue

if TYPE_CHECKING:
    from mistralai.evaluations.optimization.types import Optimizer

# Same cap and measure as the backend's JSONB fields (dora ``MAX_JSON_FIELD_BYTES``), so an oversized
# config fails here, before the optimization is created, rather than as a 422 on the create POST.
MAX_CONFIG_BYTES = 1_000_000


def qualified_name(value: Any) -> str:
    """``module.QualName`` of a function or class; a callable instance is named after its type."""
    target = value if hasattr(value, "__qualname__") else type(value)
    module = getattr(target, "__module__", None)
    return f"{module}.{target.__qualname__}" if module else target.__qualname__


def dataclass_config(optimizer: "Optimizer") -> dict[str, JsonValue]:
    """Every dataclass field of a built-in optimizer as configured (unset ones as ``None``), callables
    replaced by their qualified name so the result stays JSON."""
    config: dict[str, JsonValue] = {}
    for field in dataclasses.fields(optimizer):  # type: ignore[arg-type]
        value = getattr(optimizer, field.name)
        config[field.name] = qualified_name(value) if callable(value) else value
    return config


def _non_string_keys(value: Any) -> list[Any]:
    """Keys that are not strings in nested dicts: ``json.dumps`` would turn them into strings, so what is
    stored would not be what the optimizer returned."""
    if isinstance(value, dict):
        bad = [key for key in value if not isinstance(key, str)]
        return bad + [key for item in value.values() for key in _non_string_keys(item)]
    if isinstance(value, list | tuple):
        return [key for item in value for key in _non_string_keys(item)]
    return []


def resolve_config(optimizer: "Optimizer") -> dict[str, JsonValue] | None:
    """Call ``optimizer.config()`` and check it can be stored: a JSON object within the size cap.

    Raises ``TypeError`` for a non-dict, ``ValueError`` for values that are not JSON or too large, so a
    bad config fails before anything is created or spent."""
    config = optimizer.config()
    if config is None:
        return None
    name = type(optimizer).__name__
    if not isinstance(config, dict):
        msg = f"{name}.config() must return a dict or None, got {type(config).__name__}"
        raise TypeError(msg)
    try:
        encoded = json.dumps(config, ensure_ascii=False, allow_nan=False)
    except (TypeError, ValueError) as e:
        msg = f"{name}.config() must return JSON-serializable values: {e}"
        raise ValueError(msg) from e
    bad_keys = _non_string_keys(config)
    if bad_keys:
        msg = f"{name}.config() must return JSON-serializable values: keys must be strings, got {bad_keys[0]!r}"
        raise ValueError(msg)
    size = len(encoded.encode("utf-8", errors="surrogatepass"))
    if size > MAX_CONFIG_BYTES:
        msg = f"{name}.config() is {size} bytes as JSON, over the {MAX_CONFIG_BYTES}-byte limit"
        raise ValueError(msg)
    # Parsed back so tuples become lists: what is sent is exactly the JSON that was checked.
    parsed: dict[str, JsonValue] = json.loads(encoded)
    return parsed
