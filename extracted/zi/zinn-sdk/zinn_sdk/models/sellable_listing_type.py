from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.sellable_listing_type_marketplace import SellableListingTypeMarketplace


T = TypeVar("T", bound="SellableListingType")


@_attrs_define
class SellableListingType:
    """
    Attributes:
        id (UUID):
        key (str):
        name (str):
        archetype (str):
        marketplace (SellableListingTypeMarketplace):
        field_count (int): How many fields this kind of Zinn® will ask for. Derived from the schema on read rather than
            stored, so it cannot drift from the form the seller then sees.
    """

    id: UUID
    key: str
    name: str
    archetype: str
    marketplace: SellableListingTypeMarketplace
    field_count: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        key = self.key

        name = self.name

        archetype = self.archetype

        marketplace = self.marketplace.to_dict()

        field_count = self.field_count

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "key": key,
                "name": name,
                "archetype": archetype,
                "marketplace": marketplace,
                "field_count": field_count,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.sellable_listing_type_marketplace import SellableListingTypeMarketplace  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        key = d.pop("key")

        name = d.pop("name")

        archetype = d.pop("archetype")

        marketplace = SellableListingTypeMarketplace.from_dict(d.pop("marketplace"))

        field_count = d.pop("field_count")

        sellable_listing_type = cls(
            id=id,
            key=key,
            name=name,
            archetype=archetype,
            marketplace=marketplace,
            field_count=field_count,
        )

        sellable_listing_type.additional_properties = d
        return sellable_listing_type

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
