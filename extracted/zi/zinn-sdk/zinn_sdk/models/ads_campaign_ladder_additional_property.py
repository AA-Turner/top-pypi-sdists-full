from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

from ..models.ads_business_type import AdsBusinessType
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.ads_ladder_signals import AdsLadderSignals


T = TypeVar("T", bound="AdsCampaignLadderAdditionalProperty")


@_attrs_define
class AdsCampaignLadderAdditionalProperty:
    """
    Attributes:
        business_type (AdsBusinessType | Unset): BUILDL2 (za-153) — the kind of business the account sells for; it
            decides which conversion action is each signal-ladder stage's signal by default (by Google's conversion-action
            category) and how long the truth (stage 3) takes to arrive. `""` = not chosen (every category is read). Changes
            what is measured, never what is written.
        signals (AdsLadderSignals | Unset): BUILDL2 (za-153) — the customer's own choice of signal per stage: `"1"`
            (sign-up / lead), `"2"` (activation / qualified), `"3"` (paid) → conversion action resource names
            (`customers/<id>/conversionActions/<id>`), at most 50 each, an action on one stage only; a stage left out
            follows the business type. `422 badLadderSetting` otherwise.
    """

    business_type: AdsBusinessType | Unset = UNSET
    signals: AdsLadderSignals | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        business_type: str | Unset = UNSET
        if not isinstance(self.business_type, Unset):
            business_type = self.business_type.value

        signals: dict[str, Any] | Unset = UNSET
        if not isinstance(self.signals, Unset):
            signals = self.signals.to_dict()

        field_dict: dict[str, Any] = {}

        field_dict.update({})
        if business_type is not UNSET:
            field_dict["business_type"] = business_type
        if signals is not UNSET:
            field_dict["signals"] = signals

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_ladder_signals import AdsLadderSignals  # noqa: PLC0415

        d = dict(src_dict)
        _business_type = d.pop("business_type", UNSET)
        business_type: AdsBusinessType | Unset
        if isinstance(_business_type, Unset):
            business_type = UNSET
        else:
            business_type = AdsBusinessType(_business_type)

        _signals = d.pop("signals", UNSET)
        signals: AdsLadderSignals | Unset
        if isinstance(_signals, Unset):
            signals = UNSET
        else:
            signals = AdsLadderSignals.from_dict(_signals)

        ads_campaign_ladder_additional_property = cls(
            business_type=business_type,
            signals=signals,
        )

        return ads_campaign_ladder_additional_property
