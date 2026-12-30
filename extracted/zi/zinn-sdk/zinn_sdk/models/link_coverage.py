from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="LinkCoverage")


@_attrs_define
class LinkCoverage:
    """How much of the estate the report is based on. ⛔ Without it a customer cannot tell *"no outbound links"* from
    *"never scanned"*, and those lead to opposite actions.

        Attributes:
            sites_scanned (int):
            sites_pending (int):
            sites_partial (int): Sites whose latest scan did not read every page (more pages than one scan reads, or a page
                that could not be opened). Counted in neither `sites_scanned` nor `sites_pending`. A partial scan never removes
                a link from the report.
            scans_start_when_paid (bool | Unset): An org in scope is on a free trial only, so the nightly link scan does not
                read its sites until it moves to a paid plan; the report says so.
            oldest_scan_at (datetime.datetime | None | Unset):
            newest_scan_at (datetime.datetime | None | Unset):
    """

    sites_scanned: int
    sites_pending: int
    sites_partial: int
    scans_start_when_paid: bool | Unset = UNSET
    oldest_scan_at: datetime.datetime | None | Unset = UNSET
    newest_scan_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        sites_scanned = self.sites_scanned

        sites_pending = self.sites_pending

        sites_partial = self.sites_partial

        scans_start_when_paid = self.scans_start_when_paid

        oldest_scan_at: None | str | Unset
        if isinstance(self.oldest_scan_at, Unset):
            oldest_scan_at = UNSET
        elif isinstance(self.oldest_scan_at, datetime.datetime):
            oldest_scan_at = self.oldest_scan_at.isoformat()
        else:
            oldest_scan_at = self.oldest_scan_at

        newest_scan_at: None | str | Unset
        if isinstance(self.newest_scan_at, Unset):
            newest_scan_at = UNSET
        elif isinstance(self.newest_scan_at, datetime.datetime):
            newest_scan_at = self.newest_scan_at.isoformat()
        else:
            newest_scan_at = self.newest_scan_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "sites_scanned": sites_scanned,
                "sites_pending": sites_pending,
                "sites_partial": sites_partial,
            }
        )
        if scans_start_when_paid is not UNSET:
            field_dict["scans_start_when_paid"] = scans_start_when_paid
        if oldest_scan_at is not UNSET:
            field_dict["oldest_scan_at"] = oldest_scan_at
        if newest_scan_at is not UNSET:
            field_dict["newest_scan_at"] = newest_scan_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        sites_scanned = d.pop("sites_scanned")

        sites_pending = d.pop("sites_pending")

        sites_partial = d.pop("sites_partial")

        scans_start_when_paid = d.pop("scans_start_when_paid", UNSET)

        def _parse_oldest_scan_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                oldest_scan_at_type_0 = datetime.datetime.fromisoformat(data)

                return oldest_scan_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        oldest_scan_at = _parse_oldest_scan_at(d.pop("oldest_scan_at", UNSET))

        def _parse_newest_scan_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                newest_scan_at_type_0 = datetime.datetime.fromisoformat(data)

                return newest_scan_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        newest_scan_at = _parse_newest_scan_at(d.pop("newest_scan_at", UNSET))

        link_coverage = cls(
            sites_scanned=sites_scanned,
            sites_pending=sites_pending,
            sites_partial=sites_partial,
            scans_start_when_paid=scans_start_when_paid,
            oldest_scan_at=oldest_scan_at,
            newest_scan_at=newest_scan_at,
        )

        link_coverage.additional_properties = d
        return link_coverage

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
