"""Verify a Jira project matches the methodology-framework's canonical shape.

CLI entry point: ``python -m methodology_framework bootstrap-jira``

Two operating modes:
  --verify            Query Jira and report spec-compliance gaps (read-only).
  --export <path>     Emit an importable config bundle at <path>; no API calls.

v0.2.0 removed ``--apply`` and ``--dry-run``.  The CLI is now a spec verifier,
not a provisioner.  Operators apply gaps via the Jira UI; the CLI checks
compliance.  Any breaking change to the JSON output schema requires a MAJOR
version bump.
"""

from __future__ import annotations

import argparse
import importlib.resources
import json
import logging
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping, TypedDict

import requests
import yaml

from methodology_framework.jira_auth import (
    JiraAuthConfig,
    _safe_base_host_path,
    resolve_jira_auth_config,
)

try:
    import colorama

    _HAS_COLORAMA = True
except ImportError:
    _HAS_COLORAMA = False

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Exit codes (stable contract — CI scripts depend on these)
# ---------------------------------------------------------------------------

EXIT_OK = 0
EXIT_MISSING = 1
EXIT_UNVERIFIABLE = 2
EXIT_ERROR = 3

# ---------------------------------------------------------------------------
# Custom-field type mapping: shorthand → Jira fully-qualified identifiers
# ---------------------------------------------------------------------------

_VALID_STATUS_CATEGORIES = frozenset({"TODO", "IN_PROGRESS", "DONE"})

_FIELD_TYPE_MAP: dict[str, tuple[str, str]] = {
    "text": (
        "com.atlassian.jira.plugin.system.customfieldtypes:textfield",
        "com.atlassian.jira.plugin.system.customfieldtypes:textsearcher",
    ),
    "string": (
        "com.atlassian.jira.plugin.system.customfieldtypes:textfield",
        "com.atlassian.jira.plugin.system.customfieldtypes:textsearcher",
    ),
    "multi-value": (
        "com.atlassian.jira.plugin.system.customfieldtypes:labels",
        "com.atlassian.jira.plugin.system.customfieldtypes:labelsearcher",
    ),
    "numeric": (
        "com.atlassian.jira.plugin.system.customfieldtypes:float",
        "com.atlassian.jira.plugin.system.customfieldtypes:exactnumber",
    ),
}


def resolve_field_type(raw_type: str | None) -> tuple[str, str | None]:
    """Map a shorthand type to (FQ type, FQ searcherKey).

    Returns (fq_type, searcher_key).  If *raw_type* is already a FQ
    identifier (contains ``:``) or is ``None``, it is passed through unchanged
    with ``searcher_key=None``.

    Raises ``SystemExit`` for unrecognized shorthands.
    """
    if raw_type is None:
        return ("", None)
    if ":" in raw_type:
        return (raw_type, None)
    if raw_type in _FIELD_TYPE_MAP:
        return _FIELD_TYPE_MAP[raw_type]
    supported = ", ".join(sorted(_FIELD_TYPE_MAP.keys()))
    print(
        f"ERROR: Unrecognized custom-field type '{raw_type}'. "
        f"Supported shorthand types: {supported}. "
        "Use a fully-qualified Jira type identifier (containing ':') for other types.",
        file=sys.stderr,
    )
    raise SystemExit(1)


# ---------------------------------------------------------------------------
# Shape-def loading
# ---------------------------------------------------------------------------

_SHAPE_FILES = ("workflow.yaml", "custom_fields.yaml", "automation_rules.yaml")


def _load_shape_file(name: str) -> dict[str, Any]:
    """Load a YAML shape-def from package data and return as a dict."""
    ref = importlib.resources.files("methodology_framework") / "jira_shapes" / name
    text = ref.read_text(encoding="utf-8")
    data: dict[str, Any] = yaml.safe_load(text)
    return data


def load_all_shapes() -> dict[str, dict[str, Any]]:
    """Load all three shape-def files and return keyed by stem name."""
    result: dict[str, dict[str, Any]] = {}
    for name in _SHAPE_FILES:
        stem = name.removesuffix(".yaml")
        result[stem] = _load_shape_file(name)
    return result


