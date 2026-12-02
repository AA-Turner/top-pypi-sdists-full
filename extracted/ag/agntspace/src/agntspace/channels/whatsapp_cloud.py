"""WhatsApp Business Cloud API channel — Meta's first-party hosted path.

Hermes-borrow #3 (their v0.17 shipped an official Cloud API adapter
alongside Baileys; re-implemented from the idea only). This is the
no-bridge WhatsApp: webhook inbound + Graph API send outbound, exactly
the MessengerChannel shape — no Node sidecar, no QR pairing, no session
files, none of the Baileys supervision machinery. Coexists with the
Baileys ``whatsapp`` channel under the distinct name ``whatsapp_cloud``;
users with WhatsApp Business API credentials point Meta's webhook at
``/api/channels/whatsapp_cloud/webhook`` and connect with an access
token + phone-number id.

Credentials (access_token, phone_number_id, verify_token) persist ONLY
via the encrypted store (Rule 7 — ``save_channel_credentials`` in the
connect route); boot restore re-registers the channel from that store.
"""

from __future__ import annotations

import logging
from collections.abc import Callable
from typing import Any

import httpx

from agntspace.channels.base import Channel, ChannelMessage
from agntspace.channels.inbound_attachments import (
    FetchRefused,
    Retrieved,
    fetch_graph_media,
)

log = logging.getLogger(__name__)

GRAPH_API = "https://graph.facebook.com/v21.0"

# WhatsApp text messages cap at 4096 chars; chunk under it.
_CHUNK_CHARS = 4000  # arch:deterministic — protocol limit, not strategy


