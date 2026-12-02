from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="EntitlementFeature")


@_attrs_define
class EntitlementFeature:
    """One boolean entitlement, and where in the product it is spent.

    Attributes:
        key (str):  Example: git_version_control.
        label (str):  Example: Git version control.
        included (bool):
        where (str): The screen this grant is spent on, so "included" is actionable. A customer told they have git
            deploys and unable to find them has a fact, not a feature. Example: Integrations.
    """

    key: str
    label: str
    included: bool
    where: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        key = self.key

        label = self.label

        included = self.included

        where = self.where

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "key": key,
                "label": label,
                "included": included,
                "where": where,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        key = d.pop("key")

        label = d.pop("label")

        included = d.pop("included")

        where = d.pop("where")

        entitlement_feature = cls(
            key=key,
            label=label,
            included=included,
            where=where,
        )

        entitlement_feature.additional_properties = d
        return entitlement_feature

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
