from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, BinaryIO, Generator, TextIO, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.frontend import Frontend
from ..models.heartbeat_state import HeartbeatState
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.focus import Focus


T = TypeVar("T", bound="Heartbeat")


@_attrs_define
class Heartbeat:
    """A frontend's state, sent on each change and every 30 s while active.

    Attributes:
        frontend (Frontend): The frontend a heartbeat comes from: each has its detector in the SDK.
        state (HeartbeatState): What a heartbeat reports of its frontend.
        focus (Focus | Unset): The resource a person has on screen, set explicitly by the frontend.
    """

    frontend: Frontend
    state: HeartbeatState
    focus: Focus | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.focus import Focus  # noqa: PLC0415

        frontend = self.frontend.value

        state = self.state.value

        focus: dict[str, Any] | Unset = UNSET
        if not isinstance(self.focus, Unset):
            focus = self.focus.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "frontend": frontend,
                "state": state,
            }
        )
        if focus is not UNSET:
            field_dict["focus"] = focus

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.focus import Focus  # noqa: PLC0415

        d = dict(src_dict)
        frontend = Frontend(d.pop("frontend"))

        state = HeartbeatState(d.pop("state"))

        _focus = d.pop("focus", UNSET)
        focus: Focus | Unset
        if isinstance(_focus, Unset):
            focus = UNSET
        else:
            focus = Focus.from_dict(_focus)

        heartbeat = cls(
            frontend=frontend,
            state=state,
            focus=focus,
        )

        heartbeat.additional_properties = d
        return heartbeat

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
