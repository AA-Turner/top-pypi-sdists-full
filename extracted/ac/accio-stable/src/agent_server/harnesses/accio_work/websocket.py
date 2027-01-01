"""Send image turns and collect events over the private Work daemon's WebSocket."""

from __future__ import annotations

import json
import re
from urllib.parse import urlsplit
from uuid import uuid4

import httpx
from websockets.asyncio.client import ClientConnection, connect
from websockets.exceptions import ConnectionClosed, InvalidStatus, WebSocketException

from agent_server.harnesses.accio_work.session_history import create_conversation


_MAX_FRAME_BYTES = 32 * 1024 * 1024
_MAX_PENDING_FRAMES = 128
_INTERACTIVE = ("permission.query", "ask_user.request")


def _references(urls: list[str]) -> list[dict]:
    return [{
        "type": "file", "name": urlsplit(url).path.rsplit("/", 1)[-1] or "image",
        "fileType": "image", "isUpload": True, "fileUrl": url, "image": url,
    } for url in urls]


class _DaemonConnection(connect):
    def process_redirect(self, exc: Exception) -> Exception:
        # Never forward the registry Authorization header to a redirect target.
        return exc


def _failure(stage: str, payload: object) -> RuntimeError:
    # Work error text may echo the entire request. Keep only protocol codes and status.
    details = []
    if isinstance(payload, dict):
        metadata = payload.get("metadata")
        for key in ("status", "errorCode", "code"):
            value = payload.get(key)
            if key == "errorCode" and value is None and isinstance(metadata, dict):
                value = metadata.get(key)
            if isinstance(value, (str, int)) and re.fullmatch(r"[A-Za-z0-9_.-]{1,64}", str(value)):
                details.append(f"{key}={value}")
    return RuntimeError(f"Work {stage} failed" + (" (" + ", ".join(details) + ")" if details else ""))


def _other_turn(frame: dict, query: dict, turn_id: str | None) -> bool:
    # ask_user uses requestId for the interaction itself, not the original sendQuery.
    ask = frame.get("method") == "ask_user.request"
    expected = {"conversationId": query["conversationId"]}
    if not ask:
        expected["requestId"] = query["requestId"]
    if turn_id is not None:
        expected["turnId"] = turn_id
        if ask:
            expected["turnMessageId"] = turn_id
    return any(
        key in source and source[key] != value
        for source in (frame, frame.get("payload")) if isinstance(source, dict)
        for key, value in expected.items()
    )


async def _receive(ws: ClientConnection) -> tuple[dict, int]:
    raw = await ws.recv(decode=False)
    frame = json.loads(raw)
    if not isinstance(frame, dict):
        raise ValueError("Invalid Work WebSocket frame")
    return frame, len(raw)


def _check_failure(frame: dict, stage: str) -> None:
    if frame.get("type") == "error" or frame.get("method") == "error" or (
        frame.get("type") == "ack" and isinstance(frame.get("payload"), dict)
        and frame["payload"].get("success") is False
    ):
        raise _failure(stage, frame.get("payload", frame))


def _belongs(payload: object, query: dict, turn_id: str | None) -> bool:
    return (isinstance(payload, dict) and payload.get("conversationId") == query["conversationId"]
            and payload.get("requestId") == query["requestId"]
            and (turn_id is None or payload.get("turnId") == turn_id))


def _filter_batch(frame: dict, query: dict, turn_id: str | None) -> dict | None:
    # Work puts the request and turn IDs on individual rows, not the envelope.
    if frame.get("conversationId") != query["conversationId"]:
        return None
    rows = frame.get("events")
    if not isinstance(rows, list) or not all(isinstance(row, dict) for row in rows):
        raise ValueError("Invalid Work row batch")
    matching = [row for row in rows if _belongs(row.get("payload"), query, turn_id)]
    return {**frame, "events": matching} if matching else None


async def _send(ws: ClientConnection, client_id: str, query: dict) -> tuple[str, list[dict]]:
    await ws.send(json.dumps({"type": "hello", "clientId": client_id, "clientType": "cli", "version": "1.0.0"}))
    while True:
        frame, _ = await _receive(ws)
        if _other_turn(frame, query, None):
            continue
        _check_failure(frame, "hello")
        if frame.get("type") == "hello_ack":
            break
    if frame.get("success") is not True:
        raise _failure("hello", frame)
    await ws.send(json.dumps({"type": "req", "method": "sendQuery", "payload": query}))
    return await _admission(ws, query)


