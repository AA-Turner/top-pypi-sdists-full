from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.agent_sentence_params import AgentSentenceParams


T = TypeVar("T", bound="AgentSentence")


@_attrs_define
class AgentSentence:
    """One authored sentence from the agent (`engine.ai.agent_copy`). `code` names the template, `params` holds its data (a
    domain, a name, a count; a nested sentence is itself an AgentSentence) and `text` is the English. An empty `code`
    marks words a person wrote (a staff rejection reason), shown as written in every language.

        Attributes:
            code (str):
            params (AgentSentenceParams):
            text (str):
    """

    code: str
    params: AgentSentenceParams
    text: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        code = self.code

        params = self.params.to_dict()

        text = self.text

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "code": code,
                "params": params,
                "text": text,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.agent_sentence_params import AgentSentenceParams  # noqa: PLC0415

        d = dict(src_dict)
        code = d.pop("code")

        params = AgentSentenceParams.from_dict(d.pop("params"))

        text = d.pop("text")

        agent_sentence = cls(
            code=code,
            params=params,
            text=text,
        )

        agent_sentence.additional_properties = d
        return agent_sentence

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
