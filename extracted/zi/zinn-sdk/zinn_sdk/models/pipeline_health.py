from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="PipelineHealth")


@_attrs_define
class PipelineHealth:
    """
    Attributes:
        provider (str):  Example: Gemini (Cloudflare AI Gateway).
        queue_depth (int):
        in_flight (int): Rows a worker has claimed. Includes `stranded` — read the two together: this number alone
            cannot tell busy from abandoned.
        failed_last_24h (int): Row failures **plus** provider-level failures from the LLM rollup, over 24 hours.
            Deliberately not the same number as the coverage matrix's `failed`, which counts rows sitting in `failed` right
            now.
        healthy (bool):
        stranded (int): Claimed rows whose lease has expired — a worker died holding them and nothing retries until the
            lease lapses. A subset of `in_flight`. One is a deploy; a standing population is a crash loop. 195 of these
            rendered as a contented "In flight: 195" for five hours while 50 locales could not export (#790).
        stale_total (int): Total locale-strings currently stale platform-wide.
        awaiting_human (int): Strings waiting on a person — the depth of `listHumanTranslationQueue`. Counted here
            rather than inferred from that endpoint's page, because a cursor page is not a total: the admin tile read 50
            against a real 116 until this field existed.
        last_run_at (datetime.datetime | None | Unset):
        avg_latency_ms (int | None | Unset):
    """

    provider: str
    queue_depth: int
    in_flight: int
    failed_last_24h: int
    healthy: bool
    stranded: int
    stale_total: int
    awaiting_human: int
    last_run_at: datetime.datetime | None | Unset = UNSET
    avg_latency_ms: int | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        provider = self.provider

        queue_depth = self.queue_depth

        in_flight = self.in_flight

        failed_last_24h = self.failed_last_24h

        healthy = self.healthy

        stranded = self.stranded

        stale_total = self.stale_total

        awaiting_human = self.awaiting_human

        last_run_at: None | str | Unset
        if isinstance(self.last_run_at, Unset):
            last_run_at = UNSET
        elif isinstance(self.last_run_at, datetime.datetime):
            last_run_at = self.last_run_at.isoformat()
        else:
            last_run_at = self.last_run_at

        avg_latency_ms: int | None | Unset
        if isinstance(self.avg_latency_ms, Unset):
            avg_latency_ms = UNSET
        else:
            avg_latency_ms = self.avg_latency_ms

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "provider": provider,
                "queue_depth": queue_depth,
                "in_flight": in_flight,
                "failed_last_24h": failed_last_24h,
                "healthy": healthy,
                "stranded": stranded,
                "stale_total": stale_total,
                "awaiting_human": awaiting_human,
            }
        )
        if last_run_at is not UNSET:
            field_dict["last_run_at"] = last_run_at
        if avg_latency_ms is not UNSET:
            field_dict["avg_latency_ms"] = avg_latency_ms

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        provider = d.pop("provider")

        queue_depth = d.pop("queue_depth")

        in_flight = d.pop("in_flight")

        failed_last_24h = d.pop("failed_last_24h")

        healthy = d.pop("healthy")

        stranded = d.pop("stranded")

        stale_total = d.pop("stale_total")

        awaiting_human = d.pop("awaiting_human")

        def _parse_last_run_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_run_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_run_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        last_run_at = _parse_last_run_at(d.pop("last_run_at", UNSET))

        def _parse_avg_latency_ms(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        avg_latency_ms = _parse_avg_latency_ms(d.pop("avg_latency_ms", UNSET))

        pipeline_health = cls(
            provider=provider,
            queue_depth=queue_depth,
            in_flight=in_flight,
            failed_last_24h=failed_last_24h,
            healthy=healthy,
            stranded=stranded,
            stale_total=stale_total,
            awaiting_human=awaiting_human,
            last_run_at=last_run_at,
            avg_latency_ms=avg_latency_ms,
        )

        pipeline_health.additional_properties = d
        return pipeline_health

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
