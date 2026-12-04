from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.seo_client_period_status import SeoClientPeriodStatus
from ..types import UNSET, Unset

T = TypeVar("T", bound="SeoClientPeriod")


@_attrs_define
class SeoClientPeriod:
    """
    Attributes:
        month_no (int):
        due_on (datetime.date):
        amount_minor (int):
        currency (str):
        status (SeoClientPeriodStatus):
        overdue (bool):
        paid_on (datetime.date | None | Unset):
        paid_amount_minor (int | None | Unset):
        paid_method (str | Unset):
        entered_by_hand (bool | Unset):
        marked_by (str | Unset):
    """

    month_no: int
    due_on: datetime.date
    amount_minor: int
    currency: str
    status: SeoClientPeriodStatus
    overdue: bool
    paid_on: datetime.date | None | Unset = UNSET
    paid_amount_minor: int | None | Unset = UNSET
    paid_method: str | Unset = UNSET
    entered_by_hand: bool | Unset = UNSET
    marked_by: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        month_no = self.month_no

        due_on = self.due_on.isoformat()

        amount_minor = self.amount_minor

        currency = self.currency

        status = self.status.value

        overdue = self.overdue

        paid_on: None | str | Unset
        if isinstance(self.paid_on, Unset):
            paid_on = UNSET
        elif isinstance(self.paid_on, datetime.date):
            paid_on = self.paid_on.isoformat()
        else:
            paid_on = self.paid_on

        paid_amount_minor: int | None | Unset
        if isinstance(self.paid_amount_minor, Unset):
            paid_amount_minor = UNSET
        else:
            paid_amount_minor = self.paid_amount_minor

        paid_method = self.paid_method

        entered_by_hand = self.entered_by_hand

        marked_by = self.marked_by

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
            }
        )
        if paid_on is not UNSET:
            field_dict["paid_on"] = paid_on
        if paid_amount_minor is not UNSET:
            field_dict["paid_amount_minor"] = paid_amount_minor
        if paid_method is not UNSET:
            field_dict["paid_method"] = paid_method
        if entered_by_hand is not UNSET:
            field_dict["entered_by_hand"] = entered_by_hand
        if marked_by is not UNSET:
            field_dict["marked_by"] = marked_by

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        month_no = d.pop("month_no")

        due_on = datetime.date.fromisoformat(d.pop("due_on"))

        amount_minor = d.pop("amount_minor")

        currency = d.pop("currency")

        status = SeoClientPeriodStatus(d.pop("status"))

        overdue = d.pop("overdue")

        def _parse_paid_on(data: object) -> datetime.date | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                paid_on_type_0 = datetime.date.fromisoformat(data)

                return paid_on_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.date | None | Unset, data)

        paid_on = _parse_paid_on(d.pop("paid_on", UNSET))

        def _parse_paid_amount_minor(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        paid_amount_minor = _parse_paid_amount_minor(d.pop("paid_amount_minor", UNSET))

        paid_method = d.pop("paid_method", UNSET)

        entered_by_hand = d.pop("entered_by_hand", UNSET)

        marked_by = d.pop("marked_by", UNSET)

        seo_client_period = cls(
            month_no=month_no,
            due_on=due_on,
            amount_minor=amount_minor,
            currency=currency,
            status=status,
            overdue=overdue,
            paid_on=paid_on,
            paid_amount_minor=paid_amount_minor,
            paid_method=paid_method,
            entered_by_hand=entered_by_hand,
            marked_by=marked_by,
        )

        seo_client_period.additional_properties = d
        return seo_client_period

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
