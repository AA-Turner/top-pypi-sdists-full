from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.admin_word_press_compat_run_status import AdminWordPressCompatRunStatus

if TYPE_CHECKING:
    from ..models.admin_word_press_compat_plugin import AdminWordPressCompatPlugin


T = TypeVar("T", bound="AdminWordPressCompatRetest")


@_attrs_define
class AdminWordPressCompatRetest:
    """
    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        wp_version (str):  Example: 7.1.
        latest (bool): wordpress.org named this the current stable release when last offered.
        status (AdminWordPressCompatRunStatus): `passed` only when every plugin's job succeeded. `error` means three
            attempts ended without a per-plugin verdict — not a pass.
        failing_plugins (list[str]):
        plugins (list[AdminWordPressCompatPlugin]):
        ci_run_url (str):
        detail (str): Why the last attempt produced no verdict, when it did not.
        attempts (int):
        last_offered_at (datetime.datetime | None):
        dispatched_at (datetime.datetime | None):
        finished_at (datetime.datetime | None):
        already_running (bool):
    """

    id: UUID
    wp_version: str
    latest: bool
    status: AdminWordPressCompatRunStatus
    failing_plugins: list[str]
    plugins: list[AdminWordPressCompatPlugin]
    ci_run_url: str
    detail: str
    attempts: int
    last_offered_at: datetime.datetime | None
    dispatched_at: datetime.datetime | None
    finished_at: datetime.datetime | None
    already_running: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        wp_version = self.wp_version

        latest = self.latest

        status = self.status.value

        failing_plugins = self.failing_plugins

        plugins = []
        for plugins_item_data in self.plugins:
            plugins_item = plugins_item_data.to_dict()
            plugins.append(plugins_item)

        ci_run_url = self.ci_run_url

        detail = self.detail

        attempts = self.attempts

        last_offered_at: None | str
        if isinstance(self.last_offered_at, datetime.datetime):
            last_offered_at = self.last_offered_at.isoformat()
        else:
            last_offered_at = self.last_offered_at

        dispatched_at: None | str
        if isinstance(self.dispatched_at, datetime.datetime):
            dispatched_at = self.dispatched_at.isoformat()
        else:
            dispatched_at = self.dispatched_at

        finished_at: None | str
        if isinstance(self.finished_at, datetime.datetime):
            finished_at = self.finished_at.isoformat()
        else:
            finished_at = self.finished_at

        already_running = self.already_running

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "wp_version": wp_version,
                "latest": latest,
                "status": status,
                "failing_plugins": failing_plugins,
                "plugins": plugins,
                "ci_run_url": ci_run_url,
                "detail": detail,
                "attempts": attempts,
                "last_offered_at": last_offered_at,
                "dispatched_at": dispatched_at,
                "finished_at": finished_at,
                "already_running": already_running,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_word_press_compat_plugin import AdminWordPressCompatPlugin  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        wp_version = d.pop("wp_version")

        latest = d.pop("latest")

        status = AdminWordPressCompatRunStatus(d.pop("status"))

        failing_plugins = cast(list[str], d.pop("failing_plugins"))

        plugins = []
        _plugins = d.pop("plugins")
        for plugins_item_data in _plugins:
            plugins_item = AdminWordPressCompatPlugin.from_dict(plugins_item_data)

            plugins.append(plugins_item)

        ci_run_url = d.pop("ci_run_url")

        detail = d.pop("detail")

        attempts = d.pop("attempts")

        def _parse_last_offered_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_offered_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_offered_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        last_offered_at = _parse_last_offered_at(d.pop("last_offered_at"))

        def _parse_dispatched_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                dispatched_at_type_0 = datetime.datetime.fromisoformat(data)

                return dispatched_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        dispatched_at = _parse_dispatched_at(d.pop("dispatched_at"))

        def _parse_finished_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                finished_at_type_0 = datetime.datetime.fromisoformat(data)

                return finished_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        finished_at = _parse_finished_at(d.pop("finished_at"))

        already_running = d.pop("already_running")

        admin_word_press_compat_retest = cls(
            id=id,
            wp_version=wp_version,
            latest=latest,
            status=status,
            failing_plugins=failing_plugins,
            plugins=plugins,
            ci_run_url=ci_run_url,
            detail=detail,
            attempts=attempts,
            last_offered_at=last_offered_at,
            dispatched_at=dispatched_at,
            finished_at=finished_at,
            already_running=already_running,
        )

        admin_word_press_compat_retest.additional_properties = d
        return admin_word_press_compat_retest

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
