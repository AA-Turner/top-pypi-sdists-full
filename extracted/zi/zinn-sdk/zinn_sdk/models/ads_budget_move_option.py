from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_budget_move_option_donor_reason import AdsBudgetMoveOptionDonorReason
from ..models.ads_budget_move_option_kind import AdsBudgetMoveOptionKind
from ..types import UNSET, Unset

T = TypeVar("T", bound="AdsBudgetMoveOption")


@_attrs_define
class AdsBudgetMoveOption:
    """BUDGETMV1 (za-186) — one option of a budget-move proposal (an item of `figures.options`). Amounts are integer micros
    of `figures.currency`; the clicks and conversions are estimates at the campaign's own last-7-day cost per click and
    conversion rate.

        Attributes:
            kind (AdsBudgetMoveOptionKind):
            micros (int): A day.
            total_unchanged (bool):
            extra_clicks_day (int):
            extra_conversions_day (float):
            donor (str | Unset): The campaign that gives (move only).
            donor_id (str | Unset):
            donor_reason (AdsBudgetMoveOptionDonorReason | Unset):
            cpc_micros (int | Unset):
            conversion_rate_pct (float | Unset):
    """

    kind: AdsBudgetMoveOptionKind
    micros: int
    total_unchanged: bool
    extra_clicks_day: int
    extra_conversions_day: float
    donor: str | Unset = UNSET
    donor_id: str | Unset = UNSET
    donor_reason: AdsBudgetMoveOptionDonorReason | Unset = UNSET
    cpc_micros: int | Unset = UNSET
    conversion_rate_pct: float | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        kind = self.kind.value

        micros = self.micros

        total_unchanged = self.total_unchanged

        extra_clicks_day = self.extra_clicks_day

        extra_conversions_day = self.extra_conversions_day

        donor = self.donor

        donor_id = self.donor_id

        donor_reason: str | Unset = UNSET
        if not isinstance(self.donor_reason, Unset):
            donor_reason = self.donor_reason.value

        cpc_micros = self.cpc_micros

        conversion_rate_pct = self.conversion_rate_pct

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "kind": kind,
                "micros": micros,
                "total_unchanged": total_unchanged,
                "extra_clicks_day": extra_clicks_day,
                "extra_conversions_day": extra_conversions_day,
            }
        )
        if donor is not UNSET:
            field_dict["donor"] = donor
        if donor_id is not UNSET:
            field_dict["donor_id"] = donor_id
        if donor_reason is not UNSET:
            field_dict["donor_reason"] = donor_reason
        if cpc_micros is not UNSET:
            field_dict["cpc_micros"] = cpc_micros
        if conversion_rate_pct is not UNSET:
            field_dict["conversion_rate_pct"] = conversion_rate_pct

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        kind = AdsBudgetMoveOptionKind(d.pop("kind"))

        micros = d.pop("micros")

        total_unchanged = d.pop("total_unchanged")

        extra_clicks_day = d.pop("extra_clicks_day")

        extra_conversions_day = d.pop("extra_conversions_day")

        donor = d.pop("donor", UNSET)

        donor_id = d.pop("donor_id", UNSET)

        _donor_reason = d.pop("donor_reason", UNSET)
        donor_reason: AdsBudgetMoveOptionDonorReason | Unset
        if isinstance(_donor_reason, Unset):
            donor_reason = UNSET
        else:
            donor_reason = AdsBudgetMoveOptionDonorReason(_donor_reason)

        cpc_micros = d.pop("cpc_micros", UNSET)

        conversion_rate_pct = d.pop("conversion_rate_pct", UNSET)

        ads_budget_move_option = cls(
            kind=kind,
            micros=micros,
            total_unchanged=total_unchanged,
            extra_clicks_day=extra_clicks_day,
            extra_conversions_day=extra_conversions_day,
            donor=donor,
            donor_id=donor_id,
            donor_reason=donor_reason,
            cpc_micros=cpc_micros,
            conversion_rate_pct=conversion_rate_pct,
        )

        ads_budget_move_option.additional_properties = d
        return ads_budget_move_option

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
