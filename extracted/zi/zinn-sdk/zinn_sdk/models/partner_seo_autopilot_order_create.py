from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.partner_seo_autopilot_order_create_settlement import PartnerSeoAutopilotOrderCreateSettlement
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.partner_seo_autopilot_order_create_brand import PartnerSeoAutopilotOrderCreateBrand
    from ..models.partner_seo_autopilot_order_create_target import PartnerSeoAutopilotOrderCreateTarget
    from ..models.partner_seo_listings_business import PartnerSeoListingsBusiness


T = TypeVar("T", bound="PartnerSeoAutopilotOrderCreate")


@_attrs_define
class PartnerSeoAutopilotOrderCreate:
    """An SEO add-on you sold as merchant of record.

    Attributes:
        offer_code (str): A `seo_addon_*` offer code, `seo_site_audit`, or an AI site fix (`seo_fix_pack_small`,
            `seo_fix_pack_full`, `ai_site_speedup`) from the catalogue.
        currency (str): The receivable's currency; it must be one the offer is priced in.
        brand (PartnerSeoAutopilotOrderCreateBrand):
        settlement (PartnerSeoAutopilotOrderCreateSettlement | Unset):  Default:
            PartnerSeoAutopilotOrderCreateSettlement.PARTNER.
        target (PartnerSeoAutopilotOrderCreateTarget | Unset): Required for a link placement; the page on the brand's
            site it points at.
        business (PartnerSeoListingsBusiness | Unset): The business to list (Local Listings packs `seo_addon_local_25`
            and `seo_addon_local_50`). Any other name is refused.
        locale (str | Unset):  Default: 'en'.
        buyer_ref (str | Unset): Your own reference for this sale, echoed back.
        notes (str | Unset):
        consent_site_changes (bool | Unset): Required `true` for `seo_fix_pack_small`, `seo_fix_pack_full` and
            `ai_site_speedup` (else `422 consent_required`): the buyer ticked "Let our AI change my site's files (we back up
            every file first and undo any change that breaks the site)". Ignored for every other offer.
        consent_text_version (str | Unset): The version of the consent text the buyer saw; stored with the order.
        consent_at (datetime.datetime | Unset): When the buyer ticked it (ISO 8601 with a zone); stored with the order.
        validate_only (bool | Unset): Run every check and answer `200` with a preview; nothing is placed. Default:
            False.
    """

    offer_code: str
    currency: str
    brand: PartnerSeoAutopilotOrderCreateBrand
    settlement: PartnerSeoAutopilotOrderCreateSettlement | Unset = PartnerSeoAutopilotOrderCreateSettlement.PARTNER
    target: PartnerSeoAutopilotOrderCreateTarget | Unset = UNSET
    business: PartnerSeoListingsBusiness | Unset = UNSET
    locale: str | Unset = "en"
    buyer_ref: str | Unset = UNSET
    notes: str | Unset = UNSET
    consent_site_changes: bool | Unset = UNSET
    consent_text_version: str | Unset = UNSET
    consent_at: datetime.datetime | Unset = UNSET
    validate_only: bool | Unset = False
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

        business: dict[str, Any] | Unset = UNSET
        if not isinstance(self.business, Unset):
            business = self.business.to_dict()

        locale = self.locale

        buyer_ref = self.buyer_ref

        notes = self.notes

        consent_site_changes = self.consent_site_changes

        consent_text_version = self.consent_text_version

        consent_at: str | Unset = UNSET
        if not isinstance(self.consent_at, Unset):
            consent_at = self.consent_at.isoformat()

        validate_only = self.validate_only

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
        if business is not UNSET:
            field_dict["business"] = business
        if locale is not UNSET:
            field_dict["locale"] = locale
        if buyer_ref is not UNSET:
            field_dict["buyer_ref"] = buyer_ref
        if notes is not UNSET:
            field_dict["notes"] = notes
        if consent_site_changes is not UNSET:
            field_dict["consent_site_changes"] = consent_site_changes
        if consent_text_version is not UNSET:
            field_dict["consent_text_version"] = consent_text_version
        if consent_at is not UNSET:
            field_dict["consent_at"] = consent_at
        if validate_only is not UNSET:
            field_dict["validate_only"] = validate_only

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.partner_seo_autopilot_order_create_brand import PartnerSeoAutopilotOrderCreateBrand  # noqa: PLC0415
        from ..models.partner_seo_autopilot_order_create_target import PartnerSeoAutopilotOrderCreateTarget  # noqa: PLC0415
        from ..models.partner_seo_listings_business import PartnerSeoListingsBusiness  # noqa: PLC0415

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

        _business = d.pop("business", UNSET)
        business: PartnerSeoListingsBusiness | Unset
        if isinstance(_business, Unset):
            business = UNSET
        else:
            business = PartnerSeoListingsBusiness.from_dict(_business)

        locale = d.pop("locale", UNSET)

        buyer_ref = d.pop("buyer_ref", UNSET)

        notes = d.pop("notes", UNSET)

        consent_site_changes = d.pop("consent_site_changes", UNSET)

        consent_text_version = d.pop("consent_text_version", UNSET)

        _consent_at = d.pop("consent_at", UNSET)
        consent_at: datetime.datetime | Unset
        if isinstance(_consent_at, Unset):
            consent_at = UNSET
        else:
            consent_at = datetime.datetime.fromisoformat(_consent_at)

        validate_only = d.pop("validate_only", UNSET)

        partner_seo_autopilot_order_create = cls(
            offer_code=offer_code,
            currency=currency,
            brand=brand,
            settlement=settlement,
            target=target,
            business=business,
            locale=locale,
            buyer_ref=buyer_ref,
            notes=notes,
            consent_site_changes=consent_site_changes,
            consent_text_version=consent_text_version,
            consent_at=consent_at,
            validate_only=validate_only,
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
