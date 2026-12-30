"""Runtime Jira shape discovery for sync_stories_to_jira.

Queries Jira REST API at sync startup to build name->ID maps for
custom fields, statuses, transitions, link types, and issue types.
Names are sourced from jira_shapes/*.yaml -- the same canonical spec
the verifier (bootstrap_jira) enforces.

Discovery runs once per sync invocation; the resulting JiraShape is
passed to all call sites for the remainder of the run.
"""

from __future__ import annotations

import importlib.resources
import logging
from dataclasses import dataclass
from typing import Any

import yaml

logger = logging.getLogger(__name__)

_CUSTOM_FIELDS_YAML = "custom_fields.yaml"
_WORKFLOW_YAML = "workflow.yaml"
_MAX_CUSTOM_FIELD_CANDIDATES = 25


def _load_shape(name: str) -> dict[str, Any]:
    """Load a shape YAML from package data."""
    ref = importlib.resources.files("methodology_framework") / "jira_shapes" / name
    text = ref.read_text(encoding="utf-8")
    data: dict[str, Any] = yaml.safe_load(text)
    return data


def _canonical_field_names() -> list[str]:
    """Return ordered list of custom field names from the spec."""
    shape = _load_shape(_CUSTOM_FIELDS_YAML)
    return [f["name"] for f in shape.get("custom_fields", [])]


def _canonical_status_names() -> list[str]:
    """Return ordered list of status names from the spec."""
    shape = _load_shape(_WORKFLOW_YAML)
    return [s["name"] for s in shape.get("statuses", [])]


def _canonical_transition_names() -> set[str]:
    """Return set of transition names from the spec."""
    shape = _load_shape(_WORKFLOW_YAML)
    names: set[str] = set()
    for status in shape.get("statuses", []):
        for transition in status.get("transitions", []):
            names.add(transition["name"])
    return names


FIELD_NAME_STORY_FILE = "Story File"
FIELD_NAME_REQUIREMENT_IDS = "Requirement IDs"
FIELD_NAME_AGENT_ESTIMATE = "Agent Estimate"
# Optional, Jira-owned: company-managed projects name it "Story Points",
# team-managed ones "Story point estimate". First match wins.
STORY_POINTS_FIELD_NAMES: tuple[str, ...] = ("Story Points", "Story point estimate")

STATUS_NAME_TO_DO = "To Do"
STATUS_NAME_READY_FOR_AGENT = "Ready for AI agent"
STATUS_NAME_IN_PROGRESS = "In Progress"
STATUS_NAME_IN_REVIEW = "In Review"
STATUS_NAME_WAITING = "Waiting"
STATUS_NAME_BLOCKED = "Blocked"
STATUS_NAME_DONE = "Done"
STATUS_NAME_WONT_DO = "Won't do"

LINK_TYPE_NAME_BLOCKS = "Blocks"

ISSUE_TYPE_NAME_STORY = "Story"
ISSUE_TYPE_NAME_SUBTASK = "Sub-task"
ISSUE_TYPE_NAME_SUBTASK_ALIASES = ("Subtask",)
ISSUE_TYPE_NAME_EPIC = "Epic"
# Standard Jira issue-type hierarchy: Epic sits one level above the base
# (Story/Task) level, which is level 0; Sub-task is level -1.
ISSUE_TYPE_EPIC_HIERARCHY_LEVEL = 1

PROJECT_STYLE_TEAM_MANAGED = "team-managed"
PROJECT_STYLE_COMPANY_MANAGED = "company-managed"
PROJECT_STYLE_UNKNOWN = "unknown"

PROTECTED_STATUS_NAMES = frozenset(
    {
        STATUS_NAME_DONE,
        STATUS_NAME_WONT_DO,
        STATUS_NAME_BLOCKED,
    }
)


@dataclass(frozen=True)
class JiraShape:
    """Discovered Jira IDs for one project, cached for a sync run."""

    project_key: str
    cf_story_file: str
    cf_requirement_ids: str
    cf_agent_estimate: str
    status_to_do: str
    status_ready_for_agent: str
    status_in_progress: str
    status_in_review: str
    status_waiting: str
    status_blocked: str
    status_done: str
    status_wont_do: str
    transition_to_do: str
    transition_ready_for_agent: str
    transition_in_progress: str
    transition_in_review: str
    transition_blocked: str
    transition_wont_do: str
    transition_waiting: str
    transition_done: str
    link_type_blocks: str
    issue_type_story: str
    issue_type_subtask: str
    project_lead_account_id: str | None = None
    issue_type_epic: str = ""
    project_style: str = PROJECT_STYLE_UNKNOWN
    cf_story_points: str | None = None

    @property
    def protected_statuses(self) -> frozenset[str]:
        """Status IDs that sync must not auto-transition out of."""
        return frozenset({self.status_done, self.status_wont_do, self.status_blocked})

    @property
    def in_flight_statuses(self) -> frozenset[str]:
        """Status IDs owned by the execution side (agent + humans).

        The sync must never transition a ticket out of these: an In Progress
        or In Review story is being executed, and demoting it back to
        Ready-for-AI-agent re-fires the pickup automation (duplicate agent
        session — CTWR-36 incident, 2026-07-21). Distinct from
        ``protected_statuses``, whose semantics are human-only terminal /
        blocked states.
        """
        return frozenset({self.status_in_progress, self.status_in_review})

    @property
    def terminal_statuses(self) -> frozenset[str]:
        """Backward-compatible alias for protected_statuses."""
        return self.protected_statuses


