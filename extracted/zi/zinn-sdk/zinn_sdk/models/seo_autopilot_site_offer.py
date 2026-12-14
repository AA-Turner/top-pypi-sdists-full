from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.seo_autopilot_site_offer_reason_type_1 import SeoAutopilotSiteOfferReasonType1
from ..models.seo_autopilot_site_offer_reason_type_2_type_1 import SeoAutopilotSiteOfferReasonType2Type1
from ..models.seo_autopilot_site_offer_reason_type_3_type_1 import SeoAutopilotSiteOfferReasonType3Type1
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.seo_autopilot_offer import SeoAutopilotOffer


T = TypeVar("T", bound="SeoAutopilotSiteOffer")


@_attrs_define
class SeoAutopilotSiteOffer:
    """
    Attributes:
        site_id (UUID):
        website (str): The site's URL the order is for.
        offer (bool):
        reason (None | SeoAutopilotSiteOfferReasonType1 | SeoAutopilotSiteOfferReasonType2Type1 |
            SeoAutopilotSiteOfferReasonType3Type1):
        plan (None | SeoAutopilotOffer):
        ai_visibility (None | SeoAutopilotOffer | Unset): The cheaper AI Visibility plan, drawn as a second line under
            the offer (null when the offer is refused or that plan is off sale). Price from the catalogue row.
    """

    site_id: UUID
    website: str
    offer: bool
    reason: (
        None
        | SeoAutopilotSiteOfferReasonType1
        | SeoAutopilotSiteOfferReasonType2Type1
        | SeoAutopilotSiteOfferReasonType3Type1
    )
    plan: None | SeoAutopilotOffer
    ai_visibility: None | SeoAutopilotOffer | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.seo_autopilot_offer import SeoAutopilotOffer  # noqa: PLC0415

        site_id = str(self.site_id)

        website = self.website

        offer = self.offer

        reason: None | str
        if isinstance(self.reason, SeoAutopilotSiteOfferReasonType1):
            reason = self.reason.value
        elif isinstance(self.reason, SeoAutopilotSiteOfferReasonType2Type1):
            reason = self.reason.value
        elif isinstance(self.reason, SeoAutopilotSiteOfferReasonType3Type1):
            reason = self.reason.value
        else:
            reason = self.reason

        plan: dict[str, Any] | None
        if isinstance(self.plan, SeoAutopilotOffer):
            plan = self.plan.to_dict()
        else:
            plan = self.plan

        ai_visibility: dict[str, Any] | None | Unset
        if isinstance(self.ai_visibility, Unset):
            ai_visibility = UNSET
        elif isinstance(self.ai_visibility, SeoAutopilotOffer):
            ai_visibility = self.ai_visibility.to_dict()
        else:
            ai_visibility = self.ai_visibility

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "site_id": site_id,
                "website": website,
                "offer": offer,
                "reason": reason,
                "plan": plan,
            }
        )
        if ai_visibility is not UNSET:
            field_dict["ai_visibility"] = ai_visibility

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.seo_autopilot_offer import SeoAutopilotOffer  # noqa: PLC0415

        d = dict(src_dict)
        site_id = UUID(d.pop("site_id"))

        website = d.pop("website")

        offer = d.pop("offer")

        def _parse_reason(
            data: object,
        ) -> (
            None
            | SeoAutopilotSiteOfferReasonType1
            | SeoAutopilotSiteOfferReasonType2Type1
            | SeoAutopilotSiteOfferReasonType3Type1
        ):
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                reason_type_1 = SeoAutopilotSiteOfferReasonType1(data)

                return reason_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                reason_type_2_type_1 = SeoAutopilotSiteOfferReasonType2Type1(data)

                return reason_type_2_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                reason_type_3_type_1 = SeoAutopilotSiteOfferReasonType3Type1(data)

                return reason_type_3_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(
                None
                | SeoAutopilotSiteOfferReasonType1
                | SeoAutopilotSiteOfferReasonType2Type1
                | SeoAutopilotSiteOfferReasonType3Type1,
                data,
            )

        reason = _parse_reason(d.pop("reason"))

        def _parse_plan(data: object) -> None | SeoAutopilotOffer:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                plan_type_0 = SeoAutopilotOffer.from_dict(data)

                return plan_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | SeoAutopilotOffer, data)

        plan = _parse_plan(d.pop("plan"))

        def _parse_ai_visibility(data: object) -> None | SeoAutopilotOffer | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                ai_visibility_type_0 = SeoAutopilotOffer.from_dict(data)

                return ai_visibility_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | SeoAutopilotOffer | Unset, data)

        ai_visibility = _parse_ai_visibility(d.pop("ai_visibility", UNSET))

        seo_autopilot_site_offer = cls(
            site_id=site_id,
            website=website,
            offer=offer,
            reason=reason,
            plan=plan,
            ai_visibility=ai_visibility,
        )

        seo_autopilot_site_offer.additional_properties = d
        return seo_autopilot_site_offer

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
