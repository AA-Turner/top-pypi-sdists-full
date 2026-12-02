from typing import Any
from unittest.mock import AsyncMock

import httpx
import pytest
from structlog.testing import capture_logs

from mistralai.evaluations._api import (
    ObservabilityAPIError,
    ObservabilityUnknownOutcomeError,
    _ObservabilityAPI,
    _raise_api_error,
)

_OVERSIZED = "SECRET-PAYLOAD" * 1000
_FIELD_ERROR = "JSON field exceeds the maximum allowed size of 1000000 bytes"


def _request() -> httpx.Request:
    return httpx.Request("POST", "https://api.test.ai/test")


def _json_response(status_code: int, body: Any) -> httpx.Response:
    return httpx.Response(status_code=status_code, json=body, request=_request())


def _raised(
    response: httpx.Response, error_cls: type[ObservabilityAPIError] = ObservabilityAPIError
) -> ObservabilityAPIError:
    with pytest.raises(error_cls) as exc_info:
        _raise_api_error(response, error_cls)
    return exc_info.value


def _dora_validation_body(raw_error: Any) -> dict[str, Any]:
    return {
        "detail": {"message": "Request validation failed", "error_code": "VALIDATION_ERROR"},
        "raw_error": raw_error,
    }


def _field_error(index: int = 0, msg: str = f"Value error, {_FIELD_ERROR}") -> dict[str, Any]:
    return {
        "type": "value_error",
        "loc": ["body", "records", index, "input"],
        "msg": msg,
        "input": _OVERSIZED,
        "ctx": {"error": {}},
    }


def test_dora_validation_error_surfaces_loc_and_msg() -> None:
    error = _raised(_json_response(422, _dora_validation_body([_field_error()])))

    assert str(error) == f"API request failed with status 422 (VALIDATION_ERROR): records.0.input: {_FIELD_ERROR}"
    assert error.status_code == 422
    assert error.error_code == "VALIDATION_ERROR"
    assert error.details == [{"loc": ["records", 0, "input"], "msg": _FIELD_ERROR}]


def test_input_values_never_leak() -> None:
    error = _raised(_json_response(422, _dora_validation_body([_field_error()])))

    assert "SECRET-PAYLOAD" not in str(error)
    assert "SECRET-PAYLOAD" not in repr(error.details)
    assert all(set(entry) == {"loc", "msg"} for entry in error.details)


def test_input_values_never_reach_the_debug_log() -> None:
    with capture_logs() as logs:
        _raised(_json_response(422, _dora_validation_body([_field_error()])))

    assert logs
    assert "SECRET-PAYLOAD" not in repr(logs)
    [entry] = [log for log in logs if log["event"] == "API error response"]
    assert entry["status_code"] == 422
    assert entry["error_code"] == "VALIDATION_ERROR"
    assert entry["body_length"] > len(_OVERSIZED)
    assert entry["details"] == [{"loc": ["records", 0, "input"], "msg": _FIELD_ERROR}]


def test_fastapi_list_detail() -> None:
    body = {"detail": [{"type": "missing", "loc": ["body", "name"], "msg": "Field required", "input": {}}]}

    error = _raised(_json_response(422, body))

    assert str(error) == "API request failed with status 422: name: Field required"
    assert error.error_code is None
    assert error.details == [{"loc": ["name"], "msg": "Field required"}]


def test_string_detail() -> None:
    error = _raised(_json_response(401, {"detail": "Token expired"}))

    assert str(error) == "API request failed with status 401: Token expired"
    assert error.error_code is None
    assert error.details == []


def test_dict_detail_without_raw_error_uses_message() -> None:
    body = {"detail": {"message": "Run is already finished", "error_code": "RUN_FINISHED"}}

    error = _raised(_json_response(409, body))

    assert str(error) == "API request failed with status 409 (RUN_FINISHED): Run is already finished"
    assert error.error_code == "RUN_FINISHED"
    assert error.details == []


def test_dict_raw_error_is_ignored() -> None:
    body = {
        "detail": {"message": "Record conflict", "error_code": "RECORD_CONFLICT"},
        "raw_error": {"input_record_id": "abc"},
    }

    error = _raised(_json_response(409, body))

    assert str(error) == "API request failed with status 409 (RECORD_CONFLICT): Record conflict"
    assert error.details == []


def test_validation_list_replaces_generic_message() -> None:
    error = _raised(_json_response(422, _dora_validation_body([_field_error()])))

    assert "Request validation failed" not in str(error)


def test_more_than_three_errors_are_truncated() -> None:
    raw_error = [_field_error(index, msg=f"bad {index}") for index in range(5)]

    error = _raised(_json_response(422, _dora_validation_body(raw_error)))

    assert str(error) == (
        "API request failed with status 422 (VALIDATION_ERROR): "
        "records.0.input: bad 0; records.1.input: bad 1; records.2.input: bad 2 (+2 more)"
    )
    assert len(error.details) == 5


