from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.admin_google_ads_performance_settings_daily_budgets import (
        AdminGoogleAdsPerformanceSettingsDailyBudgets,
    )


T = TypeVar("T", bound="AdminGoogleAdsPerformanceSettings")


@_attrs_define
class AdminGoogleAdsPerformanceSettings:
    """
    Attributes:
        auto_negatives (bool | Unset):
        waste_min_clicks (int | Unset):
        waste_min_cost_micros (int | Unset):
        poor_keyword_cost_micros (int | Unset):
        daily_budgets (AdminGoogleAdsPerformanceSettingsDailyBudgets | Unset): The approved daily budgets in micros, by
            group (`plugins`, `hosting`, `arabic`, `sea`, `markets`).
        credit_spend_micros (int | Unset):
        credit_deadline (datetime.date | None | Unset):
        report_to (str | Unset):
        daily_digest (bool | Unset): Owner owner decision 132 — one e-mail a day listing every advert conversion, the
            day's figures and what the audit changed.
        monthly_review (bool | Unset): Owner owner decision 133 — once a month, proposals (keywords, markets, ad text,
            budget shifts, remarketing) with an estimated cost each.
        max_resaves (int | Unset): How many times in all the audit may re-save an ad Google disapproved for a
            destination reason (once a day at most).
        updated_by (str | Unset):
    """

    auto_negatives: bool | Unset = UNSET
    waste_min_clicks: int | Unset = UNSET
    waste_min_cost_micros: int | Unset = UNSET
    poor_keyword_cost_micros: int | Unset = UNSET
    daily_budgets: AdminGoogleAdsPerformanceSettingsDailyBudgets | Unset = UNSET
    credit_spend_micros: int | Unset = UNSET
    credit_deadline: datetime.date | None | Unset = UNSET
    report_to: str | Unset = UNSET
    daily_digest: bool | Unset = UNSET
    monthly_review: bool | Unset = UNSET
    max_resaves: int | Unset = UNSET
    updated_by: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        auto_negatives = self.auto_negatives

        waste_min_clicks = self.waste_min_clicks

        waste_min_cost_micros = self.waste_min_cost_micros

        poor_keyword_cost_micros = self.poor_keyword_cost_micros

        daily_budgets: dict[str, Any] | Unset = UNSET
        if not isinstance(self.daily_budgets, Unset):
            daily_budgets = self.daily_budgets.to_dict()

        credit_spend_micros = self.credit_spend_micros

        credit_deadline: None | str | Unset
        if isinstance(self.credit_deadline, Unset):
            credit_deadline = UNSET
        elif isinstance(self.credit_deadline, datetime.date):
            credit_deadline = self.credit_deadline.isoformat()
        else:
            credit_deadline = self.credit_deadline

        report_to = self.report_to

        daily_digest = self.daily_digest

        monthly_review = self.monthly_review

        max_resaves = self.max_resaves

        updated_by = self.updated_by

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if auto_negatives is not UNSET:
            field_dict["auto_negatives"] = auto_negatives
        if waste_min_clicks is not UNSET:
            field_dict["waste_min_clicks"] = waste_min_clicks
        if waste_min_cost_micros is not UNSET:
            field_dict["waste_min_cost_micros"] = waste_min_cost_micros
        if poor_keyword_cost_micros is not UNSET:
            field_dict["poor_keyword_cost_micros"] = poor_keyword_cost_micros
        if daily_budgets is not UNSET:
            field_dict["daily_budgets"] = daily_budgets
        if credit_spend_micros is not UNSET:
            field_dict["credit_spend_micros"] = credit_spend_micros
        if credit_deadline is not UNSET:
            field_dict["credit_deadline"] = credit_deadline
        if report_to is not UNSET:
            field_dict["report_to"] = report_to
        if daily_digest is not UNSET:
            field_dict["daily_digest"] = daily_digest
        if monthly_review is not UNSET:
            field_dict["monthly_review"] = monthly_review
        if max_resaves is not UNSET:
            field_dict["max_resaves"] = max_resaves
        if updated_by is not UNSET:
            field_dict["updated_by"] = updated_by

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_google_ads_performance_settings_daily_budgets import (
            AdminGoogleAdsPerformanceSettingsDailyBudgets,  # noqa: PLC0415
        )

        d = dict(src_dict)
        auto_negatives = d.pop("auto_negatives", UNSET)

        waste_min_clicks = d.pop("waste_min_clicks", UNSET)

        waste_min_cost_micros = d.pop("waste_min_cost_micros", UNSET)

        poor_keyword_cost_micros = d.pop("poor_keyword_cost_micros", UNSET)

        _daily_budgets = d.pop("daily_budgets", UNSET)
        daily_budgets: AdminGoogleAdsPerformanceSettingsDailyBudgets | Unset
        if isinstance(_daily_budgets, Unset):
            daily_budgets = UNSET
        else:
            daily_budgets = AdminGoogleAdsPerformanceSettingsDailyBudgets.from_dict(_daily_budgets)

        credit_spend_micros = d.pop("credit_spend_micros", UNSET)

        def _parse_credit_deadline(data: object) -> datetime.date | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                credit_deadline_type_0 = datetime.date.fromisoformat(data)

                return credit_deadline_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.date | None | Unset, data)

        credit_deadline = _parse_credit_deadline(d.pop("credit_deadline", UNSET))

        report_to = d.pop("report_to", UNSET)

        daily_digest = d.pop("daily_digest", UNSET)

        monthly_review = d.pop("monthly_review", UNSET)

        max_resaves = d.pop("max_resaves", UNSET)

        updated_by = d.pop("updated_by", UNSET)

        admin_google_ads_performance_settings = cls(
            auto_negatives=auto_negatives,
            waste_min_clicks=waste_min_clicks,
            waste_min_cost_micros=waste_min_cost_micros,
            poor_keyword_cost_micros=poor_keyword_cost_micros,
            daily_budgets=daily_budgets,
            credit_spend_micros=credit_spend_micros,
            credit_deadline=credit_deadline,
            report_to=report_to,
            daily_digest=daily_digest,
            monthly_review=monthly_review,
            max_resaves=max_resaves,
            updated_by=updated_by,
        )

        admin_google_ads_performance_settings.additional_properties = d
        return admin_google_ads_performance_settings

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
