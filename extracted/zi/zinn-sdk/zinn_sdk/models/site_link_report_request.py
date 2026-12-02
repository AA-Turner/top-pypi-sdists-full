from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.site_link_report_request_posts_item import SiteLinkReportRequestPostsItem


T = TypeVar("T", bound="SiteLinkReportRequest")


@_attrs_define
class SiteLinkReportRequest:
    """One batch of a site's outbound-link scan. Many of these make one pass; they all carry the same `scan_id`, and the
    one with `complete: true` ends it.

        Attributes:
            site (str): The site's own `home_url()`. **An untrusted claim** — it selects which site's derived secret the
                signature is checked against, and nothing more. Example: https://acme.example/.
            scan_id (UUID): Identifies the **pass**, not the request. Minted by the plugin, because one pass spans many
                requests and the engine cannot mint it. Opaque: nothing is inferred from its value, and a site can only ever
                affect its own rows because the site comes from the signature.
            complete (bool | Unset): ⛔ Only a literal `true` ends the pass. A missing key, a `null` or the string `"false"`
                all mean "not complete", because reading one as complete would sweep away every post the scan had not reached
                yet. Default: False.
            posts_sent (int | Unset): Posts this **pass** has sent so far, cumulative across batches, as counted by the
                site. ⛔⛔ Load-bearing on the completing batch: the POST is non-blocking, so a site never learns that a batch was
                lost to a restart, a 502 or a rejected clock skew — it advances its cursor and eventually says `complete`, and
                the sweep would then delete the missing batch's posts **as if the customer had removed those links**. The engine
                compares this against what actually arrived and refuses to reconcile on a shortfall. ⚠️ Omitted by older clients
                that cannot report it; absence is tolerated (refusing every such pass would turn the report off), a present-and-
                short value is not.
            posts (list[SiteLinkReportRequestPostsItem] | Unset):
    """

    site: str
    scan_id: UUID
    complete: bool | Unset = False
    posts_sent: int | Unset = UNSET
    posts: list[SiteLinkReportRequestPostsItem] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        site = self.site

        scan_id = str(self.scan_id)

        complete = self.complete

        posts_sent = self.posts_sent

        posts: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.posts, Unset):
            posts = []
            for posts_item_data in self.posts:
                posts_item = posts_item_data.to_dict()
                posts.append(posts_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "site": site,
                "scan_id": scan_id,
            }
        )
        if complete is not UNSET:
            field_dict["complete"] = complete
        if posts_sent is not UNSET:
            field_dict["posts_sent"] = posts_sent
        if posts is not UNSET:
            field_dict["posts"] = posts

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_link_report_request_posts_item import SiteLinkReportRequestPostsItem  # noqa: PLC0415

        d = dict(src_dict)
        site = d.pop("site")

        scan_id = UUID(d.pop("scan_id"))

        complete = d.pop("complete", UNSET)

        posts_sent = d.pop("posts_sent", UNSET)

        _posts = d.pop("posts", UNSET)
        posts: list[SiteLinkReportRequestPostsItem] | Unset = UNSET
        if _posts is not UNSET:
            posts = []
            for posts_item_data in _posts:
                posts_item = SiteLinkReportRequestPostsItem.from_dict(posts_item_data)

                posts.append(posts_item)

        site_link_report_request = cls(
            site=site,
            scan_id=scan_id,
            complete=complete,
            posts_sent=posts_sent,
            posts=posts,
        )

        site_link_report_request.additional_properties = d
        return site_link_report_request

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
