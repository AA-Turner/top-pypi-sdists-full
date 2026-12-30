from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.update_current_principal_body_date_format import UpdateCurrentPrincipalBodyDateFormat
from ..types import UNSET, Unset

T = TypeVar("T", bound="UpdateCurrentPrincipalBody")


@_attrs_define
class UpdateCurrentPrincipalBody:
    """
    Attributes:
        locale (str | Unset): BCP-47 / ISO locale code from the language registry. Example: en.
        currency (str | Unset): ISO 4217 currency code (money is minor units + this code). Example: USD.
        analytics_opted_out (bool | Unset): Ask not to have your use of the app measured, or ask to be measured again.
            Product analytics in the signed-in app runs on legitimate interest with this switch, not behind a cookie banner.

            ⛔ Stored on the PERSON, never in a cookie: an opt-out held per browser silently turns itself back on the next
            time they open the app on another device or clear their cookies, which is a dark pattern with a settings screen
            in front of it. Both values are accepted without confirmation — a switch that argues back is not a working opt-
            out.
        marketing_opt_out (bool | Unset): "Don't email me offers and tips" — the marketing opt-out offered at collection
            (soft opt-in, PECR reg. 22(3)). `true` opts this person out of marketing from every organisation they belong to,
            writing the same suppression a one-click unsubscribe writes, so every campaign and lifecycle sequence honours
            it; `false` opts back in. The app sends it straight after a self-registration and from account settings.
        time_zone (str | Unset): An IANA time zone (`Europe/London`) the dashboard shows dates in, or an empty string to
            follow the browser. Anything `zoneinfo` does not know is refused with 422.
        date_format (UpdateCurrentPrincipalBodyDateFormat | Unset): How the day, month and year are ordered when dates
            are shown: day-month-year, month-day-year, year-month-day, or empty to follow the language.
        device_id (str | Unset): The web console's random browser id, sent once when `signup_device_wanted` is `true`.
            Kept only as a keyed hash, to protect against abuse; ignored when it was not asked for, and never returned.
    """

    locale: str | Unset = UNSET
    currency: str | Unset = UNSET
    analytics_opted_out: bool | Unset = UNSET
    marketing_opt_out: bool | Unset = UNSET
    time_zone: str | Unset = UNSET
    date_format: UpdateCurrentPrincipalBodyDateFormat | Unset = UNSET
    device_id: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        locale = self.locale

        currency = self.currency

        analytics_opted_out = self.analytics_opted_out

        marketing_opt_out = self.marketing_opt_out

        time_zone = self.time_zone

        date_format: str | Unset = UNSET
        if not isinstance(self.date_format, Unset):
            date_format = self.date_format.value

        device_id = self.device_id

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if locale is not UNSET:
            field_dict["locale"] = locale
        if currency is not UNSET:
            field_dict["currency"] = currency
        if analytics_opted_out is not UNSET:
            field_dict["analytics_opted_out"] = analytics_opted_out
        if marketing_opt_out is not UNSET:
            field_dict["marketing_opt_out"] = marketing_opt_out
        if time_zone is not UNSET:
            field_dict["time_zone"] = time_zone
        if date_format is not UNSET:
            field_dict["date_format"] = date_format
        if device_id is not UNSET:
            field_dict["device_id"] = device_id

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        locale = d.pop("locale", UNSET)

        currency = d.pop("currency", UNSET)

        analytics_opted_out = d.pop("analytics_opted_out", UNSET)

        marketing_opt_out = d.pop("marketing_opt_out", UNSET)

        time_zone = d.pop("time_zone", UNSET)

        _date_format = d.pop("date_format", UNSET)
        date_format: UpdateCurrentPrincipalBodyDateFormat | Unset
        if isinstance(_date_format, Unset):
            date_format = UNSET
        else:
            date_format = UpdateCurrentPrincipalBodyDateFormat(_date_format)

        device_id = d.pop("device_id", UNSET)

        update_current_principal_body = cls(
            locale=locale,
            currency=currency,
            analytics_opted_out=analytics_opted_out,
            marketing_opt_out=marketing_opt_out,
            time_zone=time_zone,
            date_format=date_format,
            device_id=device_id,
        )

        update_current_principal_body.additional_properties = d
        return update_current_principal_body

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
