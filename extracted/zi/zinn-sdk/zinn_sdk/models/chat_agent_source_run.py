from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.chat_agent_source import ChatAgentSource


T = TypeVar("T", bound="ChatAgentSourceRun")


@_attrs_define
class ChatAgentSourceRun:
    """
    Attributes:
        source (ChatAgentSource): One place the agent's knowledge comes from, and how that last went.
        pages_read (int | Unset):
        truncated (None | str | Unset): ⛔ Present only when indexing stopped at a ceiling rather than at the end of the
            site, and it says how far it got. A truncation nobody reports reads as a complete index.
    """

    source: ChatAgentSource
    pages_read: int | Unset = UNSET
    truncated: None | str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        source = self.source.to_dict()

        pages_read = self.pages_read

        truncated: None | str | Unset
        if isinstance(self.truncated, Unset):
            truncated = UNSET
        else:
            truncated = self.truncated

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "source": source,
            }
        )
        if pages_read is not UNSET:
            field_dict["pages_read"] = pages_read
        if truncated is not UNSET:
            field_dict["truncated"] = truncated

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.chat_agent_source import ChatAgentSource  # noqa: PLC0415

        d = dict(src_dict)
        source = ChatAgentSource.from_dict(d.pop("source"))

        pages_read = d.pop("pages_read", UNSET)

        def _parse_truncated(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        truncated = _parse_truncated(d.pop("truncated", UNSET))

        chat_agent_source_run = cls(
            source=source,
            pages_read=pages_read,
            truncated=truncated,
        )

        chat_agent_source_run.additional_properties = d
        return chat_agent_source_run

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
