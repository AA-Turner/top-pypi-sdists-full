from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.submit_email_marketing_us_registration_body_brand import SubmitEmailMarketingUsRegistrationBodyBrand
    from ..models.submit_email_marketing_us_registration_body_campaign import (
        SubmitEmailMarketingUsRegistrationBodyCampaign,
    )


T = TypeVar("T", bound="SubmitEmailMarketingUsRegistrationBody")


@_attrs_define
class SubmitEmailMarketingUsRegistrationBody:
    """
    Attributes:
        fees_acknowledged (bool): The customer ticked that the quote's `nonrefundable_price_usd_micros` is not refunded
            once submitted.
        brand (SubmitEmailMarketingUsRegistrationBodyBrand):
        campaign (SubmitEmailMarketingUsRegistrationBodyCampaign):
    """

    fees_acknowledged: bool
    brand: SubmitEmailMarketingUsRegistrationBodyBrand
    campaign: SubmitEmailMarketingUsRegistrationBodyCampaign

    def to_dict(self) -> dict[str, Any]:
        fees_acknowledged = self.fees_acknowledged

        brand = self.brand.to_dict()

        campaign = self.campaign.to_dict()

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "fees_acknowledged": fees_acknowledged,
                "brand": brand,
                "campaign": campaign,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.submit_email_marketing_us_registration_body_brand import (
            SubmitEmailMarketingUsRegistrationBodyBrand,  # noqa: PLC0415
        )
        from ..models.submit_email_marketing_us_registration_body_campaign import (
            SubmitEmailMarketingUsRegistrationBodyCampaign,  # noqa: PLC0415
        )

        d = dict(src_dict)
        fees_acknowledged = d.pop("fees_acknowledged")

        brand = SubmitEmailMarketingUsRegistrationBodyBrand.from_dict(d.pop("brand"))

        campaign = SubmitEmailMarketingUsRegistrationBodyCampaign.from_dict(d.pop("campaign"))

        submit_email_marketing_us_registration_body = cls(
            fees_acknowledged=fees_acknowledged,
            brand=brand,
            campaign=campaign,
        )

        return submit_email_marketing_us_registration_body
