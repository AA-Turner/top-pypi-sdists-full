from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.org_domain_claim_state import OrgDomainClaimState

if TYPE_CHECKING:
    from ..models.org_domain_claim_record import OrgDomainClaimRecord


T = TypeVar("T", bound="OrgDomainClaim")


@_attrs_define
class OrgDomainClaim:
    """One org domain claim and the record that proves it (DAY-1022).

    Attributes:
        id (UUID):
        domain (str):
        state (OrgDomainClaimState):
        claimed_at (datetime.datetime):
        verified_at (datetime.datetime | None):
        last_checked_at (datetime.datetime | None):
        expires_at (datetime.datetime | None): When an unproven claim is removed; null once verified.
        records (list[OrgDomainClaimRecord]):
    """

    id: UUID
    domain: str
    state: OrgDomainClaimState
    claimed_at: datetime.datetime
    verified_at: datetime.datetime | None
    last_checked_at: datetime.datetime | None
    expires_at: datetime.datetime | None
    records: list[OrgDomainClaimRecord]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        domain = self.domain

        state = self.state.value

        claimed_at = self.claimed_at.isoformat()

        verified_at: None | str
        if isinstance(self.verified_at, datetime.datetime):
            verified_at = self.verified_at.isoformat()
        else:
            verified_at = self.verified_at

        last_checked_at: None | str
        if isinstance(self.last_checked_at, datetime.datetime):
            last_checked_at = self.last_checked_at.isoformat()
        else:
            last_checked_at = self.last_checked_at

        expires_at: None | str
        if isinstance(self.expires_at, datetime.datetime):
            expires_at = self.expires_at.isoformat()
        else:
            expires_at = self.expires_at

        records = []
        for records_item_data in self.records:
            records_item = records_item_data.to_dict()
            records.append(records_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "domain": domain,
                "state": state,
                "claimed_at": claimed_at,
                "verified_at": verified_at,
                "last_checked_at": last_checked_at,
                "expires_at": expires_at,
                "records": records,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.org_domain_claim_record import OrgDomainClaimRecord  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        domain = d.pop("domain")

        state = OrgDomainClaimState(d.pop("state"))

        claimed_at = datetime.datetime.fromisoformat(d.pop("claimed_at"))

        def _parse_verified_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                verified_at_type_0 = datetime.datetime.fromisoformat(data)

                return verified_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        verified_at = _parse_verified_at(d.pop("verified_at"))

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

        records = []
        _records = d.pop("records")
        for records_item_data in _records:
            records_item = OrgDomainClaimRecord.from_dict(records_item_data)

            records.append(records_item)

        org_domain_claim = cls(
            id=id,
            domain=domain,
            state=state,
            claimed_at=claimed_at,
            verified_at=verified_at,
            last_checked_at=last_checked_at,
            expires_at=expires_at,
            records=records,
        )

        org_domain_claim.additional_properties = d
        return org_domain_claim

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
