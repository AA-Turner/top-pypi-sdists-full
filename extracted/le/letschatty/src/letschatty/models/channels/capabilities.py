"""What an account of a channel can do (Instagram TDD D11): the backend says it, the frontend and the use cases
read it instead of asking `channel == …`.

- `templates`: approved templates, continuous conversation, scheduled templates.
- `campaigns`: bulk sends.
- `phone`: the person has a phone number (call, copy the number, search by phone).
- `delivery_receipts`: the channel confirms that a message was delivered (WhatsApp's `delivered` status). Instagram
  only sends `messaging_seen` (read), never «delivered»: without this, every Instagram message showed «WhatsApp no
  confirmó que le llegó…».
"""
from pydantic import BaseModel, ConfigDict


class ChannelCapabilities(BaseModel):
    templates: bool
    campaigns: bool
    phone: bool
    delivery_receipts: bool

    model_config = ConfigDict(frozen=True)


WHATSAPP_CAPABILITIES = ChannelCapabilities(templates=True, campaigns=True, phone=True, delivery_receipts=True)
INSTAGRAM_CAPABILITIES = ChannelCapabilities(templates=False, campaigns=False, phone=False, delivery_receipts=False)
