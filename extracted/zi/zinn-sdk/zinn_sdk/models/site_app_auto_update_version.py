from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

T = TypeVar("T", bound="SiteAppAutoUpdateVersion")


@_attrs_define
class SiteAppAutoUpdateVersion:
    """P3-111: the app's installed release and whether a newer one is out, from the last `checkSiteAppVersion` run on the
    site's own server.

        Attributes:
            supported (bool): Whether the engine can read this app's version.
            installed (None | str):
            latest (None | str): The newest release when it is newer than the installed one, else null.
            update_available (bool | None): Null when not known: never checked, the check failed, or an update ran since.
            checked_at (datetime.datetime | None):
            check_failed (bool): The last check could not answer (never read as "up to date").
            checking (bool): A check is in flight; poll until it is false.
            stale (bool): The reading is missing, older than 12 hours, or older than the last update.
    """

    supported: bool
    installed: None | str
    latest: None | str
    update_available: bool | None
    checked_at: datetime.datetime | None
    check_failed: bool
    checking: bool
    stale: bool

    def to_dict(self) -> dict[str, Any]:
        supported = self.supported

        installed: None | str
        installed = self.installed

        latest: None | str
        latest = self.latest

        update_available: bool | None
        update_available = self.update_available

        checked_at: None | str
        if isinstance(self.checked_at, datetime.datetime):
            checked_at = self.checked_at.isoformat()
        else:
            checked_at = self.checked_at

        check_failed = self.check_failed

        checking = self.checking

        stale = self.stale

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "supported": supported,
                "installed": installed,
                "latest": latest,
                "update_available": update_available,
                "checked_at": checked_at,
                "check_failed": check_failed,
                "checking": checking,
                "stale": stale,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        supported = d.pop("supported")

        def _parse_installed(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        installed = _parse_installed(d.pop("installed"))

        def _parse_latest(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        latest = _parse_latest(d.pop("latest"))

        def _parse_update_available(data: object) -> bool | None:
            if data is None:
                return data
            return cast(bool | None, data)

        update_available = _parse_update_available(d.pop("update_available"))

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

        check_failed = d.pop("check_failed")

        checking = d.pop("checking")

        stale = d.pop("stale")

        site_app_auto_update_version = cls(
            supported=supported,
            installed=installed,
            latest=latest,
            update_available=update_available,
            checked_at=checked_at,
            check_failed=check_failed,
            checking=checking,
            stale=stale,
        )

        return site_app_auto_update_version
