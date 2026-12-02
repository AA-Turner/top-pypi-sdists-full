from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define

from ..models.admin_boost_holder_product import AdminBoostHolderProduct

if TYPE_CHECKING:
    from ..models.pbn_boost_sites import PbnBoostSites


T = TypeVar("T", bound="AdminBoostHolder")


@_attrs_define
class AdminBoostHolder:
    """
    Attributes:
        purchase_id (UUID):
        product (AdminBoostHolderProduct):
        org_id (UUID):
        org_name (str):
        level (int):
        since (datetime.datetime):
        renews_on (datetime.date | None):
        ends_on (datetime.date | None):
        amount_minor (int): The current monthly price
        currency (str):
        comp (bool):
        site_id (None | UUID):
        site_domain (str):
        site_count (int | None):
        sites (None | PbnBoostSites):
        paused (bool): A PBN boost held while the account is not in good standing.
    """

    purchase_id: UUID
    product: AdminBoostHolderProduct
    org_id: UUID
    org_name: str
    level: int
    since: datetime.datetime
    renews_on: datetime.date | None
    ends_on: datetime.date | None
    amount_minor: int
    currency: str
    comp: bool
    site_id: None | UUID
    site_domain: str
    site_count: int | None
    sites: None | PbnBoostSites
    paused: bool

    def to_dict(self) -> dict[str, Any]:
        from ..models.pbn_boost_sites import PbnBoostSites  # noqa: PLC0415

        purchase_id = str(self.purchase_id)

        product = self.product.value

        org_id = str(self.org_id)

        org_name = self.org_name

        level = self.level

        since = self.since.isoformat()

        renews_on: None | str
        if isinstance(self.renews_on, datetime.date):
            renews_on = self.renews_on.isoformat()
        else:
            renews_on = self.renews_on

        ends_on: None | str
        if isinstance(self.ends_on, datetime.date):
            ends_on = self.ends_on.isoformat()
        else:
            ends_on = self.ends_on

        amount_minor = self.amount_minor

        currency = self.currency

        comp = self.comp

        site_id: None | str
        if isinstance(self.site_id, UUID):
            site_id = str(self.site_id)
        else:
            site_id = self.site_id

        site_domain = self.site_domain

        site_count: int | None
        site_count = self.site_count

        sites: dict[str, Any] | None
        if isinstance(self.sites, PbnBoostSites):
            sites = self.sites.to_dict()
        else:
            sites = self.sites

        paused = self.paused

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "purchase_id": purchase_id,
                "product": product,
                "org_id": org_id,
                "org_name": org_name,
                "level": level,
                "since": since,
                "renews_on": renews_on,
                "ends_on": ends_on,
                "amount_minor": amount_minor,
                "currency": currency,
                "comp": comp,
                "site_id": site_id,
                "site_domain": site_domain,
                "site_count": site_count,
                "sites": sites,
                "paused": paused,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.pbn_boost_sites import PbnBoostSites  # noqa: PLC0415

        d = dict(src_dict)
        purchase_id = UUID(d.pop("purchase_id"))

        product = AdminBoostHolderProduct(d.pop("product"))

        org_id = UUID(d.pop("org_id"))

        org_name = d.pop("org_name")

        level = d.pop("level")

        since = datetime.datetime.fromisoformat(d.pop("since"))

        def _parse_renews_on(data: object) -> datetime.date | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                renews_on_type_0 = datetime.date.fromisoformat(data)

                return renews_on_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.date | None, data)

        renews_on = _parse_renews_on(d.pop("renews_on"))

        def _parse_ends_on(data: object) -> datetime.date | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                ends_on_type_0 = datetime.date.fromisoformat(data)

                return ends_on_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.date | None, data)

        ends_on = _parse_ends_on(d.pop("ends_on"))

        amount_minor = d.pop("amount_minor")

        currency = d.pop("currency")

        comp = d.pop("comp")

        def _parse_site_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                site_id_type_0 = UUID(data)

                return site_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        site_id = _parse_site_id(d.pop("site_id"))

        site_domain = d.pop("site_domain")

        def _parse_site_count(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        site_count = _parse_site_count(d.pop("site_count"))

        def _parse_sites(data: object) -> None | PbnBoostSites:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                sites_type_0 = PbnBoostSites.from_dict(data)

                return sites_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | PbnBoostSites, data)

        sites = _parse_sites(d.pop("sites"))

        paused = d.pop("paused")

        admin_boost_holder = cls(
            purchase_id=purchase_id,
            product=product,
            org_id=org_id,
            org_name=org_name,
            level=level,
            since=since,
            renews_on=renews_on,
            ends_on=ends_on,
            amount_minor=amount_minor,
            currency=currency,
            comp=comp,
            site_id=site_id,
            site_domain=site_domain,
            site_count=site_count,
            sites=sites,
            paused=paused,
        )

        return admin_boost_holder
