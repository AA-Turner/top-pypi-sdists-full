from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.marketplace_billing_mode import MarketplaceBillingMode
from ..models.tax_service_type import TaxServiceType
from ..types import UNSET, Unset

T = TypeVar("T", bound="MarketplaceListingTypeCreate")


@_attrs_define
class MarketplaceListingTypeCreate:
    """
    Attributes:
        key (str):  Example: guest_post.
        name (str):  Example: Guest post.
        tax_service_type (TaxServiceType): What kind of supply a listing type is, for VAT (docs/78 §4.1, §13.1). ⛔ A
            property of the **type**, never of an individual listing — a vendor must not be able to pick their own VAT
            treatment. `electronically_supplied` items ride the OSS return at the buyer's rate; `general_service` items are
            UK-scope. `advertising_service` (owner ruling 2026-11-27: guest posts, niche edits, link packages) is UK-scope
            for a UK buyer and outside the scope of UK VAT for a consumer who belongs outside the UK (VATA 1994 Sch 4A para
            16); its invoice line reads "Advertising service: …" in every locale.

            Defined once here and shared with #1480's catalogue/order-line classification, so the column is not declared
            twice with two spellings.
        requires_delivery (bool | Unset):
        auto_accept_days (int | None | Unset): Omit for 5 days; send `null` to disable. `0` is refused (docs/83 §4.5).
            Example: 5.
        billing_modes (list[MarketplaceBillingMode] | Unset): Which billing modes a seller may choose from on this
            type's packages (docs/82 §2a). Some things genuinely cannot recur — a domain sale — so the type is where "no
            subscriptions here" is said.

            A type with `auto_accept_days: null` may NOT permit `subscription` (docs/82 §10c #5): acceptance is required
            every period, so a period with no timer to fall back on strands the seller's money for ever the first month a
            happy buyer stops clicking. The write path refuses that pair — including when it is `auto_accept_days` that
            moved rather than this list.
        first_party_only (bool | Unset):
    """

    key: str
    name: str
    tax_service_type: TaxServiceType
    requires_delivery: bool | Unset = UNSET
    auto_accept_days: int | None | Unset = UNSET
    billing_modes: list[MarketplaceBillingMode] | Unset = UNSET
    first_party_only: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        key = self.key

        name = self.name

        tax_service_type = self.tax_service_type.value

        requires_delivery = self.requires_delivery

        auto_accept_days: int | None | Unset
        if isinstance(self.auto_accept_days, Unset):
            auto_accept_days = UNSET
        else:
            auto_accept_days = self.auto_accept_days

        billing_modes: list[str] | Unset = UNSET
        if not isinstance(self.billing_modes, Unset):
            billing_modes = []
            for billing_modes_item_data in self.billing_modes:
                billing_modes_item = billing_modes_item_data.value
                billing_modes.append(billing_modes_item)

        first_party_only = self.first_party_only

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "key": key,
                "name": name,
                "tax_service_type": tax_service_type,
            }
        )
        if requires_delivery is not UNSET:
            field_dict["requires_delivery"] = requires_delivery
        if auto_accept_days is not UNSET:
            field_dict["auto_accept_days"] = auto_accept_days
        if billing_modes is not UNSET:
            field_dict["billing_modes"] = billing_modes
        if first_party_only is not UNSET:
            field_dict["first_party_only"] = first_party_only

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        key = d.pop("key")

        name = d.pop("name")

        tax_service_type = TaxServiceType(d.pop("tax_service_type"))

        requires_delivery = d.pop("requires_delivery", UNSET)

        def _parse_auto_accept_days(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        auto_accept_days = _parse_auto_accept_days(d.pop("auto_accept_days", UNSET))

        _billing_modes = d.pop("billing_modes", UNSET)
        billing_modes: list[MarketplaceBillingMode] | Unset = UNSET
        if _billing_modes is not UNSET:
            billing_modes = []
            for billing_modes_item_data in _billing_modes:
                billing_modes_item = MarketplaceBillingMode(billing_modes_item_data)

                billing_modes.append(billing_modes_item)

        first_party_only = d.pop("first_party_only", UNSET)

        marketplace_listing_type_create = cls(
            key=key,
            name=name,
            tax_service_type=tax_service_type,
            requires_delivery=requires_delivery,
            auto_accept_days=auto_accept_days,
            billing_modes=billing_modes,
            first_party_only=first_party_only,
        )

        marketplace_listing_type_create.additional_properties = d
        return marketplace_listing_type_create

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
