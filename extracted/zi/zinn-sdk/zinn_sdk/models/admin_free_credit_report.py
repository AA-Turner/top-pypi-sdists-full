from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.admin_free_credit_report_kinds_item import AdminFreeCreditReportKindsItem
from ..models.admin_free_credit_report_periods_item import AdminFreeCreditReportPeriodsItem

if TYPE_CHECKING:
    from ..models.admin_free_credit_report_bought_item import AdminFreeCreditReportBoughtItem
    from ..models.admin_free_credit_report_consumed_item import AdminFreeCreditReportConsumedItem
    from ..models.admin_free_credit_report_conversion import AdminFreeCreditReportConversion
    from ..models.admin_free_credit_report_granted_item import AdminFreeCreditReportGrantedItem
    from ..models.admin_free_credit_report_internal_excluded_item import AdminFreeCreditReportInternalExcludedItem
    from ..models.admin_free_credit_report_notes import AdminFreeCreditReportNotes
    from ..models.admin_free_credit_report_refunded_free_item import AdminFreeCreditReportRefundedFreeItem
    from ..models.admin_free_credit_report_top_consumers_item import AdminFreeCreditReportTopConsumersItem


T = TypeVar("T", bound="AdminFreeCreditReport")


@_attrs_define
class AdminFreeCreditReport:
    """The free-credit giveaway report. Money is integer minor units in the row's currency; `cost_usd_minor` is our cost in
    US cents (null when the size's cost is unknown).

        Attributes:
            generated_at (datetime.datetime):
            periods (list[AdminFreeCreditReportPeriodsItem]):
            kinds (list[AdminFreeCreditReportKindsItem]):
            granted (list[AdminFreeCreditReportGrantedItem]): One row per currency and kind that has any grant; a kind with
                none has no row.
            internal_excluded (list[AdminFreeCreditReportInternalExcludedItem]):
            refunded_free (list[AdminFreeCreditReportRefundedFreeItem]): The free part of refunds of free-funded orders to
                Zinn® credit (free is refunded first). It stays free credit and is never counted as money paid.
            currency_mismatch_orders (int): Orders whose free-credit release or refund credit is in another currency than
                the order. Refused: left out of every sum and counted here.
            consumed (list[AdminFreeCreditReportConsumedItem]):
            bought (list[AdminFreeCreditReportBoughtItem]):
            conversion (AdminFreeCreditReportConversion):
            top_consumers (list[AdminFreeCreditReportTopConsumersItem]):
            notes (AdminFreeCreditReportNotes):
    """

    generated_at: datetime.datetime
    periods: list[AdminFreeCreditReportPeriodsItem]
    kinds: list[AdminFreeCreditReportKindsItem]
    granted: list[AdminFreeCreditReportGrantedItem]
    internal_excluded: list[AdminFreeCreditReportInternalExcludedItem]
    refunded_free: list[AdminFreeCreditReportRefundedFreeItem]
    currency_mismatch_orders: int
    consumed: list[AdminFreeCreditReportConsumedItem]
    bought: list[AdminFreeCreditReportBoughtItem]
    conversion: AdminFreeCreditReportConversion
    top_consumers: list[AdminFreeCreditReportTopConsumersItem]
    notes: AdminFreeCreditReportNotes
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        generated_at = self.generated_at.isoformat()

        periods = []
        for periods_item_data in self.periods:
            periods_item = periods_item_data.value
            periods.append(periods_item)

        kinds = []
        for kinds_item_data in self.kinds:
            kinds_item = kinds_item_data.value
            kinds.append(kinds_item)

        granted = []
        for granted_item_data in self.granted:
            granted_item = granted_item_data.to_dict()
            granted.append(granted_item)

        internal_excluded = []
        for internal_excluded_item_data in self.internal_excluded:
            internal_excluded_item = internal_excluded_item_data.to_dict()
            internal_excluded.append(internal_excluded_item)

        refunded_free = []
        for refunded_free_item_data in self.refunded_free:
            refunded_free_item = refunded_free_item_data.to_dict()
            refunded_free.append(refunded_free_item)

        currency_mismatch_orders = self.currency_mismatch_orders

        consumed = []
        for consumed_item_data in self.consumed:
            consumed_item = consumed_item_data.to_dict()
            consumed.append(consumed_item)

        bought = []
        for bought_item_data in self.bought:
            bought_item = bought_item_data.to_dict()
            bought.append(bought_item)

        conversion = self.conversion.to_dict()

        top_consumers = []
        for top_consumers_item_data in self.top_consumers:
            top_consumers_item = top_consumers_item_data.to_dict()
            top_consumers.append(top_consumers_item)

        notes = self.notes.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "generated_at": generated_at,
                "periods": periods,
                "kinds": kinds,
                "granted": granted,
                "internal_excluded": internal_excluded,
                "refunded_free": refunded_free,
                "currency_mismatch_orders": currency_mismatch_orders,
                "consumed": consumed,
                "bought": bought,
                "conversion": conversion,
                "top_consumers": top_consumers,
                "notes": notes,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_free_credit_report_bought_item import AdminFreeCreditReportBoughtItem  # noqa: PLC0415
        from ..models.admin_free_credit_report_consumed_item import AdminFreeCreditReportConsumedItem  # noqa: PLC0415
        from ..models.admin_free_credit_report_conversion import AdminFreeCreditReportConversion  # noqa: PLC0415
        from ..models.admin_free_credit_report_granted_item import AdminFreeCreditReportGrantedItem  # noqa: PLC0415
        from ..models.admin_free_credit_report_internal_excluded_item import AdminFreeCreditReportInternalExcludedItem  # noqa: PLC0415
        from ..models.admin_free_credit_report_notes import AdminFreeCreditReportNotes  # noqa: PLC0415
        from ..models.admin_free_credit_report_refunded_free_item import AdminFreeCreditReportRefundedFreeItem  # noqa: PLC0415
        from ..models.admin_free_credit_report_top_consumers_item import AdminFreeCreditReportTopConsumersItem  # noqa: PLC0415

        d = dict(src_dict)
        generated_at = datetime.datetime.fromisoformat(d.pop("generated_at"))

        periods = []
        _periods = d.pop("periods")
        for periods_item_data in _periods:
            periods_item = AdminFreeCreditReportPeriodsItem(periods_item_data)

            periods.append(periods_item)

        kinds = []
        _kinds = d.pop("kinds")
        for kinds_item_data in _kinds:
            kinds_item = AdminFreeCreditReportKindsItem(kinds_item_data)

            kinds.append(kinds_item)

        granted = []
        _granted = d.pop("granted")
        for granted_item_data in _granted:
            granted_item = AdminFreeCreditReportGrantedItem.from_dict(granted_item_data)

            granted.append(granted_item)

        internal_excluded = []
        _internal_excluded = d.pop("internal_excluded")
        for internal_excluded_item_data in _internal_excluded:
            internal_excluded_item = AdminFreeCreditReportInternalExcludedItem.from_dict(internal_excluded_item_data)

            internal_excluded.append(internal_excluded_item)

        refunded_free = []
        _refunded_free = d.pop("refunded_free")
        for refunded_free_item_data in _refunded_free:
            refunded_free_item = AdminFreeCreditReportRefundedFreeItem.from_dict(refunded_free_item_data)

            refunded_free.append(refunded_free_item)

        currency_mismatch_orders = d.pop("currency_mismatch_orders")

        consumed = []
        _consumed = d.pop("consumed")
        for consumed_item_data in _consumed:
            consumed_item = AdminFreeCreditReportConsumedItem.from_dict(consumed_item_data)

            consumed.append(consumed_item)

        bought = []
        _bought = d.pop("bought")
        for bought_item_data in _bought:
            bought_item = AdminFreeCreditReportBoughtItem.from_dict(bought_item_data)

            bought.append(bought_item)

        conversion = AdminFreeCreditReportConversion.from_dict(d.pop("conversion"))

        top_consumers = []
        _top_consumers = d.pop("top_consumers")
        for top_consumers_item_data in _top_consumers:
            top_consumers_item = AdminFreeCreditReportTopConsumersItem.from_dict(top_consumers_item_data)

            top_consumers.append(top_consumers_item)

        notes = AdminFreeCreditReportNotes.from_dict(d.pop("notes"))

        admin_free_credit_report = cls(
            generated_at=generated_at,
            periods=periods,
            kinds=kinds,
            granted=granted,
            internal_excluded=internal_excluded,
            refunded_free=refunded_free,
            currency_mismatch_orders=currency_mismatch_orders,
            consumed=consumed,
            bought=bought,
            conversion=conversion,
            top_consumers=top_consumers,
            notes=notes,
        )

        admin_free_credit_report.additional_properties = d
        return admin_free_credit_report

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
