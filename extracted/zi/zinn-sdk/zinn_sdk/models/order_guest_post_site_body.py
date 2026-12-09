from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.order_guest_post_site_body_content import OrderGuestPostSiteBodyContent
from ..types import UNSET, Unset

T = TypeVar("T", bound="OrderGuestPostSiteBody")


@_attrs_define
class OrderGuestPostSiteBody:
    """
    Attributes:
        offer_index (int | Unset):  Default: 0.
        note (str | Unset): Shown on the order ticket after payment.
        content (OrderGuestPostSiteBodyContent | Unset): Who writes the article (ANS-132): `own` (the buyer's article,
            in `article`), `seller` (the site writes it; `topic` optional) or `ai` (an AI draft the buyer approved, in
            `article`). Checked against the offer's `article_mode`. Omitted = note-only order.
        article (str | Unset): The article text or a link to it; required for own and ai.
        topic (str | Unset): The topic the article should cover.
        org_id (UUID | Unset):
    """

    offer_index: int | Unset = 0
    note: str | Unset = UNSET
    content: OrderGuestPostSiteBodyContent | Unset = UNSET
    article: str | Unset = UNSET
    topic: str | Unset = UNSET
    org_id: UUID | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        offer_index = self.offer_index

        note = self.note

        content: str | Unset = UNSET
        if not isinstance(self.content, Unset):
            content = self.content.value

        article = self.article

        topic = self.topic

        org_id: str | Unset = UNSET
        if not isinstance(self.org_id, Unset):
            org_id = str(self.org_id)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if offer_index is not UNSET:
            field_dict["offer_index"] = offer_index
        if note is not UNSET:
            field_dict["note"] = note
        if content is not UNSET:
            field_dict["content"] = content
        if article is not UNSET:
            field_dict["article"] = article
        if topic is not UNSET:
            field_dict["topic"] = topic
        if org_id is not UNSET:
            field_dict["org_id"] = org_id

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        offer_index = d.pop("offer_index", UNSET)

        note = d.pop("note", UNSET)

        _content = d.pop("content", UNSET)
        content: OrderGuestPostSiteBodyContent | Unset
        if isinstance(_content, Unset):
            content = UNSET
        else:
            content = OrderGuestPostSiteBodyContent(_content)

        article = d.pop("article", UNSET)

        topic = d.pop("topic", UNSET)

        _org_id = d.pop("org_id", UNSET)
        org_id: UUID | Unset
        if isinstance(_org_id, Unset):
            org_id = UNSET
        else:
            org_id = UUID(_org_id)

        order_guest_post_site_body = cls(
            offer_index=offer_index,
            note=note,
            content=content,
            article=article,
            topic=topic,
            org_id=org_id,
        )

        order_guest_post_site_body.additional_properties = d
        return order_guest_post_site_body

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
