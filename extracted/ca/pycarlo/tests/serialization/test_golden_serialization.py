"""
Pins the exact serialization behaviour of every pycarlo model.

For each case this records, in a golden file generated while pycarlo still used
``dataclasses-json`` 0.6.7:

- ``to_dict()`` (with the Python type of each value, e.g. Enum objects),
- ``to_dict(encode_json=True)``,
- ``to_json()`` as an exact string (key order and separators included),
- the objects rebuilt by ``from_dict(to_dict(encode_json=True))`` and ``from_json(to_json())``,
- a second ``from_json(to_json())`` round trip. ``MetadataFilter.__post_init__`` appends its
  derived conditions again on every construction, so the duplicates are pinned too.
"""

from typing import Any, Callable, Dict

import pytest

from .cases import MODEL_CASES, PAYLOAD_CASES
from .golden import assert_golden, normalize


def _attempt(fn: Callable[[], Any]) -> Any:
    try:
        return fn()
    except Exception as exc:  # recorded so a change in failure behaviour is pinned too
        return {"__error__": type(exc).__name__, "message": str(exc)}


def _serialize(obj: Any) -> Dict[str, Any]:
    cls = type(obj)
    as_json = obj.to_json()
    first = _attempt(lambda: cls.from_json(as_json))
    second = (
        _attempt(lambda: cls.from_json(first.to_json())) if not isinstance(first, dict) else first
    )
    return {
        "repr": repr(obj),
        "to_dict": normalize(obj.to_dict()),
        "to_dict_encode_json": normalize(obj.to_dict(encode_json=True)),
        "to_json": as_json,
        "from_dict_repr": repr(_attempt(lambda: cls.from_dict(obj.to_dict(encode_json=True)))),
        "from_json_repr": repr(first),
        "second_round_trip_repr": repr(second),
    }


@pytest.mark.parametrize("name", sorted(MODEL_CASES))
def test_model_serialization_matches_golden(name: str):
    assert_golden(name, _serialize(MODEL_CASES[name]()))


@pytest.mark.parametrize("name", sorted(PAYLOAD_CASES))
def test_payload_matches_golden(name: str):
    assert_golden(name, normalize(PAYLOAD_CASES[name]()))
