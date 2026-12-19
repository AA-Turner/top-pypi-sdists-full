from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="SiteTranslationTryout")


@_attrs_define
class SiteTranslationTryout:
    """The free 2,000-word try-out, one per account. `available` is the cheap reading (no plan on this site, not used by
    this account); the multi-account guard and good standing are asked by `startSiteTranslationTryout`.

        Attributes:
            words (int): The try-out allowance in words.
            claimed (bool): This site is on the account's try-out.
            available (bool): The try-out button may be offered here.
            starts_when_paid (bool | Unset): The org is on a free trial only, so the free try-out waits for payment (a claim
                answers 409 `refusal.siteTranslation.tryoutTrialUntilPaid`, and a claimed try-out translates nothing). The tab
                says it starts on a paid plan. Paying clears it on the next read; a bought plan is never held.
    """

    words: int
    claimed: bool
    available: bool
    starts_when_paid: bool | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        words = self.words

        claimed = self.claimed

        available = self.available

        starts_when_paid = self.starts_when_paid

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "words": words,
                "claimed": claimed,
                "available": available,
            }
        )
        if starts_when_paid is not UNSET:
            field_dict["starts_when_paid"] = starts_when_paid

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        words = d.pop("words")

        claimed = d.pop("claimed")

        available = d.pop("available")

        starts_when_paid = d.pop("starts_when_paid", UNSET)

        site_translation_tryout = cls(
            words=words,
            claimed=claimed,
            available=available,
            starts_when_paid=starts_when_paid,
        )

        return site_translation_tryout
