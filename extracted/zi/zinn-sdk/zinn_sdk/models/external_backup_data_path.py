from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="ExternalBackupDataPath")


@_attrs_define
class ExternalBackupDataPath:
    """
    Attributes:
        kind (str): `moodle`, `nextcloud` (also ownCloud) or `drupal` when read from the application's configuration;
            `wordpress-config` for a WordPress `wp-config.php` kept one level above the document root (a single file, only
            its path is ever returned); `custom` when the customer added it.
        path (str):
    """

    kind: str
    path: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        kind = self.kind

        path = self.path

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "kind": kind,
                "path": path,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        kind = d.pop("kind")

        path = d.pop("path")

        external_backup_data_path = cls(
            kind=kind,
            path=path,
        )

        external_backup_data_path.additional_properties = d
        return external_backup_data_path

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
