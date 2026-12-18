from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.seo_index_check_currency import SeoIndexCheckCurrency
from ..models.seo_index_check_status import SeoIndexCheckStatus

if TYPE_CHECKING:
    from ..models.seo_index_check_results_item import SeoIndexCheckResultsItem


T = TypeVar("T", bound="SeoIndexCheck")


@_attrs_define
class SeoIndexCheck:
    """
    Attributes:
        id (UUID):
        status (SeoIndexCheckStatus):
        urls (int):
        indexed (int):
        not_indexed (int):
        unknown (int): Pages the index could not be asked about — refunded.
        results (list[SeoIndexCheckResultsItem]):
        price_micros (int): Price per page, USD micros.
        charged_micros (int): Debited up front.
        refunded_micros (int): Returned for unanswered pages.
        currency (SeoIndexCheckCurrency):
        created_at (datetime.datetime):
        finished_at (datetime.datetime | None):
    """

    id: UUID
    status: SeoIndexCheckStatus
    urls: int
    indexed: int
    not_indexed: int
    unknown: int
    results: list[SeoIndexCheckResultsItem]
    price_micros: int
    charged_micros: int
    refunded_micros: int
    currency: SeoIndexCheckCurrency
    created_at: datetime.datetime
    finished_at: datetime.datetime | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        status = self.status.value

        urls = self.urls

        indexed = self.indexed

        not_indexed = self.not_indexed

        unknown = self.unknown

        results = []
        for results_item_data in self.results:
            results_item = results_item_data.to_dict()
            results.append(results_item)

        price_micros = self.price_micros

        charged_micros = self.charged_micros

        refunded_micros = self.refunded_micros

        currency = self.currency.value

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
                "status": status,
                "urls": urls,
                "indexed": indexed,
                "not_indexed": not_indexed,
                "unknown": unknown,
                "results": results,
                "price_micros": price_micros,
                "charged_micros": charged_micros,
                "refunded_micros": refunded_micros,
                "currency": currency,
                "created_at": created_at,
                "finished_at": finished_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.seo_index_check_results_item import SeoIndexCheckResultsItem  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        status = SeoIndexCheckStatus(d.pop("status"))

        urls = d.pop("urls")

        indexed = d.pop("indexed")

        not_indexed = d.pop("not_indexed")

        unknown = d.pop("unknown")

        results = []
        _results = d.pop("results")
        for results_item_data in _results:
            results_item = SeoIndexCheckResultsItem.from_dict(results_item_data)

            results.append(results_item)

        price_micros = d.pop("price_micros")

        charged_micros = d.pop("charged_micros")

        refunded_micros = d.pop("refunded_micros")

        currency = SeoIndexCheckCurrency(d.pop("currency"))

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

        seo_index_check = cls(
            id=id,
            status=status,
            urls=urls,
            indexed=indexed,
            not_indexed=not_indexed,
            unknown=unknown,
            results=results,
            price_micros=price_micros,
            charged_micros=charged_micros,
            refunded_micros=refunded_micros,
            currency=currency,
            created_at=created_at,
            finished_at=finished_at,
        )

        seo_index_check.additional_properties = d
        return seo_index_check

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
