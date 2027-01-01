"""Platform administration: accounts, projects, locales, localizations and email templates."""

from __future__ import annotations

from collections.abc import Mapping
from functools import partial
from typing import Any, Literal, TypedDict

from ovok_sdk.http.client import HttpClient
from ovok_sdk.http.request import RequestOptions
from ovok_sdk.http.url import QueryParams, path_segment, to_query_string
from ovok_sdk.paging import Page, numbered_route_pages
from ovok_sdk.resources.sub_projects import PatientAssignment, SubProjectsResource

JsonObject = Mapping[str, Any]


class ProjectMember(TypedDict):
    """A project member as the member routes return it.

    Attributes:
        id: ID of the membership.
        email: Email address, or None.
        displayName: Display name, or None.
        firstName: First name, or None.
        lastName: Last name, or None.
        admin: Whether the member is an admin.
        profileType: Resource type of the member's profile, or None.
        profileId: ID of the member's profile, or None.
        pending: Whether the member has not set a password yet: an invite they have not taken up.
        invitedAt: ISO 8601 time of the invite, or None.
        emailVerified: Whether the user confirmed their email, or None when unknown.
    """

    id: str
    email: str | None
    displayName: str | None
    firstName: str | None
    lastName: str | None
    admin: bool
    profileType: Literal["Practitioner", "Patient", "RelatedPerson"] | None
    profileId: str | None
    pending: bool
    invitedAt: str | None
    emailVerified: bool | None


class ProjectAdmins(TypedDict):
    """The current project's admins.

    Attributes:
        total: How many admins the project has.
        members: The admins.
    """

    total: int
    members: list[ProjectMember]


class AccountsResource:
    """The signed-in user's accounts; access it as `ovok.accounts`.

    Args:
        http: The client's HTTP client.
    """

    def __init__(self, http: HttpClient) -> None:
        self._http = http

    def list(self, *, options: RequestOptions | None = None) -> Any:
        """List the accounts the signed-in user can access.

        Args:
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The accounts.
        """
        return self._http.get("accounts", options=options)


class ProjectFeaturesResource:
    """The current project's features; access it as `ovok.projects.features`.

    Args:
        http: The client's HTTP client.
    """

    def __init__(self, http: HttpClient) -> None:
        self._http = http

    def retrieve(self, *, options: RequestOptions | None = None) -> Any:
        """Read the current project's features.

        Args:
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The project's features.
        """
        return self._http.get("v1/projects/me/features", options=options)

    def update(self, features: list[Any], *, options: RequestOptions | None = None) -> Any:
        """Replace the current project's features.

        Args:
            features: The full feature list.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The updated features.
        """
        return self._http.patch("v1/projects/me/features", {"features": features}, options=options)


class ProjectSettingsResource:
    """The current project's settings; access it as `ovok.projects.settings`.

    Args:
        http: The client's HTTP client.
    """

    PATH = "v1/project/settings"

    def __init__(self, http: HttpClient) -> None:
        self._http = http

    def retrieve(self, *, options: RequestOptions | None = None) -> Any:
        """Read the project's settings.

        Args:
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The settings.
        """
        return self._http.get(self.PATH, options=options)

    def update(self, key: str, enabled: bool, *, options: RequestOptions | None = None) -> Any:
        """Turn an on/off setting on or off.

        Args:
            key: The setting key.
            enabled: The new state.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The updated setting.
        """
        return self._http.put(f"{self.PATH}/{path_segment(key)}", {"enabled": enabled}, options=options)

    def update_text(self, key: str, value: str | None, *, options: RequestOptions | None = None) -> Any:
        """Set or clear a text setting.

        Args:
            key: The setting key.
            value: The new value, or None to clear it.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The updated setting.
        """
        return self._http.put(f"{self.PATH}/values/{path_segment(key)}", {"value": value}, options=options)


class ProjectsResource:
    """Administered projects, and the current project's features and settings.

    Created by `Ovok`; access it as `ovok.projects`.
    """

    PATH = "v1/projects"
    TEAM_MEMBERS_PATH = "v1/saas/members"

    def __init__(self, http: HttpClient) -> None:
        self._http = http
        self.features = ProjectFeaturesResource(http)
        self.settings = ProjectSettingsResource(http)
        self.sub_projects = SubProjectsResource(http)

    def list(self, query: QueryParams | None = None, *, options: RequestOptions | None = None) -> Page[Any]:
        """List the projects the signed-in user administers.

        Args:
            query: Optional query parameters; `page` is the 0-based first page.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            A page of projects that loads later pages on demand.
        """
        return numbered_route_pages(partial(self._http.get, options=options), self.PATH, query or {})

    def assign_patient_to_project(
        self, patient_id: str, project_id: str, *, options: RequestOptions | None = None
    ) -> PatientAssignment:
        """Move a patient, with their records, account and Signals history, into another project of the tree.

        The move runs in the background: the result says where it stands.
        Calls `PUT v1/patient/{patient_id}/assign/project`.

        Args:
            patient_id: The patient's ID.
            project_id: The project to move to.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The move and its status.
        """
        return self._http.put(_patient_assignment_path(patient_id), {"projectId": project_id}, options=options)

    def retrieve_patient_assignment(
        self, patient_id: str, *, options: RequestOptions | None = None
    ) -> PatientAssignment:
        """Read a patient's latest move and where it stands. Calls `GET v1/patient/{patient_id}/assign/project`.

        Args:
            patient_id: The patient's ID.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The move and its status.
        """
        return self._http.get(_patient_assignment_path(patient_id), options=options)

    def list_team_members(self, *, options: RequestOptions | None = None) -> ProjectAdmins:
        """List the project's admins. Calls `GET v1/saas/members`.

        Args:
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The admin count and the admins.
        """
        return self._http.get(self.TEAM_MEMBERS_PATH, options=options)

    def invite_team_member(self, body: JsonObject, *, options: RequestOptions | None = None) -> Any:
        """Invite a team member to the current project: an admin, or with `access` a member limited to it.

        Calls `POST v1/saas/members`.

        Args:
            body: `email`, `firstName`, `lastName` and optional `access` entries.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The invited member, with `existingAccount`.
        """
        return self._http.post(self.TEAM_MEMBERS_PATH, body, options=options)

    def retrieve_team_member(self, membership_id: str, *, options: RequestOptions | None = None) -> Any:
        """Read a team member. Calls `GET v1/saas/members/{membership_id}`.

        Args:
            membership_id: The membership's ID.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The member.
        """
        return self._http.get(f"{self.TEAM_MEMBERS_PATH}/{path_segment(membership_id)}", options=options)

    def update_team_member(
        self, membership_id: str, body: JsonObject, *, options: RequestOptions | None = None
    ) -> ProjectMember:
        """Make a team member an admin or not; the last admin cannot stop being one.

        A former admin with no access entries keeps the project's default practitioner policy.
        Calls `PATCH v1/saas/members/{membership_id}`.

        Args:
            membership_id: The membership's ID.
            body: `admin`, whether the member is an admin.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The member.
        """
        return self._http.patch(f"{self.TEAM_MEMBERS_PATH}/{path_segment(membership_id)}", body, options=options)

    def resend_team_member_invite(self, membership_id: str, *, options: RequestOptions | None = None) -> None:
        """Email a team member who has not set a password their invite again; the link before stops working.

        Calls `POST v1/saas/members/{membership_id}/invite`.

        Args:
            membership_id: The membership's ID.
            options: Per-request options; `timeout` overrides the client's.
        """
        self._http.post(f"{self.TEAM_MEMBERS_PATH}/{path_segment(membership_id)}/invite", options=options)

    def remove_team_member(self, membership_id: str, *, options: RequestOptions | None = None) -> None:
        """Remove a team member and end their sessions; the last admin cannot go.

        Calls `DELETE v1/saas/members/{membership_id}`.

        Args:
            membership_id: The membership's ID.
            options: Per-request options; `timeout` overrides the client's.
        """
        self._http.delete(f"{self.TEAM_MEMBERS_PATH}/{path_segment(membership_id)}", options=options)

    def set_practitioner_access(
        self, practitioner_id: str, body: JsonObject, *, options: RequestOptions | None = None
    ) -> None:
        """Replace a practitioner's access entries in the current project; their base policy and admin flag stay.

        Calls `PUT v1/projects/me/practitioners/{practitioner_id}/access`.

        Args:
            practitioner_id: The practitioner's ID.
            body: `access` entries, and `versionId` as read to guard against concurrent changes.
            options: Per-request options; `timeout` overrides the client's.
        """
        path = f"{self.PATH}/me/practitioners/{path_segment(practitioner_id)}/access"
        self._http.put(path, body, options=options)