def test_very_long_msg_is_bounded() -> None:
    error = _raised(_json_response(422, _dora_validation_body([_field_error(msg="x" * 5000)])))

    assert len(error.details[0]["msg"]) < 300
    assert len(str(error)) < 500


def test_very_long_string_detail_is_bounded() -> None:
    error = _raised(_json_response(400, {"detail": "y" * 5000}))

    assert len(str(error)) < 300


def test_items_without_msg_are_skipped() -> None:
    error = _raised(_json_response(422, _dora_validation_body(["oops", {"loc": ["body", "a"]}, _field_error()])))

    assert error.details == [{"loc": ["records", 0, "input"], "msg": _FIELD_ERROR}]


def test_non_json_body_keeps_original_message() -> None:
    response = httpx.Response(status_code=502, text="<html>Bad Gateway</html>", request=_request())

    error = _raised(response)

    assert str(error) == "API request failed with status 502"
    assert error.status_code == 502
    assert error.error_code is None
    assert error.details == []


@pytest.mark.parametrize("body", [[], ["a", "b"], "just a string", 42, None])
def test_non_dict_json_body_keeps_original_message(body: Any) -> None:
    error = _raised(_json_response(500, body))

    assert str(error) == "API request failed with status 500"
    assert error.details == []


def test_empty_body_unchanged() -> None:
    error = _raised(_json_response(422, {}))

    assert str(error) == "API request failed with status 422"
    assert error.error_code is None
    assert error.details == []


def test_unknown_outcome_message_with_details() -> None:
    error = _raised(_json_response(500, _dora_validation_body([_field_error()])), ObservabilityUnknownOutcomeError)

    assert isinstance(error, ObservabilityUnknownOutcomeError)
    assert str(error) == (
        f"API request failed with status 500 (VALIDATION_ERROR): records.0.input: {_FIELD_ERROR}"
        "; the request may or may not have been applied"
    )
    assert error.details == [{"loc": ["records", 0, "input"], "msg": _FIELD_ERROR}]


def test_forbidden_message_points_at_permissions_and_includes_server_detail() -> None:
    forbidden = _raised(_json_response(403, {"detail": "Observability is disabled for your organization"}))

    message = str(forbidden)
    assert "API key" not in message
    assert "lacks permission" in message
    assert "on_behalf_of=True" in message
    assert "requested_roles" in message
    assert "offline_evaluations_manager" in message
    assert "service_account_roles" in message
    assert message.endswith("Server detail: Observability is disabled for your organization")
    assert forbidden.status_code == 403


def test_forbidden_without_server_detail_has_no_detail_suffix() -> None:
    forbidden = _raised(_json_response(403, {}))

    assert "Server detail" not in str(forbidden)
    assert "lacks permission" in str(forbidden)


def test_unauthorized_keeps_generic_message() -> None:
    unauthorized = _raised(_json_response(401, {"detail": "Invalid API Key"}))

    assert str(unauthorized) == "API request failed with status 401: Invalid API Key"
    assert unauthorized.status_code == 401


def test_project_not_found_keeps_special_message() -> None:
    not_found = _raised(_json_response(404, {"detail": {"message": "nope", "error_code": "PROJECT_NOT_FOUND"}}))

    assert str(not_found) == "Project not found"
    assert not_found.error_code == "PROJECT_NOT_FOUND"


def test_error_constructor_stays_backward_compatible() -> None:
    error = ObservabilityAPIError("boom", status_code=500, error_code="X")

    assert error.details == []


@pytest.mark.asyncio
async def test_validation_error_is_not_retried_and_carries_details() -> None:
    api = _ObservabilityAPI(base_url="https://api.test.ai", api_key="test-key", http_client=None)
    client = AsyncMock()
    client.request = AsyncMock(return_value=_json_response(422, _dora_validation_body([_field_error()])))

    with pytest.raises(ObservabilityAPIError) as exc_info:
        await api._post(client, "/runs/r/records", {"records": []})

    assert exc_info.value.details == [{"loc": ["records", 0, "input"], "msg": _FIELD_ERROR}]
    client.request.assert_called_once()


def test_enterprise_refusal_says_enterprise_not_permission() -> None:
    body = {
        "detail": {
            "message": "This feature is available only to Enterprise organizations — contact us to get access",
            "error_code": "AUTH_FORBIDDEN",
        }
    }
    forbidden = _raised(_json_response(403, body))

    message = str(forbidden)
    assert "require an Enterprise organization" in message
    assert "https://mistral.ai/contact" in message
    assert "local=True" in message
    assert "on_behalf_of" not in message
    assert "offline_evaluations_manager" not in message
    assert " — " not in message
    assert forbidden.status_code == 403
    assert forbidden.error_code == body["detail"]["error_code"]


def test_permission_refusal_keeps_the_permission_message() -> None:
    forbidden = _raised(
        _json_response(
            403,
            {"detail": {"message": "User doesn't have permission to manage datasets", "error_code": "AUTH_FORBIDDEN"}},
        )
    )

    assert "lacks permission" in str(forbidden)
    assert "Enterprise" not in str(forbidden)
