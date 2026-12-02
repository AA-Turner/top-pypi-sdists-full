from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.create_notification_connection_body_kind import CreateNotificationConnectionBodyKind
from ..types import UNSET, Unset

T = TypeVar("T", bound="CreateNotificationConnectionBody")


@_attrs_define
class CreateNotificationConnectionBody:
    """
    Attributes:
        kind (CreateNotificationConnectionBodyKind): A phone (`push`) is not connected here: the phone app registers
            itself through `POST /v1/me/push-devices`, which proves the token first. Text messages (`sms`) and WhatsApp are
            not connected here either: a person verifies their number and gives consent through `/v1/notification-phone`.
        label (str):
        target (str): The NON-secret half - an address, a channel name, a chat id.
        credential (str | Unset): The credential itself - a Slack incoming-webhook URL, or a Telegram bot token.
            Required for those two kinds and refused for the others: a webhook's signing secret is ours to mint (a customer-
            chosen one would be guessable), and an e-mail address has no credential, which is why it takes a confirmation
            click instead.

            It is never persisted on the row and never returned. It goes straight to the secret vault and the row keeps only
            a pointer.
        personal (bool | Unset): true = this is MY destination and only my own matrix addresses it. The owning user is
            the authenticated principal, never a value in this body. Default: False.
    """

    kind: CreateNotificationConnectionBodyKind
    label: str
    target: str
    credential: str | Unset = UNSET
    personal: bool | Unset = False
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        kind = self.kind.value

        label = self.label

        target = self.target

        credential = self.credential

        personal = self.personal

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "kind": kind,
                "label": label,
                "target": target,
            }
        )
        if credential is not UNSET:
            field_dict["credential"] = credential
        if personal is not UNSET:
            field_dict["personal"] = personal

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        kind = CreateNotificationConnectionBodyKind(d.pop("kind"))

        label = d.pop("label")

        target = d.pop("target")

        credential = d.pop("credential", UNSET)

        personal = d.pop("personal", UNSET)

        create_notification_connection_body = cls(
            kind=kind,
            label=label,
            target=target,
            credential=credential,
            personal=personal,
        )

        create_notification_connection_body.additional_properties = d
        return create_notification_connection_body

    @property
    def additional_keys(self) -> list[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> Any:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: Any) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties
