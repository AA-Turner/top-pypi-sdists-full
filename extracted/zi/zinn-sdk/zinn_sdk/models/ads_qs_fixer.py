from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.ads_qs_diagnosis import AdsQsDiagnosis
    from ..models.ads_quality_score_settings import AdsQualityScoreSettings


T = TypeVar("T", bound="AdsQsFixer")


@_attrs_define
class AdsQsFixer:
    """
    Attributes:
        settings (AdsQualityScoreSettings):
        checked_at (datetime.datetime | None):
        keywords (list[AdsQsDiagnosis]):
    """

    settings: AdsQualityScoreSettings
    checked_at: datetime.datetime | None
    keywords: list[AdsQsDiagnosis]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        settings = self.settings.to_dict()

        checked_at: None | str
        if isinstance(self.checked_at, datetime.datetime):
            checked_at = self.checked_at.isoformat()
        else:
            checked_at = self.checked_at

        keywords = []
        for keywords_item_data in self.keywords:
            keywords_item = keywords_item_data.to_dict()
            keywords.append(keywords_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "settings": settings,
                "checked_at": checked_at,
                "keywords": keywords,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_qs_diagnosis import AdsQsDiagnosis  # noqa: PLC0415
        from ..models.ads_quality_score_settings import AdsQualityScoreSettings  # noqa: PLC0415

        d = dict(src_dict)
        settings = AdsQualityScoreSettings.from_dict(d.pop("settings"))

        def _parse_checked_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                checked_at_type_0 = datetime.datetime.fromisoformat(data)

                return checked_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        checked_at = _parse_checked_at(d.pop("checked_at"))

        keywords = []
        _keywords = d.pop("keywords")
        for keywords_item_data in _keywords:
            keywords_item = AdsQsDiagnosis.from_dict(keywords_item_data)

            keywords.append(keywords_item)

        ads_qs_fixer = cls(
            settings=settings,
            checked_at=checked_at,
            keywords=keywords,
        )

        ads_qs_fixer.additional_properties = d
        return ads_qs_fixer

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
