from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

from ..models.site_subdomain_list_counts import SiteSubdomainListCounts
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.site_subdomain import SiteSubdomain
    from ..models.site_subdomain_list_create_refusal import SiteSubdomainListCreateRefusal
    from ..models.vendor_allowance import VendorAllowance


T = TypeVar("T", bound="SiteSubdomainList")


@_attrs_define
class SiteSubdomainList:
    """A site's subdomains and its effective ceiling. ⛔ The only surface on this line with a real **quantity** limit, so
    `can_create` here really is arithmetic.

        Attributes:
            data (list[SiteSubdomain]): The subdomains on the package.
            limit (VendorAllowance): The **effective** ceiling on one site service, after the vendor package's allowance and
                the quantity the customer actually bought have been reconciled: the lower of the two, with either side being
                unlimited yielding to the other. Distinct from `HostingAllowance`, which reports what the package advertises —
                this reports what the customer may use, and the two differ whenever a plan sells less than the package template
                happens to permit.
            permitted (bool): Whether the package type includes subdomains at all.
            can_create (bool): `permitted`, **and** the effective ceiling has room.
            used (int | Unset): How much of `limit` is already spent, when that is **not** `data.length`.

                ⚖️ Present only on our own fleet, where a subdomain consumes one of the plan's `max_sites` slots (owner ruling
                2026-09-01) — so what fills the ceiling is the customer's **sites as well as their subdomains**. ⛔ A client that
                renders *"2 of 25 used"* from `data.length` there would tell a customer with 24 sites and 2 subdomains that they
                have 23 spare, on the same screen whose create button correctly refuses them. Absent means count the rows.
                Example: 7.
            counts (SiteSubdomainListCounts | Unset): What `used` counts, sent with it. `site_slots` on Footprint-Free and
                PBN (a subdomain uses one of the plan's site slots); `subdomains` on mainstream, where the ceiling is the
                package's subdomain allowance plus any bought `subdomains_10` packs (owner ruling 2026-11-05, 1105#32 B).
                Example: subdomains.
            create_refusal (SiteSubdomainListCreateRefusal | Unset): Present only when NO create can succeed whatever name
                is typed: own-fleet subdomains on a site still on its temporary preview address (every name the panel composes
                lands under the preview domain, which cannot carry subdomains). A `refusal.*` `key` plus its `params`, so the
                panel shows the reason in the reader's language instead of offering the form (SIGNUP422, 2026-12-15).
    """

    data: list[SiteSubdomain]
    limit: VendorAllowance
    permitted: bool
    can_create: bool
    used: int | Unset = UNSET
    counts: SiteSubdomainListCounts | Unset = UNSET
    create_refusal: SiteSubdomainListCreateRefusal | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        data = []
        for data_item_data in self.data:
            data_item = data_item_data.to_dict()
            data.append(data_item)

        limit = self.limit.to_dict()

        permitted = self.permitted

        can_create = self.can_create

        used = self.used

        counts: str | Unset = UNSET
        if not isinstance(self.counts, Unset):
            counts = self.counts.value

        create_refusal: dict[str, Any] | Unset = UNSET
        if not isinstance(self.create_refusal, Unset):
            create_refusal = self.create_refusal.to_dict()

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "data": data,
                "limit": limit,
                "permitted": permitted,
                "can_create": can_create,
            }
        )
        if used is not UNSET:
            field_dict["used"] = used
        if counts is not UNSET:
            field_dict["counts"] = counts
        if create_refusal is not UNSET:
            field_dict["create_refusal"] = create_refusal

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_subdomain import SiteSubdomain  # noqa: PLC0415
        from ..models.site_subdomain_list_create_refusal import SiteSubdomainListCreateRefusal  # noqa: PLC0415
        from ..models.vendor_allowance import VendorAllowance  # noqa: PLC0415

        d = dict(src_dict)
        data = []
        _data = d.pop("data")
        for data_item_data in _data:
            data_item = SiteSubdomain.from_dict(data_item_data)

            data.append(data_item)

        limit = VendorAllowance.from_dict(d.pop("limit"))

        permitted = d.pop("permitted")

        can_create = d.pop("can_create")

        used = d.pop("used", UNSET)

        _counts = d.pop("counts", UNSET)
        counts: SiteSubdomainListCounts | Unset
        if isinstance(_counts, Unset):
            counts = UNSET
        else:
            counts = SiteSubdomainListCounts(_counts)

        _create_refusal = d.pop("create_refusal", UNSET)
        create_refusal: SiteSubdomainListCreateRefusal | Unset
        if isinstance(_create_refusal, Unset):
            create_refusal = UNSET
        else:
            create_refusal = SiteSubdomainListCreateRefusal.from_dict(_create_refusal)

        site_subdomain_list = cls(
            data=data,
            limit=limit,
            permitted=permitted,
            can_create=can_create,
            used=used,
            counts=counts,
            create_refusal=create_refusal,
        )

        return site_subdomain_list
