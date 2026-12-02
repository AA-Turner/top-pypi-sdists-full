from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.ads_call_number import AdsCallNumber
    from ..models.ads_call_number_list_credit import AdsCallNumberListCredit


T = TypeVar("T", bound="AdsCallNumberList")


@_attrs_define
class AdsCallNumberList:
    """
    Attributes:
        margin_bps (int): The platform margin over the measured vendor price, basis points (owner 2026-10-31: 2000, that
            is 20 %). Already inside every price shown.
        credit (AdsCallNumberListCredit): The org's prepaid credit against the next month of the account's numbers plus
            the warning's minutes of calls. `low` is the dashboard warning and the same line the low-credit e-mail
            (`ads.call_credit.low_balance`) is sent on, before calls stop. `exhausted` is the credit no longer paying a
            minute of a call: with `stop_forwarding` calls are refused (and `ads.call_credit.exhausted` is e-mailed) until a
            top-up, after which forwarding resumes by itself.
        numbers (list[AdsCallNumber]):
        open_ (bool):
        countries (list[str]):
        max_numbers (int):
        per_minute_usd_micros (int):
        session_minutes (int):
        grace_days (int):
        source_id (None | UUID):
        pool_key (None | str):
    """

    margin_bps: int
    credit: AdsCallNumberListCredit
    numbers: list[AdsCallNumber]
    open_: bool
    countries: list[str]
    max_numbers: int
    per_minute_usd_micros: int
    session_minutes: int
    grace_days: int
    source_id: None | UUID
    pool_key: None | str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        margin_bps = self.margin_bps

        credit = self.credit.to_dict()

        numbers = []
        for numbers_item_data in self.numbers:
            numbers_item = numbers_item_data.to_dict()
            numbers.append(numbers_item)

        open_ = self.open_

        countries = self.countries

        max_numbers = self.max_numbers

        per_minute_usd_micros = self.per_minute_usd_micros

        session_minutes = self.session_minutes

        grace_days = self.grace_days

        source_id: None | str
        if isinstance(self.source_id, UUID):
            source_id = str(self.source_id)
        else:
            source_id = self.source_id

        pool_key: None | str
        pool_key = self.pool_key

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "margin_bps": margin_bps,
                "credit": credit,
                "numbers": numbers,
                "open": open_,
                "countries": countries,
                "max_numbers": max_numbers,
                "per_minute_usd_micros": per_minute_usd_micros,
                "session_minutes": session_minutes,
                "grace_days": grace_days,
                "source_id": source_id,
                "pool_key": pool_key,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_call_number import AdsCallNumber  # noqa: PLC0415
        from ..models.ads_call_number_list_credit import AdsCallNumberListCredit  # noqa: PLC0415

        d = dict(src_dict)
        margin_bps = d.pop("margin_bps")

        credit = AdsCallNumberListCredit.from_dict(d.pop("credit"))

        numbers = []
        _numbers = d.pop("numbers")
        for numbers_item_data in _numbers:
            numbers_item = AdsCallNumber.from_dict(numbers_item_data)

            numbers.append(numbers_item)

        open_ = d.pop("open")

        countries = cast(list[str], d.pop("countries"))

        max_numbers = d.pop("max_numbers")

        per_minute_usd_micros = d.pop("per_minute_usd_micros")

        session_minutes = d.pop("session_minutes")

        grace_days = d.pop("grace_days")

        def _parse_source_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                source_id_type_0 = UUID(data)

                return source_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        source_id = _parse_source_id(d.pop("source_id"))

        def _parse_pool_key(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        pool_key = _parse_pool_key(d.pop("pool_key"))

        ads_call_number_list = cls(
            margin_bps=margin_bps,
            credit=credit,
            numbers=numbers,
            open_=open_,
            countries=countries,
            max_numbers=max_numbers,
            per_minute_usd_micros=per_minute_usd_micros,
            session_minutes=session_minutes,
            grace_days=grace_days,
            source_id=source_id,
            pool_key=pool_key,
        )

        ads_call_number_list.additional_properties = d
        return ads_call_number_list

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
