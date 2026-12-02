from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AdminGoogleAdsFindingDetail")


@_attrs_define
class AdminGoogleAdsFindingDetail:
    """The facts behind the finding (campaign, term, cost, list …) — figures, not sentences. A conflicting negative keyword
    (za-182) is kind `pacing` with `why: negative_conflict`, `decision` (`pause_keywords` · `narrow_negative` ·
    `remove_negative`, or for a new negative the pre-check refused `add_exact` / `refused`), `reasons`, `negative`,
    `blocked`, `blocked_count`; once applied, `undo_requests` (what `undo` sends).

    """

    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        admin_google_ads_finding_detail = cls()

        admin_google_ads_finding_detail.additional_properties = d
        return admin_google_ads_finding_detail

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