class WhatsAppCloudChannel(Channel):
    """WhatsApp via the official Business Cloud API (webhook + Graph send)."""

    name = "whatsapp_cloud"

    def __init__(
        self,
        access_token: str,
        phone_number_id: str,
        verify_token: str = "",
    ) -> None:
        self._token = access_token
        self._phone_number_id = phone_number_id
        self._verify_token = verify_token
        self._connected = False
        self._message_callback: Callable | None = None
        self._chat_id: str | None = None

    async def connect(self) -> None:
        """Validate the token + phone number id against the Graph API."""
        async with httpx.AsyncClient(timeout=15) as client:
            resp = await client.get(
                f"{GRAPH_API}/{self._phone_number_id}",
                headers={"Authorization": f"Bearer {self._token}"},
            )
            data = resp.json()
            if data.get("error"):
                raise ConnectionError(
                    "WhatsApp Cloud credentials invalid: "
                    f"{data['error'].get('message', data)}"
                )
            log.info(
                "WhatsApp Cloud connected: %s (%s)",
                data.get("display_phone_number", "?"), self._phone_number_id,
            )
        self._connected = True
        self._mark_active()

    async def disconnect(self) -> None:
        self._connected = False
        self._mark_disconnected()
        log.info("WhatsApp Cloud disconnected")

    async def send_message(self, chat_id: str, text: str) -> None:
        """Require acknowledgement for every chunk; stop and raise on failure."""
        if not text:
            return
        if not self._token or not self._phone_number_id or not chat_id:
            raise ValueError("WhatsApp Cloud delivery requires credentials and a destination")
        chunks = [text[i: i + _CHUNK_CHARS] for i in range(0, len(text), _CHUNK_CHARS)]
        async with httpx.AsyncClient(timeout=15) as client:
            for chunk in chunks:
                try:
                    resp = await client.post(
                        f"{GRAPH_API}/{self._phone_number_id}/messages",
                        headers={"Authorization": f"Bearer {self._token}"},
                        json={
                            "messaging_product": "whatsapp",
                            "to": chat_id,
                            "type": "text",
                            "text": {"body": chunk},
                        },
                    )
                except httpx.HTTPError:
                    raise RuntimeError("WhatsApp Cloud message transport failed") from None
                if not 200 <= resp.status_code < 300:
                    raise RuntimeError(f"WhatsApp Cloud message rejected (HTTP {resp.status_code})")
                try:
                    data = resp.json()
                except ValueError:
                    raise RuntimeError("WhatsApp Cloud message acknowledgement is invalid") from None
                messages = data.get("messages") if isinstance(data, dict) else None
                if (
                    not isinstance(data, dict)
                    or "error" in data
                    or not isinstance(messages, list)
                    or not messages
                    or not isinstance(messages[0], dict)
                    or not isinstance(messages[0].get("id"), str)
                    or not messages[0]["id"]
                ):
                    raise RuntimeError("WhatsApp Cloud did not acknowledge the message")

    async def send_notification(self, chat_id: str, text: str) -> None:
        await self.send_message(chat_id, f"\U0001f514 {text}")

    @property
    def is_connected(self) -> bool:
        return self._connected

    def verify_webhook(self, mode: str, token: str, challenge: str) -> str | None:
        """Handle the Meta webhook verification GET request."""
        if mode == "subscribe" and token == self._verify_token:
            log.info("WhatsApp Cloud webhook verified")
            return challenge
        log.warning("WhatsApp Cloud webhook verification failed (bad token)")
        return None

    async def handle_webhook(self, payload: dict[str, Any]) -> str | None:
        """Process an incoming Cloud API webhook event.

        Meta batches entries; each change's ``value`` carries either
        ``messages`` (inbound — process) or ``statuses`` (delivery
        receipts for OUR sends — skip). Text goes to the agent. Image,
        document, audio, video, and sticker are downloaded by Graph media
        id and filed. A file with no caption is not handed to the agent.
        Other types stay a typed placeholder because there are no bytes.
        """
        if payload.get("object") != "whatsapp_business_account":
            return None

        for entry in payload.get("entry", []):
            for change in entry.get("changes", []):
                value = change.get("value", {})
                if value.get("messaging_product") not in ("whatsapp", None):
                    continue
                for message in value.get("messages", []):
                    sender = message.get("from", "")
                    if not sender:
                        continue
                    msg_type = message.get("type", "")
                    retrieved: list[Retrieved] = []
                    if msg_type == "text":
                        text = (message.get("text") or {}).get("body", "")
                    elif msg_type in {"image", "document", "audio", "video", "sticker"}:
                        media = message.get(msg_type)
                        media = media if isinstance(media, dict) else {}
                        text = str(media.get("caption") or "")
                        retrieved = [await self._retrieve_media(media)]
                    else:
                        # location, contacts, and anything else have no bytes.
                        text = f"[{msg_type or 'unsupported'} message]"
                    text, file_reply = self.store_inbound(
                        chat_id=sender, text=text, retrieved=retrieved,
                    )
                    self._chat_id = sender
                    if file_reply is not None:
                        await self.send_message(sender, file_reply)
                        return file_reply
                    if not text:
                        continue

                    channel_msg = ChannelMessage(
                        channel="whatsapp_cloud",
                        sender=sender,
                        text=text,
                        metadata={
                            "chat_id": sender,
                            "message_id": message.get("id", ""),
                            "message_type": msg_type,
                        },
                    )

                    if self._message_callback:
                        response = await self._message_callback(channel_msg)
                        if response:
                            await self.send_message(sender, response)
                        return response

        return None

    async def _retrieve_media(self, media: dict) -> Retrieved:
        media_id = str(media.get("id") or "")
        if not media_id:
            return Retrieved(
                error_code="no_media_id",
                error_detail="the message had no media id",
            )
        try:
            data = await fetch_graph_media(
                media_id,
                self._token,
                opener=getattr(self, "_media_opener", None),
            )
        except FetchRefused as exc:
            return Retrieved(error_code=exc.code, error_detail=exc.detail)
        return Retrieved(
            data=data,
            media_type=str(media.get("mime_type") or ""),
            filename_hint=str(media.get("filename") or ""),
        )
