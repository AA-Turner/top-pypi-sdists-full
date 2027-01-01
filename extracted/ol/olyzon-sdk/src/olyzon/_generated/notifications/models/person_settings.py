from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, BinaryIO, Generator, TextIO, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.lock_screen import LockScreen
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.quiet_hours import QuietHours


T = TypeVar("T", bound="PersonSettings")


@_attrs_define
class PersonSettings:
    """The signed-in person's settings in the session's workspace. Live
    (`@live`): each change is published to them. Not `Settings`: the SDK
    names a watch after the live resource (`watchSettings`) and another after
    the model, which must differ (`watchPersonSettings`).

        Attributes:
            id (str): A person's ID: their Clerk user's.
            lock_screen (LockScreen): What a lock screen shows of a push: its content, or only "New alert in Acme".
            version (int): 0 until they change one.
            time_zone (str | Unset): An IANA time zone: `Europe/Paris`.
            quiet_hours (QuietHours | Unset): Hours when push and SMS wait, critical ones aside: from `start` to `end`,
                across midnight when `end` is earlier.
    """

    id: str
    lock_screen: LockScreen
    version: int
    time_zone: str | Unset = UNSET
    quiet_hours: QuietHours | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.quiet_hours import QuietHours  # noqa: PLC0415

        id = self.id

        lock_screen = self.lock_screen.value

        version = self.version

        time_zone = self.time_zone

        quiet_hours: dict[str, Any] | Unset = UNSET
        if not isinstance(self.quiet_hours, Unset):
            quiet_hours = self.quiet_hours.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "lockScreen": lock_screen,
                "version": version,
            }
        )
        if time_zone is not UNSET:
            field_dict["timeZone"] = time_zone
        if quiet_hours is not UNSET:
            field_dict["quietHours"] = quiet_hours

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.quiet_hours import QuietHours  # noqa: PLC0415

        d = dict(src_dict)
        id = d.pop("id")

        lock_screen = LockScreen(d.pop("lockScreen"))

        version = d.pop("version")

        time_zone = d.pop("timeZone", UNSET)

        _quiet_hours = d.pop("quietHours", UNSET)
        quiet_hours: QuietHours | Unset
        if isinstance(_quiet_hours, Unset):
            quiet_hours = UNSET
        else:
            quiet_hours = QuietHours.from_dict(_quiet_hours)

        person_settings = cls(
            id=id,
            lock_screen=lock_screen,
            version=version,
            time_zone=time_zone,
            quiet_hours=quiet_hours,
        )

        person_settings.additional_properties = d
        return person_settings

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
