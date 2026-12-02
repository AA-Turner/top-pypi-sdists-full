from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_ad_action_request_action import AdsAdActionRequestAction
from ..models.ads_ad_action_request_level import AdsAdActionRequestLevel
from ..types import UNSET, Unset

T = TypeVar("T", bound="AdsAdActionRequest")


@_attrs_define
class AdsAdActionRequest:
    """
    Attributes:
        action (AdsAdActionRequestAction):
        level (AdsAdActionRequestLevel):
        resource (str): The Google Ads resource name from `listAdsAccountAds` (`customers/<id>/adGroupAds/
            <group>~<ad>`, `.../adGroups/<id>`, `.../campaigns/<id>`) of THIS account.
        label (str | Unset): What the change line calls it.
    """

    action: AdsAdActionRequestAction
    level: AdsAdActionRequestLevel
    resource: str
    label: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        action = self.action.value

        level = self.level.value

        resource = self.resource

        label = self.label

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "action": action,
                "level": level,
                "resource": resource,
            }
        )
        if label is not UNSET:
            field_dict["label"] = label

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        action = AdsAdActionRequestAction(d.pop("action"))

        level = AdsAdActionRequestLevel(d.pop("level"))

        resource = d.pop("resource")

        label = d.pop("label", UNSET)

        ads_ad_action_request = cls(
            action=action,
            level=level,
            resource=resource,
            label=label,
        )

        ads_ad_action_request.additional_properties = d
        return ads_ad_action_request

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
