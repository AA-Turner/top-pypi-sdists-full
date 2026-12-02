from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="UserTextTranslation")


@_attrs_define
class UserTextTranslation:
    """
    Attributes:
        text (str): The machine translation for this reader.
        locale (str): BCP-47 language it was translated into.
        from_locale (str): BCP-47 language of the original, as detected from the text.
    """

    text: str
    locale: str
    from_locale: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        text = self.text

        locale = self.locale

        from_locale = self.from_locale

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "text": text,
                "locale": locale,
                "from_locale": from_locale,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        text = d.pop("text")

        locale = d.pop("locale")

        from_locale = d.pop("from_locale")

        user_text_translation = cls(
            text=text,
            locale=locale,
            from_locale=from_locale,
        )

        user_text_translation.additional_properties = d
        return user_text_translation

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
