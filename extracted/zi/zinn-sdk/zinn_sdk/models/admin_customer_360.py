from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.admin_abuse_flag import AdminAbuseFlag
    from ..models.admin_customer_attribution import AdminCustomerAttribution
    from ..models.admin_mail_service import AdminMailService
    from ..models.admin_outbound_mail import AdminOutboundMail
    from ..models.admin_pending_invitation import AdminPendingInvitation
    from ..models.admin_person import AdminPerson
    from ..models.admin_security_info import AdminSecurityInfo
    from ..models.admin_ticket import AdminTicket
    from ..models.admin_usage_counter import AdminUsageCounter
    from ..models.invoice import Invoice
    from ..models.organization import Organization
    from ..models.payment import Payment
    from ..models.payment_method import PaymentMethod
    from ..models.site import Site
    from ..models.subscription import Subscription


T = TypeVar("T", bound="AdminCustomer360")


@_attrs_define
class AdminCustomer360:
    """The full staff view of one customer. `subscription`/`invoices`/`payments`/ `payment_methods` reuse the real
    billing/commerce shapes, and `tickets` is real since the support subsystem landed (newest first, capped — the
    paginated list is `GET /v1/admin/tickets?org_id=…`). The usage, abuse and security panels surface empty/default
    until their subsystems land.

        Attributes:
            org (Organization):
            parent (None | Organization):
            people (list[AdminPerson]):
            sites (list[Site]):
            subscription (None | Subscription): The org's NEWEST live plan subscription. ⚖️ An org may hold several (ADR
                0036) — read `subscriptions` for every one.
            internal (bool): Whether the org is unlimited - a `staff`-typed org, or one holding a live subscription on an
                `internal` product line. Drives the staff panel's "Internal" switch, which rendered a hardcoded `false` for as
                long as this field was absent.
            credit_balance_minor (int): Granted account-credit balance in `credit_currency` minor units. The staff panel
                showed a hardcoded 0 before this existed, so `grantSubscription` with `kind: credit` wrote a real ledger row
                that no screen could read.
            credit_currency (str): ISO 4217 currency code (money is minor units + this code — CLAUDE.md §2.8). Example: USD.
            attribution (AdminCustomerAttribution): Where the customer came from (BHWTRACK, 2026-11-03): the FIRST touch,
                written once and never overwritten (what brought them to us), and the LAST touch, replaced on every recorded
                campaign visit (what brought them back to buy). Each touch is the allow-listed set the attribution capture keeps
                - `utm_source`, `utm_medium`, `utm_campaign`, `utm_term`, `utm_content`, the click ids (`gclid`, `gbraid`,
                `wbraid`, `fbclid`, `ttclid`, `msclkid`, `twclid`, `oppref`), `ref`, `landing_page` (host + path),
                `referrer_host`, `zd_vid`, `entry`. An empty object with a null time means no touch was recorded (an account
                created by staff, a partner or an import), which is not the same as a direct visit.
            invoices (list[Invoice]):
            payments (list[Payment]):
            payment_methods (list[PaymentMethod]):
            mail (list[AdminMailService]): The customer's email services, read-only, **ordered alphabetically by `fqdn`**
                (#2138) - which is what `_customer360_mail` does, and what an agent scanning for a domain a customer just read
                out over the phone actually wants. ⛔ This said "newest domain order" and the query has always been
                `.order_by("fqdn")`; the spec is the source of truth (§2.5), so one of the two was a lie either way. Staff had
                no view of a customer's mail anywhere in the console before this, so "my email isn't working" could not be
                looked at without opening the vendor's own panel.
            tickets (list[AdminTicket]):
            ai_usage (list[AdminUsageCounter]):
            mcp_usage (list[AdminUsageCounter]):
            security (AdminSecurityInfo): Account-security facts sourced from Keycloak. Until the Keycloak admin read is
                wired these are conservative defaults (mfa false, no session data).
            abuse_flags (list[AdminAbuseFlag]):
            invitations (list[AdminPendingInvitation] | Unset): The org's pending invitations, newest first (ACTORS7). An
                invitation sent by our staff from an impersonated session still names the customer in `invited_by_email` and
                names the staff member in `acting_ref` / `acting_email` — staff only.
            subscriptions (list[Subscription] | Unset): Every live plan subscription the org holds, then every PAST-DUE plan
                (s1014 R40 GAP-9: staff act on a past-due plan, e.g. Restore now, still owed), newest first (ADR 0036, owner
                ruling 2026-09-28: an org may hold any number, several on one product line included). Per-item subscriptions (a
                machine, a database) are not plans and are not listed.
            dns_contact_hold_reason (str | Unset): The owner's "do not contact this customer about DNS" ruling, in his
                words; empty when there is none. While set, the domain-pointing reminder e-mails are held for the organisation;
                staff alerts and the daily summary still list its sites that are not live. Set by `manage.py
                org_dns_contact_hold`. Staff only.
            dns_contact_hold_at (datetime.datetime | None | Unset): When the hold was set, or null.
            outbound_mail (AdminOutboundMail | None | Unset): Which mail service this customer's notifications LEAVE
                through, and whether it is working. null means they have not attached their own and are on the platform's
                sender, which is the normal state.

                ⛔ Adjacent to `mail` above and the opposite direction: that is the customer's mail HOSTING - the mailboxes they
                receive on. Conflating them on a support screen is how an agent tells a customer their email is fine because a
                different subsystem is.
    """

    org: Organization
    parent: None | Organization
    people: list[AdminPerson]
    sites: list[Site]
    subscription: None | Subscription
    internal: bool
    credit_balance_minor: int
    credit_currency: str
    attribution: AdminCustomerAttribution
    invoices: list[Invoice]
    payments: list[Payment]
    payment_methods: list[PaymentMethod]
    mail: list[AdminMailService]
    tickets: list[AdminTicket]
    ai_usage: list[AdminUsageCounter]
    mcp_usage: list[AdminUsageCounter]
    security: AdminSecurityInfo
    abuse_flags: list[AdminAbuseFlag]
    invitations: list[AdminPendingInvitation] | Unset = UNSET
    subscriptions: list[Subscription] | Unset = UNSET
    dns_contact_hold_reason: str | Unset = UNSET
    dns_contact_hold_at: datetime.datetime | None | Unset = UNSET
    outbound_mail: AdminOutboundMail | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.admin_outbound_mail import AdminOutboundMail  # noqa: PLC0415
        from ..models.organization import Organization  # noqa: PLC0415
        from ..models.subscription import Subscription  # noqa: PLC0415

        org = self.org.to_dict()

        parent: dict[str, Any] | None
        if isinstance(self.parent, Organization):
            parent = self.parent.to_dict()
        else:
            parent = self.parent

        people = []
        for people_item_data in self.people:
            people_item = people_item_data.to_dict()
            people.append(people_item)

        sites = []
        for sites_item_data in self.sites:
            sites_item = sites_item_data.to_dict()
            sites.append(sites_item)

        subscription: dict[str, Any] | None
        if isinstance(self.subscription, Subscription):
            subscription = self.subscription.to_dict()
        else:
            subscription = self.subscription

        internal = self.internal

        credit_balance_minor = self.credit_balance_minor

        credit_currency = self.credit_currency

        attribution = self.attribution.to_dict()

        invoices = []
        for invoices_item_data in self.invoices:
            invoices_item = invoices_item_data.to_dict()
            invoices.append(invoices_item)

        payments = []
        for payments_item_data in self.payments:
            payments_item = payments_item_data.to_dict()
            payments.append(payments_item)

        payment_methods = []
        for payment_methods_item_data in self.payment_methods:
            payment_methods_item = payment_methods_item_data.to_dict()
            payment_methods.append(payment_methods_item)

        mail = []
        for mail_item_data in self.mail:
            mail_item = mail_item_data.to_dict()
            mail.append(mail_item)

        tickets = []
        for tickets_item_data in self.tickets:
            tickets_item = tickets_item_data.to_dict()
            tickets.append(tickets_item)

        ai_usage = []
        for ai_usage_item_data in self.ai_usage:
            ai_usage_item = ai_usage_item_data.to_dict()
            ai_usage.append(ai_usage_item)

        mcp_usage = []
        for mcp_usage_item_data in self.mcp_usage:
            mcp_usage_item = mcp_usage_item_data.to_dict()
            mcp_usage.append(mcp_usage_item)

        security = self.security.to_dict()

        abuse_flags = []
        for abuse_flags_item_data in self.abuse_flags:
            abuse_flags_item = abuse_flags_item_data.to_dict()
            abuse_flags.append(abuse_flags_item)

        invitations: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.invitations, Unset):
            invitations = []
            for invitations_item_data in self.invitations:
                invitations_item = invitations_item_data.to_dict()
                invitations.append(invitations_item)

        subscriptions: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.subscriptions, Unset):
            subscriptions = []
            for subscriptions_item_data in self.subscriptions:
                subscriptions_item = subscriptions_item_data.to_dict()
                subscriptions.append(subscriptions_item)

        dns_contact_hold_reason = self.dns_contact_hold_reason

        dns_contact_hold_at: None | str | Unset
        if isinstance(self.dns_contact_hold_at, Unset):
            dns_contact_hold_at = UNSET
        elif isinstance(self.dns_contact_hold_at, datetime.datetime):
            dns_contact_hold_at = self.dns_contact_hold_at.isoformat()
        else:
            dns_contact_hold_at = self.dns_contact_hold_at

        outbound_mail: dict[str, Any] | None | Unset
        if isinstance(self.outbound_mail, Unset):
            outbound_mail = UNSET
        elif isinstance(self.outbound_mail, AdminOutboundMail):
            outbound_mail = self.outbound_mail.to_dict()
        else:
            outbound_mail = self.outbound_mail

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "org": org,
                "parent": parent,
                "people": people,
                "sites": sites,
                "subscription": subscription,
                "internal": internal,
                "credit_balance_minor": credit_balance_minor,
                "credit_currency": credit_currency,
                "attribution": attribution,
                "invoices": invoices,
                "payments": payments,
                "payment_methods": payment_methods,
                "mail": mail,
                "tickets": tickets,
                "ai_usage": ai_usage,
                "mcp_usage": mcp_usage,
                "security": security,
                "abuse_flags": abuse_flags,
            }
        )
        if invitations is not UNSET:
            field_dict["invitations"] = invitations
        if subscriptions is not UNSET:
            field_dict["subscriptions"] = subscriptions
        if dns_contact_hold_reason is not UNSET:
            field_dict["dns_contact_hold_reason"] = dns_contact_hold_reason
        if dns_contact_hold_at is not UNSET:
            field_dict["dns_contact_hold_at"] = dns_contact_hold_at
        if outbound_mail is not UNSET:
            field_dict["outbound_mail"] = outbound_mail

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_abuse_flag import AdminAbuseFlag  # noqa: PLC0415
        from ..models.admin_customer_attribution import AdminCustomerAttribution  # noqa: PLC0415
        from ..models.admin_mail_service import AdminMailService  # noqa: PLC0415
        from ..models.admin_outbound_mail import AdminOutboundMail  # noqa: PLC0415
        from ..models.admin_pending_invitation import AdminPendingInvitation  # noqa: PLC0415
        from ..models.admin_person import AdminPerson  # noqa: PLC0415
        from ..models.admin_security_info import AdminSecurityInfo  # noqa: PLC0415
        from ..models.admin_ticket import AdminTicket  # noqa: PLC0415
        from ..models.admin_usage_counter import AdminUsageCounter  # noqa: PLC0415
        from ..models.invoice import Invoice  # noqa: PLC0415
        from ..models.organization import Organization  # noqa: PLC0415
        from ..models.payment import Payment  # noqa: PLC0415
        from ..models.payment_method import PaymentMethod  # noqa: PLC0415
        from ..models.site import Site  # noqa: PLC0415
        from ..models.subscription import Subscription  # noqa: PLC0415

        d = dict(src_dict)
        org = Organization.from_dict(d.pop("org"))

        def _parse_parent(data: object) -> None | Organization:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                parent_type_0 = Organization.from_dict(data)

                return parent_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Organization, data)

        parent = _parse_parent(d.pop("parent"))

        people = []
        _people = d.pop("people")
        for people_item_data in _people:
            people_item = AdminPerson.from_dict(people_item_data)

            people.append(people_item)

        sites = []
        _sites = d.pop("sites")
        for sites_item_data in _sites:
            sites_item = Site.from_dict(sites_item_data)

            sites.append(sites_item)

        def _parse_subscription(data: object) -> None | Subscription:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                subscription_type_0 = Subscription.from_dict(data)

                return subscription_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Subscription, data)

        subscription = _parse_subscription(d.pop("subscription"))

        internal = d.pop("internal")

        credit_balance_minor = d.pop("credit_balance_minor")

        credit_currency = d.pop("credit_currency")

        attribution = AdminCustomerAttribution.from_dict(d.pop("attribution"))

        invoices = []
        _invoices = d.pop("invoices")
        for invoices_item_data in _invoices:
            invoices_item = Invoice.from_dict(invoices_item_data)

            invoices.append(invoices_item)

        payments = []
        _payments = d.pop("payments")
        for payments_item_data in _payments:
            payments_item = Payment.from_dict(payments_item_data)

            payments.append(payments_item)

        payment_methods = []
        _payment_methods = d.pop("payment_methods")
        for payment_methods_item_data in _payment_methods:
            payment_methods_item = PaymentMethod.from_dict(payment_methods_item_data)

            payment_methods.append(payment_methods_item)

        mail = []
        _mail = d.pop("mail")
        for mail_item_data in _mail:
            mail_item = AdminMailService.from_dict(mail_item_data)

            mail.append(mail_item)

        tickets = []
        _tickets = d.pop("tickets")
        for tickets_item_data in _tickets:
            tickets_item = AdminTicket.from_dict(tickets_item_data)

            tickets.append(tickets_item)

        ai_usage = []
        _ai_usage = d.pop("ai_usage")
        for ai_usage_item_data in _ai_usage:
            ai_usage_item = AdminUsageCounter.from_dict(ai_usage_item_data)

            ai_usage.append(ai_usage_item)

        mcp_usage = []
        _mcp_usage = d.pop("mcp_usage")
        for mcp_usage_item_data in _mcp_usage:
            mcp_usage_item = AdminUsageCounter.from_dict(mcp_usage_item_data)

            mcp_usage.append(mcp_usage_item)

        security = AdminSecurityInfo.from_dict(d.pop("security"))

        abuse_flags = []
        _abuse_flags = d.pop("abuse_flags")
        for abuse_flags_item_data in _abuse_flags:
            abuse_flags_item = AdminAbuseFlag.from_dict(abuse_flags_item_data)

            abuse_flags.append(abuse_flags_item)

        _invitations = d.pop("invitations", UNSET)
        invitations: list[AdminPendingInvitation] | Unset = UNSET
        if _invitations is not UNSET:
            invitations = []
            for invitations_item_data in _invitations:
                invitations_item = AdminPendingInvitation.from_dict(invitations_item_data)

                invitations.append(invitations_item)

        _subscriptions = d.pop("subscriptions", UNSET)
        subscriptions: list[Subscription] | Unset = UNSET
        if _subscriptions is not UNSET:
            subscriptions = []
            for subscriptions_item_data in _subscriptions:
                subscriptions_item = Subscription.from_dict(subscriptions_item_data)

                subscriptions.append(subscriptions_item)

        dns_contact_hold_reason = d.pop("dns_contact_hold_reason", UNSET)

        def _parse_dns_contact_hold_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                dns_contact_hold_at_type_0 = datetime.datetime.fromisoformat(data)

                return dns_contact_hold_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        dns_contact_hold_at = _parse_dns_contact_hold_at(d.pop("dns_contact_hold_at", UNSET))

        def _parse_outbound_mail(data: object) -> AdminOutboundMail | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                outbound_mail_type_1 = AdminOutboundMail.from_dict(data)

                return outbound_mail_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AdminOutboundMail | None | Unset, data)

        outbound_mail = _parse_outbound_mail(d.pop("outbound_mail", UNSET))

        admin_customer_360 = cls(
            org=org,
            parent=parent,
            people=people,
            sites=sites,
            subscription=subscription,
            internal=internal,
            credit_balance_minor=credit_balance_minor,
            credit_currency=credit_currency,
            attribution=attribution,
            invoices=invoices,
            payments=payments,
            payment_methods=payment_methods,
            mail=mail,
            tickets=tickets,
            ai_usage=ai_usage,
            mcp_usage=mcp_usage,
            security=security,
            abuse_flags=abuse_flags,
            invitations=invitations,
            subscriptions=subscriptions,
            dns_contact_hold_reason=dns_contact_hold_reason,
            dns_contact_hold_at=dns_contact_hold_at,
            outbound_mail=outbound_mail,
        )

        admin_customer_360.additional_properties = d
        return admin_customer_360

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
