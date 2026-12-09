from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="PublicChatConfigProactive")


@_attrs_define
class PublicChatConfigProactive:
    """Present only when a proactive bubble is set AND the tier includes it (Premium). Shown on the page only, `after`
    seconds in, when the path contains `path`.

        Attributes:
            message (str | Unset):
            after (int | Unset):
            path (str | Unset):
    """

    message: str | Unset = UNSET
    after: int | Unset = UNSET
    path: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        message = self.message

        after = self.after

        path = self.path

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if message is not UNSET:
            field_dict["message"] = message
        if after is not UNSET:
            field_dict["after"] = after
        if path is not UNSET:
            field_dict["path"] = path

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        message = d.pop("message", UNSET)

        after = d.pop("after", UNSET)

        path = d.pop("path", UNSET)

        public_chat_config_proactive = cls(
            message=message,
            after=after,
            path=path,
        )

        public_chat_config_proactive.additional_properties = d
        return public_chat_config_proactive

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
