from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.ads_linkedin_campaign import AdsLinkedinCampaign
    from ..models.list_ads_linkedin_campaigns_response_200_write_type_0 import (
        ListAdsLinkedinCampaignsResponse200WriteType0,
    )


T = TypeVar("T", bound="ListAdsLinkedinCampaignsResponse200")


@_attrs_define
class ListAdsLinkedinCampaignsResponse200:
    """
    Attributes:
        connection_id (UUID):
        days (int):
        currency (str): ISO 4217 code of the ad account.
        write (ListAdsLinkedinCampaignsResponse200WriteType0 | None):
        data (list[AdsLinkedinCampaign]):
    """

    connection_id: UUID
    days: int
    currency: str
    write: ListAdsLinkedinCampaignsResponse200WriteType0 | None
    data: list[AdsLinkedinCampaign]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.list_ads_linkedin_campaigns_response_200_write_type_0 import (
            ListAdsLinkedinCampaignsResponse200WriteType0,  # noqa: PLC0415
        )

        connection_id = str(self.connection_id)

        days = self.days

        currency = self.currency

        write: dict[str, Any] | None
        if isinstance(self.write, ListAdsLinkedinCampaignsResponse200WriteType0):
            write = self.write.to_dict()
        else:
            write = self.write

        data = []
        for data_item_data in self.data:
            data_item = data_item_data.to_dict()
            data.append(data_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "connection_id": connection_id,
                "days": days,
                "currency": currency,
                "write": write,
                "data": data,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_linkedin_campaign import AdsLinkedinCampaign  # noqa: PLC0415
        from ..models.list_ads_linkedin_campaigns_response_200_write_type_0 import (
            ListAdsLinkedinCampaignsResponse200WriteType0,  # noqa: PLC0415
        )

        d = dict(src_dict)
        connection_id = UUID(d.pop("connection_id"))

        days = d.pop("days")

        currency = d.pop("currency")

        def _parse_write(data: object) -> ListAdsLinkedinCampaignsResponse200WriteType0 | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                write_type_0 = ListAdsLinkedinCampaignsResponse200WriteType0.from_dict(data)

                return write_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(ListAdsLinkedinCampaignsResponse200WriteType0 | None, data)

        write = _parse_write(d.pop("write"))

        data = []
        _data = d.pop("data")
        for data_item_data in _data:
            data_item = AdsLinkedinCampaign.from_dict(data_item_data)

            data.append(data_item)

        list_ads_linkedin_campaigns_response_200 = cls(
            connection_id=connection_id,
            days=days,
            currency=currency,
            write=write,
            data=data,
        )

        list_ads_linkedin_campaigns_response_200.additional_properties = d
        return list_ads_linkedin_campaigns_response_200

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
