from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.ads_organic import AdsOrganic


T = TypeVar("T", bound="UpdateAdsOrganicResponse200")


@_attrs_define
class UpdateAdsOrganicResponse200:
    """
    Attributes:
        data (AdsOrganic): za-191 / za-N3 (docs/1006 §78): paid beside organic for one Google Ads account, and the
            saver's thresholds.
    """

    data: AdsOrganic
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        data = self.data.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "data": data,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_organic import AdsOrganic  # noqa: PLC0415

        d = dict(src_dict)
        data = AdsOrganic.from_dict(d.pop("data"))

        update_ads_organic_response_200 = cls(
            data=data,
        )

        update_ads_organic_response_200.additional_properties = d
        return update_ads_organic_response_200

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
