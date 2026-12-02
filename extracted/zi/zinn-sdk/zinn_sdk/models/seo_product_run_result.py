from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="SeoProductRunResult")


@_attrs_define
class SeoProductRunResult:
    """The tool's answer. Every item carries `answered`; an unanswered item is refunded and is never a measurement.
    `geo_grid`: `points` [{lat, lng, position|null, top, answered}], `found_at`, `top3_at`, `average_position`.
    `reviews`: `platforms` [{platform, rating, review_count, unanswered_negative, reviews}]. `shopping`/`amazon`:
    `products` [{our_position, our_price_minor, cheapest_price_minor, currency, offers}]. `youtube`: `phrases`
    [{position, results}]. `snapshot`: `phrases` [{own_position, features, entries, has_screenshot}]. `traffic`:
    `domains` [{monthly_visits, keywords, value_minor, top_pages}]. `technology`: `domains` [{found, groups}].
    `sentiment`: `phrases` [{total, positive, neutral, negative, score, top_domains}]. `questions`: `questions`
    [{question, answer, source_url}]. `brief`: `median_words`, `questions`, `terms`, `term_stats` [{term, pages, min,
    median, max}] (terms several top pages share and how often each uses them), `entities` [{name, pages}],
    `page_questions`, `pages` [{url, title, words, headings, outline [{level, text}], read}] — the content optimiser's
    model (zs-766); the pages' text is never returned or stored. `domain_overview`: `domains` [{monthly_visits|null,
    keywords|null, top3, top10, top_keywords, top_pages, backlinks|null}]. `visibility`: `own`, `domains` [{domain,
    visibility %}], `leaders`, `pages` [{url, visibility}], `phrases` [{positions, url, top}]. `trends`: `time_range`,
    `phrases` [{phrase, average, points [{date, value|null}], top, rising, seasonality [{month, value}]}].

    """

    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        seo_product_run_result = cls()

        seo_product_run_result.additional_properties = d
        return seo_product_run_result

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
