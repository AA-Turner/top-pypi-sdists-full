from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

import rich_click as click
from flyte.cli import _common as common
from rich.table import Table

if TYPE_CHECKING:
    from flyteplugins.union.remote import Org, OrgLimitRow

# Markers for the rows whose value is not simply the tier default.
_STATUS_LABELS = {"lifted": "(lifted)", "enterprise": "(enterprise)"}
_MARKERS = {
    "lifted": f"[yellow]{_STATUS_LABELS['lifted']}[/yellow]",
    "enterprise": f"[magenta]{_STATUS_LABELS['enterprise']}[/magenta]",
}


@click.command("org")
@click.option(
    "--limit",
    "names",
    multiple=True,
    metavar="NAME",
    help="Only show this limit or entitlement (e.g. max_concurrent_actions). Repeatable.",
)
@click.pass_obj
def get_org(cfg: common.CLIConfig, names: tuple[str, ...]):
    """Show the org's limits and entitlements.

    Every limit and entitlement, with the value the org runs with, its tier
    default, and a marker where they differ: (lifted) for a per-org override,
    (enterprise) for one gated to the Enterprise tier. A limit of 0 is unlimited.

    Examples:

        $ flyte --org acme-prod get org

        $ flyte --org acme-prod -of json get org

        $ flyte --org acme-prod get org --limit max_concurrent_actions
    """
    from flyteplugins.union.remote import Org

    cfg.init(project="", domain="")
    console = common.get_console()

    try:
        org = Org.get()
    except Exception as e:
        raise click.ClickException(f"Unable to get org: {e}") from e

    limits, entitlements = org.limit_rows(), org.entitlement_rows()
    if names:
        known = {r.name for r in limits} | {r.name for r in entitlements}
        unknown = [n for n in names if n not in known]
        if unknown:
            raise click.ClickException(
                f"Unknown limit or entitlement: {', '.join(unknown)}. Known: {', '.join(sorted(known))}"
            )
        limits = [r for r in limits if r.name in names]
        entitlements = [r for r in entitlements if r.name in names]

    if cfg.output_format in ("json", "json-raw"):
        view = _OrgLimitsView(org, limits, entitlements, include_triggers=not names)
        common.print_output(common.format(f"Org {org.name}", [view], cfg.output_format), cfg.output_format)
        return

    for renderable in render_org(org, limits, entitlements, cfg.output_format, include_triggers=not names):
        console.print(renderable)


# ---------------------------------------------------------------------------
# Rendering
# ---------------------------------------------------------------------------


def render_org(
    org: Org,
    limits: list[OrgLimitRow],
    entitlements: list[OrgLimitRow],
    output_format: common.OutputFormat = "table",
    *,
    include_triggers: bool = True,
) -> list[Any]:
    """The header line, the limits and entitlements tables, and the enterprise triggers line."""
    out: list[Any] = [_header(org)]
    if limits:
        out.append(_table("Limits", [_Row("limit", r) for r in limits], output_format))
    if entitlements:
        out.append(_table("Entitlements", [_Row("entitlement", r) for r in entitlements], output_format))
    if include_triggers:
        triggers = ", ".join(org.enterprise_triggers) or "none"
        out.append(f"[bold]ENTERPRISE TRIGGERS:[/bold] {triggers}")
    return out


def _table(title: str, rows: list[_Row], output_format: common.OutputFormat) -> Any:
    """``common.format``, with the name and status columns kept on one line.

    On a narrow terminal rich otherwise splits long names such as
    ``private_control_plane_endpoint`` across lines; the value columns wrap instead.
    """
    table = common.format(title, rows, output_format)
    if isinstance(table, Table) and rows:
        name, status = table.columns[0], table.columns[-1]
        name.no_wrap = status.no_wrap = True
        name.min_width = max(len(r.row.name) for r in rows)
        status.min_width = max(len(_STATUS_LABELS.get(r.row.status or "", "")) for r in rows) or None
    return table


def _header(org: Org) -> str:
    details = f"plan: {org.plan_tier}, tier defaults: {org.tier_defaults_version or 'unknown'}"
    return f"[bold]ORG:[/bold] [cyan]{org.name}[/cyan] ({details})"


def format_value(value: Any, *, is_limit: bool) -> str:
    """A limit or entitlement value as the table shows it.

    None (unset, or no tier defaults) is "-"; a limit of 0 is "unlimited"; a bool is
    "true"/"false"; a list (allowed_clouds) is comma-joined.
    """
    if value is None:
        return "-"
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, list):
        return ", ".join(value)
    if is_limit and value == 0:
        return "unlimited"
    return str(value)


@dataclass
class _Row:
    """One table row, via ``__rich_repr__`` so ``common.format`` lays it out like the other get commands."""

    kind: str  # "limit" or "entitlement": the first column's header
    row: OrgLimitRow

    def __rich_repr__(self):
        is_limit = self.kind == "limit"
        yield self.kind, self.row.name
        yield "value", format_value(self.row.value, is_limit=is_limit)
        yield "tier default", format_value(self.row.tier_default, is_limit=is_limit)
        yield "status", _MARKERS.get(self.row.status or "", "")


def _row_dict(row: OrgLimitRow) -> dict[str, Any]:
    return {"name": row.name, "value": row.value, "tier_default": row.tier_default, "status": row.status}


@dataclass
class _OrgLimitsView:
    """The JSON form: raw values (0 still means unlimited), null where the table shows "-"."""

    org: Org
    limits: list[OrgLimitRow]
    entitlements: list[OrgLimitRow]
    include_triggers: bool = True

    def to_dict(self) -> dict[str, Any]:
        d: dict[str, Any] = {
            "name": self.org.name,
            "plan_tier": self.org.plan_tier,
            "tier_defaults_version": self.org.tier_defaults_version,
            "limits": [_row_dict(r) for r in self.limits],
            "entitlements": [_row_dict(r) for r in self.entitlements],
        }
        if self.include_triggers:
            d["enterprise_triggers"] = self.org.enterprise_triggers
        return d
