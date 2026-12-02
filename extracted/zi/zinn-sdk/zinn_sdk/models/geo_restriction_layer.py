from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="GeoRestrictionLayer")


@_attrs_define
class GeoRestrictionLayer:
    """What ONE enforcement layer can do, and what it is doing right now. Four fields rather than one flag because "this
    provider cannot do it" and "it failed this morning" need different actions from the customer and would otherwise
    render identically.

        Attributes:
            present (bool): Whether this layer exists for this site. A site with no CDN has no edge. Example: True.
            supported (bool): Whether this layer can express the requested direction. Example: True.
            enforcing (bool): Whether the rule is live here **now**, read from the provider rather than from our record.
                `false` with a `detail` means this layer is not protecting the site. Example: True.
            detail (str): Why it is not, in the customer's terms. Empty when there is nothing to say.
            detail_key (str): The message key for `detail` (`geo.detail.*`) so a client shows the sentence in the reader's
                language; empty when `detail` is empty or has no key (show `detail` then).
    """

    present: bool
    supported: bool
    enforcing: bool
    detail: str
    detail_key: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        present = self.present

        supported = self.supported

        enforcing = self.enforcing

        detail = self.detail

        detail_key = self.detail_key

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "present": present,
                "supported": supported,
                "enforcing": enforcing,
                "detail": detail,
                "detail_key": detail_key,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        present = d.pop("present")

        supported = d.pop("supported")

        enforcing = d.pop("enforcing")

        detail = d.pop("detail")

        detail_key = d.pop("detail_key")

        geo_restriction_layer = cls(
            present=present,
            supported=supported,
            enforcing=enforcing,
            detail=detail,
            detail_key=detail_key,
        )

        geo_restriction_layer.additional_properties = d
        return geo_restriction_layer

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
