from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AiModelUsage")


@_attrs_define
class AiModelUsage:
    """Totals for one driver/model pair over the reporting window.

    Attributes:
        driver (str):
        model (str):
        calls (int):
        cached_calls (int): Calls served from the AI Gateway edge cache — no provider tokens spent.
        failures (int):
        prompt_tokens (int):
        completion_tokens (int):
        estimated_spend_usd (str): Decimal string, never a float. An ESTIMATE from published list prices for
            observability — not an accounting record and never invoiced. Example: 0.004215.
        avg_latency_ms (int | None):
    """

    driver: str
    model: str
    calls: int
    cached_calls: int
    failures: int
    prompt_tokens: int
    completion_tokens: int
    estimated_spend_usd: str
    avg_latency_ms: int | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        driver = self.driver

        model = self.model

        calls = self.calls

        cached_calls = self.cached_calls

        failures = self.failures

        prompt_tokens = self.prompt_tokens

        completion_tokens = self.completion_tokens

        estimated_spend_usd = self.estimated_spend_usd

        avg_latency_ms: int | None
        avg_latency_ms = self.avg_latency_ms

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "driver": driver,
                "model": model,
                "calls": calls,
                "cached_calls": cached_calls,
                "failures": failures,
                "prompt_tokens": prompt_tokens,
                "completion_tokens": completion_tokens,
                "estimated_spend_usd": estimated_spend_usd,
                "avg_latency_ms": avg_latency_ms,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        driver = d.pop("driver")

        model = d.pop("model")

        calls = d.pop("calls")

        cached_calls = d.pop("cached_calls")

        failures = d.pop("failures")

        prompt_tokens = d.pop("prompt_tokens")

        completion_tokens = d.pop("completion_tokens")

        estimated_spend_usd = d.pop("estimated_spend_usd")

        def _parse_avg_latency_ms(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        avg_latency_ms = _parse_avg_latency_ms(d.pop("avg_latency_ms"))

        ai_model_usage = cls(
            driver=driver,
            model=model,
            calls=calls,
            cached_calls=cached_calls,
            failures=failures,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            estimated_spend_usd=estimated_spend_usd,
            avg_latency_ms=avg_latency_ms,
        )

        ai_model_usage.additional_properties = d
        return ai_model_usage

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
