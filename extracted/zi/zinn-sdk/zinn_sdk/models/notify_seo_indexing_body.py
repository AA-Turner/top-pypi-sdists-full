from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.notify_seo_indexing_body_type import NotifySeoIndexingBodyType
from ..types import UNSET, Unset

T = TypeVar("T", bound="NotifySeoIndexingBody")


@_attrs_define
class NotifySeoIndexingBody:
    """
    Attributes:
        url (str):
        type_ (NotifySeoIndexingBodyType | Unset):  Default: NotifySeoIndexingBodyType.URL_UPDATED.
    """

    url: str
    type_: NotifySeoIndexingBodyType | Unset = NotifySeoIndexingBodyType.URL_UPDATED
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        url = self.url

        type_: str | Unset = UNSET
        if not isinstance(self.type_, Unset):
            type_ = self.type_.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "url": url,
            }
        )
        if type_ is not UNSET:
            field_dict["type"] = type_

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        url = d.pop("url")

        _type_ = d.pop("type", UNSET)
        type_: NotifySeoIndexingBodyType | Unset
        if isinstance(_type_, Unset):
            type_ = UNSET
        else:
            type_ = NotifySeoIndexingBodyType(_type_)

        notify_seo_indexing_body = cls(
            url=url,
            type_=type_,
        )

        notify_seo_indexing_body.additional_properties = d
        return notify_seo_indexing_body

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
