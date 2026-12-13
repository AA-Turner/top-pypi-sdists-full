from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.publisher_application_payout_method import PublisherApplicationPayoutMethod
from ..models.publisher_application_proof_method import PublisherApplicationProofMethod
from ..models.publisher_application_state import PublisherApplicationState

if TYPE_CHECKING:
    from ..models.publisher_application_proof import PublisherApplicationProof


T = TypeVar("T", bound="PublisherApplication")


@_attrs_define
class PublisherApplication:
    """
    Attributes:
        id (UUID):
        domain (str):
        state (PublisherApplicationState):
        price_minor (int):
        currency (str):
        turnaround_days (int):
        dofollow (bool):
        contact_email (str):
        payout_method (PublisherApplicationPayoutMethod):
        payout_email (str):
        terms_version (str):
        proof_method (PublisherApplicationProofMethod):
        proved_at (datetime.datetime | None):
        last_checked_at (datetime.datetime | None):
        decided_at (datetime.datetime | None):
        decision_note (str):
        created_at (datetime.datetime | None):
        proof (PublisherApplicationProof):
    """

    id: UUID
    domain: str
    state: PublisherApplicationState
    price_minor: int
    currency: str
    turnaround_days: int
    dofollow: bool
    contact_email: str
    payout_method: PublisherApplicationPayoutMethod
    payout_email: str
    terms_version: str
    proof_method: PublisherApplicationProofMethod
    proved_at: datetime.datetime | None
    last_checked_at: datetime.datetime | None
    decided_at: datetime.datetime | None
    decision_note: str
    created_at: datetime.datetime | None
    proof: PublisherApplicationProof
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        domain = self.domain

        state = self.state.value

        price_minor = self.price_minor

        currency = self.currency

        turnaround_days = self.turnaround_days

        dofollow = self.dofollow

        contact_email = self.contact_email

        payout_method = self.payout_method.value

        payout_email = self.payout_email

        terms_version = self.terms_version

        proof_method = self.proof_method.value

        proved_at: None | str
        if isinstance(self.proved_at, datetime.datetime):
            proved_at = self.proved_at.isoformat()
        else:
            proved_at = self.proved_at

        last_checked_at: None | str
        if isinstance(self.last_checked_at, datetime.datetime):
            last_checked_at = self.last_checked_at.isoformat()
        else:
            last_checked_at = self.last_checked_at

        decided_at: None | str
        if isinstance(self.decided_at, datetime.datetime):
            decided_at = self.decided_at.isoformat()
        else:
            decided_at = self.decided_at

        decision_note = self.decision_note

        created_at: None | str
        if isinstance(self.created_at, datetime.datetime):
            created_at = self.created_at.isoformat()
        else:
            created_at = self.created_at

        proof = self.proof.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "domain": domain,
                "state": state,
                "price_minor": price_minor,
                "currency": currency,
                "turnaround_days": turnaround_days,
                "dofollow": dofollow,
                "contact_email": contact_email,
                "payout_method": payout_method,
                "payout_email": payout_email,
                "terms_version": terms_version,
                "proof_method": proof_method,
                "proved_at": proved_at,
                "last_checked_at": last_checked_at,
                "decided_at": decided_at,
                "decision_note": decision_note,
                "created_at": created_at,
                "proof": proof,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.publisher_application_proof import PublisherApplicationProof  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        domain = d.pop("domain")

        state = PublisherApplicationState(d.pop("state"))

        price_minor = d.pop("price_minor")

        currency = d.pop("currency")

        turnaround_days = d.pop("turnaround_days")

        dofollow = d.pop("dofollow")

        contact_email = d.pop("contact_email")

        payout_method = PublisherApplicationPayoutMethod(d.pop("payout_method"))

        payout_email = d.pop("payout_email")

        terms_version = d.pop("terms_version")

        proof_method = PublisherApplicationProofMethod(d.pop("proof_method"))

        def _parse_proved_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                proved_at_type_0 = datetime.datetime.fromisoformat(data)

                return proved_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        proved_at = _parse_proved_at(d.pop("proved_at"))

        def _parse_last_checked_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_checked_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_checked_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        last_checked_at = _parse_last_checked_at(d.pop("last_checked_at"))

        def _parse_decided_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                decided_at_type_0 = datetime.datetime.fromisoformat(data)

                return decided_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        decided_at = _parse_decided_at(d.pop("decided_at"))

        decision_note = d.pop("decision_note")

        def _parse_created_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                created_at_type_0 = datetime.datetime.fromisoformat(data)

                return created_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        created_at = _parse_created_at(d.pop("created_at"))

        proof = PublisherApplicationProof.from_dict(d.pop("proof"))

        publisher_application = cls(
            id=id,
            domain=domain,
            state=state,
            price_minor=price_minor,
            currency=currency,
            turnaround_days=turnaround_days,
            dofollow=dofollow,
            contact_email=contact_email,
            payout_method=payout_method,
            payout_email=payout_email,
            terms_version=terms_version,
            proof_method=proof_method,
            proved_at=proved_at,
            last_checked_at=last_checked_at,
            decided_at=decided_at,
            decision_note=decision_note,
            created_at=created_at,
            proof=proof,
        )

        publisher_application.additional_properties = d
        return publisher_application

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
