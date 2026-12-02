from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

T = TypeVar("T", bound="SiteCertificateReissueRun")


@_attrs_define
class SiteCertificateReissueRun:
    """The latest certificate re-issue run for a site (P4-014).

    Attributes:
        status (str): `none` (never ran), `running`, `completed`, `failed`, `timed_out`, `terminated`, `canceled` or
            `continued_as_new` — Temporal's run status, lower-cased.
        result (str): The run's own answer once `completed`: `issued`, `already_covered`, `deferred`, `skipped` or
            `failed`. Empty while running.
        started_at (datetime.datetime | None):
        closed_at (datetime.datetime | None):
    """

    status: str
    result: str
    started_at: datetime.datetime | None
    closed_at: datetime.datetime | None

    def to_dict(self) -> dict[str, Any]:
        status = self.status

        result = self.result

        started_at: None | str
        if isinstance(self.started_at, datetime.datetime):
            started_at = self.started_at.isoformat()
        else:
            started_at = self.started_at

        closed_at: None | str
        if isinstance(self.closed_at, datetime.datetime):
            closed_at = self.closed_at.isoformat()
        else:
            closed_at = self.closed_at

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "status": status,
                "result": result,
                "started_at": started_at,
                "closed_at": closed_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        status = d.pop("status")

        result = d.pop("result")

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

        def _parse_closed_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                closed_at_type_0 = datetime.datetime.fromisoformat(data)

                return closed_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        closed_at = _parse_closed_at(d.pop("closed_at"))

        site_certificate_reissue_run = cls(
            status=status,
            result=result,
            started_at=started_at,
            closed_at=closed_at,
        )

        return site_certificate_reissue_run
