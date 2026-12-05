from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.delegation_answered_by import DelegationAnsweredBy
from ..models.delegation_dns_advice import DelegationDnsAdvice
from ..models.delegation_state import DelegationState
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.delegation_dns_actions_item import DelegationDnsActionsItem
    from ..models.delegation_mail_mismatch_type_1 import DelegationMailMismatchType1


T = TypeVar("T", bound="Delegation")


@_attrs_define
class Delegation:
    """Where a domain's DNS delegation actually points. Several observations, not one boolean, because they answer
    different questions and collapsing them hides the only one that means the domain is live.

    ⛔ **Key off `state`, not `detected`.** `detected` is a boolean and therefore cannot express "we could not tell",
    which is a real and common third answer that leads a customer to the opposite action from "not delegated".
    `detected` and `live` are kept for existing clients and mean exactly what they always did.

        Attributes:
            expected (list[str]): The delegation we ask the customer to set at their registrar. Resolved **per domain**,
                from the zone's own nameservers where the provider assigns them — Cloudflare issues each zone its own pair, so
                this is not a platform constant. Example: ['ns1.zinndigital.com', 'ns2.zinndigital.com'].
            nameservers (list[str]): Where the domain delegates right now, as the public internet sees it — which is what
                the customer compares against `expected` to know what to change. Example: ['ns1.zinndigital.com',
                'ns2.zinndigital.com'].
            detected (bool): Whether the domain's **public** NS records include the nameservers we asked for, resolved from
                a public recursive resolver. This — not our configuration and not the DNS vendor's own flag — is what "live"
                means.
            live (bool): Whether the domain is being served by us right now.
            state (DelegationState): The four-valued answer, and the field a client should render from. `delegated` — every
                nameserver we asked for is present. `not_delegated` — we hold this domain's zone, we got a real answer, and our
                nameservers are not in it (an unregistered name counts); this is the one state that IS an instruction to go and
                change something. `external` — the domain resolves to real nameservers that are not the pair we predicted, **and
                the pair we predicted was a guess** because we hold no zone of our own for this name; its DNS is somewhere else
                on purpose, so render it as information plus an offer to move it, never as a fault. `unknown` — nobody would
                tell us; this is **never** an instruction to change anything, and a `200` carries it only when a domain last
                seen delegated could not be re-checked.

                ⛔ `external` exists because `not_delegated` was being reported for correctly delegated domains: our own
                Cloudflare-served zones were compared against the platform nameserver constant, which they can never match, and
                the screen then instructed the customer to replace working nameservers.
            answered_by (DelegationAnsweredBy): Who answered. `resolver` is a public recursive resolver — what the internet
                sees. `registry` is the registry's own RDAP record, used as a fallback when the resolver says nothing and as
                corroboration before we ever tell a customer their domain has left us.
            checked_at (datetime.datetime | None): When this reading was taken.
            last_delegated_at (datetime.datetime | None): When we last saw this domain delegated to us. Null means it never
                has been — which is what separates "waiting for you" from "this stopped working".
            next_check_at (datetime.datetime | None): When the background poller will look again, so a client can wait
                rather than poll blind. Null once the domain is live or the poller has given up.
            drifted (bool): This domain was delegated to us and positively is not any more. A warning about something that
                broke, not a step still to do.
            served_by_us (bool | None | Unset): Whether a one-time token placed in the site's files on our servers came back
                when fetched through the domain's PUBLIC name — the only reading that can say the domain reaches us from behind
                the customer's own CDN proxy, where nameservers and addresses hide the origin. `null` means not asked: the
                domain has no site, the site is not on our servers, or it is delegated to our own zone (where `state` already
                answers). ⛔ Never inferred from a matching page title.
            served_checked_at (datetime.datetime | None | Unset): When `served_by_us` was last measured, or null for never.
            www_resolves (bool | None | Unset): Whether `www.` in front of the domain has any public address. `null` means
                the lookup did not answer, never that the name is missing.
            dns_actions (list[DelegationDnsActionsItem] | Unset): Records the customer must add at THEIR DNS provider,
                exactly as written — only for a domain whose DNS we do not run (in a zone delegated to us, the platform
                publishes the record itself). Empty when nothing is needed.
            mail_measured (bool | Unset): Whether the domain's published mail (MX, SPF) has been read yet. While false, a
                `mail_mismatch` of `null` means NOT CHECKED, not "matches" — a client shows that beside any nameserver
                instruction rather than presenting it as verified.
            mail_mismatch (DelegationMailMismatchType1 | None | Unset): Present when the mail our copy of this domain's DNS
                would serve differs from the mail the domain publishes today — so changing nameservers to `expected` would
                change where its mail goes. A client must NOT tell the customer to change nameservers while this is set, with
                ONE exception (P2b-021): `kind: sending` with `has_mx: false` is a sending record (SPF) difference on a domain
                with no mail server on either side; no mail moves, `dns_advice` may then be `nameservers`, and a client shows
                the SPF difference as a note beside the instruction instead of a mail-delivery warning. `null` when they agree,
                when the domain is already delegated to us, or when the published mail has not been measured yet.
                `zone_mx`/`zone_spf` include a record the customer created, changed or deleted through
                `/v1/domains/{domainId}/dns/records` (or the `dns_record_*` MCP tools) as soon as that write returns, not after
                the next reconcile.
            dns_advice (DelegationDnsAdvice | Unset): Whether the customer may be told to change this domain's nameservers
                to `expected` at all (Q464). `keep_dns`: a partner moved the site here and the domain's DNS stays where it is
                for good, so a client must never ask for, or offer, a nameserver change. `records`: our copy of the zone is not
                ready to take the domain over (it would move the domain's mail, or it holds no record that would serve the
                domain), so a client must not ask for a nameserver change yet. `nameservers`: the instruction may be given.
                Decided by the engine on every read, from local state only.
            expected_ready (bool | None | Unset): `false` when the nameserver pair we hold for this domain serves no zone
                for it: the DNS provider dropped a zone that was never activated. `expected` is then empty and `dns_advice` is
                `records`, so a dead pair is never shown. Offer `POST /v1/domains/{domainId}/delegation/fresh-nameservers`
                instead. `null` when the domain is delegated to us, has no pair, or has not been measured.
            zone_removed_at (datetime.datetime | None | Unset): Owner order 1107#22. When our DNS zone for this domain was
                REMOVED because the domain was never delegated to it within the grace period (30 days; the daily `zinn-dns-zone-
                gc` sweep re-checks the public nameservers right before each delete). `expected_ready` is then `false` and
                `expected` empty. Our copy of the zone's records is kept: offer "Regenerate DNS zone", which is `POST
                /v1/domains/{domainId}/delegation/fresh-nameservers` (it re-creates the zone with those records and answers the
                new pair). `null` when the zone is live.
    """

    expected: list[str]
    nameservers: list[str]
    detected: bool
    live: bool
    state: DelegationState
    answered_by: DelegationAnsweredBy
    checked_at: datetime.datetime | None
    last_delegated_at: datetime.datetime | None
    next_check_at: datetime.datetime | None
    drifted: bool
    served_by_us: bool | None | Unset = UNSET
    served_checked_at: datetime.datetime | None | Unset = UNSET
    www_resolves: bool | None | Unset = UNSET
    dns_actions: list[DelegationDnsActionsItem] | Unset = UNSET
    mail_measured: bool | Unset = UNSET
    mail_mismatch: DelegationMailMismatchType1 | None | Unset = UNSET
    dns_advice: DelegationDnsAdvice | Unset = UNSET
    expected_ready: bool | None | Unset = UNSET
    zone_removed_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.delegation_mail_mismatch_type_1 import DelegationMailMismatchType1  # noqa: PLC0415

        expected = self.expected

        nameservers = self.nameservers

        detected = self.detected

        live = self.live

        state = self.state.value

        answered_by = self.answered_by.value

        checked_at: None | str
        if isinstance(self.checked_at, datetime.datetime):
            checked_at = self.checked_at.isoformat()
        else:
            checked_at = self.checked_at

        last_delegated_at: None | str
        if isinstance(self.last_delegated_at, datetime.datetime):
            last_delegated_at = self.last_delegated_at.isoformat()
        else:
            last_delegated_at = self.last_delegated_at

        next_check_at: None | str
        if isinstance(self.next_check_at, datetime.datetime):
            next_check_at = self.next_check_at.isoformat()
        else:
            next_check_at = self.next_check_at

        drifted = self.drifted

        served_by_us: bool | None | Unset
        if isinstance(self.served_by_us, Unset):
            served_by_us = UNSET
        else:
            served_by_us = self.served_by_us

        served_checked_at: None | str | Unset
        if isinstance(self.served_checked_at, Unset):
            served_checked_at = UNSET
        elif isinstance(self.served_checked_at, datetime.datetime):
            served_checked_at = self.served_checked_at.isoformat()
        else:
            served_checked_at = self.served_checked_at

        www_resolves: bool | None | Unset
        if isinstance(self.www_resolves, Unset):
            www_resolves = UNSET
        else:
            www_resolves = self.www_resolves

        dns_actions: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.dns_actions, Unset):
            dns_actions = []
            for dns_actions_item_data in self.dns_actions:
                dns_actions_item = dns_actions_item_data.to_dict()
                dns_actions.append(dns_actions_item)

        mail_measured = self.mail_measured

        mail_mismatch: dict[str, Any] | None | Unset
        if isinstance(self.mail_mismatch, Unset):
            mail_mismatch = UNSET
        elif isinstance(self.mail_mismatch, DelegationMailMismatchType1):
            mail_mismatch = self.mail_mismatch.to_dict()
        else:
            mail_mismatch = self.mail_mismatch

        dns_advice: str | Unset = UNSET
        if not isinstance(self.dns_advice, Unset):
            dns_advice = self.dns_advice.value

        expected_ready: bool | None | Unset
        if isinstance(self.expected_ready, Unset):
            expected_ready = UNSET
        else:
            expected_ready = self.expected_ready

        zone_removed_at: None | str | Unset
        if isinstance(self.zone_removed_at, Unset):
            zone_removed_at = UNSET
        elif isinstance(self.zone_removed_at, datetime.datetime):
            zone_removed_at = self.zone_removed_at.isoformat()
        else:
            zone_removed_at = self.zone_removed_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "expected": expected,
                "nameservers": nameservers,
                "detected": detected,
                "live": live,
                "state": state,
                "answered_by": answered_by,
                "checked_at": checked_at,
                "last_delegated_at": last_delegated_at,
                "next_check_at": next_check_at,
                "drifted": drifted,
            }
        )
        if served_by_us is not UNSET:
            field_dict["served_by_us"] = served_by_us
        if served_checked_at is not UNSET:
            field_dict["served_checked_at"] = served_checked_at
        if www_resolves is not UNSET:
            field_dict["www_resolves"] = www_resolves
        if dns_actions is not UNSET:
            field_dict["dns_actions"] = dns_actions
        if mail_measured is not UNSET:
            field_dict["mail_measured"] = mail_measured
        if mail_mismatch is not UNSET:
            field_dict["mail_mismatch"] = mail_mismatch
        if dns_advice is not UNSET:
            field_dict["dns_advice"] = dns_advice
        if expected_ready is not UNSET:
            field_dict["expected_ready"] = expected_ready
        if zone_removed_at is not UNSET:
            field_dict["zone_removed_at"] = zone_removed_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.delegation_dns_actions_item import DelegationDnsActionsItem  # noqa: PLC0415
        from ..models.delegation_mail_mismatch_type_1 import DelegationMailMismatchType1  # noqa: PLC0415

        d = dict(src_dict)
        expected = cast(list[str], d.pop("expected"))

        nameservers = cast(list[str], d.pop("nameservers"))

        detected = d.pop("detected")

        live = d.pop("live")

        state = DelegationState(d.pop("state"))

        answered_by = DelegationAnsweredBy(d.pop("answered_by"))

        def _parse_checked_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                checked_at_type_0 = datetime.datetime.fromisoformat(data)

                return checked_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        checked_at = _parse_checked_at(d.pop("checked_at"))

        def _parse_last_delegated_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_delegated_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_delegated_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        last_delegated_at = _parse_last_delegated_at(d.pop("last_delegated_at"))

        def _parse_next_check_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                next_check_at_type_0 = datetime.datetime.fromisoformat(data)

                return next_check_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        next_check_at = _parse_next_check_at(d.pop("next_check_at"))

        drifted = d.pop("drifted")

        def _parse_served_by_us(data: object) -> bool | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(bool | None | Unset, data)

        served_by_us = _parse_served_by_us(d.pop("served_by_us", UNSET))

        def _parse_served_checked_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                served_checked_at_type_0 = datetime.datetime.fromisoformat(data)

                return served_checked_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        served_checked_at = _parse_served_checked_at(d.pop("served_checked_at", UNSET))

        def _parse_www_resolves(data: object) -> bool | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(bool | None | Unset, data)

        www_resolves = _parse_www_resolves(d.pop("www_resolves", UNSET))

        _dns_actions = d.pop("dns_actions", UNSET)
        dns_actions: list[DelegationDnsActionsItem] | Unset = UNSET
        if _dns_actions is not UNSET:
            dns_actions = []
            for dns_actions_item_data in _dns_actions:
                dns_actions_item = DelegationDnsActionsItem.from_dict(dns_actions_item_data)

                dns_actions.append(dns_actions_item)

        mail_measured = d.pop("mail_measured", UNSET)

        def _parse_mail_mismatch(data: object) -> DelegationMailMismatchType1 | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                mail_mismatch_type_1 = DelegationMailMismatchType1.from_dict(data)

                return mail_mismatch_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(DelegationMailMismatchType1 | None | Unset, data)

        mail_mismatch = _parse_mail_mismatch(d.pop("mail_mismatch", UNSET))

        _dns_advice = d.pop("dns_advice", UNSET)
        dns_advice: DelegationDnsAdvice | Unset
        if isinstance(_dns_advice, Unset):
            dns_advice = UNSET
        else:
            dns_advice = DelegationDnsAdvice(_dns_advice)

        def _parse_expected_ready(data: object) -> bool | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(bool | None | Unset, data)

        expected_ready = _parse_expected_ready(d.pop("expected_ready", UNSET))

        def _parse_zone_removed_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                zone_removed_at_type_0 = datetime.datetime.fromisoformat(data)

                return zone_removed_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        zone_removed_at = _parse_zone_removed_at(d.pop("zone_removed_at", UNSET))

        delegation = cls(
            expected=expected,
            nameservers=nameservers,
            detected=detected,
            live=live,
            state=state,
            answered_by=answered_by,
            checked_at=checked_at,
            last_delegated_at=last_delegated_at,
            next_check_at=next_check_at,
            drifted=drifted,
            served_by_us=served_by_us,
            served_checked_at=served_checked_at,
            www_resolves=www_resolves,
            dns_actions=dns_actions,
            mail_measured=mail_measured,
            mail_mismatch=mail_mismatch,
            dns_advice=dns_advice,
            expected_ready=expected_ready,
            zone_removed_at=zone_removed_at,
        )

        delegation.additional_properties = d
        return delegation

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
