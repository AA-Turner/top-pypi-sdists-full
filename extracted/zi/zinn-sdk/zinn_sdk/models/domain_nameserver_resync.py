from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define

from ..models.domain_nameserver_resync_last_outcome import DomainNameserverResyncLastOutcome
from ..models.domain_nameserver_resync_last_trigger import DomainNameserverResyncLastTrigger
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.domain_nameserver_resync_dns_copy_type_0 import DomainNameserverResyncDnsCopyType0


T = TypeVar("T", bound="DomainNameserverResync")


@_attrs_define
class DomainNameserverResync:
    """
    Attributes:
        domain_id (UUID):
        fqdn (str):
        holder (str): `zinn`, `locked`, `connected_unknown`, `none`, or the vendor slug of the linked registrar account
            holding the domain (`godaddy`, `namecheap`, `porkbun`, `namecom`, `gandi`, `spaceship`, `namesilo`, `hostinger`,
            `ovh`).
        has_site (bool): Whether a LIVE site is attached. A link to a deleted site (kept through its restore window)
            reads `false`: the domain is parked and the `POST` takes the "use our nameservers" path, publishing the holder
            page at the apex first.
        has_zone (bool): Whether we hold a DNS zone for this domain. For a domain with no site the `POST` PREPARES that
            zone when this is `false` (a copy of what the domain publishes today, changing nothing at the registrar) and
            switches the domain to it when `true`.
        dns_copy (DomainNameserverResyncDnsCopyType0 | None): What we copied of the domain's live DNS into our zone (a
            transfer-in, or the first "use our nameservers" press). `null` means never copied. `unsupported` lists records
            we SAW at the old DNS but could not copy (`CAA`, `SRV`, a record the provider refused), as `"<TYPE> <name>
            <value>"` — the customer adds these by hand before switching.
        nameservers (list[str]): The last delegation we applied or read (a cache; the registrar is the truth).
        last_synced_at (datetime.datetime | None):
        last_outcome (DomainNameserverResyncLastOutcome): `null` means never resynced. `aligned` moved it; `already` it
            was right; `byo` no connected registrar could move it; `failed` the registrar refused; `unknown` the authority
            could not be read, so nothing was written; `zone_prepared` a domain with no site had its zone on our DNS
            prepared and nothing moved at the registrar yet; `zone_not_answering` our zone was not yet seen answering on its
            own nameservers, so the delegation was NOT switched (a live site must not go dark); `kept_dns` (Q464) a partner
            moved the site here, so its DNS stays where it is and nothing was moved; `deferred` the new nameservers could
            not be asked whether they publish the apex, so nothing moved (the site keeps serving) and the move is retried
            with backoff; `update_fee_required` (W22) the registry charges a fee for this nameserver change, so it is held:
            nothing moved, no fee was accepted, and staff were alerted; `registry_waiting` the registrar was sent the change
            and has not confirmed it (a timeout, a 5xx or an unknown outcome): nothing was refused, and it is retried.
        last_trigger (DomainNameserverResyncLastTrigger):
        rechecking (bool | Unset): `True` when this read found a wait (`zone_not_answering`, `deferred`,
            `registry_waiting`) stamped more than an hour ago and handed it back to the domain's durable resync (at most
            once per five minutes), so the screen shows "checking again" and polls instead of presenting a stale result as
            current.
        started (bool | Unset): Present on the `POST` response only.
    """

    domain_id: UUID
    fqdn: str
    holder: str
    has_site: bool
    has_zone: bool
    dns_copy: DomainNameserverResyncDnsCopyType0 | None
    nameservers: list[str]
    last_synced_at: datetime.datetime | None
    last_outcome: DomainNameserverResyncLastOutcome
    last_trigger: DomainNameserverResyncLastTrigger
    rechecking: bool | Unset = UNSET
    started: bool | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        from ..models.domain_nameserver_resync_dns_copy_type_0 import DomainNameserverResyncDnsCopyType0  # noqa: PLC0415

        domain_id = str(self.domain_id)

        fqdn = self.fqdn

        holder = self.holder

        has_site = self.has_site

        has_zone = self.has_zone

        dns_copy: dict[str, Any] | None
        if isinstance(self.dns_copy, DomainNameserverResyncDnsCopyType0):
            dns_copy = self.dns_copy.to_dict()
        else:
            dns_copy = self.dns_copy

        nameservers = self.nameservers

        last_synced_at: None | str
        if isinstance(self.last_synced_at, datetime.datetime):
            last_synced_at = self.last_synced_at.isoformat()
        else:
            last_synced_at = self.last_synced_at

        last_outcome = self.last_outcome.value

        last_trigger = self.last_trigger.value

        rechecking = self.rechecking

        started = self.started

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "domain_id": domain_id,
                "fqdn": fqdn,
                "holder": holder,
                "has_site": has_site,
                "has_zone": has_zone,
                "dns_copy": dns_copy,
                "nameservers": nameservers,
                "last_synced_at": last_synced_at,
                "last_outcome": last_outcome,
                "last_trigger": last_trigger,
            }
        )
        if rechecking is not UNSET:
            field_dict["rechecking"] = rechecking
        if started is not UNSET:
            field_dict["started"] = started

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.domain_nameserver_resync_dns_copy_type_0 import DomainNameserverResyncDnsCopyType0  # noqa: PLC0415

        d = dict(src_dict)
        domain_id = UUID(d.pop("domain_id"))

        fqdn = d.pop("fqdn")

        holder = d.pop("holder")

        has_site = d.pop("has_site")

        has_zone = d.pop("has_zone")

        def _parse_dns_copy(data: object) -> DomainNameserverResyncDnsCopyType0 | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                dns_copy_type_0 = DomainNameserverResyncDnsCopyType0.from_dict(data)

                return dns_copy_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(DomainNameserverResyncDnsCopyType0 | None, data)

        dns_copy = _parse_dns_copy(d.pop("dns_copy"))

        nameservers = cast(list[str], d.pop("nameservers"))

        def _parse_last_synced_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_synced_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_synced_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        last_synced_at = _parse_last_synced_at(d.pop("last_synced_at"))

        last_outcome = DomainNameserverResyncLastOutcome(d.pop("last_outcome"))

        last_trigger = DomainNameserverResyncLastTrigger(d.pop("last_trigger"))

        rechecking = d.pop("rechecking", UNSET)

        started = d.pop("started", UNSET)

        domain_nameserver_resync = cls(
            domain_id=domain_id,
            fqdn=fqdn,
            holder=holder,
            has_site=has_site,
            has_zone=has_zone,
            dns_copy=dns_copy,
            nameservers=nameservers,
            last_synced_at=last_synced_at,
            last_outcome=last_outcome,
            last_trigger=last_trigger,
            rechecking=rechecking,
            started=started,
        )

        return domain_nameserver_resync