# ---------------------------------------------------------------------------
# {{PROJECT_KEY}} substitution
# ---------------------------------------------------------------------------

_PLACEHOLDER_RE = re.compile(r"\{\{PROJECT_KEY\}\}")


def substitute_project_key(
    shapes: dict[str, dict[str, Any]], project_key: str
) -> dict[str, dict[str, Any]]:
    """Deep-substitute ``{{PROJECT_KEY}}`` with *project_key* in all shapes."""

    def _walk(obj: Any) -> Any:
        if isinstance(obj, str):
            return _PLACEHOLDER_RE.sub(project_key, obj)
        if isinstance(obj, dict):
            return {k: _walk(v) for k, v in obj.items()}
        if isinstance(obj, list):
            return [_walk(item) for item in obj]
        return obj

    substituted: dict[str, dict[str, Any]] = {}
    for key, val in shapes.items():
        walked = _walk(val)
        assert isinstance(walked, dict)
        substituted[key] = walked
    return substituted


# ---------------------------------------------------------------------------
# Gap-report item type
# ---------------------------------------------------------------------------


class GapItem(TypedDict):
    resource_type: str
    name: str
    result: str  # "ok" | "missing" | "unverifiable"
    details: str | None


def _gap(resource_type: str, name: str, result: str, details: str | None = None) -> GapItem:
    return GapItem(resource_type=resource_type, name=name, result=result, details=details)


# ---------------------------------------------------------------------------
# JiraClient — read-only wrapper for Jira Cloud REST API v3
# ---------------------------------------------------------------------------


class JiraClient:
    """Read-only Jira Cloud client for verify operations.

    Constructed from the :class:`JiraAuthConfig` resolved by
    :func:`methodology_framework.jira_auth.resolve_jira_auth_config`, i.e. OAuth
    client credentials against the ``JIRA_CLOUD_ID`` tenant — the only supported
    Jira auth path.
    """

    def __init__(self, auth_config: JiraAuthConfig) -> None:
        self._base = f"{auth_config.base_url.rstrip('/')}/rest/api/3"
        self._session = requests.Session()
        self._session.headers.update(
            {
                "Content-Type": "application/json",
                "Accept": "application/json",
                "Authorization": f"Bearer {auth_config.oauth_access_token}",
            }
        )
        self._project_id_cache: dict[str, str] = {}

    def _resolve_project_id(self, project_key: str) -> str:
        """GET /rest/api/3/project/{key} and return the numeric project ID."""
        cached = self._project_id_cache.get(project_key)
        if cached is not None:
            return cached
        resp = self._session.get(f"{self._base}/project/{project_key}")
        if resp.status_code == 404:
            print(
                f"ERROR: Project '{project_key}' not found at "
                f"{self._base.split('/rest')[0]}. "
                "Confirm project key and that the OAuth app's Jira account has access.",
                file=sys.stderr,
            )
            raise SystemExit(1)
        resp.raise_for_status()
        project_id: str = str(resp.json()["id"])
        self._project_id_cache[project_key] = project_id
        return project_id

    def check_connectivity(self) -> None:
        """Validate reachability.

        OAuth client credentials have no user context — the gateway answers
        ``/myself`` with ``401 scope does not match`` even when the app can read
        projects — so reachability is probed via ``/serverInfo``.
        """
        path, label, field = "/serverInfo", "Connected to %s", "baseUrl"
        resp = self._session.get(f"{self._base}{path}")
        if resp.status_code in (401, 403):
            raise requests.HTTPError(
                f"{resp.status_code} {resp.reason} for url: {resp.url} "
                f"({self._auth_failure_guidance()})",
                response=resp,
            )
        resp.raise_for_status()
        logger.info(label, resp.json().get(field, "unknown"))

    def _auth_failure_guidance(self) -> str:
        """Return 401/403 remediation advice for OAuth client-credentials auth."""
        return (
            "check that JIRA_OAUTH_CLIENT_ID and JIRA_OAUTH_CLIENT_SECRET are valid "
            "and that the app's Jira account has read access to this project; "
            "JIRA_CLOUD_ID must name the tenant those credentials were issued for"
        )

    def get_statuses(self, project_key: str) -> list[dict[str, Any]]:
        """Return the current statuses for *project_key*."""
        resp = self._session.get(f"{self._base}/project/{project_key}/statuses")
        resp.raise_for_status()
        raw: list[dict[str, Any]] = resp.json()
        statuses: list[dict[str, Any]] = []
        for issue_type in raw:
            for s in issue_type.get("statuses", []):
                if not any(existing["id"] == s["id"] for existing in statuses):
                    statuses.append(s)
        return statuses

    def get_fields(self) -> list[dict[str, Any]]:
        """Return all fields (system + custom)."""
        resp = self._session.get(f"{self._base}/field")
        resp.raise_for_status()
        result: list[dict[str, Any]] = resp.json()
        return result

    def get_automation_rules(self, project_key: str) -> list[dict[str, Any]] | None:
        """Return automation rules for *project_key*, or None if API unavailable."""
        resp = self._session.get(f"{self._base}/project/{project_key}/automation/rule")
        if resp.status_code in (401, 403, 404):
            return None
        resp.raise_for_status()
        result: list[dict[str, Any]] = resp.json()
        return result


