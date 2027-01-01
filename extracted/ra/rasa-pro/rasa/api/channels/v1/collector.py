"""Collector output channel builtin for Mantle."""

from __future__ import annotations

from typing import Any, Dict, Optional

from rasa.api.channels._collector import CollectingOutputChannelMarker
from rasa.api.channels.v1.base import OutputChannel


class CollectingOutputChannel(OutputChannel, CollectingOutputChannelMarker):
    """Output channel that collects send messages in a list."""

    def __init__(self) -> None:
        """Initialise list to collect messages."""
        super().__init__()
        self.messages: list[Dict[str, Any]] = []

    @classmethod
    def name(cls) -> str:
        """Name of the channel."""
        return "collector"

    def latest_output(self) -> Optional[Dict[str, Any]]:
        """Return the most recent collected message, if any."""
        if self.messages:
            return self.messages[-1]
        return None

    async def send_text_message(
        self,
        recipient_id: str,
        text: str,
        **kwargs: Any,
    ) -> None:
        for message_part in text.strip().split("\n\n"):
            await self._persist_message(self._message(recipient_id, text=message_part))

    async def send_image_url(
        self, recipient_id: str, image: str, **kwargs: Any
    ) -> None:
        """Send an image by collecting its URL."""
        await self._persist_message(self._message(recipient_id, image=image))

    async def send_attachment(
        self, recipient_id: str, attachment: str, **kwargs: Any
    ) -> None:
        """Send an attachment by collecting it."""
        await self._persist_message(self._message(recipient_id, attachment=attachment))

    async def send_text_with_buttons(
        self,
        recipient_id: str,
        text: str,
        buttons: list[Dict[str, Any]],
        **kwargs: Any,
    ) -> None:
        await self._persist_message(
            self._message(recipient_id, text=text, buttons=buttons)
        )

    async def send_buttons(
        self,
        recipient_id: str,
        buttons: list[Dict[str, Any]],
        **kwargs: Any,
    ) -> None:
        """Persist buttons without a text field."""
        if not buttons:
            return
        await self._persist_message(self._message(recipient_id, buttons=buttons))

    async def send_custom_json(
        self, recipient_id: str, json_message: Dict[str, Any], **kwargs: Any
    ) -> None:
        await self._persist_message(self._message(recipient_id, custom=json_message))

    @staticmethod
    def _message(
        recipient_id: str,
        text: Optional[str] = None,
        image: Optional[str] = None,
        buttons: Optional[list[Dict[str, Any]]] = None,
        attachment: Optional[str] = None,
        custom: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Create a message object that will be stored."""
        obj = {
            "recipient_id": recipient_id,
            "text": text,
            "image": image,
            "buttons": buttons,
            "attachment": attachment,
            "custom": custom,
        }
        return {k: v for k, v in obj.items() if v is not None}

    async def _persist_message(self, message: Dict[str, Any]) -> None:
        self.messages.append(message)
