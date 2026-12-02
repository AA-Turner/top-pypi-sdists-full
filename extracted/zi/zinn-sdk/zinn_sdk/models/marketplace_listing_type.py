from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.marketplace_billing_mode import MarketplaceBillingMode
from ..models.tax_service_type import TaxServiceType
from ..types import UNSET, Unset

T = TypeVar("T", bound="MarketplaceListingType")


@_attrs_define
class MarketplaceListingType:
    """A kind of thing that can be sold, as data (docs/78 §4.1).

    Attributes:
        id (UUID):
        key (str): Stable identity, e.g. `guest_post`. ⛔ **Permanent** — every listing's stored field values and every
            commission rate scoped to the type are keyed on it. Example: guest_post.
        name (str):
        tax_service_type (TaxServiceType): What kind of supply a listing type is, for VAT (docs/78 §4.1, §13.1). ⛔ A
            property of the **type**, never of an individual listing — a vendor must not be able to pick their own VAT
            treatment. `electronically_supplied` items ride the OSS return at the buyer's rate; `general_service` items are
            UK-scope. `advertising_service` (owner ruling 2026-11-27: guest posts, niche edits, link packages) is UK-scope
            for a UK buyer and outside the scope of UK VAT for a consumer who belongs outside the UK (VATA 1994 Sch 4A para
            16); its invoice line reads "Advertising service: …" in every locale.

            Defined once here and shared with #1480's catalogue/order-line classification, so the column is not declared
            twice with two spellings.
        requires_delivery (bool): True for services (delivery + acceptance); false for an instant download.
        auto_accept_days (int | None): The fallback behind the explicit Accept button. Default **5** (owner ruling
            2026-08-05, docs/82 §3). A revision request pauses the clock and redelivery restarts it.

            ⛔⛔ **`null` means no auto-accept at all, and is not the same as 0.** docs/83 §4.5: a 5-day clock is right for a
            service and dangerous for a $10,000 website — a registrar transfer alone takes 5-7 days. Asset types disable it
            and release on the handover checklist instead. `0` is **refused**, because it would read as *accept
            immediately*. Example: 5.
        field_count (int): How many fields the vendor form asks for. The schema editor lands in M2.
        schema_version (int): Stamped onto a listing when it is authored, so tightening the schema cannot retroactively
            invalidate listings written under the old one.
        first_party_only (bool):
        archived (bool): Hidden from the picker while existing listings and their public URLs stay intact. Types are
            archived, never deleted — a dead URL costs rankings.
        auto_publish (bool | Unset): s1006 (owner D56). When on (the default), a listing goes live by itself if the
            seller is KYC-verified and the content-policy scan finds nothing; staff are e-mailed the link and can take it
            down. Both the seller's and the listing type's switch must be on.
        billing_modes (list[MarketplaceBillingMode] | Unset): Which billing modes a seller may choose from on this
            type's packages (docs/82 §2a). Some things genuinely cannot recur — a domain sale — so the type is where "no
            subscriptions here" is said.

            A type with `auto_accept_days: null` may NOT permit `subscription` (docs/82 §10c #5): acceptance is required
            every period, so a period with no timer to fall back on strands the seller's money for ever the first month a
            happy buyer stops clicking. The write path refuses that pair — including when it is `auto_accept_days` that
            moved rather than this list.
    """

    id: UUID
    key: str
    name: str
    tax_service_type: TaxServiceType
    requires_delivery: bool
    auto_accept_days: int | None
    field_count: int
    schema_version: int
    first_party_only: bool
    archived: bool
    auto_publish: bool | Unset = UNSET
    billing_modes: list[MarketplaceBillingMode] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        key = self.key

        name = self.name

        tax_service_type = self.tax_service_type.value

        requires_delivery = self.requires_delivery

        auto_accept_days: int | None
        auto_accept_days = self.auto_accept_days

        field_count = self.field_count

        schema_version = self.schema_version

        first_party_only = self.first_party_only

        archived = self.archived

        auto_publish = self.auto_publish

        billing_modes: list[str] | Unset = UNSET
        if not isinstance(self.billing_modes, Unset):
            billing_modes = []
            for billing_modes_item_data in self.billing_modes:
                billing_modes_item = billing_modes_item_data.value
                billing_modes.append(billing_modes_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "key": key,
                "name": name,
                "tax_service_type": tax_service_type,
                "requires_delivery": requires_delivery,
                "auto_accept_days": auto_accept_days,
                "field_count": field_count,
                "schema_version": schema_version,
                "first_party_only": first_party_only,
                "archived": archived,
            }
        )
        if auto_publish is not UNSET:
            field_dict["auto_publish"] = auto_publish
        if billing_modes is not UNSET:
            field_dict["billing_modes"] = billing_modes

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        key = d.pop("key")

        name = d.pop("name")

        tax_service_type = TaxServiceType(d.pop("tax_service_type"))

        requires_delivery = d.pop("requires_delivery")

        def _parse_auto_accept_days(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        auto_accept_days = _parse_auto_accept_days(d.pop("auto_accept_days"))

        field_count = d.pop("field_count")

        schema_version = d.pop("schema_version")

        first_party_only = d.pop("first_party_only")

        archived = d.pop("archived")

        auto_publish = d.pop("auto_publish", UNSET)

        _billing_modes = d.pop("billing_modes", UNSET)
        billing_modes: list[MarketplaceBillingMode] | Unset = UNSET
        if _billing_modes is not UNSET:
            billing_modes = []
            for billing_modes_item_data in _billing_modes:
                billing_modes_item = MarketplaceBillingMode(billing_modes_item_data)

                billing_modes.append(billing_modes_item)

        marketplace_listing_type = cls(
            id=id,
            key=key,
            name=name,
            tax_service_type=tax_service_type,
            requires_delivery=requires_delivery,
            auto_accept_days=auto_accept_days,
            field_count=field_count,
            schema_version=schema_version,
            first_party_only=first_party_only,
            archived=archived,
            auto_publish=auto_publish,
            billing_modes=billing_modes,
        )

        marketplace_listing_type.additional_properties = d
        return marketplace_listing_type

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
