from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define

from ..models.moodle_upgrade_run_error_code import MoodleUpgradeRunErrorCode
from ..models.moodle_upgrade_run_kind import MoodleUpgradeRunKind
from ..models.moodle_upgrade_run_state import MoodleUpgradeRunState

if TYPE_CHECKING:
    from ..models.moodle_upgrade_run_plugin_holds_item import MoodleUpgradeRunPluginHoldsItem


T = TypeVar("T", bound="MoodleUpgradeRun")


@_attrs_define
class MoodleUpgradeRun:
    """One Moodle upgrade (manual or scheduled). `rolled_back` = the upgrade failed and the site was restored to
    `from_release`, healthy. `failed` = the upgrade did not happen; `error_code` says whether the site was untouched
    (DOWNLOAD_FAILED, BACKUP_FAILED, MAINTENANCE_FAILED) or the restore itself failed (ROLLBACK_FAILED, staff alerted).
    `held` = a scheduled update was not applied (a plugin, the staging copy, no add-on).

        Attributes:
            id (UUID):
            kind (MoodleUpgradeRunKind):
            state (MoodleUpgradeRunState):
            step (None | str): The step the run is on (or stopped at).
            from_release (None | str):
            to_release (None | str):
            error_code (MoodleUpgradeRunErrorCode):
            message (None | str): English.
            message_key (None | str): `moodleUpgrade.error.<camel>` for `error_code`, or null.
            plugin_holds (list[MoodleUpgradeRunPluginHoldsItem]):
            backup_kept_until (datetime.datetime | None):
            created_at (datetime.datetime):
            started_at (datetime.datetime | None):
            finished_at (datetime.datetime | None):
    """

    id: UUID
    kind: MoodleUpgradeRunKind
    state: MoodleUpgradeRunState
    step: None | str
    from_release: None | str
    to_release: None | str
    error_code: MoodleUpgradeRunErrorCode
    message: None | str
    message_key: None | str
    plugin_holds: list[MoodleUpgradeRunPluginHoldsItem]
    backup_kept_until: datetime.datetime | None
    created_at: datetime.datetime
    started_at: datetime.datetime | None
    finished_at: datetime.datetime | None

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        kind = self.kind.value

        state = self.state.value

        step: None | str
        step = self.step

        from_release: None | str
        from_release = self.from_release

        to_release: None | str
        to_release = self.to_release

        error_code = self.error_code.value

        message: None | str
        message = self.message

        message_key: None | str
        message_key = self.message_key

        plugin_holds = []
        for plugin_holds_item_data in self.plugin_holds:
            plugin_holds_item = plugin_holds_item_data.to_dict()
            plugin_holds.append(plugin_holds_item)

        backup_kept_until: None | str
        if isinstance(self.backup_kept_until, datetime.datetime):
            backup_kept_until = self.backup_kept_until.isoformat()
        else:
            backup_kept_until = self.backup_kept_until

        created_at = self.created_at.isoformat()

        started_at: None | str
        if isinstance(self.started_at, datetime.datetime):
            started_at = self.started_at.isoformat()
        else:
            started_at = self.started_at

        finished_at: None | str
        if isinstance(self.finished_at, datetime.datetime):
            finished_at = self.finished_at.isoformat()
        else:
            finished_at = self.finished_at

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "id": id,
                "kind": kind,
                "state": state,
                "step": step,
                "from_release": from_release,
                "to_release": to_release,
                "error_code": error_code,
                "message": message,
                "message_key": message_key,
                "plugin_holds": plugin_holds,
                "backup_kept_until": backup_kept_until,
                "created_at": created_at,
                "started_at": started_at,
                "finished_at": finished_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.moodle_upgrade_run_plugin_holds_item import MoodleUpgradeRunPluginHoldsItem  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        kind = MoodleUpgradeRunKind(d.pop("kind"))

        state = MoodleUpgradeRunState(d.pop("state"))

        def _parse_step(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        step = _parse_step(d.pop("step"))

        def _parse_from_release(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        from_release = _parse_from_release(d.pop("from_release"))

        def _parse_to_release(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        to_release = _parse_to_release(d.pop("to_release"))

        error_code = MoodleUpgradeRunErrorCode(d.pop("error_code"))

        def _parse_message(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        message = _parse_message(d.pop("message"))

        def _parse_message_key(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        message_key = _parse_message_key(d.pop("message_key"))

        plugin_holds = []
        _plugin_holds = d.pop("plugin_holds")
        for plugin_holds_item_data in _plugin_holds:
            plugin_holds_item = MoodleUpgradeRunPluginHoldsItem.from_dict(plugin_holds_item_data)

            plugin_holds.append(plugin_holds_item)

        def _parse_backup_kept_until(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                backup_kept_until_type_0 = datetime.datetime.fromisoformat(data)

                return backup_kept_until_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        backup_kept_until = _parse_backup_kept_until(d.pop("backup_kept_until"))

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        def _parse_started_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                started_at_type_0 = datetime.datetime.fromisoformat(data)

                return started_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        started_at = _parse_started_at(d.pop("started_at"))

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

        moodle_upgrade_run = cls(
            id=id,
            kind=kind,
            state=state,
            step=step,
            from_release=from_release,
            to_release=to_release,
            error_code=error_code,
            message=message,
            message_key=message_key,
            plugin_holds=plugin_holds,
            backup_kept_until=backup_kept_until,
            created_at=created_at,
            started_at=started_at,
            finished_at=finished_at,
        )

        return moodle_upgrade_run
