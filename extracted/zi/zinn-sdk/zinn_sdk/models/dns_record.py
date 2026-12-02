from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.dns_record_drift import DnsRecordDrift
from ..models.dns_record_owner import DnsRecordOwner
from ..models.dns_record_type import DnsRecordType
from ..types import UNSET, Unset

T = TypeVar("T", bound="DnsRecord")


@_attrs_define
class DnsRecord:
    """A DNS resource record in a domain's hosted zone.

    Attributes:
        id (str): The provider-assigned record id.
        name (str): The record name — `@` for the apex, or a relative/absolute host. Example: www.
        type_ (DnsRecordType): A DNS resource-record type the shared editor supports (docs/31 §5.2). Not every provider
            holds every type: the record list's `supported_types` names the ones this zone's provider can hold, and a write
            of any other type is refused with `422` (`refusal.dns.typeNotSupported`). `DS` is not here because it lives in
            the parent zone (the registrar's DNSSEC call); `SOA` is the provider's own.

            Value grammar for the structured types (stored in one canonical spelling): `SRV` `weight port target` with
            `priority`; `CAA` `flags tag "value"` (tag `issue`, `issuewild`, `iodef`, `issuemail`, `issuevmc`,
            `contactemail`, `contactphone`); `TLSA` `usage selector matching-type hex`; `PTR` a host name; `SVCB`/`HTTPS`
            `target key=value …` with `priority` as the SvcPriority (`0` = alias mode, target only; `.` = the owner name
            itself).
        value (str): The record value (target/content). Example: 203.0.113.10.
        ttl (int): Time-to-live in seconds. `1` means automatic (the provider chooses).
        owner (DnsRecordOwner): Who may change this record. `platform` means the platform created it and converges it —
            the A/AAAA record at the apex or `www` that points the domain at the hosting we run for it. Editing one would
            point the domain away from the hosting the customer is paying for and deleting one would take the site offline,
            so both are refused with `409 PLATFORM_RECORD`; a client should render the record read-only rather than offering
            an action that will be refused.

            On a **parked** domain (no site attached) the apex and `www` carry only the holding page, and only a record
            pointing at a holding-page address is `platform`. The customer may edit it to their own IP or add their own
            A/AAAA at that name — the holding-page records there are then removed — but deleting it is refused with `409
            PLATFORM_RECORD`, because the holding page would only return.

            `customer` means the record is theirs — created at the provider or in our dashboard. We read it, we display it,
            and we never rewrite or delete it. **Anything we did not create is `customer`**, which is the safe direction:
            guessing the other way is how a reconcile deletes a customer's `MX`.

            On the Footprint-Free line the platform's address records are not returned at all (they publish the shared fleet
            IP, the strongest footprint signal), so a client on that line will only ever see `customer`. Example: customer.
        priority (int | None | Unset): Priority for MX (preference), SRV (priority) and SVCB/HTTPS (SvcPriority, `0` =
            alias mode); null otherwise.
        proxied (bool | None | Unset): Whether this record is served through the provider's HTTP proxy — Cloudflare's
            **orange cloud**. Applies to `A` and `AAAA`; providers without a proxy ignore it.

            ⛔⛔ **Three states, and `null` is not "off".** `null` means *no per-record opinion* — the organisation's default
            applies — and it is what every record created before this field existed means. `true`/`false` is a decision
            about this record, and an explicit `false` is honoured even when the organisation's default is on, so *"leave
            this one grey"* cannot be silently overruled.

            ⭐ This is what lets one zone mix proxied and unproxied `A` records. It matters most for **footprint-free
            hosting**: an unproxied record publishes the shared origin IP of the box the site sits on, which is the
            footprint the product line exists to remove — while a *proxied* mail host is undeliverable, because the proxy
            carries HTTP and HTTPS only.

            ⚠️ **A record that an `MX` in the same zone points at is never proxied**, whatever is requested here, and the
            response will show `false` for it. That refusal is deliberate: orange-clouding a mail host does not degrade
            delivery, it ends it.
        drift (DnsRecordDrift | Unset): What the last reconcile found about a **platform-owned** record at the provider,
            or `null` when the provider agrees with us (the overwhelmingly common case).

            `changed` — a record with this name and type is at the provider with a different
            value. `deleted` — nothing with this name and type is at the provider any more.

            ⛔ Reported, **never auto-healed** (`docs/89` §1). A platform record a human
            deliberately changed at the provider is a decision to surface to the customer or
            operator; silently converging it back is the same defect in the opposite
            direction. Only platform-owned records can drift by construction — a customer
            record changing is not divergence, it is the customer using their own DNS.
    """

    id: str
    name: str
    type_: DnsRecordType
    value: str
    ttl: int
    owner: DnsRecordOwner
    priority: int | None | Unset = UNSET
    proxied: bool | None | Unset = UNSET
    drift: DnsRecordDrift | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = self.id

        name = self.name

        type_ = self.type_.value

        value = self.value

        ttl = self.ttl

        owner = self.owner.value

        priority: int | None | Unset
        if isinstance(self.priority, Unset):
            priority = UNSET
        else:
            priority = self.priority

        proxied: bool | None | Unset
        if isinstance(self.proxied, Unset):
            proxied = UNSET
        else:
            proxied = self.proxied

        drift: str | Unset = UNSET
        if not isinstance(self.drift, Unset):
            drift = self.drift.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "name": name,
                "type": type_,
                "value": value,
                "ttl": ttl,
                "owner": owner,
            }
        )
        if priority is not UNSET:
            field_dict["priority"] = priority
        if proxied is not UNSET:
            field_dict["proxied"] = proxied
        if drift is not UNSET:
            field_dict["drift"] = drift

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = d.pop("id")

        name = d.pop("name")

        type_ = DnsRecordType(d.pop("type"))

        value = d.pop("value")

        ttl = d.pop("ttl")

        owner = DnsRecordOwner(d.pop("owner"))

        def _parse_priority(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        priority = _parse_priority(d.pop("priority", UNSET))

        def _parse_proxied(data: object) -> bool | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(bool | None | Unset, data)

        proxied = _parse_proxied(d.pop("proxied", UNSET))

        _drift = d.pop("drift", UNSET)
        drift: DnsRecordDrift | Unset
        if isinstance(_drift, Unset):
            drift = UNSET
        else:
            drift = DnsRecordDrift(_drift)

        dns_record = cls(
            id=id,
            name=name,
            type_=type_,
            value=value,
            ttl=ttl,
            owner=owner,
            priority=priority,
            proxied=proxied,
            drift=drift,
        )

        dns_record.additional_properties = d
        return dns_record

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
