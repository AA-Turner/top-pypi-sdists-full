from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.admin_quota_apply_to_existing_request_resource import AdminQuotaApplyToExistingRequestResource

T = TypeVar("T", bound="AdminQuotaApplyToExistingRequest")


@_attrs_define
class AdminQuotaApplyToExistingRequest:
    """
    Attributes:
        product_line (str):
        resource (AdminQuotaApplyToExistingRequestResource):
    """

    product_line: str
    resource: AdminQuotaApplyToExistingRequestResource
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        product_line = self.product_line

        resource = self.resource.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "product_line": product_line,
                "resource": resource,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        product_line = d.pop("product_line")

        resource = AdminQuotaApplyToExistingRequestResource(d.pop("resource"))

        admin_quota_apply_to_existing_request = cls(
            product_line=product_line,
            resource=resource,
        )

        admin_quota_apply_to_existing_request.additional_properties = d
        return admin_quota_apply_to_existing_request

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
