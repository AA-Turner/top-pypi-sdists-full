from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.seo_edge_update_result_ai_bots_type_0_before import SeoEdgeUpdateResultAiBotsType0Before
from ..models.seo_edge_update_result_ai_bots_type_0_mode import SeoEdgeUpdateResultAiBotsType0Mode
from ..types import UNSET, Unset

T = TypeVar("T", bound="SeoEdgeUpdateResultAiBotsType0")


@_attrs_define
class SeoEdgeUpdateResultAiBotsType0:
    """
    Attributes:
        site_id (UUID | Unset):
        domain (str | Unset):
        before (SeoEdgeUpdateResultAiBotsType0Before | Unset):
        mode (SeoEdgeUpdateResultAiBotsType0Mode | Unset): Read back from the CDN after the write.
        changed (bool | Unset):
    """

    site_id: UUID | Unset = UNSET
    domain: str | Unset = UNSET
    before: SeoEdgeUpdateResultAiBotsType0Before | Unset = UNSET
    mode: SeoEdgeUpdateResultAiBotsType0Mode | Unset = UNSET
    changed: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        site_id: str | Unset = UNSET
        if not isinstance(self.site_id, Unset):
            site_id = str(self.site_id)

        domain = self.domain

        before: str | Unset = UNSET
        if not isinstance(self.before, Unset):
            before = self.before.value

        mode: str | Unset = UNSET
        if not isinstance(self.mode, Unset):
            mode = self.mode.value

        changed = self.changed

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if site_id is not UNSET:
            field_dict["site_id"] = site_id
        if domain is not UNSET:
            field_dict["domain"] = domain
        if before is not UNSET:
            field_dict["before"] = before
        if mode is not UNSET:
            field_dict["mode"] = mode
        if changed is not UNSET:
            field_dict["changed"] = changed

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        _site_id = d.pop("site_id", UNSET)
        site_id: UUID | Unset
        if isinstance(_site_id, Unset):
            site_id = UNSET
        else:
            site_id = UUID(_site_id)

        domain = d.pop("domain", UNSET)

        _before = d.pop("before", UNSET)
        before: SeoEdgeUpdateResultAiBotsType0Before | Unset
        if isinstance(_before, Unset):
            before = UNSET
        else:
            before = SeoEdgeUpdateResultAiBotsType0Before(_before)

        _mode = d.pop("mode", UNSET)
        mode: SeoEdgeUpdateResultAiBotsType0Mode | Unset
        if isinstance(_mode, Unset):
            mode = UNSET
        else:
            mode = SeoEdgeUpdateResultAiBotsType0Mode(_mode)

        changed = d.pop("changed", UNSET)

        seo_edge_update_result_ai_bots_type_0 = cls(
            site_id=site_id,
            domain=domain,
            before=before,
            mode=mode,
            changed=changed,
        )

        seo_edge_update_result_ai_bots_type_0.additional_properties = d
        return seo_edge_update_result_ai_bots_type_0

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
