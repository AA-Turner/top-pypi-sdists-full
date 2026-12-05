"""Pure projection of Harness notices onto the legacy Task Protocol."""

from typing import Literal

from pydantic import BaseModel, JsonValue, ValidationError

from mistralai.vibe_agents.session_workflow.task_protocol import (
    AlertStateContent,
    AlertStatePayload,
    ProgressStateContent,
    ProgressStatePayload,
)

type NoticeLevel = Literal["info", "success", "warning", "error"]
type NoticePayload = ProgressStatePayload | AlertStatePayload

_TOOL_DISCOVERY_PROGRESS_TITLE = "Searched for relevant tools"


class _OperationProgressDetails(BaseModel):
    status: Literal["started", "progress", "success", "failure"]
    content: str = ""
    code: str | None = None


def notice_to_legacy_task_protocol_payload(
    *,
    notice_kind: str | None,
    level: NoticeLevel,
    message: str,
    details: JsonValue = None,
) -> NoticePayload:
    """Map a Harness notice onto the public legacy Task Protocol contract."""
    if notice_kind == "tool_discovery":
        return ProgressStatePayload(
            content=ProgressStateContent(
                status="success",
                title=_TOOL_DISCOVERY_PROGRESS_TITLE,
                content="",
            )
        )
    if notice_kind == "operation_progress" and (progress := _operation_progress(details)) is not None:
        return ProgressStatePayload(
            content=ProgressStateContent(
                status=progress.status,
                title=message,
                content=progress.content,
                code=progress.code,
            )
        )
    return AlertStatePayload(
        content=AlertStateContent(
            variant=level,
            title=message,
            level="public",
            details=details,
        )
    )


def _operation_progress(details: JsonValue) -> _OperationProgressDetails | None:
    try:
        return _OperationProgressDetails.model_validate(details)
    except ValidationError:
        return None
