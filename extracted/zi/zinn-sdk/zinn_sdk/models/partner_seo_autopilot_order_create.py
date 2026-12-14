from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.partner_seo_autopilot_order_create_settlement import PartnerSeoAutopilotOrderCreateSettlement
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.partner_seo_autopilot_order_create_brand import PartnerSeoAutopilotOrderCreateBrand
    from ..models.partner_seo_autopilot_order_create_target import PartnerSeoAutopilotOrderCreateTarget


T = TypeVar("T", bound="PartnerSeoAutopilotOrderCreate")


@_attrs_define
class PartnerSeoAutopilotOrderCreate:
    """An SEO add-on you sold as merchant of record.

    Attributes:
        offer_code (str): A `seo_addon_*` offer code from the catalogue.
        currency (str): The receivable's currency; it must be one the offer is priced in.
        brand (PartnerSeoAutopilotOrderCreateBrand):
        settlement (PartnerSeoAutopilotOrderCreateSettlement | Unset):  Default:
            PartnerSeoAutopilotOrderCreateSettlement.PARTNER.
        target (PartnerSeoAutopilotOrderCreateTarget | Unset): Required for a link placement; the page on the brand's
            site it points at.
        locale (str | Unset):  Default: 'en'.
        buyer_ref (str | Unset): Your own reference for this sale, echoed back.
        notes (str | Unset):
    """

    offer_code: str
    currency: str
    brand: PartnerSeoAutopilotOrderCreateBrand
    settlement: PartnerSeoAutopilotOrderCreateSettlement | Unset = PartnerSeoAutopilotOrderCreateSettlement.PARTNER
    target: PartnerSeoAutopilotOrderCreateTarget | Unset = UNSET
    locale: str | Unset = "en"
    buyer_ref: str | Unset = UNSET
    notes: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        offer_code = self.offer_code

        currency = self.currency

        brand = self.brand.to_dict()

        settlement: str | Unset = UNSET
        if not isinstance(self.settlement, Unset):
            settlement = self.settlement.value

        target: dict[str, Any] | Unset = UNSET
        if not isinstance(self.target, Unset):
            target = self.target.to_dict()

        locale = self.locale

        buyer_ref = self.buyer_ref

        notes = self.notes

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "offer_code": offer_code,
                "currency": currency,
                "brand": brand,
            }
        )
        if settlement is not UNSET:
            field_dict["settlement"] = settlement
        if target is not UNSET:
            field_dict["target"] = target
        if locale is not UNSET:
            field_dict["locale"] = locale
        if buyer_ref is not UNSET:
            field_dict["buyer_ref"] = buyer_ref
        if notes is not UNSET:
            field_dict["notes"] = notes

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.partner_seo_autopilot_order_create_brand import PartnerSeoAutopilotOrderCreateBrand  # noqa: PLC0415
        from ..models.partner_seo_autopilot_order_create_target import PartnerSeoAutopilotOrderCreateTarget  # noqa: PLC0415

        d = dict(src_dict)
        offer_code = d.pop("offer_code")

        currency = d.pop("currency")

        brand = PartnerSeoAutopilotOrderCreateBrand.from_dict(d.pop("brand"))

        _settlement = d.pop("settlement", UNSET)
        settlement: PartnerSeoAutopilotOrderCreateSettlement | Unset
        if isinstance(_settlement, Unset):
            settlement = UNSET
        else:
            settlement = PartnerSeoAutopilotOrderCreateSettlement(_settlement)

        _target = d.pop("target", UNSET)
        target: PartnerSeoAutopilotOrderCreateTarget | Unset
        if isinstance(_target, Unset):
            target = UNSET
        else:
            target = PartnerSeoAutopilotOrderCreateTarget.from_dict(_target)

        locale = d.pop("locale", UNSET)

        buyer_ref = d.pop("buyer_ref", UNSET)

        notes = d.pop("notes", UNSET)

        partner_seo_autopilot_order_create = cls(
            offer_code=offer_code,
            currency=currency,
            brand=brand,
            settlement=settlement,
            target=target,
            locale=locale,
            buyer_ref=buyer_ref,
            notes=notes,
        )

        partner_seo_autopilot_order_create.additional_properties = d
        return partner_seo_autopilot_order_create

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
