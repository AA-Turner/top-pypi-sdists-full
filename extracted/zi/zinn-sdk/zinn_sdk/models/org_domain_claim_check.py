from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.org_domain_claim_check_result import OrgDomainClaimCheckResult

if TYPE_CHECKING:
    from ..models.org_domain_claim import OrgDomainClaim


T = TypeVar("T", bound="OrgDomainClaimCheck")


@_attrs_define
class OrgDomainClaimCheck:
    """
    Attributes:
        result (OrgDomainClaimCheckResult):
        claim (OrgDomainClaim): One org domain claim and the record that proves it (DAY-1022).
    """

    result: OrgDomainClaimCheckResult
    claim: OrgDomainClaim
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        result = self.result.value

        claim = self.claim.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "result": result,
                "claim": claim,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.org_domain_claim import OrgDomainClaim  # noqa: PLC0415

        d = dict(src_dict)
        result = OrgDomainClaimCheckResult(d.pop("result"))

        claim = OrgDomainClaim.from_dict(d.pop("claim"))

        org_domain_claim_check = cls(
            result=result,
            claim=claim,
        )

        org_domain_claim_check.additional_properties = d
        return org_domain_claim_check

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
