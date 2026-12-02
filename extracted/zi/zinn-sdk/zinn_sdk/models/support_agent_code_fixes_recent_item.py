from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.support_agent_code_fixes_recent_item_source import SupportAgentCodeFixesRecentItemSource
from ..models.support_agent_code_fixes_recent_item_state import SupportAgentCodeFixesRecentItemState
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.support_agent_code_fixes_recent_item_refusal_params import (
        SupportAgentCodeFixesRecentItemRefusalParams,
    )


T = TypeVar("T", bound="SupportAgentCodeFixesRecentItem")


@_attrs_define
class SupportAgentCodeFixesRecentItem:
    """
    Attributes:
        id (UUID):
        title (str):
        source (SupportAgentCodeFixesRecentItemSource):
        state (SupportAgentCodeFixesRecentItemState):
        created_at (datetime.datetime):
        source_ref (str | Unset):
        is_test (bool | Unset):
        stage (str | Unset):
        refusal (str | Unset):
        refusal_key (str | Unset):
        refusal_params (SupportAgentCodeFixesRecentItemRefusalParams | Unset):
        pr_url (str | Unset):
        files (list[str] | Unset):
    """

    id: UUID
    title: str
    source: SupportAgentCodeFixesRecentItemSource
    state: SupportAgentCodeFixesRecentItemState
    created_at: datetime.datetime
    source_ref: str | Unset = UNSET
    is_test: bool | Unset = UNSET
    stage: str | Unset = UNSET
    refusal: str | Unset = UNSET
    refusal_key: str | Unset = UNSET
    refusal_params: SupportAgentCodeFixesRecentItemRefusalParams | Unset = UNSET
    pr_url: str | Unset = UNSET
    files: list[str] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        title = self.title

        source = self.source.value

        state = self.state.value

        created_at = self.created_at.isoformat()

        source_ref = self.source_ref

        is_test = self.is_test

        stage = self.stage

        refusal = self.refusal

        refusal_key = self.refusal_key

        refusal_params: dict[str, Any] | Unset = UNSET
        if not isinstance(self.refusal_params, Unset):
            refusal_params = self.refusal_params.to_dict()

        pr_url = self.pr_url

        files: list[str] | Unset = UNSET
        if not isinstance(self.files, Unset):
            files = self.files

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "title": title,
                "source": source,
                "state": state,
                "created_at": created_at,
            }
        )
        if source_ref is not UNSET:
            field_dict["source_ref"] = source_ref
        if is_test is not UNSET:
            field_dict["is_test"] = is_test
        if stage is not UNSET:
            field_dict["stage"] = stage
        if refusal is not UNSET:
            field_dict["refusal"] = refusal
        if refusal_key is not UNSET:
            field_dict["refusal_key"] = refusal_key
        if refusal_params is not UNSET:
            field_dict["refusal_params"] = refusal_params
        if pr_url is not UNSET:
            field_dict["pr_url"] = pr_url
        if files is not UNSET:
            field_dict["files"] = files

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.support_agent_code_fixes_recent_item_refusal_params import (
            SupportAgentCodeFixesRecentItemRefusalParams,  # noqa: PLC0415
        )

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        title = d.pop("title")

        source = SupportAgentCodeFixesRecentItemSource(d.pop("source"))

        state = SupportAgentCodeFixesRecentItemState(d.pop("state"))

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        source_ref = d.pop("source_ref", UNSET)

        is_test = d.pop("is_test", UNSET)

        stage = d.pop("stage", UNSET)

        refusal = d.pop("refusal", UNSET)

        refusal_key = d.pop("refusal_key", UNSET)

        _refusal_params = d.pop("refusal_params", UNSET)
        refusal_params: SupportAgentCodeFixesRecentItemRefusalParams | Unset
        if isinstance(_refusal_params, Unset):
            refusal_params = UNSET
        else:
            refusal_params = SupportAgentCodeFixesRecentItemRefusalParams.from_dict(_refusal_params)

        pr_url = d.pop("pr_url", UNSET)

        files = cast(list[str], d.pop("files", UNSET))

        support_agent_code_fixes_recent_item = cls(
            id=id,
            title=title,
            source=source,
            state=state,
            created_at=created_at,
            source_ref=source_ref,
            is_test=is_test,
            stage=stage,
            refusal=refusal,
            refusal_key=refusal_key,
            refusal_params=refusal_params,
            pr_url=pr_url,
            files=files,
        )

        support_agent_code_fixes_recent_item.additional_properties = d
        return support_agent_code_fixes_recent_item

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
