from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.lead_purchase_item_found_via import LeadPurchaseItemFoundVia
from ..models.lead_purchase_item_verified_by import LeadPurchaseItemVerifiedBy
from ..types import UNSET, Unset

T = TypeVar("T", bound="LeadPurchaseItem")


@_attrs_define
class LeadPurchaseItem:
    """
    Attributes:
        id (UUID):
        email (str):
        domain (str):
        company (str):
        country (str):
        niches (list[str]):
        is_role (bool):
        source (str): Where the lead came from (a licensed vendor or the house store's own source).
        found_via (LeadPurchaseItemFoundVia):
        supplier_check (str | Unset): The supplier's own check of the address on a lead found live (`valid`, `risky`,
            `catch_all`, `unchecked` …); empty on a store lead. Only a plain `valid` skips the second paid check.
        verified_by (LeadPurchaseItemVerifiedBy | Unset): Who said the delivered address is valid: `supplier` (its own
            plain "valid") or `second_check` (our paid check, run on every doubtful address). Empty on a store lead.
        acquired_at (datetime.datetime | None | Unset):
    """

    id: UUID
    email: str
    domain: str
    company: str
    country: str
    niches: list[str]
    is_role: bool
    source: str
    found_via: LeadPurchaseItemFoundVia
    supplier_check: str | Unset = UNSET
    verified_by: LeadPurchaseItemVerifiedBy | Unset = UNSET
    acquired_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        email = self.email

        domain = self.domain

        company = self.company

        country = self.country

        niches = self.niches

        is_role = self.is_role

        source = self.source

        found_via = self.found_via.value

        supplier_check = self.supplier_check

        verified_by: str | Unset = UNSET
        if not isinstance(self.verified_by, Unset):
            verified_by = self.verified_by.value

        acquired_at: None | str | Unset
        if isinstance(self.acquired_at, Unset):
            acquired_at = UNSET
        elif isinstance(self.acquired_at, datetime.datetime):
            acquired_at = self.acquired_at.isoformat()
        else:
            acquired_at = self.acquired_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "email": email,
                "domain": domain,
                "company": company,
                "country": country,
                "niches": niches,
                "is_role": is_role,
                "source": source,
                "found_via": found_via,
            }
        )
        if supplier_check is not UNSET:
            field_dict["supplier_check"] = supplier_check
        if verified_by is not UNSET:
            field_dict["verified_by"] = verified_by
        if acquired_at is not UNSET:
            field_dict["acquired_at"] = acquired_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        email = d.pop("email")

        domain = d.pop("domain")

        company = d.pop("company")

        country = d.pop("country")

        niches = cast(list[str], d.pop("niches"))

        is_role = d.pop("is_role")

        source = d.pop("source")

        found_via = LeadPurchaseItemFoundVia(d.pop("found_via"))

        supplier_check = d.pop("supplier_check", UNSET)

        _verified_by = d.pop("verified_by", UNSET)
        verified_by: LeadPurchaseItemVerifiedBy | Unset
        if isinstance(_verified_by, Unset):
            verified_by = UNSET
        else:
            verified_by = LeadPurchaseItemVerifiedBy(_verified_by)

        def _parse_acquired_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                acquired_at_type_0 = datetime.datetime.fromisoformat(data)

                return acquired_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        acquired_at = _parse_acquired_at(d.pop("acquired_at", UNSET))

        lead_purchase_item = cls(
            id=id,
            email=email,
            domain=domain,
            company=company,
            country=country,
            niches=niches,
            is_role=is_role,
            source=source,
            found_via=found_via,
            supplier_check=supplier_check,
            verified_by=verified_by,
            acquired_at=acquired_at,
        )

        lead_purchase_item.additional_properties = d
        return lead_purchase_item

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
