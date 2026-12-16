from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.partner_seo_plan_create_settlement import PartnerSeoPlanCreateSettlement
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.partner_seo_plan_create_brand import PartnerSeoPlanCreateBrand


T = TypeVar("T", bound="PartnerSeoPlanCreate")


@_attrs_define
class PartnerSeoPlanCreate:
    """A monthly SEO Autopilot plan you bill your customer for (plan API).

    Attributes:
        plan_code (str): A monthly `seo_autopilot_*` plan code from the catalogue.
        currency (str):
        brand (PartnerSeoPlanCreateBrand):
        buyer_ref (str):
        settlement (PartnerSeoPlanCreateSettlement | Unset):  Default: PartnerSeoPlanCreateSettlement.PARTNER.
        locale (str | Unset):  Default: 'en'.
    """

    plan_code: str
    currency: str
    brand: PartnerSeoPlanCreateBrand
    buyer_ref: str
    settlement: PartnerSeoPlanCreateSettlement | Unset = PartnerSeoPlanCreateSettlement.PARTNER
    locale: str | Unset = "en"
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        plan_code = self.plan_code

        currency = self.currency

        brand = self.brand.to_dict()

        buyer_ref = self.buyer_ref

        settlement: str | Unset = UNSET
        if not isinstance(self.settlement, Unset):
            settlement = self.settlement.value

        locale = self.locale

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "plan_code": plan_code,
                "currency": currency,
                "brand": brand,
                "buyer_ref": buyer_ref,
            }
        )
        if settlement is not UNSET:
            field_dict["settlement"] = settlement
        if locale is not UNSET:
            field_dict["locale"] = locale

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.partner_seo_plan_create_brand import PartnerSeoPlanCreateBrand  # noqa: PLC0415

        d = dict(src_dict)
        plan_code = d.pop("plan_code")

        currency = d.pop("currency")

        brand = PartnerSeoPlanCreateBrand.from_dict(d.pop("brand"))

        buyer_ref = d.pop("buyer_ref")

        _settlement = d.pop("settlement", UNSET)
        settlement: PartnerSeoPlanCreateSettlement | Unset
        if isinstance(_settlement, Unset):
            settlement = UNSET
        else:
            settlement = PartnerSeoPlanCreateSettlement(_settlement)

        locale = d.pop("locale", UNSET)

        partner_seo_plan_create = cls(
            plan_code=plan_code,
            currency=currency,
            brand=brand,
            buyer_ref=buyer_ref,
            settlement=settlement,
            locale=locale,
        )

        partner_seo_plan_create.additional_properties = d
        return partner_seo_plan_create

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
