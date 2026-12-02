from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.seo_product_code import SeoProductCode
from ..models.seo_product_run_currency import SeoProductRunCurrency
from ..models.seo_product_run_status import SeoProductRunStatus

if TYPE_CHECKING:
    from ..models.seo_product_params import SeoProductParams
    from ..models.seo_product_run_alerts_item import SeoProductRunAlertsItem
    from ..models.seo_product_run_result import SeoProductRunResult


T = TypeVar("T", bound="SeoProductRun")


@_attrs_define
class SeoProductRun:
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
        status (SeoProductRunStatus): `partial`: some units answered and paid, the rest refunded. `failed`: refunded in
            full.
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
        units (int):
        price_micros (int):
        charged_micros (int): Debited up front.
        refunded_micros (int): Returned for what was not answered.
        currency (SeoProductRunCurrency):
        result (SeoProductRunResult): The tool's answer. Every item carries `answered`; an unanswered item is refunded
            and is never a measurement. `geo_grid`: `points` [{lat, lng, position|null, top, answered}], `found_at`,
            `top3_at`, `average_position`. `reviews`: `platforms` [{platform, rating, review_count, unanswered_negative,
            reviews}]. `shopping`/`amazon`: `products` [{our_position, our_price_minor, cheapest_price_minor, currency,
            offers}]. `youtube`: `phrases` [{position, results}]. `snapshot`: `phrases` [{own_position, features, entries,
            has_screenshot}]. `traffic`: `domains` [{monthly_visits, keywords, value_minor, top_pages}]. `technology`:
            `domains` [{found, groups}]. `sentiment`: `phrases` [{total, positive, neutral, negative, score, top_domains}].
            `questions`: `questions` [{question, answer, source_url}]. `brief`: `median_words`, `questions`, `terms`,
            `term_stats` [{term, pages, min, median, max}] (terms several top pages share and how often each uses them),
            `entities` [{name, pages}], `page_questions`, `pages` [{url, title, words, headings, outline [{level, text}],
            read}] — the content optimiser's model (zs-766); the pages' text is never returned or stored. `domain_overview`:
            `domains` [{monthly_visits|null, keywords|null, top3, top10, top_keywords, top_pages, backlinks|null}].
            `visibility`: `own`, `domains` [{domain, visibility %}], `leaders`, `pages` [{url, visibility}], `phrases`
            [{positions, url, top}]. `trends`: `time_range`, `phrases` [{phrase, average, points [{date, value|null}], top,
            rising, seasonality [{month, value}]}].
        alerts (list[SeoProductRunAlertsItem]): Reviews: `new_reviews` and `rating_drop` since the previous reading (a
            first reading is a baseline).
        watch_id (None | UUID):
        error (str):
        created_at (datetime.datetime):
        finished_at (datetime.datetime | None):
    """

    id: UUID
    product: SeoProductCode
    status: SeoProductRunStatus
    params: SeoProductParams
    units: int
    price_micros: int
    charged_micros: int
    refunded_micros: int
    currency: SeoProductRunCurrency
    result: SeoProductRunResult
    alerts: list[SeoProductRunAlertsItem]
    watch_id: None | UUID
    error: str
    created_at: datetime.datetime
    finished_at: datetime.datetime | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        product = self.product.value

        status = self.status.value

        params = self.params.to_dict()

        units = self.units

        price_micros = self.price_micros

        charged_micros = self.charged_micros

        refunded_micros = self.refunded_micros

        currency = self.currency.value

        result = self.result.to_dict()

        alerts = []
        for alerts_item_data in self.alerts:
            alerts_item = alerts_item_data.to_dict()
            alerts.append(alerts_item)

        watch_id: None | str
        if isinstance(self.watch_id, UUID):
            watch_id = str(self.watch_id)
        else:
            watch_id = self.watch_id

        error = self.error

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
                "product": product,
                "status": status,
                "params": params,
                "units": units,
                "price_micros": price_micros,
                "charged_micros": charged_micros,
                "refunded_micros": refunded_micros,
                "currency": currency,
                "result": result,
                "alerts": alerts,
                "watch_id": watch_id,
                "error": error,
                "created_at": created_at,
                "finished_at": finished_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.seo_product_params import SeoProductParams  # noqa: PLC0415
        from ..models.seo_product_run_alerts_item import SeoProductRunAlertsItem  # noqa: PLC0415
        from ..models.seo_product_run_result import SeoProductRunResult  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        product = SeoProductCode(d.pop("product"))

        status = SeoProductRunStatus(d.pop("status"))

        params = SeoProductParams.from_dict(d.pop("params"))

        units = d.pop("units")

        price_micros = d.pop("price_micros")

        charged_micros = d.pop("charged_micros")

        refunded_micros = d.pop("refunded_micros")

        currency = SeoProductRunCurrency(d.pop("currency"))

        result = SeoProductRunResult.from_dict(d.pop("result"))

        alerts = []
        _alerts = d.pop("alerts")
        for alerts_item_data in _alerts:
            alerts_item = SeoProductRunAlertsItem.from_dict(alerts_item_data)

            alerts.append(alerts_item)

        def _parse_watch_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                watch_id_type_0 = UUID(data)

                return watch_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        watch_id = _parse_watch_id(d.pop("watch_id"))

        error = d.pop("error")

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

        seo_product_run = cls(
            id=id,
            product=product,
            status=status,
            params=params,
            units=units,
            price_micros=price_micros,
            charged_micros=charged_micros,
            refunded_micros=refunded_micros,
            currency=currency,
            result=result,
            alerts=alerts,
            watch_id=watch_id,
            error=error,
            created_at=created_at,
            finished_at=finished_at,
        )

        seo_product_run.additional_properties = d
        return seo_product_run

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
