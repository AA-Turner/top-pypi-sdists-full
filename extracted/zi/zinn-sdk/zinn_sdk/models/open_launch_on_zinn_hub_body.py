from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.launch_zinn_hub_extra import LaunchZinnHubExtra
from ..types import UNSET, Unset

T = TypeVar("T", bound="OpenLaunchOnZinnHubBody")


@_attrs_define
class OpenLaunchOnZinnHubBody:
    """
    Attributes:
        agreed (bool): The customer agreed that these facts are sent to Zinn Hub®. Must be true.
        options (list[LaunchZinnHubExtra] | Unset): Paid extras to preselect on Zinn Hub®'s form. Prices are in
            `getLaunchZinnHubPrices`.
    """

    agreed: bool
    options: list[LaunchZinnHubExtra] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        agreed = self.agreed

        options: list[str] | Unset = UNSET
        if not isinstance(self.options, Unset):
            options = []
            for options_item_data in self.options:
                options_item = options_item_data.value
                options.append(options_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "agreed": agreed,
            }
        )
        if options is not UNSET:
            field_dict["options"] = options

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        agreed = d.pop("agreed")

        _options = d.pop("options", UNSET)
        options: list[LaunchZinnHubExtra] | Unset = UNSET
        if _options is not UNSET:
            options = []
            for options_item_data in _options:
                options_item = LaunchZinnHubExtra(options_item_data)

                options.append(options_item)

        open_launch_on_zinn_hub_body = cls(
            agreed=agreed,
            options=options,
        )

        open_launch_on_zinn_hub_body.additional_properties = d
        return open_launch_on_zinn_hub_body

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
