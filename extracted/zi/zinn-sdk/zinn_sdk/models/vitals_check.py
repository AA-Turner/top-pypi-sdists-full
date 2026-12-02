from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.vitals_check_status import VitalsCheckStatus
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.site_vitals import SiteVitals


T = TypeVar("T", bound="VitalsCheck")


@_attrs_define
class VitalsCheck:
    """
    Attributes:
        id (UUID):
        url (str): The normalised absolute URL that was (or is being) measured.
        status (VitalsCheckStatus): `failed` is a finished state with a customer-readable `error`, not an infrastructure
            fault — a page that is down or blocked to crawlers reaches it.
        cached (bool): True when this is a stored measurement of the same URL served from the cache window rather than a
            run that was just started. Render `measured_at` rather than implying the page was re-measured.
        error (str): Empty unless `status` is `failed`. A sentence written for a customer to act on; never a stack trace
            or an internal hostname. **English, and a FALLBACK** — it is authored server-side and stored, so it cannot be
            translated afterwards. Render `error_code` where you know it.
        error_code (str): A stable machine reason the client turns into a localised sentence: `no_data`, `no_result`,
            `check_failed`, `timed_out`. Empty unless `status` is `failed`. New members are additive — an unknown code falls
            back to `error` rather than rendering a raw key at the customer.
        created_at (datetime.datetime):
        remaining_today (int | None): Checks left in this organisation's rolling daily allowance, so the UI can warn
            before the button is refused rather than only explaining a `429` afterwards. **`null` means no cap at all**,
            which is what staff get (`docs/61` §2.3 has always said "staff: unlimited (audited)"). Nullable rather than a
            large number: a countdown beside a button that never stops working is its own kind of wrong.
        finished_at (datetime.datetime | None | Unset):
        result (None | SiteVitals | Unset): The measurement, present once `status` is `done`. Null while queued or
            running and on failure — never a zeroed placeholder, which would render as a real measurement of a page that was
            not measured.
    """

    id: UUID
    url: str
    status: VitalsCheckStatus
    cached: bool
    error: str
    error_code: str
    created_at: datetime.datetime
    remaining_today: int | None
    finished_at: datetime.datetime | None | Unset = UNSET
    result: None | SiteVitals | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.site_vitals import SiteVitals  # noqa: PLC0415

        id = str(self.id)

        url = self.url

        status = self.status.value

        cached = self.cached

        error = self.error

        error_code = self.error_code

        created_at = self.created_at.isoformat()

        remaining_today: int | None
        remaining_today = self.remaining_today

        finished_at: None | str | Unset
        if isinstance(self.finished_at, Unset):
            finished_at = UNSET
        elif isinstance(self.finished_at, datetime.datetime):
            finished_at = self.finished_at.isoformat()
        else:
            finished_at = self.finished_at

        result: dict[str, Any] | None | Unset
        if isinstance(self.result, Unset):
            result = UNSET
        elif isinstance(self.result, SiteVitals):
            result = self.result.to_dict()
        else:
            result = self.result

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "url": url,
                "status": status,
                "cached": cached,
                "error": error,
                "error_code": error_code,
                "created_at": created_at,
                "remaining_today": remaining_today,
            }
        )
        if finished_at is not UNSET:
            field_dict["finished_at"] = finished_at
        if result is not UNSET:
            field_dict["result"] = result

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_vitals import SiteVitals  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        url = d.pop("url")

        status = VitalsCheckStatus(d.pop("status"))

        cached = d.pop("cached")

        error = d.pop("error")

        error_code = d.pop("error_code")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        def _parse_remaining_today(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        remaining_today = _parse_remaining_today(d.pop("remaining_today"))

        def _parse_finished_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                finished_at_type_0 = datetime.datetime.fromisoformat(data)

                return finished_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        finished_at = _parse_finished_at(d.pop("finished_at", UNSET))

        def _parse_result(data: object) -> None | SiteVitals | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                result_type_1 = SiteVitals.from_dict(data)

                return result_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | SiteVitals | Unset, data)

        result = _parse_result(d.pop("result", UNSET))

        vitals_check = cls(
            id=id,
            url=url,
            status=status,
            cached=cached,
            error=error,
            error_code=error_code,
            created_at=created_at,
            remaining_today=remaining_today,
            finished_at=finished_at,
            result=result,
        )

        vitals_check.additional_properties = d
        return vitals_check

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
