from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.site_application_reinstall_mode import SiteApplicationReinstallMode
from ..models.site_application_reinstall_run_type_0_outcome_type_1 import SiteApplicationReinstallRunType0OutcomeType1
from ..models.site_application_reinstall_run_type_0_outcome_type_2_type_1 import (
    SiteApplicationReinstallRunType0OutcomeType2Type1,
)
from ..models.site_application_reinstall_run_type_0_outcome_type_3_type_1 import (
    SiteApplicationReinstallRunType0OutcomeType3Type1,
)
from ..types import UNSET, Unset

T = TypeVar("T", bound="SiteApplicationReinstallRunType0")


@_attrs_define
class SiteApplicationReinstallRunType0:
    """The latest reinstall of this site; `null` when there has never been one.

    Attributes:
        workflow_id (str):
        status (str): Temporal's status — RUNNING, COMPLETED, FAILED, TERMINATED, TIMED_OUT, ...
        mode (None | SiteApplicationReinstallMode):
        started_at (datetime.datetime | None):
        closed_at (datetime.datetime | None):
        outcome (None | SiteApplicationReinstallRunType0OutcomeType1 | SiteApplicationReinstallRunType0OutcomeType2Type1
            | SiteApplicationReinstallRunType0OutcomeType3Type1):
        database_backed_up (bool):
        files_backed_up (bool):
        restored (bool | None | Unset): A failed run only. `true`: the site was put back from the backups this run took,
            so it is as it was before. `false`: putting it back failed too (staff see `restore_error`). `null`: nothing had
            been removed, or the run did not fail.
        database_backup (None | str | Unset): Staff only — the database dump's path on the server.
        files_backup (None | str | Unset): Staff only — the files archive's path on the server.
        error (None | str | Unset): Staff only — the failing step's message.
        restore_error (None | str | Unset): Staff only — why putting the site back failed, when it did.
    """

    workflow_id: str
    status: str
    mode: None | SiteApplicationReinstallMode
    started_at: datetime.datetime | None
    closed_at: datetime.datetime | None
    outcome: (
        None
        | SiteApplicationReinstallRunType0OutcomeType1
        | SiteApplicationReinstallRunType0OutcomeType2Type1
        | SiteApplicationReinstallRunType0OutcomeType3Type1
    )
    database_backed_up: bool
    files_backed_up: bool
    restored: bool | None | Unset = UNSET
    database_backup: None | str | Unset = UNSET
    files_backup: None | str | Unset = UNSET
    error: None | str | Unset = UNSET
    restore_error: None | str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        workflow_id = self.workflow_id

        status = self.status

        mode: None | str
        if isinstance(self.mode, SiteApplicationReinstallMode):
            mode = self.mode.value
        else:
            mode = self.mode

        started_at: None | str
        if isinstance(self.started_at, datetime.datetime):
            started_at = self.started_at.isoformat()
        else:
            started_at = self.started_at

        closed_at: None | str
        if isinstance(self.closed_at, datetime.datetime):
            closed_at = self.closed_at.isoformat()
        else:
            closed_at = self.closed_at

        outcome: None | str
        if isinstance(self.outcome, SiteApplicationReinstallRunType0OutcomeType1):
            outcome = self.outcome.value
        elif isinstance(self.outcome, SiteApplicationReinstallRunType0OutcomeType2Type1):
            outcome = self.outcome.value
        elif isinstance(self.outcome, SiteApplicationReinstallRunType0OutcomeType3Type1):
            outcome = self.outcome.value
        else:
            outcome = self.outcome

        database_backed_up = self.database_backed_up

        files_backed_up = self.files_backed_up

        restored: bool | None | Unset
        if isinstance(self.restored, Unset):
            restored = UNSET
        else:
            restored = self.restored

        database_backup: None | str | Unset
        if isinstance(self.database_backup, Unset):
            database_backup = UNSET
        else:
            database_backup = self.database_backup

        files_backup: None | str | Unset
        if isinstance(self.files_backup, Unset):
            files_backup = UNSET
        else:
            files_backup = self.files_backup

        error: None | str | Unset
        if isinstance(self.error, Unset):
            error = UNSET
        else:
            error = self.error

        restore_error: None | str | Unset
        if isinstance(self.restore_error, Unset):
            restore_error = UNSET
        else:
            restore_error = self.restore_error

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "workflow_id": workflow_id,
                "status": status,
                "mode": mode,
                "started_at": started_at,
                "closed_at": closed_at,
                "outcome": outcome,
                "database_backed_up": database_backed_up,
                "files_backed_up": files_backed_up,
            }
        )
        if restored is not UNSET:
            field_dict["restored"] = restored
        if database_backup is not UNSET:
            field_dict["database_backup"] = database_backup
        if files_backup is not UNSET:
            field_dict["files_backup"] = files_backup
        if error is not UNSET:
            field_dict["error"] = error
        if restore_error is not UNSET:
            field_dict["restore_error"] = restore_error

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        workflow_id = d.pop("workflow_id")

        status = d.pop("status")

        def _parse_mode(data: object) -> None | SiteApplicationReinstallMode:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                mode_type_0 = SiteApplicationReinstallMode(data)

                return mode_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | SiteApplicationReinstallMode, data)

        mode = _parse_mode(d.pop("mode"))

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

        def _parse_closed_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                closed_at_type_0 = datetime.datetime.fromisoformat(data)

                return closed_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        closed_at = _parse_closed_at(d.pop("closed_at"))

        def _parse_outcome(
            data: object,
        ) -> (
            None
            | SiteApplicationReinstallRunType0OutcomeType1
            | SiteApplicationReinstallRunType0OutcomeType2Type1
            | SiteApplicationReinstallRunType0OutcomeType3Type1
        ):
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                outcome_type_1 = SiteApplicationReinstallRunType0OutcomeType1(data)

                return outcome_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                outcome_type_2_type_1 = SiteApplicationReinstallRunType0OutcomeType2Type1(data)

                return outcome_type_2_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                outcome_type_3_type_1 = SiteApplicationReinstallRunType0OutcomeType3Type1(data)

                return outcome_type_3_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(
                None
                | SiteApplicationReinstallRunType0OutcomeType1
                | SiteApplicationReinstallRunType0OutcomeType2Type1
                | SiteApplicationReinstallRunType0OutcomeType3Type1,
                data,
            )

        outcome = _parse_outcome(d.pop("outcome"))

        database_backed_up = d.pop("database_backed_up")

        files_backed_up = d.pop("files_backed_up")

        def _parse_restored(data: object) -> bool | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(bool | None | Unset, data)

        restored = _parse_restored(d.pop("restored", UNSET))

        def _parse_database_backup(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        database_backup = _parse_database_backup(d.pop("database_backup", UNSET))

        def _parse_files_backup(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        files_backup = _parse_files_backup(d.pop("files_backup", UNSET))

        def _parse_error(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        error = _parse_error(d.pop("error", UNSET))

        def _parse_restore_error(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        restore_error = _parse_restore_error(d.pop("restore_error", UNSET))

        site_application_reinstall_run_type_0 = cls(
            workflow_id=workflow_id,
            status=status,
            mode=mode,
            started_at=started_at,
            closed_at=closed_at,
            outcome=outcome,
            database_backed_up=database_backed_up,
            files_backed_up=files_backed_up,
            restored=restored,
            database_backup=database_backup,
            files_backup=files_backup,
            error=error,
            restore_error=restore_error,
        )

        site_application_reinstall_run_type_0.additional_properties = d
        return site_application_reinstall_run_type_0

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
