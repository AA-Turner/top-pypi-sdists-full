from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_call_number_list_credit_out_of_credit import AdsCallNumberListCreditOutOfCredit

T = TypeVar("T", bound="AdsCallNumberListCredit")


@_attrs_define
class AdsCallNumberListCredit:
    """The org's prepaid credit against the next month of the account's numbers plus the warning's minutes of calls. `low`
    is the dashboard warning and the same line the low-credit e-mail (`ads.call_credit.low_balance`) is sent on, before
    calls stop. `exhausted` is the credit no longer paying a minute of a call: with `stop_forwarding` calls are refused
    (and `ads.call_credit.exhausted` is e-mailed) until a top-up, after which forwarding resumes by itself.

        Attributes:
            balance_usd_micros (int):
            needed_usd_micros (int):
            low (bool):
            exhausted (bool):
            out_of_credit (AdsCallNumberListCreditOutOfCredit):
    """

    balance_usd_micros: int
    needed_usd_micros: int
    low: bool
    exhausted: bool
    out_of_credit: AdsCallNumberListCreditOutOfCredit
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        balance_usd_micros = self.balance_usd_micros

        needed_usd_micros = self.needed_usd_micros

        low = self.low

        exhausted = self.exhausted

        out_of_credit = self.out_of_credit.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "balance_usd_micros": balance_usd_micros,
                "needed_usd_micros": needed_usd_micros,
                "low": low,
                "exhausted": exhausted,
                "out_of_credit": out_of_credit,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        balance_usd_micros = d.pop("balance_usd_micros")

        needed_usd_micros = d.pop("needed_usd_micros")

        low = d.pop("low")

        exhausted = d.pop("exhausted")

        out_of_credit = AdsCallNumberListCreditOutOfCredit(d.pop("out_of_credit"))

        ads_call_number_list_credit = cls(
            balance_usd_micros=balance_usd_micros,
            needed_usd_micros=needed_usd_micros,
            low=low,
            exhausted=exhausted,
            out_of_credit=out_of_credit,
        )

        ads_call_number_list_credit.additional_properties = d
        return ads_call_number_list_credit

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
