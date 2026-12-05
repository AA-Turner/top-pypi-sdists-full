from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.extra import Extra


T = TypeVar("T", bound="SiteDnsChoicePaidItem")


@_attrs_define
class SiteDnsChoicePaidItem:
    """
    Attributes:
        vendor (str):  Example: route53.
        code (str):  Example: dns_route53_pool.
        extra (Extra):
    """

    vendor: str
    code: str
    extra: Extra
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        vendor = self.vendor

        code = self.code

        extra = self.extra.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "vendor": vendor,
                "code": code,
                "extra": extra,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.extra import Extra  # noqa: PLC0415

        d = dict(src_dict)
        vendor = d.pop("vendor")

        code = d.pop("code")

        extra = Extra.from_dict(d.pop("extra"))

        site_dns_choice_paid_item = cls(
            vendor=vendor,
            code=code,
            extra=extra,
        )

        site_dns_choice_paid_item.additional_properties = d
        return site_dns_choice_paid_item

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
