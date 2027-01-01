from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, BinaryIO, TextIO, TYPE_CHECKING, Generator

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

from ..models.run_by_hand_code import RunByHandCode
from ..types import UNSET, Unset






T = TypeVar("T", bound="RunByHand")



@_attrs_define
class RunByHand:
    """ 
        Attributes:
            available (bool): True when the workflow has a `workflow_dispatch` trigger, is turned
                on, and nothing known says this connection may not start it.
            code (RunByHandCode | Unset): Why not. Absent when `available`.
            reason (str | Unset): The same as a sentence a person can read. Absent when `available`.
     """

    available: bool
    code: RunByHandCode | Unset = UNSET
    reason: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)





    def to_dict(self) -> dict[str, Any]:
        available = self.available

        code: str | Unset = UNSET
        if not isinstance(self.code, Unset):
            code = self.code.value


        reason = self.reason


        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({
            "available": available,
        })
        if code is not UNSET:
            field_dict["code"] = code
        if reason is not UNSET:
            field_dict["reason"] = reason

        return field_dict



    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        available = d.pop("available")

        _code = d.pop("code", UNSET)
        code: RunByHandCode | Unset
        if isinstance(_code,  Unset):
            code = UNSET
        else:
            code = RunByHandCode(_code)




        reason = d.pop("reason", UNSET)

        run_by_hand = cls(
            available=available,
            code=code,
            reason=reason,
        )


        run_by_hand.additional_properties = d
        return run_by_hand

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
