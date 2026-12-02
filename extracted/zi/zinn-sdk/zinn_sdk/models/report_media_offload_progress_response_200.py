from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="ReportMediaOffloadProgressResponse200")


@_attrs_define
class ReportMediaOffloadProgressResponse200:
    """
    Attributes:
        status (str):
        rewrite_urls (bool):
        delete_local (bool):
        prefix (str):
        public_base_url (str | Unset):
    """

    status: str
    rewrite_urls: bool
    delete_local: bool
    prefix: str
    public_base_url: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        status = self.status

        rewrite_urls = self.rewrite_urls

        delete_local = self.delete_local

        prefix = self.prefix

        public_base_url = self.public_base_url

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "status": status,
                "rewrite_urls": rewrite_urls,
                "delete_local": delete_local,
                "prefix": prefix,
            }
        )
        if public_base_url is not UNSET:
            field_dict["public_base_url"] = public_base_url

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        status = d.pop("status")

        rewrite_urls = d.pop("rewrite_urls")

        delete_local = d.pop("delete_local")

        prefix = d.pop("prefix")

        public_base_url = d.pop("public_base_url", UNSET)

        report_media_offload_progress_response_200 = cls(
            status=status,
            rewrite_urls=rewrite_urls,
            delete_local=delete_local,
            prefix=prefix,
            public_base_url=public_base_url,
        )

        report_media_offload_progress_response_200.additional_properties = d
        return report_media_offload_progress_response_200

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
