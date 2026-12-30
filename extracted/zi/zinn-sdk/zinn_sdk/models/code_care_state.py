from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.code_care_state_tier import CodeCareStateTier
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.code_care_allowance import CodeCareAllowance
    from ..models.code_care_plan import CodeCarePlan
    from ..models.code_care_state_rate import CodeCareStateRate


T = TypeVar("T", bound="CodeCareState")


@_attrs_define
class CodeCareState:
    """
    Attributes:
        tier (CodeCareStateTier):
        plans (list[CodeCarePlan]):
        allowance (CodeCareAllowance | None):
        rate (CodeCareStateRate):
        may_request (bool):
        terms_version (str): The current Development services & Code Care terms; an estimate approval sends it back as
            `terms_version`.
        min_term_ends_on (datetime.date | None | Unset):
        min_term_months (int | Unset): The minimum term of every Code Care plan, in months.
        renews_on (datetime.date | None | Unset):
        ends_on (datetime.date | None | Unset):
    """

    tier: CodeCareStateTier
    plans: list[CodeCarePlan]
    allowance: CodeCareAllowance | None
    rate: CodeCareStateRate
    may_request: bool
    terms_version: str
    min_term_ends_on: datetime.date | None | Unset = UNSET
    min_term_months: int | Unset = UNSET
    renews_on: datetime.date | None | Unset = UNSET
    ends_on: datetime.date | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.code_care_allowance import CodeCareAllowance  # noqa: PLC0415

        tier = self.tier.value

        plans = []
        for plans_item_data in self.plans:
            plans_item = plans_item_data.to_dict()
            plans.append(plans_item)

        allowance: dict[str, Any] | None
        if isinstance(self.allowance, CodeCareAllowance):
            allowance = self.allowance.to_dict()
        else:
            allowance = self.allowance

        rate = self.rate.to_dict()

        may_request = self.may_request

        terms_version = self.terms_version

        min_term_ends_on: None | str | Unset
        if isinstance(self.min_term_ends_on, Unset):
            min_term_ends_on = UNSET
        elif isinstance(self.min_term_ends_on, datetime.date):
            min_term_ends_on = self.min_term_ends_on.isoformat()
        else:
            min_term_ends_on = self.min_term_ends_on

        min_term_months = self.min_term_months

        renews_on: None | str | Unset
        if isinstance(self.renews_on, Unset):
            renews_on = UNSET
        elif isinstance(self.renews_on, datetime.date):
            renews_on = self.renews_on.isoformat()
        else:
            renews_on = self.renews_on

        ends_on: None | str | Unset
        if isinstance(self.ends_on, Unset):
            ends_on = UNSET
        elif isinstance(self.ends_on, datetime.date):
            ends_on = self.ends_on.isoformat()
        else:
            ends_on = self.ends_on

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "tier": tier,
                "plans": plans,
                "allowance": allowance,
                "rate": rate,
                "may_request": may_request,
                "terms_version": terms_version,
            }
        )
        if min_term_ends_on is not UNSET:
            field_dict["min_term_ends_on"] = min_term_ends_on
        if min_term_months is not UNSET:
            field_dict["min_term_months"] = min_term_months
        if renews_on is not UNSET:
            field_dict["renews_on"] = renews_on
        if ends_on is not UNSET:
            field_dict["ends_on"] = ends_on

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.code_care_allowance import CodeCareAllowance  # noqa: PLC0415
        from ..models.code_care_plan import CodeCarePlan  # noqa: PLC0415
        from ..models.code_care_state_rate import CodeCareStateRate  # noqa: PLC0415

        d = dict(src_dict)
        tier = CodeCareStateTier(d.pop("tier"))

        plans = []
        _plans = d.pop("plans")
        for plans_item_data in _plans:
            plans_item = CodeCarePlan.from_dict(plans_item_data)

            plans.append(plans_item)

        def _parse_allowance(data: object) -> CodeCareAllowance | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                allowance_type_1 = CodeCareAllowance.from_dict(data)

                return allowance_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(CodeCareAllowance | None, data)

        allowance = _parse_allowance(d.pop("allowance"))

        rate = CodeCareStateRate.from_dict(d.pop("rate"))

        may_request = d.pop("may_request")

        terms_version = d.pop("terms_version")

        def _parse_min_term_ends_on(data: object) -> datetime.date | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                min_term_ends_on_type_0 = datetime.date.fromisoformat(data)

                return min_term_ends_on_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.date | None | Unset, data)

        min_term_ends_on = _parse_min_term_ends_on(d.pop("min_term_ends_on", UNSET))

        min_term_months = d.pop("min_term_months", UNSET)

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

        def _parse_ends_on(data: object) -> datetime.date | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                ends_on_type_0 = datetime.date.fromisoformat(data)

                return ends_on_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.date | None | Unset, data)

        ends_on = _parse_ends_on(d.pop("ends_on", UNSET))

        code_care_state = cls(
            tier=tier,
            plans=plans,
            allowance=allowance,
            rate=rate,
            may_request=may_request,
            terms_version=terms_version,
            min_term_ends_on=min_term_ends_on,
            min_term_months=min_term_months,
            renews_on=renews_on,
            ends_on=ends_on,
        )

        code_care_state.additional_properties = d
        return code_care_state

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
