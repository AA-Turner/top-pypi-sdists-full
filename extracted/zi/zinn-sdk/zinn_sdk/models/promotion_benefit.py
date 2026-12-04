from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.promotion_benefit_credit_type_0 import PromotionBenefitCreditType0
    from ..models.promotion_benefit_free_plugin_type_0 import PromotionBenefitFreePluginType0
    from ..models.promotion_benefit_tier_type_0 import PromotionBenefitTierType0


T = TypeVar("T", bound="PromotionBenefit")


@_attrs_define
class PromotionBenefit:
    """
    Attributes:
        percent_off (int | None | Unset):
        free_months (int | None | Unset):
        credit (None | PromotionBenefitCreditType0 | Unset):
        free_plugin (None | PromotionBenefitFreePluginType0 | Unset):
        auto_apply (bool | Unset):
        after_paid_months (int | None | Unset): Paid months before the free months start (auto rows).
        tier (None | PromotionBenefitTierType0 | Unset): More than sites_over migrated sites gives months free (MOVE-
            IN).
    """

    percent_off: int | None | Unset = UNSET
    free_months: int | None | Unset = UNSET
    credit: None | PromotionBenefitCreditType0 | Unset = UNSET
    free_plugin: None | PromotionBenefitFreePluginType0 | Unset = UNSET
    auto_apply: bool | Unset = UNSET
    after_paid_months: int | None | Unset = UNSET
    tier: None | PromotionBenefitTierType0 | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.promotion_benefit_credit_type_0 import PromotionBenefitCreditType0  # noqa: PLC0415
        from ..models.promotion_benefit_free_plugin_type_0 import PromotionBenefitFreePluginType0  # noqa: PLC0415
        from ..models.promotion_benefit_tier_type_0 import PromotionBenefitTierType0  # noqa: PLC0415

        percent_off: int | None | Unset
        if isinstance(self.percent_off, Unset):
            percent_off = UNSET
        else:
            percent_off = self.percent_off

        free_months: int | None | Unset
        if isinstance(self.free_months, Unset):
            free_months = UNSET
        else:
            free_months = self.free_months

        credit: dict[str, Any] | None | Unset
        if isinstance(self.credit, Unset):
            credit = UNSET
        elif isinstance(self.credit, PromotionBenefitCreditType0):
            credit = self.credit.to_dict()
        else:
            credit = self.credit

        free_plugin: dict[str, Any] | None | Unset
        if isinstance(self.free_plugin, Unset):
            free_plugin = UNSET
        elif isinstance(self.free_plugin, PromotionBenefitFreePluginType0):
            free_plugin = self.free_plugin.to_dict()
        else:
            free_plugin = self.free_plugin

        auto_apply = self.auto_apply

        after_paid_months: int | None | Unset
        if isinstance(self.after_paid_months, Unset):
            after_paid_months = UNSET
        else:
            after_paid_months = self.after_paid_months

        tier: dict[str, Any] | None | Unset
        if isinstance(self.tier, Unset):
            tier = UNSET
        elif isinstance(self.tier, PromotionBenefitTierType0):
            tier = self.tier.to_dict()
        else:
            tier = self.tier

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if percent_off is not UNSET:
            field_dict["percent_off"] = percent_off
        if free_months is not UNSET:
            field_dict["free_months"] = free_months
        if credit is not UNSET:
            field_dict["credit"] = credit
        if free_plugin is not UNSET:
            field_dict["free_plugin"] = free_plugin
        if auto_apply is not UNSET:
            field_dict["auto_apply"] = auto_apply
        if after_paid_months is not UNSET:
            field_dict["after_paid_months"] = after_paid_months
        if tier is not UNSET:
            field_dict["tier"] = tier

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.promotion_benefit_credit_type_0 import PromotionBenefitCreditType0  # noqa: PLC0415
        from ..models.promotion_benefit_free_plugin_type_0 import PromotionBenefitFreePluginType0  # noqa: PLC0415
        from ..models.promotion_benefit_tier_type_0 import PromotionBenefitTierType0  # noqa: PLC0415

        d = dict(src_dict)

        def _parse_percent_off(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        percent_off = _parse_percent_off(d.pop("percent_off", UNSET))

        def _parse_free_months(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        free_months = _parse_free_months(d.pop("free_months", UNSET))

        def _parse_credit(data: object) -> None | PromotionBenefitCreditType0 | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                credit_type_0 = PromotionBenefitCreditType0.from_dict(data)

                return credit_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | PromotionBenefitCreditType0 | Unset, data)

        credit = _parse_credit(d.pop("credit", UNSET))

        def _parse_free_plugin(data: object) -> None | PromotionBenefitFreePluginType0 | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                free_plugin_type_0 = PromotionBenefitFreePluginType0.from_dict(data)

                return free_plugin_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | PromotionBenefitFreePluginType0 | Unset, data)

        free_plugin = _parse_free_plugin(d.pop("free_plugin", UNSET))

        auto_apply = d.pop("auto_apply", UNSET)

        def _parse_after_paid_months(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        after_paid_months = _parse_after_paid_months(d.pop("after_paid_months", UNSET))

        def _parse_tier(data: object) -> None | PromotionBenefitTierType0 | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                tier_type_0 = PromotionBenefitTierType0.from_dict(data)

                return tier_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | PromotionBenefitTierType0 | Unset, data)

        tier = _parse_tier(d.pop("tier", UNSET))

        promotion_benefit = cls(
            percent_off=percent_off,
            free_months=free_months,
            credit=credit,
            free_plugin=free_plugin,
            auto_apply=auto_apply,
            after_paid_months=after_paid_months,
            tier=tier,
        )

        promotion_benefit.additional_properties = d
        return promotion_benefit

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
