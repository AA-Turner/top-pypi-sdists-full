"""A time report for one client and one period: the document, its HTML and its CSV.

Pure functions over entries the service already filtered: approved hours on
the client's projects. The document never carries cost rates or cost
amounts; bill amounts appear only when asked for.
"""

from __future__ import annotations

import csv
import html
import io
from decimal import Decimal

from agntspace.infra.i18n import t_in
from agntspace.time_reporting.calc import format_hours, formula_safe


def build_document(
    entries: list[dict],
    *,
    client_slug: str,
    client_title: str,
    start: str,
    end: str,
    include_amounts: bool,
) -> dict:
    """Rows oldest first, totals per project, and the bill amount per currency."""
    rows = sorted(entries, key=lambda e: (e["work_date"], e["project_title"] or e["project_slug"], e["id"]))
    projects: dict[str, dict] = {}
    amounts: dict[str, Decimal] = {}
    minutes = 0
    for entry in rows:
        minutes += int(entry["minutes"])
        key = entry["project_slug"] or ""
        bucket = projects.setdefault(key, {
            "slug": key, "title": entry["project_title"] or key, "minutes": 0, "amounts": {},
        })
        bucket["minutes"] += int(entry["minutes"])
        if include_amounts and entry["billable"] and entry["bill_amount"]:
            value = Decimal(str(entry["bill_amount"]))
            currency = entry["currency"] or ""
            amounts[currency] = amounts.get(currency, Decimal("0")) + value
            bucket["amounts"][currency] = bucket["amounts"].get(currency, Decimal("0")) + value
    ordered = sorted(projects.values(), key=lambda p: (-p["minutes"], p["title"]))
    return {
        "client": {"slug": client_slug, "title": client_title or client_slug},
        "start": start,
        "end": end,
        "include_amounts": include_amounts,
        "rows": [
            {
                "id": entry["id"],
                "date": entry["work_date"],
                "project": entry["project_title"] or entry["project_slug"],
                "subproject": entry["subproject_title"] or entry["subproject_slug"],
                "task": entry["task_title"] or entry["task_slug"],
                "minutes": int(entry["minutes"]),
                "hours": format_hours(int(entry["minutes"])),
                "note": entry["note"] or "",
                "amount": entry["bill_amount"] if include_amounts and entry["billable"] else "",
                "currency": entry["currency"] if include_amounts and entry["billable"] else "",
            }
            for entry in rows
        ],
        "projects": [
            {
                "slug": p["slug"],
                "title": p["title"],
                "minutes": p["minutes"],
                "hours": format_hours(p["minutes"]),
                "amounts": {cur: f"{val:.2f}" for cur, val in sorted(p["amounts"].items())},
            }
            for p in ordered
        ],
        "minutes": minutes,
        "hours": format_hours(minutes),
        "amounts": {cur: f"{val:.2f}" for cur, val in sorted(amounts.items())},
        "entry_ids": [entry["id"] for entry in rows],
    }


def _task_label(row: dict) -> str:
    return " / ".join(part for part in (row["subproject"], row["task"]) if part)


def _amount_text(amounts: dict[str, str]) -> str:
    return ", ".join(f"{value} {currency}".strip() for currency, value in amounts.items())


_STYLE = """
body { font-family: "Segoe UI", system-ui, -apple-system, sans-serif; color: #1f2933; font-size: 11pt; }
h1 { font-size: 18pt; margin: 0 0 4pt; }
.meta { color: #52606d; margin: 0 0 18pt; }
h2 { font-size: 12pt; margin: 18pt 0 6pt; }
table { width: 100%; border-collapse: collapse; }
th, td { padding: 5pt 6pt; border-bottom: 1px solid #d9e2ec; text-align: left; vertical-align: top; }
th { color: #52606d; font-weight: 600; font-size: 9.5pt; }
td.num, th.num { text-align: right; font-variant-numeric: tabular-nums; white-space: nowrap; }
tfoot td { font-weight: 600; border-bottom: 0; }
.note { color: #52606d; }
"""


def render_html(document: dict, language: str) -> str:
    """A printable page in the document's language. Every value is escaped."""
    def tr(key: str, **kwargs: str) -> str:
        return html.escape(t_in(language, f"timeReport.{key}", **kwargs))

    def esc(value: object) -> str:
        return html.escape(str(value))

    amounts = document["include_amounts"]
    period = f"{document['start']} – {document['end']}"
    parts = [
        "<!DOCTYPE html>",
        f'<html lang="{esc(language)}"><head><meta charset="utf-8">',
        f"<title>{tr('title')} · {esc(document['client']['title'])}</title>",
        f"<style>{_STYLE}</style></head><body>",
        f"<h1>{tr('title')}</h1>",
        f'<p class="meta">{tr("client")}: {esc(document["client"]["title"])} · {tr("period")}: {esc(period)}</p>',
        f"<h2>{tr('summary')}</h2>",
        "<table><thead><tr>",
        f"<th>{tr('project')}</th><th class=\"num\">{tr('hours')}</th>",
        f"<th class=\"num\">{tr('amount')}</th>" if amounts else "",
        "</tr></thead><tbody>",
    ]
    for project in document["projects"]:
        parts.append(
            f"<tr><td>{esc(project['title'])}</td><td class=\"num\">{esc(project['hours'])}</td>"
            + (f"<td class=\"num\">{esc(_amount_text(project['amounts']))}</td>" if amounts else "")
            + "</tr>"
        )
    parts.append(
        f"</tbody><tfoot><tr><td>{tr('total')}</td><td class=\"num\">{esc(document['hours'])}</td>"
        + (f"<td class=\"num\">{esc(_amount_text(document['amounts']))}</td>" if amounts else "")
        + "</tr></tfoot></table>"
    )
    parts += [
        f"<h2>{tr('details')}</h2>",
        "<table><thead><tr>",
        f"<th>{tr('date')}</th><th>{tr('project')}</th><th>{tr('task')}</th><th>{tr('note')}</th>",
        f"<th class=\"num\">{tr('hours')}</th>",
        f"<th class=\"num\">{tr('amount')}</th>" if amounts else "",
        "</tr></thead><tbody>",
    ]
    for row in document["rows"]:
        amount = f"{row['amount']} {row['currency']}".strip() if row["amount"] else ""
        parts.append(
            f"<tr><td class=\"num\">{esc(row['date'])}</td><td>{esc(row['project'])}</td>"
            f"<td>{esc(_task_label(row))}</td><td class=\"note\">{esc(row['note'])}</td>"
            f"<td class=\"num\">{esc(row['hours'])}</td>"
            + (f"<td class=\"num\">{esc(amount)}</td>" if amounts else "")
            + "</tr>"
        )
    parts.append("</tbody></table></body></html>")
    return "".join(parts)


def render_csv(document: dict, language: str) -> str:
    """The detail rows; headers in the document's language. No cost columns."""
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    keys = ["date", "project", "subproject", "task", "hours", "note"]
    if document["include_amounts"]:
        keys += ["amount", "currency"]
    writer.writerow([t_in(language, f"timeReport.{key}") for key in keys])
    for row in document["rows"]:
        line = [
            row["date"], formula_safe(row["project"]), formula_safe(row["subproject"]),
            formula_safe(row["task"]), row["hours"], formula_safe(row["note"]),
        ]
        if document["include_amounts"]:
            line += [row["amount"], row["currency"]]
        writer.writerow(line)
    return buffer.getvalue()
