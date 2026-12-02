from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="SessionOffering")


@_attrs_define
class SessionOffering:
    """
    Attributes:
        currencies (list[str]): The currencies this viewer may be quoted in. Never empty.
        default_currency (str): Always a member of `currencies`.
        currency_switcher (bool): `false` means render no currency control at all — not a disabled one.
        locales (list[str]): The languages this viewer may read the panel in. Never empty.
        default_locale (str): Always a member of `locales`.
        language_switcher (bool): `false` means render no language control at all.
        restricted (bool): A reseller stands between this viewer and Zinn®. Explicit rather than inferred: a reseller
            who has narrowed nothing returns identical lists to no reseller at all.
    """

    currencies: list[str]
    default_currency: str
    currency_switcher: bool
    locales: list[str]
    default_locale: str
    language_switcher: bool
    restricted: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        currencies = self.currencies

        default_currency = self.default_currency

        currency_switcher = self.currency_switcher

        locales = self.locales

        default_locale = self.default_locale

        language_switcher = self.language_switcher

        restricted = self.restricted

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "currencies": currencies,
                "default_currency": default_currency,
                "currency_switcher": currency_switcher,
                "locales": locales,
                "default_locale": default_locale,
                "language_switcher": language_switcher,
                "restricted": restricted,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        currencies = cast(list[str], d.pop("currencies"))

        default_currency = d.pop("default_currency")

        currency_switcher = d.pop("currency_switcher")

        locales = cast(list[str], d.pop("locales"))

        default_locale = d.pop("default_locale")

        language_switcher = d.pop("language_switcher")

        restricted = d.pop("restricted")

        session_offering = cls(
            currencies=currencies,
            default_currency=default_currency,
            currency_switcher=currency_switcher,
            locales=locales,
            default_locale=default_locale,
            language_switcher=language_switcher,
            restricted=restricted,
        )

        session_offering.additional_properties = d
        return session_offering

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
