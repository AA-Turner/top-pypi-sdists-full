from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.overage_rate import OverageRate


T = TypeVar("T", bound="OverageLadderVersion")


@_attrs_define
class OverageLadderVersion:
    """One **immutable** published version of an overage ladder. A metering period pins the version it started under, so
    publishing a new one never re-prices traffic already carried.

        Attributes:
            id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
                0190f1a2-3b4c-7d8e-9f01-234567890abc.
            version (int): 1-based
            is_active (bool): Whether NEW metering periods price against it. Mutable, unlike everything else here: retiring
                a version must not rewrite it, nor disturb periods already priced.
            thresholds_minor (list[int]): The running accrued totals a charge is raised at, ascending, in minor units of the
                ladder's currency.
            hard_ceiling_minor (int): The accrued total at which the machine is suspended **regardless of payment**. At or
                above the top rung, and deliberately not the same number: the ladder recovers revenue, the ceiling is the only
                thing that bounds our exposure.
            poll_interval_minutes (int): How often each machine on this ladder is metered. Re-read live on every sweep, so
                an edit governs machines already accruing.
            rates (list[OverageRate]): Our cost per gigabyte, per provider. Staff-only.
            extension_min_successes (int): Settled overage charges required before credit is extended past the top rung.
            extension_failure_lookback_hours (int): A failed charge inside this window blocks that extension however many
                successes sit behind it. Zero would turn the pair back into a plain success counter, which promotes a customer
                who paid once and then charged back.
            published_by (str): The staff principal who published it, or `""`.
            publish_reason (str): Why, in their own words. Required at publication.
            created_at (datetime.datetime):
    """

    id: UUID
    version: int
    is_active: bool
    thresholds_minor: list[int]
    hard_ceiling_minor: int
    poll_interval_minutes: int
    rates: list[OverageRate]
    extension_min_successes: int
    extension_failure_lookback_hours: int
    published_by: str
    publish_reason: str
    created_at: datetime.datetime

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        version = self.version

        is_active = self.is_active

        thresholds_minor = self.thresholds_minor

        hard_ceiling_minor = self.hard_ceiling_minor

        poll_interval_minutes = self.poll_interval_minutes

        rates = []
        for rates_item_data in self.rates:
            rates_item = rates_item_data.to_dict()
            rates.append(rates_item)

        extension_min_successes = self.extension_min_successes

        extension_failure_lookback_hours = self.extension_failure_lookback_hours

        published_by = self.published_by

        publish_reason = self.publish_reason

        created_at = self.created_at.isoformat()

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "id": id,
                "version": version,
                "is_active": is_active,
                "thresholds_minor": thresholds_minor,
                "hard_ceiling_minor": hard_ceiling_minor,
                "poll_interval_minutes": poll_interval_minutes,
                "rates": rates,
                "extension_min_successes": extension_min_successes,
                "extension_failure_lookback_hours": extension_failure_lookback_hours,
                "published_by": published_by,
                "publish_reason": publish_reason,
                "created_at": created_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.overage_rate import OverageRate  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        version = d.pop("version")

        is_active = d.pop("is_active")

        thresholds_minor = cast(list[int], d.pop("thresholds_minor"))

        hard_ceiling_minor = d.pop("hard_ceiling_minor")

        poll_interval_minutes = d.pop("poll_interval_minutes")

        rates = []
        _rates = d.pop("rates")
        for rates_item_data in _rates:
            rates_item = OverageRate.from_dict(rates_item_data)

            rates.append(rates_item)

        extension_min_successes = d.pop("extension_min_successes")

        extension_failure_lookback_hours = d.pop("extension_failure_lookback_hours")

        published_by = d.pop("published_by")

        publish_reason = d.pop("publish_reason")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        overage_ladder_version = cls(
            id=id,
            version=version,
            is_active=is_active,
            thresholds_minor=thresholds_minor,
            hard_ceiling_minor=hard_ceiling_minor,
            poll_interval_minutes=poll_interval_minutes,
            rates=rates,
            extension_min_successes=extension_min_successes,
            extension_failure_lookback_hours=extension_failure_lookback_hours,
            published_by=published_by,
            publish_reason=publish_reason,
            created_at=created_at,
        )

        return overage_ladder_version
