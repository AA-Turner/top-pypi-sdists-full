from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.reseller_service_package_option_blocked_detail_additional_property import (
        ResellerServicePackageOptionBlockedDetailAdditionalProperty,
    )


T = TypeVar("T", bound="ResellerServicePackageOptionBlockedDetail")


@_attrs_define
class ResellerServicePackageOptionBlockedDetail:
    """The numbers behind `usage_exceeds` and `account_over_limit` — limit identifier → `{in_use, allowed}` — so a screen
    can say which limit and by how much rather than "this is not allowed".

    """

    additional_properties: dict[str, ResellerServicePackageOptionBlockedDetailAdditionalProperty] = _attrs_field(
        init=False, factory=dict
    )

    def to_dict(self) -> dict[str, Any]:

        field_dict: dict[str, Any] = {}
        for prop_name, prop in self.additional_properties.items():
            field_dict[prop_name] = prop.to_dict()

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.reseller_service_package_option_blocked_detail_additional_property import (
            ResellerServicePackageOptionBlockedDetailAdditionalProperty,  # noqa: PLC0415
        )

        d = dict(src_dict)
        reseller_service_package_option_blocked_detail = cls()

        additional_properties = {}
        for prop_name, prop_dict in d.items():
            additional_property = ResellerServicePackageOptionBlockedDetailAdditionalProperty.from_dict(prop_dict)

            additional_properties[prop_name] = additional_property

        reseller_service_package_option_blocked_detail.additional_properties = additional_properties
        return reseller_service_package_option_blocked_detail

    @property
    def additional_keys(self) -> list[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> ResellerServicePackageOptionBlockedDetailAdditionalProperty:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: ResellerServicePackageOptionBlockedDetailAdditionalProperty) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties
