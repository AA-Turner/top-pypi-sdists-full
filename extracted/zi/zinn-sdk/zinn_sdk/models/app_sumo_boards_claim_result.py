from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.app_sumo_boards_claim_result_code import AppSumoBoardsClaimResultCode
from ..types import UNSET, Unset

T = TypeVar("T", bound="AppSumoBoardsClaimResult")


@_attrs_define
class AppSumoBoardsClaimResult:
    """
    Attributes:
        claimed (bool):
        org_id (UUID | Unset):
        subscription_id (UUID | Unset):
        code (AppSumoBoardsClaimResultCode | Unset):
    """

    claimed: bool
    org_id: UUID | Unset = UNSET
    subscription_id: UUID | Unset = UNSET
    code: AppSumoBoardsClaimResultCode | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        claimed = self.claimed

        org_id: str | Unset = UNSET
        if not isinstance(self.org_id, Unset):
            org_id = str(self.org_id)

        subscription_id: str | Unset = UNSET
        if not isinstance(self.subscription_id, Unset):
            subscription_id = str(self.subscription_id)

        code: str | Unset = UNSET
        if not isinstance(self.code, Unset):
            code = self.code.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "claimed": claimed,
            }
        )
        if org_id is not UNSET:
            field_dict["org_id"] = org_id
        if subscription_id is not UNSET:
            field_dict["subscription_id"] = subscription_id
        if code is not UNSET:
            field_dict["code"] = code

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        claimed = d.pop("claimed")

        _org_id = d.pop("org_id", UNSET)
        org_id: UUID | Unset
        if isinstance(_org_id, Unset):
            org_id = UNSET
        else:
            org_id = UUID(_org_id)

        _subscription_id = d.pop("subscription_id", UNSET)
        subscription_id: UUID | Unset
        if isinstance(_subscription_id, Unset):
            subscription_id = UNSET
        else:
            subscription_id = UUID(_subscription_id)

        _code = d.pop("code", UNSET)
        code: AppSumoBoardsClaimResultCode | Unset
        if isinstance(_code, Unset):
            code = UNSET
        else:
            code = AppSumoBoardsClaimResultCode(_code)

        app_sumo_boards_claim_result = cls(
            claimed=claimed,
            org_id=org_id,
            subscription_id=subscription_id,
            code=code,
        )

        app_sumo_boards_claim_result.additional_properties = d
        return app_sumo_boards_claim_result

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
