from __future__ import annotations

import json
import subprocess
import sys
from collections.abc import Callable, Mapping, Sequence
from typing import Any, TextIO

import requests

from bitfab.livekit_import import cloud_session_report
from bitfab.livekit_usage import CLOUD_TOKEN_METRIC

TRANSCRIPT_LIMIT = "10000"
METRICS_LIMIT = "20"
TOKEN_METRICS_LIMIT = "10000"
LIVEKIT_INTEGRATION_ATTRIBUTE = "_bitfab_livekit_integration"
OUTCOME_VERBS = {"created": "Imported", "updated": "Updated", "unchanged": "Kept"}


def run_lk(command: list[str]) -> Any:
    try:
        finished = subprocess.run(command, capture_output=True, text=True, check=False)
    except FileNotFoundError as error:
        raise ValueError(
            "Reading a LiveKit Cloud session needs the lk CLI. Install it and "
            "sign in with lk cloud auth."
        ) from error
    if finished.returncode != 0:
        raise ValueError(f"{' '.join(command)} failed: {finished.stderr.strip()}")
    try:
        return json.loads(finished.stdout)
    except ValueError as error:
        raise ValueError(f"{' '.join(command)} did not print JSON: {error}") from error


def _scope(project: str | None) -> list[str]:
    return ["--project", project] if project else []


def _metrics(
    session_id: str, project: str | None, limit: str, *options: str
) -> Mapping[str, Any] | None:
    try:
        metrics = run_lk(
            [
                "lk",
                "analytics",
                "session",
                "metrics",
                session_id,
                "--json",
                "--limit",
                limit,
                *options,
                *_scope(project),
            ]
        )
    except ValueError:
        return None
    return metrics if isinstance(metrics, Mapping) else None


def _warn_about_missing_items(
    transcript: Mapping[str, Any], session_id: str, stderr: TextIO
) -> None:
    page = transcript.get("pageInfo") or {}
    if page.get("hasMore"):
        print(
            f"[import] Warning: {session_id} has more than {TRANSCRIPT_LIMIT} "
            "transcript items, so only the first ones were imported.",
            file=stderr,
        )
    skipped = transcript.get("skippedRecords") or 0
    if skipped:
        print(
            f"[import] Warning: LiveKit could not read {skipped} items of "
            f"{session_id}'s transcript, so they are left out.",
            file=stderr,
        )


def read_cloud_session(
    session_id: str, project: str | None, stderr: TextIO = sys.stderr
) -> dict[str, Any]:
    transcript = run_lk(
        [
            "lk",
            "analytics",
            "session",
            "transcript",
            session_id,
            "--json",
            "--limit",
            TRANSCRIPT_LIMIT,
            *_scope(project),
        ]
    )
    status = transcript.get("dataStatus") or {}
    if status.get("state") == "DATA_STATE_SESSION_ACTIVE":
        raise ValueError(
            f"Session {session_id} is still running. Import it after it ends."
        )
    if status.get("state") == "DATA_STATE_SETTLING":
        wait = status.get("retryAfterSeconds") or 60
        raise ValueError(
            f"LiveKit is still writing the transcript of {session_id}. "
            f"Import it again in {wait} seconds."
        )
    if not transcript.get("items"):
        raise ValueError(f"LiveKit Cloud has no transcript for session {session_id}.")
    _warn_about_missing_items(transcript, session_id, stderr)
    session = run_lk(
        ["lk", "analytics", "session", "get", session_id, "--json", *_scope(project)]
    )
    return cloud_session_report(
        transcript,
        session,
        _metrics(session_id, project, METRICS_LIMIT),
        _metrics(
            session_id, project, TOKEN_METRICS_LIMIT, "--name", CLOUD_TOKEN_METRIC
        ),
    )


def list_cloud_sessions(
    *, since: str | None, room: str | None, limit: int, project: str | None
) -> list[str]:
    command = [
        "lk",
        "analytics",
        "session",
        "list",
        "--json",
        "--status",
        "closed",
        "--limit",
        str(limit),
    ]
    if since:
        command += ["--since", since]
    if room:
        command += ["--room", room]
    listed = run_lk([*command, *_scope(project)])
    items = listed.get("items") if isinstance(listed, Mapping) else None
    return [
        str(item["sessionId"])
        for item in (items if isinstance(items, list) else [])
        if isinstance(item, Mapping) and item.get("sessionId")
    ]


def call_entries(registry: Any) -> list[str]:
    return [
        name
        for name in registry.names
        if getattr(registry.get(name).fn, LIVEKIT_INTEGRATION_ATTRIBUTE, None)
        is not None
    ]


def livekit_integration(registry: Any, pipeline: str) -> Any:
    integration = getattr(
        registry.get(pipeline).fn, LIVEKIT_INTEGRATION_ATTRIBUTE, None
    )
    if integration is None:
        raise ValueError(
            f"Registry entry '{pipeline}' does not replay recorded LiveKit calls. "
            "Register what integration.simulate_call() returns and import "
            "through that entry. A run_call() entry runs scenarios, so it "
            "cannot replay an imported call."
        )
    return integration


def print_import(
    integration: Any, imported: Mapping[str, Any], source: str, stderr: TextIO
) -> None:
    verb = OUTCOME_VERBS.get(imported["outcome"], "Imported")
    print(
        f'[import] {verb} trace {imported["id"]} for "{integration._call_key}" '
        f"from {source}.",
        file=stderr,
    )
    if not imported["replayable"]:
        print(
            f"[import] The other party never spoke in {source}, so it "
            "cannot be replayed.",
            file=stderr,
        )


def import_every(
    sources: Sequence[str],
    import_one: Callable[[str], dict[str, Any]],
    source_field: str,
    stderr: TextIO,
) -> tuple[list[dict[str, Any]], list[dict[str, str]]]:
    imported: list[dict[str, Any]] = []
    failed: list[dict[str, str]] = []
    for source in sources:
        try:
            imported.append(import_one(source))
        except (ValueError, OSError, requests.RequestException) as error:
            print(f"[import] Could not import {source}: {error}", file=stderr)
            failed.append({source_field: source, "error": str(error)})
    if failed:
        print(
            f"[import] {len(failed)} of {len(sources)} calls were not "
            "imported: " + ", ".join(entry[source_field] for entry in failed),
            file=stderr,
        )
    return imported, failed


def import_cloud_session(
    integration: Any,
    session_id: str,
    *,
    project: str | None,
    stderr: TextIO,
    **options: Any,
) -> dict[str, Any]:
    imported = integration._import_call(
        read_cloud_session(session_id, project, stderr), **options
    )
    print_import(integration, imported, session_id, stderr)
    return {"session": session_id, **imported}


def import_cloud_sessions(
    integration: Any,
    session_ids: Sequence[str],
    *,
    project: str | None,
    stderr: TextIO,
    **options: Any,
) -> tuple[list[dict[str, Any]], list[dict[str, str]]]:
    def import_one(session_id: str) -> dict[str, Any]:
        return import_cloud_session(
            integration, session_id, project=project, stderr=stderr, **options
        )

    return import_every(session_ids, import_one, "session", stderr)
