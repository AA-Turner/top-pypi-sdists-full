from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.ads_shield_exclusion import AdsShieldExclusion


T = TypeVar("T", bound="ListAdsShieldExclusionsResponse200")


@_attrs_define
class ListAdsShieldExclusionsResponse200:
    """
    Attributes:
        data (list[AdsShieldExclusion]):
        next_before (datetime.datetime | None):
        per_campaign_cap (int):
    """

    data: list[AdsShieldExclusion]
    next_before: datetime.datetime | None
    per_campaign_cap: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        data = []
        for data_item_data in self.data:
            data_item = data_item_data.to_dict()
            data.append(data_item)

        next_before: None | str
        if isinstance(self.next_before, datetime.datetime):
            next_before = self.next_before.isoformat()
        else:
            next_before = self.next_before

        per_campaign_cap = self.per_campaign_cap

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "data": data,
                "next_before": next_before,
                "per_campaign_cap": per_campaign_cap,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_shield_exclusion import AdsShieldExclusion  # noqa: PLC0415

        d = dict(src_dict)
        data = []
        _data = d.pop("data")
        for data_item_data in _data:
            data_item = AdsShieldExclusion.from_dict(data_item_data)

            data.append(data_item)

        def _parse_next_before(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                next_before_type_0 = datetime.datetime.fromisoformat(data)

                return next_before_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        next_before = _parse_next_before(d.pop("next_before"))

        per_campaign_cap = d.pop("per_campaign_cap")

        list_ads_shield_exclusions_response_200 = cls(
            data=data,
            next_before=next_before,
            per_campaign_cap=per_campaign_cap,
        )

        list_ads_shield_exclusions_response_200.additional_properties = d
        return list_ads_shield_exclusions_response_200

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