class DiscoveryError(RuntimeError):
    """Raised when a required Jira resource cannot be discovered."""


def _fail(resource_type: str, name: str, project_key: str) -> DiscoveryError:
    return DiscoveryError(
        f"Required {resource_type} '{name}' not found in Jira project {project_key}; "
        f"run 'methodology-framework bootstrap-jira --verify "
        f"--project-key={project_key}' to identify the gap."
    )


def _is_visible_custom_field(field: dict[str, Any]) -> bool:
    field_id = str(field.get("id", ""))
    if field_id.startswith("customfield_"):
        return True

    schema = field.get("schema")
    if isinstance(schema, dict) and (schema.get("custom") or schema.get("customId")):
        return True

    return bool(field.get("custom"))


def _custom_field_candidate_scope(field: dict[str, Any]) -> str:
    scope = field.get("scope")
    if not isinstance(scope, dict):
        return "scope=<none>"

    parts: list[str] = []
    scope_type = scope.get("type")
    if scope_type is not None:
        parts.append(f"scope.type={scope_type}")

    project = scope.get("project")
    if isinstance(project, dict):
        project_key = project.get("key")
        project_id = project.get("id")
        project_name = project.get("name")
        if project_key is not None:
            parts.append(f"project.key={project_key}")
        if project_id is not None:
            parts.append(f"project.id={project_id}")
        if project_name is not None:
            parts.append(f"project.name={project_name}")

    return ", ".join(parts) if parts else "scope=<none>"


def _format_custom_field_candidate(field: dict[str, Any]) -> str:
    name = str(field.get("name", ""))
    field_id = str(field.get("id", "<missing id>"))
    return f"name={name!r}, id={field_id}, {_custom_field_candidate_scope(field)}"


def _format_visible_custom_field_candidates(
    all_fields: list[dict[str, Any]],
    required_field_names: list[str],
) -> str:
    visible_custom_fields = [field for field in all_fields if _is_visible_custom_field(field)]
    required_tokens = {
        token.casefold() for field_name in required_field_names for token in field_name.split()
    }
    matching_candidates = [
        field
        for field in visible_custom_fields
        if any(token in str(field.get("name", "")).casefold() for token in required_tokens)
    ]
    candidates = matching_candidates or visible_custom_fields
    if not candidates:
        return "<none>"

    formatted = [
        _format_custom_field_candidate(field)
        for field in candidates[:_MAX_CUSTOM_FIELD_CANDIDATES]
    ]
    remaining = len(candidates) - len(formatted)
    if remaining > 0:
        formatted.append(f"... and {remaining} more")
    return "; ".join(formatted)


def _fail_custom_field(
    name: str,
    project_key: str,
    story_create_metadata_fields: list[dict[str, Any]],
    all_fields: list[dict[str, Any]],
    required_field_names: list[str],
) -> DiscoveryError:
    create_metadata_candidates = _format_visible_custom_field_candidates(
        story_create_metadata_fields,
        required_field_names,
    )
    field_candidates = _format_visible_custom_field_candidates(all_fields, required_field_names)
    return DiscoveryError(
        f"{_fail('custom field', name, project_key)} "
        f"Visible Story create metadata fields: {create_metadata_candidates}. "
        f"Visible /field candidates: {field_candidates}"
    )


def _try_resolve_project_id(session: Any, base_url: str, project_key: str) -> str | None:
    """Best-effort project-id lookup for scoped field disambiguation.

    Some Jira Cloud contexts can read fields but return 404 for
    /project/{key}. That project lookup must not block story sync when field
    resolution can still be done from field scope keys, global fields, or an
    unambiguous same-name fallback.
    """
    try:
        resp = session.get(f"{base_url}/rest/api/3/project/{project_key}")
        resp.raise_for_status()
        raw_id = resp.json().get("id")
        return str(raw_id) if raw_id is not None else None
    except Exception as exc:  # noqa: BLE001 - best-effort discovery fallback
        logger.warning(
            "Could not resolve Jira project id for %s via /project/%s: %s. "
            "Continuing custom-field discovery with field scope keys, global "
            "fields, and unambiguous same-name fallback.",
            project_key,
            project_key,
            exc,
        )
        return None


