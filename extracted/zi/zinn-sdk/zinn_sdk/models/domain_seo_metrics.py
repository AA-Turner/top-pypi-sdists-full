from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.domain_seo_metrics_state import DomainSeoMetricsState
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.seo_authority_metrics import SeoAuthorityMetrics


T = TypeVar("T", bound="DomainSeoMetrics")


@_attrs_define
class DomainSeoMetrics:
    """A domain's authority reading, or an explicit statement that there is not one. `state` is the field to branch on —
    never infer "no authority" from null metrics.

        Attributes:
            fqdn (str):
            state (DomainSeoMetricsState): `measured` — the provider returned figures (which may be zero, a real
                measurement). `not_in_index` — the provider answered and has never crawled this domain. `never_fetched` — no
                reading has been requested yet.
            is_stale (bool): True when the reading is older than the 24h refresh window, or absent entirely. A hint that a
                refresh is worth its allowance — not an indication the figures are wrong.
            measured_at (datetime.datetime | None | Unset): When the stored reading was taken. Null when never fetched.
            metrics (None | SeoAuthorityMetrics | Unset):
    """

    fqdn: str
    state: DomainSeoMetricsState
    is_stale: bool
    measured_at: datetime.datetime | None | Unset = UNSET
    metrics: None | SeoAuthorityMetrics | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.seo_authority_metrics import SeoAuthorityMetrics  # noqa: PLC0415

        fqdn = self.fqdn

        state = self.state.value

        is_stale = self.is_stale

        measured_at: None | str | Unset
        if isinstance(self.measured_at, Unset):
            measured_at = UNSET
        elif isinstance(self.measured_at, datetime.datetime):
            measured_at = self.measured_at.isoformat()
        else:
            measured_at = self.measured_at

        metrics: dict[str, Any] | None | Unset
        if isinstance(self.metrics, Unset):
            metrics = UNSET
        elif isinstance(self.metrics, SeoAuthorityMetrics):
            metrics = self.metrics.to_dict()
        else:
            metrics = self.metrics

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "fqdn": fqdn,
                "state": state,
                "is_stale": is_stale,
            }
        )
        if measured_at is not UNSET:
            field_dict["measured_at"] = measured_at
        if metrics is not UNSET:
            field_dict["metrics"] = metrics

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.seo_authority_metrics import SeoAuthorityMetrics  # noqa: PLC0415

        d = dict(src_dict)
        fqdn = d.pop("fqdn")

        state = DomainSeoMetricsState(d.pop("state"))

        is_stale = d.pop("is_stale")

        def _parse_measured_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                measured_at_type_0 = datetime.datetime.fromisoformat(data)

                return measured_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        measured_at = _parse_measured_at(d.pop("measured_at", UNSET))

        def _parse_metrics(data: object) -> None | SeoAuthorityMetrics | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                metrics_type_1 = SeoAuthorityMetrics.from_dict(data)

                return metrics_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | SeoAuthorityMetrics | Unset, data)

        metrics = _parse_metrics(d.pop("metrics", UNSET))

        domain_seo_metrics = cls(
            fqdn=fqdn,
            state=state,
            is_stale=is_stale,
            measured_at=measured_at,
            metrics=metrics,
        )

        domain_seo_metrics.additional_properties = d
        return domain_seo_metrics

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
