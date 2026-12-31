"""VersionsResource (client.versions, typed reads) and VersionsMixin, Client's methods: the saved versions of a
notes document (a project's, an experiment's, a run's, a sub-note's), restoring one, and an Overview page's (twins:
app/projects/notes, app/projects/experiments/versions, app/generation/overviews)."""

from __future__ import annotations

from typing import Any

from probe.generated.api_paths import (
    PROJECT_EXPERIMENT_NOTES_VERSION,
    PROJECT_EXPERIMENT_NOTES_VERSIONS,
    PROJECT_EXPERIMENT_NOTES_VERSION_RESTORE,
    PROJECT_EXPERIMENT_OVERVIEW_VERSION,
    PROJECT_EXPERIMENT_OVERVIEW_VERSIONS,
    PROJECT_NOTES_VERSION,
    PROJECT_NOTES_VERSIONS,
    PROJECT_NOTES_VERSION_RESTORE,
    PROJECT_OVERVIEW_VERSION,
    PROJECT_OVERVIEW_VERSIONS,
    RUN_NOTES_VERSION,
    RUN_NOTES_VERSIONS,
    RUN_NOTES_VERSION_RESTORE,
    SUB_NOTE_VERSION,
    SUB_NOTE_VERSIONS,
    SUB_NOTE_VERSION_RESTORE,
)

from .....generated.sdk_models import NoteVersionsOut, OverviewVersionOut, OverviewVersionsOut
from ...resource import Resource


def _build_page_query(before: int | None, limit: int | None) -> dict[str, Any] | None:
    """`before` (a version number) and `limit`, without the unset one."""
    return {key: value for key, value in {"before": before, "limit": limit}.items() if value is not None} or None


#: The server feature of a restore that takes `base_version`.
RESTORE_BASE_FEATURE = "note_restore_base_version"


def make_restore_body(client: Any, base_version: int | None) -> dict:
    """A restore's body. ``base_version``: the version the note was read at, so the server refuses (409) one saved
    since. A server that would drop it, and restore over that save, is never asked."""
    if base_version is None:
        return {}
    client.require_restore_base()
    return {"base_version": base_version}


