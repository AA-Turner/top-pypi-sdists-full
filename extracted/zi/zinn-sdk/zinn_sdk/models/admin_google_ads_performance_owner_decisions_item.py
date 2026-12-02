from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.admin_google_ads_performance_owner_decisions_item_kind import (
    AdminGoogleAdsPerformanceOwnerDecisionsItemKind,
)
from ..models.admin_google_ads_performance_owner_decisions_item_status import (
    AdminGoogleAdsPerformanceOwnerDecisionsItemStatus,
)
from ..models.admin_google_ads_performance_owner_decisions_item_verdict import (
    AdminGoogleAdsPerformanceOwnerDecisionsItemVerdict,
)
from ..types import UNSET, Unset

T = TypeVar("T", bound="AdminGoogleAdsPerformanceOwnerDecisionsItem")


@_attrs_define
class AdminGoogleAdsPerformanceOwnerDecisionsItem:
    """
    Attributes:
        key (str):
        kind (AdminGoogleAdsPerformanceOwnerDecisionsItemKind):
        campaign (str):
        campaign_id (str):
        budget_micros (int): The owner's amount a day
        baseline_micros (int): The amount a day before the decision.
        reason (str): The owner's words
        decided_by (str):
        starts_on (datetime.date):
        status (AdminGoogleAdsPerformanceOwnerDecisionsItemStatus):
        ends_on (datetime.date | None | Unset): Null = until the owner changes it.
        verdict (AdminGoogleAdsPerformanceOwnerDecisionsItemVerdict | Unset):
        verdict_reason (str | Unset):
    """

    key: str
    kind: AdminGoogleAdsPerformanceOwnerDecisionsItemKind
    campaign: str
    campaign_id: str
    budget_micros: int
    baseline_micros: int
    reason: str
    decided_by: str
    starts_on: datetime.date
    status: AdminGoogleAdsPerformanceOwnerDecisionsItemStatus
    ends_on: datetime.date | None | Unset = UNSET
    verdict: AdminGoogleAdsPerformanceOwnerDecisionsItemVerdict | Unset = UNSET
    verdict_reason: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        key = self.key

        kind = self.kind.value

        campaign = self.campaign

        campaign_id = self.campaign_id

        budget_micros = self.budget_micros

        baseline_micros = self.baseline_micros

        reason = self.reason

        decided_by = self.decided_by

        starts_on = self.starts_on.isoformat()

        status = self.status.value

        ends_on: None | str | Unset
        if isinstance(self.ends_on, Unset):
            ends_on = UNSET
        elif isinstance(self.ends_on, datetime.date):
            ends_on = self.ends_on.isoformat()
        else:
            ends_on = self.ends_on

        verdict: str | Unset = UNSET
        if not isinstance(self.verdict, Unset):
            verdict = self.verdict.value

        verdict_reason = self.verdict_reason

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "key": key,
                "kind": kind,
                "campaign": campaign,
                "campaign_id": campaign_id,
                "budget_micros": budget_micros,
                "baseline_micros": baseline_micros,
                "reason": reason,
                "decided_by": decided_by,
                "starts_on": starts_on,
                "status": status,
            }
        )
        if ends_on is not UNSET:
            field_dict["ends_on"] = ends_on
        if verdict is not UNSET:
            field_dict["verdict"] = verdict
        if verdict_reason is not UNSET:
            field_dict["verdict_reason"] = verdict_reason

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        key = d.pop("key")

        kind = AdminGoogleAdsPerformanceOwnerDecisionsItemKind(d.pop("kind"))

        campaign = d.pop("campaign")

        campaign_id = d.pop("campaign_id")

        budget_micros = d.pop("budget_micros")

        baseline_micros = d.pop("baseline_micros")

        reason = d.pop("reason")

        decided_by = d.pop("decided_by")

        starts_on = datetime.date.fromisoformat(d.pop("starts_on"))

        status = AdminGoogleAdsPerformanceOwnerDecisionsItemStatus(d.pop("status"))

        def _parse_ends_on(data: object) -> datetime.date | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                ends_on_type_0 = datetime.date.fromisoformat(data)

                return ends_on_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.date | None | Unset, data)

        ends_on = _parse_ends_on(d.pop("ends_on", UNSET))

        _verdict = d.pop("verdict", UNSET)
        verdict: AdminGoogleAdsPerformanceOwnerDecisionsItemVerdict | Unset
        if isinstance(_verdict, Unset):
            verdict = UNSET
        else:
            verdict = AdminGoogleAdsPerformanceOwnerDecisionsItemVerdict(_verdict)

        verdict_reason = d.pop("verdict_reason", UNSET)

        admin_google_ads_performance_owner_decisions_item = cls(
            key=key,
            kind=kind,
            campaign=campaign,
            campaign_id=campaign_id,
            budget_micros=budget_micros,
            baseline_micros=baseline_micros,
            reason=reason,
            decided_by=decided_by,
            starts_on=starts_on,
            status=status,
            ends_on=ends_on,
            verdict=verdict,
            verdict_reason=verdict_reason,
        )

        admin_google_ads_performance_owner_decisions_item.additional_properties = d
        return admin_google_ads_performance_owner_decisions_item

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
