from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="WordPressAdvisoryAttributionItem")


@_attrs_define
class WordPressAdvisoryAttributionItem:
    """
    Attributes:
        license_ (str): The licence text itself, verbatim from the feed. Its grant reads "reproduce … this license in
            any such copy", so it is shown, not only linked. May be blank.
        notice (str):  Example: Copyright 2012-2026 Defiant Inc..
        license_url (str): Where the licence text is published. May be blank.
    """

    license_: str
    notice: str
    license_url: str

    def to_dict(self) -> dict[str, Any]:
        license_ = self.license_

        notice = self.notice

        license_url = self.license_url

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "license": license_,
                "notice": notice,
                "license_url": license_url,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        license_ = d.pop("license")

        notice = d.pop("notice")

        license_url = d.pop("license_url")

        word_press_advisory_attribution_item = cls(
            license_=license_,
            notice=notice,
            license_url=license_url,
        )

        return word_press_advisory_attribution_item
