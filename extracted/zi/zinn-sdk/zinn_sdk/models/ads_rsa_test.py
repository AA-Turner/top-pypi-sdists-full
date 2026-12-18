from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_rsa_test_metric import AdsRsaTestMetric
from ..models.ads_rsa_test_status import AdsRsaTestStatus
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.ads_rsa_test_figures import AdsRsaTestFigures


T = TypeVar("T", bound="AdsRsaTest")


@_attrs_define
class AdsRsaTest:
    """One A/B test between two responsive search ads of one ad group.

    Attributes:
        id (UUID):
        ad_group (str):
        control_ad (str): The older ad (an ad group ad resource name).
        challenger_ad (str): The newer ad.
        status (AdsRsaTestStatus):
        figures (AdsRsaTestFigures): `control` / `challenger` {impressions, clicks, conversions}, `days`, `state`
            (waiting, noWinnerYet, winner), `reason` (minDays, minImpressions, minClicks), `p_value`.
        ad_group_name (str | Unset):
        campaign (str | Unset):
        started_on (datetime.date | None | Unset): First day measured (rotation even); null while rotation waits.
        metric (AdsRsaTestMetric | Unset):
        confidence_pct (int | None | Unset):
        winner (str | Unset):
        loser (str | Unset):
        decided_at (datetime.datetime | None | Unset):
        change_id (None | Unset | UUID): The change in flight (rotation, then the swap) on the approvals screen.
        outcome (str | Unset):
        reason (str | Unset): Why a stopped test stopped (adChanged, rotationRefused, swapNotApplied, turnedOff).
    """

    id: UUID
    ad_group: str
    control_ad: str
    challenger_ad: str
    status: AdsRsaTestStatus
    figures: AdsRsaTestFigures
    ad_group_name: str | Unset = UNSET
    campaign: str | Unset = UNSET
    started_on: datetime.date | None | Unset = UNSET
    metric: AdsRsaTestMetric | Unset = UNSET
    confidence_pct: int | None | Unset = UNSET
    winner: str | Unset = UNSET
    loser: str | Unset = UNSET
    decided_at: datetime.datetime | None | Unset = UNSET
    change_id: None | Unset | UUID = UNSET
    outcome: str | Unset = UNSET
    reason: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        ad_group = self.ad_group

        control_ad = self.control_ad

        challenger_ad = self.challenger_ad

        status = self.status.value

        figures = self.figures.to_dict()

        ad_group_name = self.ad_group_name

        campaign = self.campaign

        started_on: None | str | Unset
        if isinstance(self.started_on, Unset):
            started_on = UNSET
        elif isinstance(self.started_on, datetime.date):
            started_on = self.started_on.isoformat()
        else:
            started_on = self.started_on

        metric: str | Unset = UNSET
        if not isinstance(self.metric, Unset):
            metric = self.metric.value

        confidence_pct: int | None | Unset
        if isinstance(self.confidence_pct, Unset):
            confidence_pct = UNSET
        else:
            confidence_pct = self.confidence_pct

        winner = self.winner

        loser = self.loser

        decided_at: None | str | Unset
        if isinstance(self.decided_at, Unset):
            decided_at = UNSET
        elif isinstance(self.decided_at, datetime.datetime):
            decided_at = self.decided_at.isoformat()
        else:
            decided_at = self.decided_at

        change_id: None | str | Unset
        if isinstance(self.change_id, Unset):
            change_id = UNSET
        elif isinstance(self.change_id, UUID):
            change_id = str(self.change_id)
        else:
            change_id = self.change_id

        outcome = self.outcome

        reason = self.reason

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "ad_group": ad_group,
                "control_ad": control_ad,
                "challenger_ad": challenger_ad,
                "status": status,
                "figures": figures,
            }
        )
        if ad_group_name is not UNSET:
            field_dict["ad_group_name"] = ad_group_name
        if campaign is not UNSET:
            field_dict["campaign"] = campaign
        if started_on is not UNSET:
            field_dict["started_on"] = started_on
        if metric is not UNSET:
            field_dict["metric"] = metric
        if confidence_pct is not UNSET:
            field_dict["confidence_pct"] = confidence_pct
        if winner is not UNSET:
            field_dict["winner"] = winner
        if loser is not UNSET:
            field_dict["loser"] = loser
        if decided_at is not UNSET:
            field_dict["decided_at"] = decided_at
        if change_id is not UNSET:
            field_dict["change_id"] = change_id
        if outcome is not UNSET:
            field_dict["outcome"] = outcome
        if reason is not UNSET:
            field_dict["reason"] = reason

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_rsa_test_figures import AdsRsaTestFigures  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        ad_group = d.pop("ad_group")

        control_ad = d.pop("control_ad")

        challenger_ad = d.pop("challenger_ad")

        status = AdsRsaTestStatus(d.pop("status"))

        figures = AdsRsaTestFigures.from_dict(d.pop("figures"))

        ad_group_name = d.pop("ad_group_name", UNSET)

        campaign = d.pop("campaign", UNSET)

        def _parse_started_on(data: object) -> datetime.date | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                started_on_type_0 = datetime.date.fromisoformat(data)

                return started_on_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.date | None | Unset, data)

        started_on = _parse_started_on(d.pop("started_on", UNSET))

        _metric = d.pop("metric", UNSET)
        metric: AdsRsaTestMetric | Unset
        if isinstance(_metric, Unset):
            metric = UNSET
        else:
            metric = AdsRsaTestMetric(_metric)

        def _parse_confidence_pct(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        confidence_pct = _parse_confidence_pct(d.pop("confidence_pct", UNSET))

        winner = d.pop("winner", UNSET)

        loser = d.pop("loser", UNSET)

        def _parse_decided_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                decided_at_type_0 = datetime.datetime.fromisoformat(data)

                return decided_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        decided_at = _parse_decided_at(d.pop("decided_at", UNSET))

        def _parse_change_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                change_id_type_0 = UUID(data)

                return change_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        change_id = _parse_change_id(d.pop("change_id", UNSET))

        outcome = d.pop("outcome", UNSET)

        reason = d.pop("reason", UNSET)

        ads_rsa_test = cls(
            id=id,
            ad_group=ad_group,
            control_ad=control_ad,
            challenger_ad=challenger_ad,
            status=status,
            figures=figures,
            ad_group_name=ad_group_name,
            campaign=campaign,
            started_on=started_on,
            metric=metric,
            confidence_pct=confidence_pct,
            winner=winner,
            loser=loser,
            decided_at=decided_at,
            change_id=change_id,
            outcome=outcome,
            reason=reason,
        )

        ads_rsa_test.additional_properties = d
        return ads_rsa_test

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
