from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.site_dns_choice_allowed_by_cdn import SiteDnsChoiceAllowedByCdn
    from ..models.site_dns_choice_paid_item import SiteDnsChoicePaidItem
    from ..models.site_dns_choice_refused_by_cdn import SiteDnsChoiceRefusedByCdn
    from ..models.site_dns_choice_registrar_scoped_item import SiteDnsChoiceRegistrarScopedItem


T = TypeVar("T", bound="SiteDnsChoice")


@_attrs_define
class SiteDnsChoice:
    """
    Attributes:
        managed (bool): The platform chooses the **vendor**, and does not disclose which; `vendors` is then empty and a
            client renders no picker rather than a disabled one.

            ⛔ It is `false` on every line today, including Footprint-Free (owner ruling, 2026-09-09). A Footprint-Free
            customer chooses the CDN vendor exactly as V1 let them; what stays ours and undisclosed is **which account** of
            that vendor their site lands on, which is where the footprint actually comes from. Naming the vendor costs none
            of it — a `dig` reveals it in a second — while naming the account would defeat the rotation the line is sold on.
            The field remains because a future line may genuinely not offer the choice. Example: False.
        vendors (list[str]): Vendor keys with a usable account serving this organization. Example: ['bunnycdn',
            'cdn77'].
        paired_with_cdn (str): The CDN vendor the DNS list above was narrowed for, or empty if it was not narrowed.
            Present so a client can explain a one-option (or empty) picker instead of rendering an unexplained dead end:
            choosing the Cloudflare CDN restricts DNS to Cloudflare, because Cloudflare's edge proxies a record in place
            inside its own authoritative zone and a zone hosted elsewhere can never reach it. An empty `vendors` list is
            therefore a real answer — the organization has no DNS account compatible with the chosen CDN — and a client must
            not fall back to the unfiltered list. Example: cloudflare.
        allowed_by_cdn (SiteDnsChoiceAllowedByCdn | Unset): The whole CDN→DNS pairing rule, so a create wizard can re-
            filter its DNS picker on every CDN change without another request. Look the chosen CDN vendor up; the `*` key is
            the answer when no CDN has been chosen, and for any vendor not listed.

            Every vendor in `cdn.vendors` has an explicit entry, including the ones that narrow nothing — so a client never
            has to decide whether a missing key means "unrestricted" or "no DNS available", which are different answers and
            differ by exactly the empty list this rule may legitimately return.

            The rule itself: choosing Cloudflare restricts DNS to Cloudflare, because Cloudflare's edge proxies a record in
            place inside its own authoritative zone and a zone hosted elsewhere can never reach it; choosing CloudFront
            excludes ClouDNS, which does not serve the ALIAS/ANAME shape a distribution needs at an apex. This is served
            rather than compiled into a client for the same reason `stacks` is: two copies of a compatibility table drift,
            and the one that drifts lets a customer provision a site that cannot resolve. Example: {'cloudflare':
            ['cloudflare'], 'bunnycdn': ['azure_dns', 'cloudflare', 'cloudns', 'desec', 'hetzner_dns']}.
        refused_by_cdn (SiteDnsChoiceRefusedByCdn | Unset): The complement of `allowed_by_cdn`, with the reason: for
            each offered CDN vendor, every DNS provider (free pool and paid upgrades) it cannot work with, mapped to a
            reason code the client renders in its own language. A picker shows every DNS provider and disables these with
            the reason (DAY-0900, "every DNS option"), rather than hiding them. `cdn_runs_dns`: the CDN is the authoritative
            zone itself (Cloudflare); `incompatible`: a named vendor pair that cannot work; `no_apex`: the bare domain could
            not resolve through that DNS. Example: {'cloudflare': {'hetzner_dns': 'cdn_runs_dns', 'route53':
            'cdn_runs_dns'}, 'gcore': {'hetzner_dns': 'no_apex'}, '*': ['azure_dns', 'cloudflare', 'cloudns', 'desec',
            'hetzner_dns']}.
        registrar_scoped (list[SiteDnsChoiceRegistrarScopedItem] | Unset): A registrar's own DNS (today Namecheap,
            `namecheap_dns`, and GoDaddy, `godaddy_dns`), offered only for the `domain` query parameter and only when a
            registrar account this organization connected holds that domain. Such a DNS can host only names registered in
            that same account, so it is never in `vendors` (the general pool) and `createSite` refuses it (422
            `NOT_IN_REGISTRAR`) for any other name. Empty when `domain` is omitted and on every line but Footprint-Free (the
            only line that names a DNS vendor). Vendor key and a machine reason only, never an account identifier.
        paid (list[SiteDnsChoicePaidItem] | Unset): DNS providers sold as a PAID upgrade (today Amazon Route 53, add-on
            `dns_route53_pool`, owner ruling 2026-11-26: priced per zone per month, on any line), each with its priced
            catalogue row. ⛔ Never named as `dns_vendor` at create (`createSite` refuses it, 422 `PAID_ADDON`): the site is
            created on a free provider, then the add-on is bought for it (`purchaseExtra` with `site_id`) and its fulfilment
            moves the zone (`getSiteDnsMove`). Empty while the add-on's launch switch does not offer it to this
            organization, and for an organization whose DNS is its own account.
    """

    managed: bool
    vendors: list[str]
    paired_with_cdn: str
    allowed_by_cdn: SiteDnsChoiceAllowedByCdn | Unset = UNSET
    refused_by_cdn: SiteDnsChoiceRefusedByCdn | Unset = UNSET
    registrar_scoped: list[SiteDnsChoiceRegistrarScopedItem] | Unset = UNSET
    paid: list[SiteDnsChoicePaidItem] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        managed = self.managed

        vendors = self.vendors

        paired_with_cdn = self.paired_with_cdn

        allowed_by_cdn: dict[str, Any] | Unset = UNSET
        if not isinstance(self.allowed_by_cdn, Unset):
            allowed_by_cdn = self.allowed_by_cdn.to_dict()

        refused_by_cdn: dict[str, Any] | Unset = UNSET
        if not isinstance(self.refused_by_cdn, Unset):
            refused_by_cdn = self.refused_by_cdn.to_dict()

        registrar_scoped: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.registrar_scoped, Unset):
            registrar_scoped = []
            for registrar_scoped_item_data in self.registrar_scoped:
                registrar_scoped_item = registrar_scoped_item_data.to_dict()
                registrar_scoped.append(registrar_scoped_item)

        paid: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.paid, Unset):
            paid = []
            for paid_item_data in self.paid:
                paid_item = paid_item_data.to_dict()
                paid.append(paid_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "managed": managed,
                "vendors": vendors,
                "paired_with_cdn": paired_with_cdn,
            }
        )
        if allowed_by_cdn is not UNSET:
            field_dict["allowed_by_cdn"] = allowed_by_cdn
        if refused_by_cdn is not UNSET:
            field_dict["refused_by_cdn"] = refused_by_cdn
        if registrar_scoped is not UNSET:
            field_dict["registrar_scoped"] = registrar_scoped
        if paid is not UNSET:
            field_dict["paid"] = paid

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_dns_choice_allowed_by_cdn import SiteDnsChoiceAllowedByCdn  # noqa: PLC0415
        from ..models.site_dns_choice_paid_item import SiteDnsChoicePaidItem  # noqa: PLC0415
        from ..models.site_dns_choice_refused_by_cdn import SiteDnsChoiceRefusedByCdn  # noqa: PLC0415
        from ..models.site_dns_choice_registrar_scoped_item import SiteDnsChoiceRegistrarScopedItem  # noqa: PLC0415

        d = dict(src_dict)
        managed = d.pop("managed")

        vendors = cast(list[str], d.pop("vendors"))

        paired_with_cdn = d.pop("paired_with_cdn")

        _allowed_by_cdn = d.pop("allowed_by_cdn", UNSET)
        allowed_by_cdn: SiteDnsChoiceAllowedByCdn | Unset
        if isinstance(_allowed_by_cdn, Unset):
            allowed_by_cdn = UNSET
        else:
            allowed_by_cdn = SiteDnsChoiceAllowedByCdn.from_dict(_allowed_by_cdn)

        _refused_by_cdn = d.pop("refused_by_cdn", UNSET)
        refused_by_cdn: SiteDnsChoiceRefusedByCdn | Unset
        if isinstance(_refused_by_cdn, Unset):
            refused_by_cdn = UNSET
        else:
            refused_by_cdn = SiteDnsChoiceRefusedByCdn.from_dict(_refused_by_cdn)

        _registrar_scoped = d.pop("registrar_scoped", UNSET)
        registrar_scoped: list[SiteDnsChoiceRegistrarScopedItem] | Unset = UNSET
        if _registrar_scoped is not UNSET:
            registrar_scoped = []
            for registrar_scoped_item_data in _registrar_scoped:
                registrar_scoped_item = SiteDnsChoiceRegistrarScopedItem.from_dict(registrar_scoped_item_data)

                registrar_scoped.append(registrar_scoped_item)

        _paid = d.pop("paid", UNSET)
        paid: list[SiteDnsChoicePaidItem] | Unset = UNSET
        if _paid is not UNSET:
            paid = []
            for paid_item_data in _paid:
                paid_item = SiteDnsChoicePaidItem.from_dict(paid_item_data)

                paid.append(paid_item)

        site_dns_choice = cls(
            managed=managed,
            vendors=vendors,
            paired_with_cdn=paired_with_cdn,
            allowed_by_cdn=allowed_by_cdn,
            refused_by_cdn=refused_by_cdn,
            registrar_scoped=registrar_scoped,
            paid=paid,
        )

        site_dns_choice.additional_properties = d
        return site_dns_choice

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
