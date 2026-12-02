from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_product_trial_recommended_days import AdsProductTrialRecommendedDays
from ..models.ads_product_trial_trial_days import AdsProductTrialTrialDays

T = TypeVar("T", bound="AdsProductTrial")


@_attrs_define
class AdsProductTrial:
    """One product's free-trial length (za-100).

    Attributes:
        product_ref (str): The id the product's sales and trials carry (a checkout provider's product / plan id; the
            plugin store slug on our own account).
        label (str):
        trial_days (AdsProductTrialTrialDays): 0 = no free trial.
        recommended_days (AdsProductTrialRecommendedDays):
        custom (bool): true = the customer's own choice; false = it follows the recommendation.
    """

    product_ref: str
    label: str
    trial_days: AdsProductTrialTrialDays
    recommended_days: AdsProductTrialRecommendedDays
    custom: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        product_ref = self.product_ref

        label = self.label

        trial_days = self.trial_days.value

        recommended_days = self.recommended_days.value

        custom = self.custom

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "product_ref": product_ref,
                "label": label,
                "trial_days": trial_days,
                "recommended_days": recommended_days,
                "custom": custom,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        product_ref = d.pop("product_ref")

        label = d.pop("label")

        trial_days = AdsProductTrialTrialDays(d.pop("trial_days"))

        recommended_days = AdsProductTrialRecommendedDays(d.pop("recommended_days"))

        custom = d.pop("custom")

        ads_product_trial = cls(
            product_ref=product_ref,
            label=label,
            trial_days=trial_days,
            recommended_days=recommended_days,
            custom=custom,
        )

        ads_product_trial.additional_properties = d
        return ads_product_trial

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
