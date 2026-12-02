from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.domain_takeover_plan_refusal import DomainTakeoverPlanRefusal
from ..types import UNSET, Unset

T = TypeVar("T", bound="DomainTakeoverPlan")


@_attrs_define
class DomainTakeoverPlan:
    """
    Attributes:
        domain_id (UUID):
        fqdn (str):
        from_org_id (UUID):
        registrar (str):
        refusal (DomainTakeoverPlanRefusal): Empty when it can be taken over now; otherwise the refusal code.
        expires_at (datetime.datetime | None | Unset):
        customer_term_ended_at (datetime.datetime | None | Unset):
        trust_flow (int | None | Unset):
        citation_flow (int | None | Unset):
        referring_domains (int | None | Unset):
    """

    domain_id: UUID
    fqdn: str
    from_org_id: UUID
    registrar: str
    refusal: DomainTakeoverPlanRefusal
    expires_at: datetime.datetime | None | Unset = UNSET
    customer_term_ended_at: datetime.datetime | None | Unset = UNSET
    trust_flow: int | None | Unset = UNSET
    citation_flow: int | None | Unset = UNSET
    referring_domains: int | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        domain_id = str(self.domain_id)

        fqdn = self.fqdn

        from_org_id = str(self.from_org_id)

        registrar = self.registrar

        refusal = self.refusal.value

        expires_at: None | str | Unset
        if isinstance(self.expires_at, Unset):
            expires_at = UNSET
        elif isinstance(self.expires_at, datetime.datetime):
            expires_at = self.expires_at.isoformat()
        else:
            expires_at = self.expires_at

        customer_term_ended_at: None | str | Unset
        if isinstance(self.customer_term_ended_at, Unset):
            customer_term_ended_at = UNSET
        elif isinstance(self.customer_term_ended_at, datetime.datetime):
            customer_term_ended_at = self.customer_term_ended_at.isoformat()
        else:
            customer_term_ended_at = self.customer_term_ended_at

        trust_flow: int | None | Unset
        if isinstance(self.trust_flow, Unset):
            trust_flow = UNSET
        else:
            trust_flow = self.trust_flow

        citation_flow: int | None | Unset
        if isinstance(self.citation_flow, Unset):
            citation_flow = UNSET
        else:
            citation_flow = self.citation_flow

        referring_domains: int | None | Unset
        if isinstance(self.referring_domains, Unset):
            referring_domains = UNSET
        else:
            referring_domains = self.referring_domains

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "domain_id": domain_id,
                "fqdn": fqdn,
                "from_org_id": from_org_id,
                "registrar": registrar,
                "refusal": refusal,
            }
        )
        if expires_at is not UNSET:
            field_dict["expires_at"] = expires_at
        if customer_term_ended_at is not UNSET:
            field_dict["customer_term_ended_at"] = customer_term_ended_at
        if trust_flow is not UNSET:
            field_dict["trust_flow"] = trust_flow
        if citation_flow is not UNSET:
            field_dict["citation_flow"] = citation_flow
        if referring_domains is not UNSET:
            field_dict["referring_domains"] = referring_domains

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        domain_id = UUID(d.pop("domain_id"))

        fqdn = d.pop("fqdn")

        from_org_id = UUID(d.pop("from_org_id"))

        registrar = d.pop("registrar")

        refusal = DomainTakeoverPlanRefusal(d.pop("refusal"))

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

        def _parse_customer_term_ended_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                customer_term_ended_at_type_0 = datetime.datetime.fromisoformat(data)

                return customer_term_ended_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        customer_term_ended_at = _parse_customer_term_ended_at(d.pop("customer_term_ended_at", UNSET))

        def _parse_trust_flow(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        trust_flow = _parse_trust_flow(d.pop("trust_flow", UNSET))

        def _parse_citation_flow(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        citation_flow = _parse_citation_flow(d.pop("citation_flow", UNSET))

        def _parse_referring_domains(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        referring_domains = _parse_referring_domains(d.pop("referring_domains", UNSET))

        domain_takeover_plan = cls(
            domain_id=domain_id,
            fqdn=fqdn,
            from_org_id=from_org_id,
            registrar=registrar,
            refusal=refusal,
            expires_at=expires_at,
            customer_term_ended_at=customer_term_ended_at,
            trust_flow=trust_flow,
            citation_flow=citation_flow,
            referring_domains=referring_domains,
        )

        domain_takeover_plan.additional_properties = d
        return domain_takeover_plan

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
