"""Slack channel implementation using Bot API."""

from __future__ import annotations

import logging
from collections.abc import Callable

import httpx

from agntspace.channels.base import Channel, ChannelMessage
from agntspace.channels.inbound_attachments import (
    MAX_INBOUND_BYTES,
    SLACK_HOSTS,
    FetchRefused,
    Retrieved,
    fetch_authenticated,
)

log = logging.getLogger(__name__)

# Keep the same practical ceiling as Telegram's Bot API sendDocument so a
# deliverable snapshot accepted for one surface is not rejected by another.
# https://docs.slack.dev/reference/methods/files.upload/
MAX_DOCUMENT_BYTES = 50_000_000  # arch:deterministic — shared deliverable upload ceiling


class SlackChannel(Channel):
    """Slack bot channel using Events API + Web API."""

    name = "slack"

    def __init__(self, bot_token: str) -> None:
        self._token = bot_token
        self._base_url = "https://slack.com/api"
        self._connected = False
        self._message_callback: Callable | None = None
        self._chat_id: str | None = None

    async def connect(self) -> None:
        async with httpx.AsyncClient() as client:
            resp = await client.post(
                f"{self._base_url}/auth.test",
                headers={"Authorization": f"Bearer {self._token}"},
            )
            data = resp.json()
            if not data.get("ok"):
                raise ConnectionError(f"Slack bot token invalid: {data.get('error')}")
            log.info("Slack connected: %s (%s)", data.get("user"), data.get("team"))
        self._connected = True

    async def disconnect(self) -> None:
        self._connected = False
        log.info("Slack disconnected")

    async def send_message(self, chat_id: str, text: str, *, thread_ts: str = "") -> None:
        """Return only after Slack accepts the message; raise on rejection."""
        if not self._token or not chat_id:
            raise ValueError("Slack delivery requires credentials and a destination")
        from agntspace.channels.destination import ChannelDestination

        ChannelDestination("slack", chat_id, thread_ts)
        payload = {"channel": chat_id, "text": text}
        if thread_ts:
            payload["thread_ts"] = thread_ts
        async with httpx.AsyncClient() as client:
            try:
                resp = await client.post(
                    f"{self._base_url}/chat.postMessage",
                    headers={"Authorization": f"Bearer {self._token}"},
                    json=payload,
                )
            except httpx.HTTPError:
                raise RuntimeError("Slack message transport failed") from None
            if not 200 <= resp.status_code < 300:
                raise RuntimeError(f"Slack message rejected (HTTP {resp.status_code})")
            try:
                data = resp.json()
            except ValueError:
                raise RuntimeError("Slack message acknowledgement is invalid") from None
            if (
                not isinstance(data, dict)
                or data.get("ok") is not True
                or not isinstance(data.get("ts"), str)
                or not data["ts"]
            ):
                raise RuntimeError("Slack did not acknowledge the message")

    async def send_notification(self, chat_id: str, text: str) -> None:
        await self.send_message(chat_id, f":bell: {text}")

    async def send_document(
        self, chat_id: str, filename: str, content: bytes, *, thread_ts: str = "",
    ) -> None:
        """Upload one file and require a successful remote acknowledgement."""
        if not self._token or not chat_id or not filename or not content:
            raise ValueError("Slack delivery requires credentials, destination, and file bytes")
        if len(content) > MAX_DOCUMENT_BYTES:
            raise ValueError("Slack document exceeds the upload size limit")
        from agntspace.channels.destination import ChannelDestination

        ChannelDestination("slack", chat_id, thread_ts)
        form = {"channels": chat_id, "filename": filename}
        if thread_ts:
            form["thread_ts"] = thread_ts
        async with httpx.AsyncClient(timeout=120) as client:
            try:
                resp = await client.post(
                    f"{self._base_url}/files.upload",
                    headers={"Authorization": f"Bearer {self._token}"},
                    data=form,
                    files={"file": (filename, content, "application/octet-stream")},
                )
            except httpx.HTTPError:
                raise RuntimeError("Slack document transport failed") from None
            if not 200 <= resp.status_code < 300:
                raise RuntimeError(f"Slack document rejected (HTTP {resp.status_code})")
            try:
                data = resp.json()
            except ValueError:
                raise RuntimeError("Slack document acknowledgement is invalid") from None
            if (
                not isinstance(data, dict)
                or data.get("ok") is not True
                or not isinstance(data.get("file"), dict)
                or not data["file"].get("id")
            ):
                raise RuntimeError("Slack did not acknowledge the document")

    @property
    def is_connected(self) -> bool:
        return self._connected

    async def _retrieve_files(self, files: list) -> list[Retrieved]:
        """Download ``url_private`` with the bot token. Only files.slack.com."""
        out: list[Retrieved] = []
        for item in list(files)[:6]:
            if not isinstance(item, dict):
                continue
            size = item.get("size") or 0
            if isinstance(size, int) and size > MAX_INBOUND_BYTES:
                out.append(Retrieved(error_code="too_large", error_detail="the file is over 25 MB"))
                continue
            url = str(item.get("url_private_download") or item.get("url_private") or "")
            try:
                data = await fetch_authenticated(
                    url,
                    headers={"Authorization": f"Bearer {self._token}"},
                    allowed_hosts=SLACK_HOSTS,
                    opener=getattr(self, "_media_opener", None),
                )
            except FetchRefused as exc:
                out.append(Retrieved(error_code=exc.code, error_detail=exc.detail))
                continue
            out.append(Retrieved(
                data=data,
                media_type=str(item.get("mimetype") or ""),
                filename_hint=str(item.get("name") or ""),
            ))
        return out

    async def handle_event(self, payload: dict) -> str | None:
        """Process a Slack Events API payload."""
        # URL verification challenge
        if payload.get("type") == "url_verification":
            return payload.get("challenge", "")

        event = payload.get("event", {})
        if event.get("type") != "message":
            return None

        # Ignore bot messages. file_share is the subtype that carries a file;
        # every other subtype (message_changed, bot_message, …) stays ignored.
        if event.get("bot_id"):
            return None
        subtype = event.get("subtype") or ""
        if subtype and subtype != "file_share":
            return None

        text = event.get("text", "") or ""
        channel_id = event.get("channel", "")
        user = event.get("user", "User")
        thread_ts = event.get("thread_ts", "") or ""
        if not channel_id:
            return None

        retrieved = await self._retrieve_files(event.get("files") or [])
        text, file_reply = self.store_inbound(
            chat_id=channel_id, text=text, retrieved=retrieved, thread_ts=thread_ts,
        )
        self._chat_id = channel_id
        if file_reply is not None:
            await self.send_message(channel_id, file_reply, thread_ts=thread_ts)
            return file_reply
        if not text:
            return None

        msg = ChannelMessage(
            channel="slack",
            sender=user,
            text=text,
            metadata={"chat_id": channel_id, "thread_ts": thread_ts},
        )

        if self._message_callback:
            response = await self._message_callback(msg)
            if response:
                if thread_ts:
                    await self.send_message(channel_id, response, thread_ts=thread_ts)
                else:
                    await self.send_message(channel_id, response)
            return response

        return None
