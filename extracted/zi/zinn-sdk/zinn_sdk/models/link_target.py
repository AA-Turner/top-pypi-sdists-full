from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.link_target_site import LinkTargetSite


T = TypeVar("T", bound="LinkTarget")


@_attrs_define
class LinkTarget:
    """A domain the customer's sites link out to — one row of the report.

    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        host (str): The **normalised** identity: lower-cased, IDNA A-label, no leading `www.`, no trailing dot. Search
            matches on this, which is why variants cannot split.
        display_host (str): The spelling the site actually used. ⛔ Display only — the moment a query touches this the
            variants split again (D1328).
        is_ip (bool): A bare IP. Real links, tracked, and never rolled up by search.
        own_site (LinkTargetSite | None): ⭐ Non-null when this target is one of the customer's **own** sites. The
            distinction between *my own network* and *a client's money site* is the reason a PBN operator uses this tool. On
            the list endpoint the counts inside are `0` — per-site figures come from `getLinkTarget`, because an aggregate
            per row would be an N+1 over a report with thousands of rows.
        link_count (int): **Occurrences** — V1's "Reflinks". The same anchor three times in one post is three, which is
            what an operator means by "how many times am I linking there".
        post_count (int):
        site_count (int):
        first_seen_at (datetime.datetime):
        last_seen_at (datetime.datetime):
    """

    id: UUID
    host: str
    display_host: str
    is_ip: bool
    own_site: LinkTargetSite | None
    link_count: int
    post_count: int
    site_count: int
    first_seen_at: datetime.datetime
    last_seen_at: datetime.datetime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.link_target_site import LinkTargetSite  # noqa: PLC0415

        id = str(self.id)

        host = self.host

        display_host = self.display_host

        is_ip = self.is_ip

        own_site: dict[str, Any] | None
        if isinstance(self.own_site, LinkTargetSite):
            own_site = self.own_site.to_dict()
        else:
            own_site = self.own_site

        link_count = self.link_count

        post_count = self.post_count

        site_count = self.site_count

        first_seen_at = self.first_seen_at.isoformat()

        last_seen_at = self.last_seen_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "host": host,
                "display_host": display_host,
                "is_ip": is_ip,
                "own_site": own_site,
                "link_count": link_count,
                "post_count": post_count,
                "site_count": site_count,
                "first_seen_at": first_seen_at,
                "last_seen_at": last_seen_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.link_target_site import LinkTargetSite  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        host = d.pop("host")

        display_host = d.pop("display_host")

        is_ip = d.pop("is_ip")

        def _parse_own_site(data: object) -> LinkTargetSite | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                own_site_type_1 = LinkTargetSite.from_dict(data)

                return own_site_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(LinkTargetSite | None, data)

        own_site = _parse_own_site(d.pop("own_site"))

        link_count = d.pop("link_count")

        post_count = d.pop("post_count")

        site_count = d.pop("site_count")

        first_seen_at = datetime.datetime.fromisoformat(d.pop("first_seen_at"))

        last_seen_at = datetime.datetime.fromisoformat(d.pop("last_seen_at"))

        link_target = cls(
            id=id,
            host=host,
            display_host=display_host,
            is_ip=is_ip,
            own_site=own_site,
            link_count=link_count,
            post_count=post_count,
            site_count=site_count,
            first_seen_at=first_seen_at,
            last_seen_at=last_seen_at,
        )

        link_target.additional_properties = d
        return link_target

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
