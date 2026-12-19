from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="RecordAffiliateClickBody")


@_attrs_define
class RecordAffiliateClickBody:
    """
    Attributes:
        ref (str): The referral code from `?ref=`.
        path (str | Unset): The landing path.
        referrer (str | Unset):
        visitor (str | Unset): A random id kept in the visitor's browser, used only to count a first touch.
    """

    ref: str
    path: str | Unset = UNSET
    referrer: str | Unset = UNSET
    visitor: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        ref = self.ref

        path = self.path

        referrer = self.referrer

        visitor = self.visitor

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "ref": ref,
            }
        )
        if path is not UNSET:
            field_dict["path"] = path
        if referrer is not UNSET:
            field_dict["referrer"] = referrer
        if visitor is not UNSET:
            field_dict["visitor"] = visitor

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        ref = d.pop("ref")

        path = d.pop("path", UNSET)

        referrer = d.pop("referrer", UNSET)

        visitor = d.pop("visitor", UNSET)

        record_affiliate_click_body = cls(
            ref=ref,
            path=path,
            referrer=referrer,
            visitor=visitor,
        )

        record_affiliate_click_body.additional_properties = d
        return record_affiliate_click_body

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
