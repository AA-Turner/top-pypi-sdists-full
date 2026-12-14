from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="SocialPostCategory")


@_attrs_define
class SocialPostCategory:
    """
    Attributes:
        post_id (UUID):
        category_id (None | UUID):
        recycle_count (int):
        last_recycled_at (datetime.datetime | None):
    """

    post_id: UUID
    category_id: None | UUID
    recycle_count: int
    last_recycled_at: datetime.datetime | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        post_id = str(self.post_id)

        category_id: None | str
        if isinstance(self.category_id, UUID):
            category_id = str(self.category_id)
        else:
            category_id = self.category_id

        recycle_count = self.recycle_count

        last_recycled_at: None | str
        if isinstance(self.last_recycled_at, datetime.datetime):
            last_recycled_at = self.last_recycled_at.isoformat()
        else:
            last_recycled_at = self.last_recycled_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "post_id": post_id,
                "category_id": category_id,
                "recycle_count": recycle_count,
                "last_recycled_at": last_recycled_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        post_id = UUID(d.pop("post_id"))

        def _parse_category_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                category_id_type_0 = UUID(data)

                return category_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        category_id = _parse_category_id(d.pop("category_id"))

        recycle_count = d.pop("recycle_count")

        def _parse_last_recycled_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_recycled_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_recycled_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        last_recycled_at = _parse_last_recycled_at(d.pop("last_recycled_at"))

        social_post_category = cls(
            post_id=post_id,
            category_id=category_id,
            recycle_count=recycle_count,
            last_recycled_at=last_recycled_at,
        )

        social_post_category.additional_properties = d
        return social_post_category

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
