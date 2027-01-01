"""Navigation sidecar; the training Segment schema remains independent of observers."""

import json

from agent_server.types.trajectory import SCHEMA_VERSION
from model_proxy.artifacts import atomic_json


def _index_calls(unexported, decisions, links, turn_id):
    calls_by_segment = {}
    for decision in decisions:
        call = {**decision, **links.get((decision["request_id"], decision.get("attempt", 0)), {})}
        if decision["reason"] == "not_exported":
            unexported.append({"turn_id": turn_id, **call})
        else:
            if call.get("exclusion_reason"):
                call.pop("message_range", None)
            calls_by_segment.setdefault(call["segment_id"], []).append(call)
    return calls_by_segment


def _index_entry(segment, calls, **location):
    messages = segment["messages"]
    return {
        **segment["metadata"], **location,
        "messages": len(messages),
        "generated_messages": sum(span[1] - span[0] for call in calls if (span := call.get("message_range"))),
        "supervised_messages": sum(message["mask"] for message in messages),
        "reasoning_characters": sum(len(message.get("reasoning_content", ""))
                                    for message in messages if message["mask"]),
        "calls": calls,
    }


def publish_index(store, path, turn_id, segments, decisions):
    target = store.root / "trajectory-index.json"
    index = json.loads(target.read_text()) if target.exists() else {
        "schema_version": "2.0.0", "session_id": store.session_id, "metadata": store.run["metadata"],
        "trajectory": {"format": "segment", "schema_version": SCHEMA_VERSION},
        "segments": [], "unexported_calls": []}
    version = index["trajectory"]["schema_version"]
    if version != SCHEMA_VERSION:
        raise ValueError(f"Cannot append trajectory schema {SCHEMA_VERSION} to an index for {version}.")
    index["langfuse"] = {key: value for key, value in store.run.get("langfuse", {}).items()
                         if key in {"session_url", "session_id", "project_id"}}
    calls_by_segment = _index_calls(index["unexported_calls"], decisions, store.call_links.get(turn_id, {}), turn_id)
    offset = 0
    entries = []
    relative_path = str(path.relative_to(store.root))
    with path.open("rb") as source:
        for segment, line in zip(segments, source, strict=True):
            entries.append(_index_entry(segment, calls_by_segment.get(segment["metadata"]["segment_id"], []),
                                        turn_id=turn_id, path=relative_path, offset=offset, length=len(line)))
            offset += len(line)
    index["segments"].extend(entries)
    atomic_json(target, index)
    store.checkpoint(trajectory_index=target.name)
    return entries
