from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.addon_launch_switch import AddonLaunchSwitch


T = TypeVar("T", bound="SetAddonSwitchResponse200")


@_attrs_define
class SetAddonSwitchResponse200:
    """
    Attributes:
        data (AddonLaunchSwitch):
    """

    data: AddonLaunchSwitch

    def to_dict(self) -> dict[str, Any]:
        data = self.data.to_dict()

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "data": data,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.addon_launch_switch import AddonLaunchSwitch  # noqa: PLC0415

        d = dict(src_dict)
        data = AddonLaunchSwitch.from_dict(d.pop("data"))

        set_addon_switch_response_200 = cls(
            data=data,
        )

        return set_addon_switch_response_200
