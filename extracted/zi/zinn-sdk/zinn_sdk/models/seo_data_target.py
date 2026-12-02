from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.seo_data_target_role import SeoDataTargetRole

T = TypeVar("T", bound="SeoDataTarget")


@_attrs_define
class SeoDataTarget:
    """
    Attributes:
        domain (str):
        role (SeoDataTargetRole):
        label (str):
    """

    domain: str
    role: SeoDataTargetRole
    label: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        domain = self.domain

        role = self.role.value

        label = self.label

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "domain": domain,
                "role": role,
                "label": label,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        domain = d.pop("domain")

        role = SeoDataTargetRole(d.pop("role"))

        label = d.pop("label")

        seo_data_target = cls(
            domain=domain,
            role=role,
            label=label,
        )

        seo_data_target.additional_properties = d
        return seo_data_target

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
