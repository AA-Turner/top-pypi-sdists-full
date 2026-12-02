from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_ai_max_basis import AdsAiMaxBasis
from ..models.ads_ai_max_skipped import AdsAiMaxSkipped
from ..models.ads_ai_max_verdict import AdsAiMaxVerdict

if TYPE_CHECKING:
    from ..models.ads_ai_max_bounds import AdsAiMaxBounds
    from ..models.ads_ai_max_campaign import AdsAiMaxCampaign
    from ..models.ads_ai_max_figures import AdsAiMaxFigures
    from ..models.ads_ai_max_rules import AdsAiMaxRules
    from ..models.ads_ai_max_waste_terms_item import AdsAiMaxWasteTermsItem


T = TypeVar("T", bound="AdsAiMax")


@_attrs_define
class AdsAiMax:
    """The AI Max for Search guard on one connection (za-204, docs/1006 §97).

    Attributes:
        as_of (datetime.datetime | None):
        currency (str):
        skipped (AdsAiMaxSkipped):
        expanded (AdsAiMaxFigures):
        keyword (AdsAiMaxFigures):
        verdict (AdsAiMaxVerdict):
        basis (AdsAiMaxBasis):
        return_pct (int | None):
        campaigns (list[AdsAiMaxCampaign]):
        waste_terms (list[AdsAiMaxWasteTermsItem]):
        rules (AdsAiMaxRules):
        own (list[str]): The rules the customer set (the rest are Recommended).
        recommended (AdsAiMaxRules):
        bounds (AdsAiMaxBounds):
    """

    as_of: datetime.datetime | None
    currency: str
    skipped: AdsAiMaxSkipped
    expanded: AdsAiMaxFigures
    keyword: AdsAiMaxFigures
    verdict: AdsAiMaxVerdict
    basis: AdsAiMaxBasis
    return_pct: int | None
    campaigns: list[AdsAiMaxCampaign]
    waste_terms: list[AdsAiMaxWasteTermsItem]
    rules: AdsAiMaxRules
    own: list[str]
    recommended: AdsAiMaxRules
    bounds: AdsAiMaxBounds
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        as_of: None | str
        if isinstance(self.as_of, datetime.datetime):
            as_of = self.as_of.isoformat()
        else:
            as_of = self.as_of

        currency = self.currency

        skipped = self.skipped.value

        expanded = self.expanded.to_dict()

        keyword = self.keyword.to_dict()

        verdict = self.verdict.value

        basis = self.basis.value

        return_pct: int | None
        return_pct = self.return_pct

        campaigns = []
        for campaigns_item_data in self.campaigns:
            campaigns_item = campaigns_item_data.to_dict()
            campaigns.append(campaigns_item)

        waste_terms = []
        for waste_terms_item_data in self.waste_terms:
            waste_terms_item = waste_terms_item_data.to_dict()
            waste_terms.append(waste_terms_item)

        rules = self.rules.to_dict()

        own = self.own

        recommended = self.recommended.to_dict()

        bounds = self.bounds.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "as_of": as_of,
                "currency": currency,
                "skipped": skipped,
                "expanded": expanded,
                "keyword": keyword,
                "verdict": verdict,
                "basis": basis,
                "return_pct": return_pct,
                "campaigns": campaigns,
                "waste_terms": waste_terms,
                "rules": rules,
                "own": own,
                "recommended": recommended,
                "bounds": bounds,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_ai_max_bounds import AdsAiMaxBounds  # noqa: PLC0415
        from ..models.ads_ai_max_campaign import AdsAiMaxCampaign  # noqa: PLC0415
        from ..models.ads_ai_max_figures import AdsAiMaxFigures  # noqa: PLC0415
        from ..models.ads_ai_max_rules import AdsAiMaxRules  # noqa: PLC0415
        from ..models.ads_ai_max_waste_terms_item import AdsAiMaxWasteTermsItem  # noqa: PLC0415

        d = dict(src_dict)

        def _parse_as_of(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                as_of_type_0 = datetime.datetime.fromisoformat(data)

                return as_of_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        as_of = _parse_as_of(d.pop("as_of"))

        currency = d.pop("currency")

        skipped = AdsAiMaxSkipped(d.pop("skipped"))

        expanded = AdsAiMaxFigures.from_dict(d.pop("expanded"))

        keyword = AdsAiMaxFigures.from_dict(d.pop("keyword"))

        verdict = AdsAiMaxVerdict(d.pop("verdict"))

        basis = AdsAiMaxBasis(d.pop("basis"))

        def _parse_return_pct(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        return_pct = _parse_return_pct(d.pop("return_pct"))

        campaigns = []
        _campaigns = d.pop("campaigns")
        for campaigns_item_data in _campaigns:
            campaigns_item = AdsAiMaxCampaign.from_dict(campaigns_item_data)

            campaigns.append(campaigns_item)

        waste_terms = []
        _waste_terms = d.pop("waste_terms")
        for waste_terms_item_data in _waste_terms:
            waste_terms_item = AdsAiMaxWasteTermsItem.from_dict(waste_terms_item_data)

            waste_terms.append(waste_terms_item)

        rules = AdsAiMaxRules.from_dict(d.pop("rules"))

        own = cast(list[str], d.pop("own"))

        recommended = AdsAiMaxRules.from_dict(d.pop("recommended"))

        bounds = AdsAiMaxBounds.from_dict(d.pop("bounds"))

        ads_ai_max = cls(
            as_of=as_of,
            currency=currency,
            skipped=skipped,
            expanded=expanded,
            keyword=keyword,
            verdict=verdict,
            basis=basis,
            return_pct=return_pct,
            campaigns=campaigns,
            waste_terms=waste_terms,
            rules=rules,
            own=own,
            recommended=recommended,
            bounds=bounds,
        )

        ads_ai_max.additional_properties = d
        return ads_ai_max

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