def _discover_story_create_metadata_custom_fields(
    session: Any,
    base_url: str,
    project_key: str,
    story_issue_type_id: str | None,
    required_field_names: list[str],
) -> tuple[dict[str, str], list[dict[str, Any]]]:
    if story_issue_type_id is None:
        return {}, []

    try:
        resp = session.get(
            f"{base_url}/rest/api/3/issue/createmeta/"
            f"{project_key}/issuetypes/{story_issue_type_id}"
        )
        resp.raise_for_status()
        create_metadata: dict[str, Any] = resp.json()
    except Exception as exc:  # noqa: BLE001 - fallback to global field discovery
        logger.warning(
            "Could not discover Story create metadata fields for Jira project %s "
            "issue type %s: %s. Falling back to /rest/api/3/field.",
            project_key,
            story_issue_type_id,
            exc,
        )
        return {}, []

    raw_fields = create_metadata.get("fields", {})
    # Jira Cloud's paginated createmeta returns ``fields`` as a list of
    # descriptors carrying ``fieldId``; the older shape is an id-keyed dict.
    entries: list[tuple[str, Any]]
    if isinstance(raw_fields, dict):
        entries = [(str(k), v) for k, v in raw_fields.items()]
    elif isinstance(raw_fields, list):
        entries = [
            (str(f.get("fieldId") or f.get("key") or f.get("id")), f)
            for f in raw_fields
            if isinstance(f, dict) and (f.get("fieldId") or f.get("key") or f.get("id"))
        ]
    else:
        return {}, []

    required = set(required_field_names)
    result: dict[str, str] = {}
    visible_fields: list[dict[str, Any]] = []
    for field_id, raw_field in entries:
        field = dict(raw_field) if isinstance(raw_field, dict) else {}
        field["id"] = field_id
        visible_fields.append(field)

        name = field.get("name")
        if name is None or not _is_visible_custom_field(field):
            continue
        field_name = str(name)
        if field_name in required:
            result[field_name] = field_id

    return result, visible_fields


def _resolve_custom_fields_from_field_endpoint(
    session: Any,
    base_url: str,
    project_key: str,
    required: list[str],
) -> tuple[dict[str, str], list[dict[str, Any]]]:
    resp = session.get(f"{base_url}/rest/api/3/field")
    resp.raise_for_status()
    all_fields: list[dict[str, Any]] = resp.json()

    scoped_by_key: dict[str, str] = {}
    scoped_by_project_id: dict[str, dict[str, str]] = {}
    global_fields: dict[str, str] = {}
    all_named_candidates: dict[str, list[str]] = {}
    unconfirmed_scope_candidates: dict[str, list[str]] = {}

    for field in all_fields:
        name = str(field["name"])
        field_id = str(field["id"])
        all_named_candidates.setdefault(name, []).append(field_id)

        scope = field.get("scope")
        if scope and scope.get("type") == "PROJECT":
            project = scope.get("project") or {}
            scoped_key = project.get("key")
            scoped_id = project.get("id")
            if scoped_key is not None and str(scoped_key).upper() == project_key.upper():
                scoped_by_key[name] = field_id
            if scoped_id is not None:
                scoped_by_project_id.setdefault(name, {})[str(scoped_id)] = field_id
            if scoped_key is None and scoped_id is None:
                unconfirmed_scope_candidates.setdefault(name, []).append(field_id)
        else:
            global_fields[name] = field_id

    needs_project_id = [
        name
        for name in required
        if name not in scoped_by_key
        and (
            name in scoped_by_project_id
            or (name not in global_fields and name in unconfirmed_scope_candidates)
        )
    ]
    project_id = (
        _try_resolve_project_id(session, base_url, project_key) if needs_project_id else None
    )

    result: dict[str, str] = {}
    for name in required:
        resolved_field_id: str | None = scoped_by_key.get(name)
        if resolved_field_id is None and project_id is not None:
            resolved_field_id = scoped_by_project_id.get(name, {}).get(project_id)
        if resolved_field_id is None:
            resolved_field_id = global_fields.get(name)
        if resolved_field_id is None and project_id is None:
            unique_candidates = sorted(set(all_named_candidates.get(name, [])))
            if len(unique_candidates) == 1:
                resolved_field_id = unique_candidates[0]
                logger.warning(
                    "Using unambiguous custom field '%s' -> %s without project-id "
                    "confirmation because /project/%s was unavailable.",
                    name,
                    resolved_field_id,
                    project_key,
                )
        if resolved_field_id is None and project_id is not None:
            unique_candidates = sorted(set(unconfirmed_scope_candidates.get(name, [])))
            if len(unique_candidates) == 1:
                resolved_field_id = unique_candidates[0]
                logger.warning(
                    "Using unambiguous custom field '%s' -> %s without project-scope "
                    "confirmation for Jira project %s.",
                    name,
                    resolved_field_id,
                    project_key,
                )

        if resolved_field_id is not None:
            scoped_id = scoped_by_key.get(name)
            if scoped_id is None and project_id is not None:
                scoped_id = scoped_by_project_id.get(name, {}).get(project_id)
            global_id = global_fields.get(name)
            if (
                scoped_id is not None
                and global_id is not None
                and scoped_id != global_id
                and resolved_field_id == scoped_id
            ):
                logger.warning(
                    "Ambiguous custom field '%s': a project-scoped field (%s) and a "
                    "same-named site-global field (%s) both exist for %s; preferring "
                    "the project-scoped field.",
                    name,
                    scoped_id,
                    global_id,
                    project_key,
                )
            result[name] = resolved_field_id
    return result, all_fields


