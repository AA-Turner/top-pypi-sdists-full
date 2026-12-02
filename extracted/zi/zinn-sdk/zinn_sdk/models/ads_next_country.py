from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_next_country_mode import AdsNextCountryMode

if TYPE_CHECKING:
    from ..models.ads_next_country_reading_type_1 import AdsNextCountryReadingType1
    from ..models.ads_next_country_thresholds_item import AdsNextCountryThresholdsItem


T = TypeVar("T", bound="AdsNextCountry")


@_attrs_define
class AdsNextCountry:
    """za-N10 (docs/1006 §NEXTCOUNTRY) — the next-country advisor.

    Attributes:
        mode (AdsNextCountryMode):
        mode_recommended (str):
        buying_only (bool):
        thresholds (list[AdsNextCountryThresholdsItem]):
        cadence_days (int):
        pending_change_id (None | UUID): The waiting proposal in the change queue.
        reading (AdsNextCountryReadingType1 | None):
    """

    mode: AdsNextCountryMode
    mode_recommended: str
    buying_only: bool
    thresholds: list[AdsNextCountryThresholdsItem]
    cadence_days: int
    pending_change_id: None | UUID
    reading: AdsNextCountryReadingType1 | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.ads_next_country_reading_type_1 import AdsNextCountryReadingType1  # noqa: PLC0415

        mode = self.mode.value

        mode_recommended = self.mode_recommended

        buying_only = self.buying_only

        thresholds = []
        for thresholds_item_data in self.thresholds:
            thresholds_item = thresholds_item_data.to_dict()
            thresholds.append(thresholds_item)

        cadence_days = self.cadence_days

        pending_change_id: None | str
        if isinstance(self.pending_change_id, UUID):
            pending_change_id = str(self.pending_change_id)
        else:
            pending_change_id = self.pending_change_id

        reading: dict[str, Any] | None
        if isinstance(self.reading, AdsNextCountryReadingType1):
            reading = self.reading.to_dict()
        else:
            reading = self.reading

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "mode": mode,
                "mode_recommended": mode_recommended,
                "buying_only": buying_only,
                "thresholds": thresholds,
                "cadence_days": cadence_days,
                "pending_change_id": pending_change_id,
                "reading": reading,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_next_country_reading_type_1 import AdsNextCountryReadingType1  # noqa: PLC0415
        from ..models.ads_next_country_thresholds_item import AdsNextCountryThresholdsItem  # noqa: PLC0415

        d = dict(src_dict)
        mode = AdsNextCountryMode(d.pop("mode"))

        mode_recommended = d.pop("mode_recommended")

        buying_only = d.pop("buying_only")

        thresholds = []
        _thresholds = d.pop("thresholds")
        for thresholds_item_data in _thresholds:
            thresholds_item = AdsNextCountryThresholdsItem.from_dict(thresholds_item_data)

            thresholds.append(thresholds_item)

        cadence_days = d.pop("cadence_days")

        def _parse_pending_change_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                pending_change_id_type_0 = UUID(data)

                return pending_change_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        pending_change_id = _parse_pending_change_id(d.pop("pending_change_id"))

        def _parse_reading(data: object) -> AdsNextCountryReadingType1 | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                reading_type_1 = AdsNextCountryReadingType1.from_dict(data)

                return reading_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AdsNextCountryReadingType1 | None, data)

        reading = _parse_reading(d.pop("reading"))

        ads_next_country = cls(
            mode=mode,
            mode_recommended=mode_recommended,
            buying_only=buying_only,
            thresholds=thresholds,
            cadence_days=cadence_days,
            pending_change_id=pending_change_id,
            reading=reading,
        )

        ads_next_country.additional_properties = d
        return ads_next_country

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
