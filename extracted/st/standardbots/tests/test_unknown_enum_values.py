"""Generated parsers must accept enum values this SDK version does not know.

The server adds enum values over time, error codes especially. If parsing an
unknown value raised ValueError, an older installed SDK would fail to read the
whole response, and the server could never add a value without breaking it.

Only parsing is lenient. Building an enum or serializing a request from an
unknown string still raises, so a typo is caught in the client, not sent.
"""

import copy
import dataclasses
import pickle
import sys

import pytest
from standardbots.auto_generated import models


def test_unknown_error_value_parses_without_raising() -> None:
    response = models.parse_error_response(
        {"error": "some_future_error", "message": "from a newer server"}
    )

    assert isinstance(response.error, models.ErrorEnum)
    assert response.error.value == "some_future_error"
    assert response.error != models.ErrorEnum.InternalServerError
    assert response.message == "from a newer server"


def test_known_error_value_is_its_member() -> None:
    response = models.parse_error_response({"error": "not_found", "message": ""})

    assert response.error is models.ErrorEnum.NotFound
    assert response.error == models.ErrorEnum.NotFound


def test_unknown_value_round_trips_through_serialize() -> None:
    parsed = models.parse_error_enum("another_future_error")

    assert models.serialize_error_enum(parsed) == "another_future_error"
    response = models.ErrorResponse(error=parsed, message="")
    assert models.serialize_error_response(response)["error"] == "another_future_error"


def test_enum_constructor_still_rejects_unknown_values() -> None:
    # "Internal" is the member name; the value is "internal".
    with pytest.raises(ValueError):
        models.LinearGripDirectionEnum("Internal")


def test_serialize_still_rejects_unknown_strings() -> None:
    with pytest.raises(ValueError):
        models.serialize_linear_grip_direction_enum("Internal")


def test_unknown_value_name_cannot_collide_with_a_member() -> None:
    parsed = models.parse_linear_grip_direction_enum("Internal")

    assert parsed.name == "UNKNOWN(Internal)"
    assert parsed != models.LinearGripDirectionEnum.Internal
    assert parsed not in list(models.LinearGripDirectionEnum)
    with pytest.raises(KeyError):
        models.LinearGripDirectionEnum[parsed.name]


def test_parsing_does_not_register_the_value() -> None:
    models.parse_error_enum("unregistered_future_error")

    assert "unregistered_future_error" not in [m.value for m in models.ErrorEnum]
    with pytest.raises(ValueError):
        models.ErrorEnum("unregistered_future_error")
    # Before 3.12, `in` raises TypeError for an operand that is not a member.
    if sys.version_info >= (3, 12):
        assert "unregistered_future_error" not in models.ErrorEnum


def test_response_with_unknown_value_copies_and_pickles() -> None:
    response = models.parse_error_response(
        {"error": "copied_future_error", "message": ""}
    )

    assert copy.deepcopy(response).error.value == "copied_future_error"
    assert dataclasses.asdict(response)["error"].value == "copied_future_error"
    assert pickle.loads(pickle.dumps(response)).error.value == "copied_future_error"


def test_non_string_value_still_raises() -> None:
    with pytest.raises(ValueError):
        models.parse_error_enum(42)
