from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.cdn_config_off_reason import CdnConfigOffReason
from ..models.cdn_tier import CdnTier
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.cdn_account import CdnAccount
    from ..models.cdn_config_edge_validation_records_item import CdnConfigEdgeValidationRecordsItem
    from ..models.cdn_config_enterprise_tiers_item import CdnConfigEnterpriseTiersItem
    from ..models.cdn_config_premium_held_plan_type_0 import CdnConfigPremiumHeldPlanType0
    from ..models.cdn_config_premium_tiers_item import CdnConfigPremiumTiersItem
    from ..models.cdn_config_unmanaged_type_1 import CdnConfigUnmanagedType1
    from ..models.cdn_edge import CdnEdge
    from ..models.cdn_swap import CdnSwap


T = TypeVar("T", bound="CdnConfig")


@_attrs_define
class CdnConfig:
    """
    Attributes:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        product_line (str): The site product line, which decides whether the CDN is managed.
        managed (bool): True on the footprint-free line, where the CDN is platform-owned footprint machinery the
            customer neither configures nor sees.
        enabled (bool):
        tier (CdnTier): `byo` runs the site CDN on a CDN account the customer has **connected** — we hold the credential
            and drive it, so purge, TLS and zone state all work from the dashboard.

            ⛔⛔ `passthrough` is **not the same thing** and the distinction is the point (⚖️ owner ruling AB-5, 2026-08-27).
            There we hold nothing: the customer runs the CDN themselves, gives us the edge hostname, and we publish it as
            the domain's answer and get out of the way. We cannot purge it, cannot report its TLS, and cannot check its
            credential — because there is no credential. Collapsing the two would put a purge button on a screen that can
            never purge.

            ⭐ It is the *"any CDN, no driver"* escape hatch spec'd: a customer on a ninth vendor is never turned away.

            `premium` is the **platform-managed** tier: it is what a Footprint-Free site is provisioned onto and it is
            included in that line's price. `enterprise` — "Enterprise edge" — is the **metered** upsell, charged per
            gigabyte against prepaid credit (⚖️ owner ruling 2026-08-27).

            ⛔ Those two are separate values because they are two products. Reusing `premium` for the metered tier would
            place every managed-line site on a metered tier and begin billing bandwidth their plan already includes, with
            nothing failing.
        provider (None | str): Display name of the active CDN, or **null when managed is true** — naming the CDN in
            front of a footprint-free site would leak the footprint the line exists to hide (register #93). Also null when
            off.
        account (CdnAccount): Which CDN account a site sits on — ⚖️ the owner's *"the customer sees which account, and
            cannot move it"* (2026-08-26). Rotation is staff-only, in the admin pool console.
        price_minor (int): Monthly premium-tier price in integer minor units (§2.8).
        currency (str): ISO-4217 code the price_minor above is expressed in.
        edge (CdnEdge): The edge in front of one site (`engine.edge.line_capabilities.EdgeProfile`).
        old_zone_removed (bool | Unset): Only on a `switchSiteCdn` response, and always `false` there since that
            operation began starting a durable move (W43-06): nothing has been removed when the request answers. Whether the
            old zone was really deleted is `getSiteCdnSwap`'s `old_zone_removed`, once the move completes. ⛔ An observation,
            never an intention.
        swap (CdnSwap | None | Unset): Only on a `switchSiteCdn` response: the move that request started, or `null` when
            the site was already where it asked and nothing was started. Poll `getSiteCdnSwap` for its progress.
        nameservers (list[str] | Unset): Only on a switch response, and always empty there now: the destination zone
            does not exist when the request answers. The nameservers to set at your registrar are `getSiteCdnSwap`'s
            `nameservers`.

            ⛔ **The customer has to act on this.** Cloudflare assigns a nameserver pair per *account*, so moving a zone
            between accounts changes them. Until the registrar is updated every visitor still resolves through the old
            account's nameservers — the records are correct, the edge is live, and the traffic goes the old way.
        off_reason (CdnConfigOffReason | Unset): WHY `tier` is `off` (P6e-041), blank on every other tier.
            `no_plan_yet`: the org has no plan with the included CDN yet (the only reason an automatic switch-on may act
            on). `customer_chose`: the customer picked No CDN. `partner_move`: a site move kept the domain behind the
            previous host's own edge. `disconnected_account`: the CDN account the site was on was disconnected.
            `preview_address`: the site is on a preview address. `hosted_edge`: the hosting package fronts the site with its
            own edge. `unknown`: recorded before reasons existed. P6e-040, shown and never stored: a stored `no_plan_yet`
            whose site's plan now includes the CDN reads `awaiting_domain` (still on its preview address) or
            `awaiting_delegation` (its own domain does not use our nameservers yet); the CDN switches on by itself when that
            changes. Default: CdnConfigOffReason.VALUE_0.
        unmanaged (CdnConfigUnmanagedType1 | None | Unset): P6e-045. Present (non-null) only while `tier` is `off` with
            `off_reason` `disconnected_account` and the disconnect held the zone: the site is STILL served by the customer's
            own CDN account, which we can no longer purge or change. Connecting the same account again re-links the site
            (its zone must be on the new credential). Null on every other row and on a managed line.
        passthrough_target (str | Unset): Where a `passthrough` site's traffic is pointed — the edge hostname the
            customer's own CDN gave them, which we publish as this domain's answer. **Empty on every other tier**, where the
            answer lives in `account` and a second copy would be free to disagree.

            ⛔ Not suppressed on the footprint-free line, and that is ruling G-3's own reasoning rather than an exception to
            it: register #93 hides **our pool's** identity from the customer, and this is the address they typed in
            themselves being read back to them. Blanking it would leave a Footprint-Free site on passthrough unable to see
            where its own traffic goes.
        passthrough_label (str | Unset): What the customer calls the CDN they run themselves. ⚠️ **Unverified** — we
            hold no credential for that edge, so this is their claim and a client must present it as theirs rather than as
            something the platform established. Empty on every other tier.
        edge_validation_records (list[CdnConfigEdgeValidationRecordsItem] | Unset): The DNS records this site's edge
            certificate is waiting on (an ACM-managed certificate on a CloudFront edge is issued only once these resolve).
            `published` true means the platform wrote the record into a zone it holds; false means no DNS provider we hold
            can write that zone, so the customer adds the record at their own DNS provider. Emptied once the certificate is
            issued and attached; empty on every other CDN.
        zone_nameservers (list[str] | Unset): The nameservers the CDN provider assigned this site's zone — Cloudflare
            issues a pair per zone — stored when the zone was created. This is what the domain must be delegated to for the
            edge to serve it. Empty for a CNAME-fronted CDN (which takes no DNS authority) and when the site has no zone. ⚠️
            An assignment, not an observation: whether the domain actually delegates there is `getDomainDelegation`.
        bot_protection_waiting (bool | Unset): True while the edge rules for this site (the bad and fake bot block
            included) are written to its zone but the zone is not live, because the domain's name servers do not point to us
            yet. Until they do, the rules serve no traffic; protection activates on its own once the name servers point to
            `zone_nameservers` (the platform re-checks every converge pass). False once the zone is live, and on a site with
            no zone. "Rule written" is not "rule serving". Default: False.
        premium_tiers (list[CdnConfigPremiumTiersItem] | Unset): DAY-0816. The Premium CDN rungs on sale for this site,
            cheapest first: each is an add-on bought FOR this site with `POST /v1/extras/{code}/purchase` (`site_id` set).
            Each includes `allowance_gb` of traffic a UTC month; traffic beyond it is paid from Zinn® credit in blocks of
            `overage_block_gb` at `overage_price_minor_per_block`. Empty on a managed (footprint-free) line and on lines
            with no CDN.
        enterprise_tiers (list[CdnConfigEnterpriseTiersItem] | Unset): CDNENT. The Enterprise-grade CDN rungs on sale
            for this site, cheapest first, in the same shape as `premium_tiers` and bought through the same door.
            Enterprise-grade CDN is a separately named product from Premium CDN on the same per-site plan ladder: a site
            holds one paid CDN plan (`premium_held_code` names it, from either list), a dearer plan is an upgrade charged
            pro rata now and a cheaper one applies at renewal. `overage_block_gb` is this network's GB for the same credit
            block. Empty while the rungs' launch switches are off (unless the org is a pilot), on a managed line and on
            lines with no CDN.
        premium_held_code (str | Unset): The Premium CDN add-on code this site holds live, or empty. Default: ''.
        premium_held_plan (CdnConfigPremiumHeldPlanType0 | None | Unset): P6e-055. The Premium CDN plan this site holds,
            read off the same purchase as `premium_held_code`: what that purchase bills (`price_minor` in its own
            `currency`, integer minor units) and on which term (`interval`). Null when no plan is held. The tier confirm
            names this plan and price; `price_minor` at the top level is the legacy single Premium add-on and is never what
            a held plan costs.
        premium_fallback (bool | Unset): DAY-0816. True while a site holding Premium CDN is on the FREE CDN because it
            used its included allowance and the organisation's Zinn® credit could not pay the overage (or the account is not
            in good standing). The site is still online and never paused; Premium CDN comes back by itself once credit is
            added, or when the next month's allowance starts. Default: False.
    """

    site_id: UUID
    product_line: str
    managed: bool
    enabled: bool
    tier: CdnTier
    provider: None | str
    account: CdnAccount
    price_minor: int
    currency: str
    edge: CdnEdge
    old_zone_removed: bool | Unset = UNSET
    swap: CdnSwap | None | Unset = UNSET
    nameservers: list[str] | Unset = UNSET
    off_reason: CdnConfigOffReason | Unset = CdnConfigOffReason.VALUE_0
    unmanaged: CdnConfigUnmanagedType1 | None | Unset = UNSET
    passthrough_target: str | Unset = UNSET
    passthrough_label: str | Unset = UNSET
    edge_validation_records: list[CdnConfigEdgeValidationRecordsItem] | Unset = UNSET
    zone_nameservers: list[str] | Unset = UNSET
    bot_protection_waiting: bool | Unset = False
    premium_tiers: list[CdnConfigPremiumTiersItem] | Unset = UNSET
    enterprise_tiers: list[CdnConfigEnterpriseTiersItem] | Unset = UNSET
    premium_held_code: str | Unset = ""
    premium_held_plan: CdnConfigPremiumHeldPlanType0 | None | Unset = UNSET
    premium_fallback: bool | Unset = False
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.cdn_config_premium_held_plan_type_0 import CdnConfigPremiumHeldPlanType0  # noqa: PLC0415
        from ..models.cdn_config_unmanaged_type_1 import CdnConfigUnmanagedType1  # noqa: PLC0415
        from ..models.cdn_swap import CdnSwap  # noqa: PLC0415

        site_id = str(self.site_id)

        product_line = self.product_line

        managed = self.managed

        enabled = self.enabled

        tier = self.tier.value

        provider: None | str
        provider = self.provider

        account = self.account.to_dict()

        price_minor = self.price_minor

        currency = self.currency

        edge = self.edge.to_dict()

        old_zone_removed = self.old_zone_removed

        swap: dict[str, Any] | None | Unset
        if isinstance(self.swap, Unset):
            swap = UNSET
        elif isinstance(self.swap, CdnSwap):
            swap = self.swap.to_dict()
        else:
            swap = self.swap

        nameservers: list[str] | Unset = UNSET
        if not isinstance(self.nameservers, Unset):
            nameservers = self.nameservers

        off_reason: str | Unset = UNSET
        if not isinstance(self.off_reason, Unset):
            off_reason = self.off_reason.value

        unmanaged: dict[str, Any] | None | Unset
        if isinstance(self.unmanaged, Unset):
            unmanaged = UNSET
        elif isinstance(self.unmanaged, CdnConfigUnmanagedType1):
            unmanaged = self.unmanaged.to_dict()
        else:
            unmanaged = self.unmanaged

        passthrough_target = self.passthrough_target

        passthrough_label = self.passthrough_label

        edge_validation_records: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.edge_validation_records, Unset):
            edge_validation_records = []
            for edge_validation_records_item_data in self.edge_validation_records:
                edge_validation_records_item = edge_validation_records_item_data.to_dict()
                edge_validation_records.append(edge_validation_records_item)

        zone_nameservers: list[str] | Unset = UNSET
        if not isinstance(self.zone_nameservers, Unset):
            zone_nameservers = self.zone_nameservers

        bot_protection_waiting = self.bot_protection_waiting

        premium_tiers: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.premium_tiers, Unset):
            premium_tiers = []
            for premium_tiers_item_data in self.premium_tiers:
                premium_tiers_item = premium_tiers_item_data.to_dict()
                premium_tiers.append(premium_tiers_item)

        enterprise_tiers: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.enterprise_tiers, Unset):
            enterprise_tiers = []
            for enterprise_tiers_item_data in self.enterprise_tiers:
                enterprise_tiers_item = enterprise_tiers_item_data.to_dict()
                enterprise_tiers.append(enterprise_tiers_item)

        premium_held_code = self.premium_held_code

        premium_held_plan: dict[str, Any] | None | Unset
        if isinstance(self.premium_held_plan, Unset):
            premium_held_plan = UNSET
        elif isinstance(self.premium_held_plan, CdnConfigPremiumHeldPlanType0):
            premium_held_plan = self.premium_held_plan.to_dict()
        else:
            premium_held_plan = self.premium_held_plan

        premium_fallback = self.premium_fallback

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "site_id": site_id,
                "product_line": product_line,
                "managed": managed,
                "enabled": enabled,
                "tier": tier,
                "provider": provider,
                "account": account,
                "price_minor": price_minor,
                "currency": currency,
                "edge": edge,
            }
        )
        if old_zone_removed is not UNSET:
            field_dict["old_zone_removed"] = old_zone_removed
        if swap is not UNSET:
            field_dict["swap"] = swap
        if nameservers is not UNSET:
            field_dict["nameservers"] = nameservers
        if off_reason is not UNSET:
            field_dict["off_reason"] = off_reason
        if unmanaged is not UNSET:
            field_dict["unmanaged"] = unmanaged
        if passthrough_target is not UNSET:
            field_dict["passthrough_target"] = passthrough_target
        if passthrough_label is not UNSET:
            field_dict["passthrough_label"] = passthrough_label
        if edge_validation_records is not UNSET:
            field_dict["edge_validation_records"] = edge_validation_records
        if zone_nameservers is not UNSET:
            field_dict["zone_nameservers"] = zone_nameservers
        if bot_protection_waiting is not UNSET:
            field_dict["bot_protection_waiting"] = bot_protection_waiting
        if premium_tiers is not UNSET:
            field_dict["premium_tiers"] = premium_tiers
        if enterprise_tiers is not UNSET:
            field_dict["enterprise_tiers"] = enterprise_tiers
        if premium_held_code is not UNSET:
            field_dict["premium_held_code"] = premium_held_code
        if premium_held_plan is not UNSET:
            field_dict["premium_held_plan"] = premium_held_plan
        if premium_fallback is not UNSET:
            field_dict["premium_fallback"] = premium_fallback

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.cdn_account import CdnAccount  # noqa: PLC0415
        from ..models.cdn_config_edge_validation_records_item import CdnConfigEdgeValidationRecordsItem  # noqa: PLC0415
        from ..models.cdn_config_enterprise_tiers_item import CdnConfigEnterpriseTiersItem  # noqa: PLC0415
        from ..models.cdn_config_premium_held_plan_type_0 import CdnConfigPremiumHeldPlanType0  # noqa: PLC0415
        from ..models.cdn_config_premium_tiers_item import CdnConfigPremiumTiersItem  # noqa: PLC0415
        from ..models.cdn_config_unmanaged_type_1 import CdnConfigUnmanagedType1  # noqa: PLC0415
        from ..models.cdn_edge import CdnEdge  # noqa: PLC0415
        from ..models.cdn_swap import CdnSwap  # noqa: PLC0415

        d = dict(src_dict)
        site_id = UUID(d.pop("site_id"))

        product_line = d.pop("product_line")

        managed = d.pop("managed")

        enabled = d.pop("enabled")

        tier = CdnTier(d.pop("tier"))

        def _parse_provider(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        provider = _parse_provider(d.pop("provider"))

        account = CdnAccount.from_dict(d.pop("account"))

        price_minor = d.pop("price_minor")

        currency = d.pop("currency")

        edge = CdnEdge.from_dict(d.pop("edge"))

        old_zone_removed = d.pop("old_zone_removed", UNSET)

        def _parse_swap(data: object) -> CdnSwap | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                swap_type_0 = CdnSwap.from_dict(data)

                return swap_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(CdnSwap | None | Unset, data)

        swap = _parse_swap(d.pop("swap", UNSET))

        nameservers = cast(list[str], d.pop("nameservers", UNSET))

        _off_reason = d.pop("off_reason", UNSET)
        off_reason: CdnConfigOffReason | Unset
        if isinstance(_off_reason, Unset):
            off_reason = UNSET
        else:
            off_reason = CdnConfigOffReason(_off_reason)

        def _parse_unmanaged(data: object) -> CdnConfigUnmanagedType1 | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                unmanaged_type_1 = CdnConfigUnmanagedType1.from_dict(data)

                return unmanaged_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(CdnConfigUnmanagedType1 | None | Unset, data)

        unmanaged = _parse_unmanaged(d.pop("unmanaged", UNSET))

        passthrough_target = d.pop("passthrough_target", UNSET)

        passthrough_label = d.pop("passthrough_label", UNSET)

        _edge_validation_records = d.pop("edge_validation_records", UNSET)
        edge_validation_records: list[CdnConfigEdgeValidationRecordsItem] | Unset = UNSET
        if _edge_validation_records is not UNSET:
            edge_validation_records = []
            for edge_validation_records_item_data in _edge_validation_records:
                edge_validation_records_item = CdnConfigEdgeValidationRecordsItem.from_dict(
                    edge_validation_records_item_data
                )

                edge_validation_records.append(edge_validation_records_item)

        zone_nameservers = cast(list[str], d.pop("zone_nameservers", UNSET))

        bot_protection_waiting = d.pop("bot_protection_waiting", UNSET)

        _premium_tiers = d.pop("premium_tiers", UNSET)
        premium_tiers: list[CdnConfigPremiumTiersItem] | Unset = UNSET
        if _premium_tiers is not UNSET:
            premium_tiers = []
            for premium_tiers_item_data in _premium_tiers:
                premium_tiers_item = CdnConfigPremiumTiersItem.from_dict(premium_tiers_item_data)

                premium_tiers.append(premium_tiers_item)

        _enterprise_tiers = d.pop("enterprise_tiers", UNSET)
        enterprise_tiers: list[CdnConfigEnterpriseTiersItem] | Unset = UNSET
        if _enterprise_tiers is not UNSET:
            enterprise_tiers = []
            for enterprise_tiers_item_data in _enterprise_tiers:
                enterprise_tiers_item = CdnConfigEnterpriseTiersItem.from_dict(enterprise_tiers_item_data)

                enterprise_tiers.append(enterprise_tiers_item)

        premium_held_code = d.pop("premium_held_code", UNSET)

        def _parse_premium_held_plan(data: object) -> CdnConfigPremiumHeldPlanType0 | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                premium_held_plan_type_0 = CdnConfigPremiumHeldPlanType0.from_dict(data)

                return premium_held_plan_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(CdnConfigPremiumHeldPlanType0 | None | Unset, data)

        premium_held_plan = _parse_premium_held_plan(d.pop("premium_held_plan", UNSET))

        premium_fallback = d.pop("premium_fallback", UNSET)

        cdn_config = cls(
            site_id=site_id,
            product_line=product_line,
            managed=managed,
            enabled=enabled,
            tier=tier,
            provider=provider,
            account=account,
            price_minor=price_minor,
            currency=currency,
            edge=edge,
            old_zone_removed=old_zone_removed,
            swap=swap,
            nameservers=nameservers,
            off_reason=off_reason,
            unmanaged=unmanaged,
            passthrough_target=passthrough_target,
            passthrough_label=passthrough_label,
            edge_validation_records=edge_validation_records,
            zone_nameservers=zone_nameservers,
            bot_protection_waiting=bot_protection_waiting,
            premium_tiers=premium_tiers,
            enterprise_tiers=enterprise_tiers,
            premium_held_code=premium_held_code,
            premium_held_plan=premium_held_plan,
            premium_fallback=premium_fallback,
        )

        cdn_config.additional_properties = d
        return cdn_config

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
