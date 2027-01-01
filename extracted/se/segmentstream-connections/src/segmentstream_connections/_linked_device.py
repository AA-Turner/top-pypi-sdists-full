"""Workspace connections authorized by linking an existing WhatsApp device."""

from typing import Annotated, ClassVar, Literal

from pydantic import BaseModel, ConfigDict, StringConstraints, field_validator


class WhatsAppLinkedDeviceConnection(BaseModel):
    """Connect an existing WhatsApp account as a linked device.

    This connection uses Baileys, an unofficial WhatsApp Web client. WhatsApp may
    restrict the account. Pairing belongs to an authorized workspace operator.
    The declaration contains no phone number, QR code, session keys or credentials.
    """

    model_config = ConfigDict(extra="forbid", frozen=True)

    type: ClassVar[Literal["linked_device"]] = "linked_device"
    provider: ClassVar[Literal["whatsapp_linked_device"]] = "whatsapp_linked_device"
    key: Annotated[str, StringConstraints(pattern=r"^[a-z][a-z0-9_]{0,63}$")]
    name: Annotated[str, StringConstraints(min_length=2, max_length=80)] = "WhatsApp Linked Device"

    @field_validator("name", mode="before")
    @classmethod
    def normalize_name(cls, value: object) -> object:
        return " ".join(value.split()) if isinstance(value, str) else value
