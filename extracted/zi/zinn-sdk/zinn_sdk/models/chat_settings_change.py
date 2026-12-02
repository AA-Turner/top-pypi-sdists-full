from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.chat_settings_change_field import ChatSettingsChangeField

T = TypeVar("T", bound="ChatSettingsChange")


@_attrs_define
class ChatSettingsChange:
    """
    Attributes:
        field (ChatSettingsChangeField):
        key (None | str): The saved reply's shortcut when `field` is `canned_reply`.
        before (Any): The current value. For `logo` a sha256 or null; for `canned_reply` an object with `title` and
            `body`, or null when the reply does not exist yet.
        after (Any): The value the copy or import writes, in the same shape as `before`.
    """

    field: ChatSettingsChangeField
    key: None | str
    before: Any
    after: Any
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        field = self.field.value

        key: None | str
        key = self.key

        before = self.before

        after = self.after

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "field": field,
                "key": key,
                "before": before,
                "after": after,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        field = ChatSettingsChangeField(d.pop("field"))

        def _parse_key(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        key = _parse_key(d.pop("key"))

        before = d.pop("before")

        after = d.pop("after")

        chat_settings_change = cls(
            field=field,
            key=key,
            before=before,
            after=after,
        )

        chat_settings_change.additional_properties = d
        return chat_settings_change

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
