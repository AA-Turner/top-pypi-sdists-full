from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, BinaryIO, Generator, TextIO, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="CampaignRunResult")


@_attrs_define
class CampaignRunResult:
    """Pulumi's answer: a preview's JSON (`pulumi preview --json`: its `steps`,
    `changeSummary` and `diagnostics`); a refresh's `summary` (Pulumi's
    summary event) and `changes`, each resource that moved on the platforms
    (`op`, `urn`, `type`, and its outputs, `old` in the state and `new` as
    read); or a deploy's or an adoption's `summary` and the stack's
    `outputs`. Absent when it printed none. A refresh that found drift
    succeeds with exit code 7, one that found none with 0.

    """

    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        campaign_run_result = cls()

        campaign_run_result.additional_properties = d
        return campaign_run_result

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
