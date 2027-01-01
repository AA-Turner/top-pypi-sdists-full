import pytest
from pydantic import ValidationError

from elementary_runtime.protocol import HeartbeatTasksRequest, HeartbeatTasksResponse

from .factory import Factory


def test_heartbeat_request_round_trip() -> None:
    model = HeartbeatTasksRequest.model_validate(
        {
            "tasks": [
                {
                    "task_id": Factory.TASK_ID,
                    "delivery_id": Factory.DELIVERY_ID,
                },
                {
                    "task_id": Factory.OTHER_TASK_ID,
                    "delivery_id": Factory.DELIVERY_ID,
                },
            ]
        }
    )
    again = HeartbeatTasksRequest.model_validate_json(model.model_dump_json())
    assert again == model
    assert len(again.tasks) == 2


def test_heartbeat_request_rejects_unknown_fields_and_duplicates() -> None:
    with pytest.raises(ValidationError):
        HeartbeatTasksRequest.model_validate({"tasks": [], "extra": 1})
    with pytest.raises(ValidationError, match="duplicate task_id"):
        HeartbeatTasksRequest.model_validate(
            {
                "tasks": [
                    {
                        "task_id": Factory.TASK_ID,
                        "delivery_id": Factory.DELIVERY_ID,
                    },
                    {
                        "task_id": Factory.TASK_ID,
                        "delivery_id": Factory.DELIVERY_ID,
                    },
                ]
            }
        )


def test_heartbeat_response_round_trip() -> None:
    model = HeartbeatTasksResponse.model_validate(
        {
            "tasks": [
                {"task_id": Factory.TASK_ID, "status": "extended"},
                {"task_id": Factory.OTHER_TASK_ID, "status": "not_found"},
            ]
        }
    )
    again = HeartbeatTasksResponse.model_validate_json(model.model_dump_json())
    assert again == model
    assert [item.status.value for item in again.tasks] == ["extended", "not_found"]
