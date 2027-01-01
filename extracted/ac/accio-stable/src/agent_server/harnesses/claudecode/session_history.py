"""Read and restore Claude Code project transcripts."""

import asyncio
import json
import re
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from uuid import UUID, uuid4

from agent_server.harnesses.session_history import LoadedTrajectory, NativeHistory, content_blocks, inline_image
from agent_server.types.harness import HarnessConfig


def _blocks(content: str | list[dict]) -> list[dict]:
    blocks = []
    for part in content_blocks(content):
        if part["type"] == "text":
            blocks.append({"type": "text", "text": part["text"]})
        else:
            url = part["image_url"]["url"]
            inline = inline_image(url)
            source = ({"type": "base64", "media_type": inline[0], "data": inline[1]}
                      if inline else {"type": "url", "url": url})
            blocks.append({"type": "image", "source": source})
    return blocks


def _assistant(message: dict, model: str) -> dict:
    blocks = []
    if reasoning := message.get("reasoning_content"):
        blocks.append({"type": "thinking", "thinking": reasoning, "signature": ""})
    if message.get("content"):
        blocks.append({"type": "text", "text": message["content"]})
    for call in message.get("tool_calls", []):
        function = call["function"]
        blocks.append({"type": "tool_use", "id": call["id"], "name": function["name"],
                       "input": function["arguments"]})
    return {"id": "msg_" + uuid4().hex, "type": "message", "role": "assistant", "model": model,
            "content": blocks, "stop_reason": "tool_use" if message.get("tool_calls") else "end_turn",
            "stop_sequence": None}


def _project(config: HarnessConfig) -> Path:
    workspace = str(config.runtime.agent_workspace.resolve())
    project = re.sub("[^a-zA-Z0-9]", "-", workspace)
    if len(project) > 200:
        raise ValueError("Claude workspace for trajectory import exceeds the supported project path length")
    directory = config.runtime.agent_home.resolve() / "projects" / project
    if directory.resolve() != directory:
        raise ValueError("Unexpected link in Claude project directory")
    return directory


def _check_transcript(text: str, session_id: str, version: str) -> set[str]:
    # Inspect identity and existing boundaries only. Claude owns the records and their relationships.
    boundaries = set()
    found = False
    for line in text.split("\n"):
        if not line.strip():
            continue
        row = json.loads(line)
        if not isinstance(row, dict) or row.get("sessionId", session_id) != session_id:
            raise ValueError("Invalid Claude transcript identity")
        if row.get("type") in ("user", "assistant"):
            if row.get("sessionId") != session_id or row.get("version") != version or row.get("isSidechain"):
                raise ValueError("Expected matching main Claude transcript")
            found = True
        if row.get("type") == "system" and row.get("subtype") == "compact_boundary":
            boundaries.add(row["uuid"])
    if not found:
        raise ValueError("Missing Claude session messages")
    return boundaries


def read_transcript(config: HarnessConfig, session_id: str, version: str) -> NativeHistory:
    path = _project(config) / f"{session_id}.jsonl"
    if path.is_symlink() or not path.is_file():
        raise ValueError("Expected a regular Claude transcript")
    text = path.read_bytes().decode("utf-8")
    _check_transcript(text, session_id, version)
    return NativeHistory(version, {"files": {path.name: text}})


async def write_transcript(trajectory: LoadedTrajectory | NativeHistory, config: HarnessConfig,
                           session_id: str, version: str) -> tuple[str, set[str]]:
    directory = _project(config)
    directory.mkdir(parents=True, exist_ok=True)
    boundaries = set()
    # Only publish a complete transcript while initialization still owns the Session.
    with tempfile.TemporaryDirectory(dir=directory) as staging:
        temporary = Path(staging) / "history"
        if isinstance(trajectory, NativeHistory):
            if trajectory.version != version:
                raise ValueError("Claude native history version mismatch")
            session_id, boundaries = await asyncio.to_thread(_restore_native, temporary, trajectory)
        else:
            await asyncio.to_thread(_write_rows, temporary, trajectory.messages, config, session_id, version)
        (directory / f"{session_id}.jsonl").hardlink_to(temporary)
    return session_id, boundaries


def _restore_native(path: Path, trajectory: NativeHistory) -> tuple[str, set[str]]:
    files = trajectory.history.get("files")
    if not isinstance(files, dict) or len(files) != 1:
        raise ValueError("Expected a single Claude transcript")
    (name, text), = files.items()
    session_id = name.removesuffix(".jsonl")
    if name != f"{session_id}.jsonl" or str(UUID(session_id)) != session_id or not isinstance(text, str):
        raise ValueError("Invalid Claude transcript file")
    boundaries = _check_transcript(text, session_id, trajectory.version)
    with path.open("xb") as stream:
        path.chmod(0o600)
        stream.write(text.encode("utf-8"))
    return session_id, boundaries


def _write_rows(path: Path, history: list[dict], config: HarnessConfig, session_id: str, version: str) -> None:
    workspace = str(config.runtime.agent_workspace.resolve())
    parent = assistant = None
    model = config.model_id or config.env.get("ANTHROPIC_MODEL") or "unknown"
    with path.open("x", encoding="utf-8") as stream:
        path.chmod(0o600)
        for message in history:
            row = {"uuid": str(uuid4()), "parentUuid": parent, "isSidechain": False,
                   "sessionId": session_id, "cwd": workspace, "version": version, "userType": "external",
                   "entrypoint": "sdk-cli", "timestamp": datetime.now(timezone.utc).isoformat()}
            if message["role"] == "assistant":
                native = _assistant(message, model)
                assistant = row["uuid"]
            elif message["role"] == "tool":
                content = _blocks(message["content"])
                native = {"role": "user", "content": [{"type": "tool_result",
                          "tool_use_id": message["tool_call_id"], "content": content}]}
                row.update(sourceToolAssistantUUID=assistant, toolUseResult=content)
            else:
                content = message["content"]
                native = {"role": "user", "content": content if isinstance(content, str) else _blocks(content)}
            row.update(type=native["role"], message=native)
            stream.write(json.dumps(row, ensure_ascii=False) + "\n")
            parent = row["uuid"]
