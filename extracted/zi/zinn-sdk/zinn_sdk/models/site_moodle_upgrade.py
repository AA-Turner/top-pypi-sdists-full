from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.moodle_blocked_release import MoodleBlockedRelease
    from ..models.moodle_branch_pin import MoodleBranchPin
    from ..models.moodle_plugin_warning import MoodlePluginWarning
    from ..models.moodle_refusal import MoodleRefusal
    from ..models.moodle_release import MoodleRelease
    from ..models.moodle_upgrade_run import MoodleUpgradeRun


T = TypeVar("T", bound="SiteMoodleUpgrade")


@_attrs_define
class SiteMoodleUpgrade:
    """A site's one-click Moodle upgrade state (s1014, docs/1160).

    Attributes:
        site_id (UUID):
        is_moodle (bool):
        branch_pin (MoodleBranchPin): Whether the site stays on its installed Moodle branch (docs/1160 §10). Following
            new major versions is the default; a site is kept on its branch automatically while a plugin would break on the
            newest major (`source` `plugins`, `held_by` names them) or when the customer chose so. A pinned site still gets
            its branch's own weekly builds.
        plugin_warnings (list[MoodlePluginWarning]): Installed plugins that may not work on the INSTALLED release (a
            warning, never a hold). `key` is the dashboard's `moodleUpgrade.pluginWarning.<key>`; `reason` is the English
            fallback.
        installed (MoodleRelease | None):
        available (MoodleRelease | None): The highest release this server can run that is newer than installed.
        blocked (list[MoodleBlockedRelease]):
        can_upgrade (bool):
        refusal (MoodleRefusal | None):
        checked_at (datetime.datetime | None):
        check_pending (bool):
        current_run (MoodleUpgradeRun | None):
        runs (list[MoodleUpgradeRun]): Newest first, at most ten.
    """

    site_id: UUID
    is_moodle: bool
    branch_pin: MoodleBranchPin
    plugin_warnings: list[MoodlePluginWarning]
    installed: MoodleRelease | None
    available: MoodleRelease | None
    blocked: list[MoodleBlockedRelease]
    can_upgrade: bool
    refusal: MoodleRefusal | None
    checked_at: datetime.datetime | None
    check_pending: bool
    current_run: MoodleUpgradeRun | None
    runs: list[MoodleUpgradeRun]

    def to_dict(self) -> dict[str, Any]:
        from ..models.moodle_refusal import MoodleRefusal  # noqa: PLC0415
        from ..models.moodle_release import MoodleRelease  # noqa: PLC0415
        from ..models.moodle_upgrade_run import MoodleUpgradeRun  # noqa: PLC0415

        site_id = str(self.site_id)

        is_moodle = self.is_moodle

        branch_pin = self.branch_pin.to_dict()

        plugin_warnings = []
        for plugin_warnings_item_data in self.plugin_warnings:
            plugin_warnings_item = plugin_warnings_item_data.to_dict()
            plugin_warnings.append(plugin_warnings_item)

        installed: dict[str, Any] | None
        if isinstance(self.installed, MoodleRelease):
            installed = self.installed.to_dict()
        else:
            installed = self.installed

        available: dict[str, Any] | None
        if isinstance(self.available, MoodleRelease):
            available = self.available.to_dict()
        else:
            available = self.available

        blocked = []
        for blocked_item_data in self.blocked:
            blocked_item = blocked_item_data.to_dict()
            blocked.append(blocked_item)

        can_upgrade = self.can_upgrade

        refusal: dict[str, Any] | None
        if isinstance(self.refusal, MoodleRefusal):
            refusal = self.refusal.to_dict()
        else:
            refusal = self.refusal

        checked_at: None | str
        if isinstance(self.checked_at, datetime.datetime):
            checked_at = self.checked_at.isoformat()
        else:
            checked_at = self.checked_at

        check_pending = self.check_pending

        current_run: dict[str, Any] | None
        if isinstance(self.current_run, MoodleUpgradeRun):
            current_run = self.current_run.to_dict()
        else:
            current_run = self.current_run

        runs = []
        for runs_item_data in self.runs:
            runs_item = runs_item_data.to_dict()
            runs.append(runs_item)

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "site_id": site_id,
                "is_moodle": is_moodle,
                "branch_pin": branch_pin,
                "plugin_warnings": plugin_warnings,
                "installed": installed,
                "available": available,
                "blocked": blocked,
                "can_upgrade": can_upgrade,
                "refusal": refusal,
                "checked_at": checked_at,
                "check_pending": check_pending,
                "current_run": current_run,
                "runs": runs,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.moodle_blocked_release import MoodleBlockedRelease  # noqa: PLC0415
        from ..models.moodle_branch_pin import MoodleBranchPin  # noqa: PLC0415
        from ..models.moodle_plugin_warning import MoodlePluginWarning  # noqa: PLC0415
        from ..models.moodle_refusal import MoodleRefusal  # noqa: PLC0415
        from ..models.moodle_release import MoodleRelease  # noqa: PLC0415
        from ..models.moodle_upgrade_run import MoodleUpgradeRun  # noqa: PLC0415

        d = dict(src_dict)
        site_id = UUID(d.pop("site_id"))

        is_moodle = d.pop("is_moodle")

        branch_pin = MoodleBranchPin.from_dict(d.pop("branch_pin"))

        plugin_warnings = []
        _plugin_warnings = d.pop("plugin_warnings")
        for plugin_warnings_item_data in _plugin_warnings:
            plugin_warnings_item = MoodlePluginWarning.from_dict(plugin_warnings_item_data)

            plugin_warnings.append(plugin_warnings_item)

        def _parse_installed(data: object) -> MoodleRelease | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                installed_type_1 = MoodleRelease.from_dict(data)

                return installed_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(MoodleRelease | None, data)

        installed = _parse_installed(d.pop("installed"))

        def _parse_available(data: object) -> MoodleRelease | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                available_type_1 = MoodleRelease.from_dict(data)

                return available_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(MoodleRelease | None, data)

        available = _parse_available(d.pop("available"))

        blocked = []
        _blocked = d.pop("blocked")
        for blocked_item_data in _blocked:
            blocked_item = MoodleBlockedRelease.from_dict(blocked_item_data)

            blocked.append(blocked_item)

        can_upgrade = d.pop("can_upgrade")

        def _parse_refusal(data: object) -> MoodleRefusal | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                refusal_type_1 = MoodleRefusal.from_dict(data)

                return refusal_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(MoodleRefusal | None, data)

        refusal = _parse_refusal(d.pop("refusal"))

        def _parse_checked_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                checked_at_type_0 = datetime.datetime.fromisoformat(data)

                return checked_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        checked_at = _parse_checked_at(d.pop("checked_at"))

        check_pending = d.pop("check_pending")

        def _parse_current_run(data: object) -> MoodleUpgradeRun | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                current_run_type_1 = MoodleUpgradeRun.from_dict(data)

                return current_run_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(MoodleUpgradeRun | None, data)

        current_run = _parse_current_run(d.pop("current_run"))

        runs = []
        _runs = d.pop("runs")
        for runs_item_data in _runs:
            runs_item = MoodleUpgradeRun.from_dict(runs_item_data)

            runs.append(runs_item)

        site_moodle_upgrade = cls(
            site_id=site_id,
            is_moodle=is_moodle,
            branch_pin=branch_pin,
            plugin_warnings=plugin_warnings,
            installed=installed,
            available=available,
            blocked=blocked,
            can_upgrade=can_upgrade,
            refusal=refusal,
            checked_at=checked_at,
            check_pending=check_pending,
            current_run=current_run,
            runs=runs,
        )

        return site_moodle_upgrade
