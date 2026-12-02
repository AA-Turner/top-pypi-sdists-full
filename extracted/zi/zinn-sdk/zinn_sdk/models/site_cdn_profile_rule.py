from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="SiteCdnProfileRule")


@_attrs_define
class SiteCdnProfileRule:
    """One recommended cache rule, and whether it is live at the provider.

    Attributes:
        key (str): Stable identifier, e.g. `bypass-signed-in`.
        description (str): What the rule does, in the customer's terms.
        cache (bool): `true` if the rule caches matching requests, `false` if it is a bypass. Bypass rules are always
            evaluated first.
        applied (bool): Whether this rule is currently live at the provider.
    """

    key: str
    description: str
    cache: bool
    applied: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        key = self.key

        description = self.description

        cache = self.cache

        applied = self.applied

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "key": key,
                "description": description,
                "cache": cache,
                "applied": applied,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        key = d.pop("key")

        description = d.pop("description")

        cache = d.pop("cache")

        applied = d.pop("applied")

        site_cdn_profile_rule = cls(
            key=key,
            description=description,
            cache=cache,
            applied=applied,
        )

        site_cdn_profile_rule.additional_properties = d
        return site_cdn_profile_rule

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
