from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define

from ..models.code_care_choose_tier import CodeCareChooseTier
from ..types import UNSET, Unset

T = TypeVar("T", bound="CodeCareChoose")


@_attrs_define
class CodeCareChoose:
    """
    Attributes:
        tier (CodeCareChooseTier):
        org_id (UUID | Unset):
        currency (str | Unset):
        gateway (str | Unset):
    """

    tier: CodeCareChooseTier
    org_id: UUID | Unset = UNSET
    currency: str | Unset = UNSET
    gateway: str | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        tier = self.tier.value

        org_id: str | Unset = UNSET
        if not isinstance(self.org_id, Unset):
            org_id = str(self.org_id)

        currency = self.currency

        gateway = self.gateway

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "tier": tier,
            }
        )
        if org_id is not UNSET:
            field_dict["org_id"] = org_id
        if currency is not UNSET:
            field_dict["currency"] = currency
        if gateway is not UNSET:
            field_dict["gateway"] = gateway

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        tier = CodeCareChooseTier(d.pop("tier"))

        _org_id = d.pop("org_id", UNSET)
        org_id: UUID | Unset
        if isinstance(_org_id, Unset):
            org_id = UNSET
        else:
            org_id = UUID(_org_id)

        currency = d.pop("currency", UNSET)

        gateway = d.pop("gateway", UNSET)

        code_care_choose = cls(
            tier=tier,
            org_id=org_id,
            currency=currency,
            gateway=gateway,
        )

        return code_care_choose
