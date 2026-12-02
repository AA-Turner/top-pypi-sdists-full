from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.catalog_plan_price_map import CatalogPlanPriceMap
    from ..models.catalog_price import CatalogPrice
    from ..models.catalog_term_price import CatalogTermPrice
    from ..models.entitlements import Entitlements


T = TypeVar("T", bound="CatalogPlan")


@_attrs_define
class CatalogPlan:
    """
    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        code (str):  Example: pbn_25.
        name (str):  Example: PBN 25.
        product_line (str): The `code` of the owning product line. Example: footprint_free.
        sort_order (int): Display order within the product line (ascending). Example: 4.
        entitlements (Entitlements): The effective grants for a plan — feature flags (`bool`), quotas (`int`) and tier
            codes (`string`), keyed by the entitlement catalogue codes (docs/18). A free-form map by design: the key set is
            the entitlement catalogue, which versions independently of this API.

            A quota value of `-1` is the canonical **unlimited** sentinel (no cap) — never the string `"unlimited"`;
            consumers treat any negative quota as unbounded. Trial-eligible plans also carry a derived `trial_days` quota
            (the plan's free trial length in days); it is absent on plans that do not offer a trial, which a consumer reads
            as `0`. Example: {'footprint_free': True, 'max_sites': 25, 'backup_retention_days': 30, 'trial_days': 7}.
        prices (list[CatalogPrice]): The plan's list prices, one per (interval, currency). Empty when the caller asked
            for `price_format=map`; the same figures are then in `price_map`.
        plan_version_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        plan_version (int): That version's ordinal, matching `SubscriptionPlanRef.version` — so a client can compare the
            plan a customer is on with the plan on offer without a second lookup. Example: 2.
        recommended (bool): The plan staff marked for the public plan cards' "Recommended" badge (owner ruling
            2026-10-26). Editorial, not a popularity figure. When no plan in a range shown together is marked, the public
            site badges the 2nd plan of a range of three or more.
        price_map (CatalogPlanPriceMap | Unset): Present only with `?price_format=map`: the same prices as `prices`
            would carry, keyed `interval -> ISO currency -> amount_minor` (integer minor units, CLAUDE.md §2.8). Lossless:
            one (interval, currency) pair is one entry. Example: {'monthly': {'USD': 3000, 'EUR': 2799}, 'annual': {'USD':
            30000, 'EUR': 27990}}.
        orderable (bool | Unset): Whether a NEW order of this plan can be built right now — the same answer the partner
            hosting-order endpoint refuses on (`plan_not_fulfillable`).
        database_mb_per_site (int | None | Unset): The database SIZE each site on this plan gets, in MB — the plan's own
            `database_mb` entitlement when it states one, else the product line's default (the same resolution provisioning
            uses). Per site, never pooled across a multi-site plan. `null` when neither states it. Plans with an unlimited
            database COUNT are capped by this size.
        terms (list[CatalogTermPrice] | Unset): What each multi-month TERM of this plan costs, **present only when the
            request named a `currency`** (four terms across every currency would be four times the payload that parameter
            exists to remove). It is the figure the cart charges for that term, published so a caller READS the price rather
            than deriving it: a multi-month total computed by a client is a second adder, and the day the rates change it
            quotes a number we do not charge.
    """

    id: UUID
    code: str
    name: str
    product_line: str
    sort_order: int
    entitlements: Entitlements
    prices: list[CatalogPrice]
    plan_version_id: UUID
    plan_version: int
    recommended: bool
    price_map: CatalogPlanPriceMap | Unset = UNSET
    orderable: bool | Unset = UNSET
    database_mb_per_site: int | None | Unset = UNSET
    terms: list[CatalogTermPrice] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        code = self.code

        name = self.name

        product_line = self.product_line

        sort_order = self.sort_order

        entitlements = self.entitlements.to_dict()

        prices = []
        for prices_item_data in self.prices:
            prices_item = prices_item_data.to_dict()
            prices.append(prices_item)

        plan_version_id = str(self.plan_version_id)

        plan_version = self.plan_version

        recommended = self.recommended

        price_map: dict[str, Any] | Unset = UNSET
        if not isinstance(self.price_map, Unset):
            price_map = self.price_map.to_dict()

        orderable = self.orderable

        database_mb_per_site: int | None | Unset
        if isinstance(self.database_mb_per_site, Unset):
            database_mb_per_site = UNSET
        else:
            database_mb_per_site = self.database_mb_per_site

        terms: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.terms, Unset):
            terms = []
            for terms_item_data in self.terms:
                terms_item = terms_item_data.to_dict()
                terms.append(terms_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "code": code,
                "name": name,
                "product_line": product_line,
                "sort_order": sort_order,
                "entitlements": entitlements,
                "prices": prices,
                "plan_version_id": plan_version_id,
                "plan_version": plan_version,
                "recommended": recommended,
            }
        )
        if price_map is not UNSET:
            field_dict["price_map"] = price_map
        if orderable is not UNSET:
            field_dict["orderable"] = orderable
        if database_mb_per_site is not UNSET:
            field_dict["database_mb_per_site"] = database_mb_per_site
        if terms is not UNSET:
            field_dict["terms"] = terms

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.catalog_plan_price_map import CatalogPlanPriceMap  # noqa: PLC0415
        from ..models.catalog_price import CatalogPrice  # noqa: PLC0415
        from ..models.catalog_term_price import CatalogTermPrice  # noqa: PLC0415
        from ..models.entitlements import Entitlements  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        code = d.pop("code")

        name = d.pop("name")

        product_line = d.pop("product_line")

        sort_order = d.pop("sort_order")

        entitlements = Entitlements.from_dict(d.pop("entitlements"))

        prices = []
        _prices = d.pop("prices")
        for prices_item_data in _prices:
            prices_item = CatalogPrice.from_dict(prices_item_data)

            prices.append(prices_item)

        plan_version_id = UUID(d.pop("plan_version_id"))

        plan_version = d.pop("plan_version")

        recommended = d.pop("recommended")

        _price_map = d.pop("price_map", UNSET)
        price_map: CatalogPlanPriceMap | Unset
        if isinstance(_price_map, Unset):
            price_map = UNSET
        else:
            price_map = CatalogPlanPriceMap.from_dict(_price_map)

        orderable = d.pop("orderable", UNSET)

        def _parse_database_mb_per_site(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        database_mb_per_site = _parse_database_mb_per_site(d.pop("database_mb_per_site", UNSET))

        _terms = d.pop("terms", UNSET)
        terms: list[CatalogTermPrice] | Unset = UNSET
        if _terms is not UNSET:
            terms = []
            for terms_item_data in _terms:
                terms_item = CatalogTermPrice.from_dict(terms_item_data)

                terms.append(terms_item)

        catalog_plan = cls(
            id=id,
            code=code,
            name=name,
            product_line=product_line,
            sort_order=sort_order,
            entitlements=entitlements,
            prices=prices,
            plan_version_id=plan_version_id,
            plan_version=plan_version,
            recommended=recommended,
            price_map=price_map,
            orderable=orderable,
            database_mb_per_site=database_mb_per_site,
            terms=terms,
        )

        catalog_plan.additional_properties = d
        return catalog_plan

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
