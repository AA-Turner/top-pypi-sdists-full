from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.support_agent_overview_scope import SupportAgentOverviewScope
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.support_agent_code_fixes import SupportAgentCodeFixes
    from ..models.support_agent_overview_by_outcome import SupportAgentOverviewByOutcome
    from ..models.support_agent_run import SupportAgentRun
    from ..models.support_ticket_waiting import SupportTicketWaiting


T = TypeVar("T", bound="SupportAgentOverview")


@_attrs_define
class SupportAgentOverview:
    """
    Attributes:
        enabled (bool):
        scope (SupportAgentOverviewScope):
        canary_orgs (list[str]):
        window_days (int):
        runs (int):
        tickets (int):
        by_outcome (SupportAgentOverviewByOutcome):
        cost_micros_total (int):
        recent (list[SupportAgentRun]):
        model (str | Unset):
        cost_micros_per_ticket (int | None | Unset):
        unpriced_runs (int | Unset):
        waiting_on_staff (list[SupportTicketWaiting] | Unset): docs/1001 §3. Every ticket waiting on a PERSON right now
            (the agent handed it over,
            or nobody answered within 10 minutes), oldest first, with how far up the SLA ladder
            it is: level 0 opened (staff e-mailed), 1 paged (Telegram + Slack + e-mail), 2 SLA
            breached (paged again, priority raised to urgent). Cleared the moment a person
            replies publicly.
        code_fixes (SupportAgentCodeFixes | Unset): docs/1001 §6. Platform defects the AI may write a CODE fix for as a
            pull request on an
            `ai/` branch. Since owner decision D93 the AI merges its own pull request once the
            fast check is green, waits for the deploy, live-checks it and opens a revert when the
            live check fails — `state` follows that walk (`opened` → `merged` → `live`, or
            `rolling_back` → `rolled_back`; `blocked` waits on a person). `stage` is the staged
            authority (`propose`: session brief only; `canary`: PRs only for defects found on our
            own test org; `fleet`). Workflows, migrations, money / auth / tenancy code,
            infrastructure, scripts and CLAUDE.md are refused in code. `refusal` is the stored
            English text; `refusal_key` + `refusal_params` name it for the console's catalogue
            (`supportAgent.codeFix.reason.<key>`), empty when the engine did not write it.
    """

    enabled: bool
    scope: SupportAgentOverviewScope
    canary_orgs: list[str]
    window_days: int
    runs: int
    tickets: int
    by_outcome: SupportAgentOverviewByOutcome
    cost_micros_total: int
    recent: list[SupportAgentRun]
    model: str | Unset = UNSET
    cost_micros_per_ticket: int | None | Unset = UNSET
    unpriced_runs: int | Unset = UNSET
    waiting_on_staff: list[SupportTicketWaiting] | Unset = UNSET
    code_fixes: SupportAgentCodeFixes | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        enabled = self.enabled

        scope = self.scope.value

        canary_orgs = self.canary_orgs

        window_days = self.window_days

        runs = self.runs

        tickets = self.tickets

        by_outcome = self.by_outcome.to_dict()

        cost_micros_total = self.cost_micros_total

        recent = []
        for recent_item_data in self.recent:
            recent_item = recent_item_data.to_dict()
            recent.append(recent_item)

        model = self.model

        cost_micros_per_ticket: int | None | Unset
        if isinstance(self.cost_micros_per_ticket, Unset):
            cost_micros_per_ticket = UNSET
        else:
            cost_micros_per_ticket = self.cost_micros_per_ticket

        unpriced_runs = self.unpriced_runs

        waiting_on_staff: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.waiting_on_staff, Unset):
            waiting_on_staff = []
            for waiting_on_staff_item_data in self.waiting_on_staff:
                waiting_on_staff_item = waiting_on_staff_item_data.to_dict()
                waiting_on_staff.append(waiting_on_staff_item)

        code_fixes: dict[str, Any] | Unset = UNSET
        if not isinstance(self.code_fixes, Unset):
            code_fixes = self.code_fixes.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "enabled": enabled,
                "scope": scope,
                "canary_orgs": canary_orgs,
                "window_days": window_days,
                "runs": runs,
                "tickets": tickets,
                "by_outcome": by_outcome,
                "cost_micros_total": cost_micros_total,
                "recent": recent,
            }
        )
        if model is not UNSET:
            field_dict["model"] = model
        if cost_micros_per_ticket is not UNSET:
            field_dict["cost_micros_per_ticket"] = cost_micros_per_ticket
        if unpriced_runs is not UNSET:
            field_dict["unpriced_runs"] = unpriced_runs
        if waiting_on_staff is not UNSET:
            field_dict["waiting_on_staff"] = waiting_on_staff
        if code_fixes is not UNSET:
            field_dict["code_fixes"] = code_fixes

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.support_agent_code_fixes import SupportAgentCodeFixes  # noqa: PLC0415
        from ..models.support_agent_overview_by_outcome import SupportAgentOverviewByOutcome  # noqa: PLC0415
        from ..models.support_agent_run import SupportAgentRun  # noqa: PLC0415
        from ..models.support_ticket_waiting import SupportTicketWaiting  # noqa: PLC0415

        d = dict(src_dict)
        enabled = d.pop("enabled")

        scope = SupportAgentOverviewScope(d.pop("scope"))

        canary_orgs = cast(list[str], d.pop("canary_orgs"))

        window_days = d.pop("window_days")

        runs = d.pop("runs")

        tickets = d.pop("tickets")

        by_outcome = SupportAgentOverviewByOutcome.from_dict(d.pop("by_outcome"))

        cost_micros_total = d.pop("cost_micros_total")

        recent = []
        _recent = d.pop("recent")
        for recent_item_data in _recent:
            recent_item = SupportAgentRun.from_dict(recent_item_data)

            recent.append(recent_item)

        model = d.pop("model", UNSET)

        def _parse_cost_micros_per_ticket(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        cost_micros_per_ticket = _parse_cost_micros_per_ticket(d.pop("cost_micros_per_ticket", UNSET))

        unpriced_runs = d.pop("unpriced_runs", UNSET)

        _waiting_on_staff = d.pop("waiting_on_staff", UNSET)
        waiting_on_staff: list[SupportTicketWaiting] | Unset = UNSET
        if _waiting_on_staff is not UNSET:
            waiting_on_staff = []
            for waiting_on_staff_item_data in _waiting_on_staff:
                waiting_on_staff_item = SupportTicketWaiting.from_dict(waiting_on_staff_item_data)

                waiting_on_staff.append(waiting_on_staff_item)

        _code_fixes = d.pop("code_fixes", UNSET)
        code_fixes: SupportAgentCodeFixes | Unset
        if isinstance(_code_fixes, Unset):
            code_fixes = UNSET
        else:
            code_fixes = SupportAgentCodeFixes.from_dict(_code_fixes)

        support_agent_overview = cls(
            enabled=enabled,
            scope=scope,
            canary_orgs=canary_orgs,
            window_days=window_days,
            runs=runs,
            tickets=tickets,
            by_outcome=by_outcome,
            cost_micros_total=cost_micros_total,
            recent=recent,
            model=model,
            cost_micros_per_ticket=cost_micros_per_ticket,
            unpriced_runs=unpriced_runs,
            waiting_on_staff=waiting_on_staff,
            code_fixes=code_fixes,
        )

        support_agent_overview.additional_properties = d
        return support_agent_overview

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
