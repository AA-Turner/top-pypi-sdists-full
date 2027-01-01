"""Read and restore Accio Work conversations in the native FileSessionStore."""

from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import sys
from uuid import uuid4

import httpx

from agent_server.harnesses.session_history import NativeHistory


def _store_home(home: Path) -> Path:
    """Match AW's resolveSafeUserHome(), which prefers the account home on Linux."""
    if sys.platform != "linux":
        return home

    import pwd

    try:
        return Path(pwd.getpwuid(os.getuid()).pw_dir)
    except KeyError:
        return home


def _rows(messages: list[dict], timestamp: int):
    parent = None
    for index, message in enumerate(messages):
        content = message.get("content", "")
        row = {"id": str(uuid4()), "timestamp": timestamp + index, "role": message["role"], "content": content}
        if isinstance(content, list):
            row["contentParts"] = content
            row["content"] = "".join(part["text"] for part in content if part["type"] == "text")
        if reasoning := message.get("reasoning_content"):
            row["metadata"] = {"reasoning": reasoning}
        if parent:
            row["parentId"] = parent
        if "tool_calls" in message:
            row["toolCalls"] = [
                {"id": call["id"], "name": call["function"]["name"],
                 "arguments": call["function"]["arguments"]}
                for call in message["tool_calls"]
            ]
        if "tool_call_id" in message:
            row["toolCallId"] = message["tool_call_id"]
        yield row
        parent = row["id"]


def _exclusive_file(path: Path):
    return open(path, "xb", opener=lambda name, flags: os.open(name, flags, 0o600))


_REQUIRED = {"messages.jsonl", "meta.jsonc"}
_FILES = _REQUIRED | {"channel-delivery-projection.json"}


def _native_files(history: dict) -> dict[str, str]:
    files = history.get("files")
    if not isinstance(files, dict) or not _REQUIRED <= files.keys() <= _FILES:
        raise ValueError("Invalid Accio Work session files")
    if not all(isinstance(text, str) and text.strip() for text in files.values()):
        raise ValueError("Invalid Accio Work file contents")
    return files


def read_conversation(home: Path) -> NativeHistory:
    state_path = home / "conversation.json"
    if home.is_symlink() or state_path.is_symlink() or not state_path.is_file():
        raise ValueError("Invalid Accio Work conversation state file")
    state = json.loads(state_path.read_text(encoding="utf-8"))
    agent, conversation = state["agent_id"], state["conversation_id"]
    directory = _session_directory(home, agent, conversation)
    files = {}
    for suffix in _FILES:
        path = directory / f"{agent}_{conversation}.{suffix}"
        if path.is_symlink() or (path.exists() and not path.is_file()):
            raise ValueError("Expected regular Accio Work session files")
        if path.is_file():
            files[suffix] = path.read_bytes().decode("utf-8")
    if not isinstance(state.get("version"), str) or not state["version"]:
        raise ValueError("Invalid Accio Work version")
    history = {"files": files}
    _native_files(history)
    return NativeHistory(state["version"], history)


def _sft_files(agent: str, conversation: str, model: str, messages: list[dict]) -> dict[str, str]:
    now = datetime.now(timezone.utc)
    rows = list(_rows(messages, int(now.timestamp() * 1000) - len(messages)))
    last_user = next(row["timestamp"] for row in reversed(rows) if row["role"] == "user")
    meta = {"sessionId": f"agent:{agent}:main:cid:{conversation}", "agentId": agent,
            "title": "Session", "updatedAt": now.isoformat(), "lastUserMessageAt": last_user,
            "lastInteractionAt": rows[-1]["timestamp"], "currentModelCode": model, "activeLeafId": rows[-1]["id"]}
    return {"messages.jsonl": "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows),
            "meta.jsonc": json.dumps(meta)}


def _write_history(directory: Path, agent: str, conversation: str, model: str, messages: list[dict] | dict) -> None:
    # AW --resume requires a registered conversation. Only the file prefix belongs to the new slot.
    files = _native_files(messages) if isinstance(messages, dict) else _sft_files(agent, conversation, model, messages)
    created = []
    try:
        for suffix, text in files.items():
            path = directory / f"{agent}_{conversation}.{suffix}"
            with _exclusive_file(path) as stream:
                created.append(path)
                stream.write(text.encode("utf-8"))
        created.clear()
    finally:
        for path in created:
            path.unlink(missing_ok=True)


async def create_conversation(client: httpx.AsyncClient, agent: str) -> str:
    response = await client.post("/conversation", json={
        "name": "Session", "type": "dm", "agentId": agent, "path": os.getcwd(),
    })
    response.raise_for_status()
    conversation = response.json()["data"]["id"]
    if not isinstance(conversation, str) or not conversation.strip():
        raise ValueError("Invalid Accio Work session identity")
    return conversation


async def restore_conversation(client: httpx.AsyncClient, agent: str, model: str,
                               messages: list[dict] | dict, home: Path) -> str:
    conversation = await create_conversation(client, agent)
    directory = _session_directory(home, agent, conversation)
    _write_history(directory, agent, conversation, model, messages)
    return conversation


def _session_directory(home: Path, agent: str, conversation: str) -> Path:
    for identity in (agent, conversation):
        if not isinstance(identity, str) or not re.fullmatch(r"[A-Za-z0-9_-]+", identity):
            raise ValueError("Invalid Accio Work session identity")
    root = _store_home(home).resolve()
    # The daemon creates this directory under the active account or team.
    accounts = root / ".accio" / "accounts"
    matches = list(accounts.glob(f"*/agents/{agent}/sessions"))
    if len(matches) != 1 or not matches[0].is_dir():
        raise ValueError("Cannot uniquely locate the new Accio Work session directory")
    directory = matches[0]
    if directory.resolve() != directory:
        raise ValueError("Unexpected link in Accio Work session directory")
    return directory
