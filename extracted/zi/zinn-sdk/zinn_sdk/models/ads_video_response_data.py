from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.ads_video_reading_type_0 import AdsVideoReadingType0


T = TypeVar("T", bound="AdsVideoResponseData")


@_attrs_define
class AdsVideoResponseData:
    """
    Attributes:
        connection_id (UUID):
        currency (str):
        youtube_channel_id (None | str): The customer's own YouTube channel saved on the connection.
        reading (AdsVideoReadingType0 | None): za-201 (docs/1006 §80): the Video and Demand Gen reading, or null before
            the first audit. `state`: `ok` · `attention` (a placement that spends and never converts, a frequency over 6 a
            person, mostly view-through conversions, more claimed than real sales, or no YouTube channel saved) · `noVideo`.
            Money is integer micros of `figures.currency`.
    """

    connection_id: UUID
    currency: str
    youtube_channel_id: None | str
    reading: AdsVideoReadingType0 | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.ads_video_reading_type_0 import AdsVideoReadingType0  # noqa: PLC0415

        connection_id = str(self.connection_id)

        currency = self.currency

        youtube_channel_id: None | str
        youtube_channel_id = self.youtube_channel_id

        reading: dict[str, Any] | None
        if isinstance(self.reading, AdsVideoReadingType0):
            reading = self.reading.to_dict()
        else:
            reading = self.reading

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "connection_id": connection_id,
                "currency": currency,
                "youtube_channel_id": youtube_channel_id,
                "reading": reading,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_video_reading_type_0 import AdsVideoReadingType0  # noqa: PLC0415

        d = dict(src_dict)
        connection_id = UUID(d.pop("connection_id"))

        currency = d.pop("currency")

        def _parse_youtube_channel_id(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        youtube_channel_id = _parse_youtube_channel_id(d.pop("youtube_channel_id"))

        def _parse_reading(data: object) -> AdsVideoReadingType0 | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                componentsschemas_ads_video_reading_type_0 = AdsVideoReadingType0.from_dict(data)

                return componentsschemas_ads_video_reading_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AdsVideoReadingType0 | None, data)

        reading = _parse_reading(d.pop("reading"))

        ads_video_response_data = cls(
            connection_id=connection_id,
            currency=currency,
            youtube_channel_id=youtube_channel_id,
            reading=reading,
        )

        ads_video_response_data.additional_properties = d
        return ads_video_response_data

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
