from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.cdn_edge_kind import CdnEdgeKind
from ..models.cdn_edge_zone_scope import CdnEdgeZoneScope
from ..models.cdn_tier import CdnTier
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.cdn_edge_controls import CdnEdgeControls
    from ..models.cdn_edge_placement import CdnEdgePlacement


T = TypeVar("T", bound="CdnEdge")


@_attrs_define
class CdnEdge:
    """The edge in front of one site (`engine.edge.line_capabilities.EdgeProfile`).

    Attributes:
        kind (CdnEdgeKind): `platform` — we own the edge (our Cloudflare pools); the tier picker is ours to offer and
            `off` genuinely means no edge.

            `included` — the hosting vendor fronts the package as part of what the customer bought. We did not choose it and
            cannot switch it off, so no tier picker; its optimisation, header and statistics controls are real.

            `none` — no edge at all.

            ⛔ The distinction between `included` and `none` is the whole point. A single boolean collapses them, and that
            collapse is how a site serving 1,405 requests from an edge came to be described to its owner as having no CDN.
        serving (bool): Whether an edge of that kind is in front of the site right now. On `included` this is true by
            construction — the vendor fronts every package it sells — and is deliberately **not** derived from a live
            traffic probe: a site with no visitors yet would otherwise report "no CDN", and zero requests is not zero edges.

            ⛔ A capability answer, never a health one. Nothing alarms on it.
        tier (CdnTier): `byo` runs the site CDN on a CDN account the customer has **connected** — we hold the credential
            and drive it, so purge, TLS and zone state all work from the dashboard.

            ⛔⛔ `passthrough` is **not the same thing** and the distinction is the point (⚖️ owner ruling AB-5, 2026-08-27).
            There we hold nothing: the customer runs the CDN themselves, gives us the edge hostname, and we publish it as
            the domain's answer and get out of the way. We cannot purge it, cannot report its TLS, and cannot check its
            credential — because there is no credential. Collapsing the two would put a purge button on a screen that can
            never purge.

            ⭐ It is the *"any CDN, no driver"* escape hatch `docs/19` §5.5 spec'd: a customer on a ninth vendor is never
            turned away.

            `premium` is the **platform-managed** tier: it is what a Footprint-Free site is provisioned onto and it is
            included in that line's price. `enterprise` — "Enterprise edge" — is the **metered** upsell, charged per
            gigabyte against prepaid credit (⚖️ owner ruling 2026-08-27).

            ⛔ Those two are separate values because they are two products. Reusing `premium` for the metered tier would
            place every managed-line site on a metered tier and begin billing bandwidth their plan already includes, with
            nothing failing.
        included_granted (bool): Whether the plan grants the included CDN, so a client can say *included* rather than
            offering to sell something already bought.
        zone_scope (CdnEdgeZoneScope): Whose DNS zone the site's hostname lives in.

            `own` — the site's own domain; zone settings, rules and edge traffic are the customer's.

            `platform` — a hostname under a domain the platform operates (a preview address). The zone is the parent domain,
            shared by every such site, so `zone_settings`, `zone_rules` and `traffic_stats` are false and a client explains
            why, with the route to connecting a domain of their own (W43-38).
        placement (CdnEdgePlacement): s1014 CDNDNS r19 (2026-11-29). Whether our edge was placed in front of a site.
            Never carries the vendor's name or its own error text (§2.57).
        controls (CdnEdgeControls): ⚖️ **Owner ruling 2026-08-27: hide what the line cannot use** — *"no dead controls
            anywhere"*. Each flag names a **card**, not an endpoint, deliberately: the endpoints already answered
            `supported: false` or `404` politely, and the customer went on staring at eleven cards. A polite refusal is not
            the same control as a card that is not on the page.
        premium_held (bool | Unset): DAY-0029: whether this site holds a live Premium CDN (`cdn_premium`) purchase. The
            picker offers the Premium tier only when it is true, because `PUT /v1/sites/{id}/cdn` refuses `tier=premium`
            with `PURCHASE_REQUIRED` otherwise. Absent is read as false.
        fronted (bool | None | Unset): s1014 L04 (D42744). For a CNAME pull CDN, whether the domain's PUBLIC apex
            resolves to the edge (`true`), resolves elsewhere — straight at the server, so visitors are not going through
            the CDN (`false`) — or could not be judged (`null`: a lookup failed, no edge hostname, or a zone-owning CDN,
            judged elsewhere). `serving` is what was asked for; this is what visitors reach. Cached up to five minutes.
            Example: True.
        fronted_reason (str | Unset): `points_to_origin` · `unresolved` · empty.
    """

    kind: CdnEdgeKind
    serving: bool
    tier: CdnTier
    included_granted: bool
    zone_scope: CdnEdgeZoneScope
    placement: CdnEdgePlacement
    controls: CdnEdgeControls
    premium_held: bool | Unset = UNSET
    fronted: bool | None | Unset = UNSET
    fronted_reason: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        kind = self.kind.value

        serving = self.serving

        tier = self.tier.value

        included_granted = self.included_granted

        zone_scope = self.zone_scope.value

        placement = self.placement.to_dict()

        controls = self.controls.to_dict()

        premium_held = self.premium_held

        fronted: bool | None | Unset
        if isinstance(self.fronted, Unset):
            fronted = UNSET
        else:
            fronted = self.fronted

        fronted_reason = self.fronted_reason

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "kind": kind,
                "serving": serving,
                "tier": tier,
                "included_granted": included_granted,
                "zone_scope": zone_scope,
                "placement": placement,
                "controls": controls,
            }
        )
        if premium_held is not UNSET:
            field_dict["premium_held"] = premium_held
        if fronted is not UNSET:
            field_dict["fronted"] = fronted
        if fronted_reason is not UNSET:
            field_dict["fronted_reason"] = fronted_reason

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.cdn_edge_controls import CdnEdgeControls  # noqa: PLC0415
        from ..models.cdn_edge_placement import CdnEdgePlacement  # noqa: PLC0415

        d = dict(src_dict)
        kind = CdnEdgeKind(d.pop("kind"))

        serving = d.pop("serving")

        tier = CdnTier(d.pop("tier"))

        included_granted = d.pop("included_granted")

        zone_scope = CdnEdgeZoneScope(d.pop("zone_scope"))

        placement = CdnEdgePlacement.from_dict(d.pop("placement"))

        controls = CdnEdgeControls.from_dict(d.pop("controls"))

        premium_held = d.pop("premium_held", UNSET)

        def _parse_fronted(data: object) -> bool | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(bool | None | Unset, data)

        fronted = _parse_fronted(d.pop("fronted", UNSET))

        fronted_reason = d.pop("fronted_reason", UNSET)

        cdn_edge = cls(
            kind=kind,
            serving=serving,
            tier=tier,
            included_granted=included_granted,
            zone_scope=zone_scope,
            placement=placement,
            controls=controls,
            premium_held=premium_held,
            fronted=fronted,
            fronted_reason=fronted_reason,
        )

        cdn_edge.additional_properties = d
        return cdn_edge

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
