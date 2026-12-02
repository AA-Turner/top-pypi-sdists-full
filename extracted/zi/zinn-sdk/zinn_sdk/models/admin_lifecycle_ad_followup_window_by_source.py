from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.admin_lifecycle_ad_followup_counts import AdminLifecycleAdFollowupCounts


T = TypeVar("T", bound="AdminLifecycleAdFollowupWindowBySource")


@_attrs_define
class AdminLifecycleAdFollowupWindowBySource:
    """
    Attributes:
        ad (AdminLifecycleAdFollowupCounts):
        campaign (AdminLifecycleAdFollowupCounts):
        organic (AdminLifecycleAdFollowupCounts):
    """

    ad: AdminLifecycleAdFollowupCounts
    campaign: AdminLifecycleAdFollowupCounts
    organic: AdminLifecycleAdFollowupCounts
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        ad = self.ad.to_dict()

        campaign = self.campaign.to_dict()

        organic = self.organic.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "ad": ad,
                "campaign": campaign,
                "organic": organic,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_lifecycle_ad_followup_counts import AdminLifecycleAdFollowupCounts  # noqa: PLC0415

        d = dict(src_dict)
        ad = AdminLifecycleAdFollowupCounts.from_dict(d.pop("ad"))

        campaign = AdminLifecycleAdFollowupCounts.from_dict(d.pop("campaign"))

        organic = AdminLifecycleAdFollowupCounts.from_dict(d.pop("organic"))

        admin_lifecycle_ad_followup_window_by_source = cls(
            ad=ad,
            campaign=campaign,
            organic=organic,
        )

        admin_lifecycle_ad_followup_window_by_source.additional_properties = d
        return admin_lifecycle_ad_followup_window_by_source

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
