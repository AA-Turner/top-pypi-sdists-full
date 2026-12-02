from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="RestartGuardState")


@_attrs_define
class RestartGuardState:
    """The loop guard's position for the service that was acted on.

    Attributes:
        allowed (bool): Whether another restart would be permitted right now.
        recent (int): Restarts already made for this service on this site inside the window.
        limit (int):
        window_minutes (int):
        suppressed (int): How many attempts the guard has already refused for this site and service inside the window.
            **Stated, never implied** — a silent give-up is indistinguishable from a healthy site.
    """

    allowed: bool
    recent: int
    limit: int
    window_minutes: int
    suppressed: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        allowed = self.allowed

        recent = self.recent

        limit = self.limit

        window_minutes = self.window_minutes

        suppressed = self.suppressed

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "allowed": allowed,
                "recent": recent,
                "limit": limit,
                "windowMinutes": window_minutes,
                "suppressed": suppressed,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        allowed = d.pop("allowed")

        recent = d.pop("recent")

        limit = d.pop("limit")

        window_minutes = d.pop("windowMinutes")

        suppressed = d.pop("suppressed")

        restart_guard_state = cls(
            allowed=allowed,
            recent=recent,
            limit=limit,
            window_minutes=window_minutes,
            suppressed=suppressed,
        )

        restart_guard_state.additional_properties = d
        return restart_guard_state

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
