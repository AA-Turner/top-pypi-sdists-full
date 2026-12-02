from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.set_ads_own_share_body_share_mode import SetAdsOwnShareBodyShareMode
from ..types import UNSET, Unset

T = TypeVar("T", bound="SetAdsOwnShareBody")


@_attrs_define
class SetAdsOwnShareBody:
    """
    Attributes:
        org_id (UUID | Unset):
        share_learning (bool | Unset):
        share_mode (SetAdsOwnShareBodyShareMode | Unset):
    """

    org_id: UUID | Unset = UNSET
    share_learning: bool | Unset = UNSET
    share_mode: SetAdsOwnShareBodyShareMode | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        org_id: str | Unset = UNSET
        if not isinstance(self.org_id, Unset):
            org_id = str(self.org_id)

        share_learning = self.share_learning

        share_mode: str | Unset = UNSET
        if not isinstance(self.share_mode, Unset):
            share_mode = self.share_mode.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if org_id is not UNSET:
            field_dict["org_id"] = org_id
        if share_learning is not UNSET:
            field_dict["share_learning"] = share_learning
        if share_mode is not UNSET:
            field_dict["share_mode"] = share_mode

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        _org_id = d.pop("org_id", UNSET)
        org_id: UUID | Unset
        if isinstance(_org_id, Unset):
            org_id = UNSET
        else:
            org_id = UUID(_org_id)

        share_learning = d.pop("share_learning", UNSET)

        _share_mode = d.pop("share_mode", UNSET)
        share_mode: SetAdsOwnShareBodyShareMode | Unset
        if isinstance(_share_mode, Unset):
            share_mode = UNSET
        else:
            share_mode = SetAdsOwnShareBodyShareMode(_share_mode)

        set_ads_own_share_body = cls(
            org_id=org_id,
            share_learning=share_learning,
            share_mode=share_mode,
        )

        set_ads_own_share_body.additional_properties = d
        return set_ads_own_share_body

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
