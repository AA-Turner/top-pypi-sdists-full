from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="SiteWordPressConfig")


@_attrs_define
class SiteWordPressConfig:
    """A WordPress site's wp-config.php settings. Only `supported` is present where the platform hosting the site has no
    wp-config surface.

        Attributes:
            supported (bool): False where this platform cannot read the site's wp-config.php.
            memory_limit (None | str | Unset): `WP_MEMORY_LIMIT` as written in wp-config.php, or null when it is absent
                (WordPress's own default). Example: 256M.
            memory_limit_choices (list[str] | Unset): The values `PUT` accepts besides `""` (WordPress's default). Example:
                ['64M', '128M', '256M', '512M'].
            table_prefix (str | Unset): The database table prefix (`$table_prefix`). Read only. Example: wp_.
            file_edit_locked (bool | Unset): True when `DISALLOW_FILE_EDIT` is set, so wp-admin's theme and plugin file
                editor is off. Set by the platform for security on every site. Read only.
            cron_by_scheduler (bool | Unset): True when `DISABLE_WP_CRON` is set, so WordPress's scheduled tasks are run by
                the platform's scheduler rather than by page visits. Read only.
    """

    supported: bool
    memory_limit: None | str | Unset = UNSET
    memory_limit_choices: list[str] | Unset = UNSET
    table_prefix: str | Unset = UNSET
    file_edit_locked: bool | Unset = UNSET
    cron_by_scheduler: bool | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        supported = self.supported

        memory_limit: None | str | Unset
        if isinstance(self.memory_limit, Unset):
            memory_limit = UNSET
        else:
            memory_limit = self.memory_limit

        memory_limit_choices: list[str] | Unset = UNSET
        if not isinstance(self.memory_limit_choices, Unset):
            memory_limit_choices = self.memory_limit_choices

        table_prefix = self.table_prefix

        file_edit_locked = self.file_edit_locked

        cron_by_scheduler = self.cron_by_scheduler

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "supported": supported,
            }
        )
        if memory_limit is not UNSET:
            field_dict["memory_limit"] = memory_limit
        if memory_limit_choices is not UNSET:
            field_dict["memory_limit_choices"] = memory_limit_choices
        if table_prefix is not UNSET:
            field_dict["table_prefix"] = table_prefix
        if file_edit_locked is not UNSET:
            field_dict["file_edit_locked"] = file_edit_locked
        if cron_by_scheduler is not UNSET:
            field_dict["cron_by_scheduler"] = cron_by_scheduler

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        supported = d.pop("supported")

        def _parse_memory_limit(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        memory_limit = _parse_memory_limit(d.pop("memory_limit", UNSET))

        memory_limit_choices = cast(list[str], d.pop("memory_limit_choices", UNSET))

        table_prefix = d.pop("table_prefix", UNSET)

        file_edit_locked = d.pop("file_edit_locked", UNSET)

        cron_by_scheduler = d.pop("cron_by_scheduler", UNSET)

        site_word_press_config = cls(
            supported=supported,
            memory_limit=memory_limit,
            memory_limit_choices=memory_limit_choices,
            table_prefix=table_prefix,
            file_edit_locked=file_edit_locked,
            cron_by_scheduler=cron_by_scheduler,
        )

        return site_word_press_config
