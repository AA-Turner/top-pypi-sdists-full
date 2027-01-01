"""Read OpenCode session exports and prepare session import JSON."""

import json
import re
import time
from pathlib import Path
from uuid import uuid4

from agent_server.harnesses.session_history import LoadedTrajectory, NativeHistory, content_blocks, inline_image


def _user_rows(content: str | list[dict]):
    # OpenCode sends the text before the files of each row. Start a new row
    # for text following an image so the original reading order survives.
    text, files = [], []
    for part in content_blocks(content):
        if part["type"] == "text":
            if files:
                yield "".join(text), files
                text, files = [], []
            text.append(part["text"])
        else:
            inline = inline_image(part["image_url"]["url"])
            if inline is None:
                raise ValueError("OpenCode SFT user images require Base64 data URLs")
            files.append({"mime": inline[0], "data": inline[1], "source": {"type": "inline"}})
    yield "".join(text), files


def _tool_content(content: str | list[dict]) -> list[dict]:
    parts = []
    for part in content_blocks(content):
        if part["type"] == "text":
            parts.append({"type": "text", "text": part["text"]})
        else:
            url = part["image_url"]["url"]
            inline = inline_image(url)
            # A remote URI does not declare a subtype. Keep it intact for the provider.
            parts.append({"type": "file", "uri": url, "mime": inline[0] if inline else "image/*"})
    return parts


def _parts(message: dict, results: dict[str, str | list[dict]], stamp: int) -> list[dict]:
    parts = []
    if reasoning := message.get("reasoning_content"):
        parts.append({"type": "reasoning", "text": reasoning,
                      "time": {"created": stamp, "completed": stamp + 1}})
    if message.get("content"):
        parts.append({"type": "text", "text": message["content"]})
    for call in message.get("tool_calls", []):
        function = call["function"]
        state = {"status": "completed", "input": function["arguments"],
                 "content": _tool_content(results[call["id"]]), "metadata": {"truncated": False}}
        parts.append({"type": "tool", "id": call["id"], "name": function["name"], "executed": False,
                      "state": state, "time": {"created": stamp, "ran": stamp + 1, "completed": stamp + 2}})
    return parts


def _session_data(history: list[dict], session_id: str, workspace: Path, model: str) -> dict:
    results = {m["tool_call_id"]: m["content"] for m in history if m["role"] == "tool"}
    end = time.time_ns() // 1_000_000
    rows = []
    for message in history:
        if message["role"] == "user":
            rows.extend({"role": "user", "text": text, "files": files}
                        for text, files in _user_rows(message["content"]))
        elif message["role"] == "assistant":
            rows.append(message)
    start = end - len(rows) * 3
    tokens = {"input": 0, "output": 0, "reasoning": 0, "cache": {"read": 0, "write": 0}}
    # Import requires a source project identity but binds the destination through --directory.
    info = {"id": session_id, "projectID": uuid4().hex, "agent": "build", "cost": 0, "tokens": tokens,
            "outcome": "succeeded", "time": {"created": start, "updated": end, "idle": end},
            "title": "Restored conversation", "location": {"directory": str(workspace)}}
    messages = []
    for i, message in enumerate(rows):
        stamp = start + i * 3
        row = {"id": f"msg_{stamp:013x}{uuid4().hex[:12]}", "time": {"created": stamp}}
        if message["role"] == "user":
            row.update(type="user", text=message["text"], files=message["files"])
        else:
            row["time"].update(streamed=stamp + 1, completed=stamp + 2)
            row.update(type="assistant", agent="build", model={"id": model, "providerID": "model-proxy"},
                       content=_parts(message, results, stamp), cost=0, tokens=tokens,
                       finish="tool-calls" if message.get("tool_calls") else "stop",
                       rawFinish="tool_calls" if message.get("tool_calls") else "stop")
        messages.append(row)
    return {"info": info, "messages": messages}


def _session_id(text: str) -> str:
    data = json.loads(text)
    if not isinstance(data, dict) or not isinstance(data.get("info"), dict):
        raise ValueError("Invalid OpenCode session export")
    info = data["info"]
    identity = info.get("id")
    if (not isinstance(identity, str) or not re.fullmatch(r"ses_[A-Za-z0-9_-]+", identity)
            or info.get("parentID") or not isinstance(data.get("messages"), list)):
        raise ValueError("Expected main OpenCode session")
    return identity


def read_export(stdout: bytes, session_id: str) -> dict:
    text = stdout.decode("utf-8")
    if _session_id(text) != session_id:
        raise ValueError("Unexpected OpenCode session identity")
    return {"files": {"session.json": text}}


def write_import(path: Path, trajectory: LoadedTrajectory | NativeHistory, session_id: str,
                 workspace: Path, model: str) -> str:
    if isinstance(trajectory, NativeHistory):
        files = trajectory.history.get("files")
        if not isinstance(files, dict) or set(files) != {"session.json"} or not isinstance(files["session.json"], str):
            raise ValueError("Expected a single OpenCode session.json")
        text = files["session.json"]
        session_id = _session_id(text)
    else:
        text = json.dumps(_session_data(trajectory.messages, session_id, workspace, model), ensure_ascii=False)
    with path.open("xb") as stream:
        stream.write(text.encode("utf-8"))
    return session_id
