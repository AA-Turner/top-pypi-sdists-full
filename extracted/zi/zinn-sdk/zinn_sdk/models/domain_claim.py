from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.domain_claim_status import DomainClaimStatus
from ..models.registration_route_key import RegistrationRouteKey

T = TypeVar("T", bound="DomainClaim")


@_attrs_define
class DomainClaim:
    """
    Attributes:
        domain_id (UUID):
        fqdn (str):
        status (DomainClaimStatus):
        claimed_by (str):
        reason (str):
        route (RegistrationRouteKey): Which registrar buys the name. `default` is the organisation's own registrar
            connection and behaves exactly as it always has. `cloudflare` is an additional, deliberately-chosen route: it is
            cheaper at wholesale, and it **locks the domain to Cloudflare nameservers** for as long as we hold it, which is
            why the customer picks it rather than a balancer picking for them.
        trust_flow_at_claim (int | None): The authority reading **as it stood when the decision was taken**, captured
            rather than joined. A join would re-render an old decision against today's numbers and make a correct call look
            wrong.
        citation_flow_at_claim (int | None):
        referring_domains_at_claim (int | None):
        expires_at_claim (datetime.datetime | None):
        created_at (datetime.datetime):
    """

    domain_id: UUID
    fqdn: str
    status: DomainClaimStatus
    claimed_by: str
    reason: str
    route: RegistrationRouteKey
    trust_flow_at_claim: int | None
    citation_flow_at_claim: int | None
    referring_domains_at_claim: int | None
    expires_at_claim: datetime.datetime | None
    created_at: datetime.datetime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        domain_id = str(self.domain_id)

        fqdn = self.fqdn

        status = self.status.value

        claimed_by = self.claimed_by

        reason = self.reason

        route = self.route.value

        trust_flow_at_claim: int | None
        trust_flow_at_claim = self.trust_flow_at_claim

        citation_flow_at_claim: int | None
        citation_flow_at_claim = self.citation_flow_at_claim

        referring_domains_at_claim: int | None
        referring_domains_at_claim = self.referring_domains_at_claim

        expires_at_claim: None | str
        if isinstance(self.expires_at_claim, datetime.datetime):
            expires_at_claim = self.expires_at_claim.isoformat()
        else:
            expires_at_claim = self.expires_at_claim

        created_at = self.created_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "domain_id": domain_id,
                "fqdn": fqdn,
                "status": status,
                "claimed_by": claimed_by,
                "reason": reason,
                "route": route,
                "trust_flow_at_claim": trust_flow_at_claim,
                "citation_flow_at_claim": citation_flow_at_claim,
                "referring_domains_at_claim": referring_domains_at_claim,
                "expires_at_claim": expires_at_claim,
                "created_at": created_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        domain_id = UUID(d.pop("domain_id"))

        fqdn = d.pop("fqdn")

        status = DomainClaimStatus(d.pop("status"))

        claimed_by = d.pop("claimed_by")

        reason = d.pop("reason")

        route = RegistrationRouteKey(d.pop("route"))

        def _parse_trust_flow_at_claim(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        trust_flow_at_claim = _parse_trust_flow_at_claim(d.pop("trust_flow_at_claim"))

        def _parse_citation_flow_at_claim(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        citation_flow_at_claim = _parse_citation_flow_at_claim(d.pop("citation_flow_at_claim"))

        def _parse_referring_domains_at_claim(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        referring_domains_at_claim = _parse_referring_domains_at_claim(d.pop("referring_domains_at_claim"))

        def _parse_expires_at_claim(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                expires_at_claim_type_0 = datetime.datetime.fromisoformat(data)

                return expires_at_claim_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        expires_at_claim = _parse_expires_at_claim(d.pop("expires_at_claim"))

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        domain_claim = cls(
            domain_id=domain_id,
            fqdn=fqdn,
            status=status,
            claimed_by=claimed_by,
            reason=reason,
            route=route,
            trust_flow_at_claim=trust_flow_at_claim,
            citation_flow_at_claim=citation_flow_at_claim,
            referring_domains_at_claim=referring_domains_at_claim,
            expires_at_claim=expires_at_claim,
            created_at=created_at,
        )

        domain_claim.additional_properties = d
        return domain_claim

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