# Keep backward-compat alias so existing VCR integration tests can import it
JiraAdminClient = JiraClient


# ---------------------------------------------------------------------------
# Verify methods — one per resource type
# ---------------------------------------------------------------------------


def verify_statuses(
    client: JiraClient,
    project_key: str,
    spec: dict[str, Any],
) -> list[GapItem]:
    """Compare project statuses to spec; return gap items."""
    live_statuses = client.get_statuses(project_key)
    live_names: dict[str, dict[str, Any]] = {}
    for s in live_statuses:
        name_lower = s.get("name", "").lower()
        live_names[name_lower] = s

    items: list[GapItem] = []
    for expected in spec.get("statuses", []):
        name = expected["name"]
        live = live_names.get(name.lower())
        if live is None:
            cat = expected.get("statusCategory", "?")
            items.append(
                _gap(
                    "status",
                    name,
                    "missing",
                    f"Not present in {project_key} workflow; expected statusCategory: {cat}",
                )
            )
        else:
            live_cat_raw = live.get("statusCategory")
            if isinstance(live_cat_raw, dict):
                live_cat = live_cat_raw.get("key", "")
            else:
                live_cat = str(live_cat_raw) if live_cat_raw else ""
            expected_cat = expected.get("statusCategory", "")

            cat_map = {"new": "TODO", "indeterminate": "IN_PROGRESS", "done": "DONE"}
            normalized_live = cat_map.get(live_cat.lower(), live_cat.upper())

            if not live_cat:
                items.append(
                    _gap(
                        "status",
                        name,
                        "unverifiable",
                        "Name match but cannot verify statusCategory; "
                        "operator must confirm manually",
                    )
                )
            elif normalized_live == expected_cat:
                items.append(_gap("status", name, "ok"))
            else:
                items.append(
                    _gap(
                        "status",
                        name,
                        "unverifiable",
                        f"Name match but statusCategory '{normalized_live}' "
                        f"differs from spec '{expected_cat}'; "
                        f"operator must confirm manually",
                    )
                )
    return items


def verify_custom_fields(
    client: JiraClient,
    project_key: str,
    spec: dict[str, Any],
) -> list[GapItem]:
    """Compare global fields to spec; return gap items."""
    live_fields = client.get_fields()
    live_field_names: dict[str, dict[str, Any]] = {}
    for f in live_fields:
        live_field_names[f.get("name", "").lower()] = f

    items: list[GapItem] = []
    for expected in spec.get("custom_fields", []):
        name = expected["name"]
        live = live_field_names.get(name.lower())
        if live is None:
            items.append(
                _gap(
                    "custom_field",
                    name,
                    "missing",
                    "Operator must create via Settings → Custom fields → Create",
                )
            )
        else:
            items.append(
                _gap(
                    "custom_field",
                    name,
                    "ok",
                    f"Exists globally (id: {live.get('id', '?')})",
                )
            )
    return items


