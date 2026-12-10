from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define

from ..models.site_app_checks_verdict import SiteAppChecksVerdict

if TYPE_CHECKING:
    from ..models.site_app_checks_checks_item import SiteAppChecksChecksItem


T = TypeVar("T", bound="SiteAppChecks")


@_attrs_define
class SiteAppChecks:
    """
    Attributes:
        supported (bool): True when the app the site runs has checks of its own (Joomla!, Drupal).
        app_key (None | str):  Example: joomla.
        running (bool): A run is in progress on the server.
        checked_at (datetime.datetime | None):
        verdict (SiteAppChecksVerdict): `red` when a health check failed; `unknown` when one could not be read.
        reason (str): The failing health check and the server's words.
        checks (list[SiteAppChecksChecksItem]):
    """

    supported: bool
    app_key: None | str
    running: bool
    checked_at: datetime.datetime | None
    verdict: SiteAppChecksVerdict
    reason: str
    checks: list[SiteAppChecksChecksItem]

    def to_dict(self) -> dict[str, Any]:
        supported = self.supported

        app_key: None | str
        app_key = self.app_key

        running = self.running

        checked_at: None | str
        if isinstance(self.checked_at, datetime.datetime):
            checked_at = self.checked_at.isoformat()
        else:
            checked_at = self.checked_at

        verdict = self.verdict.value

        reason = self.reason

        checks = []
        for checks_item_data in self.checks:
            checks_item = checks_item_data.to_dict()
            checks.append(checks_item)

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "supported": supported,
                "app_key": app_key,
                "running": running,
                "checked_at": checked_at,
                "verdict": verdict,
                "reason": reason,
                "checks": checks,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_app_checks_checks_item import SiteAppChecksChecksItem  # noqa: PLC0415

        d = dict(src_dict)
        supported = d.pop("supported")

        def _parse_app_key(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        app_key = _parse_app_key(d.pop("app_key"))

        running = d.pop("running")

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

        verdict = SiteAppChecksVerdict(d.pop("verdict"))

        reason = d.pop("reason")

        checks = []
        _checks = d.pop("checks")
        for checks_item_data in _checks:
            checks_item = SiteAppChecksChecksItem.from_dict(checks_item_data)

            checks.append(checks_item)

        site_app_checks = cls(
            supported=supported,
            app_key=app_key,
            running=running,
            checked_at=checked_at,
            verdict=verdict,
            reason=reason,
            checks=checks,
        )

        return site_app_checks
