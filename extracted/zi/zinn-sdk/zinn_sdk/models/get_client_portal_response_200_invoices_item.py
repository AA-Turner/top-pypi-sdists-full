from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="GetClientPortalResponse200InvoicesItem")


@_attrs_define
class GetClientPortalResponse200InvoicesItem:
    """
    Attributes:
        id (str):
        number (str):
        status (str):
        currency (str):
        total_minor (int):
        amount_due_minor (int):
        issue_date (None | str | Unset):
        due_date (None | str | Unset):
        provider (str | Unset):
        pay_url (None | str | Unset):
    """

    id: str
    number: str
    status: str
    currency: str
    total_minor: int
    amount_due_minor: int
    issue_date: None | str | Unset = UNSET
    due_date: None | str | Unset = UNSET
    provider: str | Unset = UNSET
    pay_url: None | str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = self.id

        number = self.number

        status = self.status

        currency = self.currency

        total_minor = self.total_minor

        amount_due_minor = self.amount_due_minor

        issue_date: None | str | Unset
        if isinstance(self.issue_date, Unset):
            issue_date = UNSET
        else:
            issue_date = self.issue_date

        due_date: None | str | Unset
        if isinstance(self.due_date, Unset):
            due_date = UNSET
        else:
            due_date = self.due_date

        provider = self.provider

        pay_url: None | str | Unset
        if isinstance(self.pay_url, Unset):
            pay_url = UNSET
        else:
            pay_url = self.pay_url

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "number": number,
                "status": status,
                "currency": currency,
                "total_minor": total_minor,
                "amount_due_minor": amount_due_minor,
            }
        )
        if issue_date is not UNSET:
            field_dict["issue_date"] = issue_date
        if due_date is not UNSET:
            field_dict["due_date"] = due_date
        if provider is not UNSET:
            field_dict["provider"] = provider
        if pay_url is not UNSET:
            field_dict["pay_url"] = pay_url

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = d.pop("id")

        number = d.pop("number")

        status = d.pop("status")

        currency = d.pop("currency")

        total_minor = d.pop("total_minor")

        amount_due_minor = d.pop("amount_due_minor")

        def _parse_issue_date(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        issue_date = _parse_issue_date(d.pop("issue_date", UNSET))

        def _parse_due_date(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        due_date = _parse_due_date(d.pop("due_date", UNSET))

        provider = d.pop("provider", UNSET)

        def _parse_pay_url(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        pay_url = _parse_pay_url(d.pop("pay_url", UNSET))

        get_client_portal_response_200_invoices_item = cls(
            id=id,
            number=number,
            status=status,
            currency=currency,
            total_minor=total_minor,
            amount_due_minor=amount_due_minor,
            issue_date=issue_date,
            due_date=due_date,
            provider=provider,
            pay_url=pay_url,
        )

        get_client_portal_response_200_invoices_item.additional_properties = d
        return get_client_portal_response_200_invoices_item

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
