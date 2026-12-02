from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.admin_mrr_breakdown_domains import AdminMrrBreakdownDomains
    from ..models.admin_mrr_breakdown_node import AdminMrrBreakdownNode
    from ..models.admin_mrr_trials import AdminMrrTrials


T = TypeVar("T", bound="AdminMrrBreakdown")


@_attrs_define
class AdminMrrBreakdown:
    """
    Attributes:
        as_of (datetime.datetime):
        usd_minor (int | None): THE MRR (same as GET /v1/admin/mrr). Domains are NOT inside it.
        gbp_minor (int | None):
        arr_usd_minor (int | None): Annual run rate = 12 x usd_minor.
        arr_gbp_minor (int | None): Annual run rate = 12 x gbp_minor.
        fx_fetched_at (datetime.datetime | None):
        missing_rates (list[str]):
        paying_orgs (int):
        unpriced_domain_renewals (int):
        domains (AdminMrrBreakdownDomains): Owner 2026-11-26: domains are LEFT OUT of the MRR, in their own section: how
            many paid-up registered domains, their MRR (renewal / 12 per year of term) and annual run rate, per TLD.
        trials (AdminMrrTrials): Active trials — NEVER revenue. `would_be_*` is the monthly USD list price they would
            pay.
        families (list[AdminMrrBreakdownNode]):
    """

    as_of: datetime.datetime
    usd_minor: int | None
    gbp_minor: int | None
    arr_usd_minor: int | None
    arr_gbp_minor: int | None
    fx_fetched_at: datetime.datetime | None
    missing_rates: list[str]
    paying_orgs: int
    unpriced_domain_renewals: int
    domains: AdminMrrBreakdownDomains
    trials: AdminMrrTrials
    families: list[AdminMrrBreakdownNode]

    def to_dict(self) -> dict[str, Any]:
        as_of = self.as_of.isoformat()

        usd_minor: int | None
        usd_minor = self.usd_minor

        gbp_minor: int | None
        gbp_minor = self.gbp_minor

        arr_usd_minor: int | None
        arr_usd_minor = self.arr_usd_minor

        arr_gbp_minor: int | None
        arr_gbp_minor = self.arr_gbp_minor

        fx_fetched_at: None | str
        if isinstance(self.fx_fetched_at, datetime.datetime):
            fx_fetched_at = self.fx_fetched_at.isoformat()
        else:
            fx_fetched_at = self.fx_fetched_at

        missing_rates = self.missing_rates

        paying_orgs = self.paying_orgs

        unpriced_domain_renewals = self.unpriced_domain_renewals

        domains = self.domains.to_dict()

        trials = self.trials.to_dict()

        families = []
        for families_item_data in self.families:
            families_item = families_item_data.to_dict()
            families.append(families_item)

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "as_of": as_of,
                "usd_minor": usd_minor,
                "gbp_minor": gbp_minor,
                "arr_usd_minor": arr_usd_minor,
                "arr_gbp_minor": arr_gbp_minor,
                "fx_fetched_at": fx_fetched_at,
                "missing_rates": missing_rates,
                "paying_orgs": paying_orgs,
                "unpriced_domain_renewals": unpriced_domain_renewals,
                "domains": domains,
                "trials": trials,
                "families": families,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_mrr_breakdown_domains import AdminMrrBreakdownDomains  # noqa: PLC0415
        from ..models.admin_mrr_breakdown_node import AdminMrrBreakdownNode  # noqa: PLC0415
        from ..models.admin_mrr_trials import AdminMrrTrials  # noqa: PLC0415

        d = dict(src_dict)
        as_of = datetime.datetime.fromisoformat(d.pop("as_of"))

        def _parse_usd_minor(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        usd_minor = _parse_usd_minor(d.pop("usd_minor"))

        def _parse_gbp_minor(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        gbp_minor = _parse_gbp_minor(d.pop("gbp_minor"))

        def _parse_arr_usd_minor(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        arr_usd_minor = _parse_arr_usd_minor(d.pop("arr_usd_minor"))

        def _parse_arr_gbp_minor(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        arr_gbp_minor = _parse_arr_gbp_minor(d.pop("arr_gbp_minor"))

        def _parse_fx_fetched_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                fx_fetched_at_type_0 = datetime.datetime.fromisoformat(data)

                return fx_fetched_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        fx_fetched_at = _parse_fx_fetched_at(d.pop("fx_fetched_at"))

        missing_rates = cast(list[str], d.pop("missing_rates"))

        paying_orgs = d.pop("paying_orgs")

        unpriced_domain_renewals = d.pop("unpriced_domain_renewals")

        domains = AdminMrrBreakdownDomains.from_dict(d.pop("domains"))

        trials = AdminMrrTrials.from_dict(d.pop("trials"))

        families = []
        _families = d.pop("families")
        for families_item_data in _families:
            families_item = AdminMrrBreakdownNode.from_dict(families_item_data)

            families.append(families_item)

        admin_mrr_breakdown = cls(
            as_of=as_of,
            usd_minor=usd_minor,
            gbp_minor=gbp_minor,
            arr_usd_minor=arr_usd_minor,
            arr_gbp_minor=arr_gbp_minor,
            fx_fetched_at=fx_fetched_at,
            missing_rates=missing_rates,
            paying_orgs=paying_orgs,
            unpriced_domain_renewals=unpriced_domain_renewals,
            domains=domains,
            trials=trials,
            families=families,
        )

        return admin_mrr_breakdown
