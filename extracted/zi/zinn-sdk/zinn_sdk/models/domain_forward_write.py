from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.domain_forward_write_status_code import DomainForwardWriteStatusCode
from ..types import UNSET, Unset

T = TypeVar("T", bound="DomainForwardWrite")


@_attrs_define
class DomainForwardWrite:
    """
    Attributes:
        target_url (str): An http(s) URL; a bare host such as `example.com/page` is read as https. Example:
            https://example.com/new-home.
        status_code (DomainForwardWriteStatusCode | Unset): 301 permanent, 302 temporary. Default:
            DomainForwardWriteStatusCode.VALUE_301.
        preserve_path (bool | Unset): Append the visited path and query to the target. Default: True.
    """

    target_url: str
    status_code: DomainForwardWriteStatusCode | Unset = DomainForwardWriteStatusCode.VALUE_301
    preserve_path: bool | Unset = True
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        target_url = self.target_url

        status_code: int | Unset = UNSET
        if not isinstance(self.status_code, Unset):
            status_code = self.status_code.value

        preserve_path = self.preserve_path

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "target_url": target_url,
            }
        )
        if status_code is not UNSET:
            field_dict["status_code"] = status_code
        if preserve_path is not UNSET:
            field_dict["preserve_path"] = preserve_path

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        target_url = d.pop("target_url")

        _status_code = d.pop("status_code", UNSET)
        status_code: DomainForwardWriteStatusCode | Unset
        if isinstance(_status_code, Unset):
            status_code = UNSET
        else:
            status_code = DomainForwardWriteStatusCode(_status_code)

        preserve_path = d.pop("preserve_path", UNSET)

        domain_forward_write = cls(
            target_url=target_url,
            status_code=status_code,
            preserve_path=preserve_path,
        )

        domain_forward_write.additional_properties = d
        return domain_forward_write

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
