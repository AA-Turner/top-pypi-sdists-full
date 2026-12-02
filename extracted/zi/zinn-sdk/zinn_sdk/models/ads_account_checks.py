from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.ads_account_checks_maturity import AdsAccountChecksMaturity
    from ..models.ads_account_checks_recommendations import AdsAccountChecksRecommendations
    from ..models.ads_account_checks_reconcile import AdsAccountChecksReconcile
    from ..models.ads_account_checks_self_audit import AdsAccountChecksSelfAudit
    from ..models.ads_account_checks_shared_budgets import AdsAccountChecksSharedBudgets


T = TypeVar("T", bound="AdsAccountChecks")


@_attrs_define
class AdsAccountChecks:
    """
    Attributes:
        currency (str):
        window_days (int):
        maturity (AdsAccountChecksMaturity):
        shared_budgets (AdsAccountChecksSharedBudgets):
        recommendations (AdsAccountChecksRecommendations):
        self_audit (AdsAccountChecksSelfAudit):
        reconcile (AdsAccountChecksReconcile): za-87 — the customer's outcomes of the window against Google's latest
            count of them. `states` splits the difference: `processing` = uploaded in the last two days (Google reports
            hours later, so not counted yet — not a loss); `queued`, `refused` (by Google), `not_uploadable`; `no_ad_click`
            = not from an advert click, nothing to attribute.
    """

    currency: str
    window_days: int
    maturity: AdsAccountChecksMaturity
    shared_budgets: AdsAccountChecksSharedBudgets
    recommendations: AdsAccountChecksRecommendations
    self_audit: AdsAccountChecksSelfAudit
    reconcile: AdsAccountChecksReconcile
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        currency = self.currency

        window_days = self.window_days

        maturity = self.maturity.to_dict()

        shared_budgets = self.shared_budgets.to_dict()

        recommendations = self.recommendations.to_dict()

        self_audit = self.self_audit.to_dict()

        reconcile = self.reconcile.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "currency": currency,
                "window_days": window_days,
                "maturity": maturity,
                "shared_budgets": shared_budgets,
                "recommendations": recommendations,
                "self_audit": self_audit,
                "reconcile": reconcile,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_account_checks_maturity import AdsAccountChecksMaturity  # noqa: PLC0415
        from ..models.ads_account_checks_recommendations import AdsAccountChecksRecommendations  # noqa: PLC0415
        from ..models.ads_account_checks_reconcile import AdsAccountChecksReconcile  # noqa: PLC0415
        from ..models.ads_account_checks_self_audit import AdsAccountChecksSelfAudit  # noqa: PLC0415
        from ..models.ads_account_checks_shared_budgets import AdsAccountChecksSharedBudgets  # noqa: PLC0415

        d = dict(src_dict)
        currency = d.pop("currency")

        window_days = d.pop("window_days")

        maturity = AdsAccountChecksMaturity.from_dict(d.pop("maturity"))

        shared_budgets = AdsAccountChecksSharedBudgets.from_dict(d.pop("shared_budgets"))

        recommendations = AdsAccountChecksRecommendations.from_dict(d.pop("recommendations"))

        self_audit = AdsAccountChecksSelfAudit.from_dict(d.pop("self_audit"))

        reconcile = AdsAccountChecksReconcile.from_dict(d.pop("reconcile"))

        ads_account_checks = cls(
            currency=currency,
            window_days=window_days,
            maturity=maturity,
            shared_budgets=shared_budgets,
            recommendations=recommendations,
            self_audit=self_audit,
            reconcile=reconcile,
        )

        ads_account_checks.additional_properties = d
        return ads_account_checks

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
