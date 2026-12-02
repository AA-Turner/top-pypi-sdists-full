from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="FeatureFlagWrite")


@_attrs_define
class FeatureFlagWrite:
    """
    Attributes:
        name (str | Unset):
        active (bool | Unset):
        rollout_percent (int | Unset):
        enabled_orgs (list[str] | Unset):
        disabled_orgs (list[str] | Unset):
        variants (list[list[Any]] | Unset): `[[key, percent], …]`. ⛔ Percentages must total 100 — the vendor does not
            check, and a 50/40 split puts a tenth of the estate in the experiment and in no arm.
    """

    name: str | Unset = UNSET
    active: bool | Unset = UNSET
    rollout_percent: int | Unset = UNSET
    enabled_orgs: list[str] | Unset = UNSET
    disabled_orgs: list[str] | Unset = UNSET
    variants: list[list[Any]] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        active = self.active

        rollout_percent = self.rollout_percent

        enabled_orgs: list[str] | Unset = UNSET
        if not isinstance(self.enabled_orgs, Unset):
            enabled_orgs = self.enabled_orgs

        disabled_orgs: list[str] | Unset = UNSET
        if not isinstance(self.disabled_orgs, Unset):
            disabled_orgs = self.disabled_orgs

        variants: list[list[Any]] | Unset = UNSET
        if not isinstance(self.variants, Unset):
            variants = []
            for variants_item_data in self.variants:
                variants_item = variants_item_data

                variants.append(variants_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if name is not UNSET:
            field_dict["name"] = name
        if active is not UNSET:
            field_dict["active"] = active
        if rollout_percent is not UNSET:
            field_dict["rollout_percent"] = rollout_percent
        if enabled_orgs is not UNSET:
            field_dict["enabled_orgs"] = enabled_orgs
        if disabled_orgs is not UNSET:
            field_dict["disabled_orgs"] = disabled_orgs
        if variants is not UNSET:
            field_dict["variants"] = variants

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        name = d.pop("name", UNSET)

        active = d.pop("active", UNSET)

        rollout_percent = d.pop("rollout_percent", UNSET)

        enabled_orgs = cast(list[str], d.pop("enabled_orgs", UNSET))

        disabled_orgs = cast(list[str], d.pop("disabled_orgs", UNSET))

        _variants = d.pop("variants", UNSET)
        variants: list[list[Any]] | Unset = UNSET
        if _variants is not UNSET:
            variants = []
            for variants_item_data in _variants:
                variants_item = cast(list[Any], variants_item_data)

                variants.append(variants_item)

        feature_flag_write = cls(
            name=name,
            active=active,
            rollout_percent=rollout_percent,
            enabled_orgs=enabled_orgs,
            disabled_orgs=disabled_orgs,
            variants=variants,
        )

        feature_flag_write.additional_properties = d
        return feature_flag_write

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
