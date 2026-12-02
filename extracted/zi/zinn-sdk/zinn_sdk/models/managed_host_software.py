from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.managed_host_software_component import ManagedHostSoftwareComponent

T = TypeVar("T", bound="ManagedHostSoftware")


@_attrs_define
class ManagedHostSoftware:
    """One component on one host — what is installed, and what is offered.

    Attributes:
        component (ManagedHostSoftwareComponent):
        name (str): `alt-php85`, `cloudlinux`, `k3s`, or an image repository.
        installed_version (str): Dotted and exact, read from the package manager — never derived from a directory name,
            where `php810` is both 8.10 and 81.0 (docs/72 D15333).
        available_version (str): What the host's OWN repositories offer. Empty means **unknown**, never "up to date" —
            the repos may not have been readable on the last pass.
        is_behind (bool): A string inequality, and honest about being one: comparing `8.5.9-2.el9` against `8.5.8`
            properly needs the package manager's ordering rules, which we do not reimplement. Different means *worth looking
            at*; the agent asks the box which way round it is before acting. A wrong answer here costs a row on a screen; a
            wrong answer from a hand-rolled comparator costs a downgrade.
        eol_at (datetime.date | None):
        checked_at (datetime.datetime | None): When this row was last CONFIRMED, not when it changed.
        changed_at (datetime.datetime | None): When the installed version last actually moved.
    """

    component: ManagedHostSoftwareComponent
    name: str
    installed_version: str
    available_version: str
    is_behind: bool
    eol_at: datetime.date | None
    checked_at: datetime.datetime | None
    changed_at: datetime.datetime | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        component = self.component.value

        name = self.name

        installed_version = self.installed_version

        available_version = self.available_version

        is_behind = self.is_behind

        eol_at: None | str
        if isinstance(self.eol_at, datetime.date):
            eol_at = self.eol_at.isoformat()
        else:
            eol_at = self.eol_at

        checked_at: None | str
        if isinstance(self.checked_at, datetime.datetime):
            checked_at = self.checked_at.isoformat()
        else:
            checked_at = self.checked_at

        changed_at: None | str
        if isinstance(self.changed_at, datetime.datetime):
            changed_at = self.changed_at.isoformat()
        else:
            changed_at = self.changed_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "component": component,
                "name": name,
                "installed_version": installed_version,
                "available_version": available_version,
                "is_behind": is_behind,
                "eol_at": eol_at,
                "checked_at": checked_at,
                "changed_at": changed_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        component = ManagedHostSoftwareComponent(d.pop("component"))

        name = d.pop("name")

        installed_version = d.pop("installed_version")

        available_version = d.pop("available_version")

        is_behind = d.pop("is_behind")

        def _parse_eol_at(data: object) -> datetime.date | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                eol_at_type_0 = datetime.date.fromisoformat(data)

                return eol_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.date | None, data)

        eol_at = _parse_eol_at(d.pop("eol_at"))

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

        def _parse_changed_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                changed_at_type_0 = datetime.datetime.fromisoformat(data)

                return changed_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        changed_at = _parse_changed_at(d.pop("changed_at"))

        managed_host_software = cls(
            component=component,
            name=name,
            installed_version=installed_version,
            available_version=available_version,
            is_behind=is_behind,
            eol_at=eol_at,
            checked_at=checked_at,
            changed_at=changed_at,
        )

        managed_host_software.additional_properties = d
        return managed_host_software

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
