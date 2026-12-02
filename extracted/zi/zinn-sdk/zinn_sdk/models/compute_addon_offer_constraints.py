from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="ComputeAddonOfferConstraints")


@_attrs_define
class ComputeAddonOfferConstraints:
    """Facts about what the option needs or gives — `min_ram_mb` for cPanel and Windows, `disk_gb` for a disk, `max_sites`
    for a cPanel tier, `vps_type` for a size-specific backup row. Read them to explain a choice, never to re-derive
    whether it is offered: this endpoint has already filtered on them.

    """

    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        compute_addon_offer_constraints = cls()

        compute_addon_offer_constraints.additional_properties = d
        return compute_addon_offer_constraints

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
