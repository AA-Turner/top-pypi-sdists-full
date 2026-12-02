from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.time_report_billed_minor_by_currency import TimeReportBilledMinorByCurrency
    from ..models.time_report_bucket import TimeReportBucket


T = TypeVar("T", bound="TimeReport")


@_attrs_define
class TimeReport:
    """
    Attributes:
        period_start (datetime.date):
        period_end (datetime.date):
        total_minutes (int):
        billed_minutes (int):
        unbilled_minutes (int):
        non_billable_minutes (int):
        billable_minutes (int | Unset): Total minus NON-BILLABLE — ⛔ not "billed". An hour logged as billable and not
            yet invoiced is billable work, and calling it anything else is how an agency talks itself out of chasing it.
        billed_minor_by_currency (TimeReportBilledMinorByCurrency | Unset):
        by_user (list[TimeReportBucket] | Unset):
        by_client (list[TimeReportBucket] | Unset):
        by_project (list[TimeReportBucket] | Unset):
    """

    period_start: datetime.date
    period_end: datetime.date
    total_minutes: int
    billed_minutes: int
    unbilled_minutes: int
    non_billable_minutes: int
    billable_minutes: int | Unset = UNSET
    billed_minor_by_currency: TimeReportBilledMinorByCurrency | Unset = UNSET
    by_user: list[TimeReportBucket] | Unset = UNSET
    by_client: list[TimeReportBucket] | Unset = UNSET
    by_project: list[TimeReportBucket] | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        period_start = self.period_start.isoformat()

        period_end = self.period_end.isoformat()

        total_minutes = self.total_minutes

        billed_minutes = self.billed_minutes

        unbilled_minutes = self.unbilled_minutes

        non_billable_minutes = self.non_billable_minutes

        billable_minutes = self.billable_minutes

        billed_minor_by_currency: dict[str, Any] | Unset = UNSET
        if not isinstance(self.billed_minor_by_currency, Unset):
            billed_minor_by_currency = self.billed_minor_by_currency.to_dict()

        by_user: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.by_user, Unset):
            by_user = []
            for by_user_item_data in self.by_user:
                by_user_item = by_user_item_data.to_dict()
                by_user.append(by_user_item)

        by_client: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.by_client, Unset):
            by_client = []
            for by_client_item_data in self.by_client:
                by_client_item = by_client_item_data.to_dict()
                by_client.append(by_client_item)

        by_project: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.by_project, Unset):
            by_project = []
            for by_project_item_data in self.by_project:
                by_project_item = by_project_item_data.to_dict()
                by_project.append(by_project_item)

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "period_start": period_start,
                "period_end": period_end,
                "total_minutes": total_minutes,
                "billed_minutes": billed_minutes,
                "unbilled_minutes": unbilled_minutes,
                "non_billable_minutes": non_billable_minutes,
            }
        )
        if billable_minutes is not UNSET:
            field_dict["billable_minutes"] = billable_minutes
        if billed_minor_by_currency is not UNSET:
            field_dict["billed_minor_by_currency"] = billed_minor_by_currency
        if by_user is not UNSET:
            field_dict["by_user"] = by_user
        if by_client is not UNSET:
            field_dict["by_client"] = by_client
        if by_project is not UNSET:
            field_dict["by_project"] = by_project

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.time_report_billed_minor_by_currency import TimeReportBilledMinorByCurrency  # noqa: PLC0415
        from ..models.time_report_bucket import TimeReportBucket  # noqa: PLC0415

        d = dict(src_dict)
        period_start = datetime.date.fromisoformat(d.pop("period_start"))

        period_end = datetime.date.fromisoformat(d.pop("period_end"))

        total_minutes = d.pop("total_minutes")

        billed_minutes = d.pop("billed_minutes")

        unbilled_minutes = d.pop("unbilled_minutes")

        non_billable_minutes = d.pop("non_billable_minutes")

        billable_minutes = d.pop("billable_minutes", UNSET)

        _billed_minor_by_currency = d.pop("billed_minor_by_currency", UNSET)
        billed_minor_by_currency: TimeReportBilledMinorByCurrency | Unset
        if isinstance(_billed_minor_by_currency, Unset):
            billed_minor_by_currency = UNSET
        else:
            billed_minor_by_currency = TimeReportBilledMinorByCurrency.from_dict(_billed_minor_by_currency)

        _by_user = d.pop("by_user", UNSET)
        by_user: list[TimeReportBucket] | Unset = UNSET
        if _by_user is not UNSET:
            by_user = []
            for by_user_item_data in _by_user:
                by_user_item = TimeReportBucket.from_dict(by_user_item_data)

                by_user.append(by_user_item)

        _by_client = d.pop("by_client", UNSET)
        by_client: list[TimeReportBucket] | Unset = UNSET
        if _by_client is not UNSET:
            by_client = []
            for by_client_item_data in _by_client:
                by_client_item = TimeReportBucket.from_dict(by_client_item_data)

                by_client.append(by_client_item)

        _by_project = d.pop("by_project", UNSET)
        by_project: list[TimeReportBucket] | Unset = UNSET
        if _by_project is not UNSET:
            by_project = []
            for by_project_item_data in _by_project:
                by_project_item = TimeReportBucket.from_dict(by_project_item_data)

                by_project.append(by_project_item)

        time_report = cls(
            period_start=period_start,
            period_end=period_end,
            total_minutes=total_minutes,
            billed_minutes=billed_minutes,
            unbilled_minutes=unbilled_minutes,
            non_billable_minutes=non_billable_minutes,
            billable_minutes=billable_minutes,
            billed_minor_by_currency=billed_minor_by_currency,
            by_user=by_user,
            by_client=by_client,
            by_project=by_project,
        )

        return time_report
