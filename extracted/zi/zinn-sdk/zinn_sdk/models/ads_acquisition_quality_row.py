from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_acquisition_quality_row_dimension import AdsAcquisitionQualityRowDimension
from ..models.ads_acquisition_quality_row_verdict import AdsAcquisitionQualityRowVerdict

T = TypeVar("T", bound="AdsAcquisitionQualityRow")


@_attrs_define
class AdsAcquisitionQualityRow:
    """
    Attributes:
        dimension (AdsAcquisitionQualityRowDimension):
        value (str): The keyword text, ad group name or ISO country code.
        campaign_id (str): Blank for a country (it spans campaigns).
        campaign (str):
        paid (int):
        bad (int):
        refunds (int):
        chargebacks (int):
        early_cancels (int):
        support (int):
        rate_bp (int):
        baseline_bp (int): The rest of the account, this term left out.
        verdict (AdsAcquisitionQualityRowVerdict):
    """

    dimension: AdsAcquisitionQualityRowDimension
    value: str
    campaign_id: str
    campaign: str
    paid: int
    bad: int
    refunds: int
    chargebacks: int
    early_cancels: int
    support: int
    rate_bp: int
    baseline_bp: int
    verdict: AdsAcquisitionQualityRowVerdict
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        dimension = self.dimension.value

        value = self.value

        campaign_id = self.campaign_id

        campaign = self.campaign

        paid = self.paid

        bad = self.bad

        refunds = self.refunds

        chargebacks = self.chargebacks

        early_cancels = self.early_cancels

        support = self.support

        rate_bp = self.rate_bp

        baseline_bp = self.baseline_bp

        verdict = self.verdict.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "dimension": dimension,
                "value": value,
                "campaign_id": campaign_id,
                "campaign": campaign,
                "paid": paid,
                "bad": bad,
                "refunds": refunds,
                "chargebacks": chargebacks,
                "early_cancels": early_cancels,
                "support": support,
                "rate_bp": rate_bp,
                "baseline_bp": baseline_bp,
                "verdict": verdict,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        dimension = AdsAcquisitionQualityRowDimension(d.pop("dimension"))

        value = d.pop("value")

        campaign_id = d.pop("campaign_id")

        campaign = d.pop("campaign")

        paid = d.pop("paid")

        bad = d.pop("bad")

        refunds = d.pop("refunds")

        chargebacks = d.pop("chargebacks")

        early_cancels = d.pop("early_cancels")

        support = d.pop("support")

        rate_bp = d.pop("rate_bp")

        baseline_bp = d.pop("baseline_bp")

        verdict = AdsAcquisitionQualityRowVerdict(d.pop("verdict"))

        ads_acquisition_quality_row = cls(
            dimension=dimension,
            value=value,
            campaign_id=campaign_id,
            campaign=campaign,
            paid=paid,
            bad=bad,
            refunds=refunds,
            chargebacks=chargebacks,
            early_cancels=early_cancels,
            support=support,
            rate_bp=rate_bp,
            baseline_bp=baseline_bp,
            verdict=verdict,
        )

        ads_acquisition_quality_row.additional_properties = d
        return ads_acquisition_quality_row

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