async def _admission(ws: ClientConnection, query: dict) -> tuple[str, list[dict]]:
    # The daemon assigns the authoritative turn ID in its ACK. Recheck early
    # events against that ID before exposing any of them to the caller.
    pending = []
    size = 0
    while True:
        frame, length = await _receive(ws)
        if frame.get("method") == "sendQuery.ack":
            return _admitted_turn(frame, query), pending
        if _other_turn(frame, query, None):
            continue
        payload = frame.get("payload")
        turn_scoped = "turnId" in frame or (isinstance(payload, dict) and "turnId" in payload)
        if not turn_scoped:
            _check_failure(frame, "sendQuery")
        if frame.get("type") == "row_batch":
            filtered = _filter_batch(frame, query, None)
            if filtered is None:
                continue
            if len(filtered["events"]) != len(frame["events"]):
                length = len(json.dumps(filtered, ensure_ascii=False, separators=(",", ":")).encode())
            frame = filtered
        elif not turn_scoped and frame.get("method") not in _INTERACTIVE:
            continue
        size += length
        if len(pending) >= _MAX_PENDING_FRAMES or size > _MAX_FRAME_BYTES:
            raise RuntimeError("Work events before sendQuery.ack exceed buffer limit")
        pending.append(frame)


def _admitted_turn(frame: dict, query: dict) -> str:
    ack = frame.get("payload")
    if frame.get("type") != "res" or not isinstance(ack, dict):
        raise RuntimeError("Malformed Work sendQuery.ack")
    if ack.get("admitted") is not True:
        raise _failure("sendQuery admission", ack)
    for field in ("conversationId", "requestId"):
        if ack.get(field) != query[field] or frame.get(field, query[field]) != query[field]:
            raise RuntimeError(f"Work sendQuery.ack {field} mismatch")
    if not isinstance(ack.get("messageId"), str) or not ack["messageId"]:
        raise RuntimeError("Work sendQuery.ack missing messageId")
    return ack["messageId"]


async def _events(ws: ClientConnection, query: dict, turn_id: str, pending: list[dict]) -> list[dict]:
    events = []
    early = iter(pending)
    while True:
        frame = next(early, None)
        if frame is None:
            frame, _ = await _receive(ws)
        if _other_turn(frame, query, turn_id):
            continue
        _check_failure(frame, "turn")
        method = frame.get("method")
        payload = frame.get("payload")
        if method in _INTERACTIVE:
            raise RuntimeError("Work attachment turn requires interactive input")
        if frame.get("type") == "row_batch":
            if batch := _filter_batch(frame, query, turn_id):
                events.append(batch)
        elif frame.get("type") == "event" and _belongs(payload, query, turn_id):
            events.append(frame)
            if method == "turn.end":
                if payload.get("status") != "ok":
                    raise _failure("turn.end", payload)
                return events


async def invoke_with_images(
    client: httpx.AsyncClient, packet: bytes, agent: str, model: str, previous: str | None,
) -> tuple[str, list[dict]]:
    body = json.loads(packet)
    references = _references(body["attachments"])
    conversation = previous or await create_conversation(client, agent)
    query = {
        "conversationId": conversation, "agentId": agent, "model": model,
        "requestId": str(uuid4()), "source": {"type": "cli"}, "language": "zh-CN", "pluginBindingVersion": 2,
        "question": {"query": body["prompt"], "components": [{"contentType": "referList", "data": references}]},
    }
    return conversation, await _exchange(client, query)


async def _exchange(client: httpx.AsyncClient, query: dict) -> list[dict]:
    client_id = f"cli-{uuid4()}"
    request = client.build_request("GET", "/websocket/connect", params={"clientId": client_id})
    headers = {}
    if client.auth is not None:
        headers["Authorization"] = next(client.auth.auth_flow(request)).headers["Authorization"]
    try:
        async with _DaemonConnection(
            str(request.url.copy_with(scheme="ws")), additional_headers=headers, proxy=None,
            close_timeout=1, max_size=_MAX_FRAME_BYTES,
        ) as ws:
            turn_id, pending = await _send(ws, client_id, query)
            return await _events(ws, query, turn_id, pending)
    except WebSocketException as exc:
        # Close reasons and handshake response bodies can include user data.
        detail = type(exc).__name__
        if isinstance(exc, InvalidStatus):
            detail += f" HTTP {exc.response.status_code}"
        if isinstance(exc, ConnectionClosed):
            for frame in (exc.rcvd, exc.sent):
                if frame is not None:
                    frame.reason = ""
            if exc.rcvd:
                detail += f" code={exc.rcvd.code}"
        raise RuntimeError(f"Work WebSocket failed before confirmed completion ({detail})") from exc