def discover_custom_fields(
    session: Any,
    base_url: str,
    project_key: str,
    story_issue_type_id: str | None = None,
) -> dict[str, str]:
    """Discover custom field name->ID map.

    Story issue-type create metadata is the first source because team-managed
    fields can be available on a project's Story layout while absent from the
    global /rest/api/3/field response for the sync token. The global field
    endpoint remains the fallback for classic projects and older tests.

    The Story Points field (``STORY_POINTS_FIELD_NAMES``) is optional: at most
    one candidate is returned, and its absence logs one line instead of
    raising. When create metadata is available it is authoritative for the
    optional field too, so a site-global field off the Story screen is never
    chosen.
    """
    required = _canonical_field_names()
    optional = list(STORY_POINTS_FIELD_NAMES)
    result, story_create_metadata_fields = _discover_story_create_metadata_custom_fields(
        session,
        base_url,
        project_key,
        story_issue_type_id,
        required + optional,
    )

    all_fields: list[dict[str, Any]] = []
    from_endpoint = list(required)
    if not story_create_metadata_fields:
        from_endpoint += optional
    if any(name not in result for name in from_endpoint):
        field_endpoint_result, all_fields = _resolve_custom_fields_from_field_endpoint(
            session,
            base_url,
            project_key,
            from_endpoint,
        )
        for name in from_endpoint:
            if name not in result and name in field_endpoint_result:
                result[name] = field_endpoint_result[name]

    for name in required:
        if name not in result:
            raise _fail_custom_field(
                name,
                project_key,
                story_create_metadata_fields,
                all_fields,
                required,
            )

    story_points_name = next((name for name in optional if name in result), None)
    for name in optional:
        if name != story_points_name:
            result.pop(name, None)
    if story_points_name is None:
        logger.info(
            "Story Points field not found in project %s; estimate→points projection off",
            project_key,
        )
    return result


def _resolve_name_matches(
    kind: str, canonical_name: str, project_key: str, matches: list[tuple[str, str]]
) -> str:
    first_name, first_id = matches[0]
    for name, item_id in matches[1:]:
        if item_id != first_id:
            raise DiscoveryError(
                f"Ambiguous {kind} {canonical_name!r} in Jira project {project_key}: "
                f"{first_name!r} (id={first_id}) and {name!r} (id={item_id})."
            )
    return first_id


def discover_statuses(
    session: Any,
    base_url: str,
    project_key: str,
) -> dict[str, str]:
    """Discover status name->ID map via GET /rest/api/3/project/{key}/statuses."""
    resp = session.get(f"{base_url}/rest/api/3/project/{project_key}/statuses")
    resp.raise_for_status()
    raw: list[dict[str, Any]] = resp.json()

    matches_by_name: dict[str, list[tuple[str, str]]] = {}
    for issue_type in raw:
        for status in issue_type.get("statuses", []):
            name = status["name"]
            matches_by_name.setdefault(name.casefold(), []).append((name, status["id"]))

    result: dict[str, str] = {}
    for name in _canonical_status_names():
        matches = matches_by_name.get(name.casefold())
        if not matches:
            raise _fail("status", name, project_key)
        result[name] = _resolve_name_matches("status", name, project_key, matches)
    return result


def _spec_transition_map() -> dict[str, str]:
    """Return canonical transition name->ID map sourced from workflow.yaml.

    Used only for dry-run sync invocations where no Jira credentials are
    available. Real sync must query Jira because transition IDs are tenant-
    specific.
    """
    shape = _load_shape(_WORKFLOW_YAML)
    result: dict[str, str] = {}
    for status in shape.get("statuses", []):
        for transition in status.get("transitions", []):
            name = transition["name"]
            transition_id = str(transition["transition_id"])
            if name not in result:
                result[name] = transition_id
    return result


