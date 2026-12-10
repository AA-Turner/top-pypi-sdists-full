from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.org_domain_claim import OrgDomainClaim


T = TypeVar("T", bound="OrgDomainClaimList")


@_attrs_define
class OrgDomainClaimList:
    """
    Attributes:
        claims (list[OrgDomainClaim]):
        max_claims (int):
    """

    claims: list[OrgDomainClaim]
    max_claims: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        claims = []
        for claims_item_data in self.claims:
            claims_item = claims_item_data.to_dict()
            claims.append(claims_item)

        max_claims = self.max_claims

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "claims": claims,
                "max_claims": max_claims,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.org_domain_claim import OrgDomainClaim  # noqa: PLC0415

        d = dict(src_dict)
        claims = []
        _claims = d.pop("claims")
        for claims_item_data in _claims:
            claims_item = OrgDomainClaim.from_dict(claims_item_data)

            claims.append(claims_item)

        max_claims = d.pop("max_claims")

        org_domain_claim_list = cls(
            claims=claims,
            max_claims=max_claims,
        )

        org_domain_claim_list.additional_properties = d
        return org_domain_claim_list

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