def verify_automation_rules(
    client: JiraClient,
    project_key: str,
    spec: dict[str, Any],
) -> list[GapItem]:
    """Compare automation rules to spec; return gap items."""
    live_rules = client.get_automation_rules(project_key)
    items: list[GapItem] = []
    spec_rules = spec.get("automation_rules", [])

    if live_rules is None:
        for expected in spec_rules:
            name = expected["name"]
            items.append(
                _gap(
                    "automation_rule",
                    name,
                    "unverifiable",
                    "Cannot verify automation rules via API (Jira Cloud tier "
                    "limitation). Operator must inspect manually",
                )
            )
        if spec_rules:
            _write_automation_spec_file(spec_rules)
        return items

    live_rules_by_name = {r.get("name", "").lower(): r for r in live_rules}
    for expected in spec_rules:
        name = expected["name"]
        live = live_rules_by_name.get(name.lower())
        if live is not None:
            items.append(_gap("automation_rule", name, "ok", _stale_condition_detail(live)))
        else:
            items.append(
                _gap(
                    "automation_rule",
                    name,
                    "missing",
                    "Operator must create via automation editor",
                )
            )
    return items


# Condition types an earlier bootstrap provisioned that Jira automation cannot
# evaluate. A live rule still carrying one is told to delete it, never failed.
_RETIRED_CONDITION_TYPES = ("changed_files_outside_path",)


def _stale_condition_detail(live_rule: dict[str, Any]) -> str | None:
    """Return a one-line delete instruction for retired conditions on *live_rule*."""
    conditions = live_rule.get("conditions") or []
    stale = [
        str(c["type"])
        for c in conditions
        if isinstance(c, dict) and c.get("type") in _RETIRED_CONDITION_TYPES
    ]
    if not stale:
        return None
    return (
        f"stale condition {', '.join(stale)} — delete it from the rule; "
        "Jira automation cannot evaluate it"
    )


def _write_automation_spec_file(spec_rules: list[dict[str, Any]]) -> None:
    """Write rule definitions to cwd for operator reference."""
    spec_path = Path.cwd() / "jira-automation-rules-spec.json"
    spec_text = json.dumps(spec_rules, indent=2, ensure_ascii=False)
    spec_path.write_text(spec_text, encoding="utf-8", newline="\n")
    logger.info(
        "Automation rule spec definitions written to %s for operator reference.",
        spec_path,
    )


# ---------------------------------------------------------------------------
# Output formatters
# ---------------------------------------------------------------------------

_MARKER_OK = "✓"
_MARKER_MISSING = "✗"
_MARKER_UNVERIFIABLE = "⚠"


def _marker_for(result: str) -> str:
    if result == "ok":
        return _MARKER_OK
    if result == "missing":
        return _MARKER_MISSING
    return _MARKER_UNVERIFIABLE


def _color_marker(marker: str, use_color: bool) -> str:
    if not use_color or not _HAS_COLORAMA:
        return marker
    if marker == _MARKER_OK:
        return f"{colorama.Fore.GREEN}{marker}{colorama.Style.RESET_ALL}"
    if marker == _MARKER_MISSING:
        return f"{colorama.Fore.RED}{marker}{colorama.Style.RESET_ALL}"
    return f"{colorama.Fore.YELLOW}{marker}{colorama.Style.RESET_ALL}"


def format_text(items: list[GapItem], project_key: str, use_color: bool) -> str:
    """Human-readable text output."""
    lines: list[str] = []
    lines.append(f"=== Methodology Framework — Jira Verify ({project_key}) ===\n")

    for item in items:
        marker = _color_marker(_marker_for(item["result"]), use_color)
        detail_suffix = f"  ({item['details']})" if item["details"] else ""
        lines.append(
            f"{marker} [{item['resource_type']}] {item['name']} — {item['result']}{detail_suffix}"
        )

    summary = _summarize(items)
    lines.append(
        f"\nVerification complete: {summary['total']} items checked, "
        f"{summary['ok']} green, {summary['missing']} gaps, "
        f"{summary['unverifiable']} unverifiable."
    )
    return "\n".join(lines)


