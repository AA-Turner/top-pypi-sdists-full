from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.admin_agent_proposal import AdminAgentProposal
    from ..models.staff_customer_agent_answer_sections import StaffCustomerAgentAnswerSections


T = TypeVar("T", bound="StaffCustomerAgentAnswer")


@_attrs_define
class StaffCustomerAgentAnswer:
    """
    Attributes:
        summary (str):
        answer (str):
        draft_reply (str): Empty unless `ticket_id` was sent. Never sent to the customer.
        sections (StaffCustomerAgentAnswerSections): Which parts of the record the agent could read, by the caller's
            permissions.
        model (str):
        input_tokens (int):
        output_tokens (int):
        proposals (list[AdminAgentProposal]):
    """

    summary: str
    answer: str
    draft_reply: str
    sections: StaffCustomerAgentAnswerSections
    model: str
    input_tokens: int
    output_tokens: int
    proposals: list[AdminAgentProposal]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        summary = self.summary

        answer = self.answer

        draft_reply = self.draft_reply

        sections = self.sections.to_dict()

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
                "summary": summary,
                "answer": answer,
                "draft_reply": draft_reply,
                "sections": sections,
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
        from ..models.staff_customer_agent_answer_sections import StaffCustomerAgentAnswerSections  # noqa: PLC0415

        d = dict(src_dict)
        summary = d.pop("summary")

        answer = d.pop("answer")

        draft_reply = d.pop("draft_reply")

        sections = StaffCustomerAgentAnswerSections.from_dict(d.pop("sections"))

        model = d.pop("model")

        input_tokens = d.pop("input_tokens")

        output_tokens = d.pop("output_tokens")

        proposals = []
        _proposals = d.pop("proposals")
        for proposals_item_data in _proposals:
            proposals_item = AdminAgentProposal.from_dict(proposals_item_data)

            proposals.append(proposals_item)

        staff_customer_agent_answer = cls(
            summary=summary,
            answer=answer,
            draft_reply=draft_reply,
            sections=sections,
            model=model,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            proposals=proposals,
        )

        staff_customer_agent_answer.additional_properties = d
        return staff_customer_agent_answer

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
