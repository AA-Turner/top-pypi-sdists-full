from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.seo_loyalty_premium_items_item_why import SeoLoyaltyPremiumItemsItemWhy

if TYPE_CHECKING:
    from ..models.extra import Extra


T = TypeVar("T", bound="SeoLoyaltyPremiumItemsItem")


@_attrs_define
class SeoLoyaltyPremiumItemsItem:
    """
    Attributes:
        code (str):
        domain (str):
        name (str):
        why (SeoLoyaltyPremiumItemsItemWhy):
        purchased (bool): The org already holds a paid listing on this directory.
        extra (Extra):
    """

    code: str
    domain: str
    name: str
    why: SeoLoyaltyPremiumItemsItemWhy
    purchased: bool
    extra: Extra
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        code = self.code

        domain = self.domain

        name = self.name

        why = self.why.value

        purchased = self.purchased

        extra = self.extra.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "code": code,
                "domain": domain,
                "name": name,
                "why": why,
                "purchased": purchased,
                "extra": extra,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.extra import Extra  # noqa: PLC0415

        d = dict(src_dict)
        code = d.pop("code")

        domain = d.pop("domain")

        name = d.pop("name")

        why = SeoLoyaltyPremiumItemsItemWhy(d.pop("why"))

        purchased = d.pop("purchased")

        extra = Extra.from_dict(d.pop("extra"))

        seo_loyalty_premium_items_item = cls(
            code=code,
            domain=domain,
            name=name,
            why=why,
            purchased=purchased,
            extra=extra,
        )

        seo_loyalty_premium_items_item.additional_properties = d
        return seo_loyalty_premium_items_item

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
