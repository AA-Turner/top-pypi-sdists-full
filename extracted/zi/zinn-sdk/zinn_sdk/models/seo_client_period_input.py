from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.seo_client_period_input_method import SeoClientPeriodInputMethod
from ..types import UNSET, Unset

T = TypeVar("T", bound="SeoClientPeriodInput")


@_attrs_define
class SeoClientPeriodInput:
    """
    Attributes:
        paid (bool):
        amount_minor (int | None | Unset): What was received, in minor units. Omit for the month's amount.
        paid_on (datetime.date | None | Unset):
        method (SeoClientPeriodInputMethod | Unset): Omit to use the client's payment method.
        network (str | Unset):
        tx_reference (str | Unset):
        note (str | Unset):
    """

    paid: bool
    amount_minor: int | None | Unset = UNSET
    paid_on: datetime.date | None | Unset = UNSET
    method: SeoClientPeriodInputMethod | Unset = UNSET
    network: str | Unset = UNSET
    tx_reference: str | Unset = UNSET
    note: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        paid = self.paid

        amount_minor: int | None | Unset
        if isinstance(self.amount_minor, Unset):
            amount_minor = UNSET
        else:
            amount_minor = self.amount_minor

        paid_on: None | str | Unset
        if isinstance(self.paid_on, Unset):
            paid_on = UNSET
        elif isinstance(self.paid_on, datetime.date):
            paid_on = self.paid_on.isoformat()
        else:
            paid_on = self.paid_on

        method: str | Unset = UNSET
        if not isinstance(self.method, Unset):
            method = self.method.value

        network = self.network

        tx_reference = self.tx_reference

        note = self.note

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "paid": paid,
            }
        )
        if amount_minor is not UNSET:
            field_dict["amount_minor"] = amount_minor
        if paid_on is not UNSET:
            field_dict["paid_on"] = paid_on
        if method is not UNSET:
            field_dict["method"] = method
        if network is not UNSET:
            field_dict["network"] = network
        if tx_reference is not UNSET:
            field_dict["tx_reference"] = tx_reference
        if note is not UNSET:
            field_dict["note"] = note

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        paid = d.pop("paid")

        def _parse_amount_minor(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        amount_minor = _parse_amount_minor(d.pop("amount_minor", UNSET))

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

        _method = d.pop("method", UNSET)
        method: SeoClientPeriodInputMethod | Unset
        if isinstance(_method, Unset):
            method = UNSET
        else:
            method = SeoClientPeriodInputMethod(_method)

        network = d.pop("network", UNSET)

        tx_reference = d.pop("tx_reference", UNSET)

        note = d.pop("note", UNSET)

        seo_client_period_input = cls(
            paid=paid,
            amount_minor=amount_minor,
            paid_on=paid_on,
            method=method,
            network=network,
            tx_reference=tx_reference,
            note=note,
        )

        seo_client_period_input.additional_properties = d
        return seo_client_period_input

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
