from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..models.cdn_swap_record_type import CdnSwapRecordType

T = TypeVar("T", bound="CdnSwapRecord")


@_attrs_define
class CdnSwapRecord:
    """The one DNS record a CDN move asks you to set (a move onto a pull CDN when your domain's DNS is hosted elsewhere).
    Keep your nameservers and every other record as they are.

        Attributes:
            name (str): The record's host name (the site's domain).
            type_ (CdnSwapRecordType): The record type: CNAME for a subdomain; for an apex (where most DNS hosts refuse a
                CNAME) A or AAAA to the CDN edge address, or ALIAS where the edge did not resolve.
            value (str): The new CDN hostname the record must point at.
    """

    name: str
    type_: CdnSwapRecordType
    value: str

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        type_ = self.type_.value

        value = self.value

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "name": name,
                "type": type_,
                "value": value,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        name = d.pop("name")

        type_ = CdnSwapRecordType(d.pop("type"))

        value = d.pop("value")

        cdn_swap_record = cls(
            name=name,
            type_=type_,
            value=value,
        )

        return cdn_swap_record
