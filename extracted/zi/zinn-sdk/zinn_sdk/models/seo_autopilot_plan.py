from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.seo_autopilot_plan_granted_plan_type_1 import SeoAutopilotPlanGrantedPlanType1
from ..models.seo_autopilot_plan_granted_plan_type_2_type_1 import SeoAutopilotPlanGrantedPlanType2Type1
from ..models.seo_autopilot_plan_granted_plan_type_3_type_1 import SeoAutopilotPlanGrantedPlanType3Type1

if TYPE_CHECKING:
    from ..models.seo_autopilot_offer import SeoAutopilotOffer
    from ..models.seo_autopilot_plan_binding import SeoAutopilotPlanBinding
    from ..models.seo_autopilot_subscription import SeoAutopilotSubscription


T = TypeVar("T", bound="SeoAutopilotPlan")


@_attrs_define
class SeoAutopilotPlan:
    """
    Attributes:
        offers (list[SeoAutopilotOffer]):
        adult_gambling_only (bool): True when the org's brand is adult or gambling: the link-buying tiers are offered
            only as their adult / gambling variant (a standard one is refused at checkout).
        granted_plan (None | SeoAutopilotPlanGrantedPlanType1 | SeoAutopilotPlanGrantedPlanType2Type1 |
            SeoAutopilotPlanGrantedPlanType3Type1):
        plans (list[SeoAutopilotPlanBinding]): DAY-1118: every SEO Autopilot plan the organisation pays for today,
            oldest first. The same plan may be bought many times, one per brand; `brand_id` is the brand the purchase pays
            for, null while the customer still has to pick it.
        subscriptions (list[SeoAutopilotSubscription]):
    """

    offers: list[SeoAutopilotOffer]
    adult_gambling_only: bool
    granted_plan: (
        None
        | SeoAutopilotPlanGrantedPlanType1
        | SeoAutopilotPlanGrantedPlanType2Type1
        | SeoAutopilotPlanGrantedPlanType3Type1
    )
    plans: list[SeoAutopilotPlanBinding]
    subscriptions: list[SeoAutopilotSubscription]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        offers = []
        for offers_item_data in self.offers:
            offers_item = offers_item_data.to_dict()
            offers.append(offers_item)

        adult_gambling_only = self.adult_gambling_only

        granted_plan: None | str
        if isinstance(self.granted_plan, SeoAutopilotPlanGrantedPlanType1):
            granted_plan = self.granted_plan.value
        elif isinstance(self.granted_plan, SeoAutopilotPlanGrantedPlanType2Type1):
            granted_plan = self.granted_plan.value
        elif isinstance(self.granted_plan, SeoAutopilotPlanGrantedPlanType3Type1):
            granted_plan = self.granted_plan.value
        else:
            granted_plan = self.granted_plan

        plans = []
        for plans_item_data in self.plans:
            plans_item = plans_item_data.to_dict()
            plans.append(plans_item)

        subscriptions = []
        for subscriptions_item_data in self.subscriptions:
            subscriptions_item = subscriptions_item_data.to_dict()
            subscriptions.append(subscriptions_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "offers": offers,
                "adult_gambling_only": adult_gambling_only,
                "granted_plan": granted_plan,
                "plans": plans,
                "subscriptions": subscriptions,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.seo_autopilot_offer import SeoAutopilotOffer  # noqa: PLC0415
        from ..models.seo_autopilot_plan_binding import SeoAutopilotPlanBinding  # noqa: PLC0415
        from ..models.seo_autopilot_subscription import SeoAutopilotSubscription  # noqa: PLC0415

        d = dict(src_dict)
        offers = []
        _offers = d.pop("offers")
        for offers_item_data in _offers:
            offers_item = SeoAutopilotOffer.from_dict(offers_item_data)

            offers.append(offers_item)

        adult_gambling_only = d.pop("adult_gambling_only")

        def _parse_granted_plan(
            data: object,
        ) -> (
            None
            | SeoAutopilotPlanGrantedPlanType1
            | SeoAutopilotPlanGrantedPlanType2Type1
            | SeoAutopilotPlanGrantedPlanType3Type1
        ):
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                granted_plan_type_1 = SeoAutopilotPlanGrantedPlanType1(data)

                return granted_plan_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                granted_plan_type_2_type_1 = SeoAutopilotPlanGrantedPlanType2Type1(data)

                return granted_plan_type_2_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                granted_plan_type_3_type_1 = SeoAutopilotPlanGrantedPlanType3Type1(data)

                return granted_plan_type_3_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(
                None
                | SeoAutopilotPlanGrantedPlanType1
                | SeoAutopilotPlanGrantedPlanType2Type1
                | SeoAutopilotPlanGrantedPlanType3Type1,
                data,
            )

        granted_plan = _parse_granted_plan(d.pop("granted_plan"))

        plans = []
        _plans = d.pop("plans")
        for plans_item_data in _plans:
            plans_item = SeoAutopilotPlanBinding.from_dict(plans_item_data)

            plans.append(plans_item)

        subscriptions = []
        _subscriptions = d.pop("subscriptions")
        for subscriptions_item_data in _subscriptions:
            subscriptions_item = SeoAutopilotSubscription.from_dict(subscriptions_item_data)

            subscriptions.append(subscriptions_item)

        seo_autopilot_plan = cls(
            offers=offers,
            adult_gambling_only=adult_gambling_only,
            granted_plan=granted_plan,
            plans=plans,
            subscriptions=subscriptions,
        )

        seo_autopilot_plan.additional_properties = d
        return seo_autopilot_plan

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
