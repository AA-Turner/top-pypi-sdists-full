from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="SiteNodeVersion")


@_attrs_define
class SiteNodeVersion:
    """A Node site's current Node.js major and the majors it may switch to.

    Attributes:
        version (str): The site's Node.js major (its own, or the platform default). Example: 24.
        available (list[str]): Majors the site may switch to: the LTS lines not yet end of life, plus its own current
            major even if that has since gone end of life.
        applied (bool | Unset): Present on the `PUT` response only. Whether the machine serving the site was told and
            the change read back off it; `false` means the site has no machine yet and the major is recorded for
            provisioning.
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

        site_node_version = cls(
            version=version,
            available=available,
            applied=applied,
        )

        site_node_version.additional_properties = d
        return site_node_version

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
