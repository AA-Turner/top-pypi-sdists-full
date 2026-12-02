from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.seo_crux_form_factor import SeoCruxFormFactor
from ..models.seo_crux_overall_type_1 import SeoCruxOverallType1
from ..models.seo_crux_overall_type_2_type_1 import SeoCruxOverallType2Type1
from ..models.seo_crux_overall_type_3_type_1 import SeoCruxOverallType3Type1
from ..models.seo_crux_scope import SeoCruxScope
from ..models.seo_crux_source import SeoCruxSource

if TYPE_CHECKING:
    from ..models.seo_crux_collection_period_type_0 import SeoCruxCollectionPeriodType0
    from ..models.seo_crux_metrics import SeoCruxMetrics


T = TypeVar("T", bound="SeoCrux")


@_attrs_define
class SeoCrux:
    """
    Attributes:
        url (str): The origin or page that was looked up.
        scope (SeoCruxScope):
        form_factor (SeoCruxFormFactor):
        source (SeoCruxSource):
        has_data (bool): False when the site is below CrUX's traffic threshold.
        metrics (SeoCruxMetrics): Keyed `lcp`, `inp`, `cls`, `fcp`, `ttfb`; absent metrics are omitted.
        overall (None | SeoCruxOverallType1 | SeoCruxOverallType2Type1 | SeoCruxOverallType3Type1): Google's Core Web
            Vitals assessment (LCP, INP and CLS all good = good).
        collection_period (None | SeoCruxCollectionPeriodType0):
        fetched_at (datetime.datetime):
        cached (bool):
    """

    url: str
    scope: SeoCruxScope
    form_factor: SeoCruxFormFactor
    source: SeoCruxSource
    has_data: bool
    metrics: SeoCruxMetrics
    overall: None | SeoCruxOverallType1 | SeoCruxOverallType2Type1 | SeoCruxOverallType3Type1
    collection_period: None | SeoCruxCollectionPeriodType0
    fetched_at: datetime.datetime
    cached: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.seo_crux_collection_period_type_0 import SeoCruxCollectionPeriodType0  # noqa: PLC0415

        url = self.url

        scope = self.scope.value

        form_factor = self.form_factor.value

        source = self.source.value

        has_data = self.has_data

        metrics = self.metrics.to_dict()

        overall: None | str
        if isinstance(self.overall, SeoCruxOverallType1):
            overall = self.overall.value
        elif isinstance(self.overall, SeoCruxOverallType2Type1):
            overall = self.overall.value
        elif isinstance(self.overall, SeoCruxOverallType3Type1):
            overall = self.overall.value
        else:
            overall = self.overall

        collection_period: dict[str, Any] | None
        if isinstance(self.collection_period, SeoCruxCollectionPeriodType0):
            collection_period = self.collection_period.to_dict()
        else:
            collection_period = self.collection_period

        fetched_at = self.fetched_at.isoformat()

        cached = self.cached

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "url": url,
                "scope": scope,
                "form_factor": form_factor,
                "source": source,
                "has_data": has_data,
                "metrics": metrics,
                "overall": overall,
                "collection_period": collection_period,
                "fetched_at": fetched_at,
                "cached": cached,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.seo_crux_collection_period_type_0 import SeoCruxCollectionPeriodType0  # noqa: PLC0415
        from ..models.seo_crux_metrics import SeoCruxMetrics  # noqa: PLC0415

        d = dict(src_dict)
        url = d.pop("url")

        scope = SeoCruxScope(d.pop("scope"))

        form_factor = SeoCruxFormFactor(d.pop("form_factor"))

        source = SeoCruxSource(d.pop("source"))

        has_data = d.pop("has_data")

        metrics = SeoCruxMetrics.from_dict(d.pop("metrics"))

        def _parse_overall(
            data: object,
        ) -> None | SeoCruxOverallType1 | SeoCruxOverallType2Type1 | SeoCruxOverallType3Type1:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                overall_type_1 = SeoCruxOverallType1(data)

                return overall_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                overall_type_2_type_1 = SeoCruxOverallType2Type1(data)

                return overall_type_2_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                overall_type_3_type_1 = SeoCruxOverallType3Type1(data)

                return overall_type_3_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | SeoCruxOverallType1 | SeoCruxOverallType2Type1 | SeoCruxOverallType3Type1, data)

        overall = _parse_overall(d.pop("overall"))

        def _parse_collection_period(data: object) -> None | SeoCruxCollectionPeriodType0:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                collection_period_type_0 = SeoCruxCollectionPeriodType0.from_dict(data)

                return collection_period_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | SeoCruxCollectionPeriodType0, data)

        collection_period = _parse_collection_period(d.pop("collection_period"))

        fetched_at = datetime.datetime.fromisoformat(d.pop("fetched_at"))

        cached = d.pop("cached")

        seo_crux = cls(
            url=url,
            scope=scope,
            form_factor=form_factor,
            source=source,
            has_data=has_data,
            metrics=metrics,
            overall=overall,
            collection_period=collection_period,
            fetched_at=fetched_at,
            cached=cached,
        )

        seo_crux.additional_properties = d
        return seo_crux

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
