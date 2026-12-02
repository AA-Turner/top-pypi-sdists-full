from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.admin_agent_proposal import AdminAgentProposal


T = TypeVar("T", bound="StaffAgentAnswer")


@_attrs_define
class StaffAgentAnswer:
    """
    Attributes:
        answer (str):
        model (str):
        input_tokens (int):
        output_tokens (int):
        proposals (list[AdminAgentProposal]):
    """

    answer: str
    model: str
    input_tokens: int
    output_tokens: int
    proposals: list[AdminAgentProposal]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        answer = self.answer

        model = self.model

        input_tokens = self.input_tokens

        output_tokens = self.output_tokens

        proposals = []
        for proposals_item_data in self.proposals:
            proposals_item = proposals_item_data.to_dict()
            proposals.append(proposals_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "answer": answer,
                "model": model,
                "input_tokens": input_tokens,
                "output_tokens": output_tokens,
                "proposals": proposals,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_agent_proposal import AdminAgentProposal  # noqa: PLC0415

        d = dict(src_dict)
        answer = d.pop("answer")

        model = d.pop("model")

        input_tokens = d.pop("input_tokens")

        output_tokens = d.pop("output_tokens")

        proposals = []
        _proposals = d.pop("proposals")
        for proposals_item_data in _proposals:
            proposals_item = AdminAgentProposal.from_dict(proposals_item_data)

            proposals.append(proposals_item)

        staff_agent_answer = cls(
            answer=answer,
            model=model,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            proposals=proposals,
        )

        staff_agent_answer.additional_properties = d
        return staff_agent_answer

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
