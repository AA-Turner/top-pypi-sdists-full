from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.partner_seo_autopilot_order_preview_kind import PartnerSeoAutopilotOrderPreviewKind

if TYPE_CHECKING:
    from ..models.partner_seo_autopilot_order_preview_billed import PartnerSeoAutopilotOrderPreviewBilled
    from ..models.partner_seo_autopilot_order_preview_consent_type_1 import PartnerSeoAutopilotOrderPreviewConsentType1
    from ..models.partner_seo_autopilot_order_preview_site_type_1 import PartnerSeoAutopilotOrderPreviewSiteType1
    from ..models.partner_seo_listings_business import PartnerSeoListingsBusiness


T = TypeVar("T", bound="PartnerSeoAutopilotOrderPreview")


@_attrs_define
class PartnerSeoAutopilotOrderPreview:
    """What a `validate_only` create would place. Nothing was placed or billed.

    Attributes:
        validate_only (bool):
        would_place (bool):
        offer_code (str):
        kind (PartnerSeoAutopilotOrderPreviewKind):
        billed (PartnerSeoAutopilotOrderPreviewBilled): What would reach your statement (0 for a TEST customer).
        test_customer (bool):
        consent (None | PartnerSeoAutopilotOrderPreviewConsentType1): The consent record that would be stored (AI site
            fixes), else null.
        site (None | PartnerSeoAutopilotOrderPreviewSiteType1): The site the AI would change (AI site fixes), else null.
        business (None | PartnerSeoListingsBusiness): The business details we accepted (Local Listings packs): exactly
            the names and values that would be stored, empty ones left out. Null for every other offer.
    """

    validate_only: bool
    would_place: bool
    offer_code: str
    kind: PartnerSeoAutopilotOrderPreviewKind
    billed: PartnerSeoAutopilotOrderPreviewBilled
    test_customer: bool
    consent: None | PartnerSeoAutopilotOrderPreviewConsentType1
    site: None | PartnerSeoAutopilotOrderPreviewSiteType1
    business: None | PartnerSeoListingsBusiness
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.partner_seo_autopilot_order_preview_consent_type_1 import (
            PartnerSeoAutopilotOrderPreviewConsentType1,  # noqa: PLC0415
        )
        from ..models.partner_seo_autopilot_order_preview_site_type_1 import PartnerSeoAutopilotOrderPreviewSiteType1  # noqa: PLC0415
        from ..models.partner_seo_listings_business import PartnerSeoListingsBusiness  # noqa: PLC0415

        validate_only = self.validate_only

        would_place = self.would_place

        offer_code = self.offer_code

        kind = self.kind.value

        billed = self.billed.to_dict()

        test_customer = self.test_customer

        consent: dict[str, Any] | None
        if isinstance(self.consent, PartnerSeoAutopilotOrderPreviewConsentType1):
            consent = self.consent.to_dict()
        else:
            consent = self.consent

        site: dict[str, Any] | None
        if isinstance(self.site, PartnerSeoAutopilotOrderPreviewSiteType1):
            site = self.site.to_dict()
        else:
            site = self.site

        business: dict[str, Any] | None
        if isinstance(self.business, PartnerSeoListingsBusiness):
            business = self.business.to_dict()
        else:
            business = self.business

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "validate_only": validate_only,
                "would_place": would_place,
                "offer_code": offer_code,
                "kind": kind,
                "billed": billed,
                "test_customer": test_customer,
                "consent": consent,
                "site": site,
                "business": business,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.partner_seo_autopilot_order_preview_billed import PartnerSeoAutopilotOrderPreviewBilled  # noqa: PLC0415
        from ..models.partner_seo_autopilot_order_preview_consent_type_1 import (
            PartnerSeoAutopilotOrderPreviewConsentType1,  # noqa: PLC0415
        )
        from ..models.partner_seo_autopilot_order_preview_site_type_1 import PartnerSeoAutopilotOrderPreviewSiteType1  # noqa: PLC0415
        from ..models.partner_seo_listings_business import PartnerSeoListingsBusiness  # noqa: PLC0415

        d = dict(src_dict)
        validate_only = d.pop("validate_only")

        would_place = d.pop("would_place")

        offer_code = d.pop("offer_code")

        kind = PartnerSeoAutopilotOrderPreviewKind(d.pop("kind"))

        billed = PartnerSeoAutopilotOrderPreviewBilled.from_dict(d.pop("billed"))

        test_customer = d.pop("test_customer")

        def _parse_consent(data: object) -> None | PartnerSeoAutopilotOrderPreviewConsentType1:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                consent_type_1 = PartnerSeoAutopilotOrderPreviewConsentType1.from_dict(data)

                return consent_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | PartnerSeoAutopilotOrderPreviewConsentType1, data)

        consent = _parse_consent(d.pop("consent"))

        def _parse_site(data: object) -> None | PartnerSeoAutopilotOrderPreviewSiteType1:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                site_type_1 = PartnerSeoAutopilotOrderPreviewSiteType1.from_dict(data)

                return site_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | PartnerSeoAutopilotOrderPreviewSiteType1, data)

        site = _parse_site(d.pop("site"))

        def _parse_business(data: object) -> None | PartnerSeoListingsBusiness:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                business_type_1 = PartnerSeoListingsBusiness.from_dict(data)

                return business_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | PartnerSeoListingsBusiness, data)

        business = _parse_business(d.pop("business"))

        partner_seo_autopilot_order_preview = cls(
            validate_only=validate_only,
            would_place=would_place,
            offer_code=offer_code,
            kind=kind,
            billed=billed,
            test_customer=test_customer,
            consent=consent,
            site=site,
            business=business,
        )

        partner_seo_autopilot_order_preview.additional_properties = d
        return partner_seo_autopilot_order_preview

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
