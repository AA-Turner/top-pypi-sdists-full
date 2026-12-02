from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_budget_decision_decided_by_kind import AdsBudgetDecisionDecidedByKind
from ..models.ads_budget_decision_kind import AdsBudgetDecisionKind
from ..models.ads_budget_decision_status import AdsBudgetDecisionStatus
from ..models.ads_budget_decision_verdict_type_1 import AdsBudgetDecisionVerdictType1
from ..models.ads_budget_decision_verdict_type_2_type_1 import AdsBudgetDecisionVerdictType2Type1
from ..models.ads_budget_decision_verdict_type_3_type_1 import AdsBudgetDecisionVerdictType3Type1

if TYPE_CHECKING:
    from ..models.ads_budget_decision_figures import AdsBudgetDecisionFigures


T = TypeVar("T", bound="AdsBudgetDecision")


@_attrs_define
class AdsBudgetDecision:
    """The customer's own budget for one campaign (za-84, docs/1006 §84).

    Attributes:
        key (str):
        kind (AdsBudgetDecisionKind):
        status (AdsBudgetDecisionStatus):
        campaign_id (str):
        campaign (str):
        budget_micros (int):
        baseline_micros (int):
        reason (str):
        decided_by (str): The person who decided, by name (else e-mail) — set ONLY when `decided_by_kind` is `person`,
            i.e. a current member of this org; empty for every other kind. Never a raw `user:<id>` or `mcp:<id>`: the audit
            trail keeps the stored actor.
        decided_by_kind (AdsBudgetDecisionDecidedByKind): Who decided, as a kind the screen translates: `person` (a
            current member, named in `decided_by`), `support` (our staff — including a decision made while our staff were
            signed in to this account on the customer's behalf (impersonation): it is recorded as the staff member, never
            the customer), `agency` (a member of the parent org), `former_member` (removed, deleted or not of this org),
            `assistant` (the AI assistant over MCP), `automatic` (the autopilot), `integration` (an API key, stored as
            `apikey:<id>`), `other`.
        starts_on (datetime.date):
        ends_on (datetime.date | None):
        verdict (AdsBudgetDecisionVerdictType1 | AdsBudgetDecisionVerdictType2Type1 | AdsBudgetDecisionVerdictType3Type1
            | None):
        since (AdsBudgetDecisionFigures | None):
        before (AdsBudgetDecisionFigures | None):
        live_micros (int | None):
        drifted (bool):
        held_back (int):
        change_id (None | str):
        step_status (None | str):
    """

    key: str
    kind: AdsBudgetDecisionKind
    status: AdsBudgetDecisionStatus
    campaign_id: str
    campaign: str
    budget_micros: int
    baseline_micros: int
    reason: str
    decided_by: str
    decided_by_kind: AdsBudgetDecisionDecidedByKind
    starts_on: datetime.date
    ends_on: datetime.date | None
    verdict: (
        AdsBudgetDecisionVerdictType1 | AdsBudgetDecisionVerdictType2Type1 | AdsBudgetDecisionVerdictType3Type1 | None
    )
    since: AdsBudgetDecisionFigures | None
    before: AdsBudgetDecisionFigures | None
    live_micros: int | None
    drifted: bool
    held_back: int
    change_id: None | str
    step_status: None | str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.ads_budget_decision_figures import AdsBudgetDecisionFigures  # noqa: PLC0415

        key = self.key

        kind = self.kind.value

        status = self.status.value

        campaign_id = self.campaign_id

        campaign = self.campaign

        budget_micros = self.budget_micros

        baseline_micros = self.baseline_micros

        reason = self.reason

        decided_by = self.decided_by

        decided_by_kind = self.decided_by_kind.value

        starts_on = self.starts_on.isoformat()

        ends_on: None | str
        if isinstance(self.ends_on, datetime.date):
            ends_on = self.ends_on.isoformat()
        else:
            ends_on = self.ends_on

        verdict: None | str
        if isinstance(self.verdict, AdsBudgetDecisionVerdictType1):
            verdict = self.verdict.value
        elif isinstance(self.verdict, AdsBudgetDecisionVerdictType2Type1):
            verdict = self.verdict.value
        elif isinstance(self.verdict, AdsBudgetDecisionVerdictType3Type1):
            verdict = self.verdict.value
        else:
            verdict = self.verdict

        since: dict[str, Any] | None
        if isinstance(self.since, AdsBudgetDecisionFigures):
            since = self.since.to_dict()
        else:
            since = self.since

        before: dict[str, Any] | None
        if isinstance(self.before, AdsBudgetDecisionFigures):
            before = self.before.to_dict()
        else:
            before = self.before

        live_micros: int | None
        live_micros = self.live_micros

        drifted = self.drifted

        held_back = self.held_back

        change_id: None | str
        change_id = self.change_id

        step_status: None | str
        step_status = self.step_status

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "key": key,
                "kind": kind,
                "status": status,
                "campaign_id": campaign_id,
                "campaign": campaign,
                "budget_micros": budget_micros,
                "baseline_micros": baseline_micros,
                "reason": reason,
                "decided_by": decided_by,
                "decided_by_kind": decided_by_kind,
                "starts_on": starts_on,
                "ends_on": ends_on,
                "verdict": verdict,
                "since": since,
                "before": before,
                "live_micros": live_micros,
                "drifted": drifted,
                "held_back": held_back,
                "change_id": change_id,
                "step_status": step_status,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_budget_decision_figures import AdsBudgetDecisionFigures  # noqa: PLC0415

        d = dict(src_dict)
        key = d.pop("key")

        kind = AdsBudgetDecisionKind(d.pop("kind"))

        status = AdsBudgetDecisionStatus(d.pop("status"))

        campaign_id = d.pop("campaign_id")

        campaign = d.pop("campaign")

        budget_micros = d.pop("budget_micros")

        baseline_micros = d.pop("baseline_micros")

        reason = d.pop("reason")

        decided_by = d.pop("decided_by")

        decided_by_kind = AdsBudgetDecisionDecidedByKind(d.pop("decided_by_kind"))

        starts_on = datetime.date.fromisoformat(d.pop("starts_on"))

        def _parse_ends_on(data: object) -> datetime.date | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                ends_on_type_0 = datetime.date.fromisoformat(data)

                return ends_on_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.date | None, data)

        ends_on = _parse_ends_on(d.pop("ends_on"))

        def _parse_verdict(
            data: object,
        ) -> (
            AdsBudgetDecisionVerdictType1
            | AdsBudgetDecisionVerdictType2Type1
            | AdsBudgetDecisionVerdictType3Type1
            | None
        ):
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                verdict_type_1 = AdsBudgetDecisionVerdictType1(data)

                return verdict_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                verdict_type_2_type_1 = AdsBudgetDecisionVerdictType2Type1(data)

                return verdict_type_2_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                verdict_type_3_type_1 = AdsBudgetDecisionVerdictType3Type1(data)

                return verdict_type_3_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(
                AdsBudgetDecisionVerdictType1
                | AdsBudgetDecisionVerdictType2Type1
                | AdsBudgetDecisionVerdictType3Type1
                | None,
                data,
            )

        verdict = _parse_verdict(d.pop("verdict"))

        def _parse_since(data: object) -> AdsBudgetDecisionFigures | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                since_type_0 = AdsBudgetDecisionFigures.from_dict(data)

                return since_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AdsBudgetDecisionFigures | None, data)

        since = _parse_since(d.pop("since"))

        def _parse_before(data: object) -> AdsBudgetDecisionFigures | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                before_type_0 = AdsBudgetDecisionFigures.from_dict(data)

                return before_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AdsBudgetDecisionFigures | None, data)

        before = _parse_before(d.pop("before"))

        def _parse_live_micros(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        live_micros = _parse_live_micros(d.pop("live_micros"))

        drifted = d.pop("drifted")

        held_back = d.pop("held_back")

        def _parse_change_id(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        change_id = _parse_change_id(d.pop("change_id"))

        def _parse_step_status(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        step_status = _parse_step_status(d.pop("step_status"))

        ads_budget_decision = cls(
            key=key,
            kind=kind,
            status=status,
            campaign_id=campaign_id,
            campaign=campaign,
            budget_micros=budget_micros,
            baseline_micros=baseline_micros,
            reason=reason,
            decided_by=decided_by,
            decided_by_kind=decided_by_kind,
            starts_on=starts_on,
            ends_on=ends_on,
            verdict=verdict,
            since=since,
            before=before,
            live_micros=live_micros,
            drifted=drifted,
            held_back=held_back,
            change_id=change_id,
            step_status=step_status,
        )

        ads_budget_decision.additional_properties = d
        return ads_budget_decision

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
