"""Timesheet API. The user logs hours; the service prices them.

Unmapped in the contract on purpose, same class as ``/api/focus``: this is
the user's own timesheet, not an agent action. The agent reaches the same
rows through ``log_time``, ``time_report``, ``set_time_budget``, and ``fill_time``.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel

from agntspace.time_reporting.errors import TimeError

router = APIRouter(prefix="/time", tags=["time"])


class EntryBody(BaseModel):
    work_date: str | None = None
    hours: str | None = None
    minutes: int | None = None
    project_slug: str = ""
    subproject_slug: str = ""
    task_slug: str = ""
    time_code: str
    note: str = ""
    billable: bool | None = None
    bill_rate: str | None = None
    cost_rate: str | None = None


class WeekLineBody(BaseModel):
    date: str = ""
    project_slug: str = ""
    subproject_slug: str = ""
    task_slug: str = ""
    time_code: str = ""


class TimerStartBody(BaseModel):
    time_code: str
    project_slug: str = ""
    subproject_slug: str = ""
    task_slug: str = ""
    note: str = ""
    planned_clock: str = ""
    planned_duration: str = ""
    started_clock: str = ""


class TimerPlanBody(BaseModel):
    planned_clock: str = ""
    planned_duration: str = ""
    clear: bool = False
    started_clock: str = ""


class TimerStopLaterBody(BaseModel):
    at: str = ""


class SettingsBody(BaseModel):
    currency: str | None = None
    week_starts_on: str | None = None
    default_bill_rate: str | None = None
    default_cost_rate: str | None = None
    hours_per_day: str | None = None
    working_weekdays: list[str] | None = None
    holiday_calendar: str | None = None
    timer_focus_minutes: int | None = None
    timer_break_minutes: int | None = None
    timer_align_clock: bool | None = None


class HolidayBody(BaseModel):
    date: str
    name: str
    hours: str | None = None


class ScheduleDayBody(BaseModel):
    weekday: str = ""
    hours: str | None = None


class ScheduleBody(BaseModel):
    project_slug: str = ""
    subproject_slug: str = ""
    task_slug: str = ""
    time_code: str = ""
    hours: str | None = None
    days: list[ScheduleDayBody] | None = None


class DraftAcceptBody(BaseModel):
    key: str
    date: str
    project_slug: str | None = None
    subproject_slug: str | None = None
    task_slug: str | None = None
    time_code: str | None = None
    hours: str | None = None
    note: str | None = None


class DraftDropBody(BaseModel):
    key: str
    date: str


class FillBody(BaseModel):
    start: str | None = None
    end: str | None = None
    year: int | None = None


class CodeBody(BaseModel):
    name: str
    slug: str = ""
    kind: str = "work"
    multiplier: str = "1"
    billable: bool = True
    requires_project: bool = True
    color: str = ""
    active: bool = True
    sort_order: int | None = None
    name_is_custom: bool = False
    budget_hours: str | None = None
    budget_period: str | None = None


class RateBody(BaseModel):
    scope: str
    project_slug: str = ""
    task_slug: str = ""
    bill_rate: str = ""
    cost_rate: str = ""
    currency: str = ""


class WeekBody(BaseModel):
    date: str | None = None


class ClientReportBody(BaseModel):
    client: str
    start: str
    end: str
    # Bill amounts are left out unless asked for; cost never appears.
    include_amounts: bool = False
    # Hours an earlier sent report carried are left out unless asked for.
    include_reported: bool = False
    # The document's language (en, sv, de, ...): a client may read another language.
    language: str = "en"


class ClientReportSendBody(BaseModel):
    account: str = "default"
    to: str
    cc: str = ""
    subject: str
    body: str


class WeekReviewBody(BaseModel):
    date: str | None = None
    # Approve: optional note. Reject: what needs to change (required).
    comment: str = ""


class WeekReopenBody(BaseModel):
    date: str | None = None
    # Required when the week is approved.
    reason: str = ""


class RangeBody(BaseModel):
    start: str | None = None
    end: str | None = None


class BudgetBody(BaseModel):
    period: str
    date: str | None = None
    start: str | None = None
    end: str | None = None
    project_slug: str = ""
    hours: str | None = None
    minutes: int | None = None
    note: str = ""
    remove: bool = False


def _svc(request: Request):  # noqa: ANN202
    svc = getattr(request.app.state, "time_service", None)
    if svc is None:
        raise HTTPException(
            status_code=503,
            detail={
                "error": "time_service_unavailable",
                "message": "Time reporting is not available.",
            },
        )
    return svc


def _status(code: str) -> int:
    if code.endswith("_not_found"):
        return 404
    if code in {
        "time_week_locked",
        "time_timer_active",
        "time_code_exists",
        "time_code_in_use",
        "time_code_budget_exceeded",
        "time_draft_accepted",
        # A week in the wrong state for the step asked of it.
        "time_week_not_submitted",
        "time_week_approved",
    }:
        return 409
    if code in {"time_projects_unavailable", "time_tasks_unavailable", "time_calendar_unavailable"}:
        return 503
    return 400


def _fail(exc: TimeError) -> HTTPException:
    return HTTPException(
        status_code=_status(exc.code),
        detail={"error": exc.code, "message": exc.message},
    )


def _entry_kwargs(body: EntryBody) -> dict:
    return {
        "work_date": body.work_date,
        "hours": body.hours,
        "minutes": body.minutes,
        "project_slug": body.project_slug,
        "subproject_slug": body.subproject_slug,
        "task_slug": body.task_slug,
        "time_code": body.time_code,
        "note": body.note,
        "billable": body.billable,
        "bill_rate": body.bill_rate,
        "cost_rate": body.cost_rate,
    }


@router.get("/week")
async def get_week(request: Request, date: str | None = None) -> dict:
    try:
        return await _svc(request).week(date)
    except TimeError as exc:
        raise _fail(exc) from exc


@router.post("/week/lines")
async def pin_week_line(request: Request, body: WeekLineBody) -> dict:
    try:
        return await _svc(request).pin_week_line(
            date=body.date,
            project_slug=body.project_slug,
            subproject_slug=body.subproject_slug,
            task_slug=body.task_slug,
            time_code=body.time_code,
        )
    except TimeError as exc:
        raise _fail(exc) from exc


@router.delete("/week/lines")
async def unpin_week_line(
    request: Request,
    date: str = "",
    project_slug: str = "",
    subproject_slug: str = "",
    task_slug: str = "",
    time_code: str = "",
) -> dict:
    try:
        return await _svc(request).unpin_week_line(
            date=date,
            project_slug=project_slug,
            subproject_slug=subproject_slug,
            task_slug=task_slug,
            time_code=time_code,
        )
    except TimeError as exc:
        raise _fail(exc) from exc


@router.get("/catalog")
async def get_catalog(request: Request) -> dict:
    try:
        return await _svc(request).catalog()
    except TimeError as exc:
        raise _fail(exc) from exc


@router.get("/day-cards")
async def get_day_cards(
    request: Request,
    period: str = "week",
    date: str = "",
    start: str = Query("", alias="from"),
    end: str = Query("", alias="to"),
) -> dict:
    try:
        return await _svc(request).day_cards(
            date=date, period=period, start=start, end=end,
        )
    except TimeError as exc:
        raise _fail(exc) from exc


@router.get("/preview")
async def preview_entry(
    request: Request,
    time_code: str,
    work_date: str | None = None,
    hours: str | None = None,
    minutes: int | None = None,
    project_slug: str = "",
    subproject_slug: str = "",
    task_slug: str = "",
    note: str = "",
    billable: bool | None = None,
    bill_rate: str | None = None,
    cost_rate: str | None = None,
) -> dict:
    try:
        return await _svc(request).preview(
            work_date=work_date, hours=hours, minutes=minutes,
            project_slug=project_slug, subproject_slug=subproject_slug,
            task_slug=task_slug, time_code=time_code, note=note,
            billable=billable, bill_rate=bill_rate, cost_rate=cost_rate,
        )
    except TimeError as exc:
        raise _fail(exc) from exc


def _report_filters(
    client: list[str] = Query(default=[]),
    project: list[str] = Query(default=[]),
    subproject: list[str] = Query(default=[]),
    task: list[str] = Query(default=[]),
    code: list[str] = Query(default=[]),
    kind: list[str] = Query(default=[]),
    status: list[str] = Query(default=[]),
    source: list[str] = Query(default=[]),
    billable: str = "",
    q: str = "",
) -> dict:
    """The report filters, shared by the report, the entry list and the CSV.

    Each list may repeat (``project=a&project=b``) or hold commas. ``_none``
    picks entries with no project (or client, sub-project, task, kind).
    """
    return {
        "client": client, "project": project, "subproject": subproject, "task": task, "code": code,
        "kind": kind, "status": status, "source": source, "billable": billable, "q": q,
    }


@router.get("/report")
async def get_report(
    request: Request,
    start: str = Query(alias="from"),
    end: str = Query(alias="to"),
    group_by: str = "project",
    then_by: str = "",
    bucket: str = "",
    filters: dict = Depends(_report_filters),
) -> dict:
    try:
        return await _svc(request).report(
            start, end, group_by, then_by=then_by, bucket=bucket, filters=filters,
        )
    except TimeError as exc:
        raise _fail(exc) from exc


@router.get("/export.csv")
async def export_csv(
    request: Request,
    start: str = Query(alias="from"),
    end: str = Query(alias="to"),
    filters: dict = Depends(_report_filters),
) -> PlainTextResponse:
    try:
        text = await _svc(request).export_csv(start, end, filters=filters)
    except TimeError as exc:
        raise _fail(exc) from exc
    filename = f"time-{start}-to-{end}.csv"
    return PlainTextResponse(
        text,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/entries")
async def list_entries(
    request: Request,
    start: str | None = None,
    end: str | None = None,
    limit: int = 50,
    offset: int = 0,
    filters: dict = Depends(_report_filters),
) -> dict:
    try:
        return await _svc(request).list_entries(start, end, limit=limit, offset=offset, filters=filters)
    except TimeError as exc:
        raise _fail(exc) from exc


@router.get("/timer")
async def get_timer(request: Request) -> dict:
    return {"timer": await _svc(request).get_timer()}


@router.post("/entries")
async def create_entry(request: Request, body: EntryBody) -> dict:
    try:
        return await _svc(request).log_entry(**_entry_kwargs(body))
    except TimeError as exc:
        raise _fail(exc) from exc


@router.put("/entries/{entry_id}")
async def update_entry(request: Request, entry_id: int, body: EntryBody) -> dict:
    try:
        return await _svc(request).update_entry(entry_id, **_entry_kwargs(body))
    except TimeError as exc:
        raise _fail(exc) from exc


@router.delete("/entries/{entry_id}")
async def delete_entry(request: Request, entry_id: int) -> dict:
    try:
        return await _svc(request).delete_entry(entry_id)
    except TimeError as exc:
        raise _fail(exc) from exc


@router.post("/timer/start")
async def start_timer(request: Request, body: TimerStartBody) -> dict:
    try:
        return await _svc(request).start_timer(
            time_code=body.time_code,
            project_slug=body.project_slug,
            subproject_slug=body.subproject_slug,
            task_slug=body.task_slug,
            note=body.note,
            planned_clock=body.planned_clock,
            planned_duration=body.planned_duration,
            started_clock=body.started_clock,
        )
    except TimeError as exc:
        raise _fail(exc) from exc


@router.put("/timer")
async def set_timer_plan(request: Request, body: TimerPlanBody) -> dict:
    try:
        return await _svc(request).set_timer_plan(
            planned_clock=body.planned_clock,
            planned_duration=body.planned_duration,
            clear=body.clear,
            started_clock=body.started_clock,
        )
    except TimeError as exc:
        raise _fail(exc) from exc


@router.post("/timer/stop")
async def stop_timer(request: Request) -> dict:
    try:
        return await _svc(request).stop_timer()
    except TimeError as exc:
        raise _fail(exc) from exc


@router.post("/timer/stop-later")
async def schedule_timer_stop(request: Request, body: TimerStopLaterBody) -> dict:
    """Stop the timer at ``at``, or at the end of the period it is in."""
    try:
        return await _svc(request).schedule_timer_stop(at=body.at)
    except TimeError as exc:
        raise _fail(exc) from exc


@router.delete("/timer/stop-later")
async def cancel_timer_stop(request: Request) -> dict:
    try:
        return await _svc(request).cancel_timer_stop()
    except TimeError as exc:
        raise _fail(exc) from exc


@router.put("/settings")
async def save_settings(request: Request, body: SettingsBody) -> dict:
    try:
        return await _svc(request).save_settings(
            currency=body.currency,
            week_starts_on=body.week_starts_on,
            default_bill_rate=body.default_bill_rate,
            default_cost_rate=body.default_cost_rate,
            hours_per_day=body.hours_per_day,
            working_weekdays=body.working_weekdays,
            holiday_calendar=body.holiday_calendar,
            timer_focus_minutes=body.timer_focus_minutes,
            timer_break_minutes=body.timer_break_minutes,
            timer_align_clock=body.timer_align_clock,
        )
    except TimeError as exc:
        raise _fail(exc) from exc


@router.post("/codes")
async def create_code(request: Request, body: CodeBody) -> dict:
    try:
        return await _svc(request).create_code(
            name=body.name, slug=body.slug, kind=body.kind, multiplier=body.multiplier,
            billable=body.billable, requires_project=body.requires_project,
            color=body.color, active=body.active, sort_order=body.sort_order,
            budget_hours=body.budget_hours, budget_period=body.budget_period,
        )
    except TimeError as exc:
        raise _fail(exc) from exc


@router.put("/codes/{slug}")
async def update_code(request: Request, slug: str, body: CodeBody) -> dict:
    try:
        return await _svc(request).update_code(
            slug, name=body.name, kind=body.kind, multiplier=body.multiplier,
            billable=body.billable, requires_project=body.requires_project,
            color=body.color, active=body.active, sort_order=body.sort_order,
            name_is_custom=body.name_is_custom,
            budget_hours=body.budget_hours, budget_period=body.budget_period,
        )
    except TimeError as exc:
        raise _fail(exc) from exc


@router.delete("/codes/{slug}")
async def delete_code(request: Request, slug: str) -> dict:
    try:
        return await _svc(request).delete_code(slug)
    except TimeError as exc:
        raise _fail(exc) from exc


@router.put("/rates")
async def save_rate(request: Request, body: RateBody) -> dict:
    try:
        return await _svc(request).save_rate(
            scope=body.scope, project_slug=body.project_slug, task_slug=body.task_slug,
            bill_rate=body.bill_rate, cost_rate=body.cost_rate, currency=body.currency,
        )
    except TimeError as exc:
        raise _fail(exc) from exc


@router.delete("/rates/{rate_id}")
async def delete_rate(request: Request, rate_id: int) -> dict:
    try:
        return await _svc(request).delete_rate(rate_id)
    except TimeError as exc:
        raise _fail(exc) from exc


@router.get("/schedule")
async def get_schedule(request: Request) -> dict:
    try:
        return await _svc(request).get_schedule()
    except TimeError as exc:
        raise _fail(exc) from exc


@router.put("/schedule")
async def save_schedule(request: Request, body: ScheduleBody) -> dict:
    try:
        return await _svc(request).save_schedule(
            project_slug=body.project_slug,
            subproject_slug=body.subproject_slug,
            task_slug=body.task_slug,
            time_code=body.time_code,
            hours=body.hours,
            days=None if body.days is None else [
                {"weekday": item.weekday, "hours": item.hours} for item in body.days
            ],
        )
    except TimeError as exc:
        raise _fail(exc) from exc


@router.get("/calendar-drafts")
async def calendar_drafts(request: Request, start: str = "", end: str = "") -> dict:
    try:
        return await _svc(request).calendar_drafts(start=start, end=end)
    except TimeError as exc:
        raise _fail(exc) from exc


@router.post("/calendar-drafts/accept")
async def accept_calendar_draft(request: Request, body: DraftAcceptBody) -> dict:
    try:
        return await _svc(request).accept_calendar_draft(
            key=body.key,
            date=body.date,
            project_slug=body.project_slug,
            subproject_slug=body.subproject_slug,
            task_slug=body.task_slug,
            time_code=body.time_code,
            hours=body.hours,
            note=body.note,
        )
    except TimeError as exc:
        raise _fail(exc) from exc


@router.post("/calendar-drafts/drop")
async def drop_calendar_draft(request: Request, body: DraftDropBody) -> dict:
    try:
        return await _svc(request).drop_calendar_draft(key=body.key, date=body.date)
    except TimeError as exc:
        raise _fail(exc) from exc


@router.post("/fill")
async def fill_time(request: Request, body: FillBody) -> dict:
    try:
        return await _svc(request).fill(start=body.start, end=body.end, year=body.year)
    except TimeError as exc:
        raise _fail(exc) from exc


@router.post("/weeks/copy")
async def copy_week(request: Request, body: WeekBody) -> dict:
    try:
        if not body.date:
            raise TimeError("time_date_invalid", "Name the week to copy into.")
        return await _svc(request).copy_previous_week(body.date)
    except TimeError as exc:
        raise _fail(exc) from exc


@router.post("/weeks/submit")
async def submit_week(request: Request, body: WeekBody) -> dict:
    try:
        return await _svc(request).submit_week(body.date)
    except TimeError as exc:
        raise _fail(exc) from exc


@router.post("/weeks/reopen")
async def reopen_week(request: Request, body: WeekReopenBody) -> dict:
    try:
        return await _svc(request).reopen_week(body.date, reason=body.reason)
    except TimeError as exc:
        raise _fail(exc) from exc


@router.post("/weeks/approve")
async def approve_week(request: Request, body: WeekReviewBody) -> dict:
    """Approve a submitted week: its hours lock and a client report may include them."""
    try:
        return await _svc(request).approve_week(body.date, comment=body.comment)
    except TimeError as exc:
        raise _fail(exc) from exc


@router.post("/weeks/reject")
async def reject_week(request: Request, body: WeekReviewBody) -> dict:
    """Send a submitted week back with a comment; its hours open for editing again."""
    try:
        return await _svc(request).reject_week(body.date, comment=body.comment)
    except TimeError as exc:
        raise _fail(exc) from exc


@router.post("/client-reports")
async def create_client_report(request: Request, body: ClientReportBody) -> dict:
    """Build a client's report for a period as PDF and CSV in a project's output folder.

    Only approved hours are in it. The files go to the output folder of the
    client's project with the most hours in the report, where an email may
    attach them. The HTML comes back for the preview.
    """
    import uuid

    from agntspace.artifacts import MAX_HTML_BYTES, render_html_pdf
    from agntspace.text.slug import ascii_slug
    from agntspace.time_reporting import client_report

    svc = _svc(request)
    try:
        document = await svc.prepare_client_report(
            body.client, body.start, body.end,
            include_amounts=body.include_amounts, include_reported=body.include_reported,
        )
    except TimeError as exc:
        raise _fail(exc) from exc
    language = (body.language or "en").strip() or "en"
    page = client_report.render_html(document, language)
    if len(page.encode("utf-8")) > MAX_HTML_BYTES:
        raise _fail(TimeError(
            "time_client_report_too_large",
            "This report is too long for one PDF. Choose a shorter period.",
        ))
    try:
        pdf = await render_html_pdf(page)
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail={"error": "time_pdf_failed", "message": str(exc)}) from exc
    writer = request.app.state.vault_writer
    report_id = uuid.uuid4().hex[:12]
    stem = f"time-report-{ascii_slug(document['client']['slug'], max_len=60)}-{document['start']}-{document['end']}-{report_id[:6]}"
    folder = f"projects/{document['file_project']}/output"
    await writer.awrite_bytes(f"{folder}/{stem}.pdf", pdf, contract_action="write_vault")
    await writer.awrite_bytes(
        f"{folder}/{stem}.csv", client_report.render_csv(document, language).encode("utf-8"),
        contract_action="write_vault",
    )
    record = await svc.save_client_report(
        report_id, document, language=language, pdf_file=f"{stem}.pdf", csv_file=f"{stem}.csv",
    )
    return {
        "report": record,
        "projects": document["projects"],
        "excluded": document["excluded"],
        "html": page,
    }


@router.get("/client-reports")
async def list_client_reports(
    request: Request,
    client: str = Query(default=""),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
) -> dict:
    """Client reports, newest first: {items, total, has_more}."""
    return await _svc(request).list_client_reports(client, limit=limit, offset=offset)


@router.get("/client-reports/{report_id}")
async def get_client_report(request: Request, report_id: str) -> dict:
    try:
        return await _svc(request).get_client_report(report_id)
    except TimeError as exc:
        raise _fail(exc) from exc


@router.post("/client-reports/{report_id}/send")
async def send_client_report(request: Request, report_id: str, body: ClientReportSendBody) -> dict:
    """Email the report's PDF and CSV, then mark its hours as reported.

    The email goes through the email route itself: the same contract check
    (428 until the owner confirms, then ``X-Contract-Confirmed: true``), the
    same mailbox resolution and the same attachment rules.
    """
    from agntspace.api.routes.email import EmailAttachmentRef, EmailSendRequest
    from agntspace.api.routes.email import send_email as send_mail

    svc = _svc(request)
    try:
        report = await svc.get_client_report(report_id)
    except TimeError as exc:
        raise _fail(exc) from exc
    sent = await send_mail(
        request,
        EmailSendRequest(
            to=body.to,
            cc=body.cc,
            subject=body.subject,
            body=body.body,
            attachments=[
                EmailAttachmentRef(project=report["file_project"], path=report["pdf_file"], area="output"),
                EmailAttachmentRef(project=report["file_project"], path=report["csv_file"], area="output"),
            ],
        ),
        account=body.account or "default",
    )
    updated = await svc.mark_client_report_sent(
        report_id, account=str(sent.get("account") or ""), to=str(sent.get("to") or body.to),
        cc=str(sent.get("cc") or ""), message_id=str(sent.get("message_id") or ""),
    )
    return {"report": updated, "email": sent}


@router.get("/weeks")
async def list_weeks(
    request: Request,
    status: str = Query(default="", description="submitted, approved, rejected; comma-separated"),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
) -> dict:
    """Weeks in review, newest first: {items, total, has_more}."""
    try:
        return await _svc(request).list_weeks(status, limit=limit, offset=offset)
    except TimeError as exc:
        raise _fail(exc) from exc


@router.get("/year-balance")
async def year_balance(request: Request, year: int | None = None) -> dict:
    try:
        return await _svc(request).year_balance(year)
    except TimeError as exc:
        raise _fail(exc) from exc


@router.get("/holidays")
async def list_holidays(request: Request, year: int | None = None) -> dict:
    try:
        return await _svc(request).list_holidays(year)
    except TimeError as exc:
        raise _fail(exc) from exc


@router.post("/holidays")
async def save_holiday(request: Request, body: HolidayBody) -> dict:
    try:
        return await _svc(request).save_holiday(date=body.date, name=body.name, hours=body.hours)
    except TimeError as exc:
        raise _fail(exc) from exc


@router.delete("/holidays/{holiday_date}")
async def delete_holiday(request: Request, holiday_date: str) -> dict:
    try:
        return await _svc(request).delete_holiday(holiday_date)
    except TimeError as exc:
        raise _fail(exc) from exc


@router.get("/code-budgets")
async def list_code_budgets(request: Request, date: str | None = None) -> dict:
    try:
        return await _svc(request).list_code_budgets(date)
    except TimeError as exc:
        raise _fail(exc) from exc


@router.get("/budgets")
async def list_budgets(
    request: Request,
    start: str | None = Query(None, alias="from"),
    end: str | None = Query(None, alias="to"),
) -> dict:
    try:
        return await _svc(request).list_budgets(start, end)
    except TimeError as exc:
        raise _fail(exc) from exc


@router.put("/budgets")
async def save_budget(request: Request, body: BudgetBody) -> dict:
    try:
        service = _svc(request)
        if body.remove:
            if body.hours or body.minutes is not None:
                raise TimeError(
                    "time_budget_both",
                    "Pass hours to set a budget, or remove to delete it, not both.",
                )
            return await service.remove_budget(
                period=body.period, date=body.date, start=body.start, end=body.end,
                project_slug=body.project_slug,
            )
        return await service.save_budget(
            period=body.period, date=body.date, start=body.start, end=body.end,
            project_slug=body.project_slug, hours=body.hours, minutes=body.minutes,
            note=body.note,
        )
    except TimeError as exc:
        raise _fail(exc) from exc


@router.delete("/budgets/{budget_id}")
async def delete_budget(request: Request, budget_id: int) -> dict:
    try:
        return await _svc(request).delete_budget(budget_id)
    except TimeError as exc:
        raise _fail(exc) from exc


@router.post("/recalculate")
async def recalculate(request: Request, body: RangeBody) -> dict:
    try:
        return await _svc(request).recalculate_drafts(body.start, body.end)
    except TimeError as exc:
        raise _fail(exc) from exc
