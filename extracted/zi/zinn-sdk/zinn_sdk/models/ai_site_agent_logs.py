from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.ai_site_agent_log_source import AiSiteAgentLogSource


T = TypeVar("T", bound="AiSiteAgentLogs")


@_attrs_define
class AiSiteAgentLogs:
    """
    Attributes:
        channel (str): How the server was read — `direct` when we read the machine ourselves, `hosting_api` when we
            asked the hosting platform's API, empty when neither was possible.
        incomplete (bool):
        sources (list[AiSiteAgentLogSource]):
    """

    channel: str
    incomplete: bool
    sources: list[AiSiteAgentLogSource]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        channel = self.channel

        incomplete = self.incomplete

        sources = []
        for sources_item_data in self.sources:
            sources_item = sources_item_data.to_dict()
            sources.append(sources_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "channel": channel,
                "incomplete": incomplete,
                "sources": sources,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ai_site_agent_log_source import AiSiteAgentLogSource  # noqa: PLC0415

        d = dict(src_dict)
        channel = d.pop("channel")

        incomplete = d.pop("incomplete")

        sources = []
        _sources = d.pop("sources")
        for sources_item_data in _sources:
            sources_item = AiSiteAgentLogSource.from_dict(sources_item_data)

            sources.append(sources_item)

        ai_site_agent_logs = cls(
            channel=channel,
            incomplete=incomplete,
            sources=sources,
        )

        ai_site_agent_logs.additional_properties = d
        return ai_site_agent_logs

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
