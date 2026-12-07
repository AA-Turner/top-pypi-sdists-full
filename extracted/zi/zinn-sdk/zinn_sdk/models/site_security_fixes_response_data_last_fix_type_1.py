from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define

from ..models.site_security_fixes_response_data_last_fix_type_1_status import (
    SiteSecurityFixesResponseDataLastFixType1Status,
)

T = TypeVar("T", bound="SiteSecurityFixesResponseDataLastFixType1")


@_attrs_define
class SiteSecurityFixesResponseDataLastFixType1:
    """
    Attributes:
        id (UUID):
        status (SiteSecurityFixesResponseDataLastFixType1Status):
        restore_point (None | str): P3-074. The backup taken just before the fix reached live (restorable from the
            Backups tab), or null when none was taken (not yet applied, or a platform that cannot take one).
        plugins (list[str]):
        themes (list[str]):
        created_at (datetime.datetime):
        finished_at (datetime.datetime | None):
    """

    id: UUID
    status: SiteSecurityFixesResponseDataLastFixType1Status
    restore_point: None | str
    plugins: list[str]
    themes: list[str]
    created_at: datetime.datetime
    finished_at: datetime.datetime | None

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        status = self.status.value

        restore_point: None | str
        restore_point = self.restore_point

        plugins = self.plugins

        themes = self.themes

        created_at = self.created_at.isoformat()

        finished_at: None | str
        if isinstance(self.finished_at, datetime.datetime):
            finished_at = self.finished_at.isoformat()
        else:
            finished_at = self.finished_at

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "id": id,
                "status": status,
                "restore_point": restore_point,
                "plugins": plugins,
                "themes": themes,
                "created_at": created_at,
                "finished_at": finished_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        status = SiteSecurityFixesResponseDataLastFixType1Status(d.pop("status"))

        def _parse_restore_point(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        restore_point = _parse_restore_point(d.pop("restore_point"))

        plugins = cast(list[str], d.pop("plugins"))

        themes = cast(list[str], d.pop("themes"))

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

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

        site_security_fixes_response_data_last_fix_type_1 = cls(
            id=id,
            status=status,
            restore_point=restore_point,
            plugins=plugins,
            themes=themes,
            created_at=created_at,
            finished_at=finished_at,
        )

        return site_security_fixes_response_data_last_fix_type_1
