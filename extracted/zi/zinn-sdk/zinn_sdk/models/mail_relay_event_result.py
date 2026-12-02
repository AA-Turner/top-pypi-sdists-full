from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="MailRelayEventResult")


@_attrs_define
class MailRelayEventResult:
    """
    Attributes:
        received (int):
        counted (int):
        ignored (int):
        unknown_senders (int):
        suspended (int):
    """

    received: int
    counted: int
    ignored: int
    unknown_senders: int
    suspended: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        received = self.received

        counted = self.counted

        ignored = self.ignored

        unknown_senders = self.unknown_senders

        suspended = self.suspended

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "received": received,
                "counted": counted,
                "ignored": ignored,
                "unknown_senders": unknown_senders,
                "suspended": suspended,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        received = d.pop("received")

        counted = d.pop("counted")

        ignored = d.pop("ignored")

        unknown_senders = d.pop("unknown_senders")

        suspended = d.pop("suspended")

        mail_relay_event_result = cls(
            received=received,
            counted=counted,
            ignored=ignored,
            unknown_senders=unknown_senders,
            suspended=suspended,
        )

        mail_relay_event_result.additional_properties = d
        return mail_relay_event_result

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
