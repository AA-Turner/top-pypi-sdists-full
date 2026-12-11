from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.seo_autopilot_plan_binding_plan import SeoAutopilotPlanBindingPlan
from ..types import UNSET, Unset

T = TypeVar("T", bound="SeoAutopilotPlanBinding")


@_attrs_define
class SeoAutopilotPlanBinding:
    """
    Attributes:
        purchase_id (UUID):
        code (str):
        plan (SeoAutopilotPlanBindingPlan):
        brand_id (None | UUID):
        renews_on (datetime.date | None | Unset): The day the plan's next billing period starts (a scheduled change
            takes effect then).
        renews_as (None | str | Unset): The plan code it renews as from that day (DAY-1117), null when unchanged.
    """

    purchase_id: UUID
    code: str
    plan: SeoAutopilotPlanBindingPlan
    brand_id: None | UUID
    renews_on: datetime.date | None | Unset = UNSET
    renews_as: None | str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        purchase_id = str(self.purchase_id)

        code = self.code

        plan = self.plan.value

        brand_id: None | str
        if isinstance(self.brand_id, UUID):
            brand_id = str(self.brand_id)
        else:
            brand_id = self.brand_id

        renews_on: None | str | Unset
        if isinstance(self.renews_on, Unset):
            renews_on = UNSET
        elif isinstance(self.renews_on, datetime.date):
            renews_on = self.renews_on.isoformat()
        else:
            renews_on = self.renews_on

        renews_as: None | str | Unset
        if isinstance(self.renews_as, Unset):
            renews_as = UNSET
        else:
            renews_as = self.renews_as

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "purchase_id": purchase_id,
                "code": code,
                "plan": plan,
                "brand_id": brand_id,
            }
        )
        if renews_on is not UNSET:
            field_dict["renews_on"] = renews_on
        if renews_as is not UNSET:
            field_dict["renews_as"] = renews_as

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        purchase_id = UUID(d.pop("purchase_id"))

        code = d.pop("code")

        plan = SeoAutopilotPlanBindingPlan(d.pop("plan"))

        def _parse_brand_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                brand_id_type_0 = UUID(data)

                return brand_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        brand_id = _parse_brand_id(d.pop("brand_id"))

        def _parse_renews_on(data: object) -> datetime.date | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                renews_on_type_0 = datetime.date.fromisoformat(data)

                return renews_on_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.date | None | Unset, data)

        renews_on = _parse_renews_on(d.pop("renews_on", UNSET))

        def _parse_renews_as(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        renews_as = _parse_renews_as(d.pop("renews_as", UNSET))

        seo_autopilot_plan_binding = cls(
            purchase_id=purchase_id,
            code=code,
            plan=plan,
            brand_id=brand_id,
            renews_on=renews_on,
            renews_as=renews_as,
        )

        seo_autopilot_plan_binding.additional_properties = d
        return seo_autopilot_plan_binding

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
