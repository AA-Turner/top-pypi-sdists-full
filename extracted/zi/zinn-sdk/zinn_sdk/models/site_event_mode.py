from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.event_mode_window_booking import EventModeWindowBooking
    from ..models.event_mode_window_offer import EventModeWindowOffer


T = TypeVar("T", bound="SiteEventMode")


@_attrs_define
class SiteEventMode:
    """Event mode for one website (P7-261).

    Attributes:
        site_id (UUID):
        offered (bool):
        windows (list[EventModeWindowOffer]):
        max_lead_days (int):
        current (EventModeWindowBooking | None):
        history (list[EventModeWindowBooking]):
    """

    site_id: UUID
    offered: bool
    windows: list[EventModeWindowOffer]
    max_lead_days: int
    current: EventModeWindowBooking | None
    history: list[EventModeWindowBooking]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.event_mode_window_booking import EventModeWindowBooking  # noqa: PLC0415

        site_id = str(self.site_id)

        offered = self.offered

        windows = []
        for windows_item_data in self.windows:
            windows_item = windows_item_data.to_dict()
            windows.append(windows_item)

        max_lead_days = self.max_lead_days

        current: dict[str, Any] | None
        if isinstance(self.current, EventModeWindowBooking):
            current = self.current.to_dict()
        else:
            current = self.current

        history = []
        for history_item_data in self.history:
            history_item = history_item_data.to_dict()
            history.append(history_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "site_id": site_id,
                "offered": offered,
                "windows": windows,
                "max_lead_days": max_lead_days,
                "current": current,
                "history": history,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.event_mode_window_booking import EventModeWindowBooking  # noqa: PLC0415
        from ..models.event_mode_window_offer import EventModeWindowOffer  # noqa: PLC0415

        d = dict(src_dict)
        site_id = UUID(d.pop("site_id"))

        offered = d.pop("offered")

        windows = []
        _windows = d.pop("windows")
        for windows_item_data in _windows:
            windows_item = EventModeWindowOffer.from_dict(windows_item_data)

            windows.append(windows_item)

        max_lead_days = d.pop("max_lead_days")

        def _parse_current(data: object) -> EventModeWindowBooking | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                current_type_1 = EventModeWindowBooking.from_dict(data)

                return current_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(EventModeWindowBooking | None, data)

        current = _parse_current(d.pop("current"))

        history = []
        _history = d.pop("history")
        for history_item_data in _history:
            history_item = EventModeWindowBooking.from_dict(history_item_data)

            history.append(history_item)

        site_event_mode = cls(
            site_id=site_id,
            offered=offered,
            windows=windows,
            max_lead_days=max_lead_days,
            current=current,
            history=history,
        )

        site_event_mode.additional_properties = d
        return site_event_mode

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
