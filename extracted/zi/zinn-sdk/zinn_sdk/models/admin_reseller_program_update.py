from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

from ..models.admin_reseller_program_update_status import AdminResellerProgramUpdateStatus
from ..types import UNSET, Unset

T = TypeVar("T", bound="AdminResellerProgramUpdate")


@_attrs_define
class AdminResellerProgramUpdate:
    """
    Attributes:
        status (AdminResellerProgramUpdateStatus | Unset):
        billing_day (int | Unset):
        plugin_affiliates_enabled (bool | Unset): RESELLMKT1113 (owner 2026-11-13): staff switch for this reseller's
            Pro-plugin affiliate programmes. Off hides them; commission already earned is never clawed back.
        client_currencies (list[str] | Unset): Empty means the reseller offers every currency we can charge.
        client_default_currency (str | Unset):
        client_sell_in_currency (str | Unset):
        client_currency_switcher (bool | Unset):
        client_locales (list[str] | Unset): Empty means the reseller offers every language we ship.
        client_default_locale (str | Unset):
        client_language_switcher (bool | Unset):
    """

    status: AdminResellerProgramUpdateStatus | Unset = UNSET
    billing_day: int | Unset = UNSET
    plugin_affiliates_enabled: bool | Unset = UNSET
    client_currencies: list[str] | Unset = UNSET
    client_default_currency: str | Unset = UNSET
    client_sell_in_currency: str | Unset = UNSET
    client_currency_switcher: bool | Unset = UNSET
    client_locales: list[str] | Unset = UNSET
    client_default_locale: str | Unset = UNSET
    client_language_switcher: bool | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        status: str | Unset = UNSET
        if not isinstance(self.status, Unset):
            status = self.status.value

        billing_day = self.billing_day

        plugin_affiliates_enabled = self.plugin_affiliates_enabled

        client_currencies: list[str] | Unset = UNSET
        if not isinstance(self.client_currencies, Unset):
            client_currencies = self.client_currencies

        client_default_currency = self.client_default_currency

        client_sell_in_currency = self.client_sell_in_currency

        client_currency_switcher = self.client_currency_switcher

        client_locales: list[str] | Unset = UNSET
        if not isinstance(self.client_locales, Unset):
            client_locales = self.client_locales

        client_default_locale = self.client_default_locale

        client_language_switcher = self.client_language_switcher

        field_dict: dict[str, Any] = {}

        field_dict.update({})
        if status is not UNSET:
            field_dict["status"] = status
        if billing_day is not UNSET:
            field_dict["billing_day"] = billing_day
        if plugin_affiliates_enabled is not UNSET:
            field_dict["plugin_affiliates_enabled"] = plugin_affiliates_enabled
        if client_currencies is not UNSET:
            field_dict["client_currencies"] = client_currencies
        if client_default_currency is not UNSET:
            field_dict["client_default_currency"] = client_default_currency
        if client_sell_in_currency is not UNSET:
            field_dict["client_sell_in_currency"] = client_sell_in_currency
        if client_currency_switcher is not UNSET:
            field_dict["client_currency_switcher"] = client_currency_switcher
        if client_locales is not UNSET:
            field_dict["client_locales"] = client_locales
        if client_default_locale is not UNSET:
            field_dict["client_default_locale"] = client_default_locale
        if client_language_switcher is not UNSET:
            field_dict["client_language_switcher"] = client_language_switcher

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        _status = d.pop("status", UNSET)
        status: AdminResellerProgramUpdateStatus | Unset
        if isinstance(_status, Unset):
            status = UNSET
        else:
            status = AdminResellerProgramUpdateStatus(_status)

        billing_day = d.pop("billing_day", UNSET)

        plugin_affiliates_enabled = d.pop("plugin_affiliates_enabled", UNSET)

        client_currencies = cast(list[str], d.pop("client_currencies", UNSET))

        client_default_currency = d.pop("client_default_currency", UNSET)

        client_sell_in_currency = d.pop("client_sell_in_currency", UNSET)

        client_currency_switcher = d.pop("client_currency_switcher", UNSET)

        client_locales = cast(list[str], d.pop("client_locales", UNSET))

        client_default_locale = d.pop("client_default_locale", UNSET)

        client_language_switcher = d.pop("client_language_switcher", UNSET)

        admin_reseller_program_update = cls(
            status=status,
            billing_day=billing_day,
            plugin_affiliates_enabled=plugin_affiliates_enabled,
            client_currencies=client_currencies,
            client_default_currency=client_default_currency,
            client_sell_in_currency=client_sell_in_currency,
            client_currency_switcher=client_currency_switcher,
            client_locales=client_locales,
            client_default_locale=client_default_locale,
            client_language_switcher=client_language_switcher,
        )

        return admin_reseller_program_update