class VersionsMixin:
    """Part of Client: its methods run with `self` the Client; compose() folds them into Client."""

    def require_restore_base(self) -> None:
        """Raise unless this server's note restores take ``base_version``. Asked once per client."""
        self._require_feature(RESTORE_BASE_FEATURE, "this Probe server cannot check whether someone saved the note "
                                                    "since you read it, so nothing was restored")

    # -- notes history -------------------------------------------------------
    def list_project_note_versions(self, project_id: str, *, before: int | None = None, limit: int | None = None) -> dict:
        """``GET /v1/projects/{id}/notes/versions``: a project's notes versions, newest first."""
        return self.transport.get(PROJECT_NOTES_VERSIONS.format(entity_id=project_id), params=_build_page_query(before, limit))

    def get_project_note_version(self, project_id: str, version: int) -> dict:
        """``GET /v1/projects/{id}/notes/versions/{n}``: one saved version of a project's notes."""
        return self.transport.get(PROJECT_NOTES_VERSION.format(entity_id=project_id, version=version))

    def list_experiment_note_versions(
        self, experiment_id: str, *, project_id: str | None = None, before: int | None = None, limit: int | None = None
    ) -> dict:
        """``GET /v1/projects/{P}/experiments/{E}/notes/versions``: an experiment's notes versions, newest first."""
        return self._on_experiment(
            lambda p, e: self.transport.get(PROJECT_EXPERIMENT_NOTES_VERSIONS.format(project_ref=p, experiment_ref=e),
                                            params=_build_page_query(before, limit)),
            experiment_id,
            project_id,
        )

    def get_experiment_note_version(self, experiment_id: str, version: int, *, project_id: str | None = None) -> dict:
        """``GET /v1/projects/{P}/experiments/{E}/notes/versions/{n}``: one saved version of an experiment's notes."""
        return self._on_experiment(
            lambda p, e: self.transport.get(PROJECT_EXPERIMENT_NOTES_VERSION.format(project_ref=p, experiment_ref=e, version=version)),
            experiment_id,
            project_id,
        )

    def list_run_note_versions(self, run_id: str, *, before: int | None = None, limit: int | None = None) -> dict:
        """``GET /v1/runs/{id}/notes/versions``: a run's notes versions, newest first."""
        return self.transport.get(RUN_NOTES_VERSIONS.format(entity_id=run_id), params=_build_page_query(before, limit))

    def get_run_note_version(self, run_id: str, version: int) -> dict:
        """``GET /v1/runs/{id}/notes/versions/{n}``: one saved version of a run's notes."""
        return self.transport.get(RUN_NOTES_VERSION.format(entity_id=run_id, version=version))

    def list_sub_note_versions(self, sub_note_id: str, *, before: int | None = None, limit: int | None = None) -> dict:
        """``GET /v1/sub-notes/{id}/versions``: a sub-note's versions, newest first."""
        return self.transport.get(SUB_NOTE_VERSIONS.format(sub_note_id=sub_note_id), params=_build_page_query(before, limit))

    def get_sub_note_version(self, sub_note_id: str, version: int) -> dict:
        """``GET /v1/sub-notes/{id}/versions/{n}``: one saved version of a sub-note."""
        return self.transport.get(SUB_NOTE_VERSION.format(sub_note_id=sub_note_id, version=version))

    # A restore writes the old text as the note's NEXT version, so it erases nothing and is undone the same way. Strict:
    # a restore that waited in the outbox would land on whatever the note says by then. `base_version`: `make_restore_body`.
    def restore_project_note_version(self, project_id: str, version: int, *, base_version: int | None = None) -> dict:
        """``POST /v1/projects/{id}/notes/versions/{n}/restore``: put a project's notes back to a saved version."""
        return self.send("POST", PROJECT_NOTES_VERSION_RESTORE.format(entity_id=project_id, version=version),
                         make_restore_body(self, base_version), strict=True)

    def restore_experiment_note_version(
        self, experiment_id: str, version: int, *, project_id: str | None = None, base_version: int | None = None
    ) -> dict:
        """``POST /v1/projects/{P}/experiments/{E}/notes/versions/{n}/restore``: put an experiment's notes back to a
        saved version."""
        body = make_restore_body(self, base_version)
        return self._on_experiment(
            lambda p, e: self.send("POST", PROJECT_EXPERIMENT_NOTES_VERSION_RESTORE.format(project_ref=p, experiment_ref=e, version=version), body,
                                   strict=True),
            experiment_id,
            project_id,
        )

    def restore_run_note_version(self, run_id: str, version: int, *, base_version: int | None = None) -> dict:
        """``POST /v1/runs/{id}/notes/versions/{n}/restore``: put a run's notes back to a saved version."""
        return self.send("POST", RUN_NOTES_VERSION_RESTORE.format(entity_id=run_id, version=version),
                         make_restore_body(self, base_version), strict=True)

    def restore_sub_note_version(self, sub_note_id: str, version: int, *, base_version: int | None = None) -> dict:
        """``POST /v1/sub-notes/{id}/versions/{n}/restore``: put a sub-note back to a saved version."""
        return self.send("POST", SUB_NOTE_VERSION_RESTORE.format(sub_note_id=sub_note_id, version=version),
                         make_restore_body(self, base_version), strict=True)

    # -- Overview page history -----------------------------------------------
    def list_project_overview_versions(
        self, project_id: str, *, before: int | None = None, limit: int | None = None
    ) -> dict:
        """``GET /v1/projects/{id}/overview/versions``: a project's Overview page versions, newest first."""
        return self.transport.get(PROJECT_OVERVIEW_VERSIONS.format(project_id=project_id), params=_build_page_query(before, limit))

    def get_project_overview_version(self, project_id: str, version: int) -> dict:
        """``GET /v1/projects/{id}/overview/versions/{n}``: one saved version of a project's Overview page."""
        return self.transport.get(PROJECT_OVERVIEW_VERSION.format(project_id=project_id, version=version))

    def list_experiment_overview_versions(
        self, experiment_id: str, *, project_id: str | None = None, before: int | None = None, limit: int | None = None
    ) -> dict:
        """``GET /v1/projects/{P}/experiments/{E}/overview/versions``: an experiment's Overview page versions."""
        return self._on_experiment(
            lambda p, e: self.transport.get(PROJECT_EXPERIMENT_OVERVIEW_VERSIONS.format(project_ref=p, experiment_ref=e),
                                            params=_build_page_query(before, limit)),
            experiment_id,
            project_id,
        )

    def get_experiment_overview_version(
        self, experiment_id: str, version: int, *, project_id: str | None = None
    ) -> dict:
        """``GET /v1/projects/{P}/experiments/{E}/overview/versions/{n}``: one saved experiment Overview page."""
        return self._on_experiment(
            lambda p, e: self.transport.get(PROJECT_EXPERIMENT_OVERVIEW_VERSION.format(project_ref=p, experiment_ref=e, version=version)),
            experiment_id,
            project_id,
        )


