from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..models.site_word_press_hardening_check_key import SiteWordPressHardeningCheckKey

T = TypeVar("T", bound="SiteWordPressHardeningCheck")


@_attrs_define
class SiteWordPressHardeningCheck:
    """
    Attributes:
        key (SiteWordPressHardeningCheckKey): Which check.
        passed (bool): True when the site already meets it.
        fixable (bool): True when `POST …/hardening/{key}` can fix it now (false once passed, for checks with no one-
            click fix, and for `force_ssl_admin` while the address is not HTTPS).
    """

    key: SiteWordPressHardeningCheckKey
    passed: bool
    fixable: bool

    def to_dict(self) -> dict[str, Any]:
        key = self.key.value

        passed = self.passed

        fixable = self.fixable

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "key": key,
                "passed": passed,
                "fixable": fixable,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        key = SiteWordPressHardeningCheckKey(d.pop("key"))

        passed = d.pop("passed")

        fixable = d.pop("fixable")

        site_word_press_hardening_check = cls(
            key=key,
            passed=passed,
            fixable=fixable,
        )

        return site_word_press_hardening_check
