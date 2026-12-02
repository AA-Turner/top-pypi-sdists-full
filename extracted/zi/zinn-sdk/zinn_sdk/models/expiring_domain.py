from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.domain_renewal_blocker_type_1 import DomainRenewalBlockerType1
from ..models.domain_renewal_blocker_type_2_type_1 import DomainRenewalBlockerType2Type1
from ..models.domain_renewal_blocker_type_3_type_1 import DomainRenewalBlockerType3Type1
from ..models.expiring_domain_claim_status_type_1 import ExpiringDomainClaimStatusType1
from ..models.expiring_domain_claim_status_type_2_type_1 import ExpiringDomainClaimStatusType2Type1
from ..models.expiring_domain_claim_status_type_3_type_1 import ExpiringDomainClaimStatusType3Type1
from ..models.registration_route_key import RegistrationRouteKey

T = TypeVar("T", bound="ExpiringDomain")


@_attrs_define
class ExpiringDomain:
    """One domain whose term is running out, with everything the keep-or-drop decision needs. Every authority metric is
    nullable and `null` means **unmeasured**, which is not the same as zero.

        Attributes:
            domain_id (UUID):
            org_id (UUID):
            fqdn (str):
            tld (str):
            status (str):
            route (RegistrationRouteKey): Which registrar buys the name. `default` is the organisation's own registrar
                connection and behaves exactly as it always has. `cloudflare` is an additional, deliberately-chosen route: it is
                cheaper at wholesale, and it **locks the domain to Cloudflare nameservers** for as long as we hold it, which is
                why the customer picks it rather than a balancer picking for them.
            expires_at (datetime.datetime | None):
            days_to_expiry (int | None): Whole days remaining; **negative once expiry has passed**, not clamped. A domain
                eleven days into redemption is a very different decision from one expiring today — the restore fee is the
                difference — and clamping renders them identically.
            auto_renew (bool):
            in_good_standing (bool): Whether the owning organisation is in good standing. Auto-renew being on is not safety
                when this is `false`: the platform does not spend on an account that is not paying, so the domain will lapse
                anyway.
            at_risk (bool): Whether doing nothing loses the domain. Derived from days remaining and `renewal_blocker` —
                never from days remaining alone.
            renewal_blocker (DomainRenewalBlockerType1 | DomainRenewalBlockerType2Type1 | DomainRenewalBlockerType3Type1 |
                None): Why this domain will NOT renew at expiry with nobody acting, or `null` when it will. `auto_renew_off`:
                auto-renew is switched off. `not_in_good_standing`: auto-renew is on but the account is not in good standing, so
                the platform will not spend on it. `no_payment_method`: auto-renew is on and the account is in good standing,
                but there is no chargeable stored payment method (for example a customer who pays once at checkout) and wallet
                credit does not cover the renewal's taxed total (when it does, the domain renews from credit and reads `null`).
                A platform claim or a staff organisation renews at the platform's expense and reads `null`.
            renewal_amount_minor (int | None): One more year at today's catalogue price, in minor units. `null` where the
                catalogue cannot price the extension — never `0`, which would advertise a free renewal.
            renewal_currency (None | str):
            trust_flow (int | None):
            citation_flow (int | None):
            referring_domains (int | None):
            metrics_measured_at (datetime.datetime | None): When the authority reading was taken. Served from cache and
                never refreshed by rendering — the vendor bills per lookup — so the age travels with the number. `null` means
                the domain has never been measured, which is why the three metrics above are `null` too.
            claim_status (ExpiringDomainClaimStatusType1 | ExpiringDomainClaimStatusType2Type1 |
                ExpiringDomainClaimStatusType3Type1 | None):
            claimed_by (str):
    """

    domain_id: UUID
    org_id: UUID
    fqdn: str
    tld: str
    status: str
    route: RegistrationRouteKey
    expires_at: datetime.datetime | None
    days_to_expiry: int | None
    auto_renew: bool
    in_good_standing: bool
    at_risk: bool
    renewal_blocker: DomainRenewalBlockerType1 | DomainRenewalBlockerType2Type1 | DomainRenewalBlockerType3Type1 | None
    renewal_amount_minor: int | None
    renewal_currency: None | str
    trust_flow: int | None
    citation_flow: int | None
    referring_domains: int | None
    metrics_measured_at: datetime.datetime | None
    claim_status: (
        ExpiringDomainClaimStatusType1
        | ExpiringDomainClaimStatusType2Type1
        | ExpiringDomainClaimStatusType3Type1
        | None
    )
    claimed_by: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        domain_id = str(self.domain_id)

        org_id = str(self.org_id)

        fqdn = self.fqdn

        tld = self.tld

        status = self.status

        route = self.route.value

        expires_at: None | str
        if isinstance(self.expires_at, datetime.datetime):
            expires_at = self.expires_at.isoformat()
        else:
            expires_at = self.expires_at

        days_to_expiry: int | None
        days_to_expiry = self.days_to_expiry

        auto_renew = self.auto_renew

        in_good_standing = self.in_good_standing

        at_risk = self.at_risk

        renewal_blocker: None | str
        if isinstance(self.renewal_blocker, DomainRenewalBlockerType1):
            renewal_blocker = self.renewal_blocker.value
        elif isinstance(self.renewal_blocker, DomainRenewalBlockerType2Type1):
            renewal_blocker = self.renewal_blocker.value
        elif isinstance(self.renewal_blocker, DomainRenewalBlockerType3Type1):
            renewal_blocker = self.renewal_blocker.value
        else:
            renewal_blocker = self.renewal_blocker

        renewal_amount_minor: int | None
        renewal_amount_minor = self.renewal_amount_minor

        renewal_currency: None | str
        renewal_currency = self.renewal_currency

        trust_flow: int | None
        trust_flow = self.trust_flow

        citation_flow: int | None
        citation_flow = self.citation_flow

        referring_domains: int | None
        referring_domains = self.referring_domains

        metrics_measured_at: None | str
        if isinstance(self.metrics_measured_at, datetime.datetime):
            metrics_measured_at = self.metrics_measured_at.isoformat()
        else:
            metrics_measured_at = self.metrics_measured_at

        claim_status: None | str
        if isinstance(self.claim_status, ExpiringDomainClaimStatusType1):
            claim_status = self.claim_status.value
        elif isinstance(self.claim_status, ExpiringDomainClaimStatusType2Type1):
            claim_status = self.claim_status.value
        elif isinstance(self.claim_status, ExpiringDomainClaimStatusType3Type1):
            claim_status = self.claim_status.value
        else:
            claim_status = self.claim_status

        claimed_by = self.claimed_by

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "domain_id": domain_id,
                "org_id": org_id,
                "fqdn": fqdn,
                "tld": tld,
                "status": status,
                "route": route,
                "expires_at": expires_at,
                "days_to_expiry": days_to_expiry,
                "auto_renew": auto_renew,
                "in_good_standing": in_good_standing,
                "at_risk": at_risk,
                "renewal_blocker": renewal_blocker,
                "renewal_amount_minor": renewal_amount_minor,
                "renewal_currency": renewal_currency,
                "trust_flow": trust_flow,
                "citation_flow": citation_flow,
                "referring_domains": referring_domains,
                "metrics_measured_at": metrics_measured_at,
                "claim_status": claim_status,
                "claimed_by": claimed_by,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        domain_id = UUID(d.pop("domain_id"))

        org_id = UUID(d.pop("org_id"))

        fqdn = d.pop("fqdn")

        tld = d.pop("tld")

        status = d.pop("status")

        route = RegistrationRouteKey(d.pop("route"))

        def _parse_expires_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                expires_at_type_0 = datetime.datetime.fromisoformat(data)

                return expires_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        expires_at = _parse_expires_at(d.pop("expires_at"))

        def _parse_days_to_expiry(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        days_to_expiry = _parse_days_to_expiry(d.pop("days_to_expiry"))

        auto_renew = d.pop("auto_renew")

        in_good_standing = d.pop("in_good_standing")

        at_risk = d.pop("at_risk")

        def _parse_renewal_blocker(
            data: object,
        ) -> DomainRenewalBlockerType1 | DomainRenewalBlockerType2Type1 | DomainRenewalBlockerType3Type1 | None:
            if data is None:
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
                DomainRenewalBlockerType1 | DomainRenewalBlockerType2Type1 | DomainRenewalBlockerType3Type1 | None, data
            )

        renewal_blocker = _parse_renewal_blocker(d.pop("renewal_blocker"))

        def _parse_renewal_amount_minor(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        renewal_amount_minor = _parse_renewal_amount_minor(d.pop("renewal_amount_minor"))

        def _parse_renewal_currency(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        renewal_currency = _parse_renewal_currency(d.pop("renewal_currency"))

        def _parse_trust_flow(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        trust_flow = _parse_trust_flow(d.pop("trust_flow"))

        def _parse_citation_flow(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        citation_flow = _parse_citation_flow(d.pop("citation_flow"))

        def _parse_referring_domains(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        referring_domains = _parse_referring_domains(d.pop("referring_domains"))

        def _parse_metrics_measured_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                metrics_measured_at_type_0 = datetime.datetime.fromisoformat(data)

                return metrics_measured_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        metrics_measured_at = _parse_metrics_measured_at(d.pop("metrics_measured_at"))

        def _parse_claim_status(
            data: object,
        ) -> (
            ExpiringDomainClaimStatusType1
            | ExpiringDomainClaimStatusType2Type1
            | ExpiringDomainClaimStatusType3Type1
            | None
        ):
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                claim_status_type_1 = ExpiringDomainClaimStatusType1(data)

                return claim_status_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                claim_status_type_2_type_1 = ExpiringDomainClaimStatusType2Type1(data)

                return claim_status_type_2_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                claim_status_type_3_type_1 = ExpiringDomainClaimStatusType3Type1(data)

                return claim_status_type_3_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(
                ExpiringDomainClaimStatusType1
                | ExpiringDomainClaimStatusType2Type1
                | ExpiringDomainClaimStatusType3Type1
                | None,
                data,
            )

        claim_status = _parse_claim_status(d.pop("claim_status"))

        claimed_by = d.pop("claimed_by")

        expiring_domain = cls(
            domain_id=domain_id,
            org_id=org_id,
            fqdn=fqdn,
            tld=tld,
            status=status,
            route=route,
            expires_at=expires_at,
            days_to_expiry=days_to_expiry,
            auto_renew=auto_renew,
            in_good_standing=in_good_standing,
            at_risk=at_risk,
            renewal_blocker=renewal_blocker,
            renewal_amount_minor=renewal_amount_minor,
            renewal_currency=renewal_currency,
            trust_flow=trust_flow,
            citation_flow=citation_flow,
            referring_domains=referring_domains,
            metrics_measured_at=metrics_measured_at,
            claim_status=claim_status,
            claimed_by=claimed_by,
        )

        expiring_domain.additional_properties = d
        return expiring_domain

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
