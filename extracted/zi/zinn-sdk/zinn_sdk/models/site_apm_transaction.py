from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

T = TypeVar("T", bound="SiteApmTransaction")


@_attrs_define
class SiteApmTransaction:
    """One page, aggregated over the requested window. The `transaction` is a NORMALISED path — `/2026/09/a-post/` and
    `/2026/08/another/` both fold to `/{year}/{month}/{slug}` — because ranking raw permalinks on a blog produces four
    hundred rows of one sample each and answers nothing.

        Attributes:
            transaction (str):
            method (str):
            samples (int):
            total_ms (int):
            avg_duration_ms (int):
            p95_duration_ms (int | None): The 95th percentile of PHP time for this page, in milliseconds — 95% of these
                requests finished within it.

                ⛔ `null` means *not enough requests to state a percentile*, and is NOT zero. A zero would read as "instant",
                which is the most flattering possible misreading of "we do not know" (§2.44). Below the engine's sample floor
                the 95th percentile is simply the maximum, which `max_duration_ms` already carries.

                ⭐ Derived from a stored duration HISTOGRAM, not from a stored percentile: percentiles cannot be averaged, so a
                stored p95 could never be merged across a re-collected window nor summed across pages. A histogram is exactly
                additive.
            max_duration_ms (int):
            throttled_ms (int): Milliseconds these requests spent **stopped** at the account's resource ceiling. Separate
                from the total on purpose: it is what turns *"the site is slow"* into *"the plan is too small"*, and folding it
                in hides the one actionable number.
            error_count (int):
            cache_miss_count (int): How many of these requests could not be served from the page cache. A cache miss on a
                page that should hit is usually the entire explanation for a slow site.

                ⛔ Named `error_count` / `cache_miss_count` rather than `errors` / `cache_misses`, matching the model. `errors`
                would shadow DRF's own `Serializer.errors` (the validation-error map) on the serializer that renders this — a
                real footgun, caught by `mypy --strict` rather than by a person.
    """

    transaction: str
    method: str
    samples: int
    total_ms: int
    avg_duration_ms: int
    p95_duration_ms: int | None
    max_duration_ms: int
    throttled_ms: int
    error_count: int
    cache_miss_count: int

    def to_dict(self) -> dict[str, Any]:
        transaction = self.transaction

        method = self.method

        samples = self.samples

        total_ms = self.total_ms

        avg_duration_ms = self.avg_duration_ms

        p95_duration_ms: int | None
        p95_duration_ms = self.p95_duration_ms

        max_duration_ms = self.max_duration_ms

        throttled_ms = self.throttled_ms

        error_count = self.error_count

        cache_miss_count = self.cache_miss_count

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "transaction": transaction,
                "method": method,
                "samples": samples,
                "total_ms": total_ms,
                "avg_duration_ms": avg_duration_ms,
                "p95_duration_ms": p95_duration_ms,
                "max_duration_ms": max_duration_ms,
                "throttled_ms": throttled_ms,
                "error_count": error_count,
                "cache_miss_count": cache_miss_count,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        transaction = d.pop("transaction")

        method = d.pop("method")

        samples = d.pop("samples")

        total_ms = d.pop("total_ms")

        avg_duration_ms = d.pop("avg_duration_ms")

        def _parse_p95_duration_ms(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        p95_duration_ms = _parse_p95_duration_ms(d.pop("p95_duration_ms"))

        max_duration_ms = d.pop("max_duration_ms")

        throttled_ms = d.pop("throttled_ms")

        error_count = d.pop("error_count")

        cache_miss_count = d.pop("cache_miss_count")

        site_apm_transaction = cls(
            transaction=transaction,
            method=method,
            samples=samples,
            total_ms=total_ms,
            avg_duration_ms=avg_duration_ms,
            p95_duration_ms=p95_duration_ms,
            max_duration_ms=max_duration_ms,
            throttled_ms=throttled_ms,
            error_count=error_count,
            cache_miss_count=cache_miss_count,
        )

        return site_apm_transaction
