from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_experiment_origin import AdsExperimentOrigin

if TYPE_CHECKING:
    from ..models.ads_experiment_campaigns_item import AdsExperimentCampaignsItem
    from ..models.ads_experiment_significance import AdsExperimentSignificance
    from ..models.ads_review import AdsReview


T = TypeVar("T", bound="AdminAdsPushTest")


@_attrs_define
class AdminAdsPushTest:
    """PUSHTESTS (za-16) — one customer budget test as the staff console lists it.

    Attributes:
        significance (AdsExperimentSignificance | None): PUSHTESTS (za-16) — the judged result at the connection's
            `push_test_confidence_pct`; null until the review is judged.
        id (UUID):
        change_id (UUID):
        name (str):
        origin (AdsExperimentOrigin): `customer` — started by a person or an AI agent; `autopilot` — a push test the
            autopilot proposed for a campaign held back by its budget (za-110, `auto_push_tests`).
        state (str): awaiting_approval, starting, running, ended, failed, or the change status (rejected, undone, …).
        change_pct (int):
        days (int):
        campaigns (list[AdsExperimentCampaignsItem]):
        currency (str):
        proposed_by (str):
        proposed_at (datetime.datetime):
        applied_at (datetime.datetime | None):
        undoable (bool):
        review (AdsReview | None):
        org_id (UUID):
        connection_id (UUID):
        account (str):
    """

    significance: AdsExperimentSignificance | None
    id: UUID
    change_id: UUID
    name: str
    origin: AdsExperimentOrigin
    state: str
    change_pct: int
    days: int
    campaigns: list[AdsExperimentCampaignsItem]
    currency: str
    proposed_by: str
    proposed_at: datetime.datetime
    applied_at: datetime.datetime | None
    undoable: bool
    review: AdsReview | None
    org_id: UUID
    connection_id: UUID
    account: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.ads_experiment_significance import AdsExperimentSignificance  # noqa: PLC0415
        from ..models.ads_review import AdsReview  # noqa: PLC0415

        significance: dict[str, Any] | None
        if isinstance(self.significance, AdsExperimentSignificance):
            significance = self.significance.to_dict()
        else:
            significance = self.significance

        id = str(self.id)

        change_id = str(self.change_id)

        name = self.name

        origin = self.origin.value

        state = self.state

        change_pct = self.change_pct

        days = self.days

        campaigns = []
        for campaigns_item_data in self.campaigns:
            campaigns_item = campaigns_item_data.to_dict()
            campaigns.append(campaigns_item)

        currency = self.currency

        proposed_by = self.proposed_by

        proposed_at = self.proposed_at.isoformat()

        applied_at: None | str
        if isinstance(self.applied_at, datetime.datetime):
            applied_at = self.applied_at.isoformat()
        else:
            applied_at = self.applied_at

        undoable = self.undoable

        review: dict[str, Any] | None
        if isinstance(self.review, AdsReview):
            review = self.review.to_dict()
        else:
            review = self.review

        org_id = str(self.org_id)

        connection_id = str(self.connection_id)

        account = self.account

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "significance": significance,
                "id": id,
                "change_id": change_id,
                "name": name,
                "origin": origin,
                "state": state,
                "change_pct": change_pct,
                "days": days,
                "campaigns": campaigns,
                "currency": currency,
                "proposed_by": proposed_by,
                "proposed_at": proposed_at,
                "applied_at": applied_at,
                "undoable": undoable,
                "review": review,
                "org_id": org_id,
                "connection_id": connection_id,
                "account": account,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_experiment_campaigns_item import AdsExperimentCampaignsItem  # noqa: PLC0415
        from ..models.ads_experiment_significance import AdsExperimentSignificance  # noqa: PLC0415
        from ..models.ads_review import AdsReview  # noqa: PLC0415

        d = dict(src_dict)

        def _parse_significance(data: object) -> AdsExperimentSignificance | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                significance_type_1 = AdsExperimentSignificance.from_dict(data)

                return significance_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AdsExperimentSignificance | None, data)

        significance = _parse_significance(d.pop("significance"))

        id = UUID(d.pop("id"))

        change_id = UUID(d.pop("change_id"))

        name = d.pop("name")

        origin = AdsExperimentOrigin(d.pop("origin"))

        state = d.pop("state")

        change_pct = d.pop("change_pct")

        days = d.pop("days")

        campaigns = []
        _campaigns = d.pop("campaigns")
        for campaigns_item_data in _campaigns:
            campaigns_item = AdsExperimentCampaignsItem.from_dict(campaigns_item_data)

            campaigns.append(campaigns_item)

        currency = d.pop("currency")

        proposed_by = d.pop("proposed_by")

        proposed_at = datetime.datetime.fromisoformat(d.pop("proposed_at"))

        def _parse_applied_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                applied_at_type_0 = datetime.datetime.fromisoformat(data)

                return applied_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        applied_at = _parse_applied_at(d.pop("applied_at"))

        undoable = d.pop("undoable")

        def _parse_review(data: object) -> AdsReview | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                review_type_1 = AdsReview.from_dict(data)

                return review_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AdsReview | None, data)

        review = _parse_review(d.pop("review"))

        org_id = UUID(d.pop("org_id"))

        connection_id = UUID(d.pop("connection_id"))

        account = d.pop("account")

        admin_ads_push_test = cls(
            significance=significance,
            id=id,
            change_id=change_id,
            name=name,
            origin=origin,
            state=state,
            change_pct=change_pct,
            days=days,
            campaigns=campaigns,
            currency=currency,
            proposed_by=proposed_by,
            proposed_at=proposed_at,
            applied_at=applied_at,
            undoable=undoable,
            review=review,
            org_id=org_id,
            connection_id=connection_id,
            account=account,
        )

        admin_ads_push_test.additional_properties = d
        return admin_ads_push_test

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
