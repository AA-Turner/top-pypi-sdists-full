from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.mail_provider import MailProvider
from ..models.mail_service_failure_class_type_1 import MailServiceFailureClassType1
from ..models.mail_service_failure_class_type_2_type_1 import MailServiceFailureClassType2Type1
from ..models.mail_service_failure_class_type_3_type_1 import MailServiceFailureClassType3Type1
from ..models.mail_service_inbound_state import MailServiceInboundState
from ..models.mail_service_status import MailServiceStatus
from ..models.mailbox_provisioning import MailboxProvisioning
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.mail_provider_config import MailProviderConfig
    from ..models.mail_service_mailbox_plan_move_type_1 import MailServiceMailboxPlanMoveType1
    from ..models.mail_service_site import MailServiceSite


T = TypeVar("T", bound="MailService")


@_attrs_define
class MailService:
    """A domain's email service. Backend account references are deliberately absent from this schema: our mailboxes run on
    a swappable provider whose name never reaches a customer surface.

        Attributes:
            id (UUID): UUIDv7 identifier — sortable by creation time. Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
            fqdn (str): The domain the mailboxes are on.
            mailbox_provisioning (MailboxProvisioning): Whether **we** pre-create a starter mailbox on this domain.
                `managed` — we make one when the domain is provisioned (the Footprint-Free/PBN line and our own fleet);
                `self_service` — we make nothing and the customer creates their own.

                ⚖️ **Since the owner's ruling of 2026-08-16 this does NOT restrict the customer.** On every line the customer
                creates, renames and deletes their own mailboxes up to `mailbox_limit`. The field is published so a client can
                explain a mailbox nobody asked for. The one address that cannot be deleted or renamed is identified per mailbox
                by `Mailbox.system_managed`, not by this value.

                ⛔ It previously meant "the customer may neither add nor remove any", which is what `managed` reads like and is
                no longer true. A client still branching on it to hide the add button is showing a restriction that no longer
                exists.
            mail_only (bool): **This domain uses us for mail and nothing else** — an active mail service on a hostname no
                website of ours serves.

                Published as one server-side answer because more than one consumer needs it and each deriving it separately
                would drift: malware scanning must exclude these (there is no filesystem to scan, so a verdict would be
                fabricated), and the site panel must not offer hosting controls for something we do not host.

                ⛔ It is **not** simply "`site` is null". A site on the `mail` product line is a bookkeeping row rather than a
                website — that line grants `max_sites: 0` — and is still `mail_only: true`. Deriving it from a null `site` looks
                correct today and stops being correct the moment anything creates such a row.
            status (MailServiceStatus): A mail service's lifecycle state.
            provider (MailProvider): Which provider serves a domain's mail. `custom` is **the reseller's own provider**
                (W40-MAIL, owner ruling 2026-09-06): a white-label reseller sells mail they buy elsewhere, declares its MX / SPF
                / DKIM / autodiscover / client hostnames in `MailProviderConfig`, and we publish exactly that. Nothing is
                defaulted for it.
            mailbox_quota_mb (int): Size of each mailbox in MB, captured when the service was created.
            mailbox_limit (int): Mailboxes allowed on this domain; `-1` is uncapped. Captured when the service was created;
                a later downgrade is enforced against the live plan as well, so the number actually applied is the smaller of
                the two. At the captured limit, granting +10 mailbox packs (P1-123) are added, never above the platform ceiling.
            mailboxes_used (int): How many mailboxes currently consume the allowance.
            created_at (datetime.datetime):
            provider_config (MailProviderConfig | None | Unset): The `custom` provider's declared values, served back so the
                domain screen can show and edit what was declared. `null` on every other provider, whose values are documented
                and derived rather than stored.
            site (MailServiceSite | None | Unset): The site currently serving this domain, or `null` when no site does.
                **Derived from the hostname, never stored**: mail attaches to a domain and a domain outlives the site on it, so
                a stored site id would go stale the day a domain moved between sites — and nothing would notice, because mail
                would keep working. `null` is a normal state (a BYO hostname, or mail kept after its site was deleted), not an
                error.
            mailbox_create_refusal (None | str | Unset): P2c-090: the refusal message key creating a mailbox on this service
                would be answered with (`refusal.mail.zinnNotOffered` under a white label with no own mail hostnames), or `null`
                when it would not be refused. Computed from the create endpoint's own predicate, so the panel says why and what
                to do instead of offering an "Add mailbox" button that always fails.
            domain_id (None | Unset | UUID): The registered domain this serves, when we hold the registration.
            mailbox_plan_move (MailServiceMailboxPlanMoveType1 | None | Unset): P1-123. `null` unless the domain is at its
                limit, the mailbox-pack launch switch is on for the org, and a bigger active plan on the line the org holds
                includes more mailboxes ("or move to <plan>, which includes <m>").
            dns_applied_at (datetime.datetime | None | Unset): When the mail DNS was last published. `null` means never —
                mailboxes that exist but receive nothing, which is the one state a customer must be told about.
            awaiting_delegation (bool | Unset): `true` when the service's mail records are STAGED in our zone and the domain
                is still delegated elsewhere (a domain moving to us before its nameserver change): mailboxes, forwarders and the
                catch-all work, but no mail arrives until the domain points at our nameservers. Goes `false` when the records
                are confirmed live (`dns_applied_at` set).
            inbound_state (MailServiceInboundState | Unset): Whether mail for this domain ARRIVES here, by the domain's own
                public DNS, checked hourly and on every read of `GET /v1/mail/services/{mailServiceId}/dns-records` (P4-066).
                `status` is the provisioning state; show an `active` service as working only when this is `verified` (MX, SPF
                and DKIM all answer with our values). `not_arriving`: the MX is missing or points elsewhere, so no mail reaches
                the mailboxes; `incomplete`: mail arrives but SPF or DKIM is missing; `unknown`: the domain's nameservers could
                not be asked (never shown as broken); `unchecked`: not asked yet.
            inbound_checked_at (datetime.datetime | None | Unset): When `inbound_state` was last measured; `null` = never.
            shown_status (str | Unset): The ONLY status a customer surface renders (P4-066). A non-active service carries
                its `status` unchanged; an `active` one is `active` only when `inbound_state` is `verified`, else
                `not_receiving` (MX missing or elsewhere), `records_incomplete` (MX here, SPF/DKIM missing) or `checking` (not
                yet readable). A `failed` service whose `failure_class` is `customer_dns` is `awaiting_dns` (P4-068): the
                domain's DNS is somewhere we cannot write, so the customer adds the records (`GET
                /v1/mail/services/{mailServiceId}/dns-records`) at their DNS host and asks again (`POST
                /v1/mail/services/{mailServiceId}/retry`); a nameserver change to us finishes it on its own.
            failure_class (MailServiceFailureClassType1 | MailServiceFailureClassType2Type1 |
                MailServiceFailureClassType3Type1 | None | Unset): Who can fix a `failed` setup (P4-068); `null` unless `status`
                is `failed`. `customer_dns`: the domain's DNS is not ours to write (records to add at the DNS host; a nameserver
                change to us re-drives the setup at once). `platform`: ours to fix. `unknown`: not established. Never the error
                text.
    """

    id: UUID
    fqdn: str
    mailbox_provisioning: MailboxProvisioning
    mail_only: bool
    status: MailServiceStatus
    provider: MailProvider
    mailbox_quota_mb: int
    mailbox_limit: int
    mailboxes_used: int
    created_at: datetime.datetime
    provider_config: MailProviderConfig | None | Unset = UNSET
    site: MailServiceSite | None | Unset = UNSET
    mailbox_create_refusal: None | str | Unset = UNSET
    domain_id: None | Unset | UUID = UNSET
    mailbox_plan_move: MailServiceMailboxPlanMoveType1 | None | Unset = UNSET
    dns_applied_at: datetime.datetime | None | Unset = UNSET
    awaiting_delegation: bool | Unset = UNSET
    inbound_state: MailServiceInboundState | Unset = UNSET
    inbound_checked_at: datetime.datetime | None | Unset = UNSET
    shown_status: str | Unset = UNSET
    failure_class: (
        MailServiceFailureClassType1
        | MailServiceFailureClassType2Type1
        | MailServiceFailureClassType3Type1
        | None
        | Unset
    ) = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.mail_provider_config import MailProviderConfig  # noqa: PLC0415
        from ..models.mail_service_mailbox_plan_move_type_1 import MailServiceMailboxPlanMoveType1  # noqa: PLC0415
        from ..models.mail_service_site import MailServiceSite  # noqa: PLC0415

        id = str(self.id)

        fqdn = self.fqdn

        mailbox_provisioning = self.mailbox_provisioning.value

        mail_only = self.mail_only

        status = self.status.value

        provider = self.provider.value

        mailbox_quota_mb = self.mailbox_quota_mb

        mailbox_limit = self.mailbox_limit

        mailboxes_used = self.mailboxes_used

        created_at = self.created_at.isoformat()

        provider_config: dict[str, Any] | None | Unset
        if isinstance(self.provider_config, Unset):
            provider_config = UNSET
        elif isinstance(self.provider_config, MailProviderConfig):
            provider_config = self.provider_config.to_dict()
        else:
            provider_config = self.provider_config

        site: dict[str, Any] | None | Unset
        if isinstance(self.site, Unset):
            site = UNSET
        elif isinstance(self.site, MailServiceSite):
            site = self.site.to_dict()
        else:
            site = self.site

        mailbox_create_refusal: None | str | Unset
        if isinstance(self.mailbox_create_refusal, Unset):
            mailbox_create_refusal = UNSET
        else:
            mailbox_create_refusal = self.mailbox_create_refusal

        domain_id: None | str | Unset
        if isinstance(self.domain_id, Unset):
            domain_id = UNSET
        elif isinstance(self.domain_id, UUID):
            domain_id = str(self.domain_id)
        else:
            domain_id = self.domain_id

        mailbox_plan_move: dict[str, Any] | None | Unset
        if isinstance(self.mailbox_plan_move, Unset):
            mailbox_plan_move = UNSET
        elif isinstance(self.mailbox_plan_move, MailServiceMailboxPlanMoveType1):
            mailbox_plan_move = self.mailbox_plan_move.to_dict()
        else:
            mailbox_plan_move = self.mailbox_plan_move

        dns_applied_at: None | str | Unset
        if isinstance(self.dns_applied_at, Unset):
            dns_applied_at = UNSET
        elif isinstance(self.dns_applied_at, datetime.datetime):
            dns_applied_at = self.dns_applied_at.isoformat()
        else:
            dns_applied_at = self.dns_applied_at

        awaiting_delegation = self.awaiting_delegation

        inbound_state: str | Unset = UNSET
        if not isinstance(self.inbound_state, Unset):
            inbound_state = self.inbound_state.value

        inbound_checked_at: None | str | Unset
        if isinstance(self.inbound_checked_at, Unset):
            inbound_checked_at = UNSET
        elif isinstance(self.inbound_checked_at, datetime.datetime):
            inbound_checked_at = self.inbound_checked_at.isoformat()
        else:
            inbound_checked_at = self.inbound_checked_at

        shown_status = self.shown_status

        failure_class: None | str | Unset
        if isinstance(self.failure_class, Unset):
            failure_class = UNSET
        elif isinstance(self.failure_class, MailServiceFailureClassType1):
            failure_class = self.failure_class.value
        elif isinstance(self.failure_class, MailServiceFailureClassType2Type1):
            failure_class = self.failure_class.value
        elif isinstance(self.failure_class, MailServiceFailureClassType3Type1):
            failure_class = self.failure_class.value
        else:
            failure_class = self.failure_class

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "fqdn": fqdn,
                "mailbox_provisioning": mailbox_provisioning,
                "mail_only": mail_only,
                "status": status,
                "provider": provider,
                "mailbox_quota_mb": mailbox_quota_mb,
                "mailbox_limit": mailbox_limit,
                "mailboxes_used": mailboxes_used,
                "created_at": created_at,
            }
        )
        if provider_config is not UNSET:
            field_dict["provider_config"] = provider_config
        if site is not UNSET:
            field_dict["site"] = site
        if mailbox_create_refusal is not UNSET:
            field_dict["mailbox_create_refusal"] = mailbox_create_refusal
        if domain_id is not UNSET:
            field_dict["domain_id"] = domain_id
        if mailbox_plan_move is not UNSET:
            field_dict["mailbox_plan_move"] = mailbox_plan_move
        if dns_applied_at is not UNSET:
            field_dict["dns_applied_at"] = dns_applied_at
        if awaiting_delegation is not UNSET:
            field_dict["awaiting_delegation"] = awaiting_delegation
        if inbound_state is not UNSET:
            field_dict["inbound_state"] = inbound_state
        if inbound_checked_at is not UNSET:
            field_dict["inbound_checked_at"] = inbound_checked_at
        if shown_status is not UNSET:
            field_dict["shown_status"] = shown_status
        if failure_class is not UNSET:
            field_dict["failure_class"] = failure_class

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.mail_provider_config import MailProviderConfig  # noqa: PLC0415
        from ..models.mail_service_mailbox_plan_move_type_1 import MailServiceMailboxPlanMoveType1  # noqa: PLC0415
        from ..models.mail_service_site import MailServiceSite  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        fqdn = d.pop("fqdn")

        mailbox_provisioning = MailboxProvisioning(d.pop("mailbox_provisioning"))

        mail_only = d.pop("mail_only")

        status = MailServiceStatus(d.pop("status"))

        provider = MailProvider(d.pop("provider"))

        mailbox_quota_mb = d.pop("mailbox_quota_mb")

        mailbox_limit = d.pop("mailbox_limit")

        mailboxes_used = d.pop("mailboxes_used")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        def _parse_provider_config(data: object) -> MailProviderConfig | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                provider_config_type_0 = MailProviderConfig.from_dict(data)

                return provider_config_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(MailProviderConfig | None | Unset, data)

        provider_config = _parse_provider_config(d.pop("provider_config", UNSET))

        def _parse_site(data: object) -> MailServiceSite | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                site_type_0 = MailServiceSite.from_dict(data)

                return site_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(MailServiceSite | None | Unset, data)

        site = _parse_site(d.pop("site", UNSET))

        def _parse_mailbox_create_refusal(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        mailbox_create_refusal = _parse_mailbox_create_refusal(d.pop("mailbox_create_refusal", UNSET))

        def _parse_domain_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                domain_id_type_0 = UUID(data)

                return domain_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        domain_id = _parse_domain_id(d.pop("domain_id", UNSET))

        def _parse_mailbox_plan_move(data: object) -> MailServiceMailboxPlanMoveType1 | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                mailbox_plan_move_type_1 = MailServiceMailboxPlanMoveType1.from_dict(data)

                return mailbox_plan_move_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(MailServiceMailboxPlanMoveType1 | None | Unset, data)

        mailbox_plan_move = _parse_mailbox_plan_move(d.pop("mailbox_plan_move", UNSET))

        def _parse_dns_applied_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                dns_applied_at_type_0 = datetime.datetime.fromisoformat(data)

                return dns_applied_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        dns_applied_at = _parse_dns_applied_at(d.pop("dns_applied_at", UNSET))

        awaiting_delegation = d.pop("awaiting_delegation", UNSET)

        _inbound_state = d.pop("inbound_state", UNSET)
        inbound_state: MailServiceInboundState | Unset
        if isinstance(_inbound_state, Unset):
            inbound_state = UNSET
        else:
            inbound_state = MailServiceInboundState(_inbound_state)

        def _parse_inbound_checked_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                inbound_checked_at_type_0 = datetime.datetime.fromisoformat(data)

                return inbound_checked_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        inbound_checked_at = _parse_inbound_checked_at(d.pop("inbound_checked_at", UNSET))

        shown_status = d.pop("shown_status", UNSET)

        def _parse_failure_class(
            data: object,
        ) -> (
            MailServiceFailureClassType1
            | MailServiceFailureClassType2Type1
            | MailServiceFailureClassType3Type1
            | None
            | Unset
        ):
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                failure_class_type_1 = MailServiceFailureClassType1(data)

                return failure_class_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                failure_class_type_2_type_1 = MailServiceFailureClassType2Type1(data)

                return failure_class_type_2_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                failure_class_type_3_type_1 = MailServiceFailureClassType3Type1(data)

                return failure_class_type_3_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(
                MailServiceFailureClassType1
                | MailServiceFailureClassType2Type1
                | MailServiceFailureClassType3Type1
                | None
                | Unset,
                data,
            )

        failure_class = _parse_failure_class(d.pop("failure_class", UNSET))

        mail_service = cls(
            id=id,
            fqdn=fqdn,
            mailbox_provisioning=mailbox_provisioning,
            mail_only=mail_only,
            status=status,
            provider=provider,
            mailbox_quota_mb=mailbox_quota_mb,
            mailbox_limit=mailbox_limit,
            mailboxes_used=mailboxes_used,
            created_at=created_at,
            provider_config=provider_config,
            site=site,
            mailbox_create_refusal=mailbox_create_refusal,
            domain_id=domain_id,
            mailbox_plan_move=mailbox_plan_move,
            dns_applied_at=dns_applied_at,
            awaiting_delegation=awaiting_delegation,
            inbound_state=inbound_state,
            inbound_checked_at=inbound_checked_at,
            shown_status=shown_status,
            failure_class=failure_class,
        )

        mail_service.additional_properties = d
        return mail_service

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
