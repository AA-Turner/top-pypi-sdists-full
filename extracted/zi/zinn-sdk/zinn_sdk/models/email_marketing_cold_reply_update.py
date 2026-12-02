from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.email_marketing_cold_reply_update_label import EmailMarketingColdReplyUpdateLabel
from ..types import UNSET, Unset

T = TypeVar("T", bound="EmailMarketingColdReplyUpdate")


@_attrs_define
class EmailMarketingColdReplyUpdate:
    """
    Attributes:
        read (bool | Unset):
        label (EmailMarketingColdReplyUpdateLabel | Unset):
    """

    read: bool | Unset = UNSET
    label: EmailMarketingColdReplyUpdateLabel | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        read = self.read

        label: str | Unset = UNSET
        if not isinstance(self.label, Unset):
            label = self.label.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if read is not UNSET:
            field_dict["read"] = read
        if label is not UNSET:
            field_dict["label"] = label

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        read = d.pop("read", UNSET)

        _label = d.pop("label", UNSET)
        label: EmailMarketingColdReplyUpdateLabel | Unset
        if isinstance(_label, Unset):
            label = UNSET
        else:
            label = EmailMarketingColdReplyUpdateLabel(_label)

        email_marketing_cold_reply_update = cls(
            read=read,
            label=label,
        )

        email_marketing_cold_reply_update.additional_properties = d
        return email_marketing_cold_reply_update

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
