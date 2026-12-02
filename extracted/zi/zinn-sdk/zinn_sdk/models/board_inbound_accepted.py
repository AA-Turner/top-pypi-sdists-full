from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="BoardInboundAccepted")


@_attrs_define
class BoardInboundAccepted:
    """
    Attributes:
        accepted (bool):
        rules_fired (int | Unset):
        detail (str | Unset):
    """

    accepted: bool
    rules_fired: int | Unset = UNSET
    detail: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        accepted = self.accepted

        rules_fired = self.rules_fired

        detail = self.detail

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "accepted": accepted,
            }
        )
        if rules_fired is not UNSET:
            field_dict["rules_fired"] = rules_fired
        if detail is not UNSET:
            field_dict["detail"] = detail

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        accepted = d.pop("accepted")

        rules_fired = d.pop("rules_fired", UNSET)

        detail = d.pop("detail", UNSET)

        board_inbound_accepted = cls(
            accepted=accepted,
            rules_fired=rules_fired,
            detail=detail,
        )

        board_inbound_accepted.additional_properties = d
        return board_inbound_accepted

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
