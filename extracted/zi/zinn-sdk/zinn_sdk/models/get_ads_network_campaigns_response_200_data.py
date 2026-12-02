from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.ads_insight_reading_type_0 import AdsInsightReadingType0


T = TypeVar("T", bound="GetAdsNetworkCampaignsResponse200Data")


@_attrs_define
class GetAdsNetworkCampaignsResponse200Data:
    """
    Attributes:
        connection_id (UUID):
        reading (AdsInsightReadingType0 | None):
    """

    connection_id: UUID
    reading: AdsInsightReadingType0 | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.ads_insight_reading_type_0 import AdsInsightReadingType0  # noqa: PLC0415

        connection_id = str(self.connection_id)

        reading: dict[str, Any] | None
        if isinstance(self.reading, AdsInsightReadingType0):
            reading = self.reading.to_dict()
        else:
            reading = self.reading

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "connection_id": connection_id,
                "reading": reading,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_insight_reading_type_0 import AdsInsightReadingType0  # noqa: PLC0415

        d = dict(src_dict)
        connection_id = UUID(d.pop("connection_id"))

        def _parse_reading(data: object) -> AdsInsightReadingType0 | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                componentsschemas_ads_insight_reading_type_0 = AdsInsightReadingType0.from_dict(data)

                return componentsschemas_ads_insight_reading_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AdsInsightReadingType0 | None, data)

        reading = _parse_reading(d.pop("reading"))

        get_ads_network_campaigns_response_200_data = cls(
            connection_id=connection_id,
            reading=reading,
        )

        get_ads_network_campaigns_response_200_data.additional_properties = d
        return get_ads_network_campaigns_response_200_data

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
