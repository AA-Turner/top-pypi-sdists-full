from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.php_catalogue_version_status import PhpCatalogueVersionStatus

T = TypeVar("T", bound="PhpCatalogueVersion")


@_attrs_define
class PhpCatalogueVersion:
    """One PHP family — what we sell, what the fleet has, what upstream says.

    Attributes:
        version (str):  Example: 8.5.
        status (PhpCatalogueVersionStatus):
        installed_hosts (int | None): Fresh hosts reporting this alt-php root. **Null means no box has reported its PHP
            roots at all** — never 0, which is a real answer meaning every box reported and none has it.
        offered_on_lines (int): Product lines currently offering it to a NEW site.
        default_on_lines (list[str]): The product lines whose default it currently is.
        upstream_eol (datetime.date | None): When upstream security support ends. Null means we have not read upstream
            for this family, NOT that it is supported for ever.
    """

    version: str
    status: PhpCatalogueVersionStatus
    installed_hosts: int | None
    offered_on_lines: int
    default_on_lines: list[str]
    upstream_eol: datetime.date | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        version = self.version

        status = self.status.value

        installed_hosts: int | None
        installed_hosts = self.installed_hosts

        offered_on_lines = self.offered_on_lines

        default_on_lines = self.default_on_lines

        upstream_eol: None | str
        if isinstance(self.upstream_eol, datetime.date):
            upstream_eol = self.upstream_eol.isoformat()
        else:
            upstream_eol = self.upstream_eol

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "version": version,
                "status": status,
                "installed_hosts": installed_hosts,
                "offered_on_lines": offered_on_lines,
                "default_on_lines": default_on_lines,
                "upstream_eol": upstream_eol,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        version = d.pop("version")

        status = PhpCatalogueVersionStatus(d.pop("status"))

        def _parse_installed_hosts(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        installed_hosts = _parse_installed_hosts(d.pop("installed_hosts"))

        offered_on_lines = d.pop("offered_on_lines")

        default_on_lines = cast(list[str], d.pop("default_on_lines"))

        def _parse_upstream_eol(data: object) -> datetime.date | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                upstream_eol_type_0 = datetime.date.fromisoformat(data)

                return upstream_eol_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.date | None, data)

        upstream_eol = _parse_upstream_eol(d.pop("upstream_eol"))

        php_catalogue_version = cls(
            version=version,
            status=status,
            installed_hosts=installed_hosts,
            offered_on_lines=offered_on_lines,
            default_on_lines=default_on_lines,
            upstream_eol=upstream_eol,
        )

        php_catalogue_version.additional_properties = d
        return php_catalogue_version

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
