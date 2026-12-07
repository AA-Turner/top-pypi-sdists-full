from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..models.site_word_press_hardening_check_key import SiteWordPressHardeningCheckKey
from ..models.site_word_press_hardening_check_source import SiteWordPressHardeningCheckSource

T = TypeVar("T", bound="SiteWordPressHardeningCheck")


@_attrs_define
class SiteWordPressHardeningCheck:
    """
    Attributes:
        key (SiteWordPressHardeningCheckKey): Which check.
        revertable (bool): True when the measure was applied from this panel and `POST …/hardening/{key}/revert` can put
            back exactly what it overwrote (never for `salts_unique`: new salts sign everyone out and the old keys are not
            kept).
        source (SiteWordPressHardeningCheckSource): Where the measure lives: `site` = wp-config/options on the site,
            `firewall` = the site's firewall row, `platform` = always enforced by the server firewall for every WordPress
            site we host, `info` = a fact with no one-click fix.
        passed (bool): True when the site already meets it.
        fixable (bool): True when `POST …/hardening/{key}` can fix it now (false once passed, for checks with no one-
            click fix, and for `force_ssl_admin` while the address is not HTTPS).
    """

    key: SiteWordPressHardeningCheckKey
    revertable: bool
    source: SiteWordPressHardeningCheckSource
    passed: bool
    fixable: bool

    def to_dict(self) -> dict[str, Any]:
        key = self.key.value

        revertable = self.revertable

        source = self.source.value

        passed = self.passed

        fixable = self.fixable

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "key": key,
                "revertable": revertable,
                "source": source,
                "passed": passed,
                "fixable": fixable,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        key = SiteWordPressHardeningCheckKey(d.pop("key"))

        revertable = d.pop("revertable")

        source = SiteWordPressHardeningCheckSource(d.pop("source"))

        passed = d.pop("passed")

        fixable = d.pop("fixable")

        site_word_press_hardening_check = cls(
            key=key,
            revertable=revertable,
            source=source,
            passed=passed,
            fixable=fixable,
        )

        return site_word_press_hardening_check