def format_json(items: list[GapItem], project_key: str, exit_code: int) -> str:
    """Structured JSON output with stable schema."""
    summary = _summarize(items)
    report: dict[str, Any] = {
        "spec_version": "0.2.0",
        "project_key": project_key,
        "verified_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "items": [dict(i) for i in items],
        "summary": summary,
        "exit_code": exit_code,
    }
    return json.dumps(report, indent=2, ensure_ascii=False)


def format_markdown(items: list[GapItem]) -> str:
    """Markdown table output."""
    lines: list[str] = []
    lines.append("| Resource | Name | Result |")
    lines.append("|----------|------|--------|")
    for item in items:
        marker = _marker_for(item["result"])
        lines.append(f"| {item['resource_type']} | {item['name']} | {marker} {item['result']} |")
    summary = _summarize(items)
    lines.append(
        f"\nVerification complete: {summary['total']} items checked, "
        f"{summary['ok']} green, {summary['missing']} gaps, "
        f"{summary['unverifiable']} unverifiable."
    )
    return "\n".join(lines)


def _summarize(items: list[GapItem]) -> dict[str, int]:
    total = len(items)
    ok = sum(1 for i in items if i["result"] == "ok")
    missing = sum(1 for i in items if i["result"] == "missing")
    unverifiable = sum(1 for i in items if i["result"] == "unverifiable")
    return {"total": total, "ok": ok, "missing": missing, "unverifiable": unverifiable}


def compute_exit_code(items: list[GapItem]) -> int:
    """Map gap-report items to exit code per AC."""
    for item in items:
        if item["result"] == "missing":
            return EXIT_MISSING
    for item in items:
        if item["result"] == "unverifiable":
            return EXIT_UNVERIFIABLE
    return EXIT_OK


# ---------------------------------------------------------------------------
# Mode handlers
# ---------------------------------------------------------------------------


def _handle_verify(
    shapes: dict[str, dict[str, Any]],
    project_key: str,
    auth_config: JiraAuthConfig,
    output_format: str,
) -> int:
    """Verify the Jira project matches the spec. Read-only."""
    client = JiraClient(auth_config)

    logger.info(
        "Validating connectivity to %s (Jira OAuth client credentials) ...",
        _safe_base_host_path(auth_config.base_url),
    )
    try:
        client.check_connectivity()
    except requests.HTTPError as exc:
        logger.error("Connectivity check failed: %s", exc)
        print(f"ERROR: {exc}", file=sys.stderr)
        return EXIT_ERROR

    logger.info("Resolving project ID for '%s' ...", project_key)
    try:
        client._resolve_project_id(project_key)
    except SystemExit:
        return EXIT_ERROR

    logger.info("INFO: --verify only needs read scope; admin scope on the OAuth app is unused.")

    items: list[GapItem] = []
    try:
        items.extend(verify_statuses(client, project_key, shapes.get("workflow", {})))
        items.extend(verify_custom_fields(client, project_key, shapes.get("custom_fields", {})))
        items.extend(
            verify_automation_rules(client, project_key, shapes.get("automation_rules", {}))
        )
    except Exception as exc:
        logger.error("Verification error: %s", exc)
        print(f"ERROR: {exc}", file=sys.stderr)
        return EXIT_ERROR

    exit_code = compute_exit_code(items)

    use_color = sys.stdout.isatty() and _HAS_COLORAMA
    if output_format == "json":
        print(format_json(items, project_key, exit_code))
    elif output_format == "markdown":
        print(format_markdown(items))
    else:
        print(format_text(items, project_key, use_color))

    return exit_code


