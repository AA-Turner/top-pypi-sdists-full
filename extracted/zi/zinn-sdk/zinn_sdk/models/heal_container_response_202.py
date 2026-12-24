from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="HealContainerResponse202")


@_attrs_define
class HealContainerResponse202:
    """
    Attributes:
        action (str):
        release (int):
        rollback_of (int | None | Unset):
    """

    action: str
    release: int
    rollback_of: int | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        action = self.action

        release = self.release

        rollback_of: int | None | Unset
        if isinstance(self.rollback_of, Unset):
            rollback_of = UNSET
        else:
            rollback_of = self.rollback_of

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "action": action,
                "release": release,
            }
        )
        if rollback_of is not UNSET:
            field_dict["rollback_of"] = rollback_of

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        action = d.pop("action")

        release = d.pop("release")

        def _parse_rollback_of(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        rollback_of = _parse_rollback_of(d.pop("rollback_of", UNSET))

        heal_container_response_202 = cls(
            action=action,
            release=release,
            rollback_of=rollback_of,
        )

        heal_container_response_202.additional_properties = d
        return heal_container_response_202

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
