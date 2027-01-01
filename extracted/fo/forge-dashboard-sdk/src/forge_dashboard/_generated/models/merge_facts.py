from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, BinaryIO, TextIO, TYPE_CHECKING, Generator

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

from ..models.forge import Forge
from ..models.merge_facts_state import MergeFactsState






T = TypeVar("T", bound="MergeFacts")



@_attrs_define
class MergeFacts:
    """ 
        Attributes:
            forge (Forge):
            full_name (str):
            number (int):
            held (bool): False when the pull request is on no wait chip. The fields below are then empty.
            explanation (str): Why there is nothing to report. Empty when `held` is true.
            state (MergeFactsState): The chip. Empty when `held` is false.
            mergeability (str): The forge's own mergeable value, unmapped.
            merge_state (str): The forge's own merge-state value, unmapped.
            head_sha (str):
            held_for_seconds (int): How long the state has held.
     """

    forge: Forge
    full_name: str
    number: int
    held: bool
    explanation: str
    state: MergeFactsState
    mergeability: str
    merge_state: str
    head_sha: str
    held_for_seconds: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)





    def to_dict(self) -> dict[str, Any]:
        forge = self.forge.value

        full_name = self.full_name

        number = self.number

        held = self.held

        explanation = self.explanation

        state = self.state.value

        mergeability = self.mergeability

        merge_state = self.merge_state

        head_sha = self.head_sha

        held_for_seconds = self.held_for_seconds


        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({
            "forge": forge,
            "fullName": full_name,
            "number": number,
            "held": held,
            "explanation": explanation,
            "state": state,
            "mergeability": mergeability,
            "mergeState": merge_state,
            "headSha": head_sha,
            "heldForSeconds": held_for_seconds,
        })

        return field_dict



    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        forge = Forge(d.pop("forge"))




        full_name = d.pop("fullName")

        number = d.pop("number")

        held = d.pop("held")

        explanation = d.pop("explanation")

        state = MergeFactsState(d.pop("state"))




        mergeability = d.pop("mergeability")

        merge_state = d.pop("mergeState")

        head_sha = d.pop("headSha")

        held_for_seconds = d.pop("heldForSeconds")

        merge_facts = cls(
            forge=forge,
            full_name=full_name,
            number=number,
            held=held,
            explanation=explanation,
            state=state,
            mergeability=mergeability,
            merge_state=merge_state,
            head_sha=head_sha,
            held_for_seconds=held_for_seconds,
        )


        merge_facts.additional_properties = d
        return merge_facts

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
