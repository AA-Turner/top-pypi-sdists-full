from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.feature_flag_variant import FeatureFlagVariant


T = TypeVar("T", bound="AdminFeatureFlag")


@_attrs_define
class AdminFeatureFlag:
    """
    Attributes:
        key (str):
        active (bool):
        rollout_percent (int):
        name (str | Unset):
        enabled_orgs (list[str] | Unset):
        disabled_orgs (list[str] | Unset): ⛔ Wins over everything, including `enabled_orgs` and the rollout.
        variants (list[FeatureFlagVariant] | Unset):
    """

    key: str
    active: bool
    rollout_percent: int
    name: str | Unset = UNSET
    enabled_orgs: list[str] | Unset = UNSET
    disabled_orgs: list[str] | Unset = UNSET
    variants: list[FeatureFlagVariant] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        key = self.key

        active = self.active

        rollout_percent = self.rollout_percent

        name = self.name

        enabled_orgs: list[str] | Unset = UNSET
        if not isinstance(self.enabled_orgs, Unset):
            enabled_orgs = self.enabled_orgs

        disabled_orgs: list[str] | Unset = UNSET
        if not isinstance(self.disabled_orgs, Unset):
            disabled_orgs = self.disabled_orgs

        variants: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.variants, Unset):
            variants = []
            for variants_item_data in self.variants:
                variants_item = variants_item_data.to_dict()
                variants.append(variants_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "key": key,
                "active": active,
                "rollout_percent": rollout_percent,
            }
        )
        if name is not UNSET:
            field_dict["name"] = name
        if enabled_orgs is not UNSET:
            field_dict["enabled_orgs"] = enabled_orgs
        if disabled_orgs is not UNSET:
            field_dict["disabled_orgs"] = disabled_orgs
        if variants is not UNSET:
            field_dict["variants"] = variants

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.feature_flag_variant import FeatureFlagVariant  # noqa: PLC0415

        d = dict(src_dict)
        key = d.pop("key")

        active = d.pop("active")

        rollout_percent = d.pop("rollout_percent")

        name = d.pop("name", UNSET)

        enabled_orgs = cast(list[str], d.pop("enabled_orgs", UNSET))

        disabled_orgs = cast(list[str], d.pop("disabled_orgs", UNSET))

        _variants = d.pop("variants", UNSET)
        variants: list[FeatureFlagVariant] | Unset = UNSET
        if _variants is not UNSET:
            variants = []
            for variants_item_data in _variants:
                variants_item = FeatureFlagVariant.from_dict(variants_item_data)

                variants.append(variants_item)

        admin_feature_flag = cls(
            key=key,
            active=active,
            rollout_percent=rollout_percent,
            name=name,
            enabled_orgs=enabled_orgs,
            disabled_orgs=disabled_orgs,
            variants=variants,
        )

        admin_feature_flag.additional_properties = d
        return admin_feature_flag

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
