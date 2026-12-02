from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="MarketplaceDealDeskNotice")


@_attrs_define
class MarketplaceDealDeskNotice:
    """s1014 L69 (docs/1068 §9d, owner Q17) — which of these negotiations our deal desk is helping with, free. Only THAT it
    is assisted; stage, notes and assignee are staff-only. Empty while the deal-desk switch is off for these
    organisations.

        Attributes:
            assisted_thread_ids (list[UUID]):
            from_usd_minor (int): The threshold in US cents.
    """

    assisted_thread_ids: list[UUID]
    from_usd_minor: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        assisted_thread_ids = []
        for assisted_thread_ids_item_data in self.assisted_thread_ids:
            assisted_thread_ids_item = str(assisted_thread_ids_item_data)
            assisted_thread_ids.append(assisted_thread_ids_item)

        from_usd_minor = self.from_usd_minor

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "assisted_thread_ids": assisted_thread_ids,
                "from_usd_minor": from_usd_minor,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        assisted_thread_ids = []
        _assisted_thread_ids = d.pop("assisted_thread_ids")
        for assisted_thread_ids_item_data in _assisted_thread_ids:
            assisted_thread_ids_item = UUID(assisted_thread_ids_item_data)

            assisted_thread_ids.append(assisted_thread_ids_item)

        from_usd_minor = d.pop("from_usd_minor")

        marketplace_deal_desk_notice = cls(
            assisted_thread_ids=assisted_thread_ids,
            from_usd_minor=from_usd_minor,
        )

        marketplace_deal_desk_notice.additional_properties = d
        return marketplace_deal_desk_notice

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
