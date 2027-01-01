from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, BinaryIO, TextIO, TYPE_CHECKING, Generator

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

from ..models.settings_summary_theme import SettingsSummaryTheme
from ..types import UNSET, Unset
from typing import cast






T = TypeVar("T", bound="SettingsSummary")



@_attrs_define
class SettingsSummary:
    """ The signed-in user's settings as `GET /api/v1/settings/summary` and the
    `get_settings` MCP tool return them: every field of
    SettingsResponse, plus `webhookConfigured`. No forge token appears.
    Field meanings are those of the same-named
    SettingsResponse properties.

        Attributes:
            github_app_configured (bool):
            github_app_installed (bool):
            forgejo_url (str):
            forgejo_o_auth_connected (bool):
            github_o_auth_configured (bool):
            github_o_auth_connected (bool):
            github_login (str):
            forgejo_login (str):
            webhook_configured (bool): Whether this user's webhook token and secret exist. They are
                created the first time the Settings page reads
                `GET /api/v1/settings`, never by this read, so this is false for a
                user who has not opened Settings yet.
            renovate_rebase_label (str):
            renovate_authors (list[str]):
            bot_rebase_label (str):
            bot_authors (list[str]):
            hide_dependency_dashboard (bool):
            ignored_titles (list[str]):
            ignored_title_counts (list[int | None]):
            forgejo_skipped_avatar_hosts (list[str]): Other hosts a Forgejo avatar was refused for lately: the image
                proxy fetches from the saved instance and from Gravatar and
                Libravatar's own hosts, so an avatar on any other host is skipped
                and the page shows an initial.
                Lowercase, sorted, at most eight, and never the instance's own
                host. A host is listed while its avatars keep being asked for and
                drops off after about ten minutes without one, so the list is
                empty when nothing is skipped, or no Forgejo account is linked.
                Held in memory: a restart empties it.
            theme (SettingsSummaryTheme):
            timezone (str):
            forgejo_o_auth_needs_sign_in (bool | Unset):
            github_o_auth_needs_sign_in (bool | Unset):
            forgejo_notifications (bool | Unset):
            forgejo_sign_in_enabled (bool | Unset):
            github_sign_in_enabled (bool | Unset):
            forgejo_avatar_url (str | Unset): Where the linked Forgejo account's picture is, as the instance gave
                it. Load it through `GET /api/v1/images?kind=avatar`. Absent when no
                account is linked, and until the address has been read.
            github_avatar_url (str | Unset): `forgejoAvatarUrl` for the linked GitHub account.
     """

    github_app_configured: bool
    github_app_installed: bool
    forgejo_url: str
    forgejo_o_auth_connected: bool
    github_o_auth_configured: bool
    github_o_auth_connected: bool
    github_login: str
    forgejo_login: str
    webhook_configured: bool
    renovate_rebase_label: str
    renovate_authors: list[str]
    bot_rebase_label: str
    bot_authors: list[str]
    hide_dependency_dashboard: bool
    ignored_titles: list[str]
    ignored_title_counts: list[int | None]
    forgejo_skipped_avatar_hosts: list[str]
    theme: SettingsSummaryTheme
    timezone: str
    forgejo_o_auth_needs_sign_in: bool | Unset = UNSET
    github_o_auth_needs_sign_in: bool | Unset = UNSET
    forgejo_notifications: bool | Unset = UNSET
    forgejo_sign_in_enabled: bool | Unset = UNSET
    github_sign_in_enabled: bool | Unset = UNSET
    forgejo_avatar_url: str | Unset = UNSET
    github_avatar_url: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)





    def to_dict(self) -> dict[str, Any]:
        github_app_configured = self.github_app_configured

        github_app_installed = self.github_app_installed

        forgejo_url = self.forgejo_url

        forgejo_o_auth_connected = self.forgejo_o_auth_connected

        github_o_auth_configured = self.github_o_auth_configured

        github_o_auth_connected = self.github_o_auth_connected

        github_login = self.github_login

        forgejo_login = self.forgejo_login

        webhook_configured = self.webhook_configured

        renovate_rebase_label = self.renovate_rebase_label

        renovate_authors = self.renovate_authors



        bot_rebase_label = self.bot_rebase_label

        bot_authors = self.bot_authors



        hide_dependency_dashboard = self.hide_dependency_dashboard

        ignored_titles = self.ignored_titles



        ignored_title_counts = []
        for ignored_title_counts_item_data in self.ignored_title_counts:
            ignored_title_counts_item: int | None
            ignored_title_counts_item = ignored_title_counts_item_data
            ignored_title_counts.append(ignored_title_counts_item)



        forgejo_skipped_avatar_hosts = self.forgejo_skipped_avatar_hosts



        theme = self.theme.value

        timezone = self.timezone

        forgejo_o_auth_needs_sign_in = self.forgejo_o_auth_needs_sign_in

        github_o_auth_needs_sign_in = self.github_o_auth_needs_sign_in

        forgejo_notifications = self.forgejo_notifications

        forgejo_sign_in_enabled = self.forgejo_sign_in_enabled

        github_sign_in_enabled = self.github_sign_in_enabled

        forgejo_avatar_url = self.forgejo_avatar_url

        github_avatar_url = self.github_avatar_url


        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({
            "githubAppConfigured": github_app_configured,
            "githubAppInstalled": github_app_installed,
            "forgejoUrl": forgejo_url,
            "forgejoOAuthConnected": forgejo_o_auth_connected,
            "githubOAuthConfigured": github_o_auth_configured,
            "githubOAuthConnected": github_o_auth_connected,
            "githubLogin": github_login,
            "forgejoLogin": forgejo_login,
            "webhookConfigured": webhook_configured,
            "renovateRebaseLabel": renovate_rebase_label,
            "renovateAuthors": renovate_authors,
            "botRebaseLabel": bot_rebase_label,
            "botAuthors": bot_authors,
            "hideDependencyDashboard": hide_dependency_dashboard,
            "ignoredTitles": ignored_titles,
            "ignoredTitleCounts": ignored_title_counts,
            "forgejoSkippedAvatarHosts": forgejo_skipped_avatar_hosts,
            "theme": theme,
            "timezone": timezone,
        })
        if forgejo_o_auth_needs_sign_in is not UNSET:
            field_dict["forgejoOAuthNeedsSignIn"] = forgejo_o_auth_needs_sign_in
        if github_o_auth_needs_sign_in is not UNSET:
            field_dict["githubOAuthNeedsSignIn"] = github_o_auth_needs_sign_in
        if forgejo_notifications is not UNSET:
            field_dict["forgejoNotifications"] = forgejo_notifications
        if forgejo_sign_in_enabled is not UNSET:
            field_dict["forgejoSignInEnabled"] = forgejo_sign_in_enabled
        if github_sign_in_enabled is not UNSET:
            field_dict["githubSignInEnabled"] = github_sign_in_enabled
        if forgejo_avatar_url is not UNSET:
            field_dict["forgejoAvatarUrl"] = forgejo_avatar_url
        if github_avatar_url is not UNSET:
            field_dict["githubAvatarUrl"] = github_avatar_url

        return field_dict



    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        github_app_configured = d.pop("githubAppConfigured")

        github_app_installed = d.pop("githubAppInstalled")

        forgejo_url = d.pop("forgejoUrl")

        forgejo_o_auth_connected = d.pop("forgejoOAuthConnected")

        github_o_auth_configured = d.pop("githubOAuthConfigured")

        github_o_auth_connected = d.pop("githubOAuthConnected")

        github_login = d.pop("githubLogin")

        forgejo_login = d.pop("forgejoLogin")

        webhook_configured = d.pop("webhookConfigured")

        renovate_rebase_label = d.pop("renovateRebaseLabel")

        renovate_authors = cast(list[str], d.pop("renovateAuthors"))


        bot_rebase_label = d.pop("botRebaseLabel")

        bot_authors = cast(list[str], d.pop("botAuthors"))


        hide_dependency_dashboard = d.pop("hideDependencyDashboard")

        ignored_titles = cast(list[str], d.pop("ignoredTitles"))


        ignored_title_counts = []
        _ignored_title_counts = d.pop("ignoredTitleCounts")
        for ignored_title_counts_item_data in (_ignored_title_counts):
            def _parse_ignored_title_counts_item(data: object) -> int | None:
                if data is None:
                    return data
                return cast(int | None, data)

            ignored_title_counts_item = _parse_ignored_title_counts_item(ignored_title_counts_item_data)

            ignored_title_counts.append(ignored_title_counts_item)


        forgejo_skipped_avatar_hosts = cast(list[str], d.pop("forgejoSkippedAvatarHosts"))


        theme = SettingsSummaryTheme(d.pop("theme"))




        timezone = d.pop("timezone")

        forgejo_o_auth_needs_sign_in = d.pop("forgejoOAuthNeedsSignIn", UNSET)

        github_o_auth_needs_sign_in = d.pop("githubOAuthNeedsSignIn", UNSET)

        forgejo_notifications = d.pop("forgejoNotifications", UNSET)

        forgejo_sign_in_enabled = d.pop("forgejoSignInEnabled", UNSET)

        github_sign_in_enabled = d.pop("githubSignInEnabled", UNSET)

        forgejo_avatar_url = d.pop("forgejoAvatarUrl", UNSET)

        github_avatar_url = d.pop("githubAvatarUrl", UNSET)

        settings_summary = cls(
            github_app_configured=github_app_configured,
            github_app_installed=github_app_installed,
            forgejo_url=forgejo_url,
            forgejo_o_auth_connected=forgejo_o_auth_connected,
            github_o_auth_configured=github_o_auth_configured,
            github_o_auth_connected=github_o_auth_connected,
            github_login=github_login,
            forgejo_login=forgejo_login,
            webhook_configured=webhook_configured,
            renovate_rebase_label=renovate_rebase_label,
            renovate_authors=renovate_authors,
            bot_rebase_label=bot_rebase_label,
            bot_authors=bot_authors,
            hide_dependency_dashboard=hide_dependency_dashboard,
            ignored_titles=ignored_titles,
            ignored_title_counts=ignored_title_counts,
            forgejo_skipped_avatar_hosts=forgejo_skipped_avatar_hosts,
            theme=theme,
            timezone=timezone,
            forgejo_o_auth_needs_sign_in=forgejo_o_auth_needs_sign_in,
            github_o_auth_needs_sign_in=github_o_auth_needs_sign_in,
            forgejo_notifications=forgejo_notifications,
            forgejo_sign_in_enabled=forgejo_sign_in_enabled,
            github_sign_in_enabled=github_sign_in_enabled,
            forgejo_avatar_url=forgejo_avatar_url,
            github_avatar_url=github_avatar_url,
        )


        settings_summary.additional_properties = d
        return settings_summary

    @property
    def additional_keys(self) -> list[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> Any:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: Any) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties
