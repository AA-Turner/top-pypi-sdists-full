from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..models.cdn_tier import CdnTier
from ..types import UNSET, Unset

T = TypeVar("T", bound="CdnUpdate")


@_attrs_define
class CdnUpdate:
    """The tier is the only input. There is no provider or account field — `byo` resolves the connected Cloudflare account
    server-side, so the client can never point a site at an account the org has not connected.

    ⛔⛔ **`tier: passthrough` is REFUSED here** (`INVALID_TIER`), and that is not an asymmetry with `byo` to tidy up.
    This endpoint *records* a choice and moves nothing; for `byo` that is harmless because it writes only "which
    account" facts. Passthrough **is** a routing value — its `cname` is where a visitor's resolver ends up — so writing
    it without publishing the record would produce a row every screen agrees with and no DNS record supports. There is
    one door onto passthrough, `startSiteCdnSwap` with `to_kind: passthrough`, and it is the one that repoints the apex
    and removes our zone once the apex names your edge.

        Attributes:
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
            footprint_acknowledged (bool | Unset): The customer's explicit answer to "your own CDN account is a shared
                footprint across every site you put on it".

                **Required to move a Footprint-Free site to `byo`** (owner ruling G-3, 2026-08-14), and ignored on every other
                product line. Without it the endpoint answers `FOOTPRINT_ACKNOWLEDGEMENT_REQUIRED`.

                ⛔ The risk is specific, not boilerplate: one deanonymised account links every site on it, which is the exact
                linkage the Footprint-Free line exists to prevent. The customer may accept that; they may not accept it by
                accident. The answer is recorded on the audit row, so "was this customer told?" is answerable months later from
                the log rather than inferred from a screen having once rendered a warning.

                ⚖️ Ruling **AB-5** extends this to `passthrough`, which needs it MORE rather than less: under `byo` we can at
                least see whose account a site is on, and under `passthrough` we hold no credential and cannot inspect the edge
                at all — so the footprint the customer is accepting is one we could not report on if they asked.
            passthrough_target (str | Unset): ⛔⛔ **Accepted by the schema and REFUSED by this endpoint, on every tier.** It
                is declared so the refusal can name what the caller did wrong rather than arriving as a generic unknown-field
                error.

                On every tier this endpoint can set, the CNAME is *derived* from the zone our own driver created — so honouring
                a caller-supplied one would let a request repoint a site's DNS at an address of its choosing. And `passthrough`
                itself is refused here (see `tier`), so there is no tier on which this field is the right way to say anything.

                ⭐ The move belongs to `startSiteCdnSwap`, which publishes the address AND removes our zone. This endpoint only
                records; a row saying traffic goes somewhere no DNS record points would agree with every screen and disagree
                with the world.
            passthrough_label (str | Unset): Accepted and ignored here for the same reason as `passthrough_target` — set it
                on `startSiteCdnSwap`, which is the operation that moves the site.
    """

    tier: CdnTier
    footprint_acknowledged: bool | Unset = UNSET
    passthrough_target: str | Unset = UNSET
    passthrough_label: str | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        tier = self.tier.value

        footprint_acknowledged = self.footprint_acknowledged

        passthrough_target = self.passthrough_target

        passthrough_label = self.passthrough_label

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "tier": tier,
            }
        )
        if footprint_acknowledged is not UNSET:
            field_dict["footprint_acknowledged"] = footprint_acknowledged
        if passthrough_target is not UNSET:
            field_dict["passthrough_target"] = passthrough_target
        if passthrough_label is not UNSET:
            field_dict["passthrough_label"] = passthrough_label

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        tier = CdnTier(d.pop("tier"))

        footprint_acknowledged = d.pop("footprint_acknowledged", UNSET)

        passthrough_target = d.pop("passthrough_target", UNSET)

        passthrough_label = d.pop("passthrough_label", UNSET)

        cdn_update = cls(
            tier=tier,
            footprint_acknowledged=footprint_acknowledged,
            passthrough_target=passthrough_target,
            passthrough_label=passthrough_label,
        )

        return cdn_update