class VersionsResource(Resource):
    """`client.versions`: typed history reads. One saved notes version is a plain dict (the server names no model)."""

    __slots__ = ()

    def list_project_notes(self, project_id: str, *, before: int | None = None, limit: int | None = None) -> NoteVersionsOut:
        """`Client.list_project_note_versions` as a `NoteVersionsOut`."""
        return self._to_model(NoteVersionsOut, self._client.list_project_note_versions(project_id, before=before, limit=limit))

    def list_experiment_notes(
        self, experiment_id: str, *, project_id: str | None = None, before: int | None = None, limit: int | None = None
    ) -> NoteVersionsOut:
        """`Client.list_experiment_note_versions` as a `NoteVersionsOut`."""
        return self._to_model(NoteVersionsOut, self._client.list_experiment_note_versions(
            experiment_id, project_id=project_id, before=before, limit=limit))

    def list_run_notes(self, run_id: str, *, before: int | None = None, limit: int | None = None) -> NoteVersionsOut:
        """`Client.list_run_note_versions` as a `NoteVersionsOut`."""
        return self._to_model(NoteVersionsOut, self._client.list_run_note_versions(run_id, before=before, limit=limit))

    def list_sub_note(self, sub_note_id: str, *, before: int | None = None, limit: int | None = None) -> NoteVersionsOut:
        """`Client.list_sub_note_versions` as a `NoteVersionsOut`."""
        return self._to_model(NoteVersionsOut, self._client.list_sub_note_versions(sub_note_id, before=before, limit=limit))

    def list_project_overview(
        self, project_id: str, *, before: int | None = None, limit: int | None = None
    ) -> OverviewVersionsOut:
        """`Client.list_project_overview_versions` as an `OverviewVersionsOut`."""
        return self._to_model(OverviewVersionsOut, self._client.list_project_overview_versions(
            project_id, before=before, limit=limit))

    def get_project_overview(self, project_id: str, version: int) -> OverviewVersionOut:
        """`Client.get_project_overview_version` as an `OverviewVersionOut`."""
        return self._to_model(OverviewVersionOut, self._client.get_project_overview_version(project_id, version))

    def list_experiment_overview(
        self, experiment_id: str, *, project_id: str | None = None, before: int | None = None, limit: int | None = None
    ) -> OverviewVersionsOut:
        """`Client.list_experiment_overview_versions` as an `OverviewVersionsOut`."""
        return self._to_model(OverviewVersionsOut, self._client.list_experiment_overview_versions(
            experiment_id, project_id=project_id, before=before, limit=limit))

    def get_experiment_overview(
        self, experiment_id: str, version: int, *, project_id: str | None = None
    ) -> OverviewVersionOut:
        """`Client.get_experiment_overview_version` as an `OverviewVersionOut`."""
        return self._to_model(OverviewVersionOut, self._client.get_experiment_overview_version(
            experiment_id, version, project_id=project_id))
