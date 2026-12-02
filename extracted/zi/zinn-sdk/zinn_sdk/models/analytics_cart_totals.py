from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.analytics_cart_totals_by_step_item import AnalyticsCartTotalsByStepItem
    from ..models.analytics_recovered_value import AnalyticsRecoveredValue


T = TypeVar("T", bound="AnalyticsCartTotals")


@_attrs_define
class AnalyticsCartTotals:
    """
    Attributes:
        open_ (int):
        checking_out (int):
        abandoned (int):
        expired (int):
        converted (int):
        nudged (int): Baskets the follow-up sequence claimed at least one email for.
        recovered (int): Nudged baskets that converted **within 14 days of their last email**. The window is deliberate:
            before it existed this figure improved every month with nothing but the passage of time, because the numerator
            could only grow.
        recovery_rate (str): `recovered ÷ nudged`, as a string. A string like every other rate in this API, so nobody
            compares it against one computed elsewhere at a different precision.
        clicked (int | Unset): Nudged baskets whose recovery link was pressed at least once. The strongest attribution
            signal collected — the customer acting on the message itself.
        recovered_by_click (int | Unset): The subset of `recovered` whose recovery link was actually pressed. Reported
            beside `recovered`, never instead of it — the gap between the two is how an operator tells a causal claim from a
            correlation.
        click_rate (str | Unset): `clicked ÷ nudged`, as a string. Over nudged BASKETS, not sent touches — a basket that
            got three emails and was clicked once is one engaged customer.
        by_step (list[AnalyticsCartTotalsByStepItem] | Unset): Per-campaign: touches sent and clicked for each step of
            the sequence (1h / 24h / 72h). Every step appears even at zero, so a step nobody clicked is a visible `0` rather
            than a missing key that reads as "no data".
        recovered_value (list[AnalyticsRecoveredValue] | Unset):
    """

    open_: int
    checking_out: int
    abandoned: int
    expired: int
    converted: int
    nudged: int
    recovered: int
    recovery_rate: str
    clicked: int | Unset = UNSET
    recovered_by_click: int | Unset = UNSET
    click_rate: str | Unset = UNSET
    by_step: list[AnalyticsCartTotalsByStepItem] | Unset = UNSET
    recovered_value: list[AnalyticsRecoveredValue] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        open_ = self.open_

        checking_out = self.checking_out

        abandoned = self.abandoned

        expired = self.expired

        converted = self.converted

        nudged = self.nudged

        recovered = self.recovered

        recovery_rate = self.recovery_rate

        clicked = self.clicked

        recovered_by_click = self.recovered_by_click

        click_rate = self.click_rate

        by_step: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.by_step, Unset):
            by_step = []
            for by_step_item_data in self.by_step:
                by_step_item = by_step_item_data.to_dict()
                by_step.append(by_step_item)

        recovered_value: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.recovered_value, Unset):
            recovered_value = []
            for recovered_value_item_data in self.recovered_value:
                recovered_value_item = recovered_value_item_data.to_dict()
                recovered_value.append(recovered_value_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "open": open_,
                "checking_out": checking_out,
                "abandoned": abandoned,
                "expired": expired,
                "converted": converted,
                "nudged": nudged,
                "recovered": recovered,
                "recovery_rate": recovery_rate,
            }
        )
        if clicked is not UNSET:
            field_dict["clicked"] = clicked
        if recovered_by_click is not UNSET:
            field_dict["recovered_by_click"] = recovered_by_click
        if click_rate is not UNSET:
            field_dict["click_rate"] = click_rate
        if by_step is not UNSET:
            field_dict["by_step"] = by_step
        if recovered_value is not UNSET:
            field_dict["recovered_value"] = recovered_value

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.analytics_cart_totals_by_step_item import AnalyticsCartTotalsByStepItem  # noqa: PLC0415
        from ..models.analytics_recovered_value import AnalyticsRecoveredValue  # noqa: PLC0415

        d = dict(src_dict)
        open_ = d.pop("open")

        checking_out = d.pop("checking_out")

        abandoned = d.pop("abandoned")

        expired = d.pop("expired")

        converted = d.pop("converted")

        nudged = d.pop("nudged")

        recovered = d.pop("recovered")

        recovery_rate = d.pop("recovery_rate")

        clicked = d.pop("clicked", UNSET)

        recovered_by_click = d.pop("recovered_by_click", UNSET)

        click_rate = d.pop("click_rate", UNSET)

        _by_step = d.pop("by_step", UNSET)
        by_step: list[AnalyticsCartTotalsByStepItem] | Unset = UNSET
        if _by_step is not UNSET:
            by_step = []
            for by_step_item_data in _by_step:
                by_step_item = AnalyticsCartTotalsByStepItem.from_dict(by_step_item_data)

                by_step.append(by_step_item)

        _recovered_value = d.pop("recovered_value", UNSET)
        recovered_value: list[AnalyticsRecoveredValue] | Unset = UNSET
        if _recovered_value is not UNSET:
            recovered_value = []
            for recovered_value_item_data in _recovered_value:
                recovered_value_item = AnalyticsRecoveredValue.from_dict(recovered_value_item_data)

                recovered_value.append(recovered_value_item)

        analytics_cart_totals = cls(
            open_=open_,
            checking_out=checking_out,
            abandoned=abandoned,
            expired=expired,
            converted=converted,
            nudged=nudged,
            recovered=recovered,
            recovery_rate=recovery_rate,
            clicked=clicked,
            recovered_by_click=recovered_by_click,
            click_rate=click_rate,
            by_step=by_step,
            recovered_value=recovered_value,
        )

        analytics_cart_totals.additional_properties = d
        return analytics_cart_totals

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
