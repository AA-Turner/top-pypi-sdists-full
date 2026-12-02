from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.transfer_aftercare_code import TransferAftercareCode

T = TypeVar("T", bound="TransferPlatformCatalogueAftercareItem")


@_attrs_define
class TransferPlatformCatalogueAftercareItem:
    """
    Attributes:
        code (TransferAftercareCode): Free re-runs after the move — standard 1 in 14 days, extended 2 in 28, premium 3
            in 60.
        reruns (int):
        days (int):
        default (bool):
    """

    code: TransferAftercareCode
    reruns: int
    days: int
    default: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        code = self.code.value

        reruns = self.reruns

        days = self.days

        default = self.default

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "code": code,
                "reruns": reruns,
                "days": days,
                "default": default,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        code = TransferAftercareCode(d.pop("code"))

        reruns = d.pop("reruns")

        days = d.pop("days")

        default = d.pop("default")

        transfer_platform_catalogue_aftercare_item = cls(
            code=code,
            reruns=reruns,
            days=days,
            default=default,
        )

        transfer_platform_catalogue_aftercare_item.additional_properties = d
        return transfer_platform_catalogue_aftercare_item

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
