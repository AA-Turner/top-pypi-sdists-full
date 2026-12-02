from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.tax_rate_coverage_data_item import TaxRateCoverageDataItem


T = TypeVar("T", bound="TaxRateCoverage")


@_attrs_define
class TaxRateCoverage:
    """Which jurisdictions can be charged VAT today and which would silently be charged 0%.

    Attributes:
        as_of (datetime.date): The day the report was computed against. Stamped because "which jurisdictions charge 0%"
            is a question about a date, and this gets pasted into issues.
        oss_registered (bool): Whether an `EU` registration is in force. While `false` the other 26 member states are
            **not** listed as missing — there is nothing for them to be missing from yet.
        data (list[TaxRateCoverageDataItem]):
        total (int):
        missing (list[str]): Jurisdictions with no standard rate row in force. **These charge 0% VAT today.**
        missing_count (int):
        eu_rated_count (int): How many of the 27 EU member states have a standard rate in force today — reported
            **whether or not OSS is registered**, because it is the readiness question. While `oss_registered` is `false`
            only `GB` is examined, so `missing_count` can be `0` with every EU rate absent behind it; adding the OSS
            registration then makes every EU sale refuse for want of a rate. This field is how an operator sees that coming,
            and why rates are entered before the registration rather than after.
        eu_total (int): The size of the EU VAT area (27), so the count above reads as a fraction.
        last_synced_at (datetime.datetime | None): When a rate was last FETCHED from the published feed, or `null` if
            none ever has been. ⛔ Hand-entered rows (the UK) deliberately do not count — letting one reset the freshness
            clock would hide a sync dead for weeks. A stale rate table and a correct one are the same table, so this is the
            only way an operator can tell.
        next_sync_due_at (datetime.datetime): When the daily refresh next runs, derived from the same constant the
            Temporal schedule is built from so the screen cannot name a time nothing runs at.
    """

    as_of: datetime.date
    oss_registered: bool
    data: list[TaxRateCoverageDataItem]
    total: int
    missing: list[str]
    missing_count: int
    eu_rated_count: int
    eu_total: int
    last_synced_at: datetime.datetime | None
    next_sync_due_at: datetime.datetime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        as_of = self.as_of.isoformat()

        oss_registered = self.oss_registered

        data = []
        for data_item_data in self.data:
            data_item = data_item_data.to_dict()
            data.append(data_item)

        total = self.total

        missing = self.missing

        missing_count = self.missing_count

        eu_rated_count = self.eu_rated_count

        eu_total = self.eu_total

        last_synced_at: None | str
        if isinstance(self.last_synced_at, datetime.datetime):
            last_synced_at = self.last_synced_at.isoformat()
        else:
            last_synced_at = self.last_synced_at

        next_sync_due_at = self.next_sync_due_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "as_of": as_of,
                "oss_registered": oss_registered,
                "data": data,
                "total": total,
                "missing": missing,
                "missing_count": missing_count,
                "eu_rated_count": eu_rated_count,
                "eu_total": eu_total,
                "last_synced_at": last_synced_at,
                "next_sync_due_at": next_sync_due_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.tax_rate_coverage_data_item import TaxRateCoverageDataItem  # noqa: PLC0415

        d = dict(src_dict)
        as_of = datetime.date.fromisoformat(d.pop("as_of"))

        oss_registered = d.pop("oss_registered")

        data = []
        _data = d.pop("data")
        for data_item_data in _data:
            data_item = TaxRateCoverageDataItem.from_dict(data_item_data)

            data.append(data_item)

        total = d.pop("total")

        missing = cast(list[str], d.pop("missing"))

        missing_count = d.pop("missing_count")

        eu_rated_count = d.pop("eu_rated_count")

        eu_total = d.pop("eu_total")

        def _parse_last_synced_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_synced_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_synced_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        last_synced_at = _parse_last_synced_at(d.pop("last_synced_at"))

        next_sync_due_at = datetime.datetime.fromisoformat(d.pop("next_sync_due_at"))

        tax_rate_coverage = cls(
            as_of=as_of,
            oss_registered=oss_registered,
            data=data,
            total=total,
            missing=missing,
            missing_count=missing_count,
            eu_rated_count=eu_rated_count,
            eu_total=eu_total,
            last_synced_at=last_synced_at,
            next_sync_due_at=next_sync_due_at,
        )

        tax_rate_coverage.additional_properties = d
        return tax_rate_coverage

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
