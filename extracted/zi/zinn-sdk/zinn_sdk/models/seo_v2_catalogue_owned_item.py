from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.seo_v2_catalogue_owned_item_status import SeoV2CatalogueOwnedItemStatus

T = TypeVar("T", bound="SeoV2CatalogueOwnedItem")


@_attrs_define
class SeoV2CatalogueOwnedItem:
    """
    Attributes:
        code (str):
        name (str):
        category (str):
        status (SeoV2CatalogueOwnedItemStatus):
        since (datetime.datetime):
    """

    code: str
    name: str
    category: str
    status: SeoV2CatalogueOwnedItemStatus
    since: datetime.datetime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        code = self.code

        name = self.name

        category = self.category

        status = self.status.value

        since = self.since.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "code": code,
                "name": name,
                "category": category,
                "status": status,
                "since": since,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        code = d.pop("code")

        name = d.pop("name")

        category = d.pop("category")

        status = SeoV2CatalogueOwnedItemStatus(d.pop("status"))

        since = datetime.datetime.fromisoformat(d.pop("since"))

        seo_v2_catalogue_owned_item = cls(
            code=code,
            name=name,
            category=category,
            status=status,
            since=since,
        )

        seo_v2_catalogue_owned_item.additional_properties = d
        return seo_v2_catalogue_owned_item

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
