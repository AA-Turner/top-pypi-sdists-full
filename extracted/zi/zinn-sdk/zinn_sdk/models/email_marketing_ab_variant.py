from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="EmailMarketingAbVariant")


@_attrs_define
class EmailMarketingAbVariant:
    """
    Attributes:
        subject (str):
        sent (int):
        opened (int): Unique opens.
        clicked (int): Unique clicks.
    """

    subject: str
    sent: int
    opened: int
    clicked: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        subject = self.subject

        sent = self.sent

        opened = self.opened

        clicked = self.clicked

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "subject": subject,
                "sent": sent,
                "opened": opened,
                "clicked": clicked,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        subject = d.pop("subject")

        sent = d.pop("sent")

        opened = d.pop("opened")

        clicked = d.pop("clicked")

        email_marketing_ab_variant = cls(
            subject=subject,
            sent=sent,
            opened=opened,
            clicked=clicked,
        )

        email_marketing_ab_variant.additional_properties = d
        return email_marketing_ab_variant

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
