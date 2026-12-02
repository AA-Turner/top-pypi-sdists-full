from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_geo_holdout_reason import AdsGeoHoldoutReason
from ..models.ads_geo_holdout_state import AdsGeoHoldoutState
from ..models.ads_geo_holdout_verdict import AdsGeoHoldoutVerdict

if TYPE_CHECKING:
    from ..models.ads_geo_holdout_result import AdsGeoHoldoutResult


T = TypeVar("T", bound="AdsGeoHoldout")


@_attrs_define
class AdsGeoHoldout:
    """One geo hold-out (za-202, docs/1006 §80).

    Attributes:
        id (UUID):
        connection_id (UUID):
        campaign_id (str):
        campaign (str):
        country (str): ISO 3166-1 alpha-2.
        state (AdsGeoHoldoutState):
        days (int):
        min_sales (int):
        baseline_days (int):
        baseline_sales (int):
        claimed_per_day (float): Google's own conversions per day in the country.
        raise_change_id (None | UUID):
        pause_change_id (None | UUID):
        pause_status (None | str):
        started_at (datetime.datetime | None):
        ends_at (datetime.datetime | None):
        resumed_at (datetime.datetime | None):
        verdict (AdsGeoHoldoutVerdict):
        reason (AdsGeoHoldoutReason):
        result (AdsGeoHoldoutResult): expected, observed, drop, noise, claimed, incrementality_pct (null when not
            measured); resume_error while a resume is retried.
        created_at (datetime.datetime):
    """

    id: UUID
    connection_id: UUID
    campaign_id: str
    campaign: str
    country: str
    state: AdsGeoHoldoutState
    days: int
    min_sales: int
    baseline_days: int
    baseline_sales: int
    claimed_per_day: float
    raise_change_id: None | UUID
    pause_change_id: None | UUID
    pause_status: None | str
    started_at: datetime.datetime | None
    ends_at: datetime.datetime | None
    resumed_at: datetime.datetime | None
    verdict: AdsGeoHoldoutVerdict
    reason: AdsGeoHoldoutReason
    result: AdsGeoHoldoutResult
    created_at: datetime.datetime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        connection_id = str(self.connection_id)

        campaign_id = self.campaign_id

        campaign = self.campaign

        country = self.country

        state = self.state.value

        days = self.days

        min_sales = self.min_sales

        baseline_days = self.baseline_days

        baseline_sales = self.baseline_sales

        claimed_per_day = self.claimed_per_day

        raise_change_id: None | str
        if isinstance(self.raise_change_id, UUID):
            raise_change_id = str(self.raise_change_id)
        else:
            raise_change_id = self.raise_change_id

        pause_change_id: None | str
        if isinstance(self.pause_change_id, UUID):
            pause_change_id = str(self.pause_change_id)
        else:
            pause_change_id = self.pause_change_id

        pause_status: None | str
        pause_status = self.pause_status

        started_at: None | str
        if isinstance(self.started_at, datetime.datetime):
            started_at = self.started_at.isoformat()
        else:
            started_at = self.started_at

        ends_at: None | str
        if isinstance(self.ends_at, datetime.datetime):
            ends_at = self.ends_at.isoformat()
        else:
            ends_at = self.ends_at

        resumed_at: None | str
        if isinstance(self.resumed_at, datetime.datetime):
            resumed_at = self.resumed_at.isoformat()
        else:
            resumed_at = self.resumed_at

        verdict = self.verdict.value

        reason = self.reason.value

        result = self.result.to_dict()

        created_at = self.created_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "connection_id": connection_id,
                "campaign_id": campaign_id,
                "campaign": campaign,
                "country": country,
                "state": state,
                "days": days,
                "min_sales": min_sales,
                "baseline_days": baseline_days,
                "baseline_sales": baseline_sales,
                "claimed_per_day": claimed_per_day,
                "raise_change_id": raise_change_id,
                "pause_change_id": pause_change_id,
                "pause_status": pause_status,
                "started_at": started_at,
                "ends_at": ends_at,
                "resumed_at": resumed_at,
                "verdict": verdict,
                "reason": reason,
                "result": result,
                "created_at": created_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_geo_holdout_result import AdsGeoHoldoutResult  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        connection_id = UUID(d.pop("connection_id"))

        campaign_id = d.pop("campaign_id")

        campaign = d.pop("campaign")

        country = d.pop("country")

        state = AdsGeoHoldoutState(d.pop("state"))

        days = d.pop("days")

        min_sales = d.pop("min_sales")

        baseline_days = d.pop("baseline_days")

        baseline_sales = d.pop("baseline_sales")

        claimed_per_day = d.pop("claimed_per_day")

        def _parse_raise_change_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                raise_change_id_type_0 = UUID(data)

                return raise_change_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        raise_change_id = _parse_raise_change_id(d.pop("raise_change_id"))

        def _parse_pause_change_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                pause_change_id_type_0 = UUID(data)

                return pause_change_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        pause_change_id = _parse_pause_change_id(d.pop("pause_change_id"))

        def _parse_pause_status(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        pause_status = _parse_pause_status(d.pop("pause_status"))

        def _parse_started_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                started_at_type_0 = datetime.datetime.fromisoformat(data)

                return started_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        started_at = _parse_started_at(d.pop("started_at"))

        def _parse_ends_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                ends_at_type_0 = datetime.datetime.fromisoformat(data)

                return ends_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        ends_at = _parse_ends_at(d.pop("ends_at"))

        def _parse_resumed_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                resumed_at_type_0 = datetime.datetime.fromisoformat(data)

                return resumed_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        resumed_at = _parse_resumed_at(d.pop("resumed_at"))

        verdict = AdsGeoHoldoutVerdict(d.pop("verdict"))

        reason = AdsGeoHoldoutReason(d.pop("reason"))

        result = AdsGeoHoldoutResult.from_dict(d.pop("result"))

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        ads_geo_holdout = cls(
            id=id,
            connection_id=connection_id,
            campaign_id=campaign_id,
            campaign=campaign,
            country=country,
            state=state,
            days=days,
            min_sales=min_sales,
            baseline_days=baseline_days,
            baseline_sales=baseline_sales,
            claimed_per_day=claimed_per_day,
            raise_change_id=raise_change_id,
            pause_change_id=pause_change_id,
            pause_status=pause_status,
            started_at=started_at,
            ends_at=ends_at,
            resumed_at=resumed_at,
            verdict=verdict,
            reason=reason,
            result=result,
            created_at=created_at,
        )

        ads_geo_holdout.additional_properties = d
        return ads_geo_holdout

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
