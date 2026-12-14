from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="StartMyEmailChangeResponse202")


@_attrs_define
class StartMyEmailChangeResponse202:
    """
    Attributes:
        ticket (str):
        sent_to (str):
        old_code_required (bool): False when the current address was never confirmed: the confirm step then needs only
            the code mailed to the new address.
    """

    ticket: str
    sent_to: str
    old_code_required: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        ticket = self.ticket

        sent_to = self.sent_to

        old_code_required = self.old_code_required

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "ticket": ticket,
                "sent_to": sent_to,
                "old_code_required": old_code_required,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        ticket = d.pop("ticket")

        sent_to = d.pop("sent_to")

        old_code_required = d.pop("old_code_required")

        start_my_email_change_response_202 = cls(
            ticket=ticket,
            sent_to=sent_to,
            old_code_required=old_code_required,
        )

        start_my_email_change_response_202.additional_properties = d
        return start_my_email_change_response_202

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