def discover_transitions(
    session: Any,
    base_url: str,
    project_key: str,
) -> dict[str, str]:
    """Discover transition name->ID map by querying Jira directly.

    Jira Cloud's JQL search endpoint is POST /rest/api/3/search/jql. The older
    GET search shapes are deprecated or unavailable on some tenants, so this
    must use POST just like sync_stories_to_jira.search_by_story_file_url().
    """
    search_payload: dict[str, Any] = {
        "jql": f"project={project_key}",
        "fields": ["key"],
        "maxResults": 1,
    }
    resp = session.post(f"{base_url}/rest/api/3/search/jql", json=search_payload)
    resp.raise_for_status()
    search_data: dict[str, Any] = resp.json()
    issues = search_data.get("issues") or []

    if not issues:
        raise DiscoveryError(
            f"Project {project_key} has no issues yet, so workflow transitions "
            f"cannot be probed. Jira Cloud only exposes transition IDs in an "
            f"issue context. Create at least one placeholder issue in "
            f"{project_key} (any issue type, any state) and re-run sync."
        )

    probe_key: str = issues[0]["key"]
    logger.info(
        "Probing transitions on %s (any existing issue exposes the global transition map).",
        probe_key,
    )

    resp = session.get(f"{base_url}/rest/api/3/issue/{probe_key}/transitions")
    resp.raise_for_status()
    transitions_data: dict[str, Any] = resp.json()

    matches_by_name: dict[str, list[tuple[str, str]]] = {}
    for transition in transitions_data.get("transitions", []):
        name = transition["name"]
        matches_by_name.setdefault(name.casefold(), []).append((name, str(transition["id"])))

    canonical_names = sorted(_canonical_transition_names())
    missing = [name for name in canonical_names if name.casefold() not in matches_by_name]
    if missing:
        raise DiscoveryError(
            f"Project {project_key}'s workflow is missing required transition(s): "
            f"{', '.join(missing)}. "
            f"Run 'methodology-framework bootstrap-jira --verify "
            f"--project-key={project_key}' to identify the gaps."
        )
    return {
        name: _resolve_name_matches(
            "transition", name, project_key, matches_by_name[name.casefold()]
        )
        for name in canonical_names
    }


def discover_link_types(
    session: Any,
    base_url: str,
    project_key: str,
) -> dict[str, str]:
    """Discover link type name->ID map via GET /rest/api/3/issueLinkType."""
    resp = session.get(f"{base_url}/rest/api/3/issueLinkType")
    resp.raise_for_status()
    data: dict[str, Any] = resp.json()

    name_to_id: dict[str, str] = {}
    for link_type in data.get("issueLinkTypes", []):
        name_to_id[link_type["name"]] = link_type["id"]

    if LINK_TYPE_NAME_BLOCKS not in name_to_id:
        raise _fail("link type", LINK_TYPE_NAME_BLOCKS, project_key)
    return name_to_id


def _issue_type_name_to_id(raw_issue_types: Any) -> dict[str, str]:
    if not isinstance(raw_issue_types, list):
        return {}

    name_to_id: dict[str, str] = {}
    for issue_type in raw_issue_types:
        if not isinstance(issue_type, dict):
            continue
        name = issue_type.get("name")
        issue_type_id = issue_type.get("id")
        if name is None or issue_type_id is None:
            continue
        name_to_id[str(name)] = str(issue_type_id)
    return name_to_id


def _missing_issue_type_names(name_to_id: dict[str, str]) -> list[str]:
    missing: list[str] = []
    if ISSUE_TYPE_NAME_STORY not in name_to_id:
        missing.append(ISSUE_TYPE_NAME_STORY)
    if ISSUE_TYPE_NAME_SUBTASK not in name_to_id and not any(
        alias in name_to_id for alias in ISSUE_TYPE_NAME_SUBTASK_ALIASES
    ):
        accepted_aliases = ", ".join(ISSUE_TYPE_NAME_SUBTASK_ALIASES)
        missing.append(f"{ISSUE_TYPE_NAME_SUBTASK} (also accepted: {accepted_aliases})")
    return missing


def _canonicalize_issue_types(name_to_id: dict[str, str]) -> dict[str, str]:
    if ISSUE_TYPE_NAME_SUBTASK not in name_to_id:
        matched_alias = next(
            (alias for alias in ISSUE_TYPE_NAME_SUBTASK_ALIASES if alias in name_to_id),
            None,
        )
        if matched_alias is not None:
            name_to_id[ISSUE_TYPE_NAME_SUBTASK] = name_to_id[matched_alias]
            logger.info(
                "Discovered Subtask issue type under alias '%s'; canonicalized as '%s'",
                matched_alias,
                ISSUE_TYPE_NAME_SUBTASK,
            )
    return name_to_id


def _discover_issue_types_from_createmeta(
    session: Any,
    base_url: str,
    project_key: str,
) -> dict[str, str]:
    resp = session.get(f"{base_url}/rest/api/3/issue/createmeta/{project_key}/issuetypes")
    resp.raise_for_status()
    data = resp.json()
    if not isinstance(data, dict):
        return {}

    raw_issue_types = data.get("issueTypes")
    if raw_issue_types is None:
        raw_issue_types = data.get("values")
    return _issue_type_name_to_id(raw_issue_types)


def _discover_issue_types_from_project(
    session: Any,
    base_url: str,
    project_key: str,
) -> dict[str, str]:
    resp = session.get(f"{base_url}/rest/api/3/project/{project_key}")
    resp.raise_for_status()
    project_data = resp.json()
    if not isinstance(project_data, dict):
        return {}
    return _issue_type_name_to_id(project_data.get("issueTypes", []))


