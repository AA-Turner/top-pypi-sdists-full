from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="ContainerAppSleep")


@_attrs_define
class ContainerAppSleep:
    """Sleep when idle. Free apps sleep after `idle_minutes` with no request and wake on the next one; paid plans are
    always on (`sleeps_when_idle` false).

        Attributes:
            sleeps_when_idle (bool):
            idle_minutes (int | None):  Example: 30.
            asleep (bool):
            stopped_after_failure (bool | Unset): True while a free app is stopped because it stayed `failed` for 24 hours
                with no request. Nothing is deleted: its next deploy or the next visit starts it again.
    """

    sleeps_when_idle: bool
    idle_minutes: int | None
    asleep: bool
    stopped_after_failure: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        sleeps_when_idle = self.sleeps_when_idle

        idle_minutes: int | None
        idle_minutes = self.idle_minutes

        asleep = self.asleep

        stopped_after_failure = self.stopped_after_failure

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "sleeps_when_idle": sleeps_when_idle,
                "idle_minutes": idle_minutes,
                "asleep": asleep,
            }
        )
        if stopped_after_failure is not UNSET:
            field_dict["stopped_after_failure"] = stopped_after_failure

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        sleeps_when_idle = d.pop("sleeps_when_idle")

        def _parse_idle_minutes(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        idle_minutes = _parse_idle_minutes(d.pop("idle_minutes"))

        asleep = d.pop("asleep")

        stopped_after_failure = d.pop("stopped_after_failure", UNSET)

        container_app_sleep = cls(
            sleeps_when_idle=sleeps_when_idle,
            idle_minutes=idle_minutes,
            asleep=asleep,
            stopped_after_failure=stopped_after_failure,
        )

        container_app_sleep.additional_properties = d
        return container_app_sleep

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
