from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, BinaryIO, TextIO, TYPE_CHECKING, Generator

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

from ..models.poll_cost_state import PollCostState
from ..types import UNSET, Unset






T = TypeVar("T", bound="PollCost")



@_attrs_define
class PollCost:
    """ What one refresh of a GraphQL budget costs, in points. `unknown` means the backend has no cost for it yet, which is
    not a cost of zero.

        Attributes:
            state (PollCostState): Whether the backend knows the cost.
            points (int | Unset): The points the most recent call was charged. Present only when `state` is `known`.
     """

    state: PollCostState
    points: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)





    def to_dict(self) -> dict[str, Any]:
        state = self.state.value

        points = self.points


        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({
            "state": state,
        })
        if points is not UNSET:
            field_dict["points"] = points

        return field_dict



    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        state = PollCostState(d.pop("state"))




        points = d.pop("points", UNSET)

        poll_cost = cls(
            state=state,
            points=points,
        )


        poll_cost.additional_properties = d
        return poll_cost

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
