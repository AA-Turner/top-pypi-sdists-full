from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="OrgMergeRequest")


@_attrs_define
class OrgMergeRequest:
    """Where this organization's rows are going, and whether to commit.

    Attributes:
        target_org_id (UUID): The organization every row is moved into. It is never closed.
        dry_run (bool | Unset): Run the whole operation and roll it back, returning the real report. Defaults to true:
            the value somebody gets by forgetting to think must be the safe one. Default: True.
        close_source (bool | Unset): Close and detach the emptied organization so it leaves every org switcher. Set
            false to keep it listed — the rows still move. Default: True.
    """

    target_org_id: UUID
    dry_run: bool | Unset = True
    close_source: bool | Unset = True
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        target_org_id = str(self.target_org_id)

        dry_run = self.dry_run

        close_source = self.close_source

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "target_org_id": target_org_id,
            }
        )
        if dry_run is not UNSET:
            field_dict["dry_run"] = dry_run
        if close_source is not UNSET:
            field_dict["close_source"] = close_source

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        target_org_id = UUID(d.pop("target_org_id"))

        dry_run = d.pop("dry_run", UNSET)

        close_source = d.pop("close_source", UNSET)

        org_merge_request = cls(
            target_org_id=target_org_id,
            dry_run=dry_run,
            close_source=close_source,
        )

        org_merge_request.additional_properties = d
        return org_merge_request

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
