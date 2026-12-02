from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="PostPlacementCreate")


@_attrs_define
class PostPlacementCreate:
    """
    Attributes:
        site_id (UUID):
        publish_at (datetime.datetime):
        category (str | Unset):  Default: ''.
    """

    site_id: UUID
    publish_at: datetime.datetime
    category: str | Unset = ""
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        site_id = str(self.site_id)

        publish_at = self.publish_at.isoformat()

        category = self.category

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "site_id": site_id,
                "publish_at": publish_at,
            }
        )
        if category is not UNSET:
            field_dict["category"] = category

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        site_id = UUID(d.pop("site_id"))

        publish_at = datetime.datetime.fromisoformat(d.pop("publish_at"))

        category = d.pop("category", UNSET)

        post_placement_create = cls(
            site_id=site_id,
            publish_at=publish_at,
            category=category,
        )

        post_placement_create.additional_properties = d
        return post_placement_create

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
