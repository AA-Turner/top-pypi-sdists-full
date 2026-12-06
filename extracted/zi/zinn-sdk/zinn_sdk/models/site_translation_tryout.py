from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="SiteTranslationTryout")


@_attrs_define
class SiteTranslationTryout:
    """The free 2,000-word try-out (owner answer A229), one per account. `available` is the cheap reading (no plan on this
    site, not used by this account); the multi-account guard and good standing are asked by
    `startSiteTranslationTryout`.

        Attributes:
            words (int): The try-out allowance in words.
            claimed (bool): This site is on the account's try-out.
            available (bool): The try-out button may be offered here.
    """

    words: int
    claimed: bool
    available: bool

    def to_dict(self) -> dict[str, Any]:
        words = self.words

        claimed = self.claimed

        available = self.available

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "words": words,
                "claimed": claimed,
                "available": available,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        words = d.pop("words")

        claimed = d.pop("claimed")

        available = d.pop("available")

        site_translation_tryout = cls(
            words=words,
            claimed=claimed,
            available=available,
        )

        return site_translation_tryout
