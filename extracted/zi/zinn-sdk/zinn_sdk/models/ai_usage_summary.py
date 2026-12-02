from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.ai_model_usage import AiModelUsage


T = TypeVar("T", bound="AiUsageSummary")


@_attrs_define
class AiUsageSummary:
    """Platform-wide LLM totals over the reporting window.

    Attributes:
        since (datetime.date):
        calls (int):
        cached_calls (int):
        cache_hit_pct (float):
        failures (int):
        estimated_spend_usd (str):  Example: 1.284000.
        models (list[AiModelUsage]):
    """

    since: datetime.date
    calls: int
    cached_calls: int
    cache_hit_pct: float
    failures: int
    estimated_spend_usd: str
    models: list[AiModelUsage]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        since = self.since.isoformat()

        calls = self.calls

        cached_calls = self.cached_calls

        cache_hit_pct = self.cache_hit_pct

        failures = self.failures

        estimated_spend_usd = self.estimated_spend_usd

        models = []
        for models_item_data in self.models:
            models_item = models_item_data.to_dict()
            models.append(models_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "since": since,
                "calls": calls,
                "cached_calls": cached_calls,
                "cache_hit_pct": cache_hit_pct,
                "failures": failures,
                "estimated_spend_usd": estimated_spend_usd,
                "models": models,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ai_model_usage import AiModelUsage  # noqa: PLC0415

        d = dict(src_dict)
        since = datetime.date.fromisoformat(d.pop("since"))

        calls = d.pop("calls")

        cached_calls = d.pop("cached_calls")

        cache_hit_pct = d.pop("cache_hit_pct")

        failures = d.pop("failures")

        estimated_spend_usd = d.pop("estimated_spend_usd")

        models = []
        _models = d.pop("models")
        for models_item_data in _models:
            models_item = AiModelUsage.from_dict(models_item_data)

            models.append(models_item)

        ai_usage_summary = cls(
            since=since,
            calls=calls,
            cached_calls=cached_calls,
            cache_hit_pct=cache_hit_pct,
            failures=failures,
            estimated_spend_usd=estimated_spend_usd,
            models=models,
        )

        ai_usage_summary.additional_properties = d
        return ai_usage_summary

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
