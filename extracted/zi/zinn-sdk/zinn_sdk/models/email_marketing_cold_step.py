from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.email_marketing_cold_variant import EmailMarketingColdVariant


T = TypeVar("T", bound="EmailMarketingColdStep")


@_attrs_define
class EmailMarketingColdStep:
    """
    Attributes:
        variants (list[EmailMarketingColdVariant]):
        position (int | Unset):
        wait_days (int | Unset):
    """

    variants: list[EmailMarketingColdVariant]
    position: int | Unset = UNSET
    wait_days: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        variants = []
        for variants_item_data in self.variants:
            variants_item = variants_item_data.to_dict()
            variants.append(variants_item)

        position = self.position

        wait_days = self.wait_days

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "variants": variants,
            }
        )
        if position is not UNSET:
            field_dict["position"] = position
        if wait_days is not UNSET:
            field_dict["wait_days"] = wait_days

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.email_marketing_cold_variant import EmailMarketingColdVariant  # noqa: PLC0415

        d = dict(src_dict)
        variants = []
        _variants = d.pop("variants")
        for variants_item_data in _variants:
            variants_item = EmailMarketingColdVariant.from_dict(variants_item_data)

            variants.append(variants_item)

        position = d.pop("position", UNSET)

        wait_days = d.pop("wait_days", UNSET)

        email_marketing_cold_step = cls(
            variants=variants,
            position=position,
            wait_days=wait_days,
        )

        email_marketing_cold_step.additional_properties = d
        return email_marketing_cold_step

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
