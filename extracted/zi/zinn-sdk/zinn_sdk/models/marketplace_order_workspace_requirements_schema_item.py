from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.user_text_class import UserTextClass
from ..types import UNSET, Unset

T = TypeVar("T", bound="MarketplaceOrderWorkspaceRequirementsSchemaItem")


@_attrs_define
class MarketplaceOrderWorkspaceRequirementsSchemaItem:
    """
    Attributes:
        text_class (UserTextClass | Unset): docs/1067, ADR 0039. `verbatim`: published or identifying text (anchor
            texts, URLs, keywords, brand names, domains), never translated anywhere. `communication`: text for a person to
            read, translated per reader with the original shown. `structured`: numbers, choices, dates and money, never
            translated.
    """

    text_class: UserTextClass | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        text_class: str | Unset = UNSET
        if not isinstance(self.text_class, Unset):
            text_class = self.text_class.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if text_class is not UNSET:
            field_dict["text_class"] = text_class

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        _text_class = d.pop("text_class", UNSET)
        text_class: UserTextClass | Unset
        if isinstance(_text_class, Unset):
            text_class = UNSET
        else:
            text_class = UserTextClass(_text_class)

        marketplace_order_workspace_requirements_schema_item = cls(
            text_class=text_class,
        )

        marketplace_order_workspace_requirements_schema_item.additional_properties = d
        return marketplace_order_workspace_requirements_schema_item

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