def discover_issue_types(
    session: Any,
    base_url: str,
    project_key: str,
) -> dict[str, str]:
    """Discover project-scoped issue type name->ID map.

    Create metadata is the primary source because some team-managed project
    tokens can create/search issues while /project/{key} remains hidden.
    """
    source_notes: list[str] = []
    try:
        name_to_id = _discover_issue_types_from_createmeta(session, base_url, project_key)
        missing = _missing_issue_type_names(name_to_id)
        if name_to_id and not missing:
            return _canonicalize_issue_types(name_to_id)
        if name_to_id:
            source_notes.append(
                "create metadata issue types missing "
                f"{', '.join(missing)} from visible issue types "
                f"{', '.join(sorted(name_to_id))}"
            )
        else:
            source_notes.append("create metadata issue types returned no usable issue types")
    except Exception as exc:  # noqa: BLE001 - fallback to project endpoint
        source_notes.append(f"create metadata issue types unavailable: {exc}")

    logger.debug(
        "Falling back to /rest/api/3/project/%s for issue type discovery: %s",
        project_key,
        "; ".join(source_notes),
    )

    try:
        name_to_id = _discover_issue_types_from_project(session, base_url, project_key)
        missing = _missing_issue_type_names(name_to_id)
        if name_to_id and not missing:
            return _canonicalize_issue_types(name_to_id)
        if name_to_id:
            source_notes.append(
                f"/project/{project_key} missing {', '.join(missing)} from visible "
                f"issue types {', '.join(sorted(name_to_id))}"
            )
        else:
            source_notes.append(f"/project/{project_key} returned no usable issue types")
    except Exception as exc:  # noqa: BLE001 - report both discovery paths
        source_notes.append(f"/project/{project_key} unavailable: {exc}")

    accepted_aliases = ", ".join(ISSUE_TYPE_NAME_SUBTASK_ALIASES)
    raise DiscoveryError(
        f"Required issue types '{ISSUE_TYPE_NAME_STORY}' and "
        f"'{ISSUE_TYPE_NAME_SUBTASK}' (also accepted: {accepted_aliases}) not found "
        f"in Jira project {project_key}; tried create metadata issue types and "
        f"/project/{project_key}. Details: {'; '.join(source_notes)}. "
        f"Run 'methodology-framework bootstrap-jira --verify "
        f"--project-key={project_key}' to identify the gap."
    )


def _raw_issue_types_from_createmeta(
    session: Any,
    base_url: str,
    project_key: str,
) -> list[dict[str, Any]]:
    resp = session.get(f"{base_url}/rest/api/3/issue/createmeta/{project_key}/issuetypes")
    resp.raise_for_status()
    data = resp.json()
    if not isinstance(data, dict):
        return []
    raw = data.get("issueTypes")
    if raw is None:
        raw = data.get("values")
    return [it for it in raw if isinstance(it, dict)] if isinstance(raw, list) else []


def _raw_issue_types_from_project(
    session: Any,
    base_url: str,
    project_key: str,
) -> list[dict[str, Any]]:
    resp = session.get(f"{base_url}/rest/api/3/project/{project_key}")
    resp.raise_for_status()
    data = resp.json()
    if not isinstance(data, dict):
        return []
    raw = data.get("issueTypes", [])
    return [it for it in raw if isinstance(it, dict)] if isinstance(raw, list) else []


def _epic_id_from_issue_types(raw_issue_types: list[dict[str, Any]]) -> str | None:
    """Resolve the Epic issue-type id: hierarchy level 1 first, name fallback."""
    for issue_type in raw_issue_types:
        if (
            issue_type.get("hierarchyLevel") == ISSUE_TYPE_EPIC_HIERARCHY_LEVEL
            and issue_type.get("id") is not None
        ):
            return str(issue_type["id"])
    for issue_type in raw_issue_types:
        if issue_type.get("name") == ISSUE_TYPE_NAME_EPIC and issue_type.get("id") is not None:
            return str(issue_type["id"])
    return None


def discover_epic_issue_type(
    session: Any,
    base_url: str,
    project_key: str,
) -> str:
    """Discover the project's Epic issue-type id.

    Resolves by issue-type hierarchy level 1 (the standard Epic level),
    falling back to the issue type named ``"Epic"``. Works for both
    team-managed and company-managed projects because create metadata and the
    project object both expose ``hierarchyLevel``. Fails loudly when the
    project has no Epic-level issue type — epic sync cannot proceed without it.
    """
    source_notes: list[str] = []
    for source_name, fetch in (
        ("create metadata", _raw_issue_types_from_createmeta),
        (f"/project/{project_key}", _raw_issue_types_from_project),
    ):
        try:
            raw = fetch(session, base_url, project_key)
        except Exception as exc:  # noqa: BLE001 - report both discovery paths
            source_notes.append(f"{source_name} unavailable: {exc}")
            continue
        epic_id = _epic_id_from_issue_types(raw)
        if epic_id is not None:
            return epic_id
        if raw:
            visible = ", ".join(sorted(str(it.get("name")) for it in raw))
            source_notes.append(
                f"{source_name} has no hierarchy-level-{ISSUE_TYPE_EPIC_HIERARCHY_LEVEL} "
                f"or '{ISSUE_TYPE_NAME_EPIC}' issue type among {visible}"
            )
        else:
            source_notes.append(f"{source_name} returned no usable issue types")

    raise DiscoveryError(
        f"Required Epic issue type (hierarchy level {ISSUE_TYPE_EPIC_HIERARCHY_LEVEL}, or "
        f"name '{ISSUE_TYPE_NAME_EPIC}') not found in Jira project {project_key}; epic "
        f"sync requires an Epic-level issue type. Details: {'; '.join(source_notes)}. "
        f"Run 'methodology-framework bootstrap-jira --verify "
        f"--project-key={project_key}' to identify the gap."
    )


