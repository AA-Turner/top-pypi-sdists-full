from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, BinaryIO, Generator, TextIO, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.approval_decision_decision import ApprovalDecisionDecision
from ..types import UNSET, Unset

T = TypeVar("T", bound="ApprovalDecision")


@_attrs_define
class ApprovalDecision:
    """What the person decides for one tool call the agent waits on.

    Attributes:
        tool_use_id (str): The call, as the turn's `turn.ended` names it in `approvals`.
        decision (ApprovalDecisionDecision): `refuse`: the call does not run, and the model reads that the person
            refused it; `once`: it runs; `always`: it runs, and its tool runs without
            asking for the rest of the conversation. A call with a `question` takes no
            `always`: `400`.
        reason (str | Unset): Why the person refuses the call, which the model reads; ignored otherwise.
    """

    tool_use_id: str
    decision: ApprovalDecisionDecision
    reason: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        tool_use_id = self.tool_use_id

        decision = self.decision.value

        reason = self.reason

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "toolUseId": tool_use_id,
                "decision": decision,
            }
        )
        if reason is not UNSET:
            field_dict["reason"] = reason

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        tool_use_id = d.pop("toolUseId")

        decision = ApprovalDecisionDecision(d.pop("decision"))

        reason = d.pop("reason", UNSET)

        approval_decision = cls(
            tool_use_id=tool_use_id,
            decision=decision,
            reason=reason,
        )

        approval_decision.additional_properties = d
        return approval_decision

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
