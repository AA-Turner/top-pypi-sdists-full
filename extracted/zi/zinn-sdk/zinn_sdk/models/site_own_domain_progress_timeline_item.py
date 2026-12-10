from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.site_own_domain_progress_timeline_item_key import SiteOwnDomainProgressTimelineItemKey
from ..models.site_own_domain_progress_timeline_item_state import SiteOwnDomainProgressTimelineItemState

T = TypeVar("T", bound="SiteOwnDomainProgressTimelineItem")


@_attrs_define
class SiteOwnDomainProgressTimelineItem:
    """
    Attributes:
        key (SiteOwnDomainProgressTimelineItemKey):
        state (SiteOwnDomainProgressTimelineItemState):
    """

    key: SiteOwnDomainProgressTimelineItemKey
    state: SiteOwnDomainProgressTimelineItemState
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        key = self.key.value

        state = self.state.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "key": key,
                "state": state,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        key = SiteOwnDomainProgressTimelineItemKey(d.pop("key"))

        state = SiteOwnDomainProgressTimelineItemState(d.pop("state"))

        site_own_domain_progress_timeline_item = cls(
            key=key,
            state=state,
        )

        site_own_domain_progress_timeline_item.additional_properties = d
        return site_own_domain_progress_timeline_item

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
