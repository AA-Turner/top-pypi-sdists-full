from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.sla_period_verdict import SlaPeriodVerdict

if TYPE_CHECKING:
    from ..models.sla_credit import SlaCredit


T = TypeVar("T", bound="SlaPeriod")


@_attrs_define
class SlaPeriod:
    """
    Attributes:
        monitor_id (UUID):
        site_id (None | UUID):
        url (str):
        label (str):
        period_start (datetime.datetime):
        period_end (datetime.datetime):
        finished (bool): Whether the month is over. A running month cannot be claimed.
        uptime_percent (None | str): Successful checks as a share of checks made, over the hours we have readings for. ⛔
            **`null` when no check was made** — zero checks is not zero uptime, and rendering `0` would tell a customer
            their site was down all month when we simply did not look.
        checks (int):
        failures (int):
        hours_covered (int): Hours of the period we hold readings for.
        hours_in_period (int): Hours the period contains, bounded by now for a running month.
        coverage_percent (str):
        verdict (SlaPeriodVerdict): `met` — we honoured the commitment. `missed` — we did not, and a credit is owed at
            `credit_percent`. `unadjudicable` — our coverage was below `min_coverage_percent`, so the month does not decide
            and the customer names the tier.
        credit_percent (int): The tier a measured breach reaches. `0` for `met` and for `unadjudicable`.
        claimable (bool):
        claim_deadline (datetime.datetime):
        credit (None | SlaCredit):
    """

    monitor_id: UUID
    site_id: None | UUID
    url: str
    label: str
    period_start: datetime.datetime
    period_end: datetime.datetime
    finished: bool
    uptime_percent: None | str
    checks: int
    failures: int
    hours_covered: int
    hours_in_period: int
    coverage_percent: str
    verdict: SlaPeriodVerdict
    credit_percent: int
    claimable: bool
    claim_deadline: datetime.datetime
    credit: None | SlaCredit
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.sla_credit import SlaCredit  # noqa: PLC0415

        monitor_id = str(self.monitor_id)

        site_id: None | str
        if isinstance(self.site_id, UUID):
            site_id = str(self.site_id)
        else:
            site_id = self.site_id

        url = self.url

        label = self.label

        period_start = self.period_start.isoformat()

        period_end = self.period_end.isoformat()

        finished = self.finished

        uptime_percent: None | str
        uptime_percent = self.uptime_percent

        checks = self.checks

        failures = self.failures

        hours_covered = self.hours_covered

        hours_in_period = self.hours_in_period

        coverage_percent = self.coverage_percent

        verdict = self.verdict.value

        credit_percent = self.credit_percent

        claimable = self.claimable

        claim_deadline = self.claim_deadline.isoformat()

        credit: dict[str, Any] | None
        if isinstance(self.credit, SlaCredit):
            credit = self.credit.to_dict()
        else:
            credit = self.credit

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "monitor_id": monitor_id,
                "site_id": site_id,
                "url": url,
                "label": label,
                "period_start": period_start,
                "period_end": period_end,
                "finished": finished,
                "uptime_percent": uptime_percent,
                "checks": checks,
                "failures": failures,
                "hours_covered": hours_covered,
                "hours_in_period": hours_in_period,
                "coverage_percent": coverage_percent,
                "verdict": verdict,
                "credit_percent": credit_percent,
                "claimable": claimable,
                "claim_deadline": claim_deadline,
                "credit": credit,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.sla_credit import SlaCredit  # noqa: PLC0415

        d = dict(src_dict)
        monitor_id = UUID(d.pop("monitor_id"))

        def _parse_site_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                site_id_type_0 = UUID(data)

                return site_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        site_id = _parse_site_id(d.pop("site_id"))

        url = d.pop("url")

        label = d.pop("label")

        period_start = datetime.datetime.fromisoformat(d.pop("period_start"))

        period_end = datetime.datetime.fromisoformat(d.pop("period_end"))

        finished = d.pop("finished")

        def _parse_uptime_percent(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        uptime_percent = _parse_uptime_percent(d.pop("uptime_percent"))

        checks = d.pop("checks")

        failures = d.pop("failures")

        hours_covered = d.pop("hours_covered")

        hours_in_period = d.pop("hours_in_period")

        coverage_percent = d.pop("coverage_percent")

        verdict = SlaPeriodVerdict(d.pop("verdict"))

        credit_percent = d.pop("credit_percent")

        claimable = d.pop("claimable")

        claim_deadline = datetime.datetime.fromisoformat(d.pop("claim_deadline"))

        def _parse_credit(data: object) -> None | SlaCredit:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                credit_type_1 = SlaCredit.from_dict(data)

                return credit_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | SlaCredit, data)

        credit = _parse_credit(d.pop("credit"))

        sla_period = cls(
            monitor_id=monitor_id,
            site_id=site_id,
            url=url,
            label=label,
            period_start=period_start,
            period_end=period_end,
            finished=finished,
            uptime_percent=uptime_percent,
            checks=checks,
            failures=failures,
            hours_covered=hours_covered,
            hours_in_period=hours_in_period,
            coverage_percent=coverage_percent,
            verdict=verdict,
            credit_percent=credit_percent,
            claimable=claimable,
            claim_deadline=claim_deadline,
            credit=credit,
        )

        sla_period.additional_properties = d
        return sla_period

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