def discover_project_style(
    session: Any,
    base_url: str,
    project_key: str,
) -> str:
    """Best-effort discovery of a project's management style.

    Returns ``"team-managed"`` or ``"company-managed"`` from the project's
    ``style``/``simplified`` fields, or ``"unknown"`` when the project object
    is unavailable or the style cannot be determined. Style never blocks sync;
    it is recorded on the shape for parent-capability reasoning.
    """
    try:
        resp = session.get(f"{base_url}/rest/api/3/project/{project_key}")
        resp.raise_for_status()
        data = resp.json()
    except Exception as exc:  # noqa: BLE001 - best-effort discovery
        logger.warning(
            "Could not discover project style for %s via /project/%s: %s. "
            "Recording style as '%s'.",
            project_key,
            project_key,
            exc,
            PROJECT_STYLE_UNKNOWN,
        )
        return PROJECT_STYLE_UNKNOWN

    if not isinstance(data, dict):
        return PROJECT_STYLE_UNKNOWN

    style = data.get("style")
    simplified = data.get("simplified")
    if style == "next-gen" or simplified is True:
        return PROJECT_STYLE_TEAM_MANAGED
    if style == "classic" or simplified is False:
        return PROJECT_STYLE_COMPANY_MANAGED
    return PROJECT_STYLE_UNKNOWN


def discover_project_lead_account_id(
    session: Any,
    base_url: str,
    project_key: str,
) -> str | None:
    """Best-effort discovery of the project lead's accountId.

    Reads ``GET /rest/api/3/project/{key}`` and returns ``lead.accountId``.
    Returns ``None`` — with a warning — when the lookup fails, the lead is
    absent, or the lead is present but inactive. The assignee policy degrades
    ``project_owner`` rows to ``no_change`` when this is ``None``, so a missing
    lead never blocks a sync run.
    """
    try:
        resp = session.get(f"{base_url}/rest/api/3/project/{project_key}")
        resp.raise_for_status()
        data = resp.json()
    except Exception as exc:  # noqa: BLE001 - best-effort discovery
        logger.warning(
            "Could not discover project lead for %s via /project/%s: %s. "
            "'project_owner' assignee-policy rows will degrade to no_change.",
            project_key,
            project_key,
            exc,
        )
        return None

    lead = data.get("lead") if isinstance(data, dict) else None
    if not isinstance(lead, dict):
        logger.warning(
            "Project %s has no discoverable lead; 'project_owner' assignee-policy "
            "rows will degrade to no_change.",
            project_key,
        )
        return None

    account_id = lead.get("accountId")
    if not account_id:
        logger.warning(
            "Project %s lead has no accountId; 'project_owner' assignee-policy "
            "rows will degrade to no_change.",
            project_key,
        )
        return None

    # ``active`` defaults to True when Jira omits it; only treat an explicit
    # False as inactive.
    if lead.get("active") is False:
        logger.warning(
            "Project %s lead %s is inactive; 'project_owner' assignee-policy "
            "rows will degrade to no_change.",
            project_key,
            account_id,
        )
        return None

    return str(account_id)


def build_dry_run_shape(project_key: str) -> JiraShape:
    """Build a placeholder JiraShape for dry-run mode.

    Uses spec-sourced transition IDs from workflow.yaml (no Jira
    credentials needed). All other IDs are ``DRY_RUN`` placeholders.
    """
    transitions = _spec_transition_map()
    return JiraShape(
        project_key=project_key,
        cf_story_file="DRY_RUN_CF",
        cf_requirement_ids="DRY_RUN_CF",
        cf_agent_estimate="DRY_RUN_CF",
        status_to_do="DRY_RUN",
        status_ready_for_agent="DRY_RUN",
        status_in_progress="DRY_RUN",
        status_in_review="DRY_RUN",
        status_waiting="DRY_RUN",
        status_blocked="DRY_RUN",
        status_done="DRY_RUN",
        status_wont_do="DRY_RUN",
        transition_to_do=transitions.get("To Do", "DRY_RUN"),
        transition_ready_for_agent=transitions.get("Ready for AI agent", "DRY_RUN"),
        transition_in_progress=transitions.get("In Progress", "DRY_RUN"),
        transition_in_review=transitions.get("In Review", "DRY_RUN"),
        transition_blocked=transitions.get("Blocked", "DRY_RUN"),
        transition_wont_do=transitions.get("Won't do", "DRY_RUN"),
        transition_waiting=transitions.get("Waiting", "DRY_RUN"),
        transition_done=transitions.get("Done", "DRY_RUN"),
        link_type_blocks="DRY_RUN",
        issue_type_story="DRY_RUN",
        issue_type_subtask="DRY_RUN",
        issue_type_epic="DRY_RUN",
        project_style=PROJECT_STYLE_UNKNOWN,
    )