def _handle_export(shapes: dict[str, dict[str, Any]], export_path: str) -> int:
    """Emit an importable config bundle at *export_path*."""
    bundle = {
        "schema_version": "1.0",
        "description": "Jira project bootstrap bundle generated by methodology-framework.",
        "workflow": shapes.get("workflow", {}),
        "custom_fields": shapes.get("custom_fields", {}),
        "automation_rules": shapes.get("automation_rules", {}),
    }
    with open(export_path, "w", encoding="utf-8", newline="\n") as fh:
        yaml.dump(bundle, fh, default_flow_style=False, sort_keys=False, allow_unicode=True)
    print(export_path)
    return EXIT_OK


# ---------------------------------------------------------------------------
# Auth environment mapping — feeds jira_auth.resolve_jira_auth_config
# ---------------------------------------------------------------------------


def verify_environ(environ: Mapping[str, str], jira_host: str) -> dict[str, str]:
    """Map bootstrap-CLI inputs onto the env-var names the sync resolver expects.

    ``--jira-host`` supplies ``JIRA_BASE_URL`` unless the caller set it explicitly;
    it is diagnostic only, since the OAuth gateway host derives from
    ``JIRA_CLOUD_ID``. Credential validation stays in
    :func:`methodology_framework.jira_auth.resolve_jira_auth_config`.
    """
    mapped = dict(environ)
    mapped["JIRA_BASE_URL"] = environ.get("JIRA_BASE_URL", "").strip() or f"https://{jira_host}"
    return mapped


# ---------------------------------------------------------------------------
# CLI entry point
# ---------------------------------------------------------------------------


def build_parser() -> argparse.ArgumentParser:
    """Construct the argument parser for ``bootstrap-jira``."""
    parser = argparse.ArgumentParser(
        prog="bootstrap-jira",
        description=(
            "Verify a Jira project matches the methodology-framework's canonical shape. "
            "Reports gaps; does NOT provision. Operators apply gaps via Jira UI."
        ),
    )
    parser.add_argument(
        "--project-key",
        required=True,
        help="Jira project key (e.g. METH). Used for {{PROJECT_KEY}} substitution.",
    )
    parser.add_argument(
        "--jira-host",
        required=True,
        help=(
            "Jira Cloud host (e.g. myorg.atlassian.net). No https:// prefix. "
            "Diagnostic only: the OAuth gateway host is derived from JIRA_CLOUD_ID."
        ),
    )

    mode_group = parser.add_mutually_exclusive_group()
    mode_group.add_argument(
        "--verify",
        action="store_true",
        default=False,
        help="Query Jira and report spec-compliance gaps (read-only).",
    )
    mode_group.add_argument(
        "--export",
        metavar="PATH",
        default=None,
        help="Emit an importable config bundle at PATH; no API calls.",
    )

    parser.add_argument(
        "--output",
        choices=["text", "json", "markdown"],
        default="text",
        help="Output format for --verify (default: text).",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    """CLI entry point. Returns exit code."""
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")

    if argv is not None and "--apply" in argv:
        print(
            "ERROR: --apply was removed in v0.2.0. Use --verify to check spec "
            "compliance; apply gaps via Jira UI per the operator-verify-runbook.md.",
            file=sys.stderr,
        )
        return 1

    if argv is not None and "--dry-run" in argv:
        print(
            "ERROR: --dry-run was removed in v0.2.0. Use --verify (inherently "
            "read-only; no dry-run distinction needed).",
            file=sys.stderr,
        )
        return 1

    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        shapes = load_all_shapes()
    except (yaml.YAMLError, FileNotFoundError) as exc:
        logger.error("Failed to load shape definitions: %s", exc)
        return 1

    shapes = substitute_project_key(shapes, args.project_key)

    if args.export is not None:
        return _handle_export(shapes, args.export)

    if args.verify:
        environ = verify_environ(os.environ, args.jira_host)
        try:
            auth_config = resolve_jira_auth_config(environ, dry_run=False)
        except ValueError as exc:
            print(f"ERROR: {exc}", file=sys.stderr)
            return 1
        return _handle_verify(
            shapes,
            project_key=args.project_key,
            auth_config=auth_config,
            output_format=args.output,
        )

    parser.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())
