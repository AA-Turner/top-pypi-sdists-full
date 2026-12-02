from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.site_maker_disposition import SiteMakerDisposition
from ..models.site_maker_target_list_dispositions_item_destructive import SiteMakerTargetListDispositionsItemDestructive

T = TypeVar("T", bound="SiteMakerTargetListDispositionsItem")


@_attrs_define
class SiteMakerTargetListDispositionsItem:
    """
    Attributes:
        value (SiteMakerDisposition): What to do with what is already on the destination. `add_to` keeps every existing
            byte, `revamp` replaces presentation and keeps content, `replace` is destructive and requires a typed
            confirmation and a completed backup. `wordpress` (offered only on a WordPress or WooCommerce site on our own
            hosting, and its default) builds the draft INSIDE WordPress: a block theme made from the design, one WordPress
            page per built page, the home page set as the front page. Nothing existing is deleted, the previous theme stays
            installed, and a full backup is taken first.
        label (str):
        destructive (SiteMakerTargetListDispositionsItemDestructive):
    """

    value: SiteMakerDisposition
    label: str
    destructive: SiteMakerTargetListDispositionsItemDestructive
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        value = self.value.value

        label = self.label

        destructive = self.destructive.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "value": value,
                "label": label,
                "destructive": destructive,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        value = SiteMakerDisposition(d.pop("value"))

        label = d.pop("label")

        destructive = SiteMakerTargetListDispositionsItemDestructive(d.pop("destructive"))

        site_maker_target_list_dispositions_item = cls(
            value=value,
            label=label,
            destructive=destructive,
        )

        site_maker_target_list_dispositions_item.additional_properties = d
        return site_maker_target_list_dispositions_item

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
