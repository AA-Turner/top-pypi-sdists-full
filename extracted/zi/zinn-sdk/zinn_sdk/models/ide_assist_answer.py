from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="IdeAssistAnswer")


@_attrs_define
class IdeAssistAnswer:
    """One reply from the editor's assistant.

    Attributes:
        action (str): The action this answers, echoed so the editor can render it correctly.
        answer (str): The assistant's answer, as markdown. Never blank on a `200` — an empty answer is a `422`, because
            the call was paid for either way and a blank panel in an editor is indistinguishable from a broken one.
        proposal (str): The complete replacement for the region that was sent, or empty. Non-empty only for an editing
            action, and only when the model returned exactly one well-formed code block with nothing elided — an answer that
            leaves part of the file out is refused rather than offered, because applying it would delete whatever it stood
            for. **A suggestion, never an instruction:** the editor diffs it and applies it only after the customer
            approves.
        model (str): The model that answered, so the editor can show what the customer paid for.
        funding (str): Which route paid — the customer's own provider key, their Zinn® credit, or their included
            allowance. The same decision the AI page renders, never a second one.
    """

    action: str
    answer: str
    proposal: str
    model: str
    funding: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        action = self.action

        answer = self.answer

        proposal = self.proposal

        model = self.model

        funding = self.funding

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "action": action,
                "answer": answer,
                "proposal": proposal,
                "model": model,
                "funding": funding,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        action = d.pop("action")

        answer = d.pop("answer")

        proposal = d.pop("proposal")

        model = d.pop("model")

        funding = d.pop("funding")

        ide_assist_answer = cls(
            action=action,
            answer=answer,
            proposal=proposal,
            model=model,
            funding=funding,
        )

        ide_assist_answer.additional_properties = d
        return ide_assist_answer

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
