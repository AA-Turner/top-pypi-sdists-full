from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.social_inbox_item import SocialInboxItem
    from ..models.social_inbox_source import SocialInboxSource


T = TypeVar("T", bound="SocialInboxPage")


@_attrs_define
class SocialInboxPage:
    """
    Attributes:
        allowed (bool):
        items (list[SocialInboxItem]):
        next_before (datetime.datetime | None):
        sources (list[SocialInboxSource]):
    """

    allowed: bool
    items: list[SocialInboxItem]
    next_before: datetime.datetime | None
    sources: list[SocialInboxSource]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        allowed = self.allowed

        items = []
        for items_item_data in self.items:
            items_item = items_item_data.to_dict()
            items.append(items_item)

        next_before: None | str
        if isinstance(self.next_before, datetime.datetime):
            next_before = self.next_before.isoformat()
        else:
            next_before = self.next_before

        sources = []
        for sources_item_data in self.sources:
            sources_item = sources_item_data.to_dict()
            sources.append(sources_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "allowed": allowed,
                "items": items,
                "next_before": next_before,
                "sources": sources,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.social_inbox_item import SocialInboxItem  # noqa: PLC0415
        from ..models.social_inbox_source import SocialInboxSource  # noqa: PLC0415

        d = dict(src_dict)
        allowed = d.pop("allowed")

        items = []
        _items = d.pop("items")
        for items_item_data in _items:
            items_item = SocialInboxItem.from_dict(items_item_data)

            items.append(items_item)

        def _parse_next_before(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                next_before_type_0 = datetime.datetime.fromisoformat(data)

                return next_before_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        next_before = _parse_next_before(d.pop("next_before"))

        sources = []
        _sources = d.pop("sources")
        for sources_item_data in _sources:
            sources_item = SocialInboxSource.from_dict(sources_item_data)

            sources.append(sources_item)

        social_inbox_page = cls(
            allowed=allowed,
            items=items,
            next_before=next_before,
            sources=sources,
        )

        social_inbox_page.additional_properties = d
        return social_inbox_page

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
