from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_history_import_revenue_source import AdsHistoryImportRevenueSource
from ..models.ads_history_import_status import AdsHistoryImportStatus

if TYPE_CHECKING:
    from ..models.ads_history_import_evidence import AdsHistoryImportEvidence
    from ..models.ads_history_seed import AdsHistorySeed
    from ..models.ads_history_thresholds import AdsHistoryThresholds


T = TypeVar("T", bound="AdsHistoryImport")


@_attrs_define
class AdsHistoryImport:
    """One history import (za-159, docs/1006 §80). Money in integer minor units of `currency`; ad-network costs in micros.

    Attributes:
        id (UUID):
        connection_id (UUID):
        source_connection_id (None | UUID):
        revenue_source (AdsHistoryImportRevenueSource):
        window_start (datetime.date):
        window_end (datetime.date):
        currency (str):
        thresholds (AdsHistoryThresholds): History-import thresholds (za-159, docs/1006 §80); the Recommended defaults
            when returned as `recommended`.
        months_read (int):
        months_total (int):
        status (AdsHistoryImportStatus):
        error (str): Why a failed import stopped, e.g. `sourceNotYours`, `notInGoodStanding`, `sourceNeedsReconnect`.
        evidence (AdsHistoryImportEvidence):
        seeds (list[AdsHistorySeed]):
        created_at (datetime.datetime):
        finished_at (datetime.datetime | None):
    """

    id: UUID
    connection_id: UUID
    source_connection_id: None | UUID
    revenue_source: AdsHistoryImportRevenueSource
    window_start: datetime.date
    window_end: datetime.date
    currency: str
    thresholds: AdsHistoryThresholds
    months_read: int
    months_total: int
    status: AdsHistoryImportStatus
    error: str
    evidence: AdsHistoryImportEvidence
    seeds: list[AdsHistorySeed]
    created_at: datetime.datetime
    finished_at: datetime.datetime | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        connection_id = str(self.connection_id)

        source_connection_id: None | str
        if isinstance(self.source_connection_id, UUID):
            source_connection_id = str(self.source_connection_id)
        else:
            source_connection_id = self.source_connection_id

        revenue_source = self.revenue_source.value

        window_start = self.window_start.isoformat()

        window_end = self.window_end.isoformat()

        currency = self.currency

        thresholds = self.thresholds.to_dict()

        months_read = self.months_read

        months_total = self.months_total

        status = self.status.value

        error = self.error

        evidence = self.evidence.to_dict()

        seeds = []
        for seeds_item_data in self.seeds:
            seeds_item = seeds_item_data.to_dict()
            seeds.append(seeds_item)

        created_at = self.created_at.isoformat()

        finished_at: None | str
        if isinstance(self.finished_at, datetime.datetime):
            finished_at = self.finished_at.isoformat()
        else:
            finished_at = self.finished_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "connection_id": connection_id,
                "source_connection_id": source_connection_id,
                "revenue_source": revenue_source,
                "window_start": window_start,
                "window_end": window_end,
                "currency": currency,
                "thresholds": thresholds,
                "months_read": months_read,
                "months_total": months_total,
                "status": status,
                "error": error,
                "evidence": evidence,
                "seeds": seeds,
                "created_at": created_at,
                "finished_at": finished_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_history_import_evidence import AdsHistoryImportEvidence  # noqa: PLC0415
        from ..models.ads_history_seed import AdsHistorySeed  # noqa: PLC0415
        from ..models.ads_history_thresholds import AdsHistoryThresholds  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        connection_id = UUID(d.pop("connection_id"))

        def _parse_source_connection_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                source_connection_id_type_0 = UUID(data)

                return source_connection_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        source_connection_id = _parse_source_connection_id(d.pop("source_connection_id"))

        revenue_source = AdsHistoryImportRevenueSource(d.pop("revenue_source"))

        window_start = datetime.date.fromisoformat(d.pop("window_start"))

        window_end = datetime.date.fromisoformat(d.pop("window_end"))

        currency = d.pop("currency")

        thresholds = AdsHistoryThresholds.from_dict(d.pop("thresholds"))

        months_read = d.pop("months_read")

        months_total = d.pop("months_total")

        status = AdsHistoryImportStatus(d.pop("status"))

        error = d.pop("error")

        evidence = AdsHistoryImportEvidence.from_dict(d.pop("evidence"))

        seeds = []
        _seeds = d.pop("seeds")
        for seeds_item_data in _seeds:
            seeds_item = AdsHistorySeed.from_dict(seeds_item_data)

            seeds.append(seeds_item)

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        def _parse_finished_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                finished_at_type_0 = datetime.datetime.fromisoformat(data)

                return finished_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        finished_at = _parse_finished_at(d.pop("finished_at"))

        ads_history_import = cls(
            id=id,
            connection_id=connection_id,
            source_connection_id=source_connection_id,
            revenue_source=revenue_source,
            window_start=window_start,
            window_end=window_end,
            currency=currency,
            thresholds=thresholds,
            months_read=months_read,
            months_total=months_total,
            status=status,
            error=error,
            evidence=evidence,
            seeds=seeds,
            created_at=created_at,
            finished_at=finished_at,
        )

        ads_history_import.additional_properties = d
        return ads_history_import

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
