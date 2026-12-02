from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define

T = TypeVar("T", bound="PublicCartMarketplaceCreate")


@_attrs_define
class PublicCartMarketplaceCreate:
    """
    Attributes:
        listing_package_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
    """

    listing_package_id: UUID

    def to_dict(self) -> dict[str, Any]:
        listing_package_id = str(self.listing_package_id)

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "listing_package_id": listing_package_id,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        listing_package_id = UUID(d.pop("listing_package_id"))

        public_cart_marketplace_create = cls(
            listing_package_id=listing_package_id,
        )

        return public_cart_marketplace_create
