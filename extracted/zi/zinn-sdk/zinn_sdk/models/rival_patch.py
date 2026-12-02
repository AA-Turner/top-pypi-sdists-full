from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.rival_patch_our_products_item import RivalPatchOurProductsItem
from ..models.rival_patch_source import RivalPatchSource
from ..models.rival_patch_tier import RivalPatchTier
from ..types import UNSET, Unset

T = TypeVar("T", bound="RivalPatch")


@_attrs_define
class RivalPatch:
    """Any subset of `RivalWrite`.

    Attributes:
        name (str | Unset):
        our_products (list[RivalPatchOurProductsItem] | Unset):
        source (RivalPatchSource | Unset):
        tier (RivalPatchTier | Unset):
        wporg_slug (str | Unset):
        changelog_url (str | Unset):
        heading_prefix (str | Unset):
        active (bool | Unset):
    """

    name: str | Unset = UNSET
    our_products: list[RivalPatchOurProductsItem] | Unset = UNSET
    source: RivalPatchSource | Unset = UNSET
    tier: RivalPatchTier | Unset = UNSET
    wporg_slug: str | Unset = UNSET
    changelog_url: str | Unset = UNSET
    heading_prefix: str | Unset = UNSET
    active: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        our_products: list[str] | Unset = UNSET
        if not isinstance(self.our_products, Unset):
            our_products = []
            for our_products_item_data in self.our_products:
                our_products_item = our_products_item_data.value
                our_products.append(our_products_item)

        source: str | Unset = UNSET
        if not isinstance(self.source, Unset):
            source = self.source.value

        tier: str | Unset = UNSET
        if not isinstance(self.tier, Unset):
            tier = self.tier.value

        wporg_slug = self.wporg_slug

        changelog_url = self.changelog_url

        heading_prefix = self.heading_prefix

        active = self.active

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if name is not UNSET:
            field_dict["name"] = name
        if our_products is not UNSET:
            field_dict["our_products"] = our_products
        if source is not UNSET:
            field_dict["source"] = source
        if tier is not UNSET:
            field_dict["tier"] = tier
        if wporg_slug is not UNSET:
            field_dict["wporg_slug"] = wporg_slug
        if changelog_url is not UNSET:
            field_dict["changelog_url"] = changelog_url
        if heading_prefix is not UNSET:
            field_dict["heading_prefix"] = heading_prefix
        if active is not UNSET:
            field_dict["active"] = active

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        name = d.pop("name", UNSET)

        _our_products = d.pop("our_products", UNSET)
        our_products: list[RivalPatchOurProductsItem] | Unset = UNSET
        if _our_products is not UNSET:
            our_products = []
            for our_products_item_data in _our_products:
                our_products_item = RivalPatchOurProductsItem(our_products_item_data)

                our_products.append(our_products_item)

        _source = d.pop("source", UNSET)
        source: RivalPatchSource | Unset
        if isinstance(_source, Unset):
            source = UNSET
        else:
            source = RivalPatchSource(_source)

        _tier = d.pop("tier", UNSET)
        tier: RivalPatchTier | Unset
        if isinstance(_tier, Unset):
            tier = UNSET
        else:
            tier = RivalPatchTier(_tier)

        wporg_slug = d.pop("wporg_slug", UNSET)

        changelog_url = d.pop("changelog_url", UNSET)

        heading_prefix = d.pop("heading_prefix", UNSET)

        active = d.pop("active", UNSET)

        rival_patch = cls(
            name=name,
            our_products=our_products,
            source=source,
            tier=tier,
            wporg_slug=wporg_slug,
            changelog_url=changelog_url,
            heading_prefix=heading_prefix,
            active=active,
        )

        rival_patch.additional_properties = d
        return rival_patch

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
