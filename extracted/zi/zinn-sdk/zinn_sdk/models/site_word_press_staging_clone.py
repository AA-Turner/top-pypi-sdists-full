from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="SiteWordPressStagingClone")


@_attrs_define
class SiteWordPressStagingClone:
    """One staging copy of a site's WordPress.

    Attributes:
        id (str): The clone's identifier at the vendor, used to delete it. ⛔ A clone the vendor reported without an id
            is dropped rather than rendered — a delete button with no id behind it can only fail. Example: 1.
        name (str): The clone's name, in the vendor's own words. Example: staging.
        created_at (str): When the clone was made. On our own fleet this is ISO 8601 UTC with `Z`
            (`2026-12-06T23:52:56Z`, read from the box as epoch seconds, P3-101); a vendor line may answer in its own
            format. Not typed as a date-time: an unreadable timestamp is an empty string rather than an invented "now" — a
            screen renders a blank as unknown, and this is the one field a customer uses to decide whether the copy is worth
            publishing over their live site. Example: 2026-08-01 14:22:07.
        url (str): The address to open the staging copy at, or an empty string when there is not one to give.

            ⛔ **Empty on the resold range, and that is honest rather than unfinished.** The vendor mints its own staging
            hostname inside the package and its clone listing does not carry it, so a URL of ours would be *derived* — and a
            derived vendor hostname is the mistake `preview_urls` records in full: of two real packages measured, one was
            predictable and one carried a datacentre label and a different registrable domain, so the guess would have
            handed a customer a link that resolves to nothing. A blank is a fact a client can render; a guess is a broken
            link.

            On our own fleet it is a hostname **we** mint, so we know it. It is always `https` — the record is proxied and
            inherits the zone's wildcard certificate — and the copy behind it is served `noindex` and cannot send outbound
            mail. Example: https://stg-01a047c8de9a.zinnpreview.com.
    """

    id: str
    name: str
    created_at: str
    url: str

    def to_dict(self) -> dict[str, Any]:
        id = self.id

        name = self.name

        created_at = self.created_at

        url = self.url

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "id": id,
                "name": name,
                "created_at": created_at,
                "url": url,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = d.pop("id")

        name = d.pop("name")

        created_at = d.pop("created_at")

        url = d.pop("url")

        site_word_press_staging_clone = cls(
            id=id,
            name=name,
            created_at=created_at,
            url=url,
        )

        return site_word_press_staging_clone
