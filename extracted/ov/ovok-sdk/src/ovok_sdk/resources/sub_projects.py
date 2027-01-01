"""The `ovok.projects.sub_projects` namespace and the result types of project moves."""

from __future__ import annotations

from typing import Literal, TypedDict

from ovok_sdk.http.client import HttpClient
from ovok_sdk.http.request import RequestOptions
from ovok_sdk.http.url import path_segment

SUB_PROJECTS_PATH = "v1/sub-project"


class _SubProjectCreatedRequired(TypedDict):
    success: Literal[True]


class SubProjectCreated(_SubProjectCreatedRequired, total=False):
    """A sub-project just made below the current project.

    Attributes:
        success: Always True.
        projectId: ID of the new project; only a client application caller gets it.
    """

    projectId: str


class SubProjectDeleted(TypedDict):
    """A deleted sub-project.

    Attributes:
        success: Always True.
    """

    success: Literal[True]


class SubProjectAdminClient(TypedDict):
    """A sub-project's admin client for its parent's admins; keep the secret on your server.

    Attributes:
        clientId: ID of the ClientApplication; sign in with `client_credentials`.
        clientSecret: Its secret.
        projectId: ID of the sub-project.
        tenantCode: Tenant code of the sub-project.
    """

    clientId: str
    clientSecret: str
    projectId: str
    tenantCode: str


class SubProjectList(TypedDict):
    """The current project's place in its tree.

    Attributes:
        currentProjectId: ID of the current project.
        parentProjectId: ID of its parent project; None for a top-level project.
        subProjectIds: IDs of its direct sub-projects.
    """

    currentProjectId: str
    parentProjectId: str | None
    subProjectIds: list[str]


class SubProjectOfTenantCode(TypedDict):
    """One of the current project's direct sub-projects, found by its tenant code.

    Attributes:
        projectId: ID of the sub-project.
        name: Its name.
        tenantCode: Its tenant code, in lower case.
    """

    projectId: str
    name: str
    tenantCode: str


class PractitionerAssignment(TypedDict):
    """A practitioner now in a sub-project: their membership, which moved with them.

    Attributes:
        practitionerId: ID of the practitioner.
        membershipId: ID of their membership.
        projectId: ID of the sub-project.
    """

    practitionerId: str
    membershipId: str
    projectId: str


class PatientAssignment(TypedDict):
    """A patient's move between two projects of one project tree.

    Attributes:
        moveId: ID of the move, or None when the patient was already in the target.
        patientId: ID of the patient.
        fromProjectId: ID of the project the patient moves from.
        toProjectId: ID of the project the patient moves to.
        status: "queued" and "moving" while it runs, "done" once everything moved, "failed" when it stopped.
        step: The step a running move is on, or None once it ended.
        error: Why a failed move stopped, or None.
        requestedAt: When the move was asked for (ISO 8601), or None.
        finishedAt: When the move ended (ISO 8601), or None while it runs.
    """

    moveId: str | None
    patientId: str
    fromProjectId: str
    toProjectId: str
    status: Literal["queued", "moving", "done", "failed"]
    step: str | None
    error: str | None
    requestedAt: str | None
    finishedAt: str | None


class SubProjectsResource:
    """The current project's direct sub-projects, for its admins.

    Created by `ovok.projects`; access it as `ovok.projects.sub_projects`.
    """

    def __init__(self, http: HttpClient) -> None:
        self._http = http

    def list(self, *, options: RequestOptions | None = None) -> SubProjectList:
        """List the current project's direct sub-projects, by ID. Calls `GET v1/sub-project`.

        Args:
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The current project, its parent and its sub-project IDs.
        """
        return self._http.get(SUB_PROJECTS_PATH, options=options)

    def create(self, name: str, *, options: RequestOptions | None = None) -> SubProjectCreated:
        """Create a sub-project below the current project, with its access policies and settings.

        Calls `POST v1/sub-project`.

        Args:
            name: The sub-project's name.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The result; `projectId` is there for a client application caller.
        """
        return self._http.post(SUB_PROJECTS_PATH, {"name": name}, options=options)

    def delete(self, sub_project_id: str, *, options: RequestOptions | None = None) -> SubProjectDeleted:
        """Delete an empty direct sub-project. Calls `DELETE v1/sub-project/{sub_project_id}`.

        Args:
            sub_project_id: The sub-project's ID.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The confirmation.

        Raises:
            OvokConflictError: The sub-project is not empty (409 `project_not_empty`).
        """
        return self._http.delete(_sub_project_path(sub_project_id), options=options)

    def find_by_tenant_code(self, tenant_code: str, *, options: RequestOptions | None = None) -> SubProjectOfTenantCode:
        """Find the direct sub-project holding a tenant code. Calls `GET v1/sub-project/tenant-code/{tenant_code}`.

        Args:
            tenant_code: The tenant code to look up.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The sub-project's ID, name and tenant code.

        Raises:
            OvokNotFoundError: No direct sub-project holds the code.
        """
        path = f"{SUB_PROJECTS_PATH}/tenant-code/{path_segment(tenant_code)}"
        return self._http.get(path, options=options)

    def issue_admin_client(
        self, sub_project_id: str, *, options: RequestOptions | None = None
    ) -> SubProjectAdminClient:
        """Get the sub-project's admin client, made on the first call. Calls `POST v1/sub-project/{id}/client`.

        Args:
            sub_project_id: The sub-project's ID.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The client ID and secret, so a server acts as admin inside the sub-project.
        """
        return self._http.post(f"{_sub_project_path(sub_project_id)}/client", options=options)

    def assign_practitioner(
        self,
        sub_project_id: str,
        practitioner_id: str,
        *,
        options: RequestOptions | None = None,
    ) -> PractitionerAssignment:
        """Move a practitioner of the current project into the sub-project.

        They keep their sign-in, with the sub-project's default policy and no access entries.
        Calls `PUT v1/sub-project/{id}/practitioner/{practitioner_id}`.

        Args:
            sub_project_id: The sub-project's ID.
            practitioner_id: The practitioner's ID.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The practitioner, their membership and the sub-project.

        Raises:
            OvokConflictError: The practitioner is a project admin (409 `practitioner_is_admin`).
        """
        path = f"{_sub_project_path(sub_project_id)}/practitioner/{path_segment(practitioner_id)}"
        return self._http.put(path, None, options=options)


def _sub_project_path(sub_project_id: str) -> str:
    return f"{SUB_PROJECTS_PATH}/{path_segment(sub_project_id)}"
