from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="SiteBuildImage")


@_attrs_define
class SiteBuildImage:
    """
    Attributes:
        path (str):
        alt (str):
        content_type (str):
        cost_usd_micros (int):
    """

    path: str
    alt: str
    content_type: str
    cost_usd_micros: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        path = self.path

        alt = self.alt

        content_type = self.content_type

        cost_usd_micros = self.cost_usd_micros

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "path": path,
                "alt": alt,
                "content_type": content_type,
                "cost_usd_micros": cost_usd_micros,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        path = d.pop("path")

        alt = d.pop("alt")

        content_type = d.pop("content_type")

        cost_usd_micros = d.pop("cost_usd_micros")

        site_build_image = cls(
            path=path,
            alt=alt,
            content_type=content_type,
            cost_usd_micros=cost_usd_micros,
        )

        site_build_image.additional_properties = d
        return site_build_image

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
