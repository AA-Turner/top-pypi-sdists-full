from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.user_date_format import UserDateFormat
from ..types import UNSET, Unset

T = TypeVar("T", bound="User")


@_attrs_define
class User:
    """
    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time. Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        email (str):  Example: neil@example.com.
        locale (str): BCP-47 / ISO locale code from the language registry. Example: en.
        name (str | Unset):  Example: Neil Lock.
        locale_is_confirmed (bool | Unset): Whether this language was CHOSEN or merely defaulted. `false` means nobody
            has ever picked one for this person, so English is a guess rather than a preference. The admin console shows it
            to staff because comms triggered from there go out in the customer's language, and it is what lets the dashboard
            decide whether the server's value should override the browser's.

            `AdminPerson` inherits this field — it is `allOf` this schema.
        currency (str | Unset): The ISO-4217 code this person browses in, or `""` when they have never chosen one.

            Blank is a real value and clients MUST handle it. It means "fall through to the geo/locale inference", which is
            what every signed-in visitor gets until they touch the switcher. Reporting the base currency here instead would
            be indistinguishable from a deliberate USD, would make the inference unreachable, and would pin every new
            customer to dollars for ever. Example: GBP.
        currency_is_confirmed (bool | Unset): Whether that currency was CHOSEN or merely inferred — the same distinction
            `locale_is_confirmed` draws, and needed for the same reason. The geo/locale chain re-runs on every request, so
            without this a client cannot tell a deliberate USD (picked by someone sitting in Berlin) from an inferred one,
            and one of the two always loses.
        time_zone (str | Unset): IANA time zone this person reads dates in, or empty to follow the browser.
        date_format (UserDateFormat | Unset): Date order, or empty to follow the language.
        analytics_opted_out (bool | Unset): Whether this person has asked NOT to have their use of the app measured.

            ⚖️ Owner ruling 2026-08-24: product analytics inside the signed-in app runs on legitimate interest, disclosed in
            the privacy notice, with a real switch in account settings — not behind a cookie banner. Default `false`.

            ⛔ Served here and not merely accepted on `PATCH`, because the settings screen has to render the switch in its
            CURRENT position. A write-only preference renders as "off" on every page load, so someone who opted out sees
            their choice survive until the next refresh and then reasonably concludes it did not save.

            ⛔ Optional here, exactly like `locale_is_confirmed` and `currency_is_confirmed` beside it — the engine always
            emits all three, but a client must treat an absent value as `false` rather than as an error. A `default:` on
            this property makes the generated TypeScript mark it REQUIRED, which is stricter than its two identical siblings
            and breaks every existing fixture for a distinction the wire does not actually draw.
        marketing_opt_out (bool | Unset): Whether this person has opted out of marketing e-mail ("Don't email me offers
            and tips") from the organisations they belong to. Served so the settings switch renders in its current position.
            Default `false` (we may e-mail — owner ruling 2026-08-26, opt-out / soft opt-in).
    """

    id: UUID
    email: str
    locale: str
    name: str | Unset = UNSET
    locale_is_confirmed: bool | Unset = UNSET
    currency: str | Unset = UNSET
    currency_is_confirmed: bool | Unset = UNSET
    time_zone: str | Unset = UNSET
    date_format: UserDateFormat | Unset = UNSET
    analytics_opted_out: bool | Unset = UNSET
    marketing_opt_out: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        email = self.email

        locale = self.locale

        name = self.name

        locale_is_confirmed = self.locale_is_confirmed

        currency = self.currency

        currency_is_confirmed = self.currency_is_confirmed

        time_zone = self.time_zone

        date_format: str | Unset = UNSET
        if not isinstance(self.date_format, Unset):
            date_format = self.date_format.value

        analytics_opted_out = self.analytics_opted_out

        marketing_opt_out = self.marketing_opt_out

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "email": email,
                "locale": locale,
            }
        )
        if name is not UNSET:
            field_dict["name"] = name
        if locale_is_confirmed is not UNSET:
            field_dict["locale_is_confirmed"] = locale_is_confirmed
        if currency is not UNSET:
            field_dict["currency"] = currency
        if currency_is_confirmed is not UNSET:
            field_dict["currency_is_confirmed"] = currency_is_confirmed
        if time_zone is not UNSET:
            field_dict["time_zone"] = time_zone
        if date_format is not UNSET:
            field_dict["date_format"] = date_format
        if analytics_opted_out is not UNSET:
            field_dict["analytics_opted_out"] = analytics_opted_out
        if marketing_opt_out is not UNSET:
            field_dict["marketing_opt_out"] = marketing_opt_out

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        email = d.pop("email")

        locale = d.pop("locale")

        name = d.pop("name", UNSET)

        locale_is_confirmed = d.pop("locale_is_confirmed", UNSET)

        currency = d.pop("currency", UNSET)

        currency_is_confirmed = d.pop("currency_is_confirmed", UNSET)

        time_zone = d.pop("time_zone", UNSET)

        _date_format = d.pop("date_format", UNSET)
        date_format: UserDateFormat | Unset
        if isinstance(_date_format, Unset):
            date_format = UNSET
        else:
            date_format = UserDateFormat(_date_format)

        analytics_opted_out = d.pop("analytics_opted_out", UNSET)

        marketing_opt_out = d.pop("marketing_opt_out", UNSET)

        user = cls(
            id=id,
            email=email,
            locale=locale,
            name=name,
            locale_is_confirmed=locale_is_confirmed,
            currency=currency,
            currency_is_confirmed=currency_is_confirmed,
            time_zone=time_zone,
            date_format=date_format,
            analytics_opted_out=analytics_opted_out,
            marketing_opt_out=marketing_opt_out,
        )

        user.additional_properties = d
        return user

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
