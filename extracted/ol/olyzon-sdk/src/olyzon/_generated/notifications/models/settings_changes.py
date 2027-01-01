from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, BinaryIO, Generator, TextIO, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.lock_screen import LockScreen
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.quiet_hours import QuietHours


T = TypeVar("T", bound="SettingsChanges")


@_attrs_define
class SettingsChanges:
    """Changes to the person's settings: only the fields given change, at least
    one. `null` removes the time zone or the quiet hours; quiet hours need a
    time zone.

        Attributes:
            time_zone (None | str | Unset):
            quiet_hours (None | QuietHours | Unset):
            lock_screen (LockScreen | Unset): What a lock screen shows of a push: its content, or only "New alert in Acme".
    """

    time_zone: None | str | Unset = UNSET
    quiet_hours: None | QuietHours | Unset = UNSET
    lock_screen: LockScreen | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.quiet_hours import QuietHours  # noqa: PLC0415

        time_zone: None | str | Unset
        if isinstance(self.time_zone, Unset):
            time_zone = UNSET
        else:
            time_zone = self.time_zone

        quiet_hours: dict[str, Any] | None | Unset
        if isinstance(self.quiet_hours, Unset):
            quiet_hours = UNSET
        elif isinstance(self.quiet_hours, QuietHours):
            quiet_hours = self.quiet_hours.to_dict()
        else:
            quiet_hours = self.quiet_hours

        lock_screen: str | Unset = UNSET
        if not isinstance(self.lock_screen, Unset):
            lock_screen = self.lock_screen.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if time_zone is not UNSET:
            field_dict["timeZone"] = time_zone
        if quiet_hours is not UNSET:
            field_dict["quietHours"] = quiet_hours
        if lock_screen is not UNSET:
            field_dict["lockScreen"] = lock_screen

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.quiet_hours import QuietHours  # noqa: PLC0415

        d = dict(src_dict)

        def _parse_time_zone(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        time_zone = _parse_time_zone(d.pop("timeZone", UNSET))

        def _parse_quiet_hours(data: object) -> None | QuietHours | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                quiet_hours_type_0 = QuietHours.from_dict(data)

                return quiet_hours_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | QuietHours | Unset, data)

        quiet_hours = _parse_quiet_hours(d.pop("quietHours", UNSET))

        _lock_screen = d.pop("lockScreen", UNSET)
        lock_screen: LockScreen | Unset
        if isinstance(_lock_screen, Unset):
            lock_screen = UNSET
        else:
            lock_screen = LockScreen(_lock_screen)

        settings_changes = cls(
            time_zone=time_zone,
            quiet_hours=quiet_hours,
            lock_screen=lock_screen,
        )

        settings_changes.additional_properties = d
        return settings_changes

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
