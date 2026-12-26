from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define

from ..models.cdn_target_kind import CdnTargetKind
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.cdn_settings_carry_plan import CdnSettingsCarryPlan


T = TypeVar("T", bound="CdnTarget")


@_attrs_define
class CdnTarget:
    """One place a site's CDN could be served from.

    ⛔ `kind` is deliberately NOT a `CdnTier` value. A tier is what the edge *is* (`free`, `premium` and `enterprise` are
    all our pool); a target is *whose account it sits on*. Reusing the tier vocabulary would make "move to my own
    account" and "upgrade to premium" the same word.

        Attributes:
            kind (CdnTargetKind): `platform` is Zinn®'s pool — never one row per pool account: which account a pooled site
                lands on is the footprint balancer's decision, and enumerating the pool would leak its shape. It is one row for
                where the site is (or "let us choose"), plus, on the Footprint-Free line, one row per pool **network** this site
                can be moved onto (`pins_vendor: true`), as V1's CDN tab offered. `own` is one row **per account you have
                connected**. `passthrough` is an edge you run yourself.
            account_id (None | UUID): The connected account this row names. `null` for the pool, for passthrough, and for
                the single explanatory row shown to a customer who has connected nothing.
            label (str): Your own name for the account. ⛔ **Not translated** — you typed it. Two rows both reading
                "Cloudflare" is not a choice; "CF — client work" and "CF — personal" is.
            vendor (str):
            available (bool): Whether a move to this target could be attempted right now.
            reason (str): Why not, as a machine key — `already_current`, `credential_unusable`, `account_disabled`,
                `no_own_account`, `line_is_platform_managed` (retired, no longer returned), `dns_not_proxied` (the pool row of a
                site whose domain's DNS is on our nameservers: no edge is in front of it yet, so it is neither current nor
                choosable; a support ticket moves it), or `edge_certificate_unsupported` (a pool network that cannot be given
                the certificate covering a platform preview address, so visitors would get a certificate error there), or
                `preview_host` (the passthrough row of a site on its platform preview address: that address is a record in our
                zone, so it cannot be pointed at your own CDN; add your own domain first, and `startSiteCdnSwap` refuses it with
                `refusal.cdn.passthroughNeedsOwnDomain`). A pool network whose every account is full (our ceiling or the
                vendor's own resource quota) is not listed at all, and is listed again once it has room. Empty when `available`.
                ⛔ A key rather than a sentence, because the sentence is rendered in your language by the client.
            is_current (bool):
            changes_nameservers (bool): Whether moving here changes the domain's **nameservers**, so your registrar must be
                updated (or we update it, when the domain is registered with us). ⭐ True for a zone-owning CDN even when the
                vendor is unchanged: Cloudflare assigns a nameserver pair per **account**.
            needs_footprint_ack (bool): Whether `footprint_acknowledged` is required to move here — every site on one
                account can be linked to every other on it.
            credential_status (str): The account's last probe verdict, for a row that says it cannot be used. Empty for the
                pool and for passthrough — our pool's credential health is not something you can act on.
            pins_vendor (bool | Unset): `True` on a `platform` row that names ONE pool network (`vendor`): choosing it sends
                `to_vendor` on `CdnSwapRequest`. `false` everywhere else.
            vendor_label (str | Unset): The network's customer-facing name from the platform's one name map (the same names
                the create wizard and the CDN tab print; DNS networks by their real name). Empty when the row names no vendor. A
                brand name, so not translated.
            settings_carry (CdnSettingsCarryPlan | None | Unset): Which of the current network's settings move to this
                target and which cannot, shown before the move is confirmed. `null` when either network is not known
                (passthrough, a pool row that leaves the network to the balancer, the row that serves the site now).
    """

    kind: CdnTargetKind
    account_id: None | UUID
    label: str
    vendor: str
    available: bool
    reason: str
    is_current: bool
    changes_nameservers: bool
    needs_footprint_ack: bool
    credential_status: str
    pins_vendor: bool | Unset = UNSET
    vendor_label: str | Unset = UNSET
    settings_carry: CdnSettingsCarryPlan | None | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        from ..models.cdn_settings_carry_plan import CdnSettingsCarryPlan  # noqa: PLC0415

        kind = self.kind.value

        account_id: None | str
        if isinstance(self.account_id, UUID):
            account_id = str(self.account_id)
        else:
            account_id = self.account_id

        label = self.label

        vendor = self.vendor

        available = self.available

        reason = self.reason

        is_current = self.is_current

        changes_nameservers = self.changes_nameservers

        needs_footprint_ack = self.needs_footprint_ack

        credential_status = self.credential_status

        pins_vendor = self.pins_vendor

        vendor_label = self.vendor_label

        settings_carry: dict[str, Any] | None | Unset
        if isinstance(self.settings_carry, Unset):
            settings_carry = UNSET
        elif isinstance(self.settings_carry, CdnSettingsCarryPlan):
            settings_carry = self.settings_carry.to_dict()
        else:
            settings_carry = self.settings_carry

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "kind": kind,
                "account_id": account_id,
                "label": label,
                "vendor": vendor,
                "available": available,
                "reason": reason,
                "is_current": is_current,
                "changes_nameservers": changes_nameservers,
                "needs_footprint_ack": needs_footprint_ack,
                "credential_status": credential_status,
            }
        )
        if pins_vendor is not UNSET:
            field_dict["pins_vendor"] = pins_vendor
        if vendor_label is not UNSET:
            field_dict["vendor_label"] = vendor_label
        if settings_carry is not UNSET:
            field_dict["settings_carry"] = settings_carry

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.cdn_settings_carry_plan import CdnSettingsCarryPlan  # noqa: PLC0415

        d = dict(src_dict)
        kind = CdnTargetKind(d.pop("kind"))

        def _parse_account_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                account_id_type_0 = UUID(data)

                return account_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        account_id = _parse_account_id(d.pop("account_id"))

        label = d.pop("label")

        vendor = d.pop("vendor")

        available = d.pop("available")

        reason = d.pop("reason")

        is_current = d.pop("is_current")

        changes_nameservers = d.pop("changes_nameservers")

        needs_footprint_ack = d.pop("needs_footprint_ack")

        credential_status = d.pop("credential_status")

        pins_vendor = d.pop("pins_vendor", UNSET)

        vendor_label = d.pop("vendor_label", UNSET)

        def _parse_settings_carry(data: object) -> CdnSettingsCarryPlan | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                settings_carry_type_0 = CdnSettingsCarryPlan.from_dict(data)

                return settings_carry_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(CdnSettingsCarryPlan | None | Unset, data)

        settings_carry = _parse_settings_carry(d.pop("settings_carry", UNSET))

        cdn_target = cls(
            kind=kind,
            account_id=account_id,
            label=label,
            vendor=vendor,
            available=available,
            reason=reason,
            is_current=is_current,
            changes_nameservers=changes_nameservers,
            needs_footprint_ack=needs_footprint_ack,
            credential_status=credential_status,
            pins_vendor=pins_vendor,
            vendor_label=vendor_label,
            settings_carry=settings_carry,
        )

        return cdn_target
