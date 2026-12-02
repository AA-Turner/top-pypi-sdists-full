"""Facebook Messenger channel implementation using Meta Graph API."""

from __future__ import annotations

import logging
from collections.abc import Callable
from typing import Any

import httpx

from agntspace.channels.base import Channel, ChannelMessage
from agntspace.channels.inbound_attachments import (
    MESSENGER_HOSTS,
    FetchRefused,
    Retrieved,
    fetch_authenticated,
)

log = logging.getLogger(__name__)

GRAPH_API = "https://graph.facebook.com/v21.0"


class MessengerChannel(Channel):
    """Facebook Messenger channel using Webhooks + Send API."""

    name = "messenger"

    def __init__(self, page_access_token: str, verify_token: str = "") -> None:
        self._token = page_access_token
        self._verify_token = verify_token
        self._connected = False
        self._message_callback: Callable | None = None
        self._chat_id: str | None = None

    async def connect(self) -> None:
        """Validate the page access token against the Graph API."""
        async with httpx.AsyncClient() as client:
            resp = await client.get(
                f"{GRAPH_API}/me",
                params={"access_token": self._token},
            )
            data = resp.json()
            if data.get("error"):
                raise ConnectionError(
                    f"Messenger page token invalid: {data['error'].get('message', data)}"
                )
            log.info("Messenger connected: page %s (%s)", data.get("name"), data.get("id"))
        self._connected = True

    async def disconnect(self) -> None:
        self._connected = False
        log.info("Messenger disconnected")

    async def send_message(self, chat_id: str, text: str) -> None:
        """Require acknowledgement for every chunk; stop and raise on failure."""
        if not text:
            return
        if not self._token or not chat_id:
            raise ValueError("Messenger delivery requires credentials and a destination")
        # Messenger has a 2000-char limit per message bubble
        chunks = [text[i : i + 2000] for i in range(0, len(text), 2000)]
        async with httpx.AsyncClient() as client:
            for chunk in chunks:
                try:
                    resp = await client.post(
                        f"{GRAPH_API}/me/messages",
                        headers={"Authorization": f"Bearer {self._token}"},
                        json={
                            "recipient": {"id": chat_id},
                            "message": {"text": chunk},
                        },
                    )
                except httpx.HTTPError:
                    raise RuntimeError("Messenger message transport failed") from None
                if not 200 <= resp.status_code < 300:
                    raise RuntimeError(f"Messenger message rejected (HTTP {resp.status_code})")
                try:
                    data = resp.json()
                except ValueError:
                    raise RuntimeError("Messenger message acknowledgement is invalid") from None
                if (
                    not isinstance(data, dict)
                    or "error" in data
                    or not isinstance(data.get("message_id"), str)
                    or not data["message_id"]
                ):
                    raise RuntimeError("Messenger did not acknowledge the message")

    async def send_notification(self, chat_id: str, text: str) -> None:
        await self.send_message(chat_id, f"\U0001f514 {text}")

    @property
    def is_connected(self) -> bool:
        return self._connected

    def verify_webhook(self, mode: str, token: str, challenge: str) -> str | None:
        """Handle the Meta webhook verification GET request.

        Returns the challenge string if verification passes, None otherwise.
        """
        if mode == "subscribe" and token == self._verify_token:
            log.info("Messenger webhook verified")
            return challenge
        log.warning("Messenger webhook verification failed (bad token)")
        return None

    async def handle_webhook(self, payload: dict[str, Any]) -> str | None:
        """Process an incoming Messenger webhook event.

        Meta sends batched entries; we process the first messaging event.
        Returns the agent's response text, or None.
        """
        if payload.get("object") != "page":
            return None

        for entry in payload.get("entry", []):
            for event in entry.get("messaging", []):
                message = event.get("message", {})
                text = message.get("text", "") or ""
                sender_id = event.get("sender", {}).get("id", "")

                if not sender_id:
                    continue

                # Ignore echo messages (sent by us)
                if message.get("is_echo"):
                    continue

                retrieved = await self._retrieve_attachments(message.get("attachments") or [])
                if not text and not retrieved:
                    continue
                text, file_reply = self.store_inbound(
                    chat_id=sender_id, text=text, retrieved=retrieved,
                )
                self._chat_id = sender_id
                if file_reply is not None:
                    await self.send_message(sender_id, file_reply)
                    return file_reply
                if not text:
                    continue

                channel_msg = ChannelMessage(
                    channel="messenger",
                    sender=sender_id,
                    text=text,
                    metadata={"chat_id": sender_id},
                )

                if self._message_callback:
                    response = await self._message_callback(channel_msg)
                    if response:
                        await self.send_message(sender_id, response)
                    return response

        return None

    async def _retrieve_attachments(self, attachments: list) -> list[Retrieved]:
        """Download a Meta CDN url. The page token is not sent to that host."""
        out: list[Retrieved] = []
        for att in list(attachments)[:6]:
            if not isinstance(att, dict):
                continue
            kind = str(att.get("type") or "")
            if kind not in {"image", "video", "audio", "file"}:
                continue
            payload = att.get("payload") if isinstance(att.get("payload"), dict) else {}
            url = str(payload.get("url") or "")
            try:
                data = await fetch_authenticated(
                    url,
                    headers={},
                    allowed_hosts=MESSENGER_HOSTS,
                    opener=getattr(self, "_media_opener", None),
                )
            except FetchRefused as exc:
                out.append(Retrieved(error_code=exc.code, error_detail=exc.detail))
                continue
            mime = {
                "image": "image/jpeg",
                "video": "video/mp4",
                "audio": "audio/mpeg",
                "file": "application/octet-stream",
            }[kind]
            out.append(Retrieved(data=data, media_type=mime, filename_hint=""))
        return out
