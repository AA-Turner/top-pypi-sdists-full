from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.chat_agent import ChatAgent
    from ..models.chat_agent_reindex_runs_item import ChatAgentReindexRunsItem


T = TypeVar("T", bound="ChatAgentReindex")


@_attrs_define
class ChatAgentReindex:
    """
    Attributes:
        agent (ChatAgent): One site's AI chat agent (W42-L, `docs/594`). Everything a visitor sees is the customer's own
            branding — this product is white-label by default.
        runs (list[ChatAgentReindexRunsItem]):
    """

    agent: ChatAgent
    runs: list[ChatAgentReindexRunsItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        agent = self.agent.to_dict()

        runs = []
        for runs_item_data in self.runs:
            runs_item = runs_item_data.to_dict()
            runs.append(runs_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "agent": agent,
                "runs": runs,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.chat_agent import ChatAgent  # noqa: PLC0415
        from ..models.chat_agent_reindex_runs_item import ChatAgentReindexRunsItem  # noqa: PLC0415

        d = dict(src_dict)
        agent = ChatAgent.from_dict(d.pop("agent"))

        runs = []
        _runs = d.pop("runs")
        for runs_item_data in _runs:
            runs_item = ChatAgentReindexRunsItem.from_dict(runs_item_data)

            runs.append(runs_item)

        chat_agent_reindex = cls(
            agent=agent,
            runs=runs,
        )

        chat_agent_reindex.additional_properties = d
        return chat_agent_reindex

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
