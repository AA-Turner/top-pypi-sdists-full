from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.status_page_snapshot_monitors_item_days_item import StatusPageSnapshotMonitorsItemDaysItem


T = TypeVar("T", bound="StatusPageSnapshotMonitorsItem")


@_attrs_define
class StatusPageSnapshotMonitorsItem:
    """
    Attributes:
        id (str | Unset):
        name (str | Unset):
        state (str | Unset):
        uptime_90d (float | None | Unset):
        uptime_30d (float | None | Unset):
        response_ms_24h (int | None | Unset):
        days (list[StatusPageSnapshotMonitorsItemDaysItem] | Unset):
    """

    id: str | Unset = UNSET
    name: str | Unset = UNSET
    state: str | Unset = UNSET
    uptime_90d: float | None | Unset = UNSET
    uptime_30d: float | None | Unset = UNSET
    response_ms_24h: int | None | Unset = UNSET
    days: list[StatusPageSnapshotMonitorsItemDaysItem] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = self.id

        name = self.name

        state = self.state

        uptime_90d: float | None | Unset
        if isinstance(self.uptime_90d, Unset):
            uptime_90d = UNSET
        else:
            uptime_90d = self.uptime_90d

        uptime_30d: float | None | Unset
        if isinstance(self.uptime_30d, Unset):
            uptime_30d = UNSET
        else:
            uptime_30d = self.uptime_30d

        response_ms_24h: int | None | Unset
        if isinstance(self.response_ms_24h, Unset):
            response_ms_24h = UNSET
        else:
            response_ms_24h = self.response_ms_24h

        days: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.days, Unset):
            days = []
            for days_item_data in self.days:
                days_item = days_item_data.to_dict()
                days.append(days_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if id is not UNSET:
            field_dict["id"] = id
        if name is not UNSET:
            field_dict["name"] = name
        if state is not UNSET:
            field_dict["state"] = state
        if uptime_90d is not UNSET:
            field_dict["uptime_90d"] = uptime_90d
        if uptime_30d is not UNSET:
            field_dict["uptime_30d"] = uptime_30d
        if response_ms_24h is not UNSET:
            field_dict["response_ms_24h"] = response_ms_24h
        if days is not UNSET:
            field_dict["days"] = days

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.status_page_snapshot_monitors_item_days_item import StatusPageSnapshotMonitorsItemDaysItem  # noqa: PLC0415

        d = dict(src_dict)
        id = d.pop("id", UNSET)

        name = d.pop("name", UNSET)

        state = d.pop("state", UNSET)

        def _parse_uptime_90d(data: object) -> float | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(float | None | Unset, data)

        uptime_90d = _parse_uptime_90d(d.pop("uptime_90d", UNSET))

        def _parse_uptime_30d(data: object) -> float | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(float | None | Unset, data)

        uptime_30d = _parse_uptime_30d(d.pop("uptime_30d", UNSET))

        def _parse_response_ms_24h(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        response_ms_24h = _parse_response_ms_24h(d.pop("response_ms_24h", UNSET))

        _days = d.pop("days", UNSET)
        days: list[StatusPageSnapshotMonitorsItemDaysItem] | Unset = UNSET
        if _days is not UNSET:
            days = []
            for days_item_data in _days:
                days_item = StatusPageSnapshotMonitorsItemDaysItem.from_dict(days_item_data)

                days.append(days_item)

        status_page_snapshot_monitors_item = cls(
            id=id,
            name=name,
            state=state,
            uptime_90d=uptime_90d,
            uptime_30d=uptime_30d,
            response_ms_24h=response_ms_24h,
            days=days,
        )

        status_page_snapshot_monitors_item.additional_properties = d
        return status_page_snapshot_monitors_item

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
