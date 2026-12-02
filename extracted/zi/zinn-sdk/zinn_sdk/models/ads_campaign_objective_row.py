from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_campaign_objective_row_platform import AdsCampaignObjectiveRowPlatform

if TYPE_CHECKING:
    from ..models.ads_campaign_objective_row_judgement_type_0 import AdsCampaignObjectiveRowJudgementType0
    from ..models.ads_campaign_objective_row_ladder_type_0 import AdsCampaignObjectiveRowLadderType0
    from ..models.ads_objective_targets import AdsObjectiveTargets


T = TypeVar("T", bound="AdsCampaignObjectiveRow")


@_attrs_define
class AdsCampaignObjectiveRow:
    """One campaign's objective, its proposal and the judgement against it (za-184).

    Attributes:
        campaign_id (str):
        campaign (str):
        platform (AdsCampaignObjectiveRowPlatform):
        channel (str):
        step (str): The bid-strategy ladder step it is on (§39).
        currency (str):
        objective (AdsObjectiveTargets | None):
        pending (AdsObjectiveTargets | None):
        proposed_by (None | str):
        proposed_at (datetime.datetime | None):
        approved_at (datetime.datetime | None):
        judgement (AdsCampaignObjectiveRowJudgementType0 | None): The latest daily verdict against the objective in
            force.
        ladder (AdsCampaignObjectiveRowLadderType0 | None):
    """

    campaign_id: str
    campaign: str
    platform: AdsCampaignObjectiveRowPlatform
    channel: str
    step: str
    currency: str
    objective: AdsObjectiveTargets | None
    pending: AdsObjectiveTargets | None
    proposed_by: None | str
    proposed_at: datetime.datetime | None
    approved_at: datetime.datetime | None
    judgement: AdsCampaignObjectiveRowJudgementType0 | None
    ladder: AdsCampaignObjectiveRowLadderType0 | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.ads_campaign_objective_row_judgement_type_0 import AdsCampaignObjectiveRowJudgementType0  # noqa: PLC0415
        from ..models.ads_campaign_objective_row_ladder_type_0 import AdsCampaignObjectiveRowLadderType0  # noqa: PLC0415
        from ..models.ads_objective_targets import AdsObjectiveTargets  # noqa: PLC0415

        campaign_id = self.campaign_id

        campaign = self.campaign

        platform = self.platform.value

        channel = self.channel

        step = self.step

        currency = self.currency

        objective: dict[str, Any] | None
        if isinstance(self.objective, AdsObjectiveTargets):
            objective = self.objective.to_dict()
        else:
            objective = self.objective

        pending: dict[str, Any] | None
        if isinstance(self.pending, AdsObjectiveTargets):
            pending = self.pending.to_dict()
        else:
            pending = self.pending

        proposed_by: None | str
        proposed_by = self.proposed_by

        proposed_at: None | str
        if isinstance(self.proposed_at, datetime.datetime):
            proposed_at = self.proposed_at.isoformat()
        else:
            proposed_at = self.proposed_at

        approved_at: None | str
        if isinstance(self.approved_at, datetime.datetime):
            approved_at = self.approved_at.isoformat()
        else:
            approved_at = self.approved_at

        judgement: dict[str, Any] | None
        if isinstance(self.judgement, AdsCampaignObjectiveRowJudgementType0):
            judgement = self.judgement.to_dict()
        else:
            judgement = self.judgement

        ladder: dict[str, Any] | None
        if isinstance(self.ladder, AdsCampaignObjectiveRowLadderType0):
            ladder = self.ladder.to_dict()
        else:
            ladder = self.ladder

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "campaign_id": campaign_id,
                "campaign": campaign,
                "platform": platform,
                "channel": channel,
                "step": step,
                "currency": currency,
                "objective": objective,
                "pending": pending,
                "proposed_by": proposed_by,
                "proposed_at": proposed_at,
                "approved_at": approved_at,
                "judgement": judgement,
                "ladder": ladder,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_campaign_objective_row_judgement_type_0 import AdsCampaignObjectiveRowJudgementType0  # noqa: PLC0415
        from ..models.ads_campaign_objective_row_ladder_type_0 import AdsCampaignObjectiveRowLadderType0  # noqa: PLC0415
        from ..models.ads_objective_targets import AdsObjectiveTargets  # noqa: PLC0415

        d = dict(src_dict)
        campaign_id = d.pop("campaign_id")

        campaign = d.pop("campaign")

        platform = AdsCampaignObjectiveRowPlatform(d.pop("platform"))

        channel = d.pop("channel")

        step = d.pop("step")

        currency = d.pop("currency")

        def _parse_objective(data: object) -> AdsObjectiveTargets | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                objective_type_0 = AdsObjectiveTargets.from_dict(data)

                return objective_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AdsObjectiveTargets | None, data)

        objective = _parse_objective(d.pop("objective"))

        def _parse_pending(data: object) -> AdsObjectiveTargets | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                pending_type_0 = AdsObjectiveTargets.from_dict(data)

                return pending_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AdsObjectiveTargets | None, data)

        pending = _parse_pending(d.pop("pending"))

        def _parse_proposed_by(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        proposed_by = _parse_proposed_by(d.pop("proposed_by"))

        def _parse_proposed_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                proposed_at_type_0 = datetime.datetime.fromisoformat(data)

                return proposed_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        proposed_at = _parse_proposed_at(d.pop("proposed_at"))

        def _parse_approved_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                approved_at_type_0 = datetime.datetime.fromisoformat(data)

                return approved_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        approved_at = _parse_approved_at(d.pop("approved_at"))

        def _parse_judgement(data: object) -> AdsCampaignObjectiveRowJudgementType0 | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                judgement_type_0 = AdsCampaignObjectiveRowJudgementType0.from_dict(data)

                return judgement_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AdsCampaignObjectiveRowJudgementType0 | None, data)

        judgement = _parse_judgement(d.pop("judgement"))

        def _parse_ladder(data: object) -> AdsCampaignObjectiveRowLadderType0 | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                ladder_type_0 = AdsCampaignObjectiveRowLadderType0.from_dict(data)

                return ladder_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AdsCampaignObjectiveRowLadderType0 | None, data)

        ladder = _parse_ladder(d.pop("ladder"))

        ads_campaign_objective_row = cls(
            campaign_id=campaign_id,
            campaign=campaign,
            platform=platform,
            channel=channel,
            step=step,
            currency=currency,
            objective=objective,
            pending=pending,
            proposed_by=proposed_by,
            proposed_at=proposed_at,
            approved_at=approved_at,
            judgement=judgement,
            ladder=ladder,
        )

        ads_campaign_objective_row.additional_properties = d
        return ads_campaign_objective_row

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
