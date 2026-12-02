from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.admin_feature_flag import AdminFeatureFlag


T = TypeVar("T", bound="EnsurePlatformFeatureFlagsResponse201")


@_attrs_define
class EnsurePlatformFeatureFlagsResponse201:
    """
    Attributes:
        created (list[AdminFeatureFlag]):
    """

    created: list[AdminFeatureFlag]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        created = []
        for created_item_data in self.created:
            created_item = created_item_data.to_dict()
            created.append(created_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "created": created,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_feature_flag import AdminFeatureFlag  # noqa: PLC0415

        d = dict(src_dict)
        created = []
        _created = d.pop("created")
        for created_item_data in _created:
            created_item = AdminFeatureFlag.from_dict(created_item_data)

            created.append(created_item)

        ensure_platform_feature_flags_response_201 = cls(
            created=created,
        )

        ensure_platform_feature_flags_response_201.additional_properties = d
        return ensure_platform_feature_flags_response_201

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
