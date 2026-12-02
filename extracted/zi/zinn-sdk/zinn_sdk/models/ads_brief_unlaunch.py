from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_brief_unlaunch_status import AdsBriefUnlaunchStatus

if TYPE_CHECKING:
    from ..models.ads_brief_unlaunch_items_item import AdsBriefUnlaunchItemsItem


T = TypeVar("T", bound="AdsBriefUnlaunch")


@_attrs_define
class AdsBriefUnlaunch:
    """za-317: a brief's Unlaunch. `status` is empty (launched, or never launched), `pausing` (pauses wait for approval, or
    a launch change is still being applied) or `done` (everything the brief launched is paused or gone: the offering's
    ceiling and currency are free). Nothing is ever deleted; the brief, its plans and every change are kept.

        Attributes:
            status (AdsBriefUnlaunchStatus):
            requested_at (datetime.datetime | None):
            unlaunched_at (datetime.datetime | None):
            items (list[AdsBriefUnlaunchItemsItem]): One entry per launched change and per campaign it created.
    """

    status: AdsBriefUnlaunchStatus
    requested_at: datetime.datetime | None
    unlaunched_at: datetime.datetime | None
    items: list[AdsBriefUnlaunchItemsItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        status = self.status.value

        requested_at: None | str
        if isinstance(self.requested_at, datetime.datetime):
            requested_at = self.requested_at.isoformat()
        else:
            requested_at = self.requested_at

        unlaunched_at: None | str
        if isinstance(self.unlaunched_at, datetime.datetime):
            unlaunched_at = self.unlaunched_at.isoformat()
        else:
            unlaunched_at = self.unlaunched_at

        items = []
        for items_item_data in self.items:
            items_item = items_item_data.to_dict()
            items.append(items_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "status": status,
                "requested_at": requested_at,
                "unlaunched_at": unlaunched_at,
                "items": items,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_brief_unlaunch_items_item import AdsBriefUnlaunchItemsItem  # noqa: PLC0415

        d = dict(src_dict)
        status = AdsBriefUnlaunchStatus(d.pop("status"))

        def _parse_requested_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                requested_at_type_0 = datetime.datetime.fromisoformat(data)

                return requested_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        requested_at = _parse_requested_at(d.pop("requested_at"))

        def _parse_unlaunched_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                unlaunched_at_type_0 = datetime.datetime.fromisoformat(data)

                return unlaunched_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        unlaunched_at = _parse_unlaunched_at(d.pop("unlaunched_at"))

        items = []
        _items = d.pop("items")
        for items_item_data in _items:
            items_item = AdsBriefUnlaunchItemsItem.from_dict(items_item_data)

            items.append(items_item)

        ads_brief_unlaunch = cls(
            status=status,
            requested_at=requested_at,
            unlaunched_at=unlaunched_at,
            items=items,
        )

        ads_brief_unlaunch.additional_properties = d
        return ads_brief_unlaunch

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
