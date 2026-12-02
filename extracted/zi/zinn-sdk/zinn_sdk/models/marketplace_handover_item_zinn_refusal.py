from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="MarketplaceHandoverItemZinnRefusal")


@_attrs_define
class MarketplaceHandoverItemZinnRefusal:
    """Why the platform could not move the asset yet, as codes the screen renders in the reader's language — `code`
    (`ZONE_COLLISION`, `TRANSFER_REFUSED`, `NOT_SELLERS`, `GONE`, `FAILED`) and `blockers`, the site-transfer guard's
    own codes. Empty once the move has happened.

        Attributes:
            code (str | Unset):
            blockers (list[str] | Unset):
    """

    code: str | Unset = UNSET
    blockers: list[str] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        code = self.code

        blockers: list[str] | Unset = UNSET
        if not isinstance(self.blockers, Unset):
            blockers = self.blockers

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if code is not UNSET:
            field_dict["code"] = code
        if blockers is not UNSET:
            field_dict["blockers"] = blockers

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        code = d.pop("code", UNSET)

        blockers = cast(list[str], d.pop("blockers", UNSET))

        marketplace_handover_item_zinn_refusal = cls(
            code=code,
            blockers=blockers,
        )

        marketplace_handover_item_zinn_refusal.additional_properties = d
        return marketplace_handover_item_zinn_refusal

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
