from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.content_post_generate_anchors_item import ContentPostGenerateAnchorsItem


T = TypeVar("T", bound="ContentPostGenerate")


@_attrs_define
class ContentPostGenerate:
    """
    Attributes:
        brief (str): What the article should be about, in the language you want it written in. A tighter brief produces
            better articles than a longer one.
        count (int | Unset): How many articles to write. ⛔ Capped at 10: more than that from one brief produces near-
            identical copy across a network, which is the footprint the Footprint-Free line exists to avoid. Default: 1.
        anchors (list[ContentPostGenerateAnchorsItem] | Unset): The links to place, each exactly once per article, using
            the given text verbatim. More than five in one article is a spam signal.
    """

    brief: str
    count: int | Unset = 1
    anchors: list[ContentPostGenerateAnchorsItem] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        brief = self.brief

        count = self.count

        anchors: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.anchors, Unset):
            anchors = []
            for anchors_item_data in self.anchors:
                anchors_item = anchors_item_data.to_dict()
                anchors.append(anchors_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "brief": brief,
            }
        )
        if count is not UNSET:
            field_dict["count"] = count
        if anchors is not UNSET:
            field_dict["anchors"] = anchors

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.content_post_generate_anchors_item import ContentPostGenerateAnchorsItem  # noqa: PLC0415

        d = dict(src_dict)
        brief = d.pop("brief")

        count = d.pop("count", UNSET)

        _anchors = d.pop("anchors", UNSET)
        anchors: list[ContentPostGenerateAnchorsItem] | Unset = UNSET
        if _anchors is not UNSET:
            anchors = []
            for anchors_item_data in _anchors:
                anchors_item = ContentPostGenerateAnchorsItem.from_dict(anchors_item_data)

                anchors.append(anchors_item)

        content_post_generate = cls(
            brief=brief,
            count=count,
            anchors=anchors,
        )

        content_post_generate.additional_properties = d
        return content_post_generate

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
