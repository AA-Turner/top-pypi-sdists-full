from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.site_word_press_hardening_batch_results_item import SiteWordPressHardeningBatchResultsItem
    from ..models.site_word_press_hardening_check import SiteWordPressHardeningCheck


T = TypeVar("T", bound="SiteWordPressHardeningBatch")


@_attrs_define
class SiteWordPressHardeningBatch:
    """The checklist after "Apply selected", plus one result per measure asked for.

    Attributes:
        checks (list[SiteWordPressHardeningCheck]):
        results (list[SiteWordPressHardeningBatchResultsItem]):
    """

    checks: list[SiteWordPressHardeningCheck]
    results: list[SiteWordPressHardeningBatchResultsItem]

    def to_dict(self) -> dict[str, Any]:
        checks = []
        for checks_item_data in self.checks:
            checks_item = checks_item_data.to_dict()
            checks.append(checks_item)

        results = []
        for results_item_data in self.results:
            results_item = results_item_data.to_dict()
            results.append(results_item)

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "checks": checks,
                "results": results,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_word_press_hardening_batch_results_item import SiteWordPressHardeningBatchResultsItem  # noqa: PLC0415
        from ..models.site_word_press_hardening_check import SiteWordPressHardeningCheck  # noqa: PLC0415

        d = dict(src_dict)
        checks = []
        _checks = d.pop("checks")
        for checks_item_data in _checks:
            checks_item = SiteWordPressHardeningCheck.from_dict(checks_item_data)

            checks.append(checks_item)

        results = []
        _results = d.pop("results")
        for results_item_data in _results:
            results_item = SiteWordPressHardeningBatchResultsItem.from_dict(results_item_data)

            results.append(results_item)

        site_word_press_hardening_batch = cls(
            checks=checks,
            results=results,
        )

        return site_word_press_hardening_batch
