from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.hosting_recommendation_interval import HostingRecommendationInterval

if TYPE_CHECKING:
    from ..models.hosting_reason import HostingReason


T = TypeVar("T", bound="HostingRecommendation")


@_attrs_define
class HostingRecommendation:
    """
    Attributes:
        plan_code (str):
        plan_name (str):
        product_line (str):
        product_line_name (str):
        score (int): Higher is better. Exposed so a client can say "best match" honestly rather than calling the first
            row best when the top two are tied.
        amount_minor (int):
        currency (str):
        interval (HostingRecommendationInterval):
        per_month_minor (int): The cheapest term's price per month, in `currency`'s minor units. Plans are ranked by
            this (never by `amount_minor`, which is a whole year on an annual term) and a page shows it beside the plan
            (D32720).
        reasons (list[HostingReason]):
        caveats (list[HostingReason]): What the answers ruled out about this plan. Served **even on the top result**: a
            finder that only ever says yes is an advert, and the owner asked for the reasoning to be shown.
    """

    plan_code: str
    plan_name: str
    product_line: str
    product_line_name: str
    score: int
    amount_minor: int
    currency: str
    interval: HostingRecommendationInterval
    per_month_minor: int
    reasons: list[HostingReason]
    caveats: list[HostingReason]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        plan_code = self.plan_code

        plan_name = self.plan_name

        product_line = self.product_line

        product_line_name = self.product_line_name

        score = self.score

        amount_minor = self.amount_minor

        currency = self.currency

        interval = self.interval.value

        per_month_minor = self.per_month_minor

        reasons = []
        for reasons_item_data in self.reasons:
            reasons_item = reasons_item_data.to_dict()
            reasons.append(reasons_item)

        caveats = []
        for caveats_item_data in self.caveats:
            caveats_item = caveats_item_data.to_dict()
            caveats.append(caveats_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "plan_code": plan_code,
                "plan_name": plan_name,
                "product_line": product_line,
                "product_line_name": product_line_name,
                "score": score,
                "amount_minor": amount_minor,
                "currency": currency,
                "interval": interval,
                "per_month_minor": per_month_minor,
                "reasons": reasons,
                "caveats": caveats,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.hosting_reason import HostingReason  # noqa: PLC0415

        d = dict(src_dict)
        plan_code = d.pop("plan_code")

        plan_name = d.pop("plan_name")

        product_line = d.pop("product_line")

        product_line_name = d.pop("product_line_name")

        score = d.pop("score")

        amount_minor = d.pop("amount_minor")

        currency = d.pop("currency")

        interval = HostingRecommendationInterval(d.pop("interval"))

        per_month_minor = d.pop("per_month_minor")

        reasons = []
        _reasons = d.pop("reasons")
        for reasons_item_data in _reasons:
            reasons_item = HostingReason.from_dict(reasons_item_data)

            reasons.append(reasons_item)

        caveats = []
        _caveats = d.pop("caveats")
        for caveats_item_data in _caveats:
            caveats_item = HostingReason.from_dict(caveats_item_data)

            caveats.append(caveats_item)

        hosting_recommendation = cls(
            plan_code=plan_code,
            plan_name=plan_name,
            product_line=product_line,
            product_line_name=product_line_name,
            score=score,
            amount_minor=amount_minor,
            currency=currency,
            interval=interval,
            per_month_minor=per_month_minor,
            reasons=reasons,
            caveats=caveats,
        )

        hosting_recommendation.additional_properties = d
        return hosting_recommendation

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
