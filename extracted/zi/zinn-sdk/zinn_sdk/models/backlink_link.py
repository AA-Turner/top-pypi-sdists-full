from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="BacklinkLink")


@_attrs_define
class BacklinkLink:
    """One inbound link. Every rank and score is nullable on purpose: `null` is "the provider gave no reading" and `0` is
    "it measured one, and it is zero". A table shows hundreds of these at once, so collapsing the two makes a whole
    column of real links look worthless.

    `dofollow` is a plain boolean rather than nullable because the provider always states it. If a future provider
    cannot, widen it deliberately — do not let `false` stand in for silence, because `false` is the reading a customer
    acts on.

        Attributes:
            url_from (str): The page the link is on — what a customer clicks to go and look at it.
            domain_from (str): That page's domain, which is what de-duplicates a site-wide link.
            anchor (str): The visible anchor text. Empty is a real answer for an image link — see `is_image` — rather than a
                missing one.
            url_to (str): The page linked to, so a customer can see which of their pages earns links.
            dofollow (bool): Whether the link passes authority.
            is_broken (bool): Whether the target now fails — a link that exists and earns nothing.
            is_new (bool):
            is_lost (bool): Still returned, and deliberately: "you lost this one" is the most actionable row on the screen.
            is_image (bool): An image link with no text anchor, so an empty `anchor` reads correctly.
            domain_from_rank (int | None | Unset): The provider's authority rank for the linking DOMAIN, on its own scale.
            page_from_rank (int | None | Unset): The provider's authority rank for the linking PAGE. A strong domain can
                link from a worthless page, and showing only the domain's number hides exactly that.
            spam_score (int | None | Unset): The provider's 0-100 spam estimate for this single link. Higher is worse.
            first_seen (datetime.datetime | None | Unset):
    """

    url_from: str
    domain_from: str
    anchor: str
    url_to: str
    dofollow: bool
    is_broken: bool
    is_new: bool
    is_lost: bool
    is_image: bool
    domain_from_rank: int | None | Unset = UNSET
    page_from_rank: int | None | Unset = UNSET
    spam_score: int | None | Unset = UNSET
    first_seen: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        url_from = self.url_from

        domain_from = self.domain_from

        anchor = self.anchor

        url_to = self.url_to

        dofollow = self.dofollow

        is_broken = self.is_broken

        is_new = self.is_new

        is_lost = self.is_lost

        is_image = self.is_image

        domain_from_rank: int | None | Unset
        if isinstance(self.domain_from_rank, Unset):
            domain_from_rank = UNSET
        else:
            domain_from_rank = self.domain_from_rank

        page_from_rank: int | None | Unset
        if isinstance(self.page_from_rank, Unset):
            page_from_rank = UNSET
        else:
            page_from_rank = self.page_from_rank

        spam_score: int | None | Unset
        if isinstance(self.spam_score, Unset):
            spam_score = UNSET
        else:
            spam_score = self.spam_score

        first_seen: None | str | Unset
        if isinstance(self.first_seen, Unset):
            first_seen = UNSET
        elif isinstance(self.first_seen, datetime.datetime):
            first_seen = self.first_seen.isoformat()
        else:
            first_seen = self.first_seen

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "url_from": url_from,
                "domain_from": domain_from,
                "anchor": anchor,
                "url_to": url_to,
                "dofollow": dofollow,
                "is_broken": is_broken,
                "is_new": is_new,
                "is_lost": is_lost,
                "is_image": is_image,
            }
        )
        if domain_from_rank is not UNSET:
            field_dict["domain_from_rank"] = domain_from_rank
        if page_from_rank is not UNSET:
            field_dict["page_from_rank"] = page_from_rank
        if spam_score is not UNSET:
            field_dict["spam_score"] = spam_score
        if first_seen is not UNSET:
            field_dict["first_seen"] = first_seen

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        url_from = d.pop("url_from")

        domain_from = d.pop("domain_from")

        anchor = d.pop("anchor")

        url_to = d.pop("url_to")

        dofollow = d.pop("dofollow")

        is_broken = d.pop("is_broken")

        is_new = d.pop("is_new")

        is_lost = d.pop("is_lost")

        is_image = d.pop("is_image")

        def _parse_domain_from_rank(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        domain_from_rank = _parse_domain_from_rank(d.pop("domain_from_rank", UNSET))

        def _parse_page_from_rank(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        page_from_rank = _parse_page_from_rank(d.pop("page_from_rank", UNSET))

        def _parse_spam_score(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        spam_score = _parse_spam_score(d.pop("spam_score", UNSET))

        def _parse_first_seen(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                first_seen_type_0 = datetime.datetime.fromisoformat(data)

                return first_seen_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        first_seen = _parse_first_seen(d.pop("first_seen", UNSET))

        backlink_link = cls(
            url_from=url_from,
            domain_from=domain_from,
            anchor=anchor,
            url_to=url_to,
            dofollow=dofollow,
            is_broken=is_broken,
            is_new=is_new,
            is_lost=is_lost,
            is_image=is_image,
            domain_from_rank=domain_from_rank,
            page_from_rank=page_from_rank,
            spam_score=spam_score,
            first_seen=first_seen,
        )

        backlink_link.additional_properties = d
        return backlink_link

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
