from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="IncludedDomainAllowance")


@_attrs_define
class IncludedDomainAllowance:
    """The free domains an organization has left to claim (P1-105).

    Attributes:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        remaining (int): Free domains left; -1 when unlimited.
        unlimited (bool):
        eligible (bool): True when at least one can be claimed now.
        endings (list[str]): The endings (TLDs, lower case, no dot) a free domain may use.
        any_ending (bool): True when any ending is covered.
        yearly_only (bool): Only a yearly plan term grants a free domain.
        lock_months (int): Months a claimed domain stays before it may move free.
    """

    org_id: UUID
    remaining: int
    unlimited: bool
    eligible: bool
    endings: list[str]
    any_ending: bool
    yearly_only: bool
    lock_months: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        org_id = str(self.org_id)

        remaining = self.remaining

        unlimited = self.unlimited

        eligible = self.eligible

        endings = self.endings

        any_ending = self.any_ending

        yearly_only = self.yearly_only

        lock_months = self.lock_months

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "org_id": org_id,
                "remaining": remaining,
                "unlimited": unlimited,
                "eligible": eligible,
                "endings": endings,
                "any_ending": any_ending,
                "yearly_only": yearly_only,
                "lock_months": lock_months,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        org_id = UUID(d.pop("org_id"))

        remaining = d.pop("remaining")

        unlimited = d.pop("unlimited")

        eligible = d.pop("eligible")

        endings = cast(list[str], d.pop("endings"))

        any_ending = d.pop("any_ending")

        yearly_only = d.pop("yearly_only")

        lock_months = d.pop("lock_months")

        included_domain_allowance = cls(
            org_id=org_id,
            remaining=remaining,
            unlimited=unlimited,
            eligible=eligible,
            endings=endings,
            any_ending=any_ending,
            yearly_only=yearly_only,
            lock_months=lock_months,
        )

        included_domain_allowance.additional_properties = d
        return included_domain_allowance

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
