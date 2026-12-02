from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="BulkUpsertListingsBodyRowsItem")


@_attrs_define
class BulkUpsertListingsBodyRowsItem:
    """`site_domain`*, `price_usd`*, `link_type`* (dofollow|nofollow), `link_duration`* (permanent|twelve_months|monthly),
    `link_guarantee` (three_months|six_months|twelve_months|twentyfour_months|lifetime, or paid_period for a monthly
    rental; default twelve_months), `traffic_bracket`, `niche`, `category`, `delivery_days`, `title`, `summary`,
    `sample_url`.

    """

    additional_properties: dict[str, str] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        bulk_upsert_listings_body_rows_item = cls()

        bulk_upsert_listings_body_rows_item.additional_properties = d
        return bulk_upsert_listings_body_rows_item

    @property
    def additional_keys(self) -> list[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> str:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: str) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties
