from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="PublicChatConfigPrechat")


@_attrs_define
class PublicChatConfigPrechat:
    """Present only when the form is switched on AND the tier includes it (Premium): the widget asks name, email and
    question before the first message.

        Attributes:
            email_required (bool | Unset):
    """

    email_required: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        email_required = self.email_required

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if email_required is not UNSET:
            field_dict["email_required"] = email_required

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        email_required = d.pop("email_required", UNSET)

        public_chat_config_prechat = cls(
            email_required=email_required,
        )

        public_chat_config_prechat.additional_properties = d
        return public_chat_config_prechat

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
