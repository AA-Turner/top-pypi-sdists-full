from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="SitePhpVersion")


@_attrs_define
class SitePhpVersion:
    """A site's current PHP version and the versions it may switch to.

    Attributes:
        version (str): The site's effective PHP version (its own, or its line's default). Example: 8.3.
        available (list[str]): Versions the site may switch to — those offered for its product line, plus its own
            current version even if that has since been retired (grandfathered).
        applied (bool | Unset): Whether the machine serving this site was actually told, and the change read back off
            it. Present on the `PUT` response only. `false` is not a failure: it means the site has no machine yet, so the
            version is recorded as desired state and provisioning will carry it. Before this field existed both outcomes
            shared a byte-identical `202` body, so a switch that reached nothing was indistinguishable from one that reached
            a box.
    """

    version: str
    available: list[str]
    applied: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        version = self.version

        available = self.available

        applied = self.applied

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "version": version,
                "available": available,
            }
        )
        if applied is not UNSET:
            field_dict["applied"] = applied

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        version = d.pop("version")

        available = cast(list[str], d.pop("available"))

        applied = d.pop("applied", UNSET)

        site_php_version = cls(
            version=version,
            available=available,
            applied=applied,
        )

        site_php_version.additional_properties = d
        return site_php_version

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
