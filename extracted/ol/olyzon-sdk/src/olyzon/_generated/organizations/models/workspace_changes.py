from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, BinaryIO, Generator, TextIO, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="WorkspaceChanges")


@_attrs_define
class WorkspaceChanges:
    """Changes to the session's workspace: only the fields given change, at
    least one. Its slug and region never change, and are not fields.

        Attributes:
            name (str | Unset): A workspace's name: what its members see, not its slug. Not blank.
            audit_reads (bool | Unset): Whether its members' allowed reads are audited too. A session carries
                it from its next exchange: one already exchanged keeps the old value
                until it expires.
    """

    name: str | Unset = UNSET
    audit_reads: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        audit_reads = self.audit_reads

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if name is not UNSET:
            field_dict["name"] = name
        if audit_reads is not UNSET:
            field_dict["auditReads"] = audit_reads

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        name = d.pop("name", UNSET)

        audit_reads = d.pop("auditReads", UNSET)

        workspace_changes = cls(
            name=name,
            audit_reads=audit_reads,
        )

        workspace_changes.additional_properties = d
        return workspace_changes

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
