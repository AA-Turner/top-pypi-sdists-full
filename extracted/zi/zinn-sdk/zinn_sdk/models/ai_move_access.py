from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.ai_move_access_entry import AiMoveAccessEntry


T = TypeVar("T", bound="AiMoveAccess")


@_attrs_define
class AiMoveAccess:
    """At least one of `ssh`, `panel`, `ftp`; `database` and `wp_admin` help the checks.

    Attributes:
        ssh (AiMoveAccessEntry | Unset): One way in. `host`/`port`/`kind`/`url` are kept on the request; `username`,
            `password`, `private_key`, `api_token` and `name` go to Vault only and are never returned.
        panel (AiMoveAccessEntry | Unset): One way in. `host`/`port`/`kind`/`url` are kept on the request; `username`,
            `password`, `private_key`, `api_token` and `name` go to Vault only and are never returned.
        ftp (AiMoveAccessEntry | Unset): One way in. `host`/`port`/`kind`/`url` are kept on the request; `username`,
            `password`, `private_key`, `api_token` and `name` go to Vault only and are never returned.
        database (AiMoveAccessEntry | Unset): One way in. `host`/`port`/`kind`/`url` are kept on the request;
            `username`, `password`, `private_key`, `api_token` and `name` go to Vault only and are never returned.
        wp_admin (AiMoveAccessEntry | Unset): One way in. `host`/`port`/`kind`/`url` are kept on the request;
            `username`, `password`, `private_key`, `api_token` and `name` go to Vault only and are never returned.
    """

    ssh: AiMoveAccessEntry | Unset = UNSET
    panel: AiMoveAccessEntry | Unset = UNSET
    ftp: AiMoveAccessEntry | Unset = UNSET
    database: AiMoveAccessEntry | Unset = UNSET
    wp_admin: AiMoveAccessEntry | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        ssh: dict[str, Any] | Unset = UNSET
        if not isinstance(self.ssh, Unset):
            ssh = self.ssh.to_dict()

        panel: dict[str, Any] | Unset = UNSET
        if not isinstance(self.panel, Unset):
            panel = self.panel.to_dict()

        ftp: dict[str, Any] | Unset = UNSET
        if not isinstance(self.ftp, Unset):
            ftp = self.ftp.to_dict()

        database: dict[str, Any] | Unset = UNSET
        if not isinstance(self.database, Unset):
            database = self.database.to_dict()

        wp_admin: dict[str, Any] | Unset = UNSET
        if not isinstance(self.wp_admin, Unset):
            wp_admin = self.wp_admin.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if ssh is not UNSET:
            field_dict["ssh"] = ssh
        if panel is not UNSET:
            field_dict["panel"] = panel
        if ftp is not UNSET:
            field_dict["ftp"] = ftp
        if database is not UNSET:
            field_dict["database"] = database
        if wp_admin is not UNSET:
            field_dict["wp_admin"] = wp_admin

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ai_move_access_entry import AiMoveAccessEntry  # noqa: PLC0415

        d = dict(src_dict)
        _ssh = d.pop("ssh", UNSET)
        ssh: AiMoveAccessEntry | Unset
        if isinstance(_ssh, Unset):
            ssh = UNSET
        else:
            ssh = AiMoveAccessEntry.from_dict(_ssh)

        _panel = d.pop("panel", UNSET)
        panel: AiMoveAccessEntry | Unset
        if isinstance(_panel, Unset):
            panel = UNSET
        else:
            panel = AiMoveAccessEntry.from_dict(_panel)

        _ftp = d.pop("ftp", UNSET)
        ftp: AiMoveAccessEntry | Unset
        if isinstance(_ftp, Unset):
            ftp = UNSET
        else:
            ftp = AiMoveAccessEntry.from_dict(_ftp)

        _database = d.pop("database", UNSET)
        database: AiMoveAccessEntry | Unset
        if isinstance(_database, Unset):
            database = UNSET
        else:
            database = AiMoveAccessEntry.from_dict(_database)

        _wp_admin = d.pop("wp_admin", UNSET)
        wp_admin: AiMoveAccessEntry | Unset
        if isinstance(_wp_admin, Unset):
            wp_admin = UNSET
        else:
            wp_admin = AiMoveAccessEntry.from_dict(_wp_admin)

        ai_move_access = cls(
            ssh=ssh,
            panel=panel,
            ftp=ftp,
            database=database,
            wp_admin=wp_admin,
        )

        ai_move_access.additional_properties = d
        return ai_move_access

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
