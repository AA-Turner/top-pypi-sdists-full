from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="ChatAgentReindexRunsItem")


@_attrs_define
class ChatAgentReindexRunsItem:
    """
    Attributes:
        chunks (int | Unset):
        pages (int | Unset):
        path (str | Unset): Which route actually ran — `hosted_files` or `crawl`. ⛔ Reported rather than assumed: "we
            read your files" and "we crawled you" are different products, and only one of them is what a customer on our own
            fleet was sold.
        truncated (None | str | Unset):
        error (None | str | Unset):
    """

    chunks: int | Unset = UNSET
    pages: int | Unset = UNSET
    path: str | Unset = UNSET
    truncated: None | str | Unset = UNSET
    error: None | str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        chunks = self.chunks

        pages = self.pages

        path = self.path

        truncated: None | str | Unset
        if isinstance(self.truncated, Unset):
            truncated = UNSET
        else:
            truncated = self.truncated

        error: None | str | Unset
        if isinstance(self.error, Unset):
            error = UNSET
        else:
            error = self.error

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if chunks is not UNSET:
            field_dict["chunks"] = chunks
        if pages is not UNSET:
            field_dict["pages"] = pages
        if path is not UNSET:
            field_dict["path"] = path
        if truncated is not UNSET:
            field_dict["truncated"] = truncated
        if error is not UNSET:
            field_dict["error"] = error

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        chunks = d.pop("chunks", UNSET)

        pages = d.pop("pages", UNSET)

        path = d.pop("path", UNSET)

        def _parse_truncated(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        truncated = _parse_truncated(d.pop("truncated", UNSET))

        def _parse_error(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        error = _parse_error(d.pop("error", UNSET))

        chat_agent_reindex_runs_item = cls(
            chunks=chunks,
            pages=pages,
            path=path,
            truncated=truncated,
            error=error,
        )

        chat_agent_reindex_runs_item.additional_properties = d
        return chat_agent_reindex_runs_item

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
