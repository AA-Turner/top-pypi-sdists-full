from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="SelfHealOverviewWatch")


@_attrs_define
class SelfHealOverviewWatch:
    """
    Attributes:
        last_pass_at (datetime.datetime | None | Unset):
        canary_down (bool | Unset):
    """

    last_pass_at: datetime.datetime | None | Unset = UNSET
    canary_down: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        last_pass_at: None | str | Unset
        if isinstance(self.last_pass_at, Unset):
            last_pass_at = UNSET
        elif isinstance(self.last_pass_at, datetime.datetime):
            last_pass_at = self.last_pass_at.isoformat()
        else:
            last_pass_at = self.last_pass_at

        canary_down = self.canary_down

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if last_pass_at is not UNSET:
            field_dict["lastPassAt"] = last_pass_at
        if canary_down is not UNSET:
            field_dict["canaryDown"] = canary_down

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)

        def _parse_last_pass_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_pass_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_pass_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        last_pass_at = _parse_last_pass_at(d.pop("lastPassAt", UNSET))

        canary_down = d.pop("canaryDown", UNSET)

        self_heal_overview_watch = cls(
            last_pass_at=last_pass_at,
            canary_down=canary_down,
        )

        self_heal_overview_watch.additional_properties = d
        return self_heal_overview_watch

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
