import json

import httpx
import temporalio.activity

from mistralai.workflows.core.temporal.context_handler_interceptor import retrieve_context

_METADATA_HEADER = "x-metadata"
# The API ignores the complete header when it has more keys than this, or one key or value longer than these.
_MAX_METADATA_KEYS = 16
_MAX_KEY_LENGTH = 64
_MAX_VALUE_LENGTH = 512


def _build_metadata() -> dict[str, str]:
    metadata: dict[str, str] = {"call_type": "workflows"}
    if temporalio.activity.in_activity():
        activity_info = temporalio.activity.info()
        if activity_info.workflow_id is not None:
            metadata["execution_id"] = activity_info.workflow_id
        if activity_info.workflow_run_id is not None:
            metadata["run_id"] = activity_info.workflow_run_id
        metadata["task_id"] = activity_info.activity_id
        metadata["attempt"] = str(activity_info.attempt)
    else:
        context = retrieve_context()
        if context is not None and context.execution_id is not None:
            metadata["execution_id"] = context.execution_id
    return metadata


def _build_metadata_header(existing: str | None) -> str:
    """Add the workflow keys to the metadata that the request already has, for example the attribution of an agent
    session. The API lowercases each key and value, then ignores the complete header when one entry breaks its limits,
    so only the caller entries that obey them once lowercased, with a UTF-8 value, are kept, with lowercase keys. The
    workflow keys always fit: they replace caller keys with the same name, and only the first caller entries that leave
    room for them are kept, since the connectors gateway attributes workflow workers by them."""
    try:
        parsed = json.loads(existing) if existing else {}
    except json.JSONDecodeError:
        parsed = {}
    workflow_metadata = _build_metadata()
    metadata: dict[str, str] = {}
    if isinstance(parsed, dict):
        for key, value in parsed.items():
            if len(metadata) == _MAX_METADATA_KEYS - len(workflow_metadata):
                break
            lowered_key = key.lower()
            if lowered_key in workflow_metadata or not isinstance(value, str):
                continue
            if not (0 < len(lowered_key) <= _MAX_KEY_LENGTH and 0 < len(value.lower()) <= _MAX_VALUE_LENGTH):
                continue
            try:
                value.encode("utf-8")
            except UnicodeEncodeError:
                continue
            metadata[lowered_key] = value
    return json.dumps({**metadata, **workflow_metadata})


def inject_metadata(request: httpx.Request) -> None:
    request.headers[_METADATA_HEADER] = _build_metadata_header(request.headers.get(_METADATA_HEADER))


async def inject_metadata_async(request: httpx.Request) -> None:
    request.headers[_METADATA_HEADER] = _build_metadata_header(request.headers.get(_METADATA_HEADER))
