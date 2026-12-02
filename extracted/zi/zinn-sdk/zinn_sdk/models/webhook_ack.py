from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.webhook_ack_mode import WebhookAckMode
from ..models.webhook_ack_status import WebhookAckStatus
from ..types import UNSET, Unset

T = TypeVar("T", bound="WebhookAck")


@_attrs_define
class WebhookAck:
    """
    Attributes:
        status (WebhookAckStatus): `handled` — acted on. `ignored` — a valid event of a type Zinn® does not consume.
            `duplicate` — already processed; Stripe may stop redelivering. Example: handled.
        mode (WebhookAckMode | Unset): Present only when a payment provider's TEST-mode event reached the live endpoint:
            it was verified with the test secret and deliberately not acted on (`status` is `ignored`).
    """

    status: WebhookAckStatus
    mode: WebhookAckMode | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        status = self.status.value

        mode: str | Unset = UNSET
        if not isinstance(self.mode, Unset):
            mode = self.mode.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "status": status,
            }
        )
        if mode is not UNSET:
            field_dict["mode"] = mode

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        status = WebhookAckStatus(d.pop("status"))

        _mode = d.pop("mode", UNSET)
        mode: WebhookAckMode | Unset
        if isinstance(_mode, Unset):
            mode = UNSET
        else:
            mode = WebhookAckMode(_mode)

        webhook_ack = cls(
            status=status,
            mode=mode,
        )

        webhook_ack.additional_properties = d
        return webhook_ack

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
