from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.xero_settings_update_clearing_account_ids import XeroSettingsUpdateClearingAccountIds
    from ..models.xero_settings_update_tax_rate_map import XeroSettingsUpdateTaxRateMap


T = TypeVar("T", bound="XeroSettingsUpdate")


@_attrs_define
class XeroSettingsUpdate:
    """Partial update. Omitted fields are unchanged.

    Attributes:
        revenue_account_code (str | Unset):
        fee_account_code (str | Unset):
        tax_rate_map (XeroSettingsUpdateTaxRateMap | Unset):
        crypto_variance_account_code (str | Unset): ⭐ An empty string is a real edit, not a no-op: it clears an override
            and returns the variance to following `fee_account_code`.
        clearing_account_ids (XeroSettingsUpdateClearingAccountIds | Unset): Replaces the whole map. Keys are normalised
            to `RAIL:CURRENCY` (upper case); a value that is not an AccountID (UUID), or a key without a rail and an ISO
            4217 code, is refused with 422 and nothing changes.
        app_tracking_category_id (str | Unset): A `TrackingCategoryID` (UUID). Set with `app_tracking_option`, or both
            empty.
        app_tracking_option (str | Unset):
        paypal_usd_from (datetime.date | None | Unset): D for the PayPal USD clearing route (`YYYY-MM-DD`, or `null` to
            pay nothing). A date before `2026-11-01` is always refused with 422
            `refusal.accounting.paypalUsdFromBeforeFloor` (first set or change, with or without `confirm_backdate`): nothing
            dated before that day is ever paid from the clearing. Setting it the first time, moving it later or clearing it
            is allowed. Moving it EARLIER makes every day in between payable on the next run that covers it, so it is
            refused with 422 `refusal.accounting.paypalUsdFromBackdate` unless `confirm_backdate` is `true`; a confirmed
            backdate is audit-logged with the old and the new date.
        confirm_backdate (bool | Unset): Required as `true` to move `paypal_usd_from` earlier. Ignored otherwise. Never
            stored.
    """

    revenue_account_code: str | Unset = UNSET
    fee_account_code: str | Unset = UNSET
    tax_rate_map: XeroSettingsUpdateTaxRateMap | Unset = UNSET
    crypto_variance_account_code: str | Unset = UNSET
    clearing_account_ids: XeroSettingsUpdateClearingAccountIds | Unset = UNSET
    app_tracking_category_id: str | Unset = UNSET
    app_tracking_option: str | Unset = UNSET
    paypal_usd_from: datetime.date | None | Unset = UNSET
    confirm_backdate: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        revenue_account_code = self.revenue_account_code

        fee_account_code = self.fee_account_code

        tax_rate_map: dict[str, Any] | Unset = UNSET
        if not isinstance(self.tax_rate_map, Unset):
            tax_rate_map = self.tax_rate_map.to_dict()

        crypto_variance_account_code = self.crypto_variance_account_code

        clearing_account_ids: dict[str, Any] | Unset = UNSET
        if not isinstance(self.clearing_account_ids, Unset):
            clearing_account_ids = self.clearing_account_ids.to_dict()

        app_tracking_category_id = self.app_tracking_category_id

        app_tracking_option = self.app_tracking_option

        paypal_usd_from: None | str | Unset
        if isinstance(self.paypal_usd_from, Unset):
            paypal_usd_from = UNSET
        elif isinstance(self.paypal_usd_from, datetime.date):
            paypal_usd_from = self.paypal_usd_from.isoformat()
        else:
            paypal_usd_from = self.paypal_usd_from

        confirm_backdate = self.confirm_backdate

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if revenue_account_code is not UNSET:
            field_dict["revenue_account_code"] = revenue_account_code
        if fee_account_code is not UNSET:
            field_dict["fee_account_code"] = fee_account_code
        if tax_rate_map is not UNSET:
            field_dict["tax_rate_map"] = tax_rate_map
        if crypto_variance_account_code is not UNSET:
            field_dict["crypto_variance_account_code"] = crypto_variance_account_code
        if clearing_account_ids is not UNSET:
            field_dict["clearing_account_ids"] = clearing_account_ids
        if app_tracking_category_id is not UNSET:
            field_dict["app_tracking_category_id"] = app_tracking_category_id
        if app_tracking_option is not UNSET:
            field_dict["app_tracking_option"] = app_tracking_option
        if paypal_usd_from is not UNSET:
            field_dict["paypal_usd_from"] = paypal_usd_from
        if confirm_backdate is not UNSET:
            field_dict["confirm_backdate"] = confirm_backdate

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.xero_settings_update_clearing_account_ids import XeroSettingsUpdateClearingAccountIds  # noqa: PLC0415
        from ..models.xero_settings_update_tax_rate_map import XeroSettingsUpdateTaxRateMap  # noqa: PLC0415

        d = dict(src_dict)
        revenue_account_code = d.pop("revenue_account_code", UNSET)

        fee_account_code = d.pop("fee_account_code", UNSET)

        _tax_rate_map = d.pop("tax_rate_map", UNSET)
        tax_rate_map: XeroSettingsUpdateTaxRateMap | Unset
        if isinstance(_tax_rate_map, Unset):
            tax_rate_map = UNSET
        else:
            tax_rate_map = XeroSettingsUpdateTaxRateMap.from_dict(_tax_rate_map)

        crypto_variance_account_code = d.pop("crypto_variance_account_code", UNSET)

        _clearing_account_ids = d.pop("clearing_account_ids", UNSET)
        clearing_account_ids: XeroSettingsUpdateClearingAccountIds | Unset
        if isinstance(_clearing_account_ids, Unset):
            clearing_account_ids = UNSET
        else:
            clearing_account_ids = XeroSettingsUpdateClearingAccountIds.from_dict(_clearing_account_ids)

        app_tracking_category_id = d.pop("app_tracking_category_id", UNSET)

        app_tracking_option = d.pop("app_tracking_option", UNSET)

        def _parse_paypal_usd_from(data: object) -> datetime.date | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                paypal_usd_from_type_0 = datetime.date.fromisoformat(data)

                return paypal_usd_from_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.date | None | Unset, data)

        paypal_usd_from = _parse_paypal_usd_from(d.pop("paypal_usd_from", UNSET))

        confirm_backdate = d.pop("confirm_backdate", UNSET)

        xero_settings_update = cls(
            revenue_account_code=revenue_account_code,
            fee_account_code=fee_account_code,
            tax_rate_map=tax_rate_map,
            crypto_variance_account_code=crypto_variance_account_code,
            clearing_account_ids=clearing_account_ids,
            app_tracking_category_id=app_tracking_category_id,
            app_tracking_option=app_tracking_option,
            paypal_usd_from=paypal_usd_from,
            confirm_backdate=confirm_backdate,
        )

        xero_settings_update.additional_properties = d
        return xero_settings_update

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
