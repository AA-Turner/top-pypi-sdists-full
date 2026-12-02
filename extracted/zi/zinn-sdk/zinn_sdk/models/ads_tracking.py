from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.ads_tracking_check import AdsTrackingCheck
    from ..models.ads_tracking_fix_offer_type_0 import AdsTrackingFixOfferType0
    from ..models.ads_tracking_hold_type_0 import AdsTrackingHoldType0
    from ..models.ads_tracking_outcomes import AdsTrackingOutcomes
    from ..models.ads_tracking_settings import AdsTrackingSettings
    from ..models.ads_tracking_thresholds import AdsTrackingThresholds


T = TypeVar("T", bound="AdsTracking")


@_attrs_define
class AdsTracking:
    """
    Attributes:
        connection_id (UUID):
        org_id (UUID):
        platform (str):
        settings (AdsTrackingSettings): One ad account's tracking-truth settings (docs/1006 §21).
        latest (AdsTrackingCheck | None):
        history (list[AdsTrackingCheck]):
        hold (AdsTrackingHoldType0 | None): Why the autopilot is not judging this account today (za-116), or null.
        outcomes (AdsTrackingOutcomes): Outcomes per recovery status.
        given_up (int): Uploads Google accepted and never gave a verdict on within 3 days (not refunded, still inside
            the network's upload window). Nothing more is sent automatically; `POST .../tracking/retry` sends exactly these
            again.
        fix_offer (AdsTrackingFixOfferType0 | None):
        thresholds (AdsTrackingThresholds):
        kinds (list[str]):
        sources (list[str]):
    """

    connection_id: UUID
    org_id: UUID
    platform: str
    settings: AdsTrackingSettings
    latest: AdsTrackingCheck | None
    history: list[AdsTrackingCheck]
    hold: AdsTrackingHoldType0 | None
    outcomes: AdsTrackingOutcomes
    given_up: int
    fix_offer: AdsTrackingFixOfferType0 | None
    thresholds: AdsTrackingThresholds
    kinds: list[str]
    sources: list[str]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.ads_tracking_check import AdsTrackingCheck  # noqa: PLC0415
        from ..models.ads_tracking_fix_offer_type_0 import AdsTrackingFixOfferType0  # noqa: PLC0415
        from ..models.ads_tracking_hold_type_0 import AdsTrackingHoldType0  # noqa: PLC0415

        connection_id = str(self.connection_id)

        org_id = str(self.org_id)

        platform = self.platform

        settings = self.settings.to_dict()

        latest: dict[str, Any] | None
        if isinstance(self.latest, AdsTrackingCheck):
            latest = self.latest.to_dict()
        else:
            latest = self.latest

        history = []
        for history_item_data in self.history:
            history_item = history_item_data.to_dict()
            history.append(history_item)

        hold: dict[str, Any] | None
        if isinstance(self.hold, AdsTrackingHoldType0):
            hold = self.hold.to_dict()
        else:
            hold = self.hold

        outcomes = self.outcomes.to_dict()

        given_up = self.given_up

        fix_offer: dict[str, Any] | None
        if isinstance(self.fix_offer, AdsTrackingFixOfferType0):
            fix_offer = self.fix_offer.to_dict()
        else:
            fix_offer = self.fix_offer

        thresholds = self.thresholds.to_dict()

        kinds = self.kinds

        sources = self.sources

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "connection_id": connection_id,
                "org_id": org_id,
                "platform": platform,
                "settings": settings,
                "latest": latest,
                "history": history,
                "hold": hold,
                "outcomes": outcomes,
                "given_up": given_up,
                "fix_offer": fix_offer,
                "thresholds": thresholds,
                "kinds": kinds,
                "sources": sources,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_tracking_check import AdsTrackingCheck  # noqa: PLC0415
        from ..models.ads_tracking_fix_offer_type_0 import AdsTrackingFixOfferType0  # noqa: PLC0415
        from ..models.ads_tracking_hold_type_0 import AdsTrackingHoldType0  # noqa: PLC0415
        from ..models.ads_tracking_outcomes import AdsTrackingOutcomes  # noqa: PLC0415
        from ..models.ads_tracking_settings import AdsTrackingSettings  # noqa: PLC0415
        from ..models.ads_tracking_thresholds import AdsTrackingThresholds  # noqa: PLC0415

        d = dict(src_dict)
        connection_id = UUID(d.pop("connection_id"))

        org_id = UUID(d.pop("org_id"))

        platform = d.pop("platform")

        settings = AdsTrackingSettings.from_dict(d.pop("settings"))

        def _parse_latest(data: object) -> AdsTrackingCheck | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                latest_type_1 = AdsTrackingCheck.from_dict(data)

                return latest_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AdsTrackingCheck | None, data)

        latest = _parse_latest(d.pop("latest"))

        history = []
        _history = d.pop("history")
        for history_item_data in _history:
            history_item = AdsTrackingCheck.from_dict(history_item_data)

            history.append(history_item)

        def _parse_hold(data: object) -> AdsTrackingHoldType0 | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                hold_type_0 = AdsTrackingHoldType0.from_dict(data)

                return hold_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AdsTrackingHoldType0 | None, data)

        hold = _parse_hold(d.pop("hold"))

        outcomes = AdsTrackingOutcomes.from_dict(d.pop("outcomes"))

        given_up = d.pop("given_up")

        def _parse_fix_offer(data: object) -> AdsTrackingFixOfferType0 | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                fix_offer_type_0 = AdsTrackingFixOfferType0.from_dict(data)

                return fix_offer_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AdsTrackingFixOfferType0 | None, data)

        fix_offer = _parse_fix_offer(d.pop("fix_offer"))

        thresholds = AdsTrackingThresholds.from_dict(d.pop("thresholds"))

        kinds = cast(list[str], d.pop("kinds"))

        sources = cast(list[str], d.pop("sources"))

        ads_tracking = cls(
            connection_id=connection_id,
            org_id=org_id,
            platform=platform,
            settings=settings,
            latest=latest,
            history=history,
            hold=hold,
            outcomes=outcomes,
            given_up=given_up,
            fix_offer=fix_offer,
            thresholds=thresholds,
            kinds=kinds,
            sources=sources,
        )

        ads_tracking.additional_properties = d
        return ads_tracking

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