def discover_jira_shape(
    session: Any,
    base_url: str,
    project_key: str,
) -> JiraShape:
    """Run all discovery queries and return a populated JiraShape."""
    issue_types = discover_issue_types(session, base_url, project_key)
    issue_type_epic = discover_epic_issue_type(session, base_url, project_key)
    project_style = discover_project_style(session, base_url, project_key)
    fields = discover_custom_fields(
        session,
        base_url,
        project_key,
        story_issue_type_id=issue_types[ISSUE_TYPE_NAME_STORY],
    )
    statuses = discover_statuses(session, base_url, project_key)
    transitions = discover_transitions(session, base_url, project_key)
    link_types = discover_link_types(session, base_url, project_key)
    project_lead_account_id = discover_project_lead_account_id(session, base_url, project_key)

    shape = JiraShape(
        project_key=project_key,
        cf_story_file=fields[FIELD_NAME_STORY_FILE],
        cf_requirement_ids=fields[FIELD_NAME_REQUIREMENT_IDS],
        cf_agent_estimate=fields[FIELD_NAME_AGENT_ESTIMATE],
        status_to_do=statuses[STATUS_NAME_TO_DO],
        status_ready_for_agent=statuses[STATUS_NAME_READY_FOR_AGENT],
        status_in_progress=statuses[STATUS_NAME_IN_PROGRESS],
        status_in_review=statuses[STATUS_NAME_IN_REVIEW],
        status_waiting=statuses[STATUS_NAME_WAITING],
        status_blocked=statuses[STATUS_NAME_BLOCKED],
        status_done=statuses[STATUS_NAME_DONE],
        status_wont_do=statuses[STATUS_NAME_WONT_DO],
        transition_to_do=transitions[STATUS_NAME_TO_DO],
        transition_ready_for_agent=transitions[STATUS_NAME_READY_FOR_AGENT],
        transition_in_progress=transitions[STATUS_NAME_IN_PROGRESS],
        transition_in_review=transitions[STATUS_NAME_IN_REVIEW],
        transition_blocked=transitions[STATUS_NAME_BLOCKED],
        transition_wont_do=transitions[STATUS_NAME_WONT_DO],
        transition_waiting=transitions[STATUS_NAME_WAITING],
        transition_done=transitions[STATUS_NAME_DONE],
        link_type_blocks=link_types[LINK_TYPE_NAME_BLOCKS],
        issue_type_story=issue_types[ISSUE_TYPE_NAME_STORY],
        issue_type_subtask=issue_types[ISSUE_TYPE_NAME_SUBTASK],
        project_lead_account_id=project_lead_account_id,
        issue_type_epic=issue_type_epic,
        project_style=project_style,
        cf_story_points=next(
            (fields[name] for name in STORY_POINTS_FIELD_NAMES if name in fields), None
        ),
    )

    _log_discovery_summary(shape, fields, statuses, transitions, link_types, issue_types)
    return shape


def _log_discovery_summary(
    shape: JiraShape,
    fields: dict[str, str],
    statuses: dict[str, str],
    transitions: dict[str, str],
    link_types: dict[str, str],
    issue_types: dict[str, str],
) -> None:
    """Log the discovery summary."""
    logger.info("Discovered Jira shape for project %s:", shape.project_key)
    logger.info(
        "  Custom fields: %s",
        ", ".join(f"'{key}' -> {value}" for key, value in fields.items()),
    )
    logger.info(
        "  Statuses: %s",
        ", ".join(f"'{key}' -> {value}" for key, value in statuses.items()),
    )
    logger.info(
        "  Transitions: %s",
        ", ".join(f"'{key}' -> {value}" for key, value in transitions.items()),
    )
    logger.info(
        "  Link types: %s",
        ", ".join(
            f"'{key}' -> {value}"
            for key, value in link_types.items()
            if key == LINK_TYPE_NAME_BLOCKS
        ),
    )
    logger.info(
        "  Issue types: %s",
        ", ".join(
            f"'{key}' -> {value}"
            for key, value in issue_types.items()
            if key in (ISSUE_TYPE_NAME_STORY, ISSUE_TYPE_NAME_SUBTASK)
        ),
    )
    logger.info("  Epic issue type: %s", shape.issue_type_epic)
    logger.info("  Project style: %s", shape.project_style)
