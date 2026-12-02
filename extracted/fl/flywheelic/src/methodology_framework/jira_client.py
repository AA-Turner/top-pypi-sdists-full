"""Jira HTTP client — thin wrapper around the Jira REST API v3.

Extracted from sync_stories_to_jira.py (METH-10). The JiraClient class
is re-exported from sync_stories_to_jira for backward compatibility.
"""

from __future__ import annotations

import logging
from datetime import datetime
from typing import Any

import requests

from methodology_framework.ci_annotations import flatten_lines
from methodology_framework.jira_auth import _safe_base_host_path
from methodology_framework.jira_discovery import JiraShape

logger = logging.getLogger(__name__)


class JiraClient:
    """Thin wrapper around the Jira REST API v3."""

    def __init__(
        self,
        base_url: str,
        project_key: str,
        oauth_access_token: str,
        dry_run: bool = False,
    ) -> None:
        if not oauth_access_token:
            raise ValueError(
                "JiraClient requires an OAuth access token minted from "
                "JIRA_OAUTH_CLIENT_ID and JIRA_OAUTH_CLIENT_SECRET — OAuth client "
                "credentials are the only supported Jira auth path."
            )
        self.base_url = base_url.rstrip("/")
        self.project_key = project_key
        self.dry_run = dry_run
        self.session = requests.Session()
        self.session.headers.update(
            {
                "Content-Type": "application/json",
                "Accept": "application/json",
                "Authorization": f"Bearer {oauth_access_token}",
            }
        )
        logger.info("Using Jira API base: %s", _safe_base_host_path(self.base_url))
        self.shape: JiraShape | None = None

    def _url(self, path: str) -> str:
        return f"{self.base_url}/rest/api/3{path}"

    def _get(self, path: str, params: dict[str, str] | None = None) -> dict[str, Any]:
        resp = self.session.get(self._url(path), params=params)
        if not resp.ok:
            logger.error("Jira %s %s returned %d: %s", "GET", path, resp.status_code, resp.text)
        resp.raise_for_status()
        data: dict[str, Any] = resp.json()
        return data

    def _post(self, path: str, json_data: dict[str, Any]) -> dict[str, Any]:
        if self.dry_run:
            logger.info("[DRY RUN] POST %s: %s", path, json_data)
            return {}
        resp = self.session.post(self._url(path), json=json_data)
        if not resp.ok:
            logger.error(
                "Jira %s %s returned %d: %s\nRequest payload: %s",
                "POST",
                path,
                resp.status_code,
                resp.text,
                json_data,
            )
        resp.raise_for_status()
        if resp.content:
            data: dict[str, Any] = resp.json()
            return data
        return {}

    def _delete(self, path: str) -> None:
        if self.dry_run:
            logger.info("[DRY RUN] DELETE %s", path)
            return
        resp = self.session.delete(self._url(path))
        if not resp.ok:
            logger.error("Jira %s %s returned %d: %s", "DELETE", path, resp.status_code, resp.text)
        resp.raise_for_status()

    def _put(self, path: str, json_data: dict[str, Any]) -> dict[str, Any]:
        if self.dry_run:
            logger.info("[DRY RUN] PUT %s: %s", path, json_data)
            return {}
        resp = self.session.put(self._url(path), json=json_data)
        if not resp.ok:
            logger.error(
                "Jira %s %s returned %d: %s\nRequest payload: %s",
                "PUT",
                path,
                resp.status_code,
                resp.text,
                json_data,
            )
        resp.raise_for_status()
        if resp.content:
            data: dict[str, Any] = resp.json()
            return data
        return {}

    def create_issue(self, fields: dict[str, Any]) -> dict[str, Any]:
        """Create a new Jira issue. Returns the created issue data."""
        payload: dict[str, Any] = {"fields": fields}
        return self._post("/issue", payload)

    def update_issue(self, key: str, fields: dict[str, Any]) -> None:
        """Update an existing Jira issue's fields."""
        payload: dict[str, Any] = {"fields": fields}
        self._put(f"/issue/{key}", payload)

    def transition_issue(self, key: str, transition_id: str) -> None:
        """Transition an issue to a new status."""
        payload: dict[str, Any] = {"transition": {"id": transition_id}}
        self._post(f"/issue/{key}/transitions", payload)

    def add_label(self, key: str, label: str) -> None:
        """Add a single label to an issue (add-only, never removes existing ones).

        Uses the ``update.labels`` ``add`` verb (PUT ``/issue/{key}`` with body
        ``{"update": {"labels": [{"add": <label>}]}}``) rather than a full
        ``fields.labels`` replacement, so the add races with neither the
        ``methodology``/``automated`` labels nor any human-applied labels.
        Adding an already-present label is a server-side no-op. Dry-run-gated
        via :meth:`_put`.
        """
        self._put(f"/issue/{key}", {"update": {"labels": [{"add": label}]}})

    def remove_label(self, key: str, label: str) -> None:
        """Remove a single label from an issue, leaving every other label in place.

        Mirror of :meth:`add_label`: the ``update.labels`` ``remove`` verb (body
        ``{"update": {"labels": [{"remove": <label>}]}}``). Removing an absent
        label is a server-side no-op. Dry-run-gated via :meth:`_put`.
        """
        self._put(f"/issue/{key}", {"update": {"labels": [{"remove": label}]}})

    def search_keys_with_label(self, label: str, page_size: int = 100) -> set[str]:
        """Return the keys of every project issue carrying *label* (one JQL read)."""
        jql = f'project = {self.project_key} AND labels = "{label}"'
        if self.dry_run:
            logger.info("[DRY RUN] Would search labeled issues via JQL: %s", jql)
            return set()
        keys: set[str] = set()
        next_page_token: str | None = None
        while True:
            body: dict[str, Any] = {"jql": jql, "fields": ["labels"], "maxResults": page_size}
            if next_page_token:
                body["nextPageToken"] = next_page_token
            data = self._post("/search/jql", body)
            keys.update(str(issue["key"]) for issue in data.get("issues", []))
            next_page_token = data.get("nextPageToken")
            if not next_page_token or data.get("isLast", True):
                break
        return keys

    def create_epic(self, summary: str, story_file_url: str | None = None) -> dict[str, Any]:
        """Create a Jira Epic issue and return the created issue data.

        Uses the project's discovered Epic issue type (POST ``/issue`` with
        ``issuetype`` set to the Epic type). When *story_file_url* is given it
        is written to the shape's Story File custom field, giving the Epic the
        same durable identity anchor stories carry (so a later run can find and
        adopt it instead of creating a duplicate). Dry-run-gated via
        :meth:`create_issue` / :meth:`_post`.
        """
        if self.shape is None:
            raise RuntimeError("JiraClient.shape not set; call discover first")
        fields: dict[str, Any] = {
            "project": {"key": self.project_key},
            "summary": summary,
            "issuetype": {"id": self.shape.issue_type_epic},
        }
        if story_file_url and self.shape.cf_story_file:
            fields[self.shape.cf_story_file] = story_file_url
        return self.create_issue(fields)

    def set_issue_parent(self, key: str, parent_key: str) -> None:
        """Set an issue's Epic parent via the issue-level ``parent`` field.

        Uses PUT ``/issue/{key}`` with ``fields.parent`` — the Jira v3 unified
        epic-membership mechanism that works for both team-managed and
        company-managed projects. Dry-run-gated via :meth:`update_issue`.
        """
        self.update_issue(key, {"parent": {"key": parent_key}})

    def add_comment(self, key: str, body: str) -> None:
        """Add a comment to an issue."""
        payload: dict[str, Any] = {
            "body": {
                "version": 1,
                "type": "doc",
                "content": [
                    {
                        "type": "paragraph",
                        "content": [{"type": "text", "text": body}],
                    }
                ],
            }
        }
        self._post(f"/issue/{key}/comment", payload)

    def add_mention_comment(self, key: str, account_id: str, text: str) -> None:
        """Add a comment that @-mentions a user.

        Jira Cloud only notifies from an ADF ``mention`` node carrying a real
        ``accountId`` — a plain-text ``@name`` does not notify. The paragraph
        is built as ``[mention] text`` so the mentioned account is pinged.
        Dry-run-gated via :meth:`_post`.
        """
        payload: dict[str, Any] = {
            "body": {
                "version": 1,
                "type": "doc",
                "content": [
                    {
                        "type": "paragraph",
                        "content": [
                            {"type": "mention", "attrs": {"id": account_id}},
                            {"type": "text", "text": f" {text}"},
                        ],
                    }
                ],
            }
        }
        self._post(f"/issue/{key}/comment", payload)

    def assign_issue(self, key: str, account_id: str | None) -> None:
        """Set (or clear) an issue's assignee.

        PUT ``/issue/{key}/assignee`` with body ``{"accountId": <id>}``.
        Passing ``account_id=None`` clears the assignee — the field must be
        present and null, not omitted. Dry-run-gated via :meth:`_put`.
        """
        self._put(f"/issue/{key}/assignee", {"accountId": account_id})

    def create_issue_link(
        self,
        inward_key: str,
        outward_key: str,
        link_type_id: str,
    ) -> None:
        """Create an issue link (inward 'is blocked by' outward)."""
        payload: dict[str, Any] = {
            "type": {"id": link_type_id},
            "inwardIssue": {"key": inward_key},
            "outwardIssue": {"key": outward_key},
        }
        self._post("/issueLink", payload)

    def get_issue(self, key: str) -> dict[str, Any]:
        """Get full issue data."""
        return self._get(f"/issue/{key}")

    def get_issue_status(self, key: str) -> str:
        """Get the status ID of an issue."""
        issue = self._get(f"/issue/{key}", params={"fields": "status"})
        return str(issue["fields"]["status"]["id"])

    def get_issue_status_name(self, key: str) -> str:
        """Get the canonical status NAME of an issue.

        The ID-returning :meth:`get_issue_status` is what the sync compares
        against a discovered :class:`JiraShape`. Callers without a shape (the ACU
        populator, which reads status only to decide done-tier moves) compare
        against the canonical names in ``jira_discovery.STATUS_NAME_*`` instead
        and use this read, so they need no shape discovery.
        """
        issue = self._get(f"/issue/{key}", params={"fields": "status"})
        return str(issue["fields"]["status"]["name"])

    def get_existing_links(self, key: str) -> list[dict[str, Any]]:
        """Get existing issue links for an issue."""
        issue = self._get(f"/issue/{key}", params={"fields": "issuelinks"})
        return list(issue["fields"].get("issuelinks", []))

    def get_issue_links(self, key: str) -> list[tuple[str, str, str, str]]:
        """Return the issue's links as ``(link_id, type_id, direction, other_key)``.

        ``type_id`` is the link type's id (compare against ``shape.link_type_blocks``,
        which is an id — never against a link-type name string). ``direction`` is
        ``"inward"`` when the counterpart is the link's inward issue and
        ``"outward"`` when it is the outward issue. Results are deduped by link id
        (Jira surfaces a link on both endpoints, but a single issue GET lists each
        link once; the dedupe guards against defensive double-counting downstream).

        A pure read (``_get``), so it also runs under ``--dry-run`` to let the
        reconcile planner compute an accurate add/remove plan without mutating.
        """
        issue = self._get(f"/issue/{key}", params={"fields": "issuelinks"})
        links: list[tuple[str, str, str, str]] = []
        seen: set[str] = set()
        for link in issue["fields"].get("issuelinks", []):
            link_id = str(link.get("id", ""))
            if not link_id or link_id in seen:
                continue
            type_id = str(link.get("type", {}).get("id", ""))
            inward = link.get("inwardIssue")
            outward = link.get("outwardIssue")
            if inward:
                direction, other_key = "inward", str(inward.get("key", ""))
            elif outward:
                direction, other_key = "outward", str(outward.get("key", ""))
            else:
                continue
            seen.add(link_id)
            links.append((link_id, type_id, direction, other_key))
        return links

    def delete_issue_link(self, link_id: str) -> None:
        """Delete an issue link by id (dry-run-gated, like ``_post``)."""
        self._delete(f"/issueLink/{link_id}")

    def get_transitions(self, key: str) -> list[dict[str, Any]]:
        """Get available transitions for an issue."""
        data = self._get(f"/issue/{key}/transitions")
        return list(data.get("transitions", []))

    def status_entered_at(
        self, key: str, status_name: str, page_size: int = 100
    ) -> datetime | None:
        """When *key* first entered *status_name*, from the issue changelog.

        Walks every page of ``/issue/{key}/changelog`` and returns the
        earliest entry whose ``status`` item moves to *status_name*, or
        ``None`` when the issue never entered it.
        """
        earliest: datetime | None = None
        start_at = 0
        while True:
            data = self._get(
                f"/issue/{key}/changelog",
                params={"startAt": str(start_at), "maxResults": str(page_size)},
            )
            values = data.get("values", [])
            for entry in values:
                entered = any(
                    item.get("field") == "status" and item.get("toString") == status_name
                    for item in entry.get("items", [])
                )
                created = entry.get("created")
                if not entered or not isinstance(created, str):
                    continue
                at = datetime.fromisoformat(created.replace("Z", "+00:00"))
                if earliest is None or at < earliest:
                    earliest = at
            start_at += len(values)
            is_last = data.get("isLast")
            if is_last is None:
                is_last = start_at >= int(data.get("total", 0))
            if is_last or not values:
                return earliest

    def search_by_story_file_url(self, url: str) -> str | None:
        """Search for an existing issue by its Story file URL custom field.

        Returns the issue key if found, None otherwise. Used to dedupe
        against tickets created manually before the sync existed.
        """
        if self.shape is None:
            raise RuntimeError("JiraClient.shape not set; call discover first")
        cf_story_file = self.shape.cf_story_file
        if self.dry_run:
            logger.info("[DRY RUN] Would search JQL: %s ~ %r", cf_story_file, url)
            return None
        jql = f'{cf_story_file} = "{url}" AND project = {self.project_key}'
        # Atlassian deprecated /rest/api/3/search (GET) — returns 410 Gone after May 2025.
        # Replacement: /rest/api/3/search/jql (POST with JSON body).
        # Docs: https://developer.atlassian.com/cloud/jira/platform/changelog/
        data = self._post("/search/jql", {"jql": jql, "fields": ["key"], "maxResults": 1})
        issues: list[dict[str, Any]] = data.get("issues", [])
        if issues:
            found_key = str(issues[0]["key"])
            logger.info(
                "Found existing ticket %s for story file URL %s",
                found_key,
                url,
            )
            return found_key
        return None

    def search_project_issue_states(
        self,
        page_size: int = 100,
        fields: list[str] | None = None,
    ) -> list[Any]:
        """Return ``(issue_key, status_id, story_file_url)`` for every project issue.

        The bulk read behind the sync's status prefetch: one paginated
        ``/search/jql`` POST per page replaces the per-story and per-dependency
        ``/issue/{key}?fields=status`` GETs the sync used to issue (see
        followups.md § "Dep reconciliation skips unchanged stories — JQL-prefetch
        is the durable fix at scale"). Cost is O(pages), independent of the story
        corpus size.

        Every status is returned, not just the in-flight subset: the sync's
        transition rules key off protected (Done / Won't Do / Blocked) and
        in-flight statuses too, so a partial index would silently change which
        transitions fire.

        The Story File custom field rides along in the same read because the
        dual-ticket orphan sweep needs the sync-owned linkage for exactly these
        issues, and asking for it here costs no extra request.

        With ``fields`` (METH-170), the same search also requests those field ids
        and each row gains a fourth element: ``{field_id: raw value or None}`` for
        every requested id, so the UPDATE pass can compare its projection without
        a GET per ticket. Without it the rows stay triples.

        Pagination follows the endpoint's ``nextPageToken``/``isLast`` contract —
        the result set is unbounded by design (it is the whole project), so there
        is no truncation valve here. An error on any page propagates; no partial
        result is returned.
        """
        if self.shape is None:
            raise RuntimeError("JiraClient.shape not set; call discover first")
        cf_story_file = self.shape.cf_story_file
        jql = f"project = {self.project_key}"
        if self.dry_run:
            logger.info("[DRY RUN] Would prefetch project issue states via JQL: %s", jql)
            return []

        requested = ["status", cf_story_file] if cf_story_file else ["status"]
        extra = [f for f in fields or [] if f not in requested]
        states: list[Any] = []
        next_page_token: str | None = None
        pages = 0
        while True:
            body: dict[str, Any] = {
                "jql": jql,
                "fields": requested + extra,
                "maxResults": page_size,
            }
            if next_page_token:
                body["nextPageToken"] = next_page_token
            data = self._post("/search/jql", body)
            pages += 1
            for issue in data.get("issues", []):
                issue_fields = issue.get("fields", {})
                status = issue_fields.get("status", {}).get("id")
                if status is None:
                    continue
                url = issue_fields.get(cf_story_file) if cf_story_file else None
                row: tuple[Any, ...] = (
                    str(issue["key"]),
                    str(status),
                    url if url is None else str(url),
                )
                if fields is not None:
                    row += ({f: issue_fields.get(f) for f in fields},)
                states.append(row)
            next_page_token = data.get("nextPageToken")
            if not next_page_token or data.get("isLast", True):
                break
        logger.info(
            "Prefetched %d issue state(s) for project %s in %d JQL page(s).",
            len(states),
            self.project_key,
            pages,
        )
        return states

    def search_issue_activity_in_status(
        self,
        status_id: str,
        page_size: int = 100,
    ) -> list[tuple[str, str]]:
        """Return ``(issue_key, updated)`` for every project issue in *status_id*.

        The read behind the stalled-story detector (METH-115). ``updated`` is the
        activity clock the stall predicate measures, and no existing bulk read
        carries it: the status prefetch deliberately asks only for ``status`` and
        the Story File field, and widening its tuple would touch every status
        caller for a signal only this predicate needs.

        Scope is one status rather than the project, because the predicate only
        ever asks about In Progress tickets.

        Pagination follows the endpoint's ``nextPageToken``/``isLast`` contract.
        """
        jql = f'project = {self.project_key} AND status = "{status_id}"'
        if self.dry_run:
            logger.info("[DRY RUN] Would read issue activity via JQL: %s", jql)
            return []

        activity: list[tuple[str, str]] = []
        next_page_token: str | None = None
        while True:
            body: dict[str, Any] = {
                "jql": jql,
                "fields": ["updated"],
                "maxResults": page_size,
            }
            if next_page_token:
                body["nextPageToken"] = next_page_token
            data = self._post("/search/jql", body)
            for issue in data.get("issues", []):
                updated = issue.get("fields", {}).get("updated")
                if updated is None:
                    continue
                activity.append((str(issue["key"]), str(updated)))
            next_page_token = data.get("nextPageToken")
            if not next_page_token or data.get("isLast", True):
                break
        logger.info(
            "Read activity timestamps for %d issue(s) in status %s of project %s.",
            len(activity),
            status_id,
            self.project_key,
        )
        return activity

    def search_nonterminal_summaries(
        self,
        page_size: int = 100,
    ) -> list[tuple[str, str]]:
        """Return ``(issue_key, summary)`` for every non-terminal project issue.

        The read behind the pre-create duplicate search (METH-114). Scope is the
        bound project and ``statusCategory != Done``, which covers both terminal
        statuses (Done and Won't Do) without naming either — a project that
        renames or adds a terminal status stays covered.

        Pagination follows the endpoint's ``nextPageToken``/``isLast`` contract.
        """
        jql = f"project = {self.project_key} AND statusCategory != Done"
        if self.dry_run:
            logger.info("[DRY RUN] Would search non-terminal summaries via JQL: %s", jql)
            return []

        summaries: list[tuple[str, str]] = []
        next_page_token: str | None = None
        while True:
            body: dict[str, Any] = {
                "jql": jql,
                "fields": ["summary"],
                "maxResults": page_size,
            }
            if next_page_token:
                body["nextPageToken"] = next_page_token
            data = self._post("/search/jql", body)
            for issue in data.get("issues", []):
                summary = issue.get("fields", {}).get("summary")
                if summary is None:
                    continue
                # A summary is whatever anyone with create/rename rights on the
                # project typed. Flattened here so an embedded newline cannot
                # start a forged ``::`` command line downstream.
                summaries.append((str(issue["key"]), flatten_lines(str(summary))))
            next_page_token = data.get("nextPageToken")
            if not next_page_token or data.get("isLast", True):
                break
        logger.info(
            "Read %d non-terminal issue summary(ies) for project %s.",
            len(summaries),
            self.project_key,
        )
        return summaries

    def search_waiting_issues_with_story_file(
        self,
        max_results: int = 200,
    ) -> list[tuple[str, str | None]]:
        """Return ``(issue_key, story_file_url)`` for every Waiting issue that
        carries a populated Story File field, scoped to this project.

        Used by the Waiting-set reconcile sweep. The JQL pins ``status`` to the
        discovered Waiting status and requires the Story File custom field to be
        non-empty, reusing the same ``shape.cf_story_file`` field-reference
        convention as :meth:`search_by_story_file_url`.

        Pagination follows the ``/search/jql`` endpoint's ``nextPageToken``
        contract. ``max_results`` is a documented hard bound (default 200): the
        Waiting set is small by construction, so the bound is a safety valve —
        if it is hit, a warning is logged and results are truncated rather than
        paging unboundedly.
        """
        if self.shape is None:
            raise RuntimeError("JiraClient.shape not set; call discover first")
        cf_story_file = self.shape.cf_story_file
        status_waiting = self.shape.status_waiting
        jql = (
            f"project = {self.project_key} "
            f'AND status = "{status_waiting}" '
            f"AND {cf_story_file} IS NOT EMPTY"
        )
        if self.dry_run:
            logger.info("[DRY RUN] Would search Waiting set JQL: %s", jql)
            return []

        results: list[tuple[str, str | None]] = []
        next_page_token: str | None = None
        # Atlassian deprecated /rest/api/3/search (GET) — 410 Gone after May 2025.
        # Replacement: /rest/api/3/search/jql (POST with JSON body + nextPageToken).
        while True:
            body: dict[str, Any] = {
                "jql": jql,
                "fields": [cf_story_file],
                "maxResults": max_results,
            }
            if next_page_token:
                body["nextPageToken"] = next_page_token
            data = self._post("/search/jql", body)
            for issue in data.get("issues", []):
                key = str(issue["key"])
                url = issue.get("fields", {}).get(cf_story_file)
                results.append((key, url if url is None else str(url)))
                if len(results) >= max_results:
                    logger.warning(
                        "Waiting-set reconcile sweep hit the hard bound of %d "
                        "issues; results truncated. The Waiting set is expected "
                        "to be small — investigate if this fires.",
                        max_results,
                    )
                    return results
            next_page_token = data.get("nextPageToken")
            if not next_page_token or data.get("isLast", True):
                break
        return results
