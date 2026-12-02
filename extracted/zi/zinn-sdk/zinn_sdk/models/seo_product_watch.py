from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.seo_product_code import SeoProductCode
from ..models.seo_product_watch_currency import SeoProductWatchCurrency

if TYPE_CHECKING:
    from ..models.seo_product_params import SeoProductParams


T = TypeVar("T", bound="SeoProductWatch")


@_attrs_define
class SeoProductWatch:
    """
    Attributes:
        id (UUID):
        product (SeoProductCode): `geo_grid` local rank grid (zs-520) · `reviews` Google/Trustpilot/Tripadvisor reviews
            (zs-521) · `shopping` Google Shopping price and position (zs-522) · `traffic` competitor traffic and top pages
            (zs-523) · `snapshot` results-page copy and picture (zs-524) · `youtube` YouTube rankings (zs-525) · `amazon`
            Amazon rankings (zs-526) · `sentiment` brand sentiment (zs-527) · `technology` technology lookup (zs-528) ·
            `questions` "People also ask" (zs-529) · `brief` content brief from the top ten (zs-530) · `domain_overview` any
            domain's traffic, keywords, top pages and backlink summary (zs-653, billed in `domain_report`) · `visibility`
            share of search visibility over a phrase set (zs-654, `rank_check` per phrase) · `trends` Google Trends
            interest, seasonality and related searches (zs-709, `trends_check` per request).
        params (SeoProductParams): The tool's parameters. `geo_grid`: `phrase`, `lat`, `lng`, `size` (3/5/7/9),
            `spacing_km` (0.2-10), `business` (Google id or name), `domain`, `language` — billed size x size points.
            `reviews`: `profiles` [{`platform` google|trustpilot|tripadvisor, `profile_id` place id / domain / Tripadvisor
            page, `name`}], `location` — billed per platform. `shopping` / `amazon`: `products` [{`title`, `sku`, `asin`}]
            (≤ 100), `sellers` (your seller names), `location`, `language` — billed per product. `youtube`: `phrases` (≤
            100), `own` (your channel or video links), `location`, `language` — per phrase. `snapshot`: `phrases` (≤ 25),
            `device`, `location`, `language` — per phrase. `traffic`: `domains` (≤ 10), `location`, `language` — per domain.
            `technology`: `domains` (≤ 10) — per domain. `sentiment`: `phrases` (≤ 10) — per phrase. `questions` / `brief`:
            `phrase`, `location`, `language` — one unit; `brief` also takes `stop` (≤ 400 of the writer's language's most
            common words, left out of its terms; never billed). `domain_overview`: `domains` (≤ 10), `location`, `language`
            — per domain. `visibility`: `phrases` (≤ 100), `rivals` (≤ 10 domains), `location`, `language` — per phrase.
            `trends`: `phrases` (≤ 5, compared on one scale), `time_range` past_90_days|past_12_months|past_5_years,
            `location`, `language` — one unit.
        cadence_days (int):
        active (bool):
        next_due_at (datetime.datetime | None):
        last_attempted_at (datetime.datetime | None):
        last_run_id (None | UUID):
        held_since (datetime.datetime | None): Paused for want of credit since then; carries on by itself after a top-
            up.
        last_skip (str): Why the last scheduled run did not happen (`insufficient_credit`, `spend_cap` …).
        cost_per_run_micros (int):
        cost_30d_micros (int):
        currency (SeoProductWatchCurrency):
    """

    id: UUID
    product: SeoProductCode
    params: SeoProductParams
    cadence_days: int
    active: bool
    next_due_at: datetime.datetime | None
    last_attempted_at: datetime.datetime | None
    last_run_id: None | UUID
    held_since: datetime.datetime | None
    last_skip: str
    cost_per_run_micros: int
    cost_30d_micros: int
    currency: SeoProductWatchCurrency
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        product = self.product.value

        params = self.params.to_dict()

        cadence_days = self.cadence_days

        active = self.active

        next_due_at: None | str
        if isinstance(self.next_due_at, datetime.datetime):
            next_due_at = self.next_due_at.isoformat()
        else:
            next_due_at = self.next_due_at

        last_attempted_at: None | str
        if isinstance(self.last_attempted_at, datetime.datetime):
            last_attempted_at = self.last_attempted_at.isoformat()
        else:
            last_attempted_at = self.last_attempted_at

        last_run_id: None | str
        if isinstance(self.last_run_id, UUID):
            last_run_id = str(self.last_run_id)
        else:
            last_run_id = self.last_run_id

        held_since: None | str
        if isinstance(self.held_since, datetime.datetime):
            held_since = self.held_since.isoformat()
        else:
            held_since = self.held_since

        last_skip = self.last_skip

        cost_per_run_micros = self.cost_per_run_micros

        cost_30d_micros = self.cost_30d_micros

        currency = self.currency.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "product": product,
                "params": params,
                "cadence_days": cadence_days,
                "active": active,
                "next_due_at": next_due_at,
                "last_attempted_at": last_attempted_at,
                "last_run_id": last_run_id,
                "held_since": held_since,
                "last_skip": last_skip,
                "cost_per_run_micros": cost_per_run_micros,
                "cost_30d_micros": cost_30d_micros,
                "currency": currency,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.seo_product_params import SeoProductParams  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        product = SeoProductCode(d.pop("product"))

        params = SeoProductParams.from_dict(d.pop("params"))

        cadence_days = d.pop("cadence_days")

        active = d.pop("active")

        def _parse_next_due_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                next_due_at_type_0 = datetime.datetime.fromisoformat(data)

                return next_due_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        next_due_at = _parse_next_due_at(d.pop("next_due_at"))

        def _parse_last_attempted_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_attempted_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_attempted_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        last_attempted_at = _parse_last_attempted_at(d.pop("last_attempted_at"))

        def _parse_last_run_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_run_id_type_0 = UUID(data)

                return last_run_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        last_run_id = _parse_last_run_id(d.pop("last_run_id"))

        def _parse_held_since(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                held_since_type_0 = datetime.datetime.fromisoformat(data)

                return held_since_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        held_since = _parse_held_since(d.pop("held_since"))

        last_skip = d.pop("last_skip")

        cost_per_run_micros = d.pop("cost_per_run_micros")

        cost_30d_micros = d.pop("cost_30d_micros")

        currency = SeoProductWatchCurrency(d.pop("currency"))

        seo_product_watch = cls(
            id=id,
            product=product,
            params=params,
            cadence_days=cadence_days,
            active=active,
            next_due_at=next_due_at,
            last_attempted_at=last_attempted_at,
            last_run_id=last_run_id,
            held_since=held_since,
            last_skip=last_skip,
            cost_per_run_micros=cost_per_run_micros,
            cost_30d_micros=cost_30d_micros,
            currency=currency,
        )

        seo_product_watch.additional_properties = d
        return seo_product_watch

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
