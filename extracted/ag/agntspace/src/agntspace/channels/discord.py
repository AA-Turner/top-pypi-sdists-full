"""Discord channel implementation using Bot API via webhooks."""

from __future__ import annotations

import logging
from collections.abc import Callable

import httpx

from agntspace.channels.base import Channel, ChannelMessage
from agntspace.channels.inbound_attachments import (
    DISCORD_HOSTS,
    MAX_INBOUND_BYTES,
    FetchRefused,
    Retrieved,
    fetch_authenticated,
)

log = logging.getLogger(__name__)

# Discord message attachment limit for bots without a boosted upload tier:
# https://discord.com/developers/docs/resources/channel#create-message
MAX_DOCUMENT_BYTES = 25_000_000  # arch:deterministic — Discord bot upload ceiling


class DiscordChannel(Channel):
    """Discord bot channel using interaction webhooks."""

    name = "discord"

    def __init__(self, bot_token: str, webhook_url: str = "") -> None:
        self._token = bot_token
        self._webhook_url = webhook_url
        self._base_url = "https://discord.com/api/v10"
        self._connected = False
        self._message_callback: Callable | None = None
        self._chat_id: str | None = None

    async def connect(self) -> None:
        async with httpx.AsyncClient() as client:
            resp = await client.get(
                f"{self._base_url}/users/@me",
                headers={"Authorization": f"Bot {self._token}"},
            )
            data = resp.json()
            if "id" not in data:
                raise ConnectionError(f"Discord bot token invalid: {data}")
            log.info("Discord connected: %s#%s", data.get("username"), data.get("discriminator"))
        self._connected = True

    async def disconnect(self) -> None:
        self._connected = False
        log.info("Discord disconnected")

    async def send_message(self, chat_id: str, text: str) -> None:
        """Return only after Discord accepts the message; raise on rejection."""
        if not self._token or not chat_id:
            raise ValueError("Discord delivery requires credentials and a destination")
        async with httpx.AsyncClient() as client:
            try:
                resp = await client.post(
                    f"{self._base_url}/channels/{chat_id}/messages",
                    headers={"Authorization": f"Bot {self._token}"},
                    json={"content": text},
                )
            except httpx.HTTPError:
                raise RuntimeError("Discord message transport failed") from None
            if not 200 <= resp.status_code < 300:
                raise RuntimeError(f"Discord message rejected (HTTP {resp.status_code})")
            try:
                data = resp.json()
            except ValueError:
                raise RuntimeError("Discord message acknowledgement is invalid") from None
            if (
                not isinstance(data, dict)
                or "code" in data
                or not isinstance(data.get("id"), str)
                or not data["id"]
            ):
                raise RuntimeError("Discord did not acknowledge the message")

    async def send_notification(self, chat_id: str, text: str) -> None:
        await self.send_message(chat_id, f"**Notification:** {text}")

    async def send_document(self, chat_id: str, filename: str, content: bytes) -> None:
        """Upload one file and require a successful remote acknowledgement."""
        if not self._token or not chat_id or not filename or not content:
            raise ValueError("Discord delivery requires credentials, destination, and file bytes")
        if len(content) > MAX_DOCUMENT_BYTES:
            raise ValueError("Discord document exceeds the bot upload size limit")
        async with httpx.AsyncClient(timeout=120) as client:
            try:
                resp = await client.post(
                    f"{self._base_url}/channels/{chat_id}/messages",
                    headers={"Authorization": f"Bot {self._token}"},
                    data={"payload_json": '{"content":""}'},
                    files={"files[0]": (filename, content, "application/octet-stream")},
                )
            except httpx.HTTPError:
                raise RuntimeError("Discord document transport failed") from None
            if not 200 <= resp.status_code < 300:
                raise RuntimeError(f"Discord document rejected (HTTP {resp.status_code})")
            try:
                data = resp.json()
            except ValueError:
                raise RuntimeError("Discord document acknowledgement is invalid") from None
            if (
                not isinstance(data, dict)
                or "code" in data
                or not isinstance(data.get("id"), str)
                or not data["id"]
                or not isinstance(data.get("attachments"), list)
                or not data["attachments"]
            ):
                raise RuntimeError("Discord did not acknowledge the document")

    @property
    def is_connected(self) -> bool:
        return self._connected

    async def _retrieve_attachments(self, attachments: list) -> list[Retrieved]:
        """Download Discord CDN urls with the bot token. Other hosts are refused."""
        out: list[Retrieved] = []
        for att in list(attachments)[:6]:
            if not isinstance(att, dict):
                continue
            size = att.get("size") or 0
            if isinstance(size, int) and size > MAX_INBOUND_BYTES:
                out.append(Retrieved(error_code="too_large", error_detail="the file is over 25 MB"))
                continue
            url = str(att.get("url") or att.get("proxy_url") or "")
            try:
                data = await fetch_authenticated(
                    url,
                    headers={"Authorization": f"Bot {self._token}"},
                    allowed_hosts=DISCORD_HOSTS,
                    opener=getattr(self, "_media_opener", None),
                )
            except FetchRefused as exc:
                out.append(Retrieved(error_code=exc.code, error_detail=exc.detail))
                continue
            out.append(Retrieved(
                data=data,
                media_type=str(att.get("content_type") or ""),
                filename_hint=str(att.get("filename") or ""),
            ))
        return out

    async def handle_webhook(self, payload: dict) -> str | None:
        """Process a Discord interaction/message webhook."""
        # Handle MESSAGE_CREATE events
        if payload.get("t") == "MESSAGE_CREATE":
            data = payload.get("d", {})
            # Ignore bot's own messages
            if data.get("author", {}).get("bot"):
                return None

            text = data.get("content", "") or ""
            channel_id = data.get("channel_id", "")
            author = data.get("author", {}).get("username", "User")
            if not channel_id:
                return None

            retrieved = await self._retrieve_attachments(data.get("attachments") or [])
            text, file_reply = self.store_inbound(
                chat_id=channel_id, text=text, retrieved=retrieved,
            )
            self._chat_id = channel_id
            if file_reply is not None:
                await self.send_message(channel_id, file_reply)
                return file_reply
            if not text:
                return None

            msg = ChannelMessage(
                channel="discord",
                sender=author,
                text=text,
                metadata={"chat_id": channel_id},
            )

            if self._message_callback:
                response = await self._message_callback(msg)
                if response:
                    await self.send_message(channel_id, response)
                return response

        return None
