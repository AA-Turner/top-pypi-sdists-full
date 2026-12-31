from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.zinn_hub_direct_publish_order_request_article_by import ZinnHubDirectPublishOrderRequestArticleBy
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.zinn_hub_direct_publish_order_request_links_item import ZinnHubDirectPublishOrderRequestLinksItem
    from ..models.zinn_hub_direct_publish_order_request_price import ZinnHubDirectPublishOrderRequestPrice


T = TypeVar("T", bound="ZinnHubDirectPublishOrderRequest")


@_attrs_define
class ZinnHubDirectPublishOrderRequest:
    """
    Attributes:
        order_id (str): The order id Zinn Hub® gave it; the idempotency key.
        publisher_uid (UUID): The feed item's `publisher_uid`.
        links (list[ZinnHubDirectPublishOrderRequestLinksItem]):
        price (ZinnHubDirectPublishOrderRequestPrice): What the buyer paid Zinn Hub® (integer minor units).
        article_title (str | Unset):
        article_body (str | Unset):
        article_by (ZinnHubDirectPublishOrderRequestArticleBy | Unset): Who writes the article. `seller` = the site
            writes it: send no `article_body`; refused (`article_by_refused`) when the listing's `article_by` is neither
            `seller` nor `both`. Absent = as before: the site writes where it always does, otherwise we draft the article
            when none is sent.
        brief (str | Unset): The buyer's topic and wishes, plain text: HTML and every web address other than the ordered
            links are taken out, here and in `article_title`. With `article_title` it goes to whoever writes the article;
            with an `article_body` it is only kept on the order.
        language (str | Unset):  Default: 'en'.
        niche (str | Unset): The order's niche, ideally one of the feed's `grey_niches` codes (free text is read too). A
            niche in the listing's `refused_niches` is refused (`niche_refused`); a grey niche on a listing with a
            `grey_price` must pay it. The link URLs, anchors and title are read as well, so a casino link with no niche is
            still a casino order.
    """

    order_id: str
    publisher_uid: UUID
    links: list[ZinnHubDirectPublishOrderRequestLinksItem]
    price: ZinnHubDirectPublishOrderRequestPrice
    article_title: str | Unset = UNSET
    article_body: str | Unset = UNSET
    article_by: ZinnHubDirectPublishOrderRequestArticleBy | Unset = UNSET
    brief: str | Unset = UNSET
    language: str | Unset = "en"
    niche: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        order_id = self.order_id

        publisher_uid = str(self.publisher_uid)

        links = []
        for links_item_data in self.links:
            links_item = links_item_data.to_dict()
            links.append(links_item)

        price = self.price.to_dict()

        article_title = self.article_title

        article_body = self.article_body

        article_by: str | Unset = UNSET
        if not isinstance(self.article_by, Unset):
            article_by = self.article_by.value

        brief = self.brief

        language = self.language

        niche = self.niche

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "order_id": order_id,
                "publisher_uid": publisher_uid,
                "links": links,
                "price": price,
            }
        )
        if article_title is not UNSET:
            field_dict["article_title"] = article_title
        if article_body is not UNSET:
            field_dict["article_body"] = article_body
        if article_by is not UNSET:
            field_dict["article_by"] = article_by
        if brief is not UNSET:
            field_dict["brief"] = brief
        if language is not UNSET:
            field_dict["language"] = language
        if niche is not UNSET:
            field_dict["niche"] = niche

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.zinn_hub_direct_publish_order_request_links_item import ZinnHubDirectPublishOrderRequestLinksItem  # noqa: PLC0415
        from ..models.zinn_hub_direct_publish_order_request_price import ZinnHubDirectPublishOrderRequestPrice  # noqa: PLC0415

        d = dict(src_dict)
        order_id = d.pop("order_id")

        publisher_uid = UUID(d.pop("publisher_uid"))

        links = []
        _links = d.pop("links")
        for links_item_data in _links:
            links_item = ZinnHubDirectPublishOrderRequestLinksItem.from_dict(links_item_data)

            links.append(links_item)

        price = ZinnHubDirectPublishOrderRequestPrice.from_dict(d.pop("price"))

        article_title = d.pop("article_title", UNSET)

        article_body = d.pop("article_body", UNSET)

        _article_by = d.pop("article_by", UNSET)
        article_by: ZinnHubDirectPublishOrderRequestArticleBy | Unset
        if isinstance(_article_by, Unset):
            article_by = UNSET
        else:
            article_by = ZinnHubDirectPublishOrderRequestArticleBy(_article_by)

        brief = d.pop("brief", UNSET)

        language = d.pop("language", UNSET)

        niche = d.pop("niche", UNSET)

        zinn_hub_direct_publish_order_request = cls(
            order_id=order_id,
            publisher_uid=publisher_uid,
            links=links,
            price=price,
            article_title=article_title,
            article_body=article_body,
            article_by=article_by,
            brief=brief,
            language=language,
            niche=niche,
        )

        zinn_hub_direct_publish_order_request.additional_properties = d
        return zinn_hub_direct_publish_order_request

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
