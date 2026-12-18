from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.ads_network_notice import AdsNetworkNotice
    from ..models.ads_notice_match_items_item import AdsNoticeMatchItemsItem


T = TypeVar("T", bound="AdsNoticeMatch")


@_attrs_define
class AdsNoticeMatch:
    """
    Attributes:
        id (UUID):
        connection_id (UUID):
        notice (AdsNetworkNotice):
        items (list[AdsNoticeMatchItemsItem]): At most 50; `more` counts the rest.
        more (int):
        change_id (None | UUID): The pending safe fix, if any.
        first_seen_at (datetime.datetime):
        acknowledged_at (datetime.datetime | None):
    """

    id: UUID
    connection_id: UUID
    notice: AdsNetworkNotice
    items: list[AdsNoticeMatchItemsItem]
    more: int
    change_id: None | UUID
    first_seen_at: datetime.datetime
    acknowledged_at: datetime.datetime | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        connection_id = str(self.connection_id)

        notice = self.notice.to_dict()

        items = []
        for items_item_data in self.items:
            items_item = items_item_data.to_dict()
            items.append(items_item)

        more = self.more

        change_id: None | str
        if isinstance(self.change_id, UUID):
            change_id = str(self.change_id)
        else:
            change_id = self.change_id

        first_seen_at = self.first_seen_at.isoformat()

        acknowledged_at: None | str
        if isinstance(self.acknowledged_at, datetime.datetime):
            acknowledged_at = self.acknowledged_at.isoformat()
        else:
            acknowledged_at = self.acknowledged_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "connection_id": connection_id,
                "notice": notice,
                "items": items,
                "more": more,
                "change_id": change_id,
                "first_seen_at": first_seen_at,
                "acknowledged_at": acknowledged_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_network_notice import AdsNetworkNotice  # noqa: PLC0415
        from ..models.ads_notice_match_items_item import AdsNoticeMatchItemsItem  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        connection_id = UUID(d.pop("connection_id"))

        notice = AdsNetworkNotice.from_dict(d.pop("notice"))

        items = []
        _items = d.pop("items")
        for items_item_data in _items:
            items_item = AdsNoticeMatchItemsItem.from_dict(items_item_data)

            items.append(items_item)

        more = d.pop("more")

        def _parse_change_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                change_id_type_0 = UUID(data)

                return change_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        change_id = _parse_change_id(d.pop("change_id"))

        first_seen_at = datetime.datetime.fromisoformat(d.pop("first_seen_at"))

        def _parse_acknowledged_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                acknowledged_at_type_0 = datetime.datetime.fromisoformat(data)

                return acknowledged_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        acknowledged_at = _parse_acknowledged_at(d.pop("acknowledged_at"))

        ads_notice_match = cls(
            id=id,
            connection_id=connection_id,
            notice=notice,
            items=items,
            more=more,
            change_id=change_id,
            first_seen_at=first_seen_at,
            acknowledged_at=acknowledged_at,
        )

        ads_notice_match.additional_properties = d
        return ads_notice_match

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
