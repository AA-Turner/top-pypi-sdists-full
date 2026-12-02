from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.outbound_mail_state_providers_item_fields_item_kind import OutboundMailStateProvidersItemFieldsItemKind
from ..types import UNSET, Unset

T = TypeVar("T", bound="OutboundMailStateProvidersItemFieldsItem")


@_attrs_define
class OutboundMailStateProvidersItemFieldsItem:
    """
    Attributes:
        name (str):
        label (str):
        required (bool):
        kind (OutboundMailStateProvidersItemFieldsItemKind):
        default (Any | Unset):
        placeholder (str | Unset):
        choices (list[str] | Unset):
    """

    name: str
    label: str
    required: bool
    kind: OutboundMailStateProvidersItemFieldsItemKind
    default: Any | Unset = UNSET
    placeholder: str | Unset = UNSET
    choices: list[str] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        label = self.label

        required = self.required

        kind = self.kind.value

        default = self.default

        placeholder = self.placeholder

        choices: list[str] | Unset = UNSET
        if not isinstance(self.choices, Unset):
            choices = self.choices

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "name": name,
                "label": label,
                "required": required,
                "kind": kind,
            }
        )
        if default is not UNSET:
            field_dict["default"] = default
        if placeholder is not UNSET:
            field_dict["placeholder"] = placeholder
        if choices is not UNSET:
            field_dict["choices"] = choices

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        name = d.pop("name")

        label = d.pop("label")

        required = d.pop("required")

        kind = OutboundMailStateProvidersItemFieldsItemKind(d.pop("kind"))

        default = d.pop("default", UNSET)

        placeholder = d.pop("placeholder", UNSET)

        choices = cast(list[str], d.pop("choices", UNSET))

        outbound_mail_state_providers_item_fields_item = cls(
            name=name,
            label=label,
            required=required,
            kind=kind,
            default=default,
            placeholder=placeholder,
            choices=choices,
        )

        outbound_mail_state_providers_item_fields_item.additional_properties = d
        return outbound_mail_state_providers_item_fields_item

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
