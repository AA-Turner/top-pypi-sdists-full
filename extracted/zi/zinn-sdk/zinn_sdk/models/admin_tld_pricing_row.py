from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.tld_category import TldCategory
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.admin_tld_price_operation import AdminTldPriceOperation
    from ..models.admin_tld_sold import AdminTldSold


T = TypeVar("T", bound="AdminTldPricingRow")


@_attrs_define
class AdminTldPricingRow:
    """
    Attributes:
        tld (str):
        active (bool): Whether this TLD is sellable. **Derived, not edited**: it is true only when the registrar still
            lists the extension, register/renew/transfer are all priced, **and** staff have not suppressed it. An extension
            imported without a price is inactive on purpose — the customer price table drops a row it cannot fully quote, so
            an active-but-unpriced offer is one the table omits and search then 422s on. To take a TLD off the shelf use
            `PUT /v1/admin/domains/tld-offers/{tld}/suppression`; there is no way to write `active`, because one derived
            field with two writers is how the nightly sync and this screen come to disagree in silence.
        suppressed (bool): Whether staff have deliberately stopped selling this extension (#657). Read it beside
            `active`: an inactive TLD is either one the registrar dropped, one we have no price for, or this — three
            different things to do about it.
        suppressed_reason (str): Why staff suppressed it, for whoever asks next. Staff-only free text, empty while the
            extension is on sale, and never shown to a customer — the customer-visible consequence is simply that it is not
            for sale.
        is_premium (bool): Every name in this TLD is quoted live per name; there is no base price.
        category (TldCategory): The registry family a TLD belongs to. Its job is **bulk pricing** (a markup per family,
            overridden per TLD); it is also the axis the staff catalogue groups by.

            `premium` is deliberately not a member: `is_premium` already says a TLD is quoted live per name, and modelling
            that twice would make a row that contradicts itself expressible.
        currency (str): ISO 4217 currency code (money is minor units + this code — CLAUDE.md §2.8). Example: USD.
        minor_exponent (int):
        operations (list[AdminTldPriceOperation]):
        popularity (int | Unset): Ranking for "show the popular ones first"; higher is more popular, `0` is unranked. An
            ordering key, never a claim — the "we sell N extensions" line is counted from the catalogue, not from this.
        privacy_supported (bool | Unset):
        restore_supported (bool | Unset):
        registrar_driver (str | Unset):
        min_years (int | Unset):
        max_years (int | Unset):
        eligible_countries (list[str] | Unset): ISO-3166 alpha-2 countries a registrant must be in; empty means anyone,
            anywhere. Registry eligibility is not cosmetic: `.eu` needs an EU-resident registrant and `.de` a German admin
            contact, and a checkout that ignores it sells a name the registry rejects *after the money has moved*.
        requires_local_presence (bool | Unset): Whether the registry demands a local presence/trustee beyond a contact
            address. Separate from `eligible_countries` because the remedy differs — a country restriction refuses the sale,
            a local-presence rule means buying a trustee.
        last_synced_at (datetime.datetime | None | Unset): When the catalogue sync last saw this TLD in the registrar's
            feed; `null` for a hand-seeded row the sync has never confirmed. It is how an operator tells "deactivated last
            night" from "never synced at all".
        sold (AdminTldSold | None | Unset): Realised trade, or **null** when the TLD has never sold — which is not the
            same fact as "sold at no margin".
    """

    tld: str
    active: bool
    suppressed: bool
    suppressed_reason: str
    is_premium: bool
    category: TldCategory
    currency: str
    minor_exponent: int
    operations: list[AdminTldPriceOperation]
    popularity: int | Unset = UNSET
    privacy_supported: bool | Unset = UNSET
    restore_supported: bool | Unset = UNSET
    registrar_driver: str | Unset = UNSET
    min_years: int | Unset = UNSET
    max_years: int | Unset = UNSET
    eligible_countries: list[str] | Unset = UNSET
    requires_local_presence: bool | Unset = UNSET
    last_synced_at: datetime.datetime | None | Unset = UNSET
    sold: AdminTldSold | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.admin_tld_sold import AdminTldSold  # noqa: PLC0415

        tld = self.tld

        active = self.active

        suppressed = self.suppressed

        suppressed_reason = self.suppressed_reason

        is_premium = self.is_premium

        category = self.category.value

        currency = self.currency

        minor_exponent = self.minor_exponent

        operations = []
        for operations_item_data in self.operations:
            operations_item = operations_item_data.to_dict()
            operations.append(operations_item)

        popularity = self.popularity

        privacy_supported = self.privacy_supported

        restore_supported = self.restore_supported

        registrar_driver = self.registrar_driver

        min_years = self.min_years

        max_years = self.max_years

        eligible_countries: list[str] | Unset = UNSET
        if not isinstance(self.eligible_countries, Unset):
            eligible_countries = self.eligible_countries

        requires_local_presence = self.requires_local_presence

        last_synced_at: None | str | Unset
        if isinstance(self.last_synced_at, Unset):
            last_synced_at = UNSET
        elif isinstance(self.last_synced_at, datetime.datetime):
            last_synced_at = self.last_synced_at.isoformat()
        else:
            last_synced_at = self.last_synced_at

        sold: dict[str, Any] | None | Unset
        if isinstance(self.sold, Unset):
            sold = UNSET
        elif isinstance(self.sold, AdminTldSold):
            sold = self.sold.to_dict()
        else:
            sold = self.sold

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "tld": tld,
                "active": active,
                "suppressed": suppressed,
                "suppressed_reason": suppressed_reason,
                "is_premium": is_premium,
                "category": category,
                "currency": currency,
                "minor_exponent": minor_exponent,
                "operations": operations,
            }
        )
        if popularity is not UNSET:
            field_dict["popularity"] = popularity
        if privacy_supported is not UNSET:
            field_dict["privacy_supported"] = privacy_supported
        if restore_supported is not UNSET:
            field_dict["restore_supported"] = restore_supported
        if registrar_driver is not UNSET:
            field_dict["registrar_driver"] = registrar_driver
        if min_years is not UNSET:
            field_dict["min_years"] = min_years
        if max_years is not UNSET:
            field_dict["max_years"] = max_years
        if eligible_countries is not UNSET:
            field_dict["eligible_countries"] = eligible_countries
        if requires_local_presence is not UNSET:
            field_dict["requires_local_presence"] = requires_local_presence
        if last_synced_at is not UNSET:
            field_dict["last_synced_at"] = last_synced_at
        if sold is not UNSET:
            field_dict["sold"] = sold

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_tld_price_operation import AdminTldPriceOperation  # noqa: PLC0415
        from ..models.admin_tld_sold import AdminTldSold  # noqa: PLC0415

        d = dict(src_dict)
        tld = d.pop("tld")

        active = d.pop("active")

        suppressed = d.pop("suppressed")

        suppressed_reason = d.pop("suppressed_reason")

        is_premium = d.pop("is_premium")

        category = TldCategory(d.pop("category"))

        currency = d.pop("currency")

        minor_exponent = d.pop("minor_exponent")

        operations = []
        _operations = d.pop("operations")
        for operations_item_data in _operations:
            operations_item = AdminTldPriceOperation.from_dict(operations_item_data)

            operations.append(operations_item)

        popularity = d.pop("popularity", UNSET)

        privacy_supported = d.pop("privacy_supported", UNSET)

        restore_supported = d.pop("restore_supported", UNSET)

        registrar_driver = d.pop("registrar_driver", UNSET)

        min_years = d.pop("min_years", UNSET)

        max_years = d.pop("max_years", UNSET)

        eligible_countries = cast(list[str], d.pop("eligible_countries", UNSET))

        requires_local_presence = d.pop("requires_local_presence", UNSET)

        def _parse_last_synced_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_synced_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_synced_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        last_synced_at = _parse_last_synced_at(d.pop("last_synced_at", UNSET))

        def _parse_sold(data: object) -> AdminTldSold | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                sold_type_0 = AdminTldSold.from_dict(data)

                return sold_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AdminTldSold | None | Unset, data)

        sold = _parse_sold(d.pop("sold", UNSET))

        admin_tld_pricing_row = cls(
            tld=tld,
            active=active,
            suppressed=suppressed,
            suppressed_reason=suppressed_reason,
            is_premium=is_premium,
            category=category,
            currency=currency,
            minor_exponent=minor_exponent,
            operations=operations,
            popularity=popularity,
            privacy_supported=privacy_supported,
            restore_supported=restore_supported,
            registrar_driver=registrar_driver,
            min_years=min_years,
            max_years=max_years,
            eligible_countries=eligible_countries,
            requires_local_presence=requires_local_presence,
            last_synced_at=last_synced_at,
            sold=sold,
        )

        admin_tld_pricing_row.additional_properties = d
        return admin_tld_pricing_row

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