class LocalesResource:
    """The project's enabled locales; access it as `ovok.locales`.

    Args:
        http: The client's HTTP client.
    """

    PATH = "locales"

    def __init__(self, http: HttpClient) -> None:
        self._http = http

    def retrieve(self, *, options: RequestOptions | None = None) -> Any:
        """Read the project's locales.

        Args:
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The locales.
        """
        return self._http.get(self.PATH, options=options)

    def update(self, locales: JsonObject, *, options: RequestOptions | None = None) -> Any:
        """Update the project's locales.

        Args:
            locales: The locale fields to change.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The updated locales.
        """
        return self._http.patch(self.PATH, locales, options=options)


class I18nextResource:
    """Localizations as i18next documents; access it as `ovok.localizations.i18next`.

    Args:
        http: The client's HTTP client.
    """

    def __init__(self, http: HttpClient) -> None:
        self._http = http

    def retrieve(self, language: str, *, options: RequestOptions | None = None) -> Any:
        """Read a language's localizations as one i18next document.

        Args:
            language: The language code, such as `"en"`.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The i18next document.
        """
        return self._http.get(f"localization/i18next/{path_segment(language)}", options=options)

    def update(self, language: str, document: JsonObject, *, options: RequestOptions | None = None) -> None:
        """Update a language's localizations from an i18next document.

        Args:
            language: The language code.
            document: The i18next document.
            options: Per-request options; `timeout` overrides the client's.
        """
        self._http.patch(f"localization/i18next/{path_segment(language)}", document, options=options)


class LocalizationsResource:
    """The project's localization entries by language and key.

    Created by `Ovok`; access it as `ovok.localizations`.
    """

    def __init__(self, http: HttpClient) -> None:
        self._http = http
        self.i18next = I18nextResource(http)

    def list(self, language: str, query: QueryParams | None = None, *, options: RequestOptions | None = None) -> Any:
        """List a language's localization entries.

        Args:
            language: The language code.
            query: Optional query parameters passed to the API.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The entries.
        """
        path = f"localization/{path_segment(language)}{to_query_string(query or {})}"
        return self._http.get(path, options=options)

    def retrieve(self, language: str, key: str, *, options: RequestOptions | None = None) -> Any:
        """Read one localization entry.

        Args:
            language: The language code.
            key: The entry key.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The entry.
        """
        return self._http.get(_localization_entry_path(language, key), options=options)

    def update(self, language: str, key: str, body: JsonObject, *, options: RequestOptions | None = None) -> Any:
        """Create or replace one localization entry.

        Args:
            language: The language code.
            key: The entry key.
            body: The entry as the API takes it.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The stored entry.
        """
        return self._http.put(_localization_entry_path(language, key), body, options=options)

    def delete(self, language: str, key: str, *, options: RequestOptions | None = None) -> None:
        """Delete one localization entry.

        Args:
            language: The language code.
            key: The entry key.
            options: Per-request options; `timeout` overrides the client's.
        """
        self._http.delete(_localization_entry_path(language, key), options=options)


class EmailTemplatesResource:
    """The project's email templates; access it as `ovok.email.templates`.

    Args:
        http: The client's HTTP client.
    """

    def __init__(self, http: HttpClient) -> None:
        self._http = http

    def list(self, *, options: RequestOptions | None = None) -> Any:
        """List the project's email templates.

        Args:
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The templates.
        """
        return self._http.get("v1/email/templates", options=options)


class EmailResource:
    """Project email settings.

    Created by `Ovok`; access it as `ovok.email`.
    """

    def __init__(self, http: HttpClient) -> None:
        self.templates = EmailTemplatesResource(http)


def _patient_assignment_path(patient_id: str) -> str:
    return f"v1/patient/{path_segment(patient_id)}/assign/project"


def _item_path(base: str, identifier: str) -> str:
    return f"{base}/{path_segment(identifier)}"


def _localization_entry_path(language: str, key: str) -> str:
    return _item_path(f"localization/{path_segment(language)}", key)
