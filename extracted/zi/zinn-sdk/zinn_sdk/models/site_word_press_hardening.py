from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.site_word_press_hardening_check import SiteWordPressHardeningCheck


T = TypeVar("T", bound="SiteWordPressHardening")


@_attrs_define
class SiteWordPressHardening:
    """A site's hardening checklist as the site reports it. `checks` is empty where the platform hosting the site has no
    checklist.

        Attributes:
            checks (list[SiteWordPressHardeningCheck]):
    """

    checks: list[SiteWordPressHardeningCheck]

    def to_dict(self) -> dict[str, Any]:
        checks = []
        for checks_item_data in self.checks:
            checks_item = checks_item_data.to_dict()
            checks.append(checks_item)

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "checks": checks,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_word_press_hardening_check import SiteWordPressHardeningCheck  # noqa: PLC0415

        d = dict(src_dict)
        checks = []
        _checks = d.pop("checks")
        for checks_item_data in _checks:
            checks_item = SiteWordPressHardeningCheck.from_dict(checks_item_data)

            checks.append(checks_item)

        site_word_press_hardening = cls(
            checks=checks,
        )

        return site_word_press_hardening
