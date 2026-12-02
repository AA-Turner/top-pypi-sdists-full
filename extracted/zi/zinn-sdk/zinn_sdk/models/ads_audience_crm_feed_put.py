from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AdsAudienceCrmFeedPut")


@_attrs_define
class AdsAudienceCrmFeedPut:
    """
    Attributes:
        source_id (UUID): A lead or deal source on this ad account (not a calls source).
        stages (list[str]):
        attest_ad_user_data (bool): The customer attests every person in these stages consented to their data being sent
            to Google for advertising.
        attest_ad_personalization (bool): The customer attests every person in these stages consented to personalised
            advertising.
    """

    source_id: UUID
    stages: list[str]
    attest_ad_user_data: bool
    attest_ad_personalization: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        source_id = str(self.source_id)

        stages = self.stages

        attest_ad_user_data = self.attest_ad_user_data

        attest_ad_personalization = self.attest_ad_personalization

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "source_id": source_id,
                "stages": stages,
                "attest_ad_user_data": attest_ad_user_data,
                "attest_ad_personalization": attest_ad_personalization,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        source_id = UUID(d.pop("source_id"))

        stages = cast(list[str], d.pop("stages"))

        attest_ad_user_data = d.pop("attest_ad_user_data")

        attest_ad_personalization = d.pop("attest_ad_personalization")

        ads_audience_crm_feed_put = cls(
            source_id=source_id,
            stages=stages,
            attest_ad_user_data=attest_ad_user_data,
            attest_ad_personalization=attest_ad_personalization,
        )

        ads_audience_crm_feed_put.additional_properties = d
        return ads_audience_crm_feed_put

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
