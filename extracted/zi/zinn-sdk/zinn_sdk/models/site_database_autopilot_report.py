from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.site_database_autopilot_report_state import SiteDatabaseAutopilotReportState

if TYPE_CHECKING:
    from ..models.site_database_autopilot_report_top_tables_item import SiteDatabaseAutopilotReportTopTablesItem


T = TypeVar("T", bound="SiteDatabaseAutopilotReport")


@_attrs_define
class SiteDatabaseAutopilotReport:
    """
    Attributes:
        state (SiteDatabaseAutopilotReportState):
        total_bytes (int | None):
        top_tables (list[SiteDatabaseAutopilotReportTopTablesItem]):
        expired_transients (int | None):
        can_clean (bool):
        last_backup_at (datetime.datetime | None):
    """

    state: SiteDatabaseAutopilotReportState
    total_bytes: int | None
    top_tables: list[SiteDatabaseAutopilotReportTopTablesItem]
    expired_transients: int | None
    can_clean: bool
    last_backup_at: datetime.datetime | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        state = self.state.value

        total_bytes: int | None
        total_bytes = self.total_bytes

        top_tables = []
        for top_tables_item_data in self.top_tables:
            top_tables_item = top_tables_item_data.to_dict()
            top_tables.append(top_tables_item)

        expired_transients: int | None
        expired_transients = self.expired_transients

        can_clean = self.can_clean

        last_backup_at: None | str
        if isinstance(self.last_backup_at, datetime.datetime):
            last_backup_at = self.last_backup_at.isoformat()
        else:
            last_backup_at = self.last_backup_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "state": state,
                "totalBytes": total_bytes,
                "topTables": top_tables,
                "expiredTransients": expired_transients,
                "canClean": can_clean,
                "lastBackupAt": last_backup_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_database_autopilot_report_top_tables_item import SiteDatabaseAutopilotReportTopTablesItem  # noqa: PLC0415

        d = dict(src_dict)
        state = SiteDatabaseAutopilotReportState(d.pop("state"))

        def _parse_total_bytes(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        total_bytes = _parse_total_bytes(d.pop("totalBytes"))

        top_tables = []
        _top_tables = d.pop("topTables")
        for top_tables_item_data in _top_tables:
            top_tables_item = SiteDatabaseAutopilotReportTopTablesItem.from_dict(top_tables_item_data)

            top_tables.append(top_tables_item)

        def _parse_expired_transients(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        expired_transients = _parse_expired_transients(d.pop("expiredTransients"))

        can_clean = d.pop("canClean")

        def _parse_last_backup_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_backup_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_backup_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        last_backup_at = _parse_last_backup_at(d.pop("lastBackupAt"))

        site_database_autopilot_report = cls(
            state=state,
            total_bytes=total_bytes,
            top_tables=top_tables,
            expired_transients=expired_transients,
            can_clean=can_clean,
            last_backup_at=last_backup_at,
        )

        site_database_autopilot_report.additional_properties = d
        return site_database_autopilot_report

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
