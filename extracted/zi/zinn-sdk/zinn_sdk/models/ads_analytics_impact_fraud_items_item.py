from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AdsAnalyticsImpactFraudItemsItem")


@_attrs_define
class AdsAnalyticsImpactFraudItemsItem:
    """
    Attributes:
        id (UUID):
        kind (str):
        label (str):
        clicks (int):
        cost_micros (int):
        blocked_at (datetime.datetime | None):
        connection_id (UUID):
        can_undo (bool):
    """

    id: UUID
    kind: str
    label: str
    clicks: int
    cost_micros: int
    blocked_at: datetime.datetime | None
    connection_id: UUID
    can_undo: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        kind = self.kind

        label = self.label

        clicks = self.clicks

        cost_micros = self.cost_micros

        blocked_at: None | str
        if isinstance(self.blocked_at, datetime.datetime):
            blocked_at = self.blocked_at.isoformat()
        else:
            blocked_at = self.blocked_at

        connection_id = str(self.connection_id)

        can_undo = self.can_undo

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "kind": kind,
                "label": label,
                "clicks": clicks,
                "cost_micros": cost_micros,
                "blocked_at": blocked_at,
                "connection_id": connection_id,
                "can_undo": can_undo,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        kind = d.pop("kind")

        label = d.pop("label")

        clicks = d.pop("clicks")

        cost_micros = d.pop("cost_micros")

        def _parse_blocked_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                blocked_at_type_0 = datetime.datetime.fromisoformat(data)

                return blocked_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        blocked_at = _parse_blocked_at(d.pop("blocked_at"))

        connection_id = UUID(d.pop("connection_id"))

        can_undo = d.pop("can_undo")

        ads_analytics_impact_fraud_items_item = cls(
            id=id,
            kind=kind,
            label=label,
            clicks=clicks,
            cost_micros=cost_micros,
            blocked_at=blocked_at,
            connection_id=connection_id,
            can_undo=can_undo,
        )

        ads_analytics_impact_fraud_items_item.additional_properties = d
        return ads_analytics_impact_fraud_items_item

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
