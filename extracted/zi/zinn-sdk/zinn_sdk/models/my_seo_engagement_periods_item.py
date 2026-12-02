from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.my_seo_engagement_periods_item_status import MySeoEngagementPeriodsItemStatus

T = TypeVar("T", bound="MySeoEngagementPeriodsItem")


@_attrs_define
class MySeoEngagementPeriodsItem:
    """
    Attributes:
        month_no (int):
        due_on (datetime.date):
        amount_minor (int):
        currency (str):
        status (MySeoEngagementPeriodsItemStatus):
        overdue (bool):
        paid_on (datetime.date | None):
        paid_amount_minor (int | None):
    """

    month_no: int
    due_on: datetime.date
    amount_minor: int
    currency: str
    status: MySeoEngagementPeriodsItemStatus
    overdue: bool
    paid_on: datetime.date | None
    paid_amount_minor: int | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        month_no = self.month_no

        due_on = self.due_on.isoformat()

        amount_minor = self.amount_minor

        currency = self.currency

        status = self.status.value

        overdue = self.overdue

        paid_on: None | str
        if isinstance(self.paid_on, datetime.date):
            paid_on = self.paid_on.isoformat()
        else:
            paid_on = self.paid_on

        paid_amount_minor: int | None
        paid_amount_minor = self.paid_amount_minor

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "month_no": month_no,
                "due_on": due_on,
                "amount_minor": amount_minor,
                "currency": currency,
                "status": status,
                "overdue": overdue,
                "paid_on": paid_on,
                "paid_amount_minor": paid_amount_minor,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        month_no = d.pop("month_no")

        due_on = datetime.date.fromisoformat(d.pop("due_on"))

        amount_minor = d.pop("amount_minor")

        currency = d.pop("currency")

        status = MySeoEngagementPeriodsItemStatus(d.pop("status"))

        overdue = d.pop("overdue")

        def _parse_paid_on(data: object) -> datetime.date | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                paid_on_type_0 = datetime.date.fromisoformat(data)

                return paid_on_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.date | None, data)

        paid_on = _parse_paid_on(d.pop("paid_on"))

        def _parse_paid_amount_minor(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        paid_amount_minor = _parse_paid_amount_minor(d.pop("paid_amount_minor"))

        my_seo_engagement_periods_item = cls(
            month_no=month_no,
            due_on=due_on,
            amount_minor=amount_minor,
            currency=currency,
            status=status,
            overdue=overdue,
            paid_on=paid_on,
            paid_amount_minor=paid_amount_minor,
        )

        my_seo_engagement_periods_item.additional_properties = d
        return my_seo_engagement_periods_item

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
