from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.ads_insight_reading_type_0 import AdsInsightReadingType0


T = TypeVar("T", bound="AdsInsights")


@_attrs_define
class AdsInsights:
    """
    Attributes:
        connection_id (UUID):
        currency (str):
        pacing (AdsInsightReadingType0 | None): One reading of an account, or null before its first audit. `figures`
            depends on `kind` (docs/1006 §30): money is integer minor units (`*_minor`) or micros (`*_micros`) of the
            account's currency, never a float; missed clicks and conversions are estimates.
        tracking (AdsInsightReadingType0 | None): One reading of an account, or null before its first audit. `figures`
            depends on `kind` (docs/1006 §30): money is integer minor units (`*_minor`) or micros (`*_micros`) of the
            account's currency, never a float; missed clicks and conversions are estimates.
        missed (AdsInsightReadingType0 | None): One reading of an account, or null before its first audit. `figures`
            depends on `kind` (docs/1006 §30): money is integer minor units (`*_minor`) or micros (`*_micros`) of the
            account's currency, never a float; missed clicks and conversions are estimates.
        ladder (AdsInsightReadingType0 | None): One reading of an account, or null before its first audit. `figures`
            depends on `kind` (docs/1006 §30): money is integer minor units (`*_minor`) or micros (`*_micros`) of the
            account's currency, never a float; missed clicks and conversions are estimates.
        share (AdsInsightReadingType0 | None | Unset): ZWASTE3 (za-179) country share + new-campaign lost share; null
            until the first audit.
    """

    connection_id: UUID
    currency: str
    pacing: AdsInsightReadingType0 | None
    tracking: AdsInsightReadingType0 | None
    missed: AdsInsightReadingType0 | None
    ladder: AdsInsightReadingType0 | None
    share: AdsInsightReadingType0 | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.ads_insight_reading_type_0 import AdsInsightReadingType0  # noqa: PLC0415

        connection_id = str(self.connection_id)

        currency = self.currency

        pacing: dict[str, Any] | None
        if isinstance(self.pacing, AdsInsightReadingType0):
            pacing = self.pacing.to_dict()
        else:
            pacing = self.pacing

        tracking: dict[str, Any] | None
        if isinstance(self.tracking, AdsInsightReadingType0):
            tracking = self.tracking.to_dict()
        else:
            tracking = self.tracking

        missed: dict[str, Any] | None
        if isinstance(self.missed, AdsInsightReadingType0):
            missed = self.missed.to_dict()
        else:
            missed = self.missed

        ladder: dict[str, Any] | None
        if isinstance(self.ladder, AdsInsightReadingType0):
            ladder = self.ladder.to_dict()
        else:
            ladder = self.ladder

        share: dict[str, Any] | None | Unset
        if isinstance(self.share, Unset):
            share = UNSET
        elif isinstance(self.share, AdsInsightReadingType0):
            share = self.share.to_dict()
        else:
            share = self.share

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "connection_id": connection_id,
                "currency": currency,
                "pacing": pacing,
                "tracking": tracking,
                "missed": missed,
                "ladder": ladder,
            }
        )
        if share is not UNSET:
            field_dict["share"] = share

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_insight_reading_type_0 import AdsInsightReadingType0  # noqa: PLC0415

        d = dict(src_dict)
        connection_id = UUID(d.pop("connection_id"))

        currency = d.pop("currency")

        def _parse_pacing(data: object) -> AdsInsightReadingType0 | None:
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

        pacing = _parse_pacing(d.pop("pacing"))

        def _parse_tracking(data: object) -> AdsInsightReadingType0 | None:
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

        tracking = _parse_tracking(d.pop("tracking"))

        def _parse_missed(data: object) -> AdsInsightReadingType0 | None:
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

        missed = _parse_missed(d.pop("missed"))

        def _parse_ladder(data: object) -> AdsInsightReadingType0 | None:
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

        ladder = _parse_ladder(d.pop("ladder"))

        def _parse_share(data: object) -> AdsInsightReadingType0 | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                componentsschemas_ads_insight_reading_type_0 = AdsInsightReadingType0.from_dict(data)

                return componentsschemas_ads_insight_reading_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AdsInsightReadingType0 | None | Unset, data)

        share = _parse_share(d.pop("share", UNSET))

        ads_insights = cls(
            connection_id=connection_id,
            currency=currency,
            pacing=pacing,
            tracking=tracking,
            missed=missed,
            ladder=ladder,
            share=share,
        )

        ads_insights.additional_properties = d
        return ads_insights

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
