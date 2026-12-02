from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.site_word_press_site_health_counts import SiteWordPressSiteHealthCounts
    from ..models.site_word_press_site_health_test import SiteWordPressSiteHealthTest


T = TypeVar("T", bound="SiteWordPressSiteHealth")


@_attrs_define
class SiteWordPressSiteHealth:
    """WordPress's Site Health results for one site, critical first.

    Attributes:
        tests (list[SiteWordPressSiteHealthTest]):
        counts (SiteWordPressSiteHealthCounts):
        skipped (list[str]): Tests WordPress offers that this run did not perform.
        failed (list[str]): Tests that threw or returned no result.
    """

    tests: list[SiteWordPressSiteHealthTest]
    counts: SiteWordPressSiteHealthCounts
    skipped: list[str]
    failed: list[str]

    def to_dict(self) -> dict[str, Any]:
        tests = []
        for tests_item_data in self.tests:
            tests_item = tests_item_data.to_dict()
            tests.append(tests_item)

        counts = self.counts.to_dict()

        skipped = self.skipped

        failed = self.failed

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "tests": tests,
                "counts": counts,
                "skipped": skipped,
                "failed": failed,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_word_press_site_health_counts import SiteWordPressSiteHealthCounts  # noqa: PLC0415
        from ..models.site_word_press_site_health_test import SiteWordPressSiteHealthTest  # noqa: PLC0415

        d = dict(src_dict)
        tests = []
        _tests = d.pop("tests")
        for tests_item_data in _tests:
            tests_item = SiteWordPressSiteHealthTest.from_dict(tests_item_data)

            tests.append(tests_item)

        counts = SiteWordPressSiteHealthCounts.from_dict(d.pop("counts"))

        skipped = cast(list[str], d.pop("skipped"))

        failed = cast(list[str], d.pop("failed"))

        site_word_press_site_health = cls(
            tests=tests,
            counts=counts,
            skipped=skipped,
            failed=failed,
        )

        return site_word_press_site_health
