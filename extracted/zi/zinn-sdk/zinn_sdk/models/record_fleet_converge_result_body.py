from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="RecordFleetConvergeResultBody")


@_attrs_define
class RecordFleetConvergeResultBody:
    """
    Attributes:
        hostname (str):
        note (str | Unset): What the run did, in short. Rendered in the console.
        run_url (str | Unset): The workflow run that produced the note, so the console can link to it.
    """

    hostname: str
    note: str | Unset = UNSET
    run_url: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        hostname = self.hostname

        note = self.note

        run_url = self.run_url

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "hostname": hostname,
            }
        )
        if note is not UNSET:
            field_dict["note"] = note
        if run_url is not UNSET:
            field_dict["run_url"] = run_url

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        hostname = d.pop("hostname")

        note = d.pop("note", UNSET)

        run_url = d.pop("run_url", UNSET)

        record_fleet_converge_result_body = cls(
            hostname=hostname,
            note=note,
            run_url=run_url,
        )

        record_fleet_converge_result_body.additional_properties = d
        return record_fleet_converge_result_body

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
