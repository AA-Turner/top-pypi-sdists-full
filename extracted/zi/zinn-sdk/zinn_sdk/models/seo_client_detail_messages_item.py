from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.seo_client_detail_messages_item_from import SeoClientDetailMessagesItemFrom
from ..types import UNSET, Unset

T = TypeVar("T", bound="SeoClientDetailMessagesItem")


@_attrs_define
class SeoClientDetailMessagesItem:
    """
    Attributes:
        id (UUID):
        from_ (SeoClientDetailMessagesItemFrom):
        body (str):
        created_at (datetime.datetime):
        author (str | Unset):
    """

    id: UUID
    from_: SeoClientDetailMessagesItemFrom
    body: str
    created_at: datetime.datetime
    author: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        from_ = self.from_.value

        body = self.body

        created_at = self.created_at.isoformat()

        author = self.author

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "from": from_,
                "body": body,
                "created_at": created_at,
            }
        )
        if author is not UNSET:
            field_dict["author"] = author

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        from_ = SeoClientDetailMessagesItemFrom(d.pop("from"))

        body = d.pop("body")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        author = d.pop("author", UNSET)

        seo_client_detail_messages_item = cls(
            id=id,
            from_=from_,
            body=body,
            created_at=created_at,
            author=author,
        )

        seo_client_detail_messages_item.additional_properties = d
        return seo_client_detail_messages_item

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
