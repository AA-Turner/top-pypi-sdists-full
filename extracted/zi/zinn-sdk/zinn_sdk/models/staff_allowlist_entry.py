from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.staff_allowlist_entry_kind import StaffAllowlistEntryKind

T = TypeVar("T", bound="StaffAllowlistEntry")


@_attrs_define
class StaffAllowlistEntry:
    """One rule admitting somebody to the staff estate.

    Attributes:
        kind (StaffAllowlistEntryKind): One address, or every mailbox on a domain.
        value (str): The address or the domain. Example: auditor@example.com.
        protected (bool): Whether this seam refuses to remove the entry. The server's answer, not something the client
            derives — so the rule and the delete affordance cannot disagree. Example: False.
    """

    kind: StaffAllowlistEntryKind
    value: str
    protected: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        kind = self.kind.value

        value = self.value

        protected = self.protected

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "kind": kind,
                "value": value,
                "protected": protected,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        kind = StaffAllowlistEntryKind(d.pop("kind"))

        value = d.pop("value")

        protected = d.pop("protected")

        staff_allowlist_entry = cls(
            kind=kind,
            value=value,
            protected=protected,
        )

        staff_allowlist_entry.additional_properties = d
        return staff_allowlist_entry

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
