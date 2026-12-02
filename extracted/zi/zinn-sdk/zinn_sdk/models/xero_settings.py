from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.xero_settings_clearing_account_ids import XeroSettingsClearingAccountIds
    from ..models.xero_settings_suggested_vat_registered_map import XeroSettingsSuggestedVatRegisteredMap
    from ..models.xero_settings_tax_rate_map import XeroSettingsTaxRateMap


T = TypeVar("T", bound="XeroSettings")


@_attrs_define
class XeroSettings:
    """docs/76 §3.3 — the account codes and tax-rate mapping used by the Xero export.

    Attributes:
        revenue_account_code (str): Nominal code every sales line posts to. `200` (Sales) in the live Xero.
        fee_account_code (str): Where gateway fees post. `404` (Bank Fees) — an **expense**, which is why fees can never
            be a sales-invoice line.
        tax_rate_map (XeroSettingsTaxRateMap): Tax treatment → Xero tax rate name. Seeded to `No VAT` throughout;
            editing this is what turns VAT on. Example: {'standard': 'No VAT', 'zero_rated': 'No VAT'}.
        crypto_variance_account_code (str): Where a crypto **settlement variance** posts — the fiat value at the tax
            point less what actually settled (docs/313). ⚖️ **Empty means "the same account as fees"**, which is the owner's
            own answer of 2026-08-30 (*"we already have them set up in our export … send to same one"*) and is the
            configured state today — not an unset field. Set it to split crypto variance into its own nominal account.
        resolved_crypto_variance_account_code (str): ⛔ **Where the lines will ACTUALLY post** — the field above, or
            `fee_account_code` when it is empty. Read-only, and returned beside the raw value rather than instead of it: a
            screen showing only the raw value renders an empty box beside a live export posting to `404`, and one showing
            only this cannot tell an operator whether that is a deliberate override or the default following along behind
            them.
        clearing_account_ids (XeroSettingsClearingAccountIds): `RAIL:CURRENCY` → the Xero **AccountID** each rail's
            money is paid into when a finalised period is settled (docs/311). ⛔ An AccountID, never a name: three apps post
            into one Xero organisation, and a name pick put another app's crypto into V2's account (ZH-4323). An absent key
            means that rail+currency is not settled by code; a configured id that is missing, archived or in another
            currency refuses that payment. ⛔ Crypto is settled in USD only: a `NOWPAYMENTS:<non-USD>` key is refused with
            422 `refusal.accounting.cryptoClearingUsdOnly` and nothing is saved. Example: {'NOWPAYMENTS:USD':
            '96ade7e4-bb78-4fb7-8996-4f915bd9661f'}.
        app_tracking_category_id (str): The Xero `TrackingCategoryID` that tags every posted line with the app it came
            from (the `App` category). Matched by id, so a category with the same name is never adopted. Empty, with
            `app_tracking_option` empty, means no app tag.
        app_tracking_option (str): The option set on every line in that category (`V2`).
        paypal_usd_from (datetime.date | None): DAY-0308 (docs/311 §21): D, the first UTC day whose daily PayPal USD
            document is paid from its clearing account (`clearing_account_ids["PAYPAL:USD"]`). A day before D was matched by
            hand and is never paid by code. `null` means the route pays nothing. Never before `2026-11-01` (the hard floor;
            no PayPal USD document dated before it is ever paid by code, daily or monthly).
        suggested_vat_registered_map (XeroSettingsSuggestedVatRegisteredMap | Unset): Read-only guidance, not a setting:
            the Xero rate names to use once registered, so the operator editing the map is not guessing. `outside_scope`
            stays `No VAT` — it is not zero-rated, and coding it so would put it in the return's turnover boxes.
    """

    revenue_account_code: str
    fee_account_code: str
    tax_rate_map: XeroSettingsTaxRateMap
    crypto_variance_account_code: str
    resolved_crypto_variance_account_code: str
    clearing_account_ids: XeroSettingsClearingAccountIds
    app_tracking_category_id: str
    app_tracking_option: str
    paypal_usd_from: datetime.date | None
    suggested_vat_registered_map: XeroSettingsSuggestedVatRegisteredMap | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        revenue_account_code = self.revenue_account_code

        fee_account_code = self.fee_account_code

        tax_rate_map = self.tax_rate_map.to_dict()

        crypto_variance_account_code = self.crypto_variance_account_code

        resolved_crypto_variance_account_code = self.resolved_crypto_variance_account_code

        clearing_account_ids = self.clearing_account_ids.to_dict()

        app_tracking_category_id = self.app_tracking_category_id

        app_tracking_option = self.app_tracking_option

        paypal_usd_from: None | str
        if isinstance(self.paypal_usd_from, datetime.date):
            paypal_usd_from = self.paypal_usd_from.isoformat()
        else:
            paypal_usd_from = self.paypal_usd_from

        suggested_vat_registered_map: dict[str, Any] | Unset = UNSET
        if not isinstance(self.suggested_vat_registered_map, Unset):
            suggested_vat_registered_map = self.suggested_vat_registered_map.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "revenue_account_code": revenue_account_code,
                "fee_account_code": fee_account_code,
                "tax_rate_map": tax_rate_map,
                "crypto_variance_account_code": crypto_variance_account_code,
                "resolved_crypto_variance_account_code": resolved_crypto_variance_account_code,
                "clearing_account_ids": clearing_account_ids,
                "app_tracking_category_id": app_tracking_category_id,
                "app_tracking_option": app_tracking_option,
                "paypal_usd_from": paypal_usd_from,
            }
        )
        if suggested_vat_registered_map is not UNSET:
            field_dict["suggested_vat_registered_map"] = suggested_vat_registered_map

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.xero_settings_clearing_account_ids import XeroSettingsClearingAccountIds  # noqa: PLC0415
        from ..models.xero_settings_suggested_vat_registered_map import XeroSettingsSuggestedVatRegisteredMap  # noqa: PLC0415
        from ..models.xero_settings_tax_rate_map import XeroSettingsTaxRateMap  # noqa: PLC0415

        d = dict(src_dict)
        revenue_account_code = d.pop("revenue_account_code")

        fee_account_code = d.pop("fee_account_code")

        tax_rate_map = XeroSettingsTaxRateMap.from_dict(d.pop("tax_rate_map"))

        crypto_variance_account_code = d.pop("crypto_variance_account_code")

        resolved_crypto_variance_account_code = d.pop("resolved_crypto_variance_account_code")

        clearing_account_ids = XeroSettingsClearingAccountIds.from_dict(d.pop("clearing_account_ids"))

        app_tracking_category_id = d.pop("app_tracking_category_id")

        app_tracking_option = d.pop("app_tracking_option")

        def _parse_paypal_usd_from(data: object) -> datetime.date | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                paypal_usd_from_type_0 = datetime.date.fromisoformat(data)

                return paypal_usd_from_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.date | None, data)

        paypal_usd_from = _parse_paypal_usd_from(d.pop("paypal_usd_from"))

        _suggested_vat_registered_map = d.pop("suggested_vat_registered_map", UNSET)
        suggested_vat_registered_map: XeroSettingsSuggestedVatRegisteredMap | Unset
        if isinstance(_suggested_vat_registered_map, Unset):
            suggested_vat_registered_map = UNSET
        else:
            suggested_vat_registered_map = XeroSettingsSuggestedVatRegisteredMap.from_dict(
                _suggested_vat_registered_map
            )

        xero_settings = cls(
            revenue_account_code=revenue_account_code,
            fee_account_code=fee_account_code,
            tax_rate_map=tax_rate_map,
            crypto_variance_account_code=crypto_variance_account_code,
            resolved_crypto_variance_account_code=resolved_crypto_variance_account_code,
            clearing_account_ids=clearing_account_ids,
            app_tracking_category_id=app_tracking_category_id,
            app_tracking_option=app_tracking_option,
            paypal_usd_from=paypal_usd_from,
            suggested_vat_registered_map=suggested_vat_registered_map,
        )

        xero_settings.additional_properties = d
        return xero_settings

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
