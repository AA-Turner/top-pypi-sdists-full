from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="SeoProductParams")


@_attrs_define
class SeoProductParams:
    """The tool's parameters. `geo_grid`: `phrase`, `lat`, `lng`, `size` (3/5/7/9), `spacing_km` (0.2-10), `business`
    (Google id or name), `domain`, `language` — billed size x size points. `reviews`: `profiles` [{`platform`
    google|trustpilot|tripadvisor, `profile_id` place id / domain / Tripadvisor page, `name`}], `location` — billed per
    platform. `shopping` / `amazon`: `products` [{`title`, `sku`, `asin`}] (≤ 100), `sellers` (your seller names),
    `location`, `language` — billed per product. `youtube`: `phrases` (≤ 100), `own` (your channel or video links),
    `location`, `language` — per phrase. `snapshot`: `phrases` (≤ 25), `device`, `location`, `language` — per phrase.
    `traffic`: `domains` (≤ 10), `location`, `language` — per domain. `technology`: `domains` (≤ 10) — per domain.
    `sentiment`: `phrases` (≤ 10) — per phrase. `questions` / `brief`: `phrase`, `location`, `language` — one unit;
    `brief` also takes `stop` (≤ 400 of the writer's language's most common words, left out of its terms; never billed).
    `domain_overview`: `domains` (≤ 10), `location`, `language` — per domain. `visibility`: `phrases` (≤ 100), `rivals`
    (≤ 10 domains), `location`, `language` — per phrase. `trends`: `phrases` (≤ 5, compared on one scale), `time_range`
    past_90_days|past_12_months|past_5_years, `location`, `language` — one unit.

    """

    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        seo_product_params = cls()

        seo_product_params.additional_properties = d
        return seo_product_params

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
