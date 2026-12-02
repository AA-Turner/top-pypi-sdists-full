from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..models.site_word_press_site_health_test_status import SiteWordPressSiteHealthTestStatus

T = TypeVar("T", bound="SiteWordPressSiteHealthTest")


@_attrs_define
class SiteWordPressSiteHealthTest:
    """One WordPress Site Health test result, in WordPress's own words.

    Attributes:
        test (str): WordPress's test key. Example: php_version.
        status (SiteWordPressSiteHealthTestStatus):
        label (str): WordPress's headline for the result, plain text. Example: Your site is running the current version
            of PHP (8.4.1).
        description (str): WordPress's explanation, plain text (HTML stripped on the site).
        group (str): WordPress's badge, e.g. "Performance" or "Security". Example: Security.
    """

    test: str
    status: SiteWordPressSiteHealthTestStatus
    label: str
    description: str
    group: str

    def to_dict(self) -> dict[str, Any]:
        test = self.test

        status = self.status.value

        label = self.label

        description = self.description

        group = self.group

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "test": test,
                "status": status,
                "label": label,
                "description": description,
                "group": group,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        test = d.pop("test")

        status = SiteWordPressSiteHealthTestStatus(d.pop("status"))

        label = d.pop("label")

        description = d.pop("description")

        group = d.pop("group")

        site_word_press_site_health_test = cls(
            test=test,
            status=status,
            label=label,
            description=description,
            group=group,
        )

        return site_word_press_site_health_test
