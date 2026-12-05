from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define

from ..models.site_install_state_state import SiteInstallStateState

if TYPE_CHECKING:
    from ..models.site_install_state_application import SiteInstallStateApplication
    from ..models.site_install_state_retry import SiteInstallStateRetry


T = TypeVar("T", bound="SiteInstallState")


@_attrs_define
class SiteInstallState:
    """Row 45 (s1014): the installing screen's honest state. `stalled` means past the measured p90 for this application
    (never under 5 minutes) with no end; Retry then restarts it. Retry is HIDDEN while running normally and after
    success; SHOWN but disabled (`enabled: false` with a `reason`) during the 3-minute cool-down after a failure and
    when the account is not in good standing.

        Attributes:
            application (SiteInstallStateApplication): PROVFIX r2. `required: true` on a failed (or stalled) PHP application
                site created with no application: it cannot build until one is chosen, so the screen shows the picker and a
                plain Retry is refused (`refusal.sites.retryNeedsApplication`). `choices` is what may be sent as `application`
                on `retrySiteProvisioning` (empty when not required).
            state (SiteInstallStateState):
            started_at (datetime.datetime | None):
            elapsed_seconds (int):
            p50_seconds (int): Median of the last 200 finished installs of this application on this location, measured
                ESTATE-WIDE (durations only, no tenant data), so every org reads the same figure; falls back to the application
                on any location, then every install.
            p90_seconds (int):
            timing_samples (int): How many runs the percentiles were read from; `0` means the fallback.
            staff_alerted (bool): `true` only while the run is still going AND staff were really paged about it (the hung-
                install page fires once at the later of p90 and 12 minutes). The screen says "our team has been alerted" only
                when this is `true`; past p90 alone is not a page.
            retry (SiteInstallStateRetry):
    """

    application: SiteInstallStateApplication
    state: SiteInstallStateState
    started_at: datetime.datetime | None
    elapsed_seconds: int
    p50_seconds: int
    p90_seconds: int
    timing_samples: int
    staff_alerted: bool
    retry: SiteInstallStateRetry

    def to_dict(self) -> dict[str, Any]:
        application = self.application.to_dict()

        state = self.state.value

        started_at: None | str
        if isinstance(self.started_at, datetime.datetime):
            started_at = self.started_at.isoformat()
        else:
            started_at = self.started_at

        elapsed_seconds = self.elapsed_seconds

        p50_seconds = self.p50_seconds

        p90_seconds = self.p90_seconds

        timing_samples = self.timing_samples

        staff_alerted = self.staff_alerted

        retry = self.retry.to_dict()

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "application": application,
                "state": state,
                "started_at": started_at,
                "elapsed_seconds": elapsed_seconds,
                "p50_seconds": p50_seconds,
                "p90_seconds": p90_seconds,
                "timing_samples": timing_samples,
                "staff_alerted": staff_alerted,
                "retry": retry,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_install_state_application import SiteInstallStateApplication  # noqa: PLC0415
        from ..models.site_install_state_retry import SiteInstallStateRetry  # noqa: PLC0415

        d = dict(src_dict)
        application = SiteInstallStateApplication.from_dict(d.pop("application"))

        state = SiteInstallStateState(d.pop("state"))

        def _parse_started_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                started_at_type_0 = datetime.datetime.fromisoformat(data)

                return started_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        started_at = _parse_started_at(d.pop("started_at"))

        elapsed_seconds = d.pop("elapsed_seconds")

        p50_seconds = d.pop("p50_seconds")

        p90_seconds = d.pop("p90_seconds")

        timing_samples = d.pop("timing_samples")

        staff_alerted = d.pop("staff_alerted")

        retry = SiteInstallStateRetry.from_dict(d.pop("retry"))

        site_install_state = cls(
            application=application,
            state=state,
            started_at=started_at,
            elapsed_seconds=elapsed_seconds,
            p50_seconds=p50_seconds,
            p90_seconds=p90_seconds,
            timing_samples=timing_samples,
            staff_alerted=staff_alerted,
            retry=retry,
        )

        return site_install_state
