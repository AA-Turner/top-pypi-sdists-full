from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="SiteCdnSettingsSupportedValues")


@_attrs_define
class SiteCdnSettingsSupportedValues:
    """For an **enumerated** supported field, which values this provider can be set to. A field absent from this map takes
    every value in its own vocabulary — the common case, so the payload is about the exceptions.

    ⛔ Per FIELD was still not fine-grained enough, and the gap arrived as an error on the customer's save button.
    `cache_level` is `basic | simplified | aggressive`, while Bunny's and KeyCDN's controls are booleans, and CDN77's
    and Gcore's third state is a named parameter list rather than `basic`. So four of five providers take two of the
    three values, and a client must grey out the option rather than offering it and failing the save.

    ⚠️ It narrows **writes only**. `cache_level` may be reported as `by_parameters`, which appears in no provider's list
    here by construction, so a client validating the CURRENT value against this map would reject two adapters' honest
    answer.

    ⛔ Only enumerated fields appear. A boolean cannot be narrowed — a provider that cannot express one belongs outside
    `supported_fields`, not here with an empty list, which would render a control with no options.

        Example:
            {'cache_level': ['simplified', 'aggressive']}

    """

    additional_properties: dict[str, list[str]] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:

        field_dict: dict[str, Any] = {}
        for prop_name, prop in self.additional_properties.items():
            field_dict[prop_name] = prop

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        site_cdn_settings_supported_values = cls()

        additional_properties = {}
        for prop_name, prop_dict in d.items():
            additional_property = cast(list[str], prop_dict)

            additional_properties[prop_name] = additional_property

        site_cdn_settings_supported_values.additional_properties = additional_properties
        return site_cdn_settings_supported_values

    @property
    def additional_keys(self) -> list[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> list[str]:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: list[str]) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties
