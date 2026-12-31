from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.domain_attach_state import DomainAttachState
from ..models.domain_ownership_mode import DomainOwnershipMode
from ..models.domain_renewal_blocker_type_1 import DomainRenewalBlockerType1
from ..models.domain_renewal_blocker_type_2_type_1 import DomainRenewalBlockerType2Type1
from ..models.domain_renewal_blocker_type_3_type_1 import DomainRenewalBlockerType3Type1
from ..models.domain_status import DomainStatus
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.delegation import Delegation


T = TypeVar("T", bound="ConnectedDomain")


@_attrs_define
class ConnectedDomain:
    """A newly connected domain, plus the delegation to set at its registrar.

    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time. Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        org_id (UUID): UUIDv7 identifier — sortable by creation time. Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        fqdn (str): A fully-qualified DNS hostname, lowercase, no trailing dot. Its ending must be a real top-level
            domain (a public suffix such as com or co.uk; the reserved example, test and invalid are also accepted).
            Example: acme.example.com.
        sld (str):  Example: acme.
        tld (str):  Example: com.
        ownership_mode (DomainOwnershipMode):
        status (DomainStatus): A domain's lifecycle state.
        auto_renew (bool):
        renew_years (int):
        nameservers (list[str]): On a `connected` domain this is the nameserver pair we EXPECT the customer to set at
            their registrar, not what the registry answers; `delegation_state` is the observed answer.
        created_at (datetime.datetime):
        delegation (Delegation): Where a domain's DNS delegation actually points. Several observations, not one boolean,
            because they answer different questions and collapsing them hides the only one that means the domain is live.

            ⛔ **Key off `state`, not `detected`.** `detected` is a boolean and therefore cannot express "we could not tell",
            which is a real and common third answer that leads a customer to the opposite action from "not delegated".
            `detected` and `live` are kept for existing clients and mean exactly what they always did.
        product_line (str | Unset): The product line this domain was created on. **Not decoration** — it is what decides
            whether the shared fleet A/AAAA records are hidden from the customer (register #93), so the dashboard gates its
            record editor on it and **fails closed when it is absent**. Omitted for weeks, which meant a connected domain
            with no linked site could never resolve a line and the editor refused to offer A/AAAA at all — on exactly the
            customers who came to point a domain at their server. Example: mainstream.
        registered_at (datetime.datetime | None | Unset):
        expires_at (datetime.datetime | None | Unset):
        renewal_blocker (DomainRenewalBlockerType1 | DomainRenewalBlockerType2Type1 | DomainRenewalBlockerType3Type1 |
            None | Unset): Why this domain will NOT renew at expiry with nobody acting, or `null` when it will.
            `auto_renew_off`: auto-renew is switched off. `not_in_good_standing`: auto-renew is on but the account is not in
            good standing, so the platform will not spend on it. `no_payment_method`: auto-renew is on and the account is in
            good standing, but there is no chargeable stored payment method (for example a customer who pays once at
            checkout) and wallet credit does not cover the renewal's taxed total (when it does, the domain renews from
            credit and reads `null`). A platform claim or a staff organisation renews at the platform's expense and reads
            `null`.
        pending_renewal_order_id (None | Unset | UUID): The automatic renewal's still-unpaid order for the current
            period, or null. Set only when `renewal_blocker` is `no_payment_method`. "Renew now" pays this order, so a
            customer acting by hand never buys a second renewal of the same period.
        registrar_lock (bool | Unset):
        privacy_enabled (bool | Unset):
        dnssec_enabled (bool | Unset):
        site_id (None | Unset | UUID): The site this domain points at, if any.
        renews_with_us (bool | Unset): Whether the platform renews this domain, so `auto_renew` and `expires_at` are its
            own. True for a registered domain and for a `connected` .id domain held in our managed account; false for a
            domain that renews at another registrar.
        transfer_sent_at (datetime.datetime | None | Unset): While a transfer-in is open (`ownership_mode` =
            `transferring_in`), when the registrar accepted the transfer request ("with the registrar since" a date).
            Rewritten when a retry sends a new request. Null on every other domain, and on a transfer sent before this was
            recorded.
        delegation_state (None | str | Unset): What we last observed about where this domain delegates (`delegated`,
            `not_delegated`, `pending`, `unknown`, ...), or null when it has never been checked.
        site_serves (bool | Unset): True when the linked site really answers on this name (its primary domain or an
            alias). False for an unlinked domain, and for one whose move onto the site has not completed.
        origin_served (bool | None | Unset): Whether the public name reached our origin on the last reach probe (a nonce
            in the site's docroot fetched through the name). `site_serves` is the site's configuration; this is a visitor's
            reach. Null when never asked (no site, or delegated to our own zone, where delegation already answers it).
        attach_state (DomainAttachState | Unset): The one state a customer is shown for a domain (engine
            `domains.attach_state`), in ladder order: `not_attached` (no site serves the name, none has it added, and no
            running domain change is attaching it), `getting_certificate` (attached AND this site's own probe token came
            back through the name, measured per site and name; a DNS answer alone, such as a Cloudflare address, never
            counts: a certificate is the only step left) or `live` (that probe plus a verifying TLS handshake),
            `nameservers_elsewhere` (we gave it our nameservers and the real public delegation is another provider's),
            `no_address_record` (the resolver answered, NXDOMAIN or empty, and no A/AAAA record lands on us), `unknown` (a
            leg could not be read, including a failed DNS lookup; never a verdict). A name a running domain change is
            attaching has the same state here as in `getSiteRenameStatus.domain_state`.
        observed_nameservers (list[str] | None | Unset): The delegation the public DNS answered at the last probe, or
            null when never read. `nameservers` is the pair we asked for; this is the pair in use.
        updated_at (datetime.datetime | Unset):
    """

    id: UUID
    org_id: UUID
    fqdn: str
    sld: str
    tld: str
    ownership_mode: DomainOwnershipMode
    status: DomainStatus
    auto_renew: bool
    renew_years: int
    nameservers: list[str]
    created_at: datetime.datetime
    delegation: Delegation
    product_line: str | Unset = UNSET
    registered_at: datetime.datetime | None | Unset = UNSET
    expires_at: datetime.datetime | None | Unset = UNSET
    renewal_blocker: (
        DomainRenewalBlockerType1 | DomainRenewalBlockerType2Type1 | DomainRenewalBlockerType3Type1 | None | Unset
    ) = UNSET
    pending_renewal_order_id: None | Unset | UUID = UNSET
    registrar_lock: bool | Unset = UNSET
    privacy_enabled: bool | Unset = UNSET
    dnssec_enabled: bool | Unset = UNSET
    site_id: None | Unset | UUID = UNSET
    renews_with_us: bool | Unset = UNSET
    transfer_sent_at: datetime.datetime | None | Unset = UNSET
    delegation_state: None | str | Unset = UNSET
    site_serves: bool | Unset = UNSET
    origin_served: bool | None | Unset = UNSET
    attach_state: DomainAttachState | Unset = UNSET
    observed_nameservers: list[str] | None | Unset = UNSET
    updated_at: datetime.datetime | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        org_id = str(self.org_id)

        fqdn = self.fqdn

        sld = self.sld

        tld = self.tld

        ownership_mode = self.ownership_mode.value

        status = self.status.value

        auto_renew = self.auto_renew

        renew_years = self.renew_years

        nameservers = self.nameservers

        created_at = self.created_at.isoformat()

        delegation = self.delegation.to_dict()

        product_line = self.product_line

        registered_at: None | str | Unset
        if isinstance(self.registered_at, Unset):
            registered_at = UNSET
        elif isinstance(self.registered_at, datetime.datetime):
            registered_at = self.registered_at.isoformat()
        else:
            registered_at = self.registered_at

        expires_at: None | str | Unset
        if isinstance(self.expires_at, Unset):
            expires_at = UNSET
        elif isinstance(self.expires_at, datetime.datetime):
            expires_at = self.expires_at.isoformat()
        else:
            expires_at = self.expires_at

        renewal_blocker: None | str | Unset
        if isinstance(self.renewal_blocker, Unset):
            renewal_blocker = UNSET
        elif isinstance(self.renewal_blocker, DomainRenewalBlockerType1):
            renewal_blocker = self.renewal_blocker.value
        elif isinstance(self.renewal_blocker, DomainRenewalBlockerType2Type1):
            renewal_blocker = self.renewal_blocker.value
        elif isinstance(self.renewal_blocker, DomainRenewalBlockerType3Type1):
            renewal_blocker = self.renewal_blocker.value
        else:
            renewal_blocker = self.renewal_blocker

        pending_renewal_order_id: None | str | Unset
        if isinstance(self.pending_renewal_order_id, Unset):
            pending_renewal_order_id = UNSET
        elif isinstance(self.pending_renewal_order_id, UUID):
            pending_renewal_order_id = str(self.pending_renewal_order_id)
        else:
            pending_renewal_order_id = self.pending_renewal_order_id

        registrar_lock = self.registrar_lock

        privacy_enabled = self.privacy_enabled

        dnssec_enabled = self.dnssec_enabled

        site_id: None | str | Unset
        if isinstance(self.site_id, Unset):
            site_id = UNSET
        elif isinstance(self.site_id, UUID):
            site_id = str(self.site_id)
        else:
            site_id = self.site_id

        renews_with_us = self.renews_with_us

        transfer_sent_at: None | str | Unset
        if isinstance(self.transfer_sent_at, Unset):
            transfer_sent_at = UNSET
        elif isinstance(self.transfer_sent_at, datetime.datetime):
            transfer_sent_at = self.transfer_sent_at.isoformat()
        else:
            transfer_sent_at = self.transfer_sent_at

        delegation_state: None | str | Unset
        if isinstance(self.delegation_state, Unset):
            delegation_state = UNSET
        else:
            delegation_state = self.delegation_state

        site_serves = self.site_serves

        origin_served: bool | None | Unset
        if isinstance(self.origin_served, Unset):
            origin_served = UNSET
        else:
            origin_served = self.origin_served

        attach_state: str | Unset = UNSET
        if not isinstance(self.attach_state, Unset):
            attach_state = self.attach_state.value

        observed_nameservers: list[str] | None | Unset
        if isinstance(self.observed_nameservers, Unset):
            observed_nameservers = UNSET
        elif isinstance(self.observed_nameservers, list):
            observed_nameservers = self.observed_nameservers

        else:
            observed_nameservers = self.observed_nameservers

        updated_at: str | Unset = UNSET
        if not isinstance(self.updated_at, Unset):
            updated_at = self.updated_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "org_id": org_id,
                "fqdn": fqdn,
                "sld": sld,
                "tld": tld,
                "ownership_mode": ownership_mode,
                "status": status,
                "auto_renew": auto_renew,
                "renew_years": renew_years,
                "nameservers": nameservers,
                "created_at": created_at,
                "delegation": delegation,
            }
        )
        if product_line is not UNSET:
            field_dict["product_line"] = product_line
        if registered_at is not UNSET:
            field_dict["registered_at"] = registered_at
        if expires_at is not UNSET:
            field_dict["expires_at"] = expires_at
        if renewal_blocker is not UNSET:
            field_dict["renewal_blocker"] = renewal_blocker
        if pending_renewal_order_id is not UNSET:
            field_dict["pending_renewal_order_id"] = pending_renewal_order_id
        if registrar_lock is not UNSET:
            field_dict["registrar_lock"] = registrar_lock
        if privacy_enabled is not UNSET:
            field_dict["privacy_enabled"] = privacy_enabled
        if dnssec_enabled is not UNSET:
            field_dict["dnssec_enabled"] = dnssec_enabled
        if site_id is not UNSET:
            field_dict["site_id"] = site_id
        if renews_with_us is not UNSET:
            field_dict["renews_with_us"] = renews_with_us
        if transfer_sent_at is not UNSET:
            field_dict["transfer_sent_at"] = transfer_sent_at
        if delegation_state is not UNSET:
            field_dict["delegation_state"] = delegation_state
        if site_serves is not UNSET:
            field_dict["site_serves"] = site_serves
        if origin_served is not UNSET:
            field_dict["origin_served"] = origin_served
        if attach_state is not UNSET:
            field_dict["attach_state"] = attach_state
        if observed_nameservers is not UNSET:
            field_dict["observed_nameservers"] = observed_nameservers
        if updated_at is not UNSET:
            field_dict["updated_at"] = updated_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.delegation import Delegation  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        org_id = UUID(d.pop("org_id"))

        fqdn = d.pop("fqdn")

        sld = d.pop("sld")

        tld = d.pop("tld")

        ownership_mode = DomainOwnershipMode(d.pop("ownership_mode"))

        status = DomainStatus(d.pop("status"))

        auto_renew = d.pop("auto_renew")

        renew_years = d.pop("renew_years")

        nameservers = cast(list[str], d.pop("nameservers"))

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        delegation = Delegation.from_dict(d.pop("delegation"))

        product_line = d.pop("product_line", UNSET)

        def _parse_registered_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                registered_at_type_0 = datetime.datetime.fromisoformat(data)

                return registered_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        registered_at = _parse_registered_at(d.pop("registered_at", UNSET))

        def _parse_expires_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                expires_at_type_0 = datetime.datetime.fromisoformat(data)

                return expires_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        expires_at = _parse_expires_at(d.pop("expires_at", UNSET))

        def _parse_renewal_blocker(
            data: object,
        ) -> DomainRenewalBlockerType1 | DomainRenewalBlockerType2Type1 | DomainRenewalBlockerType3Type1 | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                componentsschemas_domain_renewal_blocker_type_1 = DomainRenewalBlockerType1(data)

                return componentsschemas_domain_renewal_blocker_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                componentsschemas_domain_renewal_blocker_type_2_type_1 = DomainRenewalBlockerType2Type1(data)

                return componentsschemas_domain_renewal_blocker_type_2_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                componentsschemas_domain_renewal_blocker_type_3_type_1 = DomainRenewalBlockerType3Type1(data)

                return componentsschemas_domain_renewal_blocker_type_3_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(
                DomainRenewalBlockerType1
                | DomainRenewalBlockerType2Type1
                | DomainRenewalBlockerType3Type1
                | None
                | Unset,
                data,
            )

        renewal_blocker = _parse_renewal_blocker(d.pop("renewal_blocker", UNSET))

        def _parse_pending_renewal_order_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                pending_renewal_order_id_type_0 = UUID(data)

                return pending_renewal_order_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        pending_renewal_order_id = _parse_pending_renewal_order_id(d.pop("pending_renewal_order_id", UNSET))

        registrar_lock = d.pop("registrar_lock", UNSET)

        privacy_enabled = d.pop("privacy_enabled", UNSET)

        dnssec_enabled = d.pop("dnssec_enabled", UNSET)

        def _parse_site_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                site_id_type_0 = UUID(data)

                return site_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        site_id = _parse_site_id(d.pop("site_id", UNSET))

        renews_with_us = d.pop("renews_with_us", UNSET)

        def _parse_transfer_sent_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                transfer_sent_at_type_0 = datetime.datetime.fromisoformat(data)

                return transfer_sent_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        transfer_sent_at = _parse_transfer_sent_at(d.pop("transfer_sent_at", UNSET))

        def _parse_delegation_state(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        delegation_state = _parse_delegation_state(d.pop("delegation_state", UNSET))

        site_serves = d.pop("site_serves", UNSET)

        def _parse_origin_served(data: object) -> bool | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(bool | None | Unset, data)

        origin_served = _parse_origin_served(d.pop("origin_served", UNSET))

        _attach_state = d.pop("attach_state", UNSET)
        attach_state: DomainAttachState | Unset
        if isinstance(_attach_state, Unset):
            attach_state = UNSET
        else:
            attach_state = DomainAttachState(_attach_state)

        def _parse_observed_nameservers(data: object) -> list[str] | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, list):
                    raise TypeError()
                observed_nameservers_type_0 = cast(list[str], data)

                return observed_nameservers_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(list[str] | None | Unset, data)

        observed_nameservers = _parse_observed_nameservers(d.pop("observed_nameservers", UNSET))

        _updated_at = d.pop("updated_at", UNSET)
        updated_at: datetime.datetime | Unset
        if isinstance(_updated_at, Unset):
            updated_at = UNSET
        else:
            updated_at = datetime.datetime.fromisoformat(_updated_at)

        connected_domain = cls(
            id=id,
            org_id=org_id,
            fqdn=fqdn,
            sld=sld,
            tld=tld,
            ownership_mode=ownership_mode,
            status=status,
            auto_renew=auto_renew,
            renew_years=renew_years,
            nameservers=nameservers,
            created_at=created_at,
            delegation=delegation,
            product_line=product_line,
            registered_at=registered_at,
            expires_at=expires_at,
            renewal_blocker=renewal_blocker,
            pending_renewal_order_id=pending_renewal_order_id,
            registrar_lock=registrar_lock,
            privacy_enabled=privacy_enabled,
            dnssec_enabled=dnssec_enabled,
            site_id=site_id,
            renews_with_us=renews_with_us,
            transfer_sent_at=transfer_sent_at,
            delegation_state=delegation_state,
            site_serves=site_serves,
            origin_served=origin_served,
            attach_state=attach_state,
            observed_nameservers=observed_nameservers,
            updated_at=updated_at,
        )

        connected_domain.additional_properties = d
        return connected_domain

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
