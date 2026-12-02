from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.site_install_state import SiteInstallState


T = TypeVar("T", bound="SiteInstallProgress")


@_attrs_define
class SiteInstallProgress:
    """The installing screen's one read (row 45).

    Attributes:
        site_id (UUID):
        status (str):
        step (None | str): The running workflow's own stage key (`begin`, `placement`, `account`, `blueprint`, `cdn`,
            `dns`, `verify`, `activate`, `rollback`), or `null` when it could not be asked - unknown, never zero (ADR 0023).
        steps_done (int | None):
        steps_total (int | None):
        install (SiteInstallState): Row 45 (s1014): the installing screen's honest state. `stalled` means past the
            measured p90 for this application (never under 5 minutes) with no end; Retry then restarts it. Retry is HIDDEN
            while running normally and after success; SHOWN but disabled (`enabled: false` with a `reason`) during the
            3-minute cool-down after a failure and when the account is not in good standing.
    """

    site_id: UUID
    status: str
    step: None | str
    steps_done: int | None
    steps_total: int | None
    install: SiteInstallState

    def to_dict(self) -> dict[str, Any]:
        site_id = str(self.site_id)

        status = self.status

        step: None | str
        step = self.step

        steps_done: int | None
        steps_done = self.steps_done

        steps_total: int | None
        steps_total = self.steps_total

        install = self.install.to_dict()

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "site_id": site_id,
                "status": status,
                "step": step,
                "steps_done": steps_done,
                "steps_total": steps_total,
                "install": install,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_install_state import SiteInstallState  # noqa: PLC0415

        d = dict(src_dict)
        site_id = UUID(d.pop("site_id"))

        status = d.pop("status")

        def _parse_step(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        step = _parse_step(d.pop("step"))

        def _parse_steps_done(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        steps_done = _parse_steps_done(d.pop("steps_done"))

        def _parse_steps_total(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        steps_total = _parse_steps_total(d.pop("steps_total"))

        install = SiteInstallState.from_dict(d.pop("install"))

        site_install_progress = cls(
            site_id=site_id,
            status=status,
            step=step,
            steps_done=steps_done,
            steps_total=steps_total,
            install=install,
        )

        return site_install_progress
