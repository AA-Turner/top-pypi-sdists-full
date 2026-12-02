from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.principal_account_restrictions_item_reason import PrincipalAccountRestrictionsItemReason

T = TypeVar("T", bound="PrincipalAccountRestrictionsItem")


@_attrs_define
class PrincipalAccountRestrictionsItem:
    """
    Attributes:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        reason (PrincipalAccountRestrictionsItemReason): `past_due` — a subscription the dunning ladder suspended for
            non-payment; `suspended` — the organisation itself is suspended.
    """

    org_id: UUID
    reason: PrincipalAccountRestrictionsItemReason
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        org_id = str(self.org_id)

        reason = self.reason.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "org_id": org_id,
                "reason": reason,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        org_id = UUID(d.pop("org_id"))

        reason = PrincipalAccountRestrictionsItemReason(d.pop("reason"))

        principal_account_restrictions_item = cls(
            org_id=org_id,
            reason=reason,
        )

        principal_account_restrictions_item.additional_properties = d
        return principal_account_restrictions_item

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
